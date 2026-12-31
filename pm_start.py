# SPDX-License-Identifier: AGPL-3.0-or-later
import sys, os, ctypes, traceback
from pathlib import Path

def run():
    try:
        folder = Path(__file__).resolve().parent.parent
        runtime = folder/'runtime'
        sys.argv[0] = str(folder/'PDFMatrix.exe')
        if sys.argv[1:] == ['--uninstall']:
            os.startfile(str(folder/'Uninstall.exe'))
            return
        os.environ['TCL_LIBRARY'] = str(runtime/'tcl'/'tcl8.6')
        os.environ['TK_LIBRARY'] = str(runtime/'tcl'/'tk8.6')
        os.environ.pop('TCLLIBPATH', None)
        import multiprocessing
        multiprocessing.set_executable(str(runtime/'pythonw.exe'))
        import reader
        reader.main()
    except Exception:
        ctypes.windll.user32.MessageBoxW(None,traceback.format_exc()[-1500:],'PDF Matrix 3.14',16)
        raise SystemExit(1)
