# SPDX-License-Identifier: AGPL-3.0-or-later
"""Per-user Windows shell integration. No changes to UserChoice or HKLM."""
import ctypes,os,sys,subprocess
from pathlib import Path
if sys.platform=='win32':import winreg as reg

APP='PDFMatrix'
TITLE='PDF Matrix 3.14'
PROG='PDFMatrix.Document'
EXE=APP+'.exe'
DOC_ICON='PDFDocument.ico'
META='pdfmatrix-3.14.files'
CLASSES=r'Software\Classes'
DOC=CLASSES+'\\'+PROG
OPEN=CLASSES+r'\Applications\PDFMatrix.exe'
CAP=r'Software\PDFMatrix\Capabilities'
LIST=r'Software\RegisteredApplications'
WITH=CLASSES+r'\.pdf\OpenWithProgids'
UNINST=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\PDFMatrix'
def target():
    return Path(os.environ['LOCALAPPDATA'])/'Programs'/APP

def entries(folder):
    exe=folder/EXE
    command=f'"{exe}" "%1"'
    icon=f'"{exe}",0'
    document_icon=f'"{folder/DOC_ICON}",0'
    return [
        (DOC,'','Dokument PDF'),(DOC,'FriendlyTypeName','Dokument PDF'),
        (DOC+r'\DefaultIcon','',document_icon),
        (DOC+r'\shell\open\command','',command),
        (DOC+r'\Application','ApplicationName',TITLE),
        (DOC+r'\Application','ApplicationIcon',icon),
        (OPEN,'FriendlyAppName',TITLE),(OPEN+r'\SupportedTypes','.pdf',''),
        (OPEN+r'\DefaultIcon','',document_icon),
        (OPEN+r'\Application','ApplicationName',TITLE),
        (OPEN+r'\Application','ApplicationIcon',icon),
        (OPEN+r'\shell\open\command','',command),
        (CAP,'ApplicationName',TITLE),(CAP,'ApplicationIcon',icon),
        (CAP,'ApplicationDescription','Otwieranie, wypełnianie i łączenie dokumentów PDF.'),
        (CAP+r'\FileAssociations','.pdf',PROG),(LIST,APP,CAP),(WITH,PROG,None),
        (UNINST,'DisplayName',TITLE),(UNINST,'DisplayVersion','3.14'),
        (UNINST,'Publisher','Win98 Reborn'),(UNINST,'DisplayIcon',icon),
        (UNINST,'InstallLocation',str(folder)),(UNINST,'NoModify',1),(UNINST,'NoRepair',1),
        (UNINST,'UninstallString',f'"{exe}" --uninstall')]
def notify():
    ctypes.windll.shell32.SHChangeNotify(0x08000000,0,None,None)
def check_free(folder):
    if folder.exists():
        raise FileExistsError('Folder docelowy już istnieje. Jeśli program jest zainstalowany, zamknij go i odinstaluj w Ustawieniach Windows przed ponowną instalacją.')
    for path,name,_ in entries(folder):
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER,path) as k:reg.QueryValueEx(k,name)
        except FileNotFoundError:continue
        raise FileExistsError('Istnieje już rejestracja PDF Matrix. Nie zastąpiono jej.')
def register(folder):
    for path,name,value in entries(folder):
        with reg.CreateKey(reg.HKEY_CURRENT_USER,path) as k:
            typ=reg.REG_NONE if value is None else reg.REG_DWORD if isinstance(value,int) else reg.REG_SZ
            reg.SetValueEx(k,name,0,typ,b'' if value is None else value)
    notify()
def unregister(folder):
    keys=set()
    for path,name,value in reversed(entries(folder)):
        keys.add(path)
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER,path,0,reg.KEY_READ|reg.KEY_SET_VALUE) as k:
                if reg.QueryValueEx(k,name)[0] in ([None,b''] if value is None else [value]):reg.DeleteValue(k,name)
        except FileNotFoundError:pass
    for path in sorted(keys,key=len,reverse=True):
        while any(path==prefix or path.startswith(prefix+'\\') for prefix in (DOC,OPEN,CAP,UNINST)):
            try:
                with reg.OpenKey(reg.HKEY_CURRENT_USER,path) as k:
                    if any(reg.QueryInfoKey(k)[:2]):break
                reg.DeleteKey(reg.HKEY_CURRENT_USER,path)
            except FileNotFoundError:pass
            path=path.rsplit('\\',1)[0]
    notify()
def powershell():
    return [str(Path(os.environ['SystemRoot'])/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'),
            '-NoLogo','-NoProfile','-NonInteractive','-Command']
def shortcuts(folder,mode):
    script="""
$ErrorActionPreference='Stop'
$ws=New-Object -ComObject WScript.Shell
foreach ($where in @('Programs','Desktop')) {
  if ($env:MATRIX_OP -eq 'start' -and $where -eq 'Desktop') {continue}
  $file=Join-Path ($ws.SpecialFolders.Item($where)) 'PDF Matrix 3.14.lnk'
  if (Test-Path -LiteralPath $file) {
    $old=$ws.CreateShortcut($file)
    if ($old.TargetPath -ne $env:MATRIX_APP) {
      if ($env:MATRIX_OP -eq 'remove') {continue}
      throw 'Skrót o tej nazwie wskazuje już inny program.'
    }
  }
  if ($env:MATRIX_OP -eq 'remove') {
    if (Test-Path -LiteralPath $file) {Remove-Item -LiteralPath $file}
  } else {
    $lnk=$ws.CreateShortcut($file)
    $lnk.TargetPath=$env:MATRIX_APP
    $lnk.WorkingDirectory=Split-Path -Parent $env:MATRIX_APP
    $lnk.IconLocation=$env:MATRIX_APP+',0'
    $lnk.Description='PDF Matrix 3.14'
    $lnk.Save()
  }
}
"""
    result=subprocess.run(powershell()+[script],env=dict(os.environ,MATRIX_APP=str(folder/EXE),MATRIX_OP=mode),
               capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=45)
    if result.returncode:raise OSError('Windows nie utworzył lub nie usunął skrótu. Sprawdź dostęp do menu Start i pulpitu.')
def manifest(folder):
    names=[str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()]
    (folder/META).write_text('\n'.join(sorted(names)),encoding='utf-8-sig')

def uninstall():
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk()
    root.withdraw()
    directory=target()
    try:
        if not (directory/META).is_file() or Path(sys.executable).resolve()!=(directory/EXE).resolve():
            raise OSError('Nie znaleziono plików instalacji.')
        if not messagebox.askyesno(TITLE,'Czy odinstalować PDF Matrix 3.14 i usunąć jego skróty? Dokumenty zostaną zachowane.',parent=root):return
        # The cleanup process waits for the windowed EXE to exit. Delete only listed files.
        script=r"""
$ErrorActionPreference='Stop'
$folder=$env:MATRIX_DIR
$pidToWait=[int]$env:MATRIX_PID
if (Get-Process -Id $pidToWait -ErrorAction SilentlyContinue) {
    Wait-Process -Id $pidToWait -Timeout 120 -ErrorAction SilentlyContinue
}
if (-not (Test-Path -LiteralPath $env:MATRIX_READY)) {exit 1}
$manifest=Join-Path $folder 'pdfmatrix-3.14.files'
$dirs=@{}
foreach ($part in (Get-Content -LiteralPath $manifest -Encoding UTF8)) {
    if (!$part -or $part.Contains('..') -or [IO.Path]::IsPathRooted($part) -or $part.Contains(':')) {continue}
    $name=Join-Path $folder $part
    $dir=Split-Path -Parent $name
    $ok=$true
    while ($dir -ne $folder) {
       if (!$dir -or !(Test-Path -LiteralPath $dir) -or ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {$ok=$false; break}
       $dirs[$dir]=1
       $dir=Split-Path -Parent $dir
    }
    if ($ok -and (Test-Path -LiteralPath $name -PathType Leaf)) {Remove-Item -LiteralPath $name -Force}
}
foreach ($d in ($dirs.Keys | Sort-Object Length -Descending)) {
    try {[IO.Directory]::Delete($d,$false)} catch {}
}
Remove-Item -LiteralPath $manifest
Remove-Item -LiteralPath $env:MATRIX_READY
try {[IO.Directory]::Delete($folder,$false)} catch {}
"""
        import uuid
        ready=directory/('remove-'+uuid.uuid4().hex)
        check=subprocess.run(powershell()+["if (Get-Process PDFMatrix -ErrorAction SilentlyContinue | Where-Object {$_.Id -ne "+str(os.getpid())+" -and $_.Path -eq $env:MATRIX_APP}) {exit 1}"],
            env=dict(os.environ,MATRIX_APP=str(directory/EXE)),creationflags=subprocess.CREATE_NO_WINDOW)
        if check.returncode:raise OSError('Zamknij pozostałe okna programu i spróbuj ponownie.')
        subprocess.Popen(powershell()+[script],cwd=os.environ['TEMP'],creationflags=subprocess.CREATE_NO_WINDOW,
                         env=dict(os.environ,MATRIX_DIR=str(directory),MATRIX_READY=str(ready),MATRIX_PID=str(os.getpid())))
        shortcuts(directory,'remove')
        unregister(directory)
        ready.touch(exist_ok=False)
    except Exception as exc:messagebox.showerror(TITLE,str(exc),parent=root)
    finally:root.destroy()
