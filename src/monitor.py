# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build a pixel-aligned Windows icon group, with separate 32-bit DIBs and legacy AND masks."""
from pathlib import Path
import struct,zlib
SIZES=(16,20,24,32,40,48,64,96,128,256)
def monitor(n):
    pixels=[[(0,0,0,0)]*n for _ in range(n)]
    def snap(x):return int(x*n/32+.5)
    def rect(x0,y0,x1,y1,color):
        x,y=snap(x0),snap(y0)
        rgba=(*bytes.fromhex(color),255)
        for j in range(y,min(n,max(y+1,snap(y1)))):
            for i in range(x,min(n,max(x+1,snap(x1)))):pixels[j][i]=rgba
    dark='0c0e0e'; pale='fffef0';grey='95958c'; cream='dad9c8'
    # Low, wide computer base, bevels and front controls.
    rect(2,25,32,31,dark);rect(0,24,31,31,dark)
    rect(1,25,30,30,grey);rect(1,25,29,29,pale);rect(2,26,29,29,cream)
    rect(4,27,13,28,'464742');rect(16,26,22,29,'81837a');rect(16,26,21,28,pale)
    rect(24,26,28,29,dark);rect(25,27,27,28,'00ed41')
    rect(8,21,24,25,dark);rect(9,22,23,24,'797b71');rect(10,23,21,24,'acac9e')
    # CRT casing & recessed phosphor screen.
    rect(4,3,31,22,dark);rect(2,1,30,23,dark)
    rect(3,2,29,22,'73766c');rect(3,2,28,21,pale)
    rect(4,3,28,21,cream);rect(5,4,27,19,pale)
    rect(5,4,26,18,'717569');rect(6,5,26,18,'070a09')
    rect(7,6,25,17,'002414');rect(8,7,24,16,'001409')
    if n>=24:
        for i,k in enumerate([8,11,14,17,20,23]):
            start=[7,8,7,6,9,7][i]
            for y in range(start,16,2):
                rect(k,y,k+1,y+1,'00823a' if y==start else '004c2a')
        rect(6,19,10,20,'808077');rect(22,19,25,20,'006235');rect(23,19,24,20,'13ef55')
    if n<=20:
        rect(6,6,26,18,'001007')
        for y,s in enumerate(['1000001','1100011','1010101','1001001','1000001']):
            for x,ch in enumerate(s):
                if ch=='1':rect(8+2*x,8+2*y,10+2*x,10+2*y,'50ff86')
        rect(2,24,30,26,pale);rect(2,26,30,30,cream)
        rect(4,26,14,28,'494b42');rect(22,26,28,28,'007e32')
        rect(24,26,26,28,'00fe67')
    else:
        for i,pat in enumerate(['1100000000011','1110000000111','1111000001111','1101100011011','1100110110011','1100011100011','1100001000011','1100000000011','1100000000011']):
            for j,ch in enumerate(pat):
                if ch=='1':rect(9+j,7+i,10+j,8+i,('afffd1','68ffa5','3efe90','18fa74','14f875','1af66a','20ed6c','15e46d','0eca54')[i])
    return pixels

def dib(pixels):
    n=len(pixels)
    rows=bytearray()
    masks=bytearray()
    for row in reversed(pixels):
        mask=bytearray(((n+31)//32)*4)
        for x,(r,g,b,a) in enumerate(row):
            rows.extend((b,g,r,a))
            if not a:mask[x//8]|=128>>(x%8)
        masks.extend(mask)
    return struct.pack('<IiiHHIIiiII',40,n,2*n,1,32,0,len(rows),0,0,0,0)+rows+masks

def png(pixels):
    n=len(pixels)
    def chunk(key,data):
        return struct.pack('>I',len(data))+key+data+struct.pack('>I',zlib.crc32(key+data))
    raw=b''.join(b'\0'+bytes(x for px in row for x in px) for row in pixels)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
def build(root):
    header=struct.pack('<HHH',0,1,len(SIZES))
    data=bytearray()
    for n in SIZES:
        pixels=monitor(n)
        if n in (16,32,48,64): (root/f'crt{n}.png').write_bytes(png(pixels))
        image=dib(pixels)
        header+=struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(image),6+16*len(SIZES)+len(data))
        data+=image
    (root/'PDFMatrix.ico').write_bytes(header+data)
if __name__=='__main__':build(Path(__file__).parent/'app'/'assets')
