# SPDX-License-Identifier: AGPL-3.0-or-later
"""Polish classic dialogs with flat client areas."""
import tkinter as tk
import webbrowser
import windowicon
from signatures import GOV

BG='#c0c0c0'
NAVY='#005434'

def window(parent,title):
    p=parent if parent is not None else tk._default_root
    d=tk.Toplevel(p,bg=BG,bd=0,relief='flat',highlightthickness=0)
    d.withdraw()
    d.title(title)
    d.resizable(False,False)
    d.transient(p)
    if isinstance(d,tk.Misc):windowicon.attach(d,default=False)
    d.ui=getattr(p,'ui',('Tahoma',-14))
    d.parent_window=p
    return d

def place(d):
    p=d.parent_window
    d.update_idletasks()
    explicit=getattr(d,'initial_size',None)
    w,h=explicit or (d.winfo_reqwidth(),d.winfo_reqheight())
    x=p.winfo_rootx()+(p.winfo_width()-w)//2
    y=p.winfo_rooty()+(p.winfo_height()-h)//2
    if 0<=p.winfo_rootx()<p.winfo_screenwidth():
        x=max(0,min(x,p.winfo_screenwidth()-w-12))
        y=max(0,min(y,p.winfo_screenheight()-h-65))
    d.geometry((f'{w}x{h}' if explicit else '')+f'+{x}+{y}')
    d.deiconify()
    d.lift()

def modal(d,focus,cancel):
    previous=d.grab_current()
    d.protocol('WM_DELETE_WINDOW',cancel)
    d.bind('<Escape>',lambda e:cancel())
    place(d)
    d.grab_set()
    focus.focus_set()
    d.wait_window()
    if previous is not None and previous.winfo_exists():
        previous.grab_set()
        previous.focus_set()

def mark(frame,kind):
    c=tk.Canvas(frame,width=36,height=36,bd=0,highlightthickness=0,bg=BG)
    c.pack(side='left',anchor='n',padx=(0,12))
    if kind=='warn':
        c.create_polygon(2,31,17,2,33,31,fill='#ffff00',outline='black',width=2)
        c.create_text(17,21,text='!',font=('Arial',-20,'bold'))
    else:
        c.create_oval(1,1,31,31,outline='black',fill=('#b40000' if kind=='error' else NAVY))
        c.create_text(16,16,text={'error':'×','question':'?'}.get(kind,'i'),font=('Times New Roman',-26,'bold'),fill='white')

def button(row,text,fn,primary=False):
    b=tk.Button(row,text=text,padx=10,pady=3,width=max(9,len(text)+1),bd=2,relief='raised',
                font=row.winfo_toplevel().ui,command=fn,default='active' if primary else 'disabled')
    b.pack(side='left',padx=3)
    b.bind('<Return>',lambda e:(b.invoke(),'break')[1])
    return b

def message(title,text,kind='info',parent=None,choices=(('OK',True),),default=0,initial=None,gov=False):
    d=window(parent,title)
    body=tk.Frame(d)
    body.pack(fill='both',padx=16,pady=(18,13))
    mark(body,kind)
    content=tk.Frame(body)
    content.pack(side='left',fill='both',expand=True)
    tk.Label(content,text=text,font=d.ui,anchor='w',justify='left',wraplength=460).pack(fill='x')
    entry=None
    if initial is not None:
        entry=tk.Entry(content,bg='white',font=d.ui,width=40,bd=2,relief='sunken')
        entry.pack(fill='x',pady=(8,0))
        entry.insert(0,initial)
        entry.selection_range(0,'end')
    result=None
    def close(value=None):
        nonlocal result
        result=entry.get() if entry is not None and value else value
        d.destroy()
    def verify():
        if not webbrowser.open(GOV):showerror('Przeglądarka','Otwórz w przeglądarce adres\n'+GOV,parent=d)
    row=tk.Frame(d)
    row.pack(padx=12,pady=(0,12))
    if gov:button(row,'Otwórz GOV.pl',verify)
    for n,(label,value) in enumerate(choices):
        b=button(row,label,lambda v=value:close(v),n==default)
        if n==default:focus=b
    if entry is not None:entry.bind('<Return>',lambda e:close(True))
    modal(d,entry if entry is not None else focus,close)
    return result

def showinfo(title,text,parent=None):return message(title,text,parent=parent)
def showwarning(title,text,parent=None):return message(title,text,'warn',parent)
def showerror(title,text,parent=None):return message(title,text,'error',parent)
def askstring(title,text,initialvalue='',parent=None):
    return message(title,text,'question',parent,(('OK',True),('Anuluj',None)),initial=initialvalue)
def askokcancel(title,text,parent=None):
    return message(title,text,'question',parent,(('Kontynuuj',True),('Anuluj',None)),default=1)
def unsaved(parent):
    return message('Niezapisane zmiany','Czy zapisać zmiany w dokumencie?\n\nJeśli pominiesz zapis, zmiany przepadną.',
                   'question',parent,(('Zapisz',True),('Pomiń zapis',False),('Anuluj',None)))
def edit_signed(parent,report,path,details=False):
    if report.signatures:
        text='Wykryto podpis elektroniczny. Czy chcesz edytować ten PDF?'
    elif report.timestamps:
        text='Wykryto znacznik czasu. Czy chcesz edytować ten PDF?'
    else:
        text='Nie udało się potwierdzić, czy PDF zawiera podpis. Czy włączyć edycję?'
    if path:text=path.name+'\n\n'+text
    if report.later_data:text+='\nW pliku są już zmiany po podpisie lub znaczniku czasu.'
    text+='\n\nCtrl+S nadpisze ten sam plik bez tworzenia kopii. Zmiany nie będą objęte wcześniejszym podpisem. Zapis może unieważnić podpis.'
    if details:text+='\n\n'+report.details()
    else:text+='\n\nCzytnik nie potwierdza ważności podpisu.'
    return bool(message('Edycja dokumentu',text,'warn',parent,
                (('Tylko odczyt',False),('Edytuj oryginał',True)),default=0,gov=details))

def signatures(parent,report):
    message('Podpisy elektroniczne',report.details(),'warn' if report.locked else 'info',parent,gov=True)

def radio(frame,text,var,value,font):
    # Draw opaque white indicators even when the OS maps radio interiors to gray.
    def glyph(active):
        img=tk.PhotoImage(master=frame,width=15,height=15)
        for y in range(15):
            for x in range(15):
                r=(x-7)**2+(y-7)**2
                if r>45:continue
                if r>=32:c='#333333'
                elif active and r<=8:c='#000000'
                else:c='#ffffff'
                img.put(c,(x,y))
        return img
    normal,marked=glyph(False),glyph(True)
    b=tk.Radiobutton(frame,text=' '+text,variable=var,value=value,font=font,fg='black',
                     indicatoron=False,compound='left',image=normal,selectimage=marked,
                     bg=BG,selectcolor=BG,activebackground=BG,activeforeground='black',
                     relief='flat',bd=0,highlightthickness=1,highlightbackground=BG,
                     highlightcolor=NAVY,padx=3,pady=2)
    b.images=(normal,marked)
    b.pack(side='left',padx=2)

def export_options(parent,word,count,page):
    import engine
    d=window(parent,'Eksport do dokumentu Word' if word else 'Eksport stron do PNG')
    box=tk.LabelFrame(d,text=' Strony ',font=d.ui,bd=2,padx=10,pady=6)
    box.pack(fill='x',padx=12,pady=10)
    pages=tk.StringVar(d,value='all')
    ranges=tk.Entry(box,width=22,bg='white',font=d.ui)
    ranges.insert(0,str(page+1))
    for title,val in [(f'Wszystkie ({count})','all'),(f'Bieżąca ({page+1})','one'),('Zakres','range')]:
        radio(box,title,pages,val,d.ui)
    ranges.pack(side='left',padx=4)
    ranges.bind('<FocusIn>',lambda e:pages.set('range'))
    ranges.bind('<Button-1>',lambda e:pages.set('range'))
    tk.Label(d,text='Wpisz numery lub zakres stron od 1 do '+str(count)+'.',anchor='w',font=d.ui).pack(fill='x',padx=15)
    options=tk.LabelFrame(d,text=' Zawartość DOCX ' if word else ' Rozdzielczość ',font=d.ui,bd=2,padx=10,pady=8)
    options.pack(fill='x',padx=12,pady=10)
    option=tk.IntVar(d,value=0 if word else 150)
    choices=[('Edytowalny tekst i obrazy',0),('Całe strony jako obrazy',1)] if word else [(f'{i} DPI',i) for i in [96,150,200,300]]
    for label,value in choices:
        radio(options,label,option,value,d.ui)
    if word:
        extra=tk.Frame(options)
        extra.pack(side='left',padx=2)
        radio(extra,'Tekst + OCR',option,2,d.ui)
    hint=('„Tekst + OCR” rozpoznaje druk na stronach bez tekstu. Sprawdź odczyt i układ. Strony bez wyniku trafią do Worda jako obrazy.'
          if word else 'Wskaż folder nadrzędny. Czytnik utworzy w nim nowy katalog i zapisze osobny plik PNG dla każdej strony.')
    tk.Label(d,text=hint,font=d.ui,wraplength=455,justify='left',anchor='w').pack(fill='x',padx=15)
    result=None
    def choose():
        nonlocal result
        try:
            scope=pages.get()
            selected=(list(range(count)) if scope=='all' else [page] if scope=='one' else engine.pages(ranges.get(),count))
        except ValueError as exc:
            showwarning('Popraw zakres stron',str(exc),parent=d)
            ranges.focus_set()
            return
        result=selected,option.get()
        d.destroy()
    row=tk.Frame(d)
    row.pack(pady=12,padx=8,anchor='e')
    b=button(row,'Dalej…',choose,True)
    button(row,'Anuluj',d.destroy)
    ranges.bind('<Return>',lambda e:choose())
    modal(d,b,d.destroy)
    return result

class Progress:
    def __init__(self,parent):
        self.d=d=window(parent,'Eksport dokumentu')
        self.cancelled=False
        self.label=tk.Label(d,text='Przygotowywanie dokumentu…',font=d.ui,anchor='w')
        self.label.pack(padx=15,pady=10,fill='x')
        self.bar=tk.Canvas(d,width=340,height=17,bg='white',bd=2,relief='sunken')
        self.bar.pack(padx=15)
        row=tk.Frame(d)
        row.pack(pady=10)
        b=button(row,'Anuluj',self.cancel)
        d.protocol('WM_DELETE_WINDOW',self.cancel)
        d.bind('<Escape>',self.cancel)
        place(d)
        d.grab_set()
        b.focus_set()
    def cancel(self,*args):self.cancelled=True
    def tick(self,n,total):
        import exports
        self.label.config(text=f'Przetworzono {n} z {total} stron')
        self.bar.delete('all')
        self.bar.create_rectangle(2,2,2+round(340*n/total),19,fill=NAVY,outline='')
        self.d.update()
        if self.cancelled:raise exports.Cancelled()
    def close(self):self.d.destroy()
