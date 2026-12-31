# SPDX-License-Identifier: AGPL-3.0-or-later
"""PDF Matrix artwork and start screen."""
import os,sys,ctypes
from pathlib import Path
import tkinter as tk
import dialogs as ui
from icons import icon
NAME='PDF Matrix 3.14'
ASSETS=Path(__file__).resolve().parent/'assets'
def app_id():
    if sys.platform=='win32':
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p('Win98Reborn.PDFMatrix'))
def banner(parent):
    logo=tk.PhotoImage(master=parent,file=str(ASSETS/'header.png'))
    label=tk.Label(parent,bd=0,padx=0,pady=0,image=logo,bg='#010a07')
    label.logo=logo
    label.pack()
def default_app():
    if sys.platform=='win32':os.startfile('ms-settings:defaultapps')
def home(root):
    root.title(NAME)
    bg='#10201a'
    screen=tk.Frame(root,bg=bg,bd=2,relief='sunken')
    panel=tk.Frame(screen,bd=2,relief='raised',bg=ui.BG)
    panel.place(relx=.5,rely=.5,anchor='center')
    banner(panel)
    row=tk.Frame(panel,padx=7,pady=9)
    row.pack(fill='x')
    buttons=[]
    for idx,(title,key,action) in enumerate([('Otwórz PDF…','Otwórz…',root.choose),
                ('Połącz pliki…','Połącz',root.combine)]):
        row.columnconfigure(idx,weight=1,uniform='cols')
        picture=icon(key)
        b=tk.Button(row,text='  '+title,command=action,font=root.ui,image=picture,compound='left',
            default='active' if idx==0 else 'disabled',height=26,bd=2)
        buttons.append(b)
        b.picture=picture
        b.grid(row=0,column=idx,padx=3,sticky='ew')
        b.bind('<Return>',lambda e,b=b:(b.invoke(),'break')[-1])
        if not idx:screen.open_button=b
    for i,b in enumerate(buttons):
        b.bind('<Tab>',lambda e,i=i:(buttons[(i+1)%len(buttons)].focus_set(),'break')[-1])
        b.bind('<Shift-Tab>',lambda e,i=i:(buttons[(i-1)%len(buttons)].focus_set(),'break')[-1])
    footer=tk.Frame(panel,bd=1,relief='sunken')
    footer.pack(fill='x',padx=5,pady=(0,5))
    tk.Label(footer,text='Ctrl+O   Otwórz dokument',font=root.ui,padx=6).pack(side='left')
    tk.Label(footer,text='Win98 Reborn   •   PL',font=root.ui,padx=6,fg=ui.NAVY).pack(side='right')
    screen.place(x=0,y=0,relwidth=1,relheight=1)
    screen.lift()
    screen.open_button.focus_set()
    return screen
CREDITS=('PDF Matrix powstał w przypływie inspiracji i nostalgii za Windows 98.\n'
         'Program stworzył Artur Bogacz z pomocą ChatGPT.')

def license_path():
    root=Path(sys.executable).parent if getattr(sys,'frozen',False) else ASSETS.parent
    return root/'LICENSE.txt'

def show_license(parent):
    try:content=license_path().read_text(encoding='utf-8-sig')
    except OSError:
        ui.showerror('Licencja','Nie znaleziono pliku LICENSE.txt w folderze programu.',parent=parent)
        return
    d=ui.window(parent,'Licencja PDF Matrix 3.14')
    pane=tk.Frame(d,relief='sunken',bd=2)
    pane.pack(fill='both',expand=True,padx=10,pady=(10,0))
    bar=tk.Scrollbar(pane)
    bar.pack(side='right',fill='y')
    box=tk.Text(pane,bg='white',font=('Courier New',-13),width=76,height=21,wrap='word',
                padx=6,pady=5,bd=0,yscrollcommand=bar.set)
    box.pack(fill='both',expand=True)
    bar.config(command=box.yview)
    box.insert('1.0','PDF Matrix 3.14   © 2026 Artur Bogacz\nGNU AGPL v3 lub nowsza. Program udostępniany bez gwarancji.\n\n'+content)
    box.config(state='disabled')
    row=tk.Frame(d)
    row.pack(pady=9)
    ok=ui.button(row,'OK',d.destroy,True)
    ui.modal(d,ok,d.destroy)

def about(root,version):
    d=ui.window(root,'O programie')
    banner(d)
    row=tk.Frame(d)
    row.pack(fill='x',padx=14,pady=(12,9))
    pic=tk.PhotoImage(master=d,file=str(ASSETS/'crt48.png'))
    tk.Label(row,image=pic).pack(side='left',padx=(1,14))
    info=tk.Frame(row)
    info.pack(side='left',fill='x',expand=True)
    tk.Label(info,text=NAME+'   •   Win98 Reborn',font=(*d.ui[:2],'bold'),
             anchor='w',fg=ui.NAVY).pack(fill='x')
    tk.Label(info,text='Polski czytnik i edytor PDF',font=d.ui,anchor='w').pack(fill='x')
    tk.Label(info,text=CREDITS,font=d.ui,justify='left',anchor='w',wraplength=495).pack(fill='x',pady=(6,0))
    tk.Frame(d,height=2,bd=1,relief='sunken').pack(fill='x',padx=13)
    foot=tk.Frame(d)
    foot.pack(fill='x',padx=12,pady=9)
    tk.Label(foot,text='PyMuPDF '+version+'   •   GNU AGPL v3+\nProgram udostępniany bez gwarancji.',
             justify='left',anchor='w',font=d.ui).pack(side='left')
    buttons=tk.Frame(foot)
    buttons.pack(side='right')
    ui.button(buttons,'Licencja…',lambda:show_license(d))
    ok=ui.button(buttons,'OK',d.destroy,True)
    ui.modal(d,ok,d.destroy)
