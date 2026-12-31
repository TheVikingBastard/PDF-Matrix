# SPDX-License-Identifier: AGPL-3.0-or-later
import re, unittest
from unittest.mock import Mock,patch
import reader

class StartupPosition(unittest.TestCase):
    def assert_centered(self,area,frame):
        win=Mock()
        reader._place_reader(win,area,frame)
        w,h,x,y=map(int,re.findall(r'\d+',win.geometry.call_args.args[0]))
        l,t,r,b=area
        self.assertGreaterEqual(x,l)
        self.assertGreaterEqual(y,t)
        self.assertIn((r-x-w-frame[0])-(x-l),(0,1))
        self.assertIn((b-y-h-frame[1])-(y-t),(0,1))
        return w,h
    def test_primary_tv(self):
        self.assertEqual(self.assert_centered((0,0,3840,2112),(18,77)),(1170,845))
    def test_laptop(self):
        self.assert_centered((0,0,1366,728),(14,56))
    def test_small(self):
        self.assert_centered((0,0,800,540),(14,56))
    def test_side_and_top(self):
        self.assert_centered((62,0,1920,1080),(16,58))
        self.assert_centered((0,45,1920,1080),(16,58))
    def test_native(self):
        win=Mock()
        api=Mock()
        def work(code,zero,rect,flags):
            self.assertEqual(code,0x30)
            r=rect._obj
            r.left,r.top,r.right,r.bottom=0,30,1920,1080
            return 1
        def adjust(rect,*args):
            r=rect._obj
            r.left,r.top,r.right,r.bottom=-8,-50,8,8
            return 1
        api.SystemParametersInfoW.side_effect=work
        api.AdjustWindowRectEx.side_effect=adjust
        with patch.object(reader.sys,'platform','win32'),patch.object(reader.windowicon,'_user32',return_value=api):
            self.assertEqual(reader._startup_bounds(win),((0,30,1920,1080),(16,58)))
    def test_actual_frame(self):
        win=Mock()
        win.state.return_value='normal'
        win.winfo_width.return_value=1170
        win.winfo_height.return_value=845
        api=Mock()
        api.GetAncestor.return_value=12345
        def rect(hwnd,result):
            r=result._obj
            r.left,r.top,r.right,r.bottom=320,75,1500,968
            return 1
        api.GetWindowRect.side_effect=rect
        with patch.object(reader.sys,'platform','win32'),patch.object(reader.windowicon,'_user32',return_value=api):
            reader._refine_startup(win,(0,0,1920,1040),(16,58))
        win.geometry.assert_called_once_with('1170x845+370+73')
    def test_maximized(self):
        win=Mock()
        win.state.return_value='zoomed'
        with patch.object(reader.sys,'platform','win32'):
            reader._refine_startup(win,(0,0,1920,1040),(16,58))
        win.geometry.assert_not_called()
