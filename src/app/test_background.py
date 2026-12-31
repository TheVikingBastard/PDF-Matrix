# SPDX-License-Identifier: AGPL-3.0-or-later
"""Interaction and process regression tests. No real clipboard or user documents."""
from types import SimpleNamespace
import time,unittest
from unittest.mock import Mock,patch
import engine,scantext
from test_selection_ocr import Headless,image_page

class Events(Headless):
    _async_ocr=True
    def __init__(self,doc):
        self.queue={}
        self.serial=0
        self.type_mode=Mock()
        self.type_mode.get.return_value=False
        super().__init__(doc)
    def after(self,delay,fn):
        self.serial+=1
        self.queue[self.serial]=fn
        return self.serial
    def after_cancel(self,n):self.queue.pop(n,None)
    def flush(self):
        end=time.monotonic()+15
        while self.queue:
            if time.monotonic()>end:raise AssertionError('OCR timeout')
            fn=self.queue.pop(min(self.queue))
            fn()
            if self.queue:time.sleep(.02)

class Background(unittest.TestCase):
    def setUp(self):
        doc=engine.load(image_page())
        self.addCleanup(doc.close)
        self.g=Events(doc)
        self.addCleanup(self.g.stop_scan)
    def test_drag_copy_while_worker_runs(self):
        g=self.g
        with patch.object(scantext,'recognize',side_effect=AssertionError):
            g.warm_scan()
            self.assertIsNotNone(g._job)
            g.begin_selection(13,44)
            g.extend_selection((240,44),True)
            g.copy_text()
            self.assertFalse(hasattr(g,'copied'))
            g.flush()
            self.assertIn('Karta',g.copied)
            self.assertTrue(scantext.cached(g.doc,0).search('Karta',quads=False))
            self.assertFalse(g.doc.is_dirty)
    def test_cancel_pending_copy(self):
        g=self.g
        g.select_page_text()
        g.copy_text()
        g.clear_range()
        g.flush()
        self.assertIsNone(g.span)
        self.assertFalse(hasattr(g,'copied'))
    def test_navigation_cancels_worker(self):
        g=self.g
        g.warm_scan()
        g.clear_range(True)
        self.assertIsNone(g._job)
        self.assertFalse(g.queue)
        self.assertIsNone(g.textmap)
    def test_fallback(self):
        with patch.object(scantext,'ScanJob',side_effect=OSError):
            self.g.select_page_text()
            self.g.copy_text()
            self.assertIn('Karta',self.g.copied)
    def test_no_repainting_unchanged_lines(self):
        g=self.g
        with engine.pdf.open() as doc:
            p=doc.new_page()
            for y in [65,90,115]:p.insert_text((55,y),'Text sample words')
            g.doc=doc
            g.begin_selection(55,60)
            g.extend_selection((86,110))
            self.assertEqual(g.view.create_polygon.call_count,3)
            g.view.delete.reset_mock()
            g.extend_selection((122,110))
            self.assertEqual(g.view.create_polygon.call_count,3)
            g.view.coords.assert_called_once()
            g.view.delete.assert_not_called()
            g.extend_selection((72,85),True)
            g.view.delete.assert_called_once()
            g.copy_text()
            self.assertEqual(g.textmap.count(*g.span),len(g.copied))
            self.assertEqual(g.copied,g.textmap.fragment(*g.span)[0])
    def test_coalesce_and_release(self):
        g=self.g
        g.view.winfo_height.return_value=200
        g.view.winfo_width.return_value=200
        g.anchor=0
        g.extend_selection=Mock()
        for x in range(90):g.drag_range(SimpleNamespace(x=x,y=21))
        self.assertEqual(len(g.queue),1)
        g.flush()
        self.assertEqual(g.extend_selection.call_args.args[0].x,89)
        g.drag_range(SimpleNamespace(x=1,y=12))
        g.stop_range()
        self.assertFalse(g.queue)
