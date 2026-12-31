# SPDX-License-Identifier: AGPL-3.0-or-later
"""Folder navigation shared by local open and save dialogs."""
import os
from dataclasses import dataclass,field
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
import folders
import dialogs as ui

COMPUTER='Mój komputer'

def drive_name(root):
    if os.name!='nt':return str(root)
    import ctypes as c
    api=c.windll.kernel32
    path=c.c_wchar_p(str(root))
    kind=api.GetDriveTypeW(path)
    label={2:'Dysk wymienny',3:'Dysk lokalny',4:'Dysk sieciowy',5:'Stacja CD/DVD',6:'RAM-dysk'}.get(kind,'Dysk')
    # Never probe a disconnected network drive, empty optical drive or removable media.
    if kind==3:
        buf=c.create_unicode_buffer(262)
        if api.GetVolumeInformationW(path,buf,len(buf),None,None,None,None,0) and buf.value:
            label=buf.value
    return f'{label} ({root.drive})'

def volumes():
    return {drive:drive_name(drive) for drive in folders.drives()}

def up(p):
    if p is None or p.parent==p:return None
    return p.parent

def children(path):
    dirs=[]
    with os.scandir(path) as entries:
        for entry in entries:
            try:
                if not entry.is_dir():continue
                if os.name=='nt' and getattr(entry.stat(follow_symlinks=False),'st_file_attributes',0)&6:continue
                dirs.append(path/entry.name)
            except OSError:continue
    return sorted(dirs,key=lambda p:p.name.casefold())

@dataclass(eq=False)
class Node:
    title:str
    path:Path|None
    icon:str='Folder'
    parent:object=None
    expanded:bool=False
    items:list|None=None
    def populate(self,dirs):
        existing={i.path:i for i in self.items or ()}
        self.items=[existing.get(p) or Node(p.name,p,parent=self) for p in dirs]
    def open(self):
        if self.items is None:self.populate(children(self.path))
        self.expanded=True

class Branches:
    def __init__(self,places,disks):
        self.pc=Node(COMPUTER,None,'Komputer',expanded=True,items=[])
        self.roots=[Node(k,v,'Pulpit' if k=='Pulpit' else 'Folder') for k,v in places.items()]+[self.pc]
        self.active=self.pc
        self.refresh(disks)
    def refresh(self,disks):
        known={n.path:n for n in self.pc.items}
        self.pc.items=[]
        for path,label in disks.items():
            n=known.get(path) or Node(label,path,'Dysk',self.pc)
            n.title=label
            self.pc.items.append(n)
    def reveal(self,path,dirs=(),node=None):
        if path is None:
            self.pc.expanded=True
            self.active=self.pc
            return
        if not node or node.path!=path:
            roots=self.roots[:-1]+self.pc.items
            node=max((r for r in roots if path.is_relative_to(r.path)),key=lambda r:len(r.path.parts),default=None)
            if node is None:
                root=Path(path.anchor)
                node=Node(str(root),root,'Dysk',self.pc)
                self.pc.items.append(node)
            for part in path.relative_to(node.path).parts:
                try:node.open()
                except OSError:node.items=[]
                target=node.path/part
                found=next((c for c in node.items if c.path==target),None)
                if found is None:
                    found=Node(part,target,parent=node)
                    node.items.append(found)
                node=found
        node.populate(sorted(dirs,key=lambda p:p.name.casefold()))
        self.active=node
        ancestor=node.parent
        while ancestor:
            ancestor.expanded=True
            ancestor=ancestor.parent
    def rows(self):
        def walk(nodes,lines):
            for i,n in enumerate(nodes):
                yield n,lines
                if n.expanded and n.items:
                    yield from walk(n.items,lines+(i<len(nodes)-1,))
        return list(walk(self.roots,()))

class Navigator:
    STEP=17
    def __init__(self,host,dialog,images,model,select):
        self.model,self.navigate,self.images=model,select,images
        self.font=tkfont.Font(root=dialog,font=dialog.ui)
        self.height=max(20,self.font.metrics('linespace')+4)
        self.dialog=dialog
        self.widths={}
        self.rows=[]
        self.index=0
        self.left=tk.Frame(host,relief='sunken',bd=2,bg='white')
        self.left.rowconfigure(0,weight=1)
        self.left.columnconfigure(0,weight=1)
        self.cv=c=tk.Canvas(self.left,bg='white',highlightthickness=0,bd=0,width=190,height=120,
                            yscrollincrement=self.height,xscrollincrement=8,takefocus=True)
        c.grid(row=0,column=0,sticky='nsew')
        sy=tk.Scrollbar(self.left,command=c.yview)
        sy.grid(row=0,column=1,sticky='ns')
        sx=tk.Scrollbar(self.left,orient='horizontal',command=c.xview)
        sx.grid(row=1,column=0,sticky='ew')
        tk.Frame(self.left,bg=ui.BG).grid(row=1,column=1,sticky='nsew')
        c.config(yscrollcommand=lambda a,b:(sy.set(a,b),self.queue()),xscrollcommand=sx.set)
        self.pending=None
        c.bind('<Configure>',self.queue)
        c.bind('<Button-1>',self.click)
        c.bind('<Double-Button-1>',self.double)
        c.bind('<FocusIn>',self.queue)
        c.bind('<FocusOut>',self.queue)
        c.bind('<MouseWheel>',lambda e:c.yview_scroll(-3 if e.delta>0 else 3,'units'))
        for key in ('Up','Down','Home','End','Left','Right','Return','space','plus','minus','KP_Add','KP_Subtract'):
            c.bind('<'+key+'>',self.key)
    def queue(self,e=None):
        if self.pending is None:self.pending=self.cv.after_idle(self.paint)
    def update(self,focus=None):
        self.rows=self.model.rows()
        self.index=next((i for i,(n,_) in enumerate(self.rows) if n is (focus or self.model.active)),0)
        c=self.cv
        w=1
        for n,lines in self.rows:
            if n.title not in self.widths:self.widths[n.title]=self.font.measure(n.title)
            w=max(w,self.STEP*len(lines)+45+self.widths[n.title])
        c.config(scrollregion=(0,0,w,len(self.rows)*self.height))
        y=self.index*self.height
        h=c.winfo_height()
        if h>2 and (y<c.canvasy(0) or y+self.height>c.canvasy(h)):
            c.yview_moveto(max(0,y-h//2)/(len(self.rows)*self.height))
        if self.rows:
            x=self.STEP*len(self.rows[self.index][1])
            c.xview_moveto(max(0,x+100-c.winfo_width())/w if c.winfo_width()>2 else 0)
        self.queue()
    def paint(self):
        self.pending=None
        c=self.cv
        c.delete('all')
        h=self.height
        first=max(0,int(c.canvasy(0)//h))
        last=min(len(self.rows),int(c.canvasy(c.winfo_height())//h)+1)
        dotted=dict(fill='#808080',dash=(1,2))
        for i in range(first,last):
            n,lines=self.rows[i]
            x,y=9+self.STEP*len(lines),i*h+h//2
            for j,more in enumerate(lines):
                if more and j:
                    v=9+self.STEP*j
                    c.create_line(v,i*h,v,(i+1)*h,**dotted)
            if lines:
                extends=n.parent.items[-1] is not n
                c.create_line(x,i*h,x,(i+1)*h if extends else y,**dotted)
                c.create_line(x,y,x+10,y,**dotted)
            if n.expanded and n.items:c.create_line(x+self.STEP,y+8,x+self.STEP,(i+1)*h,**dotted)
            if n.items is None or n.items:
                c.create_rectangle(x-4,y-4,x+4,y+4,fill='white',outline='#707070')
                c.create_line(x-2,y,x+3,y)
                if not n.expanded:c.create_line(x,y-2,x,y+3)
            c.create_image(x+18,y,image=self.images[n.icon])
            box=(x+28,i*h+1,x+33+self.widths[n.title],(i+1)*h-1)
            active=n is self.model.active
            if active:c.create_rectangle(*box,fill=ui.NAVY,outline='')
            c.create_text(x+31,y,text=n.title,font=self.font,anchor='w',fill='white' if active else 'black')
            if i==self.index and str(c.tk.call('focus'))==str(c):
                c.create_rectangle(*box,outline='white' if active else 'black',dash=(1,1))
    def toggle(self,n):
        if n.expanded:n.expanded=False
        else:
            try:n.open()
            except OSError as exc:
                ui.showwarning('Nie można rozwinąć folderu',str(exc),parent=self.dialog)
                return
        self.update(n)
    def click(self,e):
        c=self.cv
        c.focus_set()
        i=int(c.canvasy(e.y)//self.height)
        if not 0<=i<len(self.rows):return
        n,lines=self.rows[i]
        self.index=i
        if abs(c.canvasx(e.x)-9-self.STEP*len(lines))<=7:self.toggle(n)
        else:self.navigate(n.path,node=n)
    def double(self,e):
        i=int(self.cv.canvasy(e.y)//self.height)
        if 0<=i<len(self.rows):
            n,lines=self.rows[i]
            if self.cv.canvasx(e.x)>16+self.STEP*len(lines) and n.path is not None:self.toggle(n)
    def key(self,e):
        if not self.rows or e.state&8 or e.state&0x20000:return
        i=self.index
        n=self.rows[i][0]
        k=e.keysym
        if k in ('plus','KP_Add','Right') and not n.expanded:self.toggle(n)
        elif k in ('minus','KP_Subtract','Left') and n.expanded:self.toggle(n)
        elif k in ('Return','space'):self.navigate(n.path,node=n)
        elif k in ('Up','Down','Home','End','Right','Left'):
            if k=='Left':target=n.parent
            elif k=='Right':target=n.items[0] if n.items else None
            else:
                j={'Up':i-1,'Down':i+1,'Home':0,'End':len(self.rows)-1}[k]
                target=self.rows[j][0] if 0<=j<len(self.rows) else None
            if target:self.navigate(target.path,node=target)
        return 'break'
