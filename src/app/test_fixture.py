# SPDX-License-Identifier: AGPL-3.0-or-later
"""Minimal two-page text and outline for automated tests only."""
from engine import pdf,FONT

def sample():
    with pdf.open() as doc:
        for i,title in enumerate(('Karta zgłoszenia','Druga strona')):
            page=doc.new_page(width=595,height=842)
            lines=[(55,'CZYTNIK',10),(120,title,27)]
            if not i:lines.extend([(305,'Miejscowość',12),(380,'Data',12)])
            for y,text,size in lines:
                page.insert_text((44,y),text,fontsize=size,fontname='TestPL',fontfile=FONT,
                                 color=(0,.32,.16) if y<=120 else (0,0,0))
        doc.set_toc([[1,'A',1],[1,'B',2]])
        return doc.tobytes(garbage=3,deflate=True)
