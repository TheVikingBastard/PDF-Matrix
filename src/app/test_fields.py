# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest
from test_fixture import sample
import engine as e

class FieldTests(unittest.TestCase):
    def setUp(self):
        self.m=e.Field(0,40,80,14,'Zażółć gęślą jaźń',220)
        self.page=e.pdf.Rect(0,0,500,700)
    def test_long_word(self):
        m=self.m._replace(width=42,text='Zażółćgęśląjaźń'*4)
        lines=e.layout(m)[1]
        self.assertEqual(''.join(i[2] for i in lines),m.text)
        self.assertTrue(all(i[3]<=m.width+.001 for i in lines))
        self.assertGreater(len(lines),2)
    def test_wrap_and_blank(self):
        m=self.m._replace(text='Łódź Kraków\r\n\nGdańsk',width=55)
        self.assertEqual(list(e.wrap(m)),['Łódź','Kraków','','Gdańsk'])
        self.assertAlmostEqual(e.box(m).height,m.step*4,places=3)
    def test_resize_all_handles(self):
        m=self.m._replace(height=90)
        for k in ('n','w','s','e','nw','se','sw','ne'):
            a=e.box(m)
            b=e.box(e.resize_field(m,k,12,10,self.page))
            for attr,side in zip(('x0','y0','x1','y1'),'wnes'):
                self.assertAlmostEqual(getattr(b,attr)-getattr(a,attr),
                    (12 if side in 'ew' else 10) if side in k else 0,places=3)
    def test_shrink_and_grow(self):
        n=e.resize_field(self.m,'e',-135,0,self.page)
        self.assertGreater(e.box(n).height,e.box(self.m).height)
        w=e.resize_field(n,'e',135,0,self.page)
        self.assertAlmostEqual(e.box(w).height,e.box(self.m).height,places=3)
    def test_boundaries(self):
        for d in (-1000,1000):
            e.checked(e.resize_field(self.m,'drag',d,d,self.page),self.page)
        for m in [self.m._replace(y=699),self.m._replace(width=1),self.m._replace(text='\x00')]:
            with self.assertRaises(ValueError):e.checked(m,self.page)
    def test_polish_styles(self):
        with e.pdf.open() as d:
            for family in e.FAMILIES:
                for idx in range(4):
                    p=d.new_page()
                    m=self.m._replace(family=family,bold=bool(idx&1),italic=bool(idx&2),
                        underline=True,color='#000080',align='center',text='Łódź\nGęślą jaźń')
                    e.stamp(p,m)
            data=d.tobytes()
        with e.load(data) as d:
            self.assertEqual(len(d),4*len(e.FAMILIES))
            for p in d:
                self.assertIn('Łódź',p.get_text())
                self.assertIn('Gęślą jaźń',p.get_text())
                spans=[s for b in p.get_text('dict')['blocks'] for l in b['lines'] for s in l['spans']]
                self.assertEqual(len(spans),2)
                self.assertEqual(spans[0]['color'],128)
                self.assertEqual(spans[0]['size'],14)
                self.assertEqual(len(p.get_drawings()),2)
                self.assertTrue(p.get_pixmap().width)
    def test_align_and_rotate(self):
        for angle in (0,90,180,270):
            with e.pdf.open() as d:
                p=d.new_page(width=400,height=520)
                p.set_rotation(angle)
                p.set_cropbox(e.pdf.Rect(10,30,370,500))
                raw=d.tobytes()
            fields=[self.m._replace(align=align,y=80+i*90,text='Czytnik\nŁódź',underline=True)
                    for i,align in enumerate(('left','center','right'))]
            with e.load(e.snapshot(raw,fields)) as d:
                p=d[0]
                for i,m in enumerate(fields):
                    for x,y,line,length in e.layout(m)[1]:
                        r=p.search_for(line)[i]*p.rotation_matrix
                        self.assertAlmostEqual(r.x0,x,places=2)
                        self.assertTrue(r.y0<y<r.y1)
    def test_snapshot_and_extract(self):
        m=self.m._replace(page=1,y=320,italic=True,text='Wrocław\nDąbrowa')
        data=e.extract(e.snapshot(sample(),[m]),'2')
        with e.load(data) as d:
            self.assertEqual(len(d),1)
            self.assertIn('Wrocław',d[0].get_text())
            self.assertIn('Dąbrowa',d[0].get_text())

if __name__=='__main__':unittest.main()
