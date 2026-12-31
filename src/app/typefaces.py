# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local font discovery, including per-user fonts and individual TTC/OTC faces."""
from functools import lru_cache
from pathlib import Path
from io import BytesIO
import os,struct
from fontTools.ttLib import TTFont

def installed():
    roots=[]
    paths=set()
    if os.name=='nt':
        import winreg
        roots=[Path(os.getenv('WINDIR','C:/Windows'))/'Fonts',
               Path(os.getenv('LOCALAPPDATA',str(Path.home()/'AppData/Local')))/'Microsoft/Windows/Fonts']
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts') as key:
                    for idx in range(winreg.QueryInfoKey(key)[1]):
                        raw=winreg.EnumValue(key,idx)[1]
                        if isinstance(raw,str):
                            p=Path(os.path.expandvars(raw))
                            if p.is_absolute() and p.drive and not str(p).startswith('\\\\'):paths.add(p)
            except OSError:pass
    else:
        roots=[Path('/usr/share/fonts'),Path.home()/'.fonts',Path.home()/'.local/share/fonts']
    for root in roots:
        try:
            if root.is_dir():paths.update(root.iterdir() if os.name=='nt' else root.rglob('*'))
        except OSError:pass
    return sorted((p for p in paths if p.suffix.lower() in ('.otf','.ttf','.ttc','.otc')),key=lambda p:str(p).casefold())

def faces(path):
    with path.open('rb') as f:
        header=f.read(12)
    is_collection=header[:4]==b'ttcf'
    count=struct.unpack('>I',header[8:12])[0] if is_collection else 1
    for i in range(min(count,512)):
        with TTFont(path,fontNumber=i,lazy=True,recalcTimestamp=False) as ft:
            if 'name' not in ft or 'OS/2' not in ft:continue
            if 'glyf' not in ft and 'CFF ' not in ft:continue
            if any(k in ft for k in ('CBDT','sbix','COLR','SVG ')):continue
            os2=ft['OS/2']
            if os2.fsType & (0x0002|0x0200):continue
            family=ft['name'].getDebugName(1) or ft['name'].getBestFamilyName()
            if not family or not family.strip() or family.startswith('@'):continue
            style=os2.fsSelection
            bits=int(bool(style&32))+2*int(bool(style&513))
            if not bits and not style&64:
                bits=ft['head'].macStyle&3
            yield family.strip(),bits,((str(path),i) if is_collection else str(path))

def discover(paths=None):
    families={}
    for path in (installed() if paths is None else paths):
        try:
            for name,bits,source in faces(Path(path)):
                variants=families.setdefault(name,[None]*4)
                if variants[bits] is None:variants[bits]=source
        except Exception:continue
    for variants in families.values():
        if not variants[0]:variants[0]=next(v for v in variants if v)
    return families

@lru_cache(maxsize=6)
def font_bytes(source):
    if not isinstance(source,tuple):return Path(source).read_bytes()
    with TTFont(source[0],fontNumber=source[1],recalcTimestamp=False) as ft:
        data=BytesIO()
        ft.save(data)
        return data.getvalue()

