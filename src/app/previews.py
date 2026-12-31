# SPDX-License-Identifier: AGPL-3.0-or-later
"""Thumbnail sheet, page inspection and ordered file list for PDF Matrix 3.14."""
from collections import OrderedDict
from assembly import Plan, Source, OutputView, IMAGES
from pathlib import Path
import sys
import tkinter as tk
import file98 as fd
import engine as eng
import dialogs as ui
from dialogs import NAVY, BG

def specification(indices):
    """Compress consecutive zero-based indices, retaining user-supplied order."""
    result=[]
    start=end=None
    for i in indices:
        if start is not None and i!=end+1:
            result.append(str(start+1) if start==end else f'{start+1}-{end+1}')
            start=None
        if start is None:start=i
        end=i
    if start is not None:result.append(str(start+1) if start==end else f'{start+1}-{end+1}')
    return ', '.join(result)

class Selection:
    def __init__(self,count,current):
        self.count=count
        self.anchor=current
        self.order=[current]
        self.chosen={current}
    def set(self,indices):
        self.order=list(indices)
        self.chosen=set(self.order)
    def click(self,i,shift=False):
        custom=any(a>b for a,b in zip(self.order,self.order[1:]))
        if shift:
            self.chosen.update(range(min(i,self.anchor),max(i,self.anchor)+1))
        else:
            self.chosen.symmetric_difference_update([i])
            self.anchor=i
        if custom:
            prior=set(self.order)
            self.order=[n for n in self.order if n in self.chosen]+sorted(self.chosen-prior)
        else:self.order=sorted(self.chosen)

def raster(page,w,h):
    r=page.rect
    if r.is_empty or r.is_infinite:raise ValueError('Nieprawidłowe wymiary strony.')
    z=min(w/r.width,h/r.height)
    return page.get_pixmap(matrix=eng.pdf.Matrix(z,z),colorspace=eng.pdf.csRGB,
                           alpha=False,annots=True).tobytes('ppm')

def photo(widget,raw):
    return tk.PhotoImage(master=widget,data=raw,format='PPM')

def action(row,label,fn,**kwargs):
    b=tk.Button(row,text=label,font=row.winfo_toplevel().ui,padx=7,pady=2,command=fn,**kwargs)
    b.pack(side='left',padx=2)
    return b

def sized(parent,title,width,height,min_width,min_height):
    d=ui.window(parent,title)
    d.resizable(True,True)
    sw,sh=d.winfo_screenwidth()-44,d.winfo_screenheight()-95
    d.minsize(min(min_width,sw),min(min_height,sh))
    d.initial_size=(min(width,sw),min(height,sh))
    return d

def canvas_area(parent):
    box=tk.Frame(parent,bd=2,relief='sunken')
    box.pack(fill='both',expand=True)
    scroll=tk.Scrollbar(box)
    scroll.pack(side='right',fill='y')
    cv=tk.Canvas(box,width=1,height=1,highlightthickness=0,bd=0,bg='white',
                 yscrollcommand=scroll.set,takefocus=True,yscrollincrement=24)
    cv.pack(fill='both',expand=True)
    scroll.config(command=cv.yview)
    def wheel(e):
        cv.yview_scroll(-max(1,abs(e.delta)//120)*3 if e.delta>0 else max(1,abs(e.delta)//120)*3,'units')
        return 'break'
    cv.bind('<MouseWheel>',wheel)

    return cv,scroll

def enlarge(parent,doc,index):
    d=sized(parent,'Podgląd strony',750,845,455,350)
    tools=tk.Frame(d)
    tools.pack(fill='x',padx=6,pady=5)
    label=tk.Label(tools,font=d.ui,width=18)
    factor=1.0
    pending=None
    def paint():
        nonlocal pending
        pending=None
        w,h=cv.winfo_width(),cv.winfo_height()
        if min(w,h)<32:return
        cv.delete('all')
        try:
            raw=raster(doc[index],min(3400,(w-32)*factor),min(4200,(h-32)*factor))
            cv.pic=photo(cv,raw)
            pw,ph=cv.pic.width(),cv.pic.height()
            x,y=max(12,(w-pw)//2),max(12,(h-ph)//2)
            cv.create_rectangle(x-1,y-1,x+pw,y+ph,outline='black')
            cv.create_image(x,y,image=cv.pic,anchor='nw')
            cv.config(scrollregion=(0,0,max(w,x+pw+14),max(h,y+ph+14)))
        except Exception:
            cv.create_text(w//2,h//2,text='Nie można wyświetlić strony.',fill='white',font=d.ui)
    def refresh(event=None):
        nonlocal pending
        if pending is not None:d.after_cancel(pending)
        pending=d.after(55,paint)
    def change(n):
        nonlocal index
        index=max(0,min(len(doc)-1,index+n))
        label.config(text=f'Strona {index+1} z {len(doc)}')
        prev.config(state='normal' if index else 'disabled')
        nxt.config(state='normal' if index<len(doc)-1 else 'disabled')
        cv.yview_moveto(0)
        cv.xview_moveto(0)
        refresh()
    def zoom(f):
        nonlocal factor
        factor=min(4,max(1,factor*f))
        refresh()
    def close():
        if pending is not None:d.after_cancel(pending)
        d.destroy()
    prev=action(tools,'◀',lambda:change(-1))
    label.pack(side='left')
    nxt=action(tools,'▶',lambda:change(1))
    action(tools,'−',lambda:zoom(.8))
    action(tools,'+',lambda:zoom(1.25))
    tk.Button(tools,text='Zamknij',font=d.ui,command=close).pack(side='right')
    sx=tk.Scrollbar(d,orient='horizontal')
    sx.pack(side='bottom',fill='x')
    cv,scroll=canvas_area(d)
    cv.config(bg='#808080',xscrollcommand=sx.set,yscrollincrement=1)
    sx.config(command=cv.xview)
    cv.bind('<Configure>',refresh)
    for k,n in [('Left',-1),('Right',1),('Prior',-1),('Next',1)]:
        d.bind('<'+k+'>',lambda e,n=n:change(n))
    change(0)
    ui.modal(d,cv,close)

def visible(total,width,height,top,cell,row):
    cols=max(1,width//cell)
    rows=(total+cols-1)//cols
    first=max(0,int(top//row))*cols
    last=min(total,(int((top+height)//row)+1)*cols)
    return cols,rows*row,range(first,last)

class Sheet:
    """Only keep the visible tiles plus a small LRU of rendered pages."""
    def __init__(self,parent,change=None):
        self.dialog=parent.winfo_toplevel()
        self.change=change
        self.caption=None
        self.focus_change=None
        self.doc=None
        self.selection=None
        self.index=0
        self.cell,self.row=166,215
        self.cols=1
        self.queue=[]
        self.cache=OrderedDict()
        self.on_screen={}
        self.pending=None
        self.paint_id=None
        self.jump=None
        self.empty='Dodaj dokumenty PDF, aby zobaczyć strony.'
        cv,self.scroll=canvas_area(parent)
        self.cv=cv
        cv.config(bg='#868686',cursor='arrow',yscrollincrement=1)
        def scroll_command(*args):
            if args[0]=='scroll' and args[2]=='units':
                self.scrollbar('scroll',int(args[1])*40,'units')
            else:self.scrollbar(*args)
        self.scroll.config(command=scroll_command)
        cv.bind('<Configure>',self.redraw)
        cv.bind('<MouseWheel>',self.wheel)
        if sys.platform.startswith('linux'):
            cv.bind('<Button-4>',lambda e:self.scrollbar('scroll',-74,'units'))
            cv.bind('<Button-5>',lambda e:self.scrollbar('scroll',74,'units'))
        cv.bind('<Button-1>',self.click)
        cv.bind('<Button-3>',self.inspect)
        cv.bind('<Return>',lambda e:self.inspect())
        cv.bind('<space>',lambda e:self.toggle(self.index,False))
        for key in ('Up','Down','Left','Right','Prior','Next','Home','End'):
            cv.bind('<'+key+'>',self.key)
        cv.bind('<Destroy>',self.stop)
    def stop(self,event=None):
        for job in (self.pending,self.paint_id):
            if job is not None:self.dialog.after_cancel(job)
        self.pending=self.paint_id=None
        self.queue.clear()
        if event is not None:
            self.cache.clear()
            self.on_screen.clear()
            self.doc=None
    def set_document(self,doc,index=0,selection=None,keep=False):
        self.stop()
        if self.doc is not doc:self.cache.clear()
        self.doc=doc
        self.selection=selection
        self.index=self.jump=index
        self.on_screen.clear()
        self.cv.delete('all')
        if not keep:self.cv.yview_moveto(0)
        self.redraw()
    def scrollbar(self,*args):
        self.jump=None
        self.cv.yview(*args)
        self.redraw()
    def wheel(self,e):
        amount=max(1,abs(e.delta)//120)*84
        self.scrollbar('scroll',-amount if e.delta>0 else amount,'units')
        return 'break'
    def redraw(self,event=None):
        if self.pending is None:self.pending=self.dialog.after_idle(self.paint)
    def paint(self):
        self.pending=None
        cv=self.cv
        w,h=cv.winfo_width(),cv.winfo_height()
        if w<10 or h<10:return
        cv.delete('all')
        self.on_screen.clear()
        self.queue.clear()
        if self.doc is None:
            cv.configure(scrollregion=(0,0,w,h))
            cv.create_text(w/2,h/2,text=self.empty,fill='white',font=self.dialog.ui,width=max(60,w-30),justify='center')
            return
        total=len(self.doc)
        cols,length,_=visible(total,w,h,0,self.cell,self.row)
        if cols!=self.cols and self.jump is None:
            self.jump=min(total-1,max(0,int(cv.canvasy(0)//self.row))*self.cols)
        self.cols=cols
        cv.configure(scrollregion=(0,0,w,max(length,h)))
        if self.jump is not None:
            y=self.jump//cols*self.row
            top=cv.canvasy(0)
            if y<top or y+self.row>top+h:
                cv.yview_moveto(max(0,(y-max(0,(h-self.row)//2))/max(1,length)))
            self.jump=None
        top=cv.canvasy(0)
        _,_,pages=visible(total,w,h,top,self.cell,self.row)
        for i in pages:
            row,col=divmod(i,cols)
            x=int((col+.5)*w/cols)
            y=row*self.row
            boxw=min(self.cell//2-5,w//(cols*2)-4)
            selected=self.selection is not None and i in self.selection.chosen
            accent=selected or (self.selection is None and i==self.index)
            if accent:
                cv.create_rectangle(x-boxw,y+5,x+boxw,y+self.row-5,fill=NAVY,outline='#fff')
            if i==self.index:
                cv.create_rectangle(x-boxw+2,y+7,x+boxw-2,y+self.row-7,dash=(2,2),outline='white' if accent else 'black')
            cy=y+(self.row-26)//2
            token=cv.create_text(x,cy,text='…',font=self.dialog.ui,fill='white')
            cy2=y+self.row-21
            if self.selection is not None:
                cx=x-52
                cv.create_rectangle(cx-7,cy2-7,cx+7,cy2+7,fill='white',outline='black')
                if selected:
                    cv.create_line(cx-5,cy2,cx-1,cy2+4,cx+5,cy2-5,width=2,fill=NAVY)
            cv.create_text(x+(8 if self.selection is not None else 0),cy2,text=self.caption(i) if self.caption else f'Strona {i+1}',
                           fill='white',font=self.dialog.ui)
            key=self.cache_key(i)
            if key in self.cache:self.show(i,x,cy,token,self.cache[key])
            else:self.queue.append((i,x,cy,token))
        if self.queue and self.paint_id is None:self.paint_id=self.dialog.after(1,self.next_image)
    def cache_key(self,i):
        # Output references are stable even while dragging pages to new positions.
        return self.doc.plan.order[i] if isinstance(self.doc,OutputView) else i
    def next_image(self):
        self.paint_id=None
        if not self.queue or self.doc is None:return
        i,x,y,token=self.queue.pop(0)
        try:
            img=photo(self.cv,raster(self.doc[i],self.cell-30,self.row-56))
            self.cache[self.cache_key(i)]=img
            if len(self.cache)>64:self.cache.popitem(last=False)
            self.show(i,x,y,token,img)
        except Exception:self.cv.itemconfigure(token,text='Brak podglądu')
        if self.queue:self.paint_id=self.dialog.after(1,self.next_image)
    def show(self,i,x,y,token,img):
        self.on_screen[i]=img
        self.cache.move_to_end(self.cache_key(i))
        self.cv.delete(token)
        a,b=x-img.width()//2,y-img.height()//2
        self.cv.create_rectangle(a-1,b-1,a+img.width(),b+img.height(),outline='black')
        self.cv.create_image(a,b,anchor='nw',image=img)
    def hit(self,event):
        if self.doc is None:return None
        w=max(1,self.cv.winfo_width())
        row=int(self.cv.canvasy(event.y)//self.row)
        col=event.x*self.cols//w
        i=row*self.cols+col
        return i if 0<=col<self.cols and 0<=i<len(self.doc) else None
    def inspect(self,event=None):
        i=self.index if event is None else self.hit(event)
        if self.doc is None or i is None:return
        self.index=i
        if self.focus_change:self.focus_change()
        self.redraw()
        enlarge(self.dialog,self.doc,i)
        self.cv.focus_set()
    def toggle(self,i,shift):
        if self.doc is None:return
        self.index=i
        if self.selection is not None:
            self.selection.click(i,shift)
            self.change()
        self.redraw()
    def click(self,e):
        self.cv.focus_set()
        i=self.hit(e)
        if i is None:return
        if self.selection is None:self.inspect(e)
        else:self.toggle(i,bool(e.state&1))
    def key(self,e):
        if self.doc is None:return
        step=self.cols*max(1,self.cv.winfo_height()//self.row)
        delta={'Up':-self.cols,'Down':self.cols,'Left':-1,'Right':1,'Prior':-step,'Next':step,
               'Home':-len(self.doc),'End':len(self.doc)}[e.keysym]
        self.index=self.jump=max(0,min(len(self.doc)-1,self.index+delta))
        if self.focus_change:self.focus_change()
        self.redraw()
        return 'break'

def select_pages(parent,doc,current):
    d=sized(parent,'Wyodrębnij strony',850,620,660,390)
    state=Selection(len(doc),current)
    result=None
    tools=tk.Frame(d)
    tools.pack(fill='x',padx=7,pady=(7,5))
    bottom=tk.Frame(d)
    bottom.pack(side='bottom',fill='x',padx=7,pady=(4,9))
    bar=tk.Frame(d)
    bar.pack(side='bottom',fill='x',padx=9,pady=(7,2))
    host=tk.Frame(d)
    host.pack(fill='both',expand=True,padx=8)
    count=tk.Label(bottom,font=d.ui,anchor='w')
    count.pack(side='left',padx=3)
    tk.Label(bar,text='Strony',font=d.ui).pack(side='left')
    spec=tk.StringVar(d,value=str(current+1))
    entry=tk.Entry(bar,bg='white',font=d.ui,textvariable=spec,exportselection=False)
    entry.pack(side='left',fill='x',expand=True,padx=(9,5))
    tk.Label(bar,text='np. 1, 3-5, 8',font=d.ui).pack(side='left')
    syncing=False
    def update():
        nonlocal syncing
        syncing=True
        try:spec.set(specification(state.order))
        finally:syncing=False
        entry.xview_moveto(0)
        status()
        sheet.redraw()
    def status(error=None):
        entry.config(fg='#900000' if error else 'black')
        count.config(text=error or f'Zaznaczono {len(state.order)} z {len(doc)} stron',fg='#900000' if error else NAVY)
        accept_btn.config(state='normal' if state.order and not error else 'disabled')
    def typed(*args):
        if syncing:return
        try:
            order=eng.pages(spec.get(),len(doc)) if spec.get().strip() else []
            state.set(order)
            if order:
                state.anchor=sheet.index=sheet.jump=order[0]
            status()
        except ValueError:
            state.set([])
            status('Popraw zakres stron.')
        sheet.redraw()
    def set_pages(indices):
        state.set(indices)
        state.anchor=sheet.index
        update()
    def accept():
        nonlocal result
        if not state.order:
            entry.focus_set()
            d.bell()
            return
        result=specification(state.order)
        d.destroy()
    sheet=Sheet(host,update)
    sheet.set_document(doc,current,state)
    action(tools,'Wszystkie',lambda:set_pages(range(len(doc))))
    action(tools,'Wyczyść',lambda:set_pages([]))
    action(tools,'Podgląd',sheet.inspect)
    tk.Label(tools,text='Kliknij, aby zaznaczyć. Shift dodaje zakres. PPM powiększa.',font=d.ui).pack(side='left',padx=8)
    buttons=tk.Frame(bottom)
    buttons.pack(side='right')
    accept_btn=ui.button(buttons,'Wyodrębnij…',accept,True)
    ui.button(buttons,'Anuluj',d.destroy)
    spec.trace_add('write',typed)
    sheet.cv.bind('<Control-a>',lambda e:set_pages(range(len(doc))))
    entry.bind('<Return>',lambda e:accept())
    status()
    ui.modal(d,sheet.cv,d.destroy)
    return result

IMAGE_MASK=' '.join('*'+s for s in IMAGES)

class Drag:
    """Canvas drag with a visible insertion edge and automatic vertical scrolling."""
    def __init__(self,cv,get_index,select,move,show,scroll,defer=False):
        self.defer=defer
        self.cv=cv
        self.hit,self.select,self.move,self.show,self.scroll=get_index,select,move,show,scroll
        self.origin=self.job=None
        self.active=False
        cv.bind('<Button-1>',self.press)
        cv.bind('<B1-Motion>',self.motion)
        cv.bind('<ButtonRelease-1>',self.release)
        cv.bind('<Destroy>',self.cancel,add='+')
    def cancel(self,e=None):
        if self.job is not None:self.cv.after_cancel(self.job)
        self.job=self.origin=None
        self.active=False
        if e is None:
            self.cv.delete('drop')
            self.cv.config(cursor='arrow')
    def press(self,e):
        self.cancel()
        self.cv.focus_set()
        i=self.hit(e)
        if i is None:return
        self.origin=i
        self.pos=(e.x,e.y)
        if not self.defer:self.select(i)
    def motion(self,e):
        if self.origin is None:return
        if not self.active and max(abs(e.x-self.pos[0]),abs(e.y-self.pos[1]))<5:return
        self.active=True
        self.cv.config(cursor='fleur')
        self.pointer=e
        if self.job is None:self.step()
    def step(self):
        self.job=None
        if not self.active:return
        e=self.pointer
        cv=self.cv
        direction=-1 if e.y<20 else (1 if e.y>cv.winfo_height()-20 else 0)
        if direction:
            self.scroll(direction)
            cv.after_idle(self.indicator)
        else:self.indicator()
        self.job=cv.after(55,self.step)
    def indicator(self):
        if not self.active:return
        e=self.pointer
        self.cv.delete('drop')
        dest=self.hit(e,True)
        if dest is not None and dest!=self.origin:self.show(self.origin,dest)
    def release(self,e):
        start=self.origin
        end=self.hit(e,True) if self.active else None
        self.cancel()
        if start is None:return
        if end is not None and start!=end:self.move(start,end)
        elif self.defer and end is None:self.select(start)

class MergeDialog:
    ROW=75
    def __init__(self,parent,types,images=False):
        self.parent,self.types=parent,types
        self.images=images
        self.plan=Plan()
        self.files=self.plan.files
        self.view=OutputView(self.plan)
        self.current=-1
        self.result=False
        self.output_index=0
        self.active=None
        self.covers={}
        d=self.d=sized(parent,'Utwórz PDF z obrazów' if images else 'Połącz dokumenty i obrazy',1120,700,835,455)
        tools=tk.Frame(d)
        tools.pack(fill='x',padx=6,pady=(7,5))
        self.add_btn=action(tools,'Dodaj pliki…',self.add)
        self.up=action(tools,'W górę',lambda:self.shift(-1))
        self.down=action(tools,'W dół',lambda:self.shift(1))
        self.remove=action(tools,'Usuń z listy',lambda:self.shift(0))
        tk.Label(tools,text='Przeciągaj pliki po lewej lub strony w „Wyniku”. PPM powiększa.',font=d.ui,anchor='w').pack(side='left',padx=9,fill='x',expand=True)
        footer=tk.Frame(d)
        footer.pack(side='bottom',fill='x',padx=7,pady=8)
        commands=tk.Frame(footer)
        commands.pack(side='right')
        self.join=ui.button(commands,'Zapisz PDF…',self.run,True)
        ui.button(commands,'Anuluj',d.destroy)
        self.summary=tk.Label(footer,text='',font=d.ui,fg=NAVY,anchor='w',width=1)
        self.summary.pack(side='left',padx=3,fill='x',expand=True)
        self.path=tk.Entry(d,bg='white',readonlybackground='white',font=d.ui,bd=1,relief='sunken')
        self.path.pack(side='bottom',fill='x',padx=8,pady=(4,0))
        left=tk.Frame(d,width=322)
        left.pack(side='left',fill='y',padx=(8,4))
        left.pack_propagate(False)
        right=tk.Frame(d)
        right.pack(side='left',fill='both',expand=True,padx=(3,8))
        tk.Label(left,text=' Pliki źródłowe',font=d.ui,anchor='w').pack(fill='x',pady=(5,7))
        self.list,self.scroll=canvas_area(left)
        self.list.configure(yscrollincrement=15)
        self.list.bind('<Configure>',lambda e:self.draw())
        self.list.bind('<MouseWheel>',lambda e:self.list.yview_scroll(-5 if e.delta>0 else 5,'units'))
        self.list.bind('<Up>',lambda e:self.select(self.current-1))
        self.list.bind('<Down>',lambda e:self.select(self.current+1))
        self.list.bind('<Delete>',lambda e:self.shift(0))
        self.file_drag=Drag(self.list,self.file_hit,self.select,self.move_source,self.file_line,
                            lambda dy:self.list.yview_scroll(dy,'units'),defer=True)
        tabs=tk.Frame(right)
        tabs.pack(fill='x',pady=(0,4))
        self.input_btn=action(tabs,'Wybierz strony',lambda:self.switch(False))
        self.output_btn=action(tabs,'Wynik (0)',lambda:self.switch(True))
        self.source_tools=tk.Frame(tabs)
        action(self.source_tools,'Wszystkie',lambda:self.choose(True))
        action(self.source_tools,'Wyczyść',lambda:self.choose(False))
        self.result_tools=tk.Frame(tabs)
        action(self.result_tools,'◀',lambda:self.nudge(-1))
        action(self.result_tools,'▶',lambda:self.nudge(1))
        action(self.result_tools,'Usuń stronę',self.exclude)
        action(tabs,'Podgląd',lambda:self.sheet.inspect())
        self.heading=tk.Label(right,text='',font=d.ui,anchor='w',width=1)
        self.heading.pack(fill='x',pady=(0,4))
        self.sheet=Sheet(right,self.selection_changed)
        self.sheet.focus_change=self.describe
        self.sheet.cv.bind('<Delete>',lambda e:self.exclude())
        self.sheet.cv.bind('<Control-a>',lambda e:self.choose(True))
        self.sheet.cv.bind('<space>',self.space)
        self.page_drag=Drag(self.sheet.cv,self.page_hit,self.select_page,self.move_page,self.page_line,
                            lambda dy:self.sheet.scrollbar('scroll',dy*26,'units'))
        self.refresh()
    def draw(self):
        c=self.list
        c.delete('all')
        w=max(100,c.winfo_width())
        c.config(scrollregion=(0,0,w,len(self.files)*self.ROW))
        if not self.files:
            c.create_text(w//2,40,text='Wybierz „Dodaj pliki…”.',font=self.d.ui,fill='black')
        for i,item in enumerate(self.files):
            y=i*self.ROW
            chosen=self.current==i
            if chosen:c.create_rectangle(0,y,w,y+self.ROW,fill=NAVY,outline='')
            c.create_image(33,y+self.ROW//2,image=self.covers[item])
            label=item.path.name
            if len(label)>28:label=label[:15]+'…'+label[-12:]
            c.create_text(67,y+22,anchor='w',text=f'{i+1}.  {label}',font=self.d.ui,fill='white' if chosen else 'black')
            c.create_text(67,y+48,anchor='w',text=f'Wybrano {len(item.selection.chosen)} z {item.count}',font=self.d.ui,fill='white' if chosen else NAVY)
            c.create_line(0,y+self.ROW-1,w,y+self.ROW-1,fill=BG)
    def file_hit(self,e,drop=False):
        i=int(self.list.canvasy(e.y)//self.ROW)
        if drop and self.files:return max(0,min(i,len(self.files)-1))
        return i if 0<=i<len(self.files) else None
    def file_line(self,a,b):
        y=(b+int(b>a))*self.ROW
        y=max(2,min(y,len(self.files)*self.ROW-2))
        self.list.create_line(0,y,self.list.winfo_width(),y,width=4,fill='#d00000',tags='drop')
    def page_hit(self,e,drop=False):
        s=self.sheet
        if not self.result:
            if not drop and s.doc is not None:s.click(e)
            return None
        if not self.plan.order:return None
        if not drop:return s.hit(e)
        col=max(0,min(s.cols-1,e.x*s.cols//max(1,s.cv.winfo_width())))
        row=int(s.cv.canvasy(e.y)//s.row)
        return min(len(self.plan.order)-1,max(0,row*s.cols+col))
    def page_line(self,a,b):
        s=self.sheet
        row,col=divmod(b,s.cols)
        x=int((col+int(b>a))*s.cv.winfo_width()/s.cols)
        x=max(4,min(x,s.cv.winfo_width()-4))
        y=row*s.row
        s.cv.create_line(x,y+5,x,y+s.row-5,width=5,fill='#ffdf35',tags='drop')
    def select(self,i):
        if not 0<=i<len(self.files):return
        self.current=i
        self.switch(False)
    def select_page(self,i):
        self.sheet.index=i
        self.sheet.redraw()
        self.describe()
    def move_page(self,a,b):
        if not self.result or not 0<=b<len(self.plan.order):return
        self.plan.move_page(a,b)
        self.output_index=b
        self.refresh(keep=True)
    def nudge(self,delta):
        self.move_page(self.sheet.index,self.sheet.index+delta)
    def space(self,e):
        if self.result:self.sheet.inspect()
        elif self.sheet.doc is not None:self.sheet.toggle(self.sheet.index,False)
        return 'break'
    def exclude(self):
        if not self.result or not self.plan.order:return
        i=self.sheet.index
        item,page=self.plan.order.pop(i)
        item.selection.set(sorted(self.plan.selected(item)))
        self.output_index=min(i,max(0,len(self.plan.order)-1))
        self.refresh(keep=True)
    def switch(self,result):
        if self.result:self.output_index=self.sheet.index
        self.result=result
        self.refresh()
    def add(self):
        mask=tuple('*'+x for x in IMAGES)
        types=[('Obrazy',mask),('Dokument PDF','*.pdf'),('Wszystkie pliki','*.*')]
        if not self.images:types.insert(0,('PDF i obrazy',('*.pdf',)+mask))
        names=fd.askopenfilenames(parent=self.d,title='Dodaj dokumenty lub obrazy',filetypes=types)
        start=len(self.files)
        errors=[]
        self.d.config(cursor='watch')
        try:
            for n,path in enumerate(names):
                self.summary.config(text=f'Wczytywanie pliku {n+1} z {len(names)}…')
                self.d.update_idletasks()
                try:
                    item=Source.read(path)
                    item.selection=Selection(item.count,0)
                    item.selection.set(range(item.count))
                    self.covers[item]=photo(self.list,item.cover)
                    self.plan.add(item)
                except Exception as exc:errors.append(f'{Path(path).name} — {exc}')
        finally:self.d.config(cursor='')
        if len(self.files)>start:
            self.current=start
            self.switch(self.images or self.result)
            self.list.focus_set()
        else:self.update_counts()
        if errors:ui.showwarning('Nie dodano części plików','\n'.join(errors[:5]),parent=self.d)
    def move_source(self,a,b):
        if not 0<=b<len(self.files) or a==b:return
        self.plan.move_source(a,b)
        self.current=b
        self.output_index=next((k for k,(src,_) in enumerate(self.plan.order) if src is self.files[b]),0)
        self.refresh()
    def shift(self,delta):
        n=self.current
        if n<0 or not 0<=n+delta<len(self.files):return
        if delta:return self.move_source(n,n+delta)
        item=self.files[n]
        self.plan.remove(item)
        self.covers.pop(item,None)
        self.current=min(n,len(self.files)-1)
        if item in self.view.cache:self.view.cache.pop(item).close()
        self.refresh()
    def choose(self,all_pages):
        if self.result or self.active is None or self.sheet.doc is None:return
        self.active.selection.set(range(self.active.count) if all_pages else [])
        self.active.selection.anchor=self.sheet.index
        self.selection_changed()
        self.sheet.redraw()
    def selection_changed(self):
        self.plan.choose(self.active,self.active.selection.chosen)
        self.update_counts()
        self.draw()
        self.describe()
    def update_counts(self):
        size=len(self.plan.order)
        self.summary.config(text=f'Pliki — {len(self.files)}     Wybrane strony — {size} z {sum(f.count for f in self.files)}')
        self.output_btn.config(text=f'Wynik ({size})')
        self.join.config(state='normal' if size else 'disabled')
    def caption(self,i):
        item,page=self.plan.order[i]
        return f'{i+1}.   Plik {self.files.index(item)+1} / str. {page+1}'
    def describe(self):
        item=self.active
        label='Dodaj pliki PDF lub obrazy.'
        if self.result:
            if self.plan.order:
                i=self.sheet.index
                item,n=self.plan.order[i]
                label=f'Wynik • strona {i+1} z {len(self.plan.order)}     —     {item.path.name}  (str. {n+1})'
            else:label='Wynik jest pusty.'
        elif item is not None:label=f'{item.path.name}     —     Kliknij stronę, aby ją dodać lub pominąć. Shift zaznacza zakres.'
        self.heading.config(text=label)
        self.path.config(state='normal')
        self.path.delete(0,'end')
        self.path.insert(0,str(item.path) if item else '')
        self.path.xview_moveto(1)
        self.path.config(state='readonly')
    def refresh(self,keep=False):
        if self.active is not None:self.active.index=self.sheet.index
        self.active=None
        n=self.current
        self.draw()
        self.update_counts()
        for b,ok in [(self.up,n>0),(self.down,0<=n<len(self.files)-1),(self.remove,n>=0)]:
            b.config(state='normal' if ok else 'disabled')
        if n>=0:
            top=self.list.canvasy(0)
            h=self.list.winfo_height()
            y=n*self.ROW
            if y<top or y+self.ROW>top+h:
                self.list.yview_moveto(max(0,(y-max(0,h-self.ROW)//2)/(len(self.files)*self.ROW)))
        self.source_tools.pack_forget()
        self.result_tools.pack_forget()
        (self.result_tools if self.result else self.source_tools).pack(side='left',padx=4)
        for tab,on in [(self.input_btn,not self.result),(self.output_btn,self.result)]:
            tab.config(relief='sunken' if on else 'raised',fg=NAVY if on else 'black')
        self.sheet.caption=self.caption if self.result else None
        self.output_index=max(0,min(self.output_index,len(self.plan.order)-1))
        self.sheet.empty='Dodaj dokumenty PDF lub obrazy.'
        if self.result:
            self.sheet.empty='Zaznacz strony w widoku „Wybierz strony”.'
            self.sheet.set_document(self.view if self.plan.order else None,self.output_index,keep=keep)
        elif n>=0:
            item=self.active=self.files[n]
            try:
                item.check()
                self.sheet.set_document(self.view.document(item),item.index,item.selection)
            except Exception as exc:
                self.sheet.empty=str(exc)
                self.sheet.set_document(None)
        else:self.sheet.set_document(None)
        self.describe()
    def run(self):
        if not self.plan.order:return
        name=fd.asksaveasfilename(title='Zapisz wynik jako PDF',initialfile='Obrazy.pdf' if self.images else 'Połączone.pdf',
            parent=self.d,defaultextension='.pdf',filetypes=[self.types[0]])
        if not name:return
        parent=self.parent
        def approve(src,data,report):
            if parent.consent and parent.path==Path(src).resolve() and data==parent.data:return True
            return ui.message('Połącz dokumenty PDF',Path(src).name+'\n'+report.label+
                '\n\nPodpis źródłowy nie obejmie nowego PDF-u. Dodać wybrane strony do wyniku?',
                'warn',self.d,(('Dodaj',True),('Anuluj',False)),default=1)
        try:
            if Path(name).suffix.lower()!='.pdf':raise ValueError('Wybierz nazwę zakończoną na .pdf.')
            self.d.config(cursor='watch')
            self.d.update_idletasks()
            data=self.plan.compose(approve)
            eng.write_copy(name,data,[f.path for f in self.files]+[parent.path])
        except InterruptedError:return
        except Exception as exc:
            ui.showerror('Nie udało się utworzyć PDF-u',str(exc),parent=self.d)
            return
        finally:self.d.config(cursor='')
        self.d.destroy()
        parent.action.set('Zapisano PDF • '+name)
        ui.showinfo('Gotowe','Zapisano nowy dokument PDF w pliku\n'+name,parent=parent)
    def show(self):
        if self.images:self.d.after(120,self.add)
        try:ui.modal(self.d,self.add_btn,self.d.destroy)
        finally:
            self.view.close()
            self.covers.clear()
