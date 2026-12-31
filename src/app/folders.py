# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compact directory picker for the PNG exporter."""
import os
from pathlib import Path
import tkinter as tk
from icons import icon
import dialogs as ui

def shortcuts():
    home=Path.home()
    result={'Pulpit':home/'Desktop','Dokumenty':home/'Documents','Pobrane':home/'Downloads'}
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as k:
                for label,key in [('Pulpit','Desktop'),('Dokumenty','Personal'),('Pobrane','{374DE290-123F-4565-9164-39C4925E467B}')]:
                    try:result[label]=Path(os.path.expandvars(winreg.QueryValueEx(k,key)[0]))
                    except OSError:pass
        except OSError:pass
    return {k:v for k,v in result.items() if v.is_dir()}

def drives():
    if os.name=='nt':
        import ctypes
        bits=ctypes.windll.kernel32.GetLogicalDrives()
        return [Path(chr(i+65)+':'+os.sep) for i in range(26) if bits & (1<<i)]
    return [Path('/')]

def destination(text,current):
    text=os.path.expandvars(text.strip().strip('"'))
    if not text:raise ValueError('Wskaż folder.')
    candidate=Path(text).expanduser()
    if not candidate.is_absolute():candidate=current/candidate
    if not candidate.is_dir():raise ValueError('Taki folder nie istnieje lub jest niedostępny.')
    return candidate.resolve()

def subfolders(folder):
    result=[]
    with os.scandir(folder) as entries:
        for entry in entries:
            try:
                if entry.is_dir():result.append(entry.name)
            except OSError:continue
    return sorted(result,key=str.casefold)

def create_folder(parent,name):
    name=name.strip()
    if (not name or name.endswith('.') or name in ('.','..') or
        any(x in name for x in '<>:"/\\|?*') or any(ord(x)<32 for x in name)):
        raise ValueError('Podaj nazwę nowego folderu bez ścieżki.')
    child=parent/name
    child.mkdir()
    return child

def choose(parent,initial,stem):
    d=ui.window(parent,'Wybierz folder dla obrazów PNG')
    places=shortcuts()
    current=Path.home()
    result=None
    path=tk.StringVar(d)
    top=tk.Frame(d)
    top.pack(fill='x',padx=9,pady=(10,6))
    tk.Label(top,text='Folder',font=d.ui).pack(side='left',padx=(1,7))
    go=tk.Button(top,text='Idź',command=lambda:typed(),font=d.ui,width=5)
    go.pack(side='right',padx=(5,0))
    field=tk.Entry(top,bg='white',font=d.ui,textvariable=path,width=48,exportselection=False)
    field.pack(side='left',fill='x',expand=True)
    main=tk.Frame(d)
    main.pack(fill='both',expand=True,padx=9)
    side=tk.Frame(main)
    side.pack(side='left',fill='y',padx=(0,8))
    def jump(title,fn):
        tk.Button(side,text=title,command=fn,font=d.ui,width=14,padx=1,pady=2).pack(fill='x',pady=(0,3))
    jump('W górę',lambda:load(current.parent))
    menu=tk.Menubutton(side,text='Dyski',indicatoron=True,bd=2,relief='raised',font=d.ui)
    drive_list=tk.Menu(menu,tearoff=False,font=d.ui)
    menu.configure(menu=drive_list)
    menu.pack(fill='x',pady=(0,3))
    for drive in drives():drive_list.add_command(label=str(drive),command=lambda p=drive:load(p))
    for label,place in places.items():jump(label,lambda p=place:load(p))
    if parent.path:jump('Folder PDF',lambda:load(parent.path.parent))
    jump('Nowy folder…',lambda:make_folder())
    box=tk.Frame(main,relief='sunken',bd=2,bg='white')
    box.pack(fill='both',expand=True)
    sy=tk.Scrollbar(box)
    sy.pack(side='right',fill='y')
    sx=tk.Scrollbar(box,orient='horizontal')
    sx.pack(side='bottom',fill='x')
    listing=tk.Listbox(box,height=12,width=40,bd=0,bg='white',font=d.ui,activestyle='none',exportselection=False,
                       selectbackground=ui.NAVY,selectforeground='white',yscrollcommand=sy.set,xscrollcommand=sx.set)
    listing.pack(fill='both',expand=True)
    sy.config(command=listing.yview)
    sx.config(command=listing.xview)
    hint=tk.Frame(d)
    hint.pack(fill='x',padx=10,pady=(8,1))
    hint.pic=icon('Folder')
    tk.Label(hint,image=hint.pic).pack(side='left')
    tk.Label(hint,anchor='w',text='  Nowy podfolder — '+stem[:100]+' - PNG',width=1,font=d.ui).pack(side='left',fill='x',expand=True)
    row=tk.Frame(d)
    row.pack(anchor='e',pady=8,padx=7)
    def warn(exc):ui.showwarning('Wybór folderu',str(exc),parent=d)
    def load(target,first=False):
        nonlocal current
        try:
            target=destination(str(target),current)
            entries=subfolders(target)
        except (OSError,ValueError,RuntimeError) as exc:
            if first and target!=Path.home():
                load(Path.home())
                return
            warn(exc)
            return
        current=target
        listing.delete(0,'end')
        for i in range(0,len(entries),300):listing.insert('end',*entries[i:i+300])
        listing.yview_moveto(0)
        listing.xview_moveto(0)
        path.set(str(target))
        field.xview_moveto(1)
    def typed(event=None):
        load(path.get())
        return 'break'
    def select(event=None):
        selected=listing.curselection()
        if selected:
            path.set(str(current/listing.get(selected[0])))
            field.xview_moveto(1)
    def enter(event):
        if listing.curselection():
            select()
            typed()
        return 'break'
    def make_folder():
        name=ui.askstring('Nowy folder','Nazwa folderu w katalogu\n'+str(current),parent=d)
        if name is None:return
        try:load(create_folder(current,name))
        except (OSError,ValueError) as exc:warn(exc)
    def accept():
        nonlocal result
        try:result=destination(path.get(),current)
        except (OSError,ValueError,RuntimeError) as exc:
            warn(exc)
            return
        d.destroy()
    ui.button(row,'Wybierz folder',accept,True)
    ui.button(row,'Anuluj',d.destroy)
    field.bind('<Return>',typed)
    listing.bind('<<ListboxSelect>>',select)
    listing.bind('<Double-Button-1>',enter)
    listing.bind('<Return>',enter)
    listing.bind('<BackSpace>',lambda e:load(current.parent))
    d.bind('<Alt-Up>',lambda e:load(current.parent))
    start=initial if initial and Path(initial).is_dir() else places.get('Pobrane',current)
    load(start,True)
    ui.modal(d,listing,d.destroy)
    return result
