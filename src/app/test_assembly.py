# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from test_fixture import sample
import engine as e
import previews
from assembly import Plan,Source,OutputView
from test_exports import fixture
import typefaces

class ComposeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.plan=Plan()
        self.a=self.doc('A',4)
        self.b=self.doc('B',3)
    def doc(self,letter,count):
        path=self.root/(letter+'.pdf')
        with e.pdf.open() as d:
            for n in range(count):
                p=d.new_page(width=250,height=350)
                p.insert_text((40,60),f'{letter}{n+1}',fontsize=22)
                if n%2:p.set_rotation(90)
            path.write_bytes(d.tobytes())
        return Source.read(path)
    def labels(self):
        with e.load(self.plan.compose()) as d:
            return [p.get_text().strip() for p in d]
    def test_interleave(self):
        a,b=self.a,self.b
        self.plan.add(a)
        self.plan.add(b)
        self.plan.choose(a,[0,3])
        self.plan.choose(b,[0,2])
        self.plan.move_page(2,1)
        self.plan.move_page(3,0)
        self.assertEqual(self.labels(),['B3','A1','B1','A4'])
        view=OutputView(self.plan)
        try:
            with e.load(self.plan.compose()) as d:
                for n,p in enumerate(d):self.assertEqual(previews.raster(p,120,165),previews.raster(view[n],120,165))
        finally:view.close()
        self.plan.choose(b,[0])
        self.assertEqual(self.labels(),['A1','B1','A4'])
        self.plan.choose(a,[0,1,2,3])
        self.assertEqual(self.labels(),['A1','B1','A2','A3','A4'])
    def test_reorder(self):
        for item in (self.a,self.b,self.doc('C',1)):self.plan.add(item)
        self.plan.move_source(0,2)
        self.assertEqual(self.labels(),['B1','B2','B3','C1','A1','A2','A3','A4'])
        self.plan.move_source(1,0)
        self.plan.remove(self.a)
        self.assertEqual(self.labels(),['C1','B1','B2','B3'])
    def test_duplicates(self):
        second=Source.read(self.a.path)
        self.plan.add(self.a)
        self.plan.add(second)
        self.plan.choose(self.a,[2])
        self.plan.choose(second,[0,2])
        self.assertEqual(self.labels(),['A3','A1','A3'])
        self.plan.choose(second,[])
        self.assertEqual(self.labels(),['A3'])
        self.plan.choose(self.a,[])
        with self.assertRaises(ValueError):self.plan.compose()
    def test_originals(self):
        self.plan.add(self.a)
        self.a.path.write_bytes(sample())
        with self.assertRaises(ValueError):self.plan.compose()
    def test_signatures(self):
        path=self.root/'sign.pdf'
        path.write_bytes(fixture('noflags'))
        self.plan.add(Source.read(path))
        with self.assertRaises(ValueError):self.plan.compose()
        with self.assertRaises(InterruptedError):self.plan.compose(lambda *a:False)
        with e.load(self.plan.compose(lambda *a:True)) as d:self.assertEqual(len(d),1)
    def test_mixed_and_transparency(self):
        f=self.root/'próba 1.png'
        image=Image.new('RGBA',(100,200),(255,0,0,0))
        image.paste((50,10,200,255),(25,50,75,150))
        image.save(f)
        self.plan.add(self.a)
        self.plan.choose(self.a,[0,2])
        self.plan.add(Source.read(f))
        self.plan.move_page(2,1)
        with e.load(self.plan.compose()) as d:
            self.assertEqual(len(d),3)
            pix=d[1].get_pixmap()
            self.assertEqual(pix.pixel(297,421),(50,10,200))
            self.assertEqual(pix.pixel(297,155),(255,255,255))
            self.assertEqual(d[2].get_text().strip(),'A3')
    def test_single_jpeg_exif(self):
        path=self.root/'obrót.jpg'
        exif=Image.Exif()
        exif[274]=6
        Image.new('RGB',(140,70),'blue').save(path,exif=exif)
        self.plan.add(Source.read(path))
        with e.load(self.plan.compose()) as d:
            self.assertEqual(len(d),1)
            self.assertGreater(d[0].rect.height,d[0].rect.width)
            self.assertEqual(d[0].get_images()[0][2:4],(70,140))
    def test_images(self):
        for ext in ['.jpg','.bmp','.webp','.gif','.tiff']:
            f=self.root/('Zdjęcie'+ext)
            img=Image.new('RGB',(200,120),'green')
            extra={'save_all':True,'append_images':[Image.new('RGB',(50,70),'white')]} if ext=='.tiff' else {}
            img.save(f,**extra)
            self.plan.add(Source.read(f))
        with e.load(self.plan.compose()) as d:
            self.assertEqual(len(d),6)
            self.assertGreater(d[0].rect.width,d[0].rect.height)
            self.assertLess(d[-1].rect.width,d[-1].rect.height)

class FontTests(unittest.TestCase):
    def test_metadata(self):
        from fontTools.ttLib import TTFont,TTCollection
        with tempfile.TemporaryDirectory() as tmp:
            font=TTFont(e.FONT)
            font['OS/2'].fsType=2
            f=Path(tmp)/'restricted.ttf'
            font.save(f)
            self.assertEqual(typefaces.discover([f]),{})
            c=TTCollection()
            c.fonts=[TTFont(e.FONT),TTFont(e.FAMILIES[e.DEFAULT][1])]
            coll=Path(tmp)/'sample.ttc'
            c.save(coll)
            c.close()
            family,variants=next(iter(typefaces.discover([coll]).items()))
            self.assertEqual(variants[1],(str(coll),1))
            self.assertIsNone(variants[2])
            with patch.dict(e.FAMILIES,{'Test':variants}):
                m=e.Field(0,165,230,12,'Łódź i Wrocław',family='Test',bold=True)
                with e.load(e.snapshot(sample(),[m])) as d:self.assertIn(m.text,d[0].get_text())
    def test_single_font_family(self):
        found=typefaces.discover([e.FONT])
        self.assertTrue(found)
        self.assertTrue(next(iter(found.values()))[0])
if __name__=='__main__':unittest.main()
