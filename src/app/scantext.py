# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local OCR only. TextPage objects belong to an open document, never to the PDF file."""
from collections import OrderedDict
from pathlib import Path
import math
import pymupdf as pdf

MODELS=Path(__file__).resolve().parent/'assets'/'tessdata'
LANGUAGES='pol+eng'

def cached(doc,n):
    cache=getattr(doc,'_matrix_ocr',None)
    if cache is not None and n in cache:
        cache.move_to_end(n)
        return cache[n]

def recognize(page):
    doc=page.parent
    if not doc.permissions & pdf.PDF_PERM_COPY:
        raise ValueError('Ten dokument nie zezwala na kopiowanie tekstu.')
    n=page.number
    previous=cached(doc,n)
    if previous is not None:return previous
    dpi=resolution(page)
    try:
        text=page.get_textpage_ocr(language=LANGUAGES,full=True,dpi=dpi,tessdata=str(MODELS))
    except Exception as exc:
        raise ValueError('Błąd lokalnego OCR. Sprawdź modele językowe i biblioteki PDF. '+str(exc)) from exc
    return remember(doc,n,text)

def resolution(page):
    if not all((MODELS/(lang+'.traineddata')).is_file() for lang in LANGUAGES.split('+')):
        raise ValueError('Brakuje modeli OCR. Wypakuj całą paczkę PDF Matrix.')
    w,h=page.rect.width,page.rect.height
    if not (w>0 and h>0):raise ValueError('Nieprawidłowy rozmiar strony.')
    dpi=int(min(230,72*math.sqrt(11000000/(w*h)),72*12000/max(w,h)))
    if dpi<1:raise ValueError('Strona jest za duża do rozpoznania.')
    return dpi

def remember(doc,n,text):
    if not text.extractText().strip():raise ValueError('OCR nie rozpoznał tekstu na tej stronie.')
    if not hasattr(doc,'_matrix_ocr'):doc._matrix_ocr=OrderedDict()
    cache=doc._matrix_ocr
    cache[n]=text
    if len(cache)>32:cache.popitem(last=False)
    return text

def _send_page(pipe,data):
    # A pipe send may wait while a Windows child imports Python modules.
    try:pipe.send_bytes(data)
    except (OSError,ValueError):pass
    finally:pipe.close()

def _worker(channel,source_pipe,dpi):
    """Run MuPDF in an isolated process. Return a small, text-only OCR page."""
    try:
        with source_pipe:data=source_pipe.recv_bytes()
        with pdf.open(stream=data,filetype='pdf') as source:
            pix=source[0].get_pixmap(matrix=pdf.Matrix(dpi/72,dpi/72))
            raw=pix.pdfocr_tobytes(compress=False,language=LANGUAGES,tessdata=str(MODELS))
        del pix
        with pdf.open(stream=raw,filetype='pdf') as result:
            page=result[0]
            for image in page.get_images():page.delete_image(image[0])
            compact=result.tobytes(garbage=3,deflate=True)
        channel.send_bytes(compact)
    except Exception:
        # A failed background job leaves the normal synchronous path available.
        pass
    finally:
        channel.close()

class ScanJob:
    def __init__(self,doc,n):
        import multiprocessing as mp
        import threading
        import time
        if not doc.permissions & pdf.PDF_PERM_COPY:
            raise ValueError('Ten dokument nie zezwala na kopiowanie tekstu.')
        self.doc=doc
        self.n=n
        dpi=resolution(doc[n])
        with pdf.open() as one:
            one.insert_pdf(doc,from_page=n,to_page=n,links=False)
            snapshot=one.tobytes()
        context=mp.get_context('spawn')
        self.reader,sender=context.Pipe(duplex=False)
        source_pipe,writer=context.Pipe(duplex=False)
        self.process=context.Process(target=_worker,args=(sender,source_pipe,dpi),daemon=True)
        try:
            self.process.start()
            threading.Thread(target=_send_page,args=(writer,snapshot),daemon=True).start()
        except BaseException:
            self.reader.close()
            writer.close()
            if self.process.is_alive():self.process.terminate()
            raise
        finally:
            source_pipe.close()
            sender.close()
        self.deadline=time.monotonic()+90

    def poll(self):
        import time
        if not self.reader.poll():
            if self.process.is_alive() and time.monotonic()<self.deadline:return None
            raise RuntimeError('Przerwano OCR.')
        raw=self.reader.recv_bytes()
        page=self.doc[self.n]
        with pdf.open(stream=raw,filetype='pdf') as compact:
            ocr_page=compact[0]
            k=page.rect.width/ocr_page.rect.width
            text=ocr_page.get_textpage(flags=0,matrix=pdf.Matrix(k,k)*page.derotation_matrix)
        return remember(self.doc,self.n,text)

    def close(self):
        self.reader.close()
        if self.process.is_alive():self.process.terminate()
        self.process.join(timeout=.02)
        if not self.process.is_alive():self.process.close()
