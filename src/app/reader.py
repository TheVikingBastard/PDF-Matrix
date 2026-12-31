# SPDX-License-Identifier: AGPL-3.0-or-later
if __name__=='__main__':
    from multiprocessing import freeze_support
    freeze_support()
import sys, traceback
from pathlib import Path
import tkinter as tk
import file98 as fd
import identity
import windowicon
import classic,markup,scantext
from selection import SelectionTools
import dialogs as msg
import exports
import previews
import folders
import engine as eng
from icons import icon
from engine import pdf
BG='#c0c0c0'
NAVY=msg.NAVY
FILES=[('Dokument PDF','*.pdf'),('Wszystkie pliki','*.*')]

def _startup_bounds(root):
    """Primary monitor in Tk screen units, excluding the Windows taskbar."""
    work=(0,0,root.winfo_screenwidth(),root.winfo_screenheight())
    frame=(16,58)
    if sys.platform=='win32':
        import ctypes as c
        from ctypes.wintypes import RECT
        api=windowicon._user32()
        r=RECT()
        if api.SystemParametersInfoW(0x0030,0,c.byref(r),0) and r.right>r.left and r.bottom>r.top:
            work=(r.left,r.top,r.right,r.bottom)
        # Standard resizable window with the native menu. Refine once Tk maps it.
        border=RECT()
        if api.AdjustWindowRectEx(c.byref(border),0x00cf0000,True,0):
            frame=(border.right-border.left,border.bottom-border.top)
    return work,frame

def _place_reader(root,work,frame):
    left,top,right,bottom=work
    dw,dh=frame
    available_w=max(1,right-left-dw)
    available_h=max(1,bottom-top-dh)
    w=min(1170,available_w,max(870,available_w-24))
    h=min(845,available_h,max(450,available_h-16))
    x=left+(available_w-w)//2
    y=top+(available_h-h)//2
    root.minsize(min(870,w),min(450,h))
    root.geometry(f'{w}x{h}+{x}+{y}')

def _refine_startup(root,work,estimated):
    if sys.platform!='win32' or root.state()!='normal':return
    import ctypes as c
    from ctypes.wintypes import RECT
    api=windowicon._user32()
    hwnd=api.GetAncestor(root.winfo_id(),windowicon.GA_ROOT)
    rect=RECT()
    if not hwnd or not api.GetWindowRect(c.c_void_p(hwnd),c.byref(rect)):return
    width,height=root.winfo_width(),root.winfo_height()
    if width<=1 or height<=1:return
    frame=(rect.right-rect.left-width,rect.bottom-rect.top-height)
    if frame!=estimated and min(frame)>=0:
        _place_reader(root,work,frame)
        root.update_idletasks()


class Reader(SelectionTools,tk.Tk):
    def __init__(self,check=False):
        identity.app_id()
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        super().__init__()
        self.title(identity.NAME)
        self.start=None
        work,frame=_startup_bounds(self)
        _place_reader(self,work,frame)
        self.configure(bg=BG)
        self.ui=('Tahoma',-max(11,min(15,round(self.winfo_fpixels('1i')/9))))
        self.option_add('*Font',self.ui)
        self.origin=(0,0)
        self.editor=None
        self.draft=None
        self.window_id=None
        self.family=tk.StringVar(value=eng.DEFAULT)
        self.bold=tk.BooleanVar(value=False)
        self.italic=tk.BooleanVar(value=False)
        self.underline=tk.BooleanVar(value=False)
        self.color=tk.StringVar(value='#000000')
        self.line_color=tk.StringVar(value='')
        self.marker=tk.StringVar(value='#ffff00')
        self.marker_on=tk.BooleanVar(value=False)
        self.align=tk.StringVar(value='left')
        self.span=self.textmap=self.anchor=None
        self.painted=False
        self.range_job=None
        self._async_ocr=True
        self.last_size=12
        self.option_add('*Background',BG)
        self.option_add('*activeBackground',BG)
        self.option_add('*Button.borderWidth',2)
        self.option_add('*Button.padY',2)
        self.option_add('*Button.padX',6)
        self.option_add('*highlightThickness',0)
        self.option_add('*Menu.activeBackground',NAVY)
        self.option_add('*Menu.activeForeground','white')
        self.option_add('*selectBackground',NAVY)
        self.option_add('*selectForeground','white')
        self.exporting=False
        self.png_parent=None
        self.consent=False
        self.doc=None
        self.data=None
        self.path=None
        self.page=0
        self.zoom='width'
        self.scale=1
        self.marks=[]
        self.changes=[]
        self.current=-1
        self.drag=None
        self.query=''
        self.type_mode=tk.BooleanVar(value=False)
        self.sidebar=tk.BooleanVar(value=True)
        self.size=tk.StringVar(value='12')
        self.action=tk.StringVar(value='Gotowy')
        self.location=tk.StringVar()
        self.percent=tk.StringVar()
        self.number=tk.StringVar()
        self.resize_id=None
        windowicon.attach(self)
        self.type_icon=icon('Maszyna')
        classic.theme(self)
        self.make_ui()
        self.protocol('WM_DELETE_WINDOW',self.close_app)
        self.update_idletasks()
        if check:
            self.withdraw()
            self.start=identity.home(self)
            return
        _refine_startup(self,work,frame)
        if len(sys.argv)>1:
            try:self.open_path(sys.argv[1])
            except Exception as exc:
                msg.showerror('Nie udało się otworzyć pliku',str(exc),parent=self)
        if self.doc is None:self.start=identity.home(self)

    def home(self):
        if not self.doc or not self.confirm():return
        self.clear_range(True)
        self.doc.close()
        self.doc=self.path=self.data=None
        self.marks=[]
        self.changes=[]
        self.consent=False
        self.current=-1
        self.drag=None
        self.view.delete('all')
        self.photo=None
        self.toc.delete(0,'end')
        self.type_mode.set(False)
        self.start=identity.home(self)
        self.set_controls(False)

    def set_controls(self,enabled):
        for m,index in self.doc_items:m.entryconfigure(index,state='normal' if enabled else 'disabled')

    def report_callback_exception(self,typ,val,tb):
        traceback.print_exception(typ,val,tb)
        msg.showerror(identity.NAME,str(val) or 'Nie udało się wykonać operacji.',parent=self)

    def make_ui(self):
        menu=tk.Menu(self)
        self.config(menu=menu)
        def group(title):
            m=tk.Menu(menu,tearoff=0)
            menu.add_cascade(label=title,menu=m)
            return m
        self.doc_items=[]
        def add(m,title,fn,shortcut='',anytime=False):
            m.add_command(label=title,command=fn,accelerator=shortcut)
            if not anytime:self.doc_items.append((m,m.index('end')))
        m=group('Plik')
        add(m,'Otwórz…',self.choose,'Ctrl+O',anytime=True)
        add(m,'Utwórz PDF z obrazów…',self.images_pdf,anytime=True)
        add(m,'Zamknij dokument',self.home,'Ctrl+W')
        add(m,'Zapisz',self.save,'Ctrl+S')
        add(m,'Zapisz jako…',self.save_as,'Ctrl+Shift+S')
        add(m,'Eksportuj do programu Word (.docx)…',lambda:self.export_document(True))
        add(m,'Eksportuj strony do PNG…',lambda:self.export_document(False))
        if sys.platform=='win32':
            m.add_separator()
            add(m,'Aplikacje domyślne Windows…',identity.default_app,anytime=True)
        m.add_separator()
        add(m,'Zakończ',self.close_app,'Alt+F4',anytime=True)
        m=group('Edycja')
        add(m,'Cofnij zmianę',self.undo,'Ctrl+Z')
        add(m,'Kopiuj tekst',self.copy_text,'Ctrl+C')
        add(m,'Zaznacz tekst na stronie',self.select_page_text,'Ctrl+A')
        m.add_separator()
        add(m,'Popraw wpis…',self.edit)
        add(m,'Usuń wpis',self.delete,'Del')
        m.add_separator()
        add(m,'Znajdź na stronie lub dalej…',self.search,'Ctrl+F')
        add(m,'Znajdź na kolejnej stronie',lambda:self.search(True),'F3')
        m=group('Widok')
        self.doc_items.append((m,classic.menu_toggle(m,'Panel stron',self.sidebar,self.panel)))
        add(m,'Cała strona',lambda:self.magnify('page'))
        add(m,'Szerokość strony',lambda:self.magnify('width'))
        add(m,'100%',lambda:self.magnify(1.0))
        m=group('Dokument')
        self.doc_items.append((m,classic.menu_toggle(m,'Maszyna do pisania',self.type_mode,self.toggle)))
        add(m,'Rozpoznaj tekst na stronie (OCR)',self.recognize_page)
        add(m,'Wyodrębnij strony…',self.extract)
        add(m,'Połącz dokumenty i obrazy…',self.combine,anytime=True)
        m.add_separator()
        add(m,'Podpisy elektroniczne…',self.show_signatures)
        m=group('Pomoc')
        add(m,'Jak zaznaczyć i oznaczyć tekst?',self.text_help,anytime=True)
        add(m,'Jak wypełnić formularz?',self.help,anytime=True)
        add(m,'O programie',lambda:identity.about(self,pdf.VersionBind),anytime=True)
        self.set_controls(False)
        def strip(parent,side='top'):
            tk.Frame(parent,bd=0,height=1,bg='#808080').pack(side=side,fill='x')
            row=tk.Frame(parent,bd=0,relief='flat',pady=2)
            row.pack(side=side,fill='x')
            for n in range(2):
                tk.Frame(row,bd=0,bg='#808080',width=1).pack(side='left',fill='y',padx=(3 if not n else 1,1),pady=3)
            return row
        def sep():
            tk.Frame(bar,bd=1,width=2,relief='sunken').pack(side='left',fill='y',padx=4,pady=2)
        def btn(text,fn,sprite=None):
            b=tk.Button(bar,text=text,command=fn,relief='flat',bd=1,padx=4,pady=2,font=self.ui)
            b.pic=icon(sprite or text)
            if b.pic:b.configure(image=b.pic,compound='left',text=' '+text)
            b.pack(side='left',padx=1)
            b.bind('<Enter>',lambda e:b.config(relief='raised'))
            b.bind('<Leave>',lambda e:b.config(relief='flat'))
            return b
        def check(text,var,fn,**kw):
            b=tk.Checkbutton(bar,text=text,variable=var,command=fn,indicatoron=False,selectcolor='#eeeeee',
                             bd=1,padx=4,pady=2,offrelief='flat',**kw)
            b.pack(side='left',padx=1)
            return b
        bar=strip(self)
        btn('Otwórz…',self.choose)
        btn('Zapisz',self.save)
        sep()
        btn('Cofnij',self.undo)
        btn('Znajdź',self.search)
        sep()
        btn('Wyodrębnij',self.extract)
        btn('Połącz',self.combine)
        btn('Kopiuj',self.copy_text)
        sep()
        btn('−',lambda:self.adjust(.8))
        tk.Label(bar,textvariable=self.percent,width=6,relief='sunken',bg='white',font=self.ui).pack(side='left')
        btn('+',lambda:self.adjust(1.25))
        btn('Cała strona',lambda:self.magnify('page'))
        btn('Szerokość',lambda:self.magnify('width'))
        bar=strip(self)
        check(' Maszyna do pisania',self.type_mode,self.toggle,image=self.type_icon,compound='left',font=self.ui)
        sep()
        self.font_combo=classic.font_list(bar,self,eng.system_fonts)
        self.style_buttons={}
        self.spin=tk.Spinbox(bar,from_=5,to=96,width=3,bg='white',textvariable=self.size,font=self.ui,
                            command=self.format_field,justify='right',exportselection=False)
        self.size.set('12')
        self.spin.pack(side='left',padx=2)
        self.spin.bind('<Return>',self.size_enter)
        self.spin.bind('<FocusOut>',self.size_focus)
        tk.Label(bar,text='pkt',font=self.ui).pack(side='left')
        sep()
        for letter,var,style in [('B',self.bold,'bold'),('I',self.italic,'italic')]:
            self.style_buttons[letter]=check(letter,var,self.format_field,font=('Times New Roman',self.ui[1]-2,style),width=2)
        sep()
        self.ink_buttons={}
        for kind,title,var in [('underline','Podkreślenie',self.line_color),('color','Kolor czcionki',self.color),('highlight','Zakreślacz',self.marker)]:
            self.ink_buttons[kind]=classic.split(bar,self,kind,title,var)
        sep()
        for value,title in [('left','Do lewej'),('center','Do środka'),('right','Do prawej')]:
            pic=icon(value)
            b=tk.Radiobutton(bar,variable=self.align,value=value,image=pic,indicatoron=False,command=self.format_field,
                selectcolor='#eeeeee',bd=1,offrelief='flat',width=22,height=21)
            b.pic=pic
            b.pack(side='left',padx=1)
            classic.hint(b,title)
        sep()
        btn('Usuń',self.delete,'del')
        sep()
        btn('Word',lambda:self.export_document(True))
        btn('PNG',lambda:self.export_document(False))
        bar=strip(self,'bottom')
        check('Strony',self.sidebar,self.panel,font=self.ui)
        sep()
        btn('|◀',lambda:self.go(0))
        btn('◀',lambda:self.go(self.page-1))
        self.entry=tk.Entry(bar,bg='white',textvariable=self.number,width=4,justify='center',font=self.ui)
        self.entry.pack(side='left',padx=2)
        self.entry.bind('<Return>',self.jump)
        tk.Label(bar,textvariable=self.location,font=self.ui).pack(side='left',padx=2)
        btn('▶',lambda:self.go(self.page+1))
        btn('▶|',lambda:self.go(len(self.doc)-1) if self.doc else None)
        sep()
        self.signature_button=tk.Button(bar,text=' Podpisy ',relief='sunken',bd=1,font=self.ui,
            fg=NAVY,pady=1,padx=3,command=self.show_signatures)
        self.signature_button.pack(side='right',fill='y',padx=2)
        tk.Label(bar,textvariable=self.action,anchor='w',relief='sunken',bd=1,padx=5,width=1,font=self.ui).pack(side='left',fill='both',expand=True)
        self.body=tk.Frame(self)
        self.body.pack(fill='both',expand=True)
        self.side=tk.Frame(self.body,bd=2,relief='sunken')
        self.side.pack(side='left',fill='y',padx=(1,3))
        header=tk.Frame(self.side,bd=1,relief='flat',bg='#072619')
        header.pack(fill='x')
        tk.Label(header,text=' Strony',anchor='w',font=self.ui,bg='#072619',fg='#85ffa2').pack(side='left')
        tk.Button(header,text='×',bd=1,padx=2,pady=0,font=self.ui,
                  command=lambda:(self.sidebar.set(False),self.panel())).pack(side='right',padx=2,pady=2)
        tk.Label(header,text='π 3.14',font=('Courier New',self.ui[1],'bold'),bg='#072619',fg='#7ef5a3').pack(side='right',padx=4)
        sx=tk.Scrollbar(self.side,orient='horizontal')
        sx.pack(side='bottom',fill='x')
        scroll=tk.Scrollbar(self.side)
        scroll.pack(side='right',fill='y')
        self.toc=tk.Listbox(self.side,width=21,font=self.ui,xscrollcommand=sx.set,exportselection=False,bg='white',bd=0,activestyle='none',yscrollcommand=scroll.set)
        self.toc.pack(fill='both',expand=True)
        scroll.config(command=self.toc.yview)
        sx.config(command=self.toc.xview)
        self.toc.bind('<<ListboxSelect>>',self.pick_page)
        self.frame=tk.Frame(self.body,bd=2,relief='sunken')
        self.frame.pack(fill='both',expand=True)
        self.frame.rowconfigure(0,weight=1)
        self.frame.columnconfigure(0,weight=1)
        self.view=v=tk.Canvas(self.frame,bg='#253d34',bd=0)
        v.grid(row=0,column=0,sticky='nsew')
        sy=tk.Scrollbar(self.frame,command=v.yview)
        sy.grid(row=0,column=1,sticky='ns')
        sx=tk.Scrollbar(self.frame,orient='horizontal',command=v.xview)
        sx.grid(row=1,column=0,sticky='ew')
        v.config(xscrollcommand=sx.set,yscrollcommand=sy.set)
        v.bind('<Configure>',self.resize)
        v.bind('<Motion>',self.hover)
        v.bind('<Button-3>',self.text_menu)
        v.bind('<Control-c>',self.copy_text)
        v.bind('<Control-a>',self.select_page_text)
        v.bind('<Control-Insert>',self.copy_text)
        v.bind('<ButtonPress-1>',self.press)
        v.bind('<B1-Motion>',self.move)
        v.bind('<ButtonRelease-1>',self.release)
        v.bind('<Double-Button-1>',self.double)
        v.bind('<MouseWheel>',self.wheel)
        v.bind('<Delete>',lambda e:self.delete())
        for key,fn in [('Control-o',self.choose),('Control-w',self.home),('Control-s',self.save),('Control-Shift-S',self.save_as),('Control-f',self.search),
                       ('F3',lambda:self.search(True)),('Control-z',self.undo),
                       ('Next',lambda:self.go(self.page+1)),('Prior',lambda:self.go(self.page-1))]:
            self.bind('<'+key+'>',lambda e,f=fn,k=key:self.shortcut(e,k,f))
        self.bind('<Escape>',self.escape)

    def update_signatures(self,notify=False):
        report=self.doc.reader98_report
        if notify and report.locked:
            self.consent=msg.edit_signed(self,report,self.path)
        text=report.label
        if report.locked:
            if self.consent:
                text='Edycja • '+text
                self.action.set('Zapis zmieni otwarty PDF. Zmiany nie są podpisane.')
            else:
                self.type_mode.set(False)
                self.view.config(cursor='arrow')
                self.action.set('Tylko do odczytu. Kliknij status podpisu, aby włączyć edycję.')
        self.signature_button.config(text=' '+text+' ',fg='#900000' if report.locked else NAVY)

    def allow_edit(self):
        if not self.doc.reader98_report.locked or self.consent:return True
        self.consent=msg.edit_signed(self,self.doc.reader98_report,self.path)
        self.update_signatures()
        return self.consent

    def show_signatures(self):
        if not self.doc:return
        report=self.doc.reader98_report
        if report.locked and not self.consent:
            self.consent=msg.edit_signed(self,report,self.path,details=True)
            self.update_signatures()
        else:msg.signatures(self,report)

    def output_data(self):
        try:return eng.snapshot(self.data,self.marks,consent=self.consent)
        except eng.IncrementalUnavailable:
            if not msg.message('Zapis całego dokumentu',
                'Ten PDF wymaga zapisania całego pliku od nowa. Może to unieważnić podpisy i usunąć wcześniejsze wersje z PDF-u. Czy kontynuować?',
                'warn',self,(('Kontynuuj',True),('Anuluj',False)),default=1):return None
            return eng.snapshot(self.data,self.marks,consent=self.consent,full=True)

    def export_document(self,word):
        if not self.doc or self.exporting or not self.finish():return
        if self.doc.reader98_report.locked and not msg.askokcancel('Eksport bez podpisu',
            'Kopia w formacie DOCX lub PNG nie przeniesie podpisu elektronicznego. Zachowaj oryginalny plik PDF. Czy wykonać eksport?',parent=self):return
        options=msg.export_options(self,word,len(self.doc),self.page)
        if not options:return
        selection,opt=options
        stem=self.path.stem if self.path else 'Dokument'
        if word:
            dest=fd.asksaveasfilename(title='Zapisz nowy dokument Word',initialfile=stem+'.docx',
                defaultextension='.docx',filetypes=[('Dokument Word','*.docx')],parent=self)
        else:
            dest=folders.choose(self,self.png_parent or (self.path.parent if self.path else None),stem)
        if not dest:return
        progress=msg.Progress(self)
        self.exporting=True
        try:
            progress.tick(0,len(selection))
            data=self.output_data()
            if data is None:raise exports.Cancelled()
            if word:
                image_count=exports.word(data,selection,dest,opt==1,progress.tick,ocr=opt==2)
                result='Zapisano dokument Word.\n'+str(dest)
                if opt==2:result+='\nSprawdź poprawność rozpoznanego tekstu.'
                if image_count and opt!=1:
                    result+=f'\n\nStrony wstawione jako obrazy ({image_count}).'
                    if not opt:result+=' Aby rozpoznać druk, wybierz „Tekst + OCR”.'
            else:
                folder=exports.png(data,selection,dest,stem,opt,progress.tick)
                self.png_parent=dest
                result=f'Zapisano pliki PNG ({len(selection)}) w folderze\n{folder}'
            if self.doc.reader98_report.locked:result+='\n\nEksport nie zawiera podpisu elektronicznego.'
        except exports.Cancelled:
            self.action.set('Anulowano eksport.')
            return
        except Exception as exc:
            self.action.set('Nie udało się wykonać eksportu.')
            progress.close()
            progress=None
            msg.showerror('Nie udało się wykonać eksportu',str(exc),parent=self)
            return
        finally:
            self.exporting=False
            if progress:progress.close()
        self.action.set('Zakończono eksport do '+('Worda.' if word else 'PNG.'))
        msg.showinfo('Eksport zakończony',result,parent=self)

    def text_help(self):
        msg.showinfo('Tekst w dokumencie',
            'Wyłącz maszynę do pisania. Przeciągnij po tekście albo kliknij dwukrotnie słowo. Ctrl+A zaznacza tekst bieżącej strony. Ctrl+C kopiuje.\n\n'
            'Prawy przycisk myszy lub strzałki obok U, A i zakreślacza otwierają palety. Ctrl+Z cofa zmianę. Ctrl+S zapisuje dokument.\n\n'
            'Kolor liter jest nakładką graficzną. Tekst pozostaje dostępny do skopiowania. Nie używaj koloru do ukrywania danych. \n\nNa skanach OCR działa automatycznie w tle. Jeśli strona zawiera też tekst, wybierz Dokument → Rozpoznaj tekst na stronie (OCR). Sprawdź odczyt przed użyciem.',parent=self)
    def help(self):
        msg.showinfo('Maszyna do pisania',
                     'Włącz maszynę, kliknij nad linią formularza lub przeciągnij, aby narysować pole.\n\n'
                     'Enter dodaje wiersz. Ctrl+Enter lub kliknięcie poza polem zatwierdza tekst. Esc anuluje edycję.\n\n'
                     'Przeciągnij kwadrat na ramce, aby zmienić wymiary. Przeciągnij zatwierdzony wpis, aby go przesunąć. Dwuklik wznawia pisanie.\n\n'
                     'Pasek formatowania zmienia całe pole. Po zapisaniu kopii tekst staje się częścią strony.')
    def panel(self):
        if self.sidebar.get():self.side.pack(side='left',fill='y',padx=(1,3),before=self.frame)
        else:self.side.pack_forget()
    def toggle(self):
        if self.type_mode.get() and self.doc and not self.allow_edit():
            self.type_mode.set(False)
            return
        if not self.finish():
            self.type_mode.set(True)
            return
        self.clear_range()
        self.current=-1
        self.highlight()
        self.view.config(cursor='xterm' if self.type_mode.get() else 'arrow')
        self.action.set('Kliknij nad linią lub przeciągnij, aby narysować pole.' if self.type_mode.get() else 'Przeciągnij myszą po tekście PDF, aby go zaznaczyć.')
    def toggle_off(self):
        self.type_mode.set(False)
        self.toggle()
    def resize(self,e):
        if self.resize_id:self.after_cancel(self.resize_id)
        self.resize_id=self.after(125,self.render)
    def confirm(self):
        if not self.finish():return False
        if not self.marks:return True
        res=msg.unsaved(self)
        if res is None:return False
        return bool(self.save()) if res else True
    def close_app(self):
        if self.exporting:return
        if self.confirm():
            self.stop_scan()
            self.destroy()
    def choose(self):
        name=fd.askopenfilename(filetypes=FILES,title='Otwórz dokument PDF')
        if name:self.open_path(name)
    def open_path(self,name):
        if Path(name).suffix.lower() in ('.xml','.xades','.xmlsig','.p7s'):
            msg.message('Plik podpisu','Ten czytnik otwiera dokumenty PDF. Aby sprawdzić plik podpisu lub odczytać dokument z XML, wybierz oryginalny plik w usłudze GOV.pl. Czytnik go nie prześle.',parent=self,gov=True)
            return
        self.open_data(Path(name).read_bytes(),Path(name).resolve())
    def open_data(self,data,path):
        new=eng.load(data)
        if not self.confirm():
            new.close()
            return
        # The confirmation may have saved a changed version at the same path.
        if path and self.path==path and self.data!=data:
            new.close()
            data=path.read_bytes()
            new=eng.load(data)
        if self.doc:self.doc.close()
        self.consent=False
        if self.start is not None:
            self.start.destroy()
            self.start=None
        self.set_controls(True)
        self.doc=new
        self.data=data
        self.path=path
        self.marks=[]
        self.changes=[]
        self.query=''
        self.title(path.name+'  –  '+identity.NAME)
        self.populate()
        self.toggle_off()
        self.go(0)
        self.update_signatures(True)
    def populate(self):
        labels={}
        for level,title,pno in self.doc.get_toc():
            if pno>0: labels.setdefault(pno,title.replace('\n',' '))
        self.toc.delete(0,'end')
        for n in range(1,len(self.doc)+1):
            self.toc.insert('end',f' {n:>3}   '+labels.get(n,'Strona '+str(n)))
    def pick_page(self,e):
        which=self.toc.curselection()
        if which and which[0]!=self.page:self.go(which[0])
    def jump(self,e):
        try:num=int(self.number.get())-1
        except ValueError:num=-1
        if 0<=num<len(self.doc):self.go(num)
        else:self.number.set(str(self.page+1))
        if not self.editor:self.view.focus_set()
    def go(self,page):
        if not self.doc or not 0<=page<len(self.doc):return
        if not self.finish():
            self.toc.selection_clear(0,'end')
            self.toc.selection_set(self.page)
            self.number.set(str(self.page+1))
            return False
        self.clear_range(True)
        self.page=page
        self.current=-1
        self.drag=None
        self.number.set(str(page+1))
        self.location.set('z '+str(len(self.doc)))
        self.toc.selection_clear(0,'end')
        self.toc.selection_set(page)
        self.toc.see(page)
        self.render(True)
        self.view.focus_set()
        if self._async_ocr:self._scan_timer=self.after(350,self.warm_scan)
        return True
    def magnify(self,z):
        self.zoom=z
        self.render(True)
        if self.editor:
            r=eng.box(self.draft)
            x,y=self.origin
            rect=self.doc[self.page].rect
            self.view.yview_moveto(max(0,(r.y0*self.scale-80)/(rect.height*self.scale+y+14)))
            self.view.xview_moveto(max(0,(r.x0*self.scale-80)/(rect.width*self.scale+x+14)))
    def adjust(self,factor):
        self.magnify(max(.18,min(5,self.scale*factor*.75)))
    def wheel(self,e):
        if e.state&4:self.adjust(1.25 if e.delta>0 else .8)
        elif e.delta>0 and self.view.yview()[0]<=0 and self.page>0:
            self.go(self.page-1)
            self.view.yview_moveto(1)
        elif e.delta<0 and self.view.yview()[1]>=1:self.go(self.page+1)
        else:self.view.yview_scroll(-1 if e.delta>0 else 1,'units')
        return 'break'
    def render(self,reset=False):
        if not self.doc:return
        p=self.doc[self.page]
        v=self.view
        w,h=v.winfo_width(),v.winfo_height()
        if min(w,h)<10:return
        z=(w-32)/p.rect.width if self.zoom in ('width','page') else self.zoom*4/3
        if self.zoom=='page':z=min(z,(h-32)/p.rect.height)
        self.scale=z=min(max(z,.01),7,(12500000/p.rect.get_area())**.5,16000/max(p.rect.width,p.rect.height))
        temp=None
        here=[m for i,m in enumerate(self.marks) if m.page==self.page and not (self.editor and i==self.current)]
        if here:
            temp=pdf.open()
            temp.insert_pdf(self.doc,from_page=self.page,to_page=self.page)
            p=temp[0]
            for m in here:eng.stamp(p,m)
        pix=p.get_pixmap(matrix=pdf.Matrix(z,z),alpha=False)
        if temp:temp.close()
        ox,oy=max(12,(w-pix.width)//2),max(12,(h-pix.height)//2)
        self.origin=(ox,oy)
        self.photo=tk.PhotoImage(data=pix.tobytes('ppm'),format='PPM')
        v.delete('all')
        self._range_rows={}
        v.create_rectangle(ox+2,oy+2,ox+pix.width+3,oy+pix.height+3,fill='#242424',outline='')
        v.create_image(ox,oy,image=self.photo,anchor='nw')
        v.config(scrollregion=(0,0,max(w,ox+pix.width+14),max(h,oy+pix.height+14)))
        if reset:
            v.xview_moveto(0)
            v.yview_moveto(0)
        self.percent.set(f'{z*75:.0f}%')
        self.highlight()
        if self.span is not None:self.show_range()
        elif self.editor:self.position_editor(True)
        elif self.doc.reader98_report.locked and not self.consent:self.action.set('Tylko do odczytu. Kliknij status podpisu, aby poznać szczegóły.')
        elif self.current<0 and not self.type_mode.get():self.action.set('Zmiany do zapisania • '+str(len(self.marks)) if self.marks else 'Przeciągnij po tekście, aby go zaznaczyć. Ctrl+C kopiuje.')
    def outline(self,r,tag,color):
        x,y=self.origin
        f=self.scale
        self.view.create_rectangle(x+r.x0*f,y+r.y0*f,x+r.x1*f,y+r.y1*f,outline=color,dash=(4,2),width=2,tags=tag)
    def shortcut(self,e,key,fn):
        if self.exporting:return 'break'
        if e.widget is self.editor and key in ('Control-z','Prior','Next'):return
        if key=='Control-z' and e.widget in (self.entry,self.spin):return
        fn()
        return 'break'
    def escape(self,e=None):
        if self.span is not None or self.anchor is not None or self._waiting is not None:
            self.clear_range()
            self.action.set('Usunięto zaznaczenie.')
        elif self.editor:
            self.discard()
        elif self.current>=0 or self.drag:
            self.drag=None
            self.current=-1
            self.highlight()
            self.action.set('Zaznaczenie usunięte')
        else:self.toggle_off()
        return 'break'
    def handles(self,r):
        a,b,c,d=tuple(r)
        u,v=(a+c)*.5,(b+d)*.5
        pad=4/self.scale if self.editor else 0
        a,b,c,d=a-pad,b-pad,c+pad,d+pad
        return {'nw':(a,b),'ne':(c,b),'sw':(a,d),'se':(c,d),
                'w':(a,v),'e':(c,v),'n':(u,b),'s':(u,d)}
    def selected(self):
        if self.editor:return self.draft
        if 0<=self.current<len(self.marks) and self.marks[self.current].page==self.page:
            return self.marks[self.current]
    def highlight(self,preview=None):
        self.view.delete('selected')
        m=preview or self.selected()
        if m is None:return
        r=eng.box(m)
        self.outline(r,'selected',NAVY)
        for a,b in self.handles(r).values():
            x,y=self.origin[0]+a*self.scale,self.origin[1]+b*self.scale
            self.view.create_rectangle(x-4,y-4,x+4,y+4,outline=NAVY,fill='white',tags='selected')
            self.view.create_rectangle(x-2,y-2,x+2,y+2,outline='',fill=NAVY,tags='selected')
    def point(self,e):
        return ((self.view.canvasx(e.x)-self.origin[0])/self.scale,(self.view.canvasy(e.y)-self.origin[1])/self.scale)
    def hit(self,x,y):
        for i in reversed(range(len(self.marks))):
            m=self.marks[i]
            if isinstance(m,eng.Field) and m.page==self.page and (x,y) in eng.box(m):return i
        return -1
    def grip(self,x,y):
        m=self.selected()
        if m is not None:
            r=eng.box(m)
            pts=self.handles(r)
            which=min(pts,key=lambda k:(pts[k][0]-x)**2+(pts[k][1]-y)**2)
            a,b=pts[which]
            if max(abs(x-a),abs(y-b))*self.scale<=6:return which
            if r.y0<=y<=r.y1:
                if abs(x-r.x0)*self.scale<=3:return 'w'
                if abs(x-r.x1)*self.scale<=3:return 'e'
            if r.x0<=x<=r.x1:
                if abs(y-r.y0)*self.scale<=2:return 'n'
                if abs(y-r.y1)*self.scale<=2:return 's'
    def hover(self,e):
        if not self.doc or self.drag:return
        x,y=self.point(e)
        grip=self.grip(x,y)
        if grip:
            if len(grip)==2 and sys.platform=='win32':cursor='size_nw_se' if grip in ('nw','se') else 'size_ne_sw'
            else:cursor='sb_h_double_arrow' if grip in ('w','e') else ('sb_v_double_arrow' if len(grip)==1 else 'crosshair')
        elif self.hit(x,y)>=0:cursor='fleur'
        else:cursor='xterm' if (x,y) in self.doc[self.page].rect else 'arrow'
        try:self.view.config(cursor=cursor)
        except tk.TclError:self.view.config(cursor='crosshair')
    def change(self,marks,idx):
        if self.marks!=marks:
            self.changes.append((self.page,self.marks))
            self.changes=self.changes[-80:]
            self.marks=marks
        self.current=idx
        self.render()
        if idx>=0:
            self.action.set('Przeciągnij wpis lub uchwyt ramki. Dwuklik zmienia treść.')
    def pick_font(self,name):
        variants=eng.FAMILIES[name]
        bold,italic=self.bold.get(),self.italic.get()
        bits=int(bold)+2*int(italic)
        if not variants[bits]:
            bits=1 if bold and variants[1] else 2 if italic and variants[2] else 0
        try:
            face=eng.get_face(variants[bits])
            if face.ascender<=0:raise ValueError('Czcionka ma nieprawidłowe wymiary.')
        except ValueError as exc:
            msg.showwarning('Czcionka',str(exc),parent=self)
            return
        self.family.set(name)
        self.bold.set(bool(bits&1))
        self.italic.set(bool(bits&2))
        self.format_field()
        if self.editor:self.editor.focus_set()
    def style_availability(self):
        self.ink_state()
        styles=eng.FAMILIES[self.family.get()]
        active=int(self.bold.get())+2*int(self.italic.get())
        for letter,mask in [('B',1),('I',2)]:
            self.style_buttons[letter].config(state='normal' if styles[active^mask] else 'disabled')
    def sync(self,m):
        self.family.set(m.family)
        self.last_size=m.size
        self.size.set(str(m.size))
        for var,val in [(self.bold,m.bold),(self.italic,m.italic),(self.underline,m.underline)]:var.set(val)
        self.style_availability()
        self.color.set(m.color)
        self.line_color.set(m.line_color)
        self.align.set(m.align)
        self.marker_on.set(bool(m.marker))
        if m.marker:self.marker.set(m.marker)
        self.ink_state()
    def size_enter(self,e):
        self.format_field()
        (self.editor or self.view).focus_set()
        return 'break'
    def size_focus(self,e):
        if self.size.get()!=str(self.last_size):self.format_field(False)
    def styling(self):
        try:
            n=int(self.size.get())
            if not 5<=n<=96:raise ValueError
        except ValueError:
            self.size.set(str(self.last_size))
            raise ValueError('Wpisz rozmiar od 5 do 96 pkt.')
        return dict(size=n,family=self.family.get(),bold=self.bold.get(),italic=self.italic.get(),
                    underline=self.underline.get(),color=self.color.get(),align=self.align.get(),
                    marker=self.marker.get() if self.marker_on.get() else '',line_color=self.line_color.get())
    def format_field(self,focus=True):
        m=self.selected()
        try:
            style=self.styling()
            if m is not None:
                new=m._replace(**style)
                # Retain the first baseline on a form when switching fonts.
                new=new._replace(y=max(new.y,new.ascent))
                if self.editor:
                    self.draft=new._replace(text='')
                    self.refresh_text()
                    if focus:self.editor.focus_set()
                else:
                    eng.checked(new,self.doc[self.page].rect)
                    marks=self.marks.copy()
                    marks[self.current]=new
                    self.change(marks,self.current)
            self.style_availability()
            self.last_size=style['size']
            self.size.set(str(self.last_size))
        except ValueError as exc:
            if m:self.sync(m)
            self.action.set(str(exc))
            self.bell()
    def new_field(self,a,b,x,y):
        rect=self.doc[self.page].rect
        x,y=max(0,min(x,rect.width)),max(0,min(y,rect.height))
        m=eng.Field(self.page,a,b,12,'')._replace(**self.styling())
        if abs(x-a)*self.scale>=6 or abs(y-b)*self.scale>=6:
            width=min(rect.width,max(16,abs(x-a)))
            height=max(m.step,abs(y-b))
            left,top=min(a,x),min(b,y)
        else:
            width=min(rect.width,220,max(28,rect.width-a-2))
            height=m.step
            left,top=a,b-m.ascent
        return m._replace(x=min(left,rect.width-width),y=max(0,min(top,rect.height-height))+m.ascent,
                          width=width,height=height if height>m.step else 0)
    def press(self,e):
        if not self.doc:return
        self.clear_range()
        self.drag=None
        x,y=self.point(e)
        grip=self.grip(x,y)
        if grip:
            self.drag=(grip,x,y,self.selected())
            return
        editing=self.editor is not None
        if editing and not self.finish():return
        self.view.focus_set()
        self.current=i=self.hit(x,y)
        self.highlight()
        if i>=0:
            self.sync(self.marks[i])
            self.drag=('drag',x,y,self.marks[i])
            self.action.set('Przeciągnij wpis lub uchwyt ramki. Dwuklik zmienia treść.')
            return
        if editing:
            self.action.set('Zatwierdzono. Kliknij, aby rozpocząć kolejny wpis.')
            return
        if not self.type_mode.get():
            self.begin_selection(x,y)
            return
        if (x,y) not in self.doc[self.page].rect:return
        if not self.allow_edit():return
        eng.ensure_editable(self.doc,pdf.PDF_PERM_MODIFY,consent=self.consent)
        self.drag=('new',x,y,None)
    def candidate(self,e):
        kind,a,b,m=self.drag
        x,y=self.point(e)
        if kind=='new':return self.new_field(a,b,x,y)
        return eng.resize_field(m,kind,x-a,y-b,self.doc[self.page].rect)
    def move(self,e):
        if self.anchor is not None:return self.drag_range(e)
        if not self.drag:return
        try:
            new=self.candidate(e)
            r=eng.box(new)
            if self.editor:self.position_editor(preview=new)
            self.highlight(new)
            self.action.set(f'Pole   {r.width:.0f} × {r.height:.0f} pkt')
        except ValueError as exc:self.action.set(str(exc))
    def release(self,e):
        if self.anchor is not None:
            self.stop_range()
            return self.extend_selection(e,True)
        if not self.drag:return
        kind,a,b,old=self.drag
        x,y=self.point(e)
        try:
            if kind!='new' and max(abs(x-a),abs(y-b))*self.scale<2:
                self.highlight()
                if self.editor:self.position_editor()
                return
            m=self.candidate(e)
            if self.editor:
                eng.box(m)
                self.draft=m
                self.refresh_text()
                self.editor.focus_set()
            else:
                eng.checked(m,self.doc[self.page].rect)
                if kind=='new':
                    self.start_editor(m)
                else:
                    marks=self.marks.copy()
                    marks[self.current]=m
                    self.change(marks,self.current)
        except ValueError as exc:
            self.highlight()
            if self.editor:self.position_editor()
            self.action.set(str(exc))
            self.bell()
        finally:self.drag=None
    def double(self,e):
        if not self.doc:return
        self.drag=None
        if self.editor:return
        self.clear_range()
        index=self.hit(*self.point(e))
        if index>=0:
            self.current=index
            self.edit()
        elif not self.type_mode.get():self.begin_selection(*self.point(e),word=True,drag_word=True)
    def edit(self):
        if self.editor:
            self.editor.focus_set()
            return
        if self.current<0:
            self.action.set('Kliknij najpierw dodany wpis.')
            return
        self.start_editor(self.marks[self.current])
    def start_editor(self,m):
        self.sync(m)
        self.draft=m
        t=self.editor=tk.Text(self.view,bd=0,highlightthickness=0,relief='flat',wrap='word',undo=True,
                             padx=0,pady=0,bg='white',exportselection=False,insertwidth=2,
                             selectbackground=NAVY,selectforeground='white',width=1,height=1)
        t.insert('1.0',m.text)
        t.mark_set('insert','end-1c')
        t.edit_reset()
        t.edit_modified(False)
        t.bind('<<Modified>>',self.modified)
        for key,fn in [('Control-o',self.choose),('Control-w',self.home),('Control-s',self.save),('Control-Shift-S',self.save_as),('Control-f',self.search)]:
            t.bind('<'+key+'>',lambda e,f=fn:self.shortcut(e,'action',f))
        t.bind('<Control-Return>',self.accept_key)
        t.bind('<Control-KP_Enter>',self.accept_key)
        t.bind('<Escape>',self.escape)
        t.bind('<Tab>',self.accept_key)
        t.bind('<Control-a>',self.select_all)
        t.bind('<Control-z>',self.undo_text)
        self.render()
        self.refresh_text()
        t.focus_set()
    def select_all(self,e):
        e.widget.tag_add('sel','1.0','end-1c')
        return 'break'
    def undo_text(self,e=None):
        try:self.editor.edit_undo()
        except tk.TclError:self.bell()
        return 'break'
    def accept_key(self,e):
        self.finish()
        return 'break'
    def modified(self,e):
        if e.widget is self.editor and self.editor.edit_modified():
            self.editor.edit_modified(False)
            self.refresh_text()
    def read_text(self):
        return self.editor.get('1.0','end-1c').replace('\r\n','\n').replace('\r','\n').expandtabs(4)
    def refresh_text(self):
        if not self.editor:return
        new=self.draft._replace(text=self.read_text())
        problem=''
        try:
            eng.box(new)
            self.draft=new
            eng.checked(new,self.doc[self.page].rect)
        except ValueError as exc:problem=str(exc)
        self.position_editor()
        self.highlight()
        self.action.set(problem or 'Enter – nowy wiersz     Ctrl+Enter – zatwierdź     Esc – anuluj')
        self.editor.config(insertbackground='#cc0000' if problem else NAVY)
    def position_editor(self,recreate=False,preview=None):
        t=self.editor
        m=preview or self.draft
        r=eng.box(m)
        z=self.scale
        x,y=self.origin[0]+r.x0*z,self.origin[1]+r.y0*z
        font=(m.family,-max(1,round(z*m.size)),'bold' if m.bold else 'normal',
              'italic' if m.italic else 'roman')+(('underline',) if m.underline else ())
        t.config(font=font,fg=m.color,bg=m.marker or ('#606060' if m.color=='#ffffff' else 'white'))
        t.tag_configure('just',justify=m.align)
        t.tag_add('just','1.0','end')
        width=max(4,round(r.width*z))
        height=max(5,round(min(r.height,self.doc[self.page].rect.height-r.y0)*z))
        if recreate or self.window_id is None:
            self.window_id=self.view.create_window(x,y,width=width,height=height,anchor='nw',window=t)
        else:
            self.view.coords(self.window_id,x,y)
            self.view.itemconfigure(self.window_id,width=width,height=height)
        t.see('insert')
    def remove_editor(self):
        t=self.editor
        self.editor=self.draft=None
        if self.window_id is not None:self.view.delete(self.window_id)
        self.window_id=None
        t.destroy()
        self.view.focus_set()
    def discard(self):
        self.remove_editor()
        if self.current>=0:self.sync(self.marks[self.current])
        self.render()
        self.action.set('Anulowano edycję.')
    def finish(self):
        if not self.editor:
            if self.size.get()!=str(self.last_size):self.format_field(False)
            return True
        value=self.read_text()
        if not value.strip():
            self.discard()
            return True
        try:
            m=self.draft._replace(text=value,**self.styling())
            m=m._replace(y=max(m.y,m.ascent))
            eng.checked(m,self.doc[self.page].rect)
        except ValueError as exc:
            self.action.set(str(exc))
            msg.showwarning('Popraw pole',str(exc),parent=self)
            self.editor.focus_set()
            return False
        self.remove_editor()
        self.sync(m)
        marks=self.marks.copy()
        idx=self.current
        if idx<0:
            idx=len(marks)
            marks.append(m)
        else:marks[idx]=m
        self.change(marks,idx)
        return True
    def delete(self):
        if self.editor:
            self.remove_editor()
            if self.current<0:
                self.render()
                self.action.set('Usunięto pole.')
                return
        if self.current>=0:self.change([m for i,m in enumerate(self.marks) if i!=self.current],-1)
        else:self.action.set('Kliknij najpierw wpis do usunięcia.')
    def undo(self):
        if self.editor:return self.undo_text()
        if self.changes:
            page,self.marks=self.changes.pop()
            self.go(page)
    def search(self,again=False):
        if not self.doc or not self.finish():return
        if not again or not self.query:
            q=msg.askstring('Znajdź','Szukany tekst',initialvalue=self.query,parent=self)
            if not q or not q.strip():return
            self.query=q.strip()
        for i in range(len(self.doc)):
            n=(self.page+i+int(again))%len(self.doc)
            page=self.doc[n]
            hits=page.search_for(self.query)
            if not hits:
                recognized=scantext.cached(self.doc,n)
                if recognized is not None:hits=recognized.search(self.query,quads=False)
            if hits:
                if not self.go(n):return
                for r in hits:self.outline(r*page.rotation_matrix,'find','#c74400')
                first=hits[0]*page.rotation_matrix
                self.view.yview_moveto(max(0,(first.y0*self.scale-55)/(page.rect.height*self.scale+26)))
                self.action.set(f'Wyniki na stronie: {len(hits)}. F3 szuka na kolejnej stronie.')
                return
        msg.showinfo('Znajdź','Brak wyników w tekście PDF i rozpoznanych stronach. Dla skanu użyj opcji Dokument → Rozpoznaj tekst na stronie (OCR).')
    def destination(self,name):
        return fd.asksaveasfilename(title='Zapisz nowy PDF',initialfile=name+'.pdf',
                defaultextension='.pdf',filetypes=[FILES[0]],parent=self)
    def save_as(self):
        return self.save(as_new=True)

    def save(self,as_new=False):
        if not self.doc or not self.finish():return
        if self.marks and not self.allow_edit():return
        overwrite=bool(self.path and not as_new)
        if overwrite and not self.marks:
            self.action.set('Brak zmian do zapisania.')
            return str(self.path)
        if overwrite:
            dest=self.path
        else:
            name=self.destination(self.path.stem+' - kopia' if self.path else 'Dokument')
            if not name:return
            dest=Path(name).resolve()
            if dest.suffix.lower()!='.pdf':
                msg.showwarning('Nazwa dokumentu','Wybierz nazwę zakończoną na .pdf.',parent=self)
                return
        result=self.output_data()
        if result is None:return
        updated=eng.load(result)
        try:
            if overwrite:
                eng.save_original(dest,self.data,result,consent=self.consent)
            else:
                eng.write_copy(dest,result,[self.path])
        except eng.FileChanged as exc:
            updated.close()
            if msg.message('Plik zmienił się na dysku',str(exc),'warn',self,
                           (('Zapisz jako…',True),('Wróć',False)),default=1):return self.save_as()
            return
        except Exception:
            updated.close()
            raise
        had_consent=self.consent
        self.doc.close()
        self.clear_range(True)
        self.doc=updated
        self.data=result
        self.path=dest
        self.marks=[]
        self.changes=[]
        self.current=-1
        self.consent=bool(had_consent and updated.reader98_report.locked)
        self.title(self.path.name+'  –  '+identity.NAME)
        self.render()
        self.update_signatures()
        self.action.set('Zapisano • '+dest.name+('   —   sprawdź podpis' if updated.reader98_report.locked else ''))
        return str(dest)
    def extract(self):
        if not self.doc or not self.finish():return
        if not self.allow_edit():return
        data=self.output_data()
        if data is None:return
        if data is self.data:
            spec=previews.select_pages(self,self.doc,self.page)
        else:
            with eng.load(data) as preview:
                spec=previews.select_pages(self,preview,self.page)
        if not spec:return
        name=self.destination((self.path.stem if self.path else 'Dokument')+' - wybrane strony')
        if not name:return
        result=eng.extract(data,spec,consent=self.consent)
        eng.write_copy(name,result,[self.path])
        self.action.set('Wyodrębniono strony • '+name)
        msg.showinfo('Wyodrębniono strony','Zapisano wybrane strony w pliku\n'+name,parent=self)
    def images_pdf(self):
        previews.MergeDialog(self,FILES,images=True).show()
    def combine(self):
        previews.MergeDialog(self,FILES).show()

def main():
    if sys.argv[1:]==['--uninstall']:
        import integration
        return integration.uninstall()
    if sys.argv[1:]==['--self-test']:
        from PIL import Image,ImageOps
        from fontTools.ttLib import TTFont
        app=Reader(check=True)
        with pdf.open() as blank:
            blank.new_page()
            data=blank.tobytes()
        with eng.load(data) as check:
            if len(check)!=1 or not check[0].get_pixmap().width:
                raise RuntimeError('Błąd odczytu strony PDF.')
        with TTFont(eng.FONT) as font:
            if not font.getBestCmap():raise RuntimeError('Błąd odczytu czcionki.')
        app.destroy()
    else:Reader().mainloop()

if __name__=='__main__':main()
