# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compact classic controls for type and ink."""
import colorsys,re
import tkinter as tk
from tkinter import ttk
from icons import icon
import dialogs as ui

def theme(root):
    s=ttk.Style(root)
    s.theme_use('classic')
    s.configure('Files.Treeview',font=root.ui,background='white',fieldbackground='white',foreground='black',rowheight=max(20,abs(root.ui[1])+7),borderwidth=0)
    s.map('Files.Treeview',background=[('selected',ui.NAVY)],foreground=[('selected','white')])
    s.configure('Treeview.Heading',font=root.ui,background=ui.BG,relief='raised',padding=(4,3))
    s.configure('TCombobox',font=root.ui,foreground='black',background=ui.BG,arrowsize=15)
    s.map('TCombobox',fieldbackground=[('readonly','white')],foreground=[('readonly','black')],selectbackground=[('focus',ui.NAVY),('!focus','white')],selectforeground=[('focus','white'),('!focus','black')])
    # File picker supplies its own recessed edge. Keep the arrow and keyboard bindings.
    s.configure('FileType.TCombobox',borderwidth=0,relief='flat',padding=(2,0,1,0),arrowsize=17)
    root.option_add('*TCombobox*Listbox.background','white')
    root.option_add('*TCombobox*Listbox.font',root.ui)
    root.option_add('*TCombobox*Listbox.selectBackground',ui.NAVY)
    root.option_add('*TCombobox*Listbox.selectForeground','white')

def menu_toggle(menu,title,variable,command):
    # Windows already reserves an indicator column. An extra image would
    # shift just this label. Override the grey *Background option for the tick.
    menu.add_checkbutton(label=title,variable=variable,command=command,
                         indicatoron=True,selectcolor='#000000',
                         activebackground=ui.NAVY,activeforeground='#ffffff')
    return menu.index('end')

def hint(widget,description):
    job=None
    note=None
    def close(e=None):
        nonlocal note,job
        if job is not None:widget.after_cancel(job)
        job=None
        if note:note.destroy()
        note=None
    def show():
        nonlocal note,job
        job=None
        note=tk.Toplevel(widget)
        note.overrideredirect(True)
        tk.Label(note,text=description,bg='#ffffde',fg='black',bd=1,relief='solid',padx=4,pady=2).pack()
        note.geometry(f'+{widget.winfo_rootx()}+{widget.winfo_rooty()+widget.winfo_height()+3}')
        job=widget.after(3400,close)
    def enter(e):
        nonlocal job
        close()
        job=widget.after(560,show)
    widget.bind('<Enter>',enter,add='+')
    for event in ('<Leave>','<ButtonPress>','<Destroy>'):widget.bind(event,close,add='+')

def font_list(bar,root,load):
    # Keep typed names separate until a font has been checked and accepted.
    choice=tk.StringVar(root,value=root.family.get())
    known=[]
    def populate():
        if not known:
            root.config(cursor='watch')
            root.update_idletasks()
            try:known.extend(sorted(load(),key=str.casefold))
            finally:root.config(cursor='')
        combo.configure(values=known)
    combo=ttk.Combobox(bar,font=root.ui,width=19,height=18,textvariable=choice,postcommand=populate,exportselection=False)
    combo.pack(side='left',padx=2)
    root.family.trace_add('write',lambda *_:choice.set(root.family.get()))
    def choose(e=None):
        populate()
        key=choice.get().strip().casefold()
        name=next((x for x in known if x.casefold()==key),None)
        if not name and key:name=next((x for x in known if x.casefold().startswith(key)),None)
        choice.set(root.family.get())
        if name:root.pick_font(name)
        else:root.bell()
        if not root.editor:root.view.focus_set()
        return 'break'
    def complete(e):
        if not e.char or not e.char.isprintable() or e.state&4:return
        populate()
        prefix=choice.get()
        found=next((x for x in known if x.casefold().startswith(prefix.casefold())),None)
        if found and prefix:
            choice.set(found)
            combo.selection_range(len(prefix),'end')
            combo.icursor(len(prefix))
    combo.bind('<<ComboboxSelected>>',choose)
    combo.bind('<Return>',choose)
    combo.bind('<KeyRelease>',complete)
    combo.bind('<FocusOut>',lambda e:root.after_idle(lambda:choice.set(root.family.get()) if str(root.tk.call('focus'))!=str(combo) else None))
    combo.bind('<Escape>',lambda e:(choice.set(root.family.get()),root.view.focus_set(),'break')[-1])
    combo.bind('<Down>',lambda e:populate(),add='+')
    hint(combo,'Czcionka • wpisz początek nazwy i naciśnij Enter')
    return combo

PALETTE=('000000 993300 333300 003300 003366 000080 333399 333333 '
         '800000 ff6600 808000 008000 008080 0000ff 666699 808080 '
         'ff0000 ff9900 99cc00 339966 33cccc 3366ff 800080 999999 '
         'ff00ff ffcc00 ffff00 00ff00 00ffff 00ccff 993366 c0c0c0 '
         'ff99cc ffcc99 ffff99 ccffcc ccffff 99ccff cc99ff ffffff').split()

def hexcode(rgb):return '#%02x%02x%02x'%tuple(rgb)
def components(code):
    if not re.fullmatch(r'#?[\da-fA-F]{6}',code.strip()):raise ValueError('Podaj sześć cyfr szesnastkowych.')
    v=code.strip().lstrip('#')
    return tuple(int(v[i:i+2],16) for i in (0,2,4))
def hsv(h,s,v):return tuple(round(255*c) for c in colorsys.hsv_to_rgb(h,s,v))

def more(root,current):
    d=ui.window(root,'Więcej kolorów')
    body=tk.Frame(d)
    body.pack(padx=10,pady=10)
    plane=tk.Canvas(body,width=256,height=160,relief='sunken',bd=2,cursor='crosshair')
    plane.grid(row=0,column=0,rowspan=6,padx=(0,5))
    light=tk.Canvas(body,width=24,height=160,relief='sunken',bd=2,cursor='sb_v_double_arrow')
    light.grid(row=0,column=1,rowspan=6,padx=(0,9))
    raw=bytes(v for y in range(160) for x in range(256) for v in hsv(x/255,1-y/159,1))
    pic=tk.PhotoImage(data=b'P6\n256 160\n255\n'+raw,format='PPM',master=d)
    plane.create_image(2,2,image=pic,anchor='nw')
    sample=tk.Label(body,bg=current,relief='sunken',bd=2,height=2)
    sample.grid(row=0,column=2,columnspan=2,sticky='ew')
    values=[tk.StringVar(d) for _ in range(4)]
    result=None
    mode=[0]
    h,s,v=colorsys.rgb_to_hsv(*(i/255 for i in components(current)))
    def refresh(skip=None):
        rgb=hsv(h,s,v)
        code=hexcode(rgb)
        sample.config(bg=code)
        for i,val in enumerate((*rgb,code)):
            if (skip is None or i==3 or skip==3) and i!=skip:values[i].set(str(val))
        x,y=round(h*255)+2,round((1-s)*159)+2
        plane.delete('pos')
        for r,c in [(5,'white'),(4,'black')]:plane.create_oval(x-r,y-r,x+r,y+r,outline=c,tags='pos')
        light.delete('all')
        for i in range(160):light.create_line(2,i+2,27,i+2,fill=hexcode(hsv(h,s,1-i/159)))
        y=round((1-v)*159)+2
        light.create_rectangle(2,y-2,25,y+2,outline='black')
        light.create_line(2,y,25,y,fill='white')
    def motion(e):
        nonlocal h,s,v
        y=1-min(159,max(0,e.y-2))/159
        if e.widget is plane:
            h,s=min(255,max(0,e.x-2))/255,y
            if v==0:v=1
        else:v=y
        mode[0]=0
        refresh()
    for c in [plane,light]:
        c.bind('<Button-1>',motion)
        c.bind('<B1-Motion>',motion)
    def typed(i,final=False):
        nonlocal h,s,v
        mode[0]=i
        try:
            rgb=components(values[3].get()) if i==3 else tuple(int(a.get()) for a in values[:3])
            if not all(0<=a<=255 for a in rgb):raise ValueError()
        except ValueError:
            if final:ui.showwarning('Kolor','Wpisz RGB od 0 do 255 lub kod w formacie #FF8800.',parent=d)
            return False
        h,s,v=colorsys.rgb_to_hsv(*(a/255 for a in rgb))
        refresh(i)
        return True
    for i,label in enumerate(['Czerwony','Zielony','Niebieski','HTML']):
        tk.Label(body,text=label,font=d.ui).grid(row=i+1,column=2,sticky='w',padx=(0,5))
        fld=tk.Entry(body,width=9,bg='white',textvariable=values[i],font=d.ui)
        fld.grid(row=i+1,column=3)
        fld.bind('<KeyRelease>',lambda e,i=i:typed(i))
    def accept(e=None):
        nonlocal result
        if typed(mode[0],True):
            result=hexcode(hsv(h,s,v))
            d.destroy()
        return 'break'
    buttons=tk.Frame(d)
    buttons.pack(anchor='e',pady=(0,9),padx=7)
    ok=ui.button(buttons,'OK',accept,True)
    ui.button(buttons,'Anuluj',d.destroy)
    d.bind('<Return>',accept)
    refresh()
    ui.modal(d,ok,d.destroy)
    return result

def palette(root,anchor,title,color,apply):
    pop=tk.Toplevel(root,bd=2,relief='raised',bg=ui.BG)
    pop.withdraw()
    pop.overrideredirect(True)
    def close(e=None):
        pop.grab_release()
        pop.destroy()
        if root.editor:root.editor.focus_set()
        else:root.view.focus_set()
        return 'break'
    def pick(value):
        close()
        if value=='more':
            value=more(root,color)
            if value is None:return
        apply(value)
    tk.Label(pop,text=title,bg=ui.NAVY,fg='white',font=root.ui,anchor='w',padx=4).pack(fill='x')
    grid=tk.Frame(pop)
    grid.pack(padx=3,pady=3)
    for i,code in enumerate(PALETTE):
        chip=tk.Button(grid,bg='#'+code,activebackground='#'+code,width=2,height=1,padx=0,pady=0,
            font=('Tahoma',-13),relief='sunken' if '#'+code==color else 'raised',bd=2,command=lambda c=code:pick('#'+c))
        chip.grid(row=i//8,column=i%8,padx=1,pady=1,sticky='nsew',ipadx=1,ipady=1)
    for label,value in [('Bez koloru' if title=='Zakreślacz' else ('Jak tekst' if title=='Podkreślenie' else 'Automatyczny'),'' if title!='Kolor czcionki' else '#000000'),('Więcej kolorów…','more')]:
        tk.Button(pop,text=label,command=lambda val=value:pick(val),font=root.ui,bd=1).pack(fill='x',padx=3,pady=(0,3))
    pop.update_idletasks()
    x=min(anchor.winfo_rootx(),root.winfo_screenwidth()-pop.winfo_reqwidth()-5)
    y=anchor.winfo_rooty()+anchor.winfo_height()
    if y+pop.winfo_reqheight()>root.winfo_screenheight():y=anchor.winfo_rooty()-pop.winfo_reqheight()
    pop.geometry(f'+{max(0,x)}+{max(0,y)}')
    def outside(e):
        if not(0<=e.x_root-pop.winfo_rootx()<pop.winfo_width() and 0<=e.y_root-pop.winfo_rooty()<pop.winfo_height()):return close()
    pop.bind('<ButtonPress>',outside,add='+')
    pop.bind('<Escape>',close)
    pop.deiconify()
    pop.lift()
    pop.update_idletasks()
    pop.grab_set()
    pop.focus_set()

def split(bar,root,kind,title,var):
    box=tk.Frame(bar)
    box.pack(side='left',padx=1)
    pic=icon('marker') if kind=='highlight' else tk.PhotoImage(width=16,height=16)
    if kind!='highlight':
        lines=['0011100','0110110','1100011','1100011','1111111','1100011','1100011','1100011'] if kind=='color' else ['1100011']*6+['0110110','0011100']
        for y,row in enumerate(lines):
            for x,ch in enumerate(row):
                if ch=='1':pic.put('black',to=(x+4,y+1,x+5,y+2))
        if kind=='underline':pic.put('black',to=(3,10,13,11))
    def paint(*args):
        pic.put('#404040',to=(0,12,16,16))
        pic.put(var.get() or root.color.get(),to=(1,13,15,15))
    paint()
    var.trace_add('write',paint)
    if kind=='underline':root.color.trace_add('write',paint)
    main=tk.Button(box,image=pic,width=21,height=21,bd=1,relief='flat',command=lambda:root.paint_ink(kind,var.get(),True))
    main.pic=pic
    if kind=='underline':root.style_buttons['U']=main
    main.pack(side='left')
    arrow=tk.Button(box,text='▼',font=('Tahoma',-9),bd=1,relief='flat',padx=1,pady=2,
        command=lambda:palette(root,box,title,var.get() or root.color.get(),lambda c:root.paint_ink(kind,c,False)))
    arrow.pack(side='left',fill='y')
    for b in (main,arrow):
        b.bind('<Enter>',lambda e,b=b:b.configure(relief='raised') if str(b['relief'])=='flat' else None)
        b.bind('<Leave>',lambda e,b=b:b.configure(relief='flat') if str(b['relief'])=='raised' else None)
        hint(b,title if b is main else title+' • wybierz kolor')
    return main
