# SPDX-License-Identifier: AGPL-3.0-or-later
"""Regression checks for drag boundaries, OCR and the two stateful menu commands."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from zipfile import ZipFile
from xml.etree import ElementTree
import tkinter as tk
import classic,engine as eng,markup,selection,scantext,exports
from engine import pdf

class Headless(selection.SelectionTools):
    def __init__(self,doc):
        self.doc=doc
        self.origin=(12,12)
        self.page=0
        self.scale=1.5
        self.action=Mock()
        self.view=Mock()
        self.view.cget.return_value='arrow'
        self.editor=None
        self.clear_range(True)
    def finish(self):return True
    def toggle_off(self):self.clear_range()
    def point(self,e):return e
    def clipboard_clear(self):self.copied=''
    def clipboard_append(self,text):self.copied+=text
    def drag(self,a,b):
        self.clear_range()
        self.begin_selection(*a)
        self.extend_selection(b,True)
        if self.span is not None:
            self.copy_text()
            return self.copied

class Gestures(unittest.TestCase):
    def setUp(self):
        doc=pdf.open()
        self.addCleanup(doc.close)
        page=doc.new_page()
        page.insert_text((50,64),'Lorem ipsum',fontsize=12)
        page.insert_text((50,79),'Drugi bardzo dlugi wiersz tekstu',fontsize=12)
        self.g=Headless(doc)
    def test_from_margin_both_directions(self):
        for a,b in [((35,60),(151,60)),((151,60),(35,60)),((51,60),(151,60))]:
            self.assertEqual(self.g.drag(a,b),'Lorem ipsum')
            self.assertIsNone(self.g.anchor)
            self.assertEqual(self.g.view.create_polygon.call_args.kwargs['fill'],'#00994d')
    def test_multiline(self):
        self.assertEqual(self.g.drag((255,75),(36,59)),'Lorem ipsum\nDrugi bardzo dlugi wiersz tekstu')
    def test_click_whitespace_and_one_letter(self):
        self.assertIsNone(self.g.drag((25,60),(27,60)))
        self.assertIsNone(self.g.drag((51,60),(51,60)))
        self.assertEqual(self.g.drag((51,60),(54,60)),'L')
    def test_drag_after_double_click(self):
        self.g.begin_selection(53,61,word=True,drag_word=True)
        self.g.copy_text()
        self.assertEqual(self.g.copied,'Lorem')
        self.g.extend_selection((96,60),True)
        self.g.copy_text()
        self.assertEqual(self.g.copied,'Lorem ipsum')
    def test_rotation_and_native_text(self):
        with patch.object(scantext,'recognize',side_effect=AssertionError):
            for angle in [0,90,180,270]:
                page=self.g.doc[0]
                page.set_rotation(angle)
                self.g.clear_range(True)
                self.assertEqual(self.g.drag(pdf.Point(36,60)*page.rotation_matrix,
                                             pdf.Point(170,60)*page.rotation_matrix),'Lorem ipsum')
    def test_menu_uses_native_indicator_column(self):
        interpreter=tk.Tcl()
        for title in ['Panel stron','Maszyna do pisania']:
            with self.subTest(title=title):
                var=tk.BooleanVar(master=interpreter,value=True)
                menu=Mock()
                menu.index.return_value=0
                action=Mock()
                index=classic.menu_toggle(menu,title,var,action)
                self.assertEqual(index,0)
                menu.add_checkbutton.assert_called_once()
                options=menu.add_checkbutton.call_args.kwargs
                self.assertEqual(options['label'],title)
                self.assertIs(options['command'],action)
                self.assertIs(options['variable'],var)
                self.assertTrue(options['indicatoron'])
                for key in ('image','selectimage','bitmap','compound','hidemargin'):
                    self.assertNotIn(key,options)
                # Changes from the toolbar must never reconfigure label geometry.
                for state in (False,True,False):
                    var.set(state)
                    self.assertEqual(options['variable'].get(),state)
                menu.entryconfigure.assert_not_called()

    def test_menu_check_contrast(self):
        menu=Mock()
        classic.menu_toggle(menu,'Panel stron',Mock(),Mock())
        options=menu.add_checkbutton.call_args.kwargs
        self.assertEqual(options['selectcolor'],'#000000')
        self.assertNotEqual(options['selectcolor'],classic.ui.BG)
        self.assertEqual(options['activeforeground'],'#ffffff')
        self.assertEqual(options['activebackground'],classic.ui.NAVY)

def image_page():
    with pdf.open() as src,pdf.open() as dst:
        page=src.new_page(width=360,height=140)
        page.insert_text((20,54),'Karta testowa PDF',fontsize=25)
        page.insert_text((20,98),'Dokument numer 123',fontsize=19)
        other=dst.new_page(width=360,height=140)
        other.insert_image(other.rect,pixmap=page.get_pixmap(dpi=200))
        return dst.tobytes()

class Scans(unittest.TestCase):
    def test_auto_and_cache(self):
        raw=image_page()
        with eng.load(raw) as d:
            g=Headless(d)
            self.assertEqual(d[0].get_text(),'')
            self.assertIn('Karta',g.drag((12,44),(256,44)))
            self.assertTrue(g.page_text().ocr)
            self.assertTrue(scantext.cached(d,0).search('Karta',quads=False))
            self.assertFalse(d.is_dirty)
            g.clear_range(True)
            with patch.object(scantext,'recognize',side_effect=AssertionError):
                g.select_page_text()
                g.copy_text()
                self.assertIn('123',g.copied)
            mark=g.textmap.mark(d[0],g.span,'highlight','#ffff00')
            with self.assertRaises(ValueError):g.textmap.mark(d[0],g.span,'color','#ff0000')
            with eng.load(eng.snapshot(raw,[mark])) as updated:
                page=updated[0]
                self.assertEqual(page.first_annot.type[1],'Highlight')
            self.assertFalse(d.is_dirty)
        with eng.load(raw) as other:self.assertIsNone(scantext.cached(other,0))
    def test_restricted(self):
        page=Mock()
        page.parent.permissions=0
        with self.assertRaises(ValueError):scantext.recognize(page)
        page.get_textpage_ocr.assert_not_called()
    def test_manual(self):
        with eng.load(image_page()) as d:
            d[0].insert_text((24,122),'Footer',fontsize=9)
            g=Headless(d)
            self.assertFalse(g.page_text().ocr)
            g.recognize_page()
            g.copy_text()
            self.assertIn('Karta',g.copied)
    def test_export(self):
        raw=image_page()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'ocr.docx'
            self.assertEqual(exports.word(raw,[0],out,ocr=True),0)
            with ZipFile(out) as z:
                self.assertIn('Karta',''.join(ElementTree.fromstring(z.read('word/document.xml')).itertext()))
                self.assertFalse(any('media/' in n for n in z.namelist()))
            with patch.object(scantext,'recognize',side_effect=ValueError('no text')):
                self.assertEqual(exports.word(raw,[0],Path(tmp)/'fallback.docx',ocr=True),1)
