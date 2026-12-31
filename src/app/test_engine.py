# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
from pathlib import Path
from test_fixture import sample
import engine as e
import unittest
class EngineTest(unittest.TestCase):
    def setUp(self):
        self.raw=sample()
    def test_text(self):
        test='Zażółć gęślą jaźń – Łódź ĄĘŹŚĆŻŃÓ'
        res=e.snapshot(self.raw,[(0,165,230,12,test),(0,165,305,13,'Tester')])
        with e.load(res) as d:
            self.assertIn(test,d[0].get_text())
            self.assertIn('Tester',d[0].get_text())
            self.assertNotIn('Tester',d[1].get_text())
            self.assertTrue(d[0].get_pixmap().width)
            self.assertEqual(len(d.get_toc()),2)
    def test_ranges(self):
        self.assertEqual(e.pages('4, 1-3',4),[3,0,1,2])
        for arg in ('0','3-1','1,1','1-3, 3-4','6','1,',''):
            with self.assertRaises(ValueError):e.pages(arg,4)
    def test_ops(self):
        one=e.extract(self.raw,'2')
        result=e.merge([one,self.raw])
        with e.load(result) as d:
            self.assertEqual(len(d),3)
            self.assertIn('Druga strona',d[0].get_text())
            self.assertIn('Karta zgłoszenia',d[1].get_text())
        with e.load(e.extract(result,'2,1')) as d:
            self.assertIn('Karta zgłoszenia',d[0].get_text())
    def test_rotation(self):
        for angle in [0,90,180,270]:
            with e.pdf.open() as d:
                p=d.new_page(width=400,height=540)
                p.set_rotation(angle)
                p.set_cropbox(e.pdf.Rect(10,30,370,500))
                a=d.tobytes()
            with e.load(e.snapshot(a,[(0,62,90,14,'Dąbrowa')])) as out:
                p=out[0]
                rect=p.search_for('Dąbrowa')[0]*p.rotation_matrix
                self.assertAlmostEqual(rect.x0,62,places=2)
                self.assertLess(rect.y0,90)
                self.assertGreater(rect.y1,90)
    def test_original(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root)/'dokument.pdf'
            a.write_bytes(self.raw)
            with self.assertRaises(ValueError):e.write_copy(a,e.extract(self.raw,'1'),[a])
            self.assertEqual(a.read_bytes(),self.raw)
            b=a.with_name('zażółć.pdf')
            e.write_copy(b,e.merge([a,a]),[a])
            with e.load(b.read_bytes()) as d:self.assertEqual(len(d),4)
    def test_bad_position(self):
        with self.assertRaises(ValueError):e.snapshot(self.raw,[(0,587,2,12,'ABC')])
if __name__=='__main__':unittest.main()
