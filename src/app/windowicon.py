# SPDX-License-Identifier: AGPL-3.0-or-later
"""Keep the program's CRT on Tk windows, including the source launcher."""
import ctypes as c
from functools import lru_cache
from pathlib import Path
import sys
import tkinter as tk

ASSETS=Path(__file__).resolve().parent/'assets'
WM_SETICON,WM_GETICON=0x0080,0x007f
GA_ROOT,IMAGE_ICON,LR_LOADFROMFILE=2,1,0x10

@lru_cache(maxsize=1)
def _user32():
    api=c.WinDLL('user32',use_last_error=True)
    api.GetAncestor.argtypes=[c.c_void_p,c.c_uint]
    api.GetAncestor.restype=c.c_void_p
    api.LoadImageW.argtypes=[c.c_void_p,c.c_wchar_p,c.c_uint,c.c_int,c.c_int,c.c_uint]
    api.LoadImageW.restype=c.c_void_p
    api.GetSystemMetrics.argtypes=[c.c_int]
    api.GetSystemMetrics.restype=c.c_int
    api.SendMessageW.argtypes=[c.c_void_p,c.c_uint,c.c_size_t,c.c_ssize_t]
    api.SendMessageW.restype=c.c_ssize_t
    return api

# Shared for the lifetime of the GUI. Tk owns its own original icon handles.
@lru_cache(maxsize=None)
def _load(api,width,height):
    handle=api.LoadImageW(None,str(ASSETS/'PDFMatrix.ico'),IMAGE_ICON,width,height,LR_LOADFROMFILE)
    if not handle:raise OSError('Nie udało się odczytać ikony programu.')
    return handle

def apply_native(window,api):
    # winfo_id is normally the child of the native Windows title bar wrapper.
    hwnd=api.GetAncestor(window.winfo_id(),GA_ROOT)
    if not hwnd:return False
    ok=True
    for kind,x,y,fallback in ((0,49,50,16),(1,11,12,32)):
        handle=_load(api,api.GetSystemMetrics(x) or fallback,api.GetSystemMetrics(y) or fallback)
        if api.SendMessageW(hwnd,WM_GETICON,kind,0)!=handle:
            api.SendMessageW(hwnd,WM_SETICON,kind,handle)
            if api.SendMessageW(hwnd,WM_GETICON,kind,0)!=handle:ok=False
    return ok

def attach(window,default=True):
    if default:
        window._crt_images=[tk.PhotoImage(master=window,file=str(ASSETS/f'crt{n}.png'))
                            for n in (16,32,48,64)]
        window.iconphoto(True,*window._crt_images)
    if sys.platform!='win32':return
    def refresh():
        try:
            if window.winfo_exists():apply_native(window,_user32())
        except (OSError,tk.TclError):
            pass  # The Tk icon remains available.
    def mapped(event):
        if event.widget is window:
            refresh()
            window.after_idle(refresh)
    window.bind('<Map>',mapped,add='+')
    window.after_idle(refresh)
