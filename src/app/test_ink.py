# SPDX-License-Identifier: AGPL-3.0-or-later
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace
from test_fixture import sample
import engine as e,markup,classic,file98,reader,selection
from test_exports import fixture
from PIL import Image

class Document(unittest.TestCase):
    def setUp(self):
        self.data=sample()
        self.d=e.load(self.data)
        self.addCleanup(self.d.close)
        self.p=self.d[0]
    def test_select_polish(self):
        t=markup.Text(self.p)
        alltext=''.join(g.letter for g in t.items)
        start=alltext.index('Miejscowość')
        self.assertEqual(t.fragment(*t.word(start+1))[0],'Miejscowość')
        end=alltext.index('Data')+3
        value,quads,_=t.fragment(end,start)
        self.assertEqual(value,'Miejscowość\nData')
        self.assertEqual(len(quads),2)
        self.assertIsNone(t.hit((330,40)))
    def test_rotated(self):
        for rotation in (0,90,180,270):
            self.p.set_rotation(rotation)
            original=self.p.get_text()
            t=markup.Text(self.p)
            g=t.items[1]
            point=(g.rect.tl+g.rect.br)*.5*t.rotation
            self.assertEqual(t.hit(point),1)
            index=''.join(g.letter for g in t.items).index('Karta')
            span=(index,index+4)
            marks=[t.mark(self.p,span,kind,col) for kind,col in [
                ('highlight','#ffff00'),('underline','#00ff00'),('color','#ff0000')]]
            result=e.snapshot(self.d.tobytes(),marks)
            with e.load(result) as d:
                p=d[0]
                self.assertEqual(p.rotation,rotation)
                self.assertEqual(p.get_text(),original)
                self.assertEqual(len(p.search_for('Karta')),1)
                self.assertEqual([a.type[1] for a in p.annots()],['Highlight','Underline'])
                p.set_rotation(0)
                a=p.get_pixmap()
                im=Image.frombytes('RGB',(a.width,a.height),a.samples)
                colors=im.crop((40,90,110,130)).getcolors(3000)
                self.assertGreater(sum(n for n,(r,g,b) in colors if r>155 and g<70 and b<70),70)
                self.assertGreater(sum(n for n,(r,g,b) in colors if r<70 and g>160 and b<70),15)
                for n,(r,g,b) in im.crop((116,90,254,123)).getcolors(6000):
                    self.assertFalse(r>150 and g<70 and b<70)
    def test_polish_shapes(self):
        t=markup.Text(self.p)
        i=''.join(c.letter for c in t.items).index('zgłoszenia')
        m=t.mark(self.p,(i,i+9),'color','#AD097C')
        with e.load(e.snapshot(self.data,[m])) as doc:
            self.assertEqual(doc[0].get_text(),self.p.get_text())
            self.assertEqual(len(doc[0].search_for('zgłoszenia')),1)
            self.assertTrue(doc[0].get_pixmap().width)
    def test_scan(self):
        with e.pdf.open() as doc:
            page=doc.new_page()
            page.insert_image(page.rect,pixmap=self.p.get_pixmap())
            self.assertIsNone(markup.Text(page).hit((50,50),True))
    def test_hidden(self):
        with e.pdf.open() as doc:
            page=doc.new_page()
            page.insert_text((50,50),'OCR',render_mode=3)
            t=markup.Text(page)
            if t.items:
                with self.assertRaises(ValueError):t.mark(page,(0,1),'color','#ff0000')
    def test_signed(self):
        mark=markup.Text(self.p).mark(self.p,(1,4),'highlight','#ffff00')
        data=fixture('noflags')
        with self.assertRaises(ValueError):e.snapshot(data,[mark])
        out=e.snapshot(data,[mark],consent=True)
        self.assertTrue(out.startswith(data))
        with e.load(out) as doc:
            p=doc[0]
            self.assertTrue(doc.reader98_report.locked)
            self.assertEqual(len(list(p.annots())),1)
    def test_field(self):
        m=e.Field(0,160,230,14,'Gdańsk',align='right',color='#0000ff',marker='#ffff00',underline=True,line_color='#ff0000')
        with e.load(e.snapshot(self.data,[m])) as doc:
            p=doc[0]
            self.assertTrue(p.search_for('Gdańsk'))
            self.assertTrue(any(x['fill']==(1,1,0) for x in p.get_drawings()))
            self.assertTrue(any(x['color']==(1,0,0) for x in p.get_drawings()))
    def test_gestures(self):
        class Controller(selection.SelectionTools):
            hit=reader.Reader.hit
            def change(self,marks,i):self.marks=marks
            def point(self,e):return e
            def allow_edit(self):return True
            def clipboard_clear(self):self.copied=''
            def clipboard_append(self,text):self.copied+=text
        app=Controller()
        app.page=0
        app.origin=(0,0)
        app.scale=1.5
        app.doc=self.d
        app.editor=None
        app.view=Mock()
        app.action=Mock()
        app.marker=app.line_color=app.color=Mock()
        app.marks=[]
        app.consent=False
        app.clear_range(True)
        t=app.page_text()
        def pt(i):return (t.items[i].rect.tl+t.items[i].rect.br)*.5
        app.begin_selection(*pt(0))
        app.extend_selection(pt(6),True)
        app.copy_text()
        self.assertEqual(app.copied,'CZYTNIK')
        app.paint_ink('highlight','#ffff00',False)
        app.paint_ink('highlight','#00ffff',False)
        self.assertEqual(len(app.marks),1)
        self.assertEqual(app.hit(*pt(1)),-1)
        app.paint_ink('underline','#0000ff',False)
        app.paint_ink('color','#ff0000',False)
        app.paint_ink('highlight','',False)
        self.assertEqual([m.kind for m in app.marks],['underline','color'])
        with e.load(e.snapshot(app.doc.tobytes(),app.marks)) as doc:self.assertIn('CZYTNIK',doc[0].get_text())

class Controls(unittest.TestCase):
    def test_palette(self):
        self.assertEqual(len(set(classic.PALETTE)),40)
        self.assertEqual(classic.components('#FFA012'),(255,160,18))
        self.assertEqual(classic.hexcode(classic.hsv(0,1,1)),'#ff0000')
        with self.assertRaises(ValueError):classic.components('abc')
    def test_file_picker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'Żółty folder').mkdir()
            for f in ('Z.PdF','A.PNG','B.jpeg','notes.txt'):(root/f).touch()
            files=file98.contents(root,('*.pdf','*.png','*.jpeg'))
            self.assertEqual({f[0] for f in files},{'Z.PdF','A.PNG','B.jpeg','Żółty folder'})
            self.assertEqual(file98.resolve_name(root,'plik próbny','.pdf'),root/'plik próbny.pdf')
            self.assertEqual(file98.resolve_name(root,'Żółty folder','.pdf'),root/'Żółty folder')
            self.assertEqual(file98.resolve_name(root,'"Z.PdF"','.pdf'),root/'Z.PdF')
            self.assertTrue(file98.matches('Dokument.pdf','Dokument.pdf'))
            self.assertFalse(file98.matches('Inny.pdf','Dokument.pdf'))
