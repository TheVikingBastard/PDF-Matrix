# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local DOCX (Office Open XML) and per-page PNG export."""
import math
import re
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
import engine as eng
import scantext

class Cancelled(Exception):pass

def limit(page,dpi):
    w,h=page.rect.width,page.rect.height
    if max(w,h)*dpi/72>32000 or math.ceil(w*dpi/72)*math.ceil(h*dpi/72)>40000000:
        raise ValueError(f'Strona {page.number+1} jest za duża. Wybierz niższą rozdzielczość.')

def raster(page,dpi,clip=None):
    limit(page,dpi)
    return page.get_pixmap(dpi=dpi,colorspace=eng.pdf.csRGB,alpha=False,annots=True,clip=clip).tobytes('png')

def check(doc,selection):
    if not selection or any(not 0<=i<len(doc) for i in selection):raise ValueError('Wybierz strony do eksportu.')
    if not (doc.permissions & eng.pdf.PDF_PERM_COPY):
        raise ValueError('Dokument nie zezwala na kopiowanie zawartości.')

def png(data,selection,parent,stem,dpi=150,tick=None):
    if dpi not in (96,150,200,300):raise ValueError('Wybierz 96, 150, 200 lub 300 DPI.')
    with eng.load(data) as d:
        check(d,selection)
        name=Path(stem).name[:100]+' - PNG'
        folder=Path(parent)/name
        for n in range(2,10000):
            if not folder.exists():break
            folder=Path(parent)/(name+f' ({n})')
        folder.mkdir()
        created=[]
        try:
            for j,i in enumerate(selection):
                if tick:tick(j,len(selection))
                content=raster(d[i],dpi)
                target=folder/f'Strona {i+1:04d}.png'
                with target.open('xb') as f:
                    created.append(target)
                    f.write(content)
            if tick:tick(len(selection),len(selection))
        except BaseException:
            for item in created:item.unlink(missing_ok=True)
            try:folder.rmdir()
            except OSError:pass
            raise
        return folder

XML='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
S='http://schemas.openxmlformats.org/'
REL=S+'officeDocument/2006/relationships'
PKG=S+'package/2006/relationships'
WORD=S+'wordprocessingml/2006/main'
DRAW=S+'drawingml/2006/'
CONTENT=XML+f"""<Types xmlns="{S}package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
ROOT=XML+f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="word/document.xml"/></Relationships>'
START=XML+f'<w:document xmlns:w="{WORD}" xmlns:r="{REL}" xmlns:wp="{DRAW}wordprocessingDrawing" xmlns:a="{DRAW}main" xmlns:pic="{DRAW}picture"><w:body>'
END='<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="720" w:bottom="720" w:left="720" w:right="720" w:header="0" w:footer="0" w:gutter="0"/></w:sectPr></w:body></w:document>'
def clean(value):
    return escape(re.sub('[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]','',value))

def run(span):
    font=span.get('font','').lower()
    flags=span.get('flags',0)
    family='Courier New' if flags&8 or 'courier' in font else ('Times New Roman' if flags&4 or 'times' in font else 'Arial')
    size=max(10,min(120,round(span.get('size',11)*2)))
    style=('<w:b/>' if flags&16 or 'bold' in font else '')+('<w:i/>' if flags&2 or 'italic' in font else '')
    color=span.get('color',0)&0xffffff
    if color>0xf8f8f8:color=0
    return (f'<w:r><w:rPr><w:rFonts w:ascii="{family}" w:hAnsi="{family}" w:eastAsia="{family}"/>{style}'
            f'<w:color w:val="{color:06X}"/><w:sz w:val="{size}"/><w:lang w:val="pl-PL"/></w:rPr>'
            f'<w:t xml:space="preserve">{clean(span["text"])}</w:t></w:r>')

class WordFile:
    def __init__(self,z):
        self.z=z
        self.rels=[]
        self.first=True
        self.newpage=False
        z.writestr('[Content_Types].xml',CONTENT)
        z.writestr('_rels/.rels',ROOT)
        self.body=[START]
    def paragraph(self,items,center=False,tabs='',indent=0,before=0):
        br='<w:pageBreakBefore/>' if self.newpage and not self.first else ''
        jc='<w:jc w:val="center"/>' if center else ''
        self.body.append(f'<w:p><w:pPr>{br}{tabs}<w:spacing w:before="{before}" w:after="0"/><w:ind w:left="{indent}"/>{jc}</w:pPr>{items}</w:p>')
        self.first=self.newpage=False
    def picture(self,content,width,height,full=False):
        # Keep the inline image within the A4 text area, including baseline space.
        factor=min(520/width,741/height)
        if not full:factor=min(1,factor)
        w,h=max(1,int(width*factor*12700)),max(1,int(height*factor*12700))
        n=len(self.rels)+1
        self.z.writestr(f'word/media/image{n}.png',content)
        self.rels.append(f'<Relationship Id="rId{n}" Type="{REL}/image" Target="media/image{n}.png"/>')
        self.paragraph(f"""<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">
<wp:extent cx="{w}" cy="{h}"/><wp:docPr id="{n}" name="Obraz {n}"/>
<a:graphic><a:graphicData uri="{DRAW}picture"><pic:pic>
<pic:nvPicPr><pic:cNvPr id="{n}" name="image{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="rId{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>
<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>""",True)
    def page(self,page,images,ocr=False):
        self.newpage=True
        rect=page.rect
        text=[] if images else page.get_text('dict',flags=eng.pdf.TEXTFLAGS_DICT & ~eng.pdf.TEXT_PRESERVE_IMAGES,sort=True)['blocks']
        if not any(s['text'].strip() for b in text for l in b.get('lines',[]) for s in l['spans']):
            if ocr and not images:
                try:recognized=scantext.recognize(page)
                except ValueError:recognized=None
                if recognized is not None:
                    # Output plain paragraphs only. Do not duplicate the full-page scan.
                    layout=eng.markup.Text(page,recognized)
                    content=layout.content(0,len(layout.items)-1) if layout.items else ''
                    for line in content.splitlines():
                        if line.strip():self.paragraph(run({'text':line.strip()}))
                    return False
            self.picture(raster(page,150),rect.width,rect.height,True)
            return True
        parts=[]
        # Preserve text from adjacent form labels and typed fields on the same row.
        lines=[line for block in text for line in block.get('lines',[]) if line['spans']]
        left=min(line['bbox'][0] for line in lines)
        right=max(line['bbox'][2] for line in lines)
        factor=min(20,10300/max(1,right-left))
        rows=[]
        for line in sorted(lines,key=lambda l:l['spans'][0]['origin'][1]):
            base=line['spans'][0]['origin'][1]
            if not rows or abs(base-rows[-1][0])>2.5:
                rows.append((base,[]))
            rows[-1][1].append(line)
        for base,row in rows:
            row.sort(key=lambda l:l['bbox'][0])
            first=row[0]['bbox']
            indent=int((first[0]-left)*factor)
            tabs=[]
            runs=[]
            previous_x=None
            for line in row:
                x0,y0,x1,y1=line['bbox']
                if previous_x is not None:
                    if x0-previous_x>10:
                        tabs.append(f'<w:tab w:val="left" w:pos="{int((x0-left)*factor)}"/>')
                        runs.append('<w:r><w:tab/></w:r>')
                    else:runs.append('<w:r><w:t xml:space="preserve"> </w:t></w:r>')
                runs.extend(run(s) for s in line['spans'])
                previous_x=x1
            stops='<w:tabs>'+''.join(tabs)+'</w:tabs>' if tabs else ''
            parts.append((first[1],first[0],(''.join(runs),stops,indent,max(l['bbox'][3] for l in row))))
        # Clip only the image area. Do not copy raw embedded files or annotations.
        seen=set()
        for im in page.get_image_info():
            box=(eng.pdf.Rect(im['bbox'])*page.rotation_matrix)&rect
            if box.is_empty or min(box.width,box.height)<3 or tuple(box) in seen:continue
            seen.add(tuple(box))
            parts.append((im['bbox'][1],im['bbox'][0],box))
        bottom=None
        for top,_,item in sorted(parts,key=lambda p:(p[0],p[1])):
            if isinstance(item,tuple):
                runs,tabs,indent,edge=item
                gap=min(540,max(0,int((top-bottom)*factor))) if bottom is not None else 0
                self.paragraph(runs,tabs=tabs,indent=indent,before=gap)
                bottom=edge
            else:
                self.picture(raster(page,144,item),item.width,item.height)
                bottom=None
        return False
    def end(self):
        self.z.writestr('word/document.xml',''.join(self.body)+END)
        self.z.writestr('word/_rels/document.xml.rels',XML+f'<Relationships xmlns="{PKG}">'+''.join(self.rels)+'</Relationships>')

def word(data,selection,path,images=False,tick=None,ocr=False):
    dest=Path(path)
    if dest.suffix.lower()!='.docx':raise ValueError('Wybierz nazwę zakończoną na .docx.')
    if dest.exists():raise ValueError('Plik już istnieje. Wybierz nową nazwę dla dokumentu Word.')
    count=0
    with eng.load(data) as d, tempfile.TemporaryFile(dir=dest.parent) as tmp:
        check(d,selection)
        with ZipFile(tmp,'w',compression=ZIP_DEFLATED) as z:
            out=WordFile(z)
            for j,i in enumerate(selection):
                if tick:tick(j,len(selection))
                count+=out.page(d[i],images,ocr)
            out.end()
        if tick:tick(len(selection),len(selection))
        tmp.seek(0)
        import shutil
        with dest.open('xb') as f:
            try:shutil.copyfileobj(tmp,f)
            except BaseException:
                f.close()
                dest.unlink(missing_ok=True)
                raise
    return count
