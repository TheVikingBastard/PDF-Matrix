# SPDX-License-Identifier: AGPL-3.0-or-later
"""Selection in unrotated PDF coordinates. PDF annotations and vector ink overlays."""
import re
from typing import NamedTuple
from xml.etree import ElementTree as ET
import pymupdf as pdf

class Ink(NamedTuple):
    page:int
    kind:str
    color:str
    quads:tuple
    vector:bytes=b''

def rgb(code):
    if not re.fullmatch('#[a-fA-F0-9]{6}',code):raise ValueError('Nieprawidłowy kolor.')
    return tuple(int(code[i:i+2],16)/255 for i in (1,3,5))

class Glyph(NamedTuple):
    letter:str
    origin:tuple
    line:int
    rect:object
    geometry:tuple
    visible:bool

    @property
    def quad(self):
        # Only the endpoints of a selected line need exact glyph geometry.
        direction,metrics=self.geometry
        try:q=pdf.recover_char_quad(direction,metrics,{'bbox':tuple(self.rect)})
        except Exception:q=self.rect.quad
        return tuple(tuple(p) for p in q)

def ocr_continuation(left,right):
    # MuPDF sometimes reports two words on one baseline as separate lines.
    # Preserve separate blocks, distant columns and vertical text.
    if left.get('dir',(1,0))[0]<0.99 or right.get('dir',(1,0))[0]<0.99:return False
    a,b=left['bbox'],right['bbox']
    height=min(a[3]-a[1],b[3]-b[1])
    return (height>0 and abs(a[3]-b[3])<=0.12*height
            and abs(a[1]-b[1])<=0.25*height and 0<=b[0]-a[2]<=1.15*height)

class Text:
    def __init__(self,page,recognized=None):
        self.ocr=recognized is not None
        self.rows=[]
        self.items=[]
        self.page=page.number
        self.rotation=page.rotation_matrix
        self.inverse=page.derotation_matrix
        flags=pdf.TEXTFLAGS_RAWDICT & ~pdf.TEXT_PRESERVE_IMAGES
        data=(recognized.extractRAWDICT(sort=True) if self.ocr else
              page.get_text('rawdict',flags=flags,sort=True))
        self.offsets=[0]
        self.continuations=set()
        previous=None
        for block,line in ((b,l) for b in data['blocks'] for l in b.get('lines',())):
            n=len(self.rows)
            start=len(self.items)
            for span in line['spans']:
                visible=bool(span.get('char_flags',16)&24 and span.get('alpha',255))
                geometry=(line.get('dir'),{k:v for k,v in span.items() if k!='chars'})
                for c in span['chars']:
                    r=pdf.Rect(c['bbox'])
                    if not c['c'] or r.is_infinite:continue
                    self.items.append(Glyph(c['c'],c['origin'],n,r,geometry,visible))
                    self.offsets.append(self.offsets[-1]+len(c['c']))
            if len(self.items)>start:
                if self.ocr and previous and previous[0] is block and ocr_continuation(previous[1],line):
                    self.continuations.add(n)
                previous=(block,line)
                bounds=pdf.Rect(line['bbox'])
                dx,dy=line.get('dir',(1,0))
                self.rows.append((bounds,start,len(self.items),abs(dy)>abs(dx)))

    def hit(self,point,near=False,sweep=None):
        """Choose the row before the glyph so a longer adjacent line cannot steal a drag."""
        x,y=pdf.Point(point)*self.inverse
        if sweep is not None:
            ex,ey=pdf.Point(sweep)*self.inverse
            left,top,right,bottom=min(x,ex)-1,min(y,ey)-1,max(x,ex)+1,max(y,ey)+1
        best=None
        row=None
        for r,start,end,vertical in self.rows:
            if sweep is not None and (r.x1<left or r.x0>right or r.y1<top or r.y0>bottom):continue
            dx=max(0,r.x0-x,x-r.x1)
            dy=max(0,r.y0-y,y-r.y1)
            cross,along=(dx,dy) if vertical else (dy,dx)
            mid=abs(2*x-r.x0-r.x1) if vertical else abs(2*y-r.y0-r.y1)
            score=(cross,along,mid) if near else (dx*dx+dy*dy,mid)
            if best is None or score<best:
                best=score
                row=(start,end)
        if row is None:return None
        def dist(i):
            r=self.items[i].rect
            dx=max(0,r.x0-x,x-r.x1)
            dy=max(0,r.y0-y,y-r.y1)
            return dx*dx+dy*dy,abs(2*x-r.x0-r.x1)+abs(2*y-r.y0-r.y1)
        i=min(range(*row),key=dist)
        return i if near or dist(i)[0]<=9 else None
    def word(self,index):
        def match(i):
            return 0<=i<len(self.items) and self.items[i].line==self.items[index].line and not self.items[i].letter.isspace()
        a=b=index
        if match(index):
            while match(a-1):a-=1
            while match(b+1):b+=1
        return a,b
    def segments(self,a,b):
        """Yield inclusive glyph limits per row, in reading order."""
        lo,hi=sorted((a,b))
        for row in range(self.items[lo].line,self.items[hi].line+1):
            _,start,stop,_=self.rows[row]
            yield row,max(lo,start),min(hi,stop-1)
    def count(self,a,b):
        lo,hi=sorted((a,b))
        return self.offsets[hi+1]-self.offsets[lo]+self.items[hi].line-self.items[lo].line
    def line_quad(self,lo,hi):
        first,last=self.items[lo].quad,self.items[hi].quad
        q=pdf.Quad(first[0],last[1],first[2],last[3])
        if not q.is_convex or q.is_empty:
            r=pdf.Rect(self.items[lo].rect)
            for i in range(lo+1,hi+1):r.include_rect(self.items[i].rect)
            q=r.quad
        return None if q.is_empty else q
    def content(self,a,b):
        parts=[]
        for row,lo,hi in self.segments(a,b):
            if parts:parts.append(' ' if row in self.continuations else '\n')
            parts.append(''.join(i.letter for i in self.items[lo:hi+1]))
        return ''.join(parts)
    def fragment(self,a,b):
        quads=[]
        for _,lo,hi in self.segments(a,b):
            q=self.line_quad(lo,hi)
            if q is not None:quads.append(tuple(tuple(p) for p in q))
        return self.content(a,b),tuple(quads),self.items[min(a,b):max(a,b)+1]
    def mark(self,page,selection,kind,color):
        text,quads,chars=self.fragment(*selection)
        if not text.strip() or not quads:raise ValueError('Zaznacz tekst na stronie.')
        rgb(color)
        if self.ocr and kind=='color':
            raise ValueError('Litery na zdjęciu są częścią obrazu. Możesz je zakreślić lub podkreślić.')
        vector=outlines(page,chars,color) if kind=='color' else b''
        return Ink(page.number,kind,color,quads,vector)

def outlines(page,chars,color):
    """Use only the shapes of matched visible glyphs. Never erase or retype source text."""
    rgb(color)
    fail='Nie można wiernie odtworzyć liter w tym fragmencie. Użyj zakreślacza lub podkreślenia.'
    chars=[g for g in chars if not g.letter.isspace()]
    if not chars or not all(g.visible for g in chars):raise ValueError(fail)
    root=ET.fromstring(page.get_svg_image(matrix=page.derotation_matrix,text_as_path=True))
    paths={}
    uses={}
    for node in root.iter():
        if node.tag.endswith('}path') and 'id' in node.attrib:
            paths[node.get('id')]=node.get('d','')
        if not node.tag.endswith('}use') or 'data-text' not in node.attrib:continue
        matrix=node.get('transform','')
        if not re.fullmatch(r'matrix\([0-9.,Ee+\- ]+\)',matrix):continue
        values=[float(v) for v in re.split('[, ]+',matrix[7:-1].strip())]
        if len(values)!=6:continue
        x,y=values[-2:]
        name=node.get('{http://www.w3.org/1999/xlink}href','')[1:]
        uses.setdefault((node.get('data-text'),round(x),round(y)),[]).append((x,y,name,matrix))
    drawing=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width=root.get('width'),height=root.get('height'),viewBox=root.get('viewBox'))
    for g in chars:
        x,y=g.origin
        candidates=[u for dx in (-1,0,1) for dy in (-1,0,1)
            for u in uses.get((g.letter,round(x)+dx,round(y)+dy),())
            if abs(u[0]-x)<.08 and abs(u[1]-y)<.08 and paths.get(u[2])]
        if len(candidates)!=1:raise ValueError(fail)
        _,_,key,matrix=candidates[0]
        ET.SubElement(drawing,'path',d=paths[key],transform=matrix,fill=color)
    with pdf.open(stream=ET.tostring(drawing),filetype='svg') as svg:
        return svg.convert_to_pdf()

def stamp(page,m):
    color=rgb(m.color)
    if m.kind=='color':
        rotation=page.rotation
        try:
            if rotation:page.set_rotation(0)
            with pdf.open(stream=m.vector,filetype='pdf') as ink:
                page.show_pdf_page(page.rect,ink,0,keep_proportion=False,overlay=True)
        finally:
            if rotation:page.set_rotation(rotation)
        return
    quads=[pdf.Quad(q) for q in m.quads]
    if m.kind=='highlight':annot=page.add_highlight_annot(quads)
    elif m.kind=='underline':annot=page.add_underline_annot(quads)
    else:raise ValueError('Nieznany rodzaj oznaczenia.')
    annot.set_colors(stroke=color)
    annot.update(opacity=.52 if m.kind=='highlight' else 1)
