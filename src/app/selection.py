# SPDX-License-Identifier: AGPL-3.0-or-later
"""Mouse and keyboard interaction for text in the original PDF."""
import tkinter as tk
import classic,markup,engine as eng
import dialogs as ui
import scantext
from engine import pdf

class SelectionTools:
    range_job=None
    _motion_job=None
    _async_ocr=False
    _job=None
    _scan_timer=None
    _waiting=None
    _scan_failed=False
    def stop_scan(self):
        if self._scan_timer is not None:
            self.after_cancel(self._scan_timer)
            self._scan_timer=None
        if self._job is not None:
            self._job.close()
            self._job=None
        self._waiting=None
        self._scan_failed=False

    def warm_scan(self):
        self._scan_timer=None
        if self.doc and not self.editor and not self.type_mode.get():
            self.queue_scan(None)

    def queue_scan(self,request,force=False):
        if not self._async_ocr or self._scan_failed:return False
        if self._job is None:
            if self.textmap is not None and not force:return False
            if scantext.cached(self.doc,self.page) is not None:return False
            if not self.doc.permissions & pdf.PDF_PERM_COPY:return False
            try:
                page=self.doc[self.page]
                if not force and page.get_text('text').strip():return False
                if request is None and not page.get_images():return False
                self._job=scantext.ScanJob(self.doc,self.page)
            except Exception:
                self._scan_failed=True
                return False
            if self._scan_timer is not None:self.after_cancel(self._scan_timer)
            self._scan_timer=self.after(35,self.poll_scan)
        if request is not None:
            self._waiting=request
            self.action.set('OCR w toku… Zaznaczenie pojawi się po rozpoznaniu tekstu.')
        return True

    def poll_scan(self):
        self._scan_timer=None
        job=self._job
        if job is None:return
        if self.doc is not job.doc or self.page!=job.n:
            self.stop_scan()
            return
        try:
            result=job.poll()
            if result is None:
                self._scan_timer=self.after(35,self.poll_scan)
                return
            self.textmap=markup.Text(self.doc[self.page],result)
            self.ocr_problem=''
        except ValueError as exc:
            self.ocr_problem=str(exc)
            self._scan_failed=True
            if self._waiting:
                self.anchor=None
                self.stop_range()
                self.action.set(self.ocr_problem)
            self._waiting=None
        except Exception:
            # Retry a requested selection once through the in-process OCR path.
            self._scan_failed=True
        finally:
            if self._scan_timer is None:
                job.close()
                self._job=None
        pending=self._waiting
        self._waiting=None
        if not pending:return
        self.anchor=None
        if not self._scan_failed:self.action.set('OCR zakończony. Możesz zaznaczyć tekst.')
        if pending.get('all'):
            if pending.get('force'):self.recognize_page()
            else:self.select_page_text()
        else:
            self.begin_selection(*pending['start'])
            if 'end' in pending and self.anchor is not None:
                self._extend_to(pending['end'],pending['done'])
        if pending.get('copy') and self.span is not None:self.copy_text()

    def stop_range(self):
        for attr in ('range_job','_motion_job'):
            job=getattr(self,attr,None)
            if job is not None:
                self.after_cancel(job)
                setattr(self,attr,None)
        self._motion=None
    def drag_range(self,e):
        # A burst of mouse messages needs just its last point. Button release
        # bypasses this timer and is always evaluated synchronously.
        self._motion=e
        if getattr(self,'_motion_job',None) is None:
            self._motion_job=self.after(12,self._flush_drag)
    def _flush_drag(self):
        self._motion_job=None
        if self.range_job is not None:
            self.after_cancel(self.range_job)
            self.range_job=None
        if self.anchor is None or self._motion is None:return
        e=self._motion
        v=self.view
        dy=-1 if e.y<0 else 1 if e.y>v.winfo_height() else 0
        dx=-1 if e.x<0 else 1 if e.x>v.winfo_width() else 0
        if dx or dy:
            before=v.xview(),v.yview()
            if dy:v.yview_scroll(dy,'units')
            if dx:v.xview_scroll(dx,'units')
            if before!=(v.xview(),v.yview()):
                self.range_job=self.after(75,self._scroll_drag)
        self.extend_selection(e)
    def _scroll_drag(self):
        self.range_job=None
        if self._motion_job is None:self._flush_drag()
    def clear_range(self,reset=False):
        self.stop_range()
        self.span=None
        self.anchor=None
        self._word_anchor=None
        self.painted=False
        self._waiting=None
        if reset:
            self.stop_scan()
            self.textmap=None
        self.view.delete('range')
        self._range_rows={}
    def page_text(self,force=False):
        if self.textmap is not None and not force:return self.textmap
        page=self.doc[self.page]
        saved=scantext.cached(self.doc,self.page)
        self.ocr_problem=''
        if saved is not None:
            self.textmap=markup.Text(page,saved)
            return self.textmap
        original=markup.Text(page)
        self.textmap=original
        if not force and any(g.letter.strip() for g in original.items):return original
        self.action.set('Rozpoznawanie tekstu na stronie '+str(self.page+1)+' (OCR, polski i angielski)…')
        old=self.view.cget('cursor')
        self.view.config(cursor='watch')
        self.view.update_idletasks()
        try:
            result=markup.Text(page,scantext.recognize(page))
            if any(g.letter.strip() for g in result.items):
                self.textmap=result
                self.action.set('OCR • Przeciągnij po tekście. Sprawdź odczyt przed użyciem.')
            else:self.ocr_problem='OCR nie rozpoznał tekstu na tej stronie.'
        except ValueError as exc:self.ocr_problem=str(exc)
        finally:self.view.config(cursor=old)
        if self.ocr_problem:self.action.set(self.ocr_problem)
        return self.textmap
    def recognize_page(self):
        if not self.doc or not self.finish():return
        self.toggle_off()
        self.view.focus_set()
        if self.queue_scan({'all':True,'force':True},force=True):return
        text=self.page_text(force=True)
        if self.ocr_problem:
            ui.showwarning('Rozpoznawanie tekstu',self.ocr_problem,parent=self)
        elif text.items:
            self.span=(0,len(text.items)-1)
            self.show_range()
    def begin_selection(self,x,y,word=False,drag_word=False):
        self.view.focus_set()
        if self.queue_scan({'start':(x,y,word,drag_word)}):
            if not word or drag_word:self.anchor=(x,y)
            return
        text=self.page_text()
        if not text.items:return
        i=text.hit((x,y))
        self._word_anchor=None
        self._range_down=(x,y)
        if word and i is not None:
            self.span=text.word(i)
            if drag_word:
                self._word_anchor=self.span
                self.anchor=i
            self.show_range()
        elif not word or drag_word:
            # A press in a margin is pending until the drag reaches a line.
            self.anchor=i if i is not None else (x,y)
    def extend_selection(self,e,done=False):
        if self.anchor is None:return
        end=self.point(e)
        if self._waiting is not None:
            self._waiting.update(end=end,done=done)
            if done:self.anchor=None
            return
        self._extend_to(end,done)
    def _extend_to(self,end,done):
        x,y=self._range_down
        try:
            if self.span is None and max(abs(end[0]-x),abs(end[1]-y))*self.scale<1:return
            text=self.page_text()
            if isinstance(self.anchor,tuple):
                first=text.hit(self.anchor,near=True,sweep=end)
                if first is None:return
                self.anchor=first
            i=text.hit(end,near=True)
            if i is None:return
            if self._word_anchor:
                a,b=self._word_anchor
                lo,hi=text.word(i)
                span=(min(a,lo),max(b,hi))
            else:span=(self.anchor,i)
            if span!=self.span:
                self.span=span
                self.show_range()
        finally:
            if done:
                self.anchor=None
                self._word_anchor=None
    def show_range(self):
        if self.span is None:
            self.view.delete('range')
            self._range_rows={}
            return
        text=self.page_text()
        ox,oy=self.origin
        key=(id(text),self.origin,self.scale,self.painted)
        if getattr(self,'_range_key',None)!=key:
            self.view.delete('range')
            self._range_rows={}
            self._range_key=key
        rows=self._range_rows
        lo,hi=sorted(self.span)
        first,last=text.items[lo].line,text.items[hi].line
        for row in tuple(rows):
            if row<first or row>last:
                self.view.delete(rows.pop(row)[2])
        for row,a,b in text.segments(lo,hi):
            old=rows.get(row)
            if old and old[0]==a and old[1]==b:continue
            q=text.line_quad(a,b)
            if q is None:
                if old:self.view.delete(rows.pop(row)[2])
                continue
            q=q*text.rotation
            points=[(ox+p.x*self.scale,oy+p.y*self.scale) for p in (q.ul,q.ur,q.lr,q.ll)]
            if old:
                item=old[2]
                self.view.coords(item,*[c for pt in points for c in pt])
            elif self.painted:
                item=self.view.create_polygon(points,fill='',outline=ui.NAVY,dash=(2,3),tags='range')
            else:
                item=self.view.create_polygon(points,fill='#00994d',stipple='gray25',outline='',tags='range')
            rows[row]=(a,b,item)
        prefix='OCR • Sprawdź odczyt. ' if text.ocr else ''
        self.action.set(prefix+f'Zaznaczono {text.count(lo,hi)} znaków   •   Ctrl+C kopiuje   •   PPM pokazuje opcje')
    def select_page_text(self,e=None):
        if not self.doc or not self.finish():return 'break'
        self.toggle_off()
        self.view.focus_set()
        if self.queue_scan({'all':True}):return 'break'
        t=self.page_text()
        if t.items:
            self.span=(0,len(t.items)-1)
            self.show_range()
        else:self.action.set(self.ocr_problem or 'Nie znaleziono tekstu na stronie.')
        return 'break'
    def copy_text(self,e=None):
        if self.editor:
            self.editor.event_generate('<<Copy>>')
            return 'break'
        if self._waiting is not None:
            self._waiting['copy']=True
            self.action.set('OCR w toku… Tekst zostanie skopiowany po rozpoznaniu.')
            return 'break'
        if not self.doc or self.span is None:
            self.action.set('Przy wyłączonej maszynie przeciągnij myszą po tekście PDF.')
            return 'break'
        if not self.doc.permissions & pdf.PDF_PERM_COPY:
            self.action.set('Uprawnienia dokumentu nie pozwalają na kopiowanie tekstu.')
            return 'break'
        value=self.page_text().content(*self.span)
        self.clipboard_clear()
        self.clipboard_append(value)
        self.action.set(f'Skopiowano {len(value)} znaków do schowka.')
        return 'break'
    def text_menu(self,e):
        if self.editor or not self.doc or self.type_mode.get():return
        if not self.span:
            self.current=-1
            self.highlight()
            self.begin_selection(*self.point(e),word=True)
        menu=tk.Menu(self.view,tearoff=False,font=self.ui)
        menu.add_command(label='Kopiuj',accelerator='Ctrl+C',command=self.copy_text,state='normal' if self.span else 'disabled')
        menu.add_command(label='Zaznacz całą stronę',accelerator='Ctrl+A',command=self.select_page_text)
        if self.span:
            menu.add_separator()
            for title,kind,var in [('Zakreślacz','highlight',self.marker),('Podkreślenie','underline',self.line_color),('Kolor czcionki','color',self.color)]:
                menu.add_command(label=title+'…',command=lambda k=kind,t=title,v=var:self.after_idle(
                    lambda:classic.palette(self,self.ink_buttons[k],t,v.get() or self.color.get(),lambda c:self.paint_ink(k,c,False))))
        try:menu.tk_popup(e.x_root,e.y_root)
        finally:menu.grab_release()
    def paint_ink(self,kind,value,main):
        var={'color':self.color,'underline':self.line_color,'highlight':self.marker}[kind]
        if self.span is not None:
            if not self.allow_edit():return
            eng.ensure_editable(self.doc,pdf.PDF_PERM_MODIFY,consent=self.consent)
            quads=self.page_text().fragment(*self.span)[1]
            marks=[m for m in self.marks if not (isinstance(m,markup.Ink) and m.page==self.page and m.kind==kind and m.quads==quads)]
            if kind=='highlight' and not value:
                if marks==self.marks:
                    self.action.set('Zaznacz dokładnie fragment zakreślony w tej sesji.')
                    return
            else:
                try:m=self.page_text().mark(self.doc[self.page],self.span,kind,value or self.color.get())
                except Exception as exc:
                    ui.showwarning('Oznaczanie tekstu',str(exc),parent=self)
                    return
                marks.append(m)
                var.set(value)
            self.painted=True
            self.change(marks,-1)
            self.action.set('Zmieniono oznaczenie. Ctrl+Z cofa zmianę. Ctrl+S zapisuje PDF.')
            self.view.focus_set()
            return
        if kind=='highlight':
            if value:var.set(value)
            self.marker_on.set(not self.marker_on.get() if main else bool(value))
        elif kind=='underline':
            var.set(value)
            self.underline.set(not self.underline.get() if main else True)
        else:var.set(value)
        self.format_field()
        if not self.editor and self.current<0:
            self.action.set('Ustawiono styl maszyny. Aby oznaczyć tekst PDF, najpierw go zaznacz.')
    def ink_state(self):
        for kind,active in [('highlight',self.marker_on.get()),('underline',self.underline.get())]:
            self.ink_buttons[kind].config(relief='sunken' if active else 'flat',bg='#eeeeee' if active else ui.BG)
