# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile
from pathlib import Path
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from test_fixture import sample
import engine as e
import exports as ex

def fixture(mode):
    # Synthetic structures only, including a non-cryptographic payload for parser tests.
    with e.pdf.open() as d:
        page=d.new_page()
        w=e.pdf.Widget()
        w.field_name='Podpis'
        w.field_type=e.pdf.PDF_WIDGET_TYPE_SIGNATURE
        w.rect=e.pdf.Rect(10,100,150,180)
        a=page.add_widget(w)
        if mode=='empty':return d.tobytes()
        if mode=='flags':
            d.xref_set_key(d.pdf_catalog(),'AcroForm/Fields','[]')
            return d.tobytes()
        typ='/DocTimeStamp' if mode=='time' else '/Sig'
        value='00'*6 if mode=='placeholder' else '300401020304'
        x=d.get_new_xref()
        d.update_object(x,f'<< /Type {typ} /ByteRange [0 40 56 70] /Contents <{value}> >>')
        d.xref_set_key(a.xref,'V',f'{x} 0 R')
        if mode=='noflags':d.xref_set_key(d.pdf_catalog(),'AcroForm/SigFlags','0')
        return d.tobytes()

class SignatureTests(unittest.TestCase):
    def test_empty(self):
        with e.load(fixture('empty')) as d:
            self.assertEqual(d.reader98_report.empty,1)
            self.assertFalse(d.reader98_report.locked)
    def test_missing_flags(self):
        with e.load(fixture('noflags')) as d:
            self.assertEqual(d.reader98_report.signatures,1)
            self.assertTrue(d.reader98_report.locked)
    def test_uncertain(self):
        for case in ('placeholder','flags'):
            with e.load(fixture(case)) as d:
                self.assertTrue(d.reader98_report.uncertain)
                self.assertEqual(d.reader98_report.signatures,0)
                self.assertTrue(d.reader98_report.locked)
    def test_time(self):
        with e.load(fixture('time')) as d:
            self.assertEqual(d.reader98_report.timestamps,1)
            self.assertEqual(d.reader98_report.signatures,0)
            self.assertTrue(d.reader98_report.locked)
    def test_protection(self):
        for case in ['noflags','flags','placeholder','time']:
            raw=fixture(case)
            self.assertEqual(raw,e.snapshot(raw,[]))
            with self.assertRaises(ValueError):e.snapshot(raw,[e.Field(0,10,30,10,'Tekst')])
            with self.assertRaises(ValueError):e.extract(raw,'1')
            with self.assertRaises(ValueError):e.merge([sample(),raw])
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'chroniony.pdf'
            p.write_bytes(raw)
            with self.assertRaises(ValueError):e.write_copy(p,sample(),[])
            self.assertEqual(p.read_bytes(),raw)

class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'Wrocław.docx'
        self.data=e.snapshot(sample(),[e.Field(0,170,230,12,'Łódź <&> Żółć')])
    def test_docx(self):
        count=ex.word(self.data,[1,0],self.path)
        self.assertEqual(count,0)
        with ZipFile(self.path) as z:
            self.assertIsNone(z.testzip())
            for name in z.namelist():ET.fromstring(z.read(name))
            root=ET.fromstring(z.read('word/document.xml'))
            text=''.join(root.itertext())
            self.assertLess(text.index('Druga strona'),text.index('Łódź <&> Żółć'))
            self.assertEqual(len(root.findall('.//{'+ex.WORD+'}pageBreakBefore')),1)
        with self.assertRaises(ValueError):ex.word(self.data,[1],self.path)
    def test_image_docx(self):
        self.assertEqual(ex.word(self.data,[1,0],self.path,True),2)
        with ZipFile(self.path) as z:
            for n in (1,2):
                image=e.pdf.Pixmap(z.read(f'word/media/image{n}.png'))
                self.assertGreater(image.height,1000)
            ET.fromstring(z.read('word/document.xml'))
    def test_scan(self):
        with e.pdf.open() as d:
            p=d.new_page(width=200,height=100)
            p.draw_rect((10,20,180,90),color=(0,0,1))
            p.set_rotation(90)
            raw=d.tobytes()
        self.assertEqual(ex.word(raw,[0],self.path),1)
        folder=ex.png(raw,[0],self.root,'skan',300)
        img=e.pdf.Pixmap(str(next(folder.iterdir())))
        self.assertEqual((img.width,img.height),(417,834))
    def test_png(self):
        a,b=[ex.png(self.data,[1],self.root,'Lista',96) for _ in range(2)]
        self.assertNotEqual(a,b)
        self.assertEqual([x.name for x in a.iterdir()],['Strona 0002.png'])
        self.assertEqual((a/'Strona 0002.png').read_bytes(),(b/'Strona 0002.png').read_bytes())
    def test_cancel(self):
        def stop(n,total):
            if n>0:raise ex.Cancelled()
        with self.assertRaises(ex.Cancelled):ex.png(self.data,[0,1],self.root,'lista',tick=stop)
        with self.assertRaises(ex.Cancelled):ex.word(self.data,[0,1],self.path,tick=stop)
        self.assertEqual(list(self.root.iterdir()),[])

if __name__=='__main__':unittest.main()
