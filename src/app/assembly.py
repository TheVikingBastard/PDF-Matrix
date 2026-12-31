# SPDX-License-Identifier: AGPL-3.0-or-later
"""Page plan shared by the thumbnail view and PDF assembly."""
from dataclasses import dataclass
from collections import OrderedDict,defaultdict
from pathlib import Path
from io import BytesIO
import engine as eng

IMAGES=('.png','.jpg','.jpeg','.jfif','.tif','.tiff','.bmp','.webp','.gif')

def image_pdf(data):
    from PIL import Image,ImageOps
    with Image.open(BytesIO(data),formats=('PNG','JPEG','TIFF','BMP','WEBP','GIF')) as src, eng.pdf.open() as out:
        count=src.n_frames if src.format=='TIFF' else 1
        for n in range(count):
            src.seek(n)
            if src.width*src.height>80_000_000:
                raise ValueError('Ten obraz ma ponad 80 milionów pikseli. Zmniejsz go przed dodaniem.')
            # Keep upright RGB/grayscale JPEG data intact. Normalize other images once.
            if src.format=='JPEG' and src.mode in ('RGB','L') and src.getexif().get(274,1)==1:
                width,height=src.size
                image=data
            else:
                with ImageOps.exif_transpose(src) as frame:
                    width,height=frame.size
                    if frame.has_transparency_data:
                        rgba=frame.convert('RGBA')
                        flat=Image.new('RGB',frame.size,'white')
                        flat.paste(rgba,mask=rgba.getchannel('A'))
                    else:flat=frame.convert('RGB')
                    buf=BytesIO()
                    flat.save(buf,format='PNG')
                    image=buf.getvalue()
                    flat.close()
            w,h=(842,595) if width>height else (595,842)
            page=out.new_page(width=w,height=h)
            page.insert_image(page.rect,stream=image,keep_proportion=True)
        return out.tobytes(deflate=True,garbage=3)

@dataclass(eq=False)
class Source:
    path:Path
    count:int
    stamp:tuple
    cover:bytes
    index:int=0
    @staticmethod
    def version(path):
        st=path.stat()
        return (st.st_size,st.st_mtime_ns,st.st_ino)
    @classmethod
    def read(cls,path):
        item=cls(Path(path).resolve(),0,(),b'')
        item.stamp=cls.version(item.path)
        with eng.load(item.data()) as doc:
            item.count=len(doc)
            p=doc[0]
            z=min(48/p.rect.width,60/p.rect.height)
            item.cover=p.get_pixmap(matrix=eng.pdf.Matrix(z,z),alpha=False).tobytes('ppm')
        return item
    def check(self):
        if self.stamp!=self.version(self.path):
            raise ValueError(f'Plik {self.path.name} zmienił się na dysku. Usuń go z listy i dodaj ponownie.')
    def data(self):
        self.check()
        raw=self.path.read_bytes()
        self.check()
        return image_pdf(raw) if self.path.suffix.lower() in IMAGES else raw

class Plan:
    def __init__(self):
        self.files=[]
        # (source object, zero-based page). Two additions of the same path are independent.
        self.order=[]
    def add(self,item):
        self.files.append(item)
        self.order.extend((item,i) for i in range(item.count))
    def remove(self,item):
        self.files.remove(item)
        self.order[:]=[ref for ref in self.order if ref[0] is not item]
    def selected(self,item):
        return [page for src,page in self.order if src is item]
    def after_source(self,item):
        following=set(self.files[self.files.index(item)+1:])
        return next((k for k,(src,_) in enumerate(self.order) if src in following),len(self.order))
    def choose(self,item,pages):
        pages=set(pages)
        if any(i<0 or i>=item.count for i in pages):raise IndexError('Nieprawidłowy numer strony.')
        previous=self.selected(item)
        self.order[:]=[ref for ref in self.order if ref[0] is not item or ref[1] in pages]
        added=pages.difference(previous)
        if not added:return
        # Restore omitted pages beside their neighbours without undoing hand-made interleaving.
        if not pages.intersection(previous):
            k=self.after_source(item)
            self.order[k:k]=[(item,i) for i in sorted(added)]
            return
        rest=sorted(added,reverse=True)
        ordered=[]
        last=0
        for ref in self.order:
            if ref[0] is item:
                while rest and rest[-1]<ref[1]:ordered.append((item,rest.pop()))
                last=len(ordered)+1
            ordered.append(ref)
        ordered[last:last]=[(item,i) for i in reversed(rest)]
        self.order[:]=ordered
    def move_source(self,a,b):
        if a==b:return
        if not (0<=a<len(self.files) and 0<=b<len(self.files)):raise IndexError()
        item=self.files.pop(a)
        self.files.insert(b,item)
        block=[ref for ref in self.order if ref[0] is item]
        self.order[:]=[ref for ref in self.order if ref[0] is not item]
        k=self.after_source(item)
        if b>a:
            preceding=set(self.files[:b])
            k=max((n+1 for n,ref in enumerate(self.order) if ref[0] in preceding),default=0)
        self.order[k:k]=block
    def move_page(self,a,b):
        if not (0<=a<len(self.order) and 0<=b<len(self.order)):raise IndexError()
        self.order.insert(b,self.order.pop(a))
    def compose(self,approve=None):
        if not self.order:raise ValueError('Zaznacz co najmniej jedną stronę.')
        groups=defaultdict(list)
        for src,i in self.order:groups[src].append(i)
        offsets={}
        with eng.pdf.open() as out:
            for src in self.files:
                if src not in groups:continue
                raw=src.data()
                with eng.load(raw) as doc:
                    if len(doc)!=src.count:raise ValueError('Zmieniono plik źródłowy.')
                    report=doc.reader98_report
                    ok=False
                    if report.locked and approve is not None:
                        ok=approve(src.path,raw,report)
                        if not ok:raise InterruptedError('Anulowano łączenie.')
                    eng.ensure_editable(doc,eng.pdf.PDF_PERM_ASSEMBLE,consent=ok)
                    pages=sorted(groups[src])
                    for j,i in enumerate(pages):offsets[src,i]=len(out)+j
                    if len(pages)!=len(doc):doc.select(pages)
                    out.insert_pdf(doc,widgets=True,join_duplicates=False)
            permutation=[offsets[ref] for ref in self.order]
            if permutation!=list(range(len(out))):out.select(permutation)
            for src in groups:src.check()
            return out.tobytes(garbage=3,deflate=True)

class OutputView:
    """A virtual document for the preview. Keep a bounded number of open inputs."""
    def __init__(self,plan):
        self.plan=plan
        self.cache=OrderedDict()
    def __len__(self):return len(self.plan.order)
    def __getitem__(self,index):
        item,i=self.plan.order[index]
        return self.document(item)[i]
    def document(self,item):
        if item not in self.cache:
            self.cache[item]=eng.load(item.data())
            if len(self.cache)>4:self.cache.popitem(last=False)[1].close()
        self.cache.move_to_end(item)
        return self.cache[item]
    def close(self):
        for d in self.cache.values():d.close()
        self.cache.clear()
