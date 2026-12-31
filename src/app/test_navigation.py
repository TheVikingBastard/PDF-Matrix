# SPDX-License-Identifier: AGPL-3.0-or-later
"""Navigation model and file dialog interactions, using stand-ins for Tk on CI."""
import tempfile,unittest
from types import SimpleNamespace
from pathlib import Path,PureWindowsPath
from unittest.mock import patch,Mock
import file98,navigation as nav
import tkinter as tk
from tkinter import ttk

class BranchTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.drive=self.root/'drive'
        self.child=self.drive/'Materiały'/'Wnioski'
        self.child.mkdir(parents=True)
        self.short=self.root/'Pobrane'
        self.short.mkdir()
        self.drives={self.drive:'Dane (D:)'}
        self.tree=nav.Branches({'Pobrane':self.short},self.drives)
    def test_expansion(self):
        tree=self.tree
        tree.reveal(self.short)
        disk=tree.pc.items[0]
        self.assertIsNone(disk.items)
        disk.open()
        self.assertEqual(tree.active.path,self.short)
        self.assertEqual(disk.items[0].path,self.child.parent)
        tree.reveal(self.child)
        self.assertIs(tree.active,tree.rows()[-1][0])
        self.assertEqual(tree.active.path,self.child)
        tree.pc.expanded=False
        tree.reveal(None)
        self.assertIs(tree.active,tree.pc)
        self.assertTrue(tree.pc.expanded)
        tree.refresh({**self.drives,self.root/'extra':'USB (E:)'})
        self.assertIs(tree.pc.items[0],disk)
        self.assertEqual(len(tree.pc.items),2)
        tree.refresh(self.drives)
        self.assertEqual(tree.pc.items,[disk])
    def test_windows_roots(self):
        root=PureWindowsPath('D:/')
        self.assertIsNone(nav.up(root))
        self.assertEqual(nav.up(root/'Zdjęcia'),root)
        self.assertIsNone(nav.up(PureWindowsPath('//server/share/')))
        self.assertIsNone(nav.up(None))
        with self.assertRaises(ValueError):file98.resolve_name(None,'druk','.pdf')
        self.assertEqual(file98.resolve_name(None,str(self.root/'druk'),'.pdf'),self.root/'druk.pdf')
    def test_failures(self):
        n=nav.Node('pusty',self.root/'gone')
        with self.assertRaises(OSError):n.open()
        self.assertFalse(n.expanded)
        self.assertIsNone(n.items)
    def test_lazy(self):
        with patch.object(nav,'children',side_effect=AssertionError):
            self.tree.reveal(None)
            self.tree.reveal(self.short)
            self.tree.rows()
            self.tree.reveal(self.drive,[self.child.parent])
        self.assertEqual(self.tree.active.items[0].path,self.child.parent)

class Widget:
    widgets=[]
    def __init__(self,*args,**kw):
        self.kw=kw
        self.ui=('Tahoma',-14)
        self.nodes={}
        self.events={}
        self.sel=()
        self.value=kw.get('value','')
        self.widgets.append(self)
    def __getattr__(self,key):return lambda *a,**kw:None
    def __getitem__(self,k):return self.kw[k]
    def config(self,**kw):self.kw.update(kw)
    configure=config
    def winfo_toplevel(self):return self
    def winfo_screenwidth(self):return 1366
    def winfo_screenheight(self):return 768
    def winfo_width(self):return 220
    def winfo_height(self):return 300
    def canvasy(self,y):return y
    def canvasx(self,x):return x
    def get(self):return self.value
    def set(self,v):self.value=v
    def current(self,*i):
        if i:self.value=i[0]
        return self.value
    def bind(self,key,fn,**kw):self.events[key]=fn
    def delete(self,*items):
        for i in items:self.nodes.pop(i,None)
        self.sel=()
    def insert(self,parent,pos,iid,text,**kw):self.nodes[iid]=text
    def get_children(self):return tuple(self.nodes)
    def set_children(self,p,*children):self.nodes={i:self.nodes[i] for i in children}
    def selection(self):return self.sel
    def selection_set(self,items):self.sel=[items] if isinstance(items,str) else items

class DialogTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.start=self.root/'Pobrane'
        self.drive=self.root/'dysk'
        self.start.mkdir()
        self.drive.mkdir()
        (self.start/'X.pdf').touch()
        (self.drive/'Dane').mkdir()
        for f in ('plik 01.pdf','Zrzut.PNG','inne.txt'):(self.drive/f).touch()
        Widget.widgets=[]
        names='PhotoImage Toplevel Frame Label Button Entry Menu Menubutton Scrollbar StringVar Canvas PanedWindow'.split()
        font=Mock()
        font.metrics.return_value=15
        font.measure.side_effect=lambda t:len(t)*8
        self.drives={self.drive:'Praca (D:)'}
        for m in (patch.multiple(tk,**dict.fromkeys(names,Widget)),patch.multiple(ttk,Treeview=Widget,Combobox=Widget),
                  patch.object(nav.tkfont,'Font',return_value=font),patch.object(file98,'_last',self.start),
                  patch.object(file98.folders,'shortcuts',return_value={'Pobrane':self.start}),
                  patch.object(nav,'volumes',return_value=self.drives),patch.object(file98.ui,'showwarning',side_effect=AssertionError)):
            m.start()
            self.addCleanup(m.stop)
    def select(self,interaction,save=False):
        def modal(d,edit,cancel):
            tree=next(w for w in Widget.widgets if '<<TreeviewSelect>>' in w.events)
            pc=next(w for w in Widget.widgets if w.kw.get('text')==' Mój komputer')
            cv=next(w for w in Widget.widgets if '<Button-1>' in w.events)
            self.assertEqual(list(tree.nodes.values()),['X.pdf'])
            pc.kw['command']()
            self.assertEqual(list(tree.nodes.values()),['Praca (D:)'])
            self.assertEqual(tree.kw['displaycolumns'],())
            interaction(d,edit,tree,cv)
        with patch.object(file98.ui,'modal',modal):
            return file98.select('Wybór',[('PDF i obrazy',('*.pdf','*.png'))],Widget(),multi=not save,save=save,initialfile='Gotowe.pdf' if save else '')
    def test_drives_and_multiple(self):
        def steps(d,edit,tree,cv):
            cv.tk=Mock()
            cv.tk.call.return_value=str(cv)
            navigator=cv.events['<Button-1>'].__self__
            cv.create_text=Mock()
            navigator.paint()
            self.assertEqual([call.kwargs['text'] for call in cv.create_text.call_args_list],['Pobrane','Mój komputer','Praca (D:)'])
            tree.selection_set('0')
            tree.events['<<TreeviewSelect>>'](None)
            tree.events['<Return>'](None)
            self.assertEqual(tree.kw['displaycolumns'],('size','date'))
            self.assertEqual(list(tree.nodes.values()),['Dane','plik 01.pdf','Zrzut.PNG'])
            d.events['<Alt-Left>'](None)
            self.assertEqual(list(tree.nodes.values()),['Praca (D:)'])
            d.events['<Alt-Left>'](None)
            self.assertEqual(list(tree.nodes.values()),['X.pdf'])
            d.events['<Alt-Home>'](None)
            cv.events['<Button-1>'](SimpleNamespace(x=26,y=52))
            self.assertEqual(list(tree.nodes.values()),['Praca (D:)'])
            cv.events['<Button-1>'](SimpleNamespace(x=77,y=52))
            tree.events['<Control-a>'](None)
            tree.events['<<TreeviewSelect>>'](None)
            tree.events['<Return>'](None)
        self.assertEqual(self.select(steps),tuple(str(self.drive/f) for f in ('plik 01.pdf','Zrzut.PNG')))
    def test_save_after_pc(self):
        def steps(d,edit,tree,cv):
            tree.identify_row=lambda y:'0'
            tree.identify_region=lambda x,y:'tree'
            tree.events['<Double-Button-1>'](SimpleNamespace(x=68,y=35))
            self.assertEqual(edit.kw['textvariable'].get(),'Gotowe.pdf')
            edit.events['<Return>'](None)
        self.assertEqual(self.select(steps,True),str(self.drive/'Gotowe.pdf'))

class PickerStyle(unittest.TestCase):
    def test_inset(self):
        layers=[]
        def frame(*args,**kw):
            item=Mock()
            layers.append((item,kw['bg']))
            return item
        with patch.object(tk,'Frame',side_effect=frame):
            outer,body=file98.inset(Mock())
        self.assertIs(layers[0][0],outer)
        self.assertIs(layers[-1][0],body)
        self.assertEqual([color for _,color in layers],
                         ['#808080','#ffffff','#000000','#dfdfdf','#ffffff'])
        for (f,_),offset in zip(layers[1:],[(1,0),(0,1)]*2):
            f.pack.assert_called_once_with(fill='both',expand=True,padx=offset,pady=offset)
