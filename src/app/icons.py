# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hand-drawn toolbar sprites for the Tk interface."""
import tkinter as tk
from pathlib import Path

def icon(name):
    pic=tk.PhotoImage(width=16,height=16)
    edge='#171717'
    def rect(x,y,r,b,colour):
        pic.put(colour,to=(x,y,r+1,b+1))
    def frame(x,y,r,b,colour):
        rect(x,y,r,b,edge)
        rect(x+1,y+1,r-1,b-1,colour)
    def dot(x,y,c=edge):rect(x,y,x,y,c)
    def sheet(x,y,w,h):
        frame(x,y,x+w,y+h,'white')
        for k in range(y+3,y+h,3):rect(x+2,k,x+w-2,k,'#747474')
    if name=='Dokument PDF':
        return tk.PhotoImage(file=str(Path(__file__).resolve().parent/'assets'/'matrix16.png'))
    elif name in ('Komputer','Pulpit'):
        frame(1,0,13,10,'#c0c0c0')
        rect(2,1,12,1,'white');rect(2,2,2,8,'white')
        frame(3,2,11,8,'#008484' if name=='Pulpit' else '#000080')
        rect(4,3,9,3,'#40baff');dot(4,4,'#c8ffff')
        rect(5,11,9,11,edge)
        frame(0,11,14,15,'#c0c0c0')
        rect(1,12,13,12,'white');rect(8,13,12,13,edge);dot(2,13,'#008000')
        if name=='Pulpit':
            frame(8,9,12,12,'#ffd041');frame(7,11,15,15,'#ffde62')
    elif name=='Dysk':
        frame(0,7,15,13,'#c0c0c0')
        for k in range(5):
            rect(4-k,3+k,11+k,3+k,edge)
            rect(5-k,3+k,10+k,3+k,'#efefef' if k else edge)
        rect(1,8,14,8,'white');rect(1,12,14,12,'#808080')
        rect(3,10,9,10,edge);rect(12,10,13,10,'#008000')
    elif name=='Plik':sheet(2,0,11,15)
    elif name in ('Wstecz','Wyżej','Nowy folder'):
        if name!='Wstecz':
            frame(0,3,7,6,'#ffe068')
            frame(0,5,14,14,'#ffe068')
            rect(1,6,13,6,'#ffffb3')
        if name=='Wyżej':
            for k in range(5):rect(8-k,2+k,8+k,2+k,'#003b96')
            rect(7,7,9,12,'#003b96')
        if name=='Nowy folder':
            rect(10,0,12,8,'#007700')
            rect(7,3,15,5,'#007700')
        if name=='Wstecz':
            for k in range(6):rect(1+k,7-k,1+k,7+k,'#003b96')
            rect(6,5,14,9,'#003b96')
            rect(6,6,13,7,'#32beff')
    elif name in ('left','center','right'):
        for i,n in enumerate([14,8,14,10,14,7,14]):
            x=1 if name=='left' else (16-n)//2 if name=='center' else 15-n
            rect(x,1+i*2,x+n-1,1+i*2,edge)
    elif name=='Kopiuj':
        sheet(0,0,9,11)
        sheet(6,4,9,11)
        for k in range(7,14,3):rect(8,k,13,k,'#003b96')
    elif name=='marker':
        for k in range(8):
            x=4+k
            rect(x,7-k,x+4,11-k,edge)
            rect(x+1,8-k,x+3,10-k,'#ffec51')
        rect(2,10,5,12,edge)
    elif name=='Folder':
        frame(0,2,7,6,'#ffd44e')
        frame(0,4,15,13,'#ffe068')
        rect(1,5,14,5,'#ffffb3')
        rect(1,6,1,12,'#fff190')
        rect(1,12,14,12,'#c68b00')
        rect(14,6,14,12,'#c68b00')
    elif name=='Otwórz…':
        frame(1,2,7,6,'#fbd451');frame(1,4,13,13,'#ffe063')
        sheet(4,1,7,10)
        for i in range(7):
            x=3-i//3
            rect(x,7+i,x+12,7+i,edge)
            if 0<i<6:rect(x+1,7+i,x+11,7+i,'#fff4ad' if i==1 else '#f7d367')
    elif name=='Zapisz':
        frame(1,1,14,14,'#164588');frame(4,1,11,6,'#b3b3b3')
        rect(8,2,9,4,edge);frame(3,8,12,14,'white')
        rect(5,10,10,10,'#777777');rect(5,12,10,12,'#777777')
    elif name=='Cofnij':
        for i in range(5):
            rect(1+i,7-i,1+i,7+i,'#003691')
        rect(6,6,12,8,'#003691');rect(11,7,13,11,'#003691')
        rect(10,12,12,12,'#003691');dot(9,13,'#003691')
    elif name=='Znajdź':
        frame(2,1,10,9,'#73cee0')
        rect(4,3,7,3,'white');dot(4,4,'white')
        for i in range(6):rect(9+i,9+i,10+i,10+i,'#152452')
    elif name=='Wyodrębnij':
        sheet(2,1,9,12);rect(6,7,13,9,'#006435')
        for i in range(4):rect(12+i,5+i,12+i,11-i,'#006435')
    elif name=='Połącz':
        sheet(0,1,8,11);sheet(6,3,8,11)
        rect(1,8,9,10,'#004bb8');rect(4,5,6,13,'#004bb8')
    elif name=='Maszyna':
        sheet(3,0,9,10);frame(0,7,15,14,'#737373')
        rect(2,7,13,7,'#16204b')
        for i in range(2,14,3):rect(i,9,i+1,10,'white')
        rect(4,12,11,12,'white')
    elif name=='Word':
        sheet(3,0,11,14)
        frame(0,4,12,14,'#003b96')
        for x,y in [(2,6),(10,6),(2,7),(10,7),(3,8),(9,8),(3,9),(9,9),(4,10),(8,10),
                    (4,11),(8,11),(5,10),(7,10),(5,9),(7,9),(6,8)]:dot(x,y,'white')
    elif name=='PNG':
        frame(0,1,15,14,'#82dfff')
        rect(10,3,12,5,'#ffff00')
        for i in range(6):
            rect(6-i,7+i,6+i,7+i,'#006433')
            if i>=2:rect(12-i,7+i,14,7+i,'#3d9b21')
        rect(1,13,14,13,'#1959ab')
    elif name=='del':
        for k in range(11):
            rect(2+k,2+k,3+k,3+k,'#af0000')
            rect(12-k,2+k,13-k,3+k,'#af0000')
    else:return None
    return pic
