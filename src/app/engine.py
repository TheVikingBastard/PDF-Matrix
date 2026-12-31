# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local document services for PDF Matrix 3.14."""
from pathlib import Path
import os, re, tempfile
import pymupdf as pdf
import markup
from signatures import inspect_pdf
from typefaces import font_bytes,discover

from typing import NamedTuple
from functools import lru_cache

def fonts():
    families={}
    root=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
    for family,stem,tails in [
        ('Arial','arial',('','bd','i','bi')),
        ('Times New Roman','times',('','bd','i','bi')),
        ('Courier New','cour',('','bd','i','bi')),
        ('Verdana','verdana',('','b','i','z')),
        ('Georgia','georgia',('','b','i','z')),
        ('Trebuchet MS','trebuc',('','bd','it','bi')),
        ('Calibri','calibri',('','b','i','z')),
        ('Segoe UI','segoeui',('','b','i','z')),
    ]:
        paths=[root/(stem+suffix+'.ttf') for suffix in tails]
        if all(f.is_file() for f in paths):families[family]=list(map(str,paths))
    for directory in ['liberation','liberation2']:
        for style in ('Sans','Serif','Mono'):
            paths=[Path('/usr/share/fonts/truetype')/directory/f'Liberation{style}-{s}.ttf'
                   for s in ('Regular','Bold','Italic','BoldItalic')]
            if all(p.is_file() for p in paths):families['Liberation '+style]=list(map(str,paths))
    if not families:raise RuntimeError('Brak kompletu czcionek. Przywróć cztery odmiany Arial w systemie Windows.')
    return families

FAMILIES=fonts()
DEFAULT=next(iter(FAMILIES))
FONT=FAMILIES[DEFAULT][0]

@lru_cache(maxsize=16)
def get_face(path):
    if path is None:raise ValueError('Wybrana odmiana czcionki jest niedostępna.')
    try:return pdf.Font(fontbuffer=font_bytes(path))
    except Exception as exc:raise ValueError('Nie można odczytać wybranej czcionki. Wybierz inny krój.') from exc

@lru_cache(maxsize=1)
def system_fonts():
    for family,styles in discover().items():
        if family not in FAMILIES:FAMILIES[family]=styles
    return tuple(FAMILIES)

class Field(NamedTuple):
    page:int
    x:float
    y:float  # baseline in displayed page coordinates
    size:int
    text:str
    width:float=220
    height:float=0  # user-defined minimum, grows with content
    family:str=DEFAULT
    bold:bool=False
    italic:bool=False
    underline:bool=False
    color:str='#000000'
    align:str='left'
    marker:str=''
    line_color:str=''

    @property
    def path(self):
        return FAMILIES[self.family][int(self.bold)+2*int(self.italic)]
    @property
    def face(self):
        return get_face(self.path)
    @property
    def ascent(self):
        return self.face.ascender*self.size
    @property
    def step(self):
        return max(1.2,self.face.ascender-self.face.descender+.055)*self.size

def wrap(m):
    """Wrap at word boundaries, then at characters for long unbroken words."""
    font=m.face
    advance={}
    for paragraph in m.text.replace('\r\n','\n').replace('\r','\n').expandtabs(4).split('\n'):
        if not paragraph:
            yield ''
            continue
        start=0
        while start<len(paragraph):
            end=start
            last_space=None
            length=0
            while end<len(paragraph):
                c=paragraph[end]
                if c not in advance:
                    if ord(c)<32 or not font.has_glyph(ord(c)):
                        raise ValueError(f'Czcionka {m.family} nie obsługuje znaku „{c}” (U+{ord(c):04X}).')
                    advance[c]=font.text_length(c,fontsize=m.size)
                if c==' ' and end>start:last_space=end
                length+=advance[c]
                if length>m.width+.0001:break
                end+=1
            if end==start:raise ValueError('Pole jest za wąskie. Rozciągnij je albo zmniejsz pismo.')
            if end<len(paragraph) and last_space is not None:
                end=last_space
            yield paragraph[start:end]
            start=end
            if start<len(paragraph):
                while start<len(paragraph) and paragraph[start]==' ':start+=1

@lru_cache(maxsize=128)
def layout(m):
    lines=[]
    fraction={'left':0,'center':.5,'right':1}[m.align]
    for i,line in enumerate(wrap(m)):
        length=m.face.text_length(line,fontsize=m.size)
        lines.append((m.x+(m.width-length)*fraction,m.y+i*m.step,line,length))
    top=m.y-m.ascent
    return (m.x,top,m.x+m.width,top+max(m.height,len(lines)*m.step)),tuple(lines)

def box(mark):
    return pdf.Rect(layout(mark)[0])

def checked(m,rect):
    bounds=box(m)
    if not (bounds.width>0 and bounds.height>0 and bounds.x0>=-.001 and bounds.y0>=-.001
            and bounds.x1<=rect.width+.001 and bounds.y1<=rect.height+.001):
        raise ValueError('Pole wychodzi poza stronę. Przesuń je, poszerz lub zmniejsz pismo.')
    return m

def resize_field(m,handle,dx,dy,rect):
    r=box(m)
    left,top,right,bottom=tuple(r)
    minimum=min(14,r.width)
    if 'w' in handle:left=max(0,min(right-minimum,left+dx))
    if 'e' in handle:right=min(rect.width,max(left+minimum,right+dx))
    if 'n' in handle:top=max(0,min(bottom-m.step,top+dy))
    if 's' in handle:bottom=min(rect.height,max(top+m.step,bottom+dy))
    if handle=='drag':
        x=max(0,min(rect.width-r.width,left+dx))
        y=max(0,min(rect.height-r.height,top+dy))
        return m._replace(x=x,y=y+m.ascent)
    height=bottom-top if 'n' in handle or 's' in handle else m.height
    changed=m._replace(x=left,y=top+m.ascent,width=right-left,height=height)
    if 'n' in handle:
        changed=changed._replace(y=bottom-box(changed).height+m.ascent)
    return changed

def pages(spec, count):
    result=[]
    seen=set()
    for part in spec.split(','):
        m=re.fullmatch(r'\s*(\d+)\s*(?:[-–]\s*(\d+))?\s*',part)
        if not m:
            raise ValueError('Wpisz numery lub zakresy stron, np. 1, 3-5, 8.')
        a,b=int(m[1]),int(m[2] or m[1])
        if not 1<=a<=b<=count:
            raise ValueError(f'Popraw zakres {part}. Dokument ma {count} stron.')
        for i in range(a-1,b):
            if i in seen: raise ValueError(f'Strona {i+1} została wybrana dwukrotnie.')
            result.append(i)
            seen.add(i)
    return result

def load(data):
    doc=pdf.open(stream=data,filetype='pdf')
    if not doc.is_pdf or not doc.page_count or doc.needs_pass or doc.is_encrypted:
        doc.close()
        raise ValueError('Wybierz niezaszyfrowany dokument PDF z co najmniej jedną stroną.')
    doc.reader98_report=inspect_pdf(doc,data)
    return doc

def ensure_editable(doc, mode, *, consent=False):
    if doc.reader98_report.locked and not consent:
        raise ValueError(doc.reader98_report.label+'\nDokument jest chroniony przed zmianami. Sprawdź oryginał na GOV.pl.')
    if doc.metadata.get('encryption'):
        raise ValueError('Nie można zmieniać zaszyfrowanego dokumentu.')
    if not (doc.permissions & mode):
        raise ValueError('Uprawnienia dokumentu nie pozwalają na tę operację.')

def stamp(page,mark):
    if isinstance(mark,markup.Ink):return markup.stamp(page,mark)
    if not isinstance(mark,Field):mark=Field(*mark)
    checked(mark,page.rect)
    key='RebornPL98'
    names={f[4] for f in page.get_fonts()}
    while key in names:key+='X'
    color=tuple(int(mark.color[i:i+2],16)/255 for i in (1,3,5))
    page.insert_font(fontname=key,fontbuffer=font_bytes(mark.path))
    mat=page.derotation_matrix
    for x,y,line,length in layout(mark)[1]:
        if not line.strip():continue
        if mark.marker:
            area=pdf.Rect(x,y-mark.ascent,x+length,y-mark.face.descender*mark.size)*mat
            page.draw_rect(area,color=None,fill=markup.rgb(mark.marker),fill_opacity=.5)
        count=page.insert_text(pdf.Point(x,y)*mat,line,fontsize=mark.size,
                    rotate=page.rotation,fontname=key,color=color)
        if count!=1:raise ValueError('Nie udało się umieścić pełnego wiersza na stronie.')
        if mark.underline:
            y+=.1*mark.size
            page.draw_line(pdf.Point(x,y)*mat,pdf.Point(x+length,y)*mat,color=markup.rgb(mark.line_color) if mark.line_color else color,width=mark.size*.055)

class IncrementalUnavailable(ValueError):pass
class FileChanged(ValueError):pass

def _append(data,marks):
    # MuPDF needs a real file for incremental output. Never operate on the live source.
    with tempfile.TemporaryDirectory(prefix='Czytnik98-') as tmp:
        path=Path(tmp)/'revision.pdf'
        path.write_bytes(data)
        with pdf.open(str(path)) as work:
            for mark in marks:stamp(work[mark[0]],mark)
            if not work.can_save_incrementally():
                raise IncrementalUnavailable('Tego PDF-u nie można zapisać przyrostowo.')
            work.save(str(path),incremental=True,encryption=pdf.PDF_ENCRYPT_KEEP,deflate=True)
        result=path.read_bytes()
        if len(result)<=len(data) or not result.startswith(data):
            raise ValueError('Nie udało się potwierdzić zapisania nowej wersji. Plik pozostał bez zmian.')
        with load(result) as check:
            if check.is_repaired:raise ValueError('Nie udało się sprawdzić wyniku zapisu.')
        return result

def snapshot(data,marks,*,consent=False,full=False):
    if not marks:return data
    with load(data) as d:
        ensure_editable(d,pdf.PDF_PERM_MODIFY,consent=consent)
        if d.reader98_report.locked and not full:
            return _append(data,marks)
        for mark in marks:stamp(d[mark[0]],mark)
        return d.tobytes(garbage=3,deflate=True)

def extract(data,spec,*,consent=False):
    with load(data) as d:
        ensure_editable(d,pdf.PDF_PERM_ASSEMBLE,consent=consent)
        selected=pages(spec,len(d))
        d.select(selected)
        return d.tobytes(garbage=3,deflate=True)

def merge(sources,*,approve=None):
    if len(sources)<2: raise ValueError('Wybierz przynajmniej dwa dokumenty.')
    with pdf.open() as out:
        for src in sources:
            data=src if isinstance(src,bytes) else Path(src).read_bytes()
            with load(data) as d:
                agreed=False
                if d.reader98_report.locked and approve is not None:
                    agreed=approve(src,data,d.reader98_report)
                    if not agreed:raise InterruptedError('Anulowano łączenie.')
                try:ensure_editable(d,pdf.PDF_PERM_ASSEMBLE,consent=agreed)
                except ValueError as exc:
                    name='Dokument' if isinstance(src,bytes) else Path(src).name
                    raise ValueError(name+'\n\n'+str(exc)) from exc
                out.insert_pdf(d,widgets=True,join_duplicates=False)
        return out.tobytes(garbage=3,deflate=True)

def write_copy(path,data,protected):
    dest=Path(path).resolve()
    for p in protected:
        if p and (dest==Path(p).resolve() or (dest.exists() and Path(p).exists() and dest.samefile(p))):
            raise ValueError('Wybierz nową nazwę. Plik źródłowy pozostaje bez zmian.')
    if dest.exists():
        with load(dest.read_bytes()) as previous:
            if previous.reader98_report.locked:
                raise ValueError('Plik docelowy może zawierać podpis. Wybierz inną nazwę.')
    _commit(dest,data)

def save_original(path,original,result,*,consent=False):
    dest=Path(path)
    if original==result:return
    with load(original) as before:
        ensure_editable(before,pdf.PDF_PERM_MODIFY,consent=consent)
        with load(result) as after:
            if len(after)!=len(before) or after.is_repaired:
                raise ValueError('Nie udało się sprawdzić zapisanych stron. Oryginał pozostał bez zmian.')
    _commit(dest,result,expected=original)

def _commit(dest,data,expected=None):
    with load(data) as test:
        if test.page_count<1:raise ValueError('Nie udało się utworzyć dokumentu.')
    tmp=tempfile.NamedTemporaryFile(dir=dest.parent,delete=False,suffix='.tmp')
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        if expected is not None:
            try:unchanged=not dest.is_symlink() and dest.read_bytes()==expected
            except FileNotFoundError:unchanged=False
            if not unchanged:
                raise FileChanged('Plik na dysku zmienił się lub zniknął. Nie nadpisano go. Twoje wpisy nadal są w czytniku.')
        os.replace(tmp.name,dest)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
