# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build the native ICO and fixed-pixel UI resources. No external fonts or graphics."""
from pathlib import Path
from PIL import Image,ImageDraw
from random import Random
root=Path(__file__).parent/'app'/'assets'
root.mkdir(exist_ok=True)
small={'P':[6,5,6,4,4],'D':[6,5,5,5,6],'F':[7,4,6,4,4]}
def badge(n):
    tiny=n==16
    img=Image.new('RGBA',(n,n))
    d=ImageDraw.Draw(img)
    if tiny:
        d.polygon([(1,0),(10,0),(14,4),(14,15),(1,15)],fill='#011b12',outline='black')
        d.line([(2,13),(2,1),(9,1)],fill='#77ffb6')
        d.line([(10,1),(10,4),(13,4)],fill='white')
        d.line([(3,8),(3,3),(6,6),(9,3),(9,8)],fill='#33ff74')
        d.rectangle((0,9,15,15),fill='#00603a',outline='black')
        d.line((1,10,14,10),fill='#179d55')
        xx,yy=2,10
    else:
        d.polygon([(4,0),(20,0),(29,9),(29,31),(4,31)],fill='#001008',outline='black')
        d.line([(5,29),(5,1),(19,1)],fill='#afffd7')
        d.line([(6,2),(19,2)],fill='#157f51')
        d.line([(28,10),(28,30),(6,30)],fill='#28aa69')
        d.polygon([(20,0),(20,9),(29,9)],fill='#cffff0',outline='black')
        d.line([(21,3),(21,8),(26,8)],fill='#58cf8a')
        for x,y in [(8,6),(12,4),(15,8),(18,3),(24,12)]:
            for a in range(y,22,3):d.line((x,a,x,a+1),fill='#147c44')
        for offset,color in [(2,'#15a653'),(1,'#43fe83'),(0,'#e1ffe8')]:
            d.line([(8+offset,18),(8+offset,7),(15+offset,14),(21+offset,8),(21+offset,18)],fill=color)
        d.rectangle((0,19,26,29),fill='#006035',outline='black')
        d.line([(1,28),(1,20),(25,20)],fill='#59f498')
        d.line([(2,28),(25,28),(25,21)],fill='#002015')
        xx,yy=4,22
    for j,ch in enumerate('PDF'):
        for y,bits in enumerate(small[ch]):
            for x in range(3):
                if bits&(4>>x):
                    k=xx+j*(4 if tiny else 7)+x*(1 if tiny else 2)
                    d.line((k,yy+y,k+(0 if tiny else 1),yy+y),fill='white')
    return img
glyphs={
'P':[126,99,99,99,126,96,96,96,96],
'D':[124,102,99,99,99,99,99,102,124],
'F':[127,96,96,96,126,96,96,96,96],
'M':[99,119,127,107,107,99,99,99,99],
'A':[28,54,99,99,127,99,99,99,99],
'T':[127,127,24,24,24,24,24,24,24],
'R':[126,99,99,99,126,108,102,99,99],
'I':[63,12,12,12,12,12,12,12,63],
'X':[99,99,54,28,8,28,54,99,99],
'3':[62,99,3,6,28,6,3,99,62],
'1':[12,28,60,12,12,12,12,12,63],
'.':[0]*7+[24,24],
'4':[6,14,30,54,102,127,6,6,6]
}
def letters(d,word,x,y,sx,sy,colors):
    for ch in word:
        if ch==' ':x+=sx*3;continue
        for j,bits in enumerate(glyphs[ch]):
            for k in range(7):
                if not bits&(64>>k):continue
                a,b=x+k*sx,y+j*sy
                d.rectangle((a,b,a+sx-1,b+sy-1),fill=colors[j] if isinstance(colors,list) else colors)
        x+=sx*8
def header():
    im=Image.new('RGB',(600,156),'#010a07')
    d=ImageDraw.Draw(im)
    rnd=Random(314159)
    katakana=['1f04140202','021f0a0a12','081f0a081f','10090a0403','1f0102100c','041f041f04','041c040408','001f01021c','08080c0a08','151515011e','1e02021f02','0f0909010e','041f05050a','0404040404','040a0a0a04','080c0e0a1f']
    for x in range(3,600,9):
        head=rnd.randrange(-15,165)
        length=rnd.randrange(5,19)
        for k in range(-1,15):
            y=k*11+rnd.randint(0,1)
            dist=(head-y)%190
            lum=max(0,1-dist/(length*11))**2
            lum*=1 if x<37 or x>556 or y<31 or y>108 else .26
            if lum<.03:continue
            color=(int(15*lum),int(18+208*lum),int(10+97*lum))
            if lum>.82:color=(125,255,170)
            for i,mask in enumerate(bytes.fromhex(rnd.choice(katakana))):
                for b in range(5):
                    if mask&(1<<b):d.line((x+b,y+2*i,x+b,y+2*i+1),fill=color)
    for y,c in [(0,'#12a15d'),(1,'#063d23'),(154,'#063d23'),(155,'#12a15d')]:d.line((0,y,599,y),fill=c)
    d.line((38,39,560,39),fill='#17643e')
    d.line((38,115,560,115),fill='#17643e')
    d.line((38,39,82,39),fill='#5bffa0')
    d.line((515,115,560,115),fill='#5bffa0')
    letters(d,'PDF MATRIX',42,54,6,6,'#00160a')
    letters(d,'PDF',40,51,6,6,['#fafffa','#eaffef','#d2fcd9','#c9ffd5','#a5efb9','#8adb9c','#a0ebb5','#ddffe4','#a3eabb'])
    letters(d,'MATRIX',202,51,6,6,['#e2ffee','#b2ffcd','#7bffa2','#56f888','#3bed71','#18bc59','#34d075','#6aff9f','#26d367'])
    d.rectangle((500,74,560,104),fill='#76fb9a')
    letters(d,'3',503,80,2,2,'#001c11')
    letters(d,'.',513,80,2,2,'#001c11')
    letters(d,'14',524,80,2,2,'#001c11')
    return im
if __name__=='__main__':
    sizes=[16,24,32,48,64,128,256]
    pics=[badge(16 if n<32 else 32).resize((n,n),Image.Resampling.NEAREST) for n in sizes]
    for i in [0,2,3]:pics[i].save(root/f'matrix{sizes[i]}.png')
    from monitor import build
    build(root)
    pics[-1].save(root/'PDFDocument.ico',sizes=[(n,n) for n in sizes],append_images=pics[:-1])
    header().save(root/'header.png')
