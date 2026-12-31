# SPDX-License-Identifier: AGPL-3.0-or-later
import sys, shutil, struct, subprocess, zipfile, hashlib
from pathlib import Path, PureWindowsPath
from shutil import copyfile as cp, copytree
sys.path.insert(0,'src/app')
import integration as win
stage=Path('stage')
dl=Path('downloads')
r=stage/'runtime'
s=stage/'Source'
a=stage/'app'
for d in [r,s,a]:
    if d.exists():shutil.rmtree(d)
s.mkdir(parents=True)
copytree('src/app',a,ignore=shutil.ignore_patterns('test_*.py','*.pyc','__pycache__'))
cp('pm_start.py',a/'pm_start.py')
cp(a/'assets'/win.DOC_ICON,stage/win.DOC_ICON)
def text(path,body):
    path.write_text(body,encoding='utf-8-sig',newline='\r\n')
def unpack(name,path):
    with zipfile.ZipFile(dl/name) as z:z.extractall(path)
unpack('python-3.13.17-embed-amd64.zip',r)
(r/'python313._pth').write_bytes(b'python313.zip\r\n.\r\nLib\r\nLib\\site-packages\r\n..\\app\r\n')
for f in Path('tkrun/DLLs').glob('*'):cp(f,r/f.name)
copytree('tkrun/Lib/tkinter',r/'Lib/tkinter')
for t in ('tcl8','tcl8.6','tk8.6'):copytree('tkrun/tcl/'+t,r/'tcl'/t)
cp(dl/'tcl-license.terms',r/'tcl/tcl8.6/license.terms')
cp('vc/msvcp140.dll_amd64',r/'msvcp140.dll')
for f in ('pymupdf-1.28.2-cp310-abi3-win_amd64.whl','pillow-13.0.0-cp313-cp313-win_amd64.whl','fonttools-4.69.1-py3-none-any.whl'):
    unpack(f,r/'Lib/site-packages')
for f in ('mupdf-1.28.2.tar.xz','pymupdf-1.28.2.tar.xz','launcher.c','check.c','launcher.rc','compile.sh','pm_start.py','prepare.py','sources.py','setup.nsi','BUILD.txt','SHA256.txt'):
    if Path(f).is_file():cp(f,s/f)
for f in [*Path('src/app').glob('test_*.py'),Path('src/resources.py'),Path('src/monitor.py')]:cp(f,s/f.name)
subprocess.run(['convert',str(a/'assets/header.png'),'-resize','150x57','-background','#010a07','-gravity','center','-extent','150x57','-alpha','off','-type','TrueColor','BMP3:banner.bmp'],check=True)
# Use original icon directory entries without resizing or changing the artwork.
blob=(a/'assets/PDFMatrix.ico').read_bytes()
count=struct.unpack_from('<H',blob,4)[0]
entries=[blob[6+16*i:22+16*i] for i in range(count) if blob[6+16*i] in [16,32,48,64]]
head=struct.pack('<HHH',0,1,len(entries))
body=b''
for e in entries:
    size,at=struct.unpack_from('<II',e,8)
    head+=e[:12]+struct.pack('<I',6+16*len(entries)+len(body))
    body+=blob[at:at+size]
Path('setup.ico').write_bytes(head+body)
files=sorted((p for p in stage.rglob('*') if p.is_file()))
def path(p):
    return '$INSTDIR\\'+str(PureWindowsPath(p.relative_to(stage)))
assert all('"' not in path(p) and '$' not in p.as_posix() for p in files)
text(Path('remove.nsh'),''.join('Delete "'+path(p)+'"\n' for p in files)+''.join('RMDir "'+path(d)+'"\n' for d in sorted((p for p in stage.rglob('*') if p.is_dir()),reverse=True)))
size=sum(p.stat().st_size for p in files)//1024
print('Files',len(files),'KiB',size,'max relative path',max(len(str(p.relative_to(stage))) for p in files))
lines=[]
for k,n,v in win.entries(PureWindowsPath('$INSTDIR')):
    if n=='Publisher':v='Artur Bogacz'
    if n=='UninstallString':v='"$INSTDIR\\Uninstall.exe"'
    if v is None:v=''
    cmd='WriteRegDWORD' if isinstance(v,int) else 'WriteRegStr'
    lines.append(f"{cmd} SHCTX '{k}' '{n}' '{v}'")
lines.append(f"WriteRegDWORD SHCTX '{win.UNINST}' 'EstimatedSize' {size}")
text(Path('register.nsh'),'\n'.join(lines)+'\n')
subprocess.run(['convert',str(a/'assets/crt48.png'),'-sample','96x96','-background','#10201a','-gravity','center','-extent','164x314','-alpha','off','-type','TrueColor','BMP3:monitor.bmp'],check=True)
