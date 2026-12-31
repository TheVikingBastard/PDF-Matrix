# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared classic local file selector. No native Vista/Explorer dialogs."""
import os,fnmatch,datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import dialogs as ui
import folders
import navigation as nav
from icons import icon

_last=None
def matches(name,patterns):
    if isinstance(patterns,str):patterns=(patterns,)
    return any(p in ('*','*.*') or fnmatch.fnmatchcase(name.casefold(),p.casefold()) for p in patterns)

def contents(path,patterns):
    rows=[]
    with os.scandir(path) as entries:
        for entry in entries:
            try:
                directory=entry.is_dir()
                if not directory and not matches(entry.name,patterns):continue
                st=entry.stat()
                if getattr(st,'st_file_attributes',0)&6:continue
                rows.append((entry.name,directory,st.st_size,st.st_mtime))
            except OSError:continue
    return rows

def resolve_name(current,name,suffix=''):
    name=os.path.expandvars(name.strip().strip('"'))
    if not name:raise ValueError('Wpisz nazwę pliku.')
    p=Path(name).expanduser()
    if not p.is_absolute():
        if current is None:raise ValueError('Otwórz dysk i folder lub wpisz pełną ścieżkę.')
        p=current/p
    if not p.is_dir() and not p.suffix and suffix:p=p.with_name(p.name+suffix)
    return p

def inset(parent):
    """Two one-pixel Win98 client edges, independent of Tk's white-field shading."""
    outer=tk.Frame(parent,bg='#808080',bd=0,highlightthickness=0)
    layer=outer
    for color,offset in (('#ffffff',(1,0)),('#000000',(0,1)),
                         ('#dfdfdf',(1,0)),('#ffffff',(0,1))):
        child=tk.Frame(layer,bg=color,bd=0,highlightthickness=0)
        child.pack(fill='both',expand=True,padx=offset,pady=offset)
        layer=child
    return outer,layer

def askopenfilenames(**kw):return select(multi=True,**kw)
def askopenfilename(**kw):return select(**kw)
def asksaveasfilename(**kw):return select(save=True,**kw)

def select(title,filetypes,parent=None,multi=False,save=False,initialfile='',defaultextension=''):
    global _last
    parent=parent or tk._default_root
    d=ui.window(parent,title)
    d.initial_size=(min(928,d.winfo_screenwidth()-45),min(516,d.winfo_screenheight()-95))
    d.resizable(True,True)
    d.minsize(min(640,d.initial_size[0]),min(325,d.initial_size[1]))
    places=folders.shortcuts()
    disks=nav.volumes()
    branches=nav.Branches(places,disks)
    cur=_last or places.get('Pobrane') or places.get('Dokumenty') or Path.home()
    state={'folder':cur,'sort':0,'descending':False,'rows':[],'result':() if multi else '','selected':''}
    address=tk.StringVar(d)
    name=tk.StringVar(d,value=initialfile)
    status=tk.StringVar(d)
    icons={k:icon(k) for k in ('Folder','Dokument PDF','PNG','Word','Plik','Wyżej','Nowy folder','Wstecz','Komputer','Dysk','Pulpit')}
    top=tk.Frame(d)
    top.pack(fill='x',padx=9,pady=(10,7))
    tk.Label(top,text='Zapisz w' if save else 'Szukaj w',font=d.ui).pack(side='left',padx=(0,8))
    def tool(key,fn,tip):
        b=tk.Button(top,image=icons[key],command=fn,bd=1,relief='flat',width=22,height=22)
        b.pack(side='right',padx=1)
        b.bind('<Enter>',lambda e:(b.config(relief='raised'),status.set(tip)))
        b.bind('<Leave>',lambda e:(b.config(relief='flat'),summary()))
        return b
    mkdir=tool('Nowy folder',lambda:new_folder(),'Utwórz nowy folder')
    upward=tool('Wyżej',lambda:load(nav.up(state['folder'])),'Przejdź o jeden poziom w górę')
    history=[]
    back=tool('Wstecz',lambda:previous(),'Wstecz')
    pc=tk.Button(top,text=' Mój komputer',image=icons['Komputer'],compound='left',font=d.ui,
                 command=lambda:load(None),bd=1,relief='flat',padx=4,pady=2)
    pc.pack(side='right',padx=(1,3))
    pc.bind('<Enter>',lambda e:(pc.config(relief='raised'),status.set('Pokaż dyski   •   Alt+Home')))
    pc.bind('<Leave>',lambda e:(pc.config(relief='flat'),summary()))
    address_box,loc=inset(top)
    address_box.pack(side='left',expand=True,fill='x',padx=(0,5))
    symbol=tk.Label(loc,bg='white',image=icons['Folder'],padx=4)
    symbol.pack(side='left')
    drop=tk.Menubutton(loc,text='▼',relief='raised',bd=1,padx=3,pady=0,font=d.ui)
    menu=tk.Menu(drop,tearoff=False,font=d.ui)
    drop.config(menu=menu)
    drop.pack(side='right',fill='y')
    field=tk.Entry(loc,bg='white',bd=0,textvariable=address,font=d.ui,exportselection=False)
    field.pack(side='left',fill='x',expand=True,padx=4)
    def go_address(e):
        typed=address.get().strip()
        if typed.casefold()==nav.COMPUTER.casefold():return load(None)
        if os.name=='nt' and len(typed)==2 and typed[1]==':':typed+=os.sep
        try:load(resolve_name(state['folder'],typed))
        except (ValueError,OSError) as exc:ui.showwarning('Wybór folderu',str(exc),parent=d)
    field.bind('<Return>',go_address)
    bottom=tk.Frame(d)
    bottom.pack(side='bottom',fill='x',padx=9,pady=(3,9))
    bottom.columnconfigure(1,weight=1)
    tk.Label(bottom,text='Nazwa pliku',font=d.ui).grid(row=0,column=0,sticky='w',padx=(0,9))
    tk.Label(bottom,text='Zapisz jako typ' if save else 'Pliki typu',font=d.ui).grid(row=1,column=0,sticky='w',padx=(0,9))
    name_box,name_area=inset(bottom)
    type_box,type_area=inset(bottom)
    for row,box in enumerate((name_box,type_box)):
        box.grid(row=row,column=1,sticky='nsew',pady=5)
    edit=tk.Entry(name_area,textvariable=name,bg='white',font=d.ui,exportselection=False,
                  width=20,bd=0,highlightthickness=0,relief='flat')
    edit.pack(fill='both',expand=True,padx=2,ipady=1)
    types=ttk.Combobox(type_area,values=[k for k,_ in filetypes],state='readonly',
                       font=d.ui,style='FileType.TCombobox',exportselection=False)
    types.current(0)
    types.pack(fill='both',expand=True)
    for n,(label,fn) in enumerate([('Zapisz' if save else 'Otwórz',lambda:accept()),('Anuluj',d.destroy)]):
        b=tk.Button(bottom,text=label,font=d.ui,command=fn,width=10,pady=2,default='active' if n==0 else 'disabled')
        b.grid(row=n,column=2,padx=(12,0),pady=2,sticky='ew')
        b.bind('<Return>',lambda e,b=b:b.invoke())
    tk.Label(d,textvariable=status,font=d.ui,anchor='w',width=1).pack(side='bottom',fill='x',padx=10,pady=(4,0))
    panes=tk.PanedWindow(d,orient='horizontal',bd=0,relief='flat',sashwidth=5,sashrelief='flat',opaqueresize=True)
    panes.pack(fill='both',expand=True,padx=9)
    navpane=nav.Navigator(panes,d,icons,branches,lambda p,**kw:load(p,**kw))
    panes.add(navpane.left,minsize=128,width=min(233,d.initial_size[0]//4),stretch='never')
    frame=tk.Frame(panes,bd=2,relief='sunken',bg='white')
    panes.add(frame,minsize=300,stretch='always')
    frame.columnconfigure(0,weight=1)
    frame.rowconfigure(0,weight=1)
    tree=ttk.Treeview(frame,columns=('size','date'),selectmode='extended' if multi else 'browse',style='Files.Treeview')
    tree.grid(row=0,column=0,sticky='nsew')
    for j,(key,label,w,anc) in enumerate([('#0','Nazwa',335,'w'),('size','Rozmiar',94,'e'),('date','Zmodyfikowano',157,'w')]):
        tree.heading(key,text=label,anchor='w',command=lambda j=j:order(j))
        tree.column(key,width=w,anchor=anc,minwidth=60,stretch=not j)
    for axis,orient,row,col,stick in [('y','vertical',0,1,'ns'),('x','horizontal',1,0,'ew')]:
        bar=tk.Scrollbar(frame,orient=orient,command=getattr(tree,axis+'view'))
        bar.grid(row=row,column=col,sticky=stick)
        tree.configure(**{axis+'scrollcommand':bar.set})
    def summary():
        if state['folder'] is None:
            status.set(f'Dyski — {len(disks)}     •     Otwórz dysk dwuklikiem lub wybierz go w drzewku.')
            return
        s=tree.selection()
        status.set(f'Wybrano {len(s)}' if len(s)>1 else ('Ctrl lub Shift pozwala wybrać kilka plików.' if multi else f'Liczba elementów w widoku — {len(state["rows"])}'))
    def order(j):
        if state["folder"] is None:return
        state['descending']=not state['descending'] if state['sort']==j else False
        state['sort']=j
        def key(i):
            row=state['rows'][int(i)]
            return row[0].casefold() if not j else row[j+1]
        ids=sorted(tree.get_children(),key=key,reverse=state['descending'])
        ids.sort(key=lambda i:not state['rows'][int(i)][1])
        tree.set_children('',*ids)
        for k,label in enumerate(('Nazwa','Rozmiar','Zmodyfikowano')):
            tree.heading('#'+str(k),text=label+(('  ▼' if state['descending'] else '  ▲') if k==j else ''))
    def load(p,remember=True,node=None,refresh=False):
        nonlocal disks
        try:
            if p is not None:
                p=p.resolve()
                rows=contents(p,filetypes[types.current()][1])
            else:rows=[]
        except (OSError,ValueError,RuntimeError) as exc:
            ui.showwarning('Nie można otworzyć folderu',str(exc),parent=d)
            address.set(str(state['folder']) if state['folder'] else nav.COMPUTER)
            navpane.update()
            return False
        if p is None or refresh:
            disks=nav.volumes()
            branches.refresh(disks)
        if p is None:
            rows=[(label,True,0,0) for label in disks.values()]
        if remember and p!=state['folder']:history.append(state['folder'])
        back.config(state='normal' if history else 'disabled')
        for b in (upward,mkdir):b.config(state='normal' if p is not None else 'disabled')
        state.update(folder=p,rows=rows,selected='')
        address.set(str(p) if p is not None else nav.COMPUTER)
        symbol.config(image=icons['Komputer' if p is None else 'Dysk' if p in disks else 'Folder'])
        if not save:name.set('')
        menu.delete(0,'end')
        menu.add_command(label=nav.COMPUTER,command=lambda:load(None),image=icons['Komputer'],compound='left')
        for label,target in places.items():
            menu.add_command(label=label,command=lambda q=target:load(q),image=icons['Folder'],compound='left')
        menu.add_separator()
        for target,label in disks.items():
            menu.add_command(label=label,command=lambda q=target:load(q),image=icons['Dysk'],compound='left')
        if p is not None and p.parent!=p:
            menu.add_separator()
            for target in list(reversed(p.parents))[1:]+[p]:
                menu.add_command(label=str(target),command=lambda q=target:load(q))
        tree.delete(*tree.get_children())
        if p is None:
            tree.configure(displaycolumns=())
            tree.heading('#0',text='Nazwa')
        else:tree.configure(displaycolumns=('size','date'))
        for i,(label,isdir,size,stamp) in enumerate(rows):
            if p is None:
                tree.insert('','end',iid=str(i),text=label,image=icons['Dysk'])
                continue
            ext=Path(label).suffix.lower()
            key='Folder' if isdir else ('Dokument PDF' if ext=='.pdf' else 'Word' if ext=='.docx' else 'PNG' if ext in ('.png','.jpg','.jpeg','.bmp','.gif','.webp','.tif','.tiff','.jfif') else 'Plik')
            try:date=datetime.datetime.fromtimestamp(stamp).strftime('%d.%m.%Y %H:%M')
            except (OSError,ValueError,OverflowError):date=''
            tree.insert('','end',iid=str(i),text=label,image=icons[key],values=('' if isdir else f'{(size+1023)//1024} KB',date))
        if p is not None:
            state['descending']=not state['descending']
            order(state['sort'])
        branches.reveal(p,[p/r[0] for r in rows if r[1]] if p is not None else (),node)
        navpane.update()
        tree.yview_moveto(0)
        tree.xview_moveto(0)
        field.xview_moveto(1)
        summary()
        return True
    def previous():
        while history:
            if load(history.pop(),False):break
        back.config(state='normal' if history else 'disabled')
    def new_folder():
        if state["folder"] is None:return
        text=ui.askstring('Nowy folder','Podaj nazwę folderu','Nowy folder',parent=d)
        if not text:return
        try:load(folders.create_folder(state['folder'],text))
        except (OSError,ValueError) as exc:ui.showerror('Nie można utworzyć folderu',str(exc),parent=d)
    def selected():
        ids=set(tree.selection())
        return [state['rows'][int(i)] for i in tree.get_children() if i in ids] if ids else []
    def on_select(e):
        rows=selected()
        if not rows:return
        labels=[r[0] for r in rows if not r[1]]
        if labels or not save:name.set(labels[0] if len(labels)==1 else ' '.join('"'+x+'"' for x in labels))
        state['selected']=name.get()
        summary()
    def accept(e=None):
        global _last
        rows=selected()
        try:
            if state['folder'] is None and rows and name.get()==state['selected']:
                if len(rows)!=1:raise ValueError('Wybierz jeden dysk.')
                return load(list(disks)[int(tree.selection()[0])])
            if rows and name.get()==state['selected']:
                if len(rows)==1 and rows[0][1]:return load(state['folder']/rows[0][0])
                paths=[state['folder']/r[0] for r in rows if not r[1]]
            else:paths=[resolve_name(state['folder'],name.get(),defaultextension)]
            if not paths:raise ValueError('Wybierz plik.')
            if len(paths)==1 and paths[0].is_dir():return load(paths[0])
            for p in paths:
                if save:
                    if not p.parent.is_dir():raise ValueError('Folder docelowy nie istnieje.')
                    if p.exists() and not ui.message('Potwierdź zapis',f'Plik „{p.name}” już istnieje. Zastąpić go?', 'warn',d,(('Tak',True),('Nie',False)),default=1):return
                elif not p.is_file():raise ValueError(f'Nie znaleziono pliku „{p.name}”.')
        except (ValueError,OSError) as exc:
            ui.showwarning('Wybór pliku',str(exc),parent=d)
            return
        _last=paths[0].parent
        state['result']=tuple(map(str,paths)) if multi else str(paths[0])
        d.destroy()
    def all_files(e):
        if multi and state['folder'] is not None:tree.selection_set([i for i in tree.get_children() if not state['rows'][int(i)][1]])
        return 'break'
    def double(e):
        i=tree.identify_row(e.y)
        if i and tree.identify_region(e.x,e.y) in ('tree','cell'):
            tree.selection_set(i)
            on_select(e)
            accept(e)
            return 'break'
    tree.bind('<<TreeviewSelect>>',on_select)
    tree.bind('<Double-Button-1>',double)
    tree.bind('<Return>',accept)
    tree.bind('<Control-a>',all_files)
    tree.bind('<BackSpace>',lambda e:load(nav.up(state['folder'])))
    d.bind('<Alt-Up>',lambda e:load(nav.up(state['folder'])))
    navpane.cv.bind('<BackSpace>',lambda e:load(nav.up(state['folder'])))
    d.bind('<Alt-Home>',lambda e:load(None))
    d.bind('<Alt-Left>',lambda e:previous())
    d.bind('<F5>',lambda e:load(state['folder'],refresh=True))
    edit.bind('<Return>',accept)
    types.bind('<<ComboboxSelected>>',lambda e:load(state['folder']))
    if not load(cur if cur.is_dir() else Path.home(),False):load(None,False)
    navpane.cv.bind('<Map>',lambda e:navpane.update())
    if initialfile:edit.selection_range(0,'end')
    ui.modal(d,edit,d.destroy)
    return state['result']
