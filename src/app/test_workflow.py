# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise merge event handlers, with UI widgets replaced on headless systems."""
from types import SimpleNamespace
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch,Mock
from PIL import Image
import previews as pv
import engine as eng

class Widget:
    ui=('Tahoma',-14)
    def __init__(self,*args,**kw):pass
    def __getattr__(self,key):return lambda *a,**kw:None
    def winfo_toplevel(self):return self
    def winfo_screenwidth(self):return 1366
    def winfo_screenheight(self):return 768
    def winfo_width(self):return 720
    def winfo_height(self):return 475
    def canvasy(self,y):return y
    def width(self):return 108
    def height(self):return 155

def gesture(drag,x,y,x2=None,y2=None):
    e=SimpleNamespace(x=x,y=y,state=0)
    drag.press(e)
    if x2 is not None:
        e=SimpleNamespace(x=x2,y=y2,state=0)
        drag.motion(e)
    drag.release(e)

class TestMergeEvents(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.pic=self.root/'obraz.png'
        Image.new('RGB',(22,16),'blue').save(self.pic)
        for name in ['A','B']:
            with eng.pdf.open() as d:
                for n in range(1,4):d.new_page().insert_text((20,30),name+str(n))
                (self.root/(name+'.pdf')).write_bytes(d.tobytes())
        mocks={key:Widget for key in ('Frame','Toplevel','Scrollbar','Button','Canvas','PhotoImage','Entry','Label')}
        for obj in [patch.multiple(pv.tk,**mocks),patch.object(pv.ui,'showinfo'),
                    patch.object(pv.ui,'showwarning',side_effect=AssertionError),
                    patch.object(pv.ui,'showerror',side_effect=AssertionError)]:
            obj.start()
            self.addCleanup(obj.stop)
    def dialog(self,images=False):
        root=SimpleNamespace(ui=Widget.ui,consent=False,path=None,action=Mock())
        dlg=pv.MergeDialog(root,[('Dokument PDF','*.pdf')],images)
        self.addCleanup(dlg.view.close)
        return dlg
    def paint(self,dlg):
        dlg.sheet.paint()
        while dlg.sheet.queue:dlg.sheet.next_image()
        self.assertEqual(len(dlg.sheet.on_screen),len(dlg.sheet.doc))
    def test_drag_and_save(self):
        dlg=self.dialog()
        with patch.object(pv.fd,'askopenfilenames',return_value=[self.root/'A.pdf',self.root/'B.pdf',self.pic]):dlg.add()
        self.paint(dlg)
        gesture(dlg.page_drag,270,45) # omit A2
        dlg.switch(True)
        self.paint(dlg)
        gesture(dlg.file_drag,56,30,56,100) # B,A,image
        self.assertTrue(dlg.result)
        self.paint(dlg)
        gesture(dlg.file_drag,56,30)
        self.assertFalse(dlg.result)
        self.paint(dlg)
        gesture(dlg.page_drag,90,45) # omit B1
        dlg.switch(True)
        self.paint(dlg)
        picture=dlg.sheet.on_screen[4]
        gesture(dlg.page_drag,90,250,270,45) # image -> second
        self.paint(dlg)
        self.assertIs(picture,dlg.sheet.on_screen[1])
        gesture(dlg.page_drag,630,45,450,45) # A1 before B3
        self.paint(dlg)
        path=self.root/'gotowe.pdf'
        with patch.object(pv.fd,'asksaveasfilename',return_value=str(path)):dlg.run()
        with eng.load(path.read_bytes()) as d:
            self.assertEqual([p.get_text().strip() for p in d],['B2','','A1','B3','A3'])
            self.assertTrue(d[1].get_images())
    def test_photo(self):
        dlg=self.dialog(True)
        with patch.object(pv.fd,'askopenfilenames',return_value=[self.pic]):dlg.add()
        self.assertTrue(dlg.result)
        self.paint(dlg)
        dlg.exclude()
        self.assertFalse(dlg.plan.order)
        dlg.switch(False)
        dlg.choose(True)
        dlg.switch(True)
        self.paint(dlg)
        self.assertEqual(len(dlg.plan.order),1)
        dlg.shift(0)
        self.assertFalse(dlg.plan.order)
        self.assertFalse(dlg.files)
