# SPDX-License-Identifier: AGPL-3.0-or-later
"""Conservative local inspection of PDF signature structures. No trust evaluation."""
import re
from typing import NamedTuple

GOV='https://www.gov.pl/web/gov/podpisz-dokument-elektronicznie-wykorzystaj-podpis-zaufany'

class Report(NamedTuple):
    signatures:int=0
    empty:int=0
    timestamps:int=0
    uncertain:bool=False
    later_data:bool=False

    @property
    def locked(self):
        return bool(self.signatures or self.timestamps or self.uncertain)

    @property
    def label(self):
        if self.later_data:return 'Zmiany po podpisie • sprawdź' if self.signatures else 'Zmiany po znaczniku czasu'
        if self.signatures:return f'Podpisy ({self.signatures}) • niezweryfikowane'
        if self.timestamps:return 'Znacznik czasu • sprawdź'
        if self.uncertain:return 'Podpis • wynik niepewny'
        if self.empty:return f'Puste pola podpisu ({self.empty})'
        return 'Nie wykryto podpisu w PDF'

    def details(self):
        parts=[]
        if self.signatures:
            parts.append(f'Wykryto dane podpisu w PDF. Liczba wpisów — {self.signatures}.')
        if self.timestamps:
            parts.append(f'Znaczniki czasu dokumentu — {self.timestamps}. Sam znacznik czasu nie wskazuje, kto podpisał dokument.')
        if self.later_data:
            parts.append('Za ostatnim rozpoznanym zakresem podpisu lub znacznika czasu są dodatkowe dane. Sprawdź bieżący dokument przed wysłaniem.')
        if self.empty:
            parts.append(f'Puste pola podpisu — {self.empty}. Samo pole nie potwierdza podpisania dokumentu.')
        if self.uncertain:
            parts.append('Nie udało się jednoznacznie odczytać wszystkich danych podpisu.')
        if not parts:
            parts.append('Nie wykryto osadzonego podpisu. Podpis może znajdować się w osobnym pliku, np. XML.')
        if self.locked:
            parts.append('Zmiany mogą unieważnić podpis. Pliki DOCX i PNG nie przenoszą podpisu.')
        parts.append('Czytnik nie potwierdza ważności, tożsamości podpisującego ani użycia Profilu Zaufanego. Na GOV.pl wskaż oryginalny podpisany plik. Czytnik sam niczego nie wysyła.')
        return '\n\n'.join(parts)

def inspect_pdf(doc,data):
    seen=set()
    signatures=set()
    stamps=set()
    ends=[]
    sign_ends=[]
    empty=0
    unsure=False
    def key(ref,name):
        return doc.xref_get_key(ref,name)
    def array(ref,name):
        kind,value=key(ref,name)
        if kind=='null':return []
        if kind=='xref':
            value=doc.xref_object(int(value.split()[0]),compressed=True)
        elif kind!='array':raise ValueError()
        if not re.fullmatch(r'\[\s*(?:\d+\s+\d+\s+R\s*)*\]',value):
            raise ValueError()
        return [int(i) for i in re.findall(r'(\d+)\s+\d+\s+R',value)]
    def signature(ref,name):
        nonlocal unsure
        kind,value=key(ref,name)
        if kind=='xref':
            ref=int(value.split()[0])
            prefix=''
        elif kind=='dict':
            prefix=name+'/'
        else:
            unsure=True
            return
        ranges=key(ref,prefix+'ByteRange')
        contents=key(ref,prefix+'Contents')
        if ranges[0]!='array' or contents[0]!='string' or not contents[1].strip('\x00\udcc0\udc80'):
            unsure=True
            return
        if not re.fullmatch(r'\[\s*\d+(?:\s+\d+){3}\s*\]',ranges[1]):
            unsure=True
            return
        a,b,c,d=map(int,re.findall(r'\d+',ranges[1]))
        if a!=0 or not 0<b<c or not d or c+d>len(data):
            unsure=True
            return
        target=stamps if (key(ref,prefix+'Type')[1]=='/DocTimeStamp' or
                          key(ref,prefix+'SubFilter')[1]=='/ETSI.RFC3161') else signatures
        target.add((ref,prefix))
        ends.append(c+d)
        if target is signatures:sign_ends.append(c+d)
    def visit(ref,inherited=None,depth=0):
        nonlocal empty,unsure
        if depth>64 or ref in seen or not 0<ref<doc.xref_length():
            unsure=True
            return
        seen.add(ref)
        kind,ft=key(ref,'FT')
        if kind=='null':ft=inherited
        kids=array(ref,'Kids')
        hasval=key(ref,'V')[0]!='null'
        if ft=='/Sig':
            if hasval:signature(ref,'V')
            elif not kids or all(key(k,'Subtype')[1]=='/Widget' and key(k,'T')[0]=='null'
                                 and key(k,'V')[0]=='null' for k in kids):
                empty+=1
        for child in kids:
            if (ft=='/Sig' and key(child,'Subtype')[1]=='/Widget' and key(child,'T')[0]=='null'
                    and key(child,'V')[0]=='null' and key(child,'Kids')[0]=='null'):
                continue
            visit(child,ft,depth+1)
    try:
        root=doc.pdf_catalog()
        if doc.is_repaired or key(root,'AcroForm/XFA')[0]!='null':unsure=True
        for ref in array(root,'AcroForm/Fields'):visit(ref)
        for perm in ['Perms/DocMDP','Perms/UR','Perms/UR3']:
            if key(root,perm)[0]!='null':signature(root,perm)
        if not signatures and not stamps:
            if (b'/ByteRange' in data or (not empty and (doc.get_sigflags()>0 or
                re.search(rb'/(?:FT|Type)\s*/(?:Sig|DocTimeStamp)\b',data)))):
                unsure=True
    except Exception:
        unsure=True
    last=max(sign_ends or ends,default=0)
    extra=bool(last and re.search(rb'[^\x00\t\n\f\r ]',memoryview(data)[last:]))
    return Report(len(signatures),empty,len(stamps),unsure,extra)
