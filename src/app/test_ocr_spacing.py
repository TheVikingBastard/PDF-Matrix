# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from types import SimpleNamespace
import markup

def word(x,y,text):
    box=(x,y,x+55,y+25)
    chars=[dict(c=c,origin=(x+n*8,y+25),bbox=(x+n*8,y,x+8*(n+1),y+25)) for n,c in enumerate(text)]
    return dict(bbox=box,dir=(1,0),spans=[dict(chars=chars)])

class OcrSpacing(unittest.TestCase):
    def layout(self,*blocks):
        page=SimpleNamespace(number=0,rotation_matrix=None,derotation_matrix=None)
        result=SimpleNamespace(extractRAWDICT=lambda sort:dict(blocks=[dict(lines=lines) for lines in blocks]))
        return markup.Text(page,result)
    def test_adjacent_words_both_drag_directions(self):
        layout=self.layout([word(46,100,'Druga'),word(126,100,'strona')])
        self.assertEqual(layout.content(0,10),'Druga strona')
        self.assertEqual(layout.content(10,0),'Druga strona')
        self.assertEqual(layout.content(5,10),'strona')
        self.assertEqual(layout.count(0,10),12)
    def test_other_rows_columns_and_blocks(self):
        layout=self.layout([word(10,0,'A'),word(300,0,'B'),word(10,45,'C')],[word(70,45,'D')])
        self.assertEqual(layout.content(0,3),'A\nB\nC\nD')
