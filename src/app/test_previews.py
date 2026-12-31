# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path
from test_fixture import sample
import engine as e
import folders
import previews as p
from exports import png

class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def test_select_click_and_range(self):
        s=p.Selection(16,6)
        self.assertEqual(p.specification(s.order),'7')
        s.click(6)
        self.assertEqual(p.specification(s.order),'')
        s.click(11)
        s.click(9,True)
        s.click(0)
        self.assertEqual(p.specification(s.order),'1, 10-12')
        s.click(10)
        self.assertEqual(p.specification(s.order),'1, 10, 12')
    def test_order(self):
        for spec in ['3, 1-2, 5-9','1, 5, 2','2, 1','1-2500','4']:
            parsed=e.pages(spec,2500)
            self.assertEqual(e.pages(p.specification(parsed),2500),parsed)
    def test_custom_range_then_click(self):
        s=p.Selection(16,0)
        s.set([8,2,3])
        s.click(0)
        self.assertEqual(p.specification(s.order),'9, 3-4, 1')
        s.click(3)
        self.assertEqual(p.specification(s.order),'9, 3, 1')
    def test_many(self):
        cols,height,shown=p.visible(29000,880,640,21500,166,215)
        self.assertEqual(cols,5)
        self.assertEqual(height,5800*215)
        self.assertEqual(shown.start,500)
        self.assertLessEqual(len(shown),20)
        self.assertEqual(list(p.visible(123,477,250,61*215,166,215)[2]),[122])
    def test_actual_preview(self):
        raw=e.snapshot(sample(),[e.Field(0,170,230,12,'Podgląd Łódź')])
        with e.load(raw) as before, e.load(e.extract(raw,'2, 1')) as after:
            for i in [0,1]:
                a=p.raster(before[i],136,159)
                b=p.raster(after[1-i],136,159)
                self.assertEqual(a,b)
                img=e.pdf.Pixmap(a)
                self.assertLessEqual(img.width,136)
                self.assertLessEqual(img.height,159)
                self.assertEqual(img.n,3)
    def test_orientation(self):
        with e.pdf.open() as d:
            for deg in [0,90,180,270]:
                page=d.new_page(width=200,height=300)
                page.set_rotation(deg)
                image=e.pdf.Pixmap(p.raster(page,120,120))
                self.assertEqual((image.width,image.height),(80,120) if deg%180==0 else (120,80))
    def test_merge_files_and_previews(self):
        a,b=self.root/'Wniosek.pdf',self.root/'Dodatek Łódź.pdf'
        a.write_bytes(sample())
        b.write_bytes(e.extract(a.read_bytes(),'2'))
        files=[p.Source.read(f) for f in (b,a)]
        self.assertEqual([x.count for x in files],[1,2])
        for item in files:item.check()
        with e.load(e.merge([x.path for x in files])) as d:
            self.assertEqual(3,len(d))
            self.assertEqual(files[0].cover,p.raster(d[0],48,60))
            self.assertEqual(files[1].cover,p.raster(d[1],48,60))
        b.write_bytes(a.read_bytes())
        with self.assertRaises(ValueError):files[0].check()
    def test_folder(self):
        target=folders.create_folder(self.root,'Stare zdjęcia')
        folders.create_folder(self.root,'abc')
        (self.root/'inne.txt').touch()
        self.assertEqual(folders.subfolders(self.root),['abc','Stare zdjęcia'])
        self.assertEqual(folders.destination('"Stare zdjęcia"',self.root),target)
        self.assertEqual(folders.destination('..',target),self.root)
        export=png(sample(),[1],target,'Pismo')
        self.assertTrue((export/'Strona 0002.png').exists())
        self.assertEqual(export.parent,target)
        for name in ['../inne','..','x/y','', 'A:','a\\b']:
            with self.assertRaises(ValueError):folders.create_folder(target,name)
        with self.assertRaises(ValueError):folders.destination('inne.txt',self.root)
if __name__=='__main__':unittest.main()
