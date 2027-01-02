# -*- coding: utf-8 -*-
"""ALA v0.3-base – Albanian Linguistic Annotator by Anila Çepani.
Anotim lokal: tokenizim, lematizim, morfologji dhe sintaksë; CoNLL-U, XML, Excel.
"""
import argparse, collections, csv, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile

from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
ALA_VERSION='0.3-base'
AUTHOR='Anila Çepani'
MANIFEST=json.loads((ROOT/'MANIFESTI_BURIMEVE.json').read_text(encoding='utf-8'))
PROFILE='raw'
def selected():
 return {'profile':'raw','model':'ALA_v0_3.udpipe'}
def pipeline_signature():
 return 'ALA-UDPipe-v0.3-base-only'
ENGINE_VERSION='1.3.1'
METAKEYS=('id','title','author','source','url','kind','date','date_src','period','language','words','access_note')
POS='ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split()

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,data):
 p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix(p.suffix+'.tmp'); t.write_bytes(data); os.replace(t,p)
def blocks(path):
 with path.open(encoding='utf-8') as f:
  comments=[]; rows=[]
  for line in f:
   line=line.rstrip('\r\n')
   if not line.strip():
    if rows:yield comments,rows
    comments=[];rows=[]
   elif line.startswith('#'):comments.append(line)
   else:
    row=line.split('\t')
    if len(row)!=10:raise ValueError('CoNLL-U: duhen 10 kolona: '+line[:80])
    rows.append(row)
  if rows:yield comments,rows

def clean(x):return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]','',str(x if x is not None else ''))
def sentence_text(comments,rows):
 for x in comments:
  if x.startswith('# text = '):return x[9:]
 return ''.join(r[1]+('' if 'SpaceAfter=No' in r[9].split('|') else ' ') for r,_ in surface(rows)).strip()
def surface(rows):
 words={int(r[0]):r for r in rows if r[0].isdigit()}; skip=set()
 for r in rows:
  if '-' in r[0]:
   a,b=map(int,r[0].split('-')); parts=[words[i] for i in range(a,b+1)];skip.update(range(a,b+1));yield r,parts
  elif r[0].isdigit() and int(r[0]) not in skip:yield r,[r]

def validate_syntax(path):
 total=0
 for comments,rows in blocks(path):
  w={int(r[0]):r for r in rows if r[0].isdigit()}
  if not w or set(w)!=set(range(1,len(w)+1)):
   raise ValueError('CoNLL-U: ID jo të njëpasnjëshme.')
  if any(not r[6].isdigit() or r[7] in ('','_') for r in w.values()):
   raise ValueError('Mungojnë HEAD/DEPREL: modeli nuk dha analizë sintaksore.')
  roots=[i for i,r in w.items() if r[6]=='0' and r[7]=='root']
  if len(roots)!=1 or sum(r[6]=='0' for r in w.values())!=1 or sum(r[7]=='root' for r in w.values())!=1:
   raise ValueError('CoNLL-U: rrënjë sintaksore jo unike.')
  for i in w:
   seen=set();k=i
   while k:
    if k in seen or k not in w:raise ValueError('CoNLL-U: cikël ose HEAD i pavlefshëm.')
    seen.add(k);k=int(w[k][6])
  total+=len(w)
 if not total:raise ValueError('Nuk u prodhua asnjë fjalë sintaksore.')
 return total

def xml_write(conllu,dest,meta,signature):
 root=ET.Element('text',{k:clean(v) for k,v in meta.items() if k in METAKEYS});root.set('annotation','ALA v'+ALA_VERSION);root.set('annotation_author',AUTHOR);root.set('model_sha256',signature)
 p=ET.SubElement(root,'p'); count=0; ns=0
 for comments,rows in blocks(conllu):
  ns+=1;s=ET.SubElement(p,'s',{'n':str(ns)})
  for r,parts in surface(rows):
   vals=['+'.join(clean(w[j]) for w in parts) for j in (2,3,5)]
   punct=all(w[3]=='PUNCT' for w in parts)
   attr={} if punct else {'hw':vals[0],'lemma':vals[0],'pos':vals[1],'class':vals[1],'feats':vals[2], 'ud_id':'+'.join(w[0] for w in parts),'head':'+'.join(w[6] for w in parts),'deprel':'+'.join(w[7] for w in parts)}
   if len(parts)>1:attr['ud_mwt']='Yes'
   e=ET.SubElement(s,'c' if punct else 'w',attr);e.text=clean(r[1]); e.tail='' if 'SpaceAfter=No' in r[9].split('|') else ' ';count+=1
  s.tail='\n'
 if not count:raise ValueError('Nuk u prodhua asnje token.')
 dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_suffix('.xml.tmp');ET.ElementTree(root).write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);os.replace(tmp,dest)
 return ns,count

def book(path):
 import xlsxwriter
 path.parent.mkdir(parents=True,exist_ok=True)
 return xlsxwriter.Workbook(str(path),{'constant_memory':True,'strings_to_formulas':False,'strings_to_urls':False})
class Table:
 def __init__(self,wb,name,headers,widths,edit=None):self.wb=wb;self.name=name;self.h=headers;self.widths=widths;self.edit=edit or [];self.part=0;self.new()
 def new(self):
  if self.part:self.finish()
  self.part+=1;self.s=self.wb.add_worksheet(self.name+(f'_{self.part}' if self.part>1 else ''));self.r=1
  hdr=self.wb.add_format({'bold':True,'font_color':'white','bg_color':'#234560','text_wrap':True}); editable=self.wb.add_format({'bg_color':'#FFF2CC','num_format':'@'})
  self.s.write_row(0,0,self.h,hdr);self.s.set_row(0,32);self.s.freeze_panes(1,0)
  for i,w in enumerate(self.widths):self.s.set_column(i,i,w,editable if i in self.edit else None)
 def add(self,values):
  if self.r>=1000000:self.new()
  self.s.write_row(self.r,0,[clean(v)[:32767] if isinstance(v,str) else v for v in values]);self.r+=1
 def finish(self):self.s.autofilter(0,0,max(0,self.r-1),len(self.h)-1)

def id_for(meta):
 title=re.sub(r'[^\w.-]+','_',str(meta.get('title','tekst')),flags=re.UNICODE).strip('._')[:55] or 'tekst'
 return title+'_'+hashlib.sha256(meta['id'].encode()).hexdigest()[:12]
def export_excel(con,xls,records,full,info):
 import citim
 f=xls/'FREKUENCAT.xlsx';wb=book(f)
 overview=Table(wb,'Modeli',['Fusha','Vlera'],[26,90]);
 for k,v in (info or {}).items():overview.add([str(k),str(v)])
 overview.finish()
 docs=Table(wb,'Dokumentet',['ID','Titulli','Burimi','URL','Data','Fjali','Tokena grafike'],[26,45,32,55,18,12,18]);freq=collections.Counter(); forms=collections.Counter();tokens=0
 tokenwb=None; tok=None; part=0; nfile=0
 try:
  for ix,rec in enumerate(records,1):
   m=rec['meta']; docs.add([rec['id'],m.get('title',''),m.get('source',''),m.get('url',''),m.get('date',''),rec['sentences'],rec['tokens']])
   for si,(comments,rows) in enumerate(blocks(con/(rec['id']+'.conllu')),1):
    for r in rows:
     if not r[0].isdigit():continue
     key=(r[2],r[3],r[1],r[5]);freq[key]+=1;forms[(r[2],r[3])]+=1;tokens+=1
     if full:
      if tokenwb is None or nfile>=500000:
       if tokenwb:tok.finish();citim.sheet(tokenwb);tokenwb.close()
       part+=1;nfile=0;tokenwb=book(xls/f'TOKENAT_{part:03d}.xlsx');tok=Table(tokenwb,'Tokenat',['Dokument','Fjalia','ID','FORM','LEMMA','UPOS','XPOS','FEATS','HEAD','DEPREL','DEPS','MISC'],[32,12,10,26,26,12,14,52,10,22,24,45])
      tok.add([rec['id'],si,*r]);nfile+=1
   if ix%100==0:print('Excel:',ix,'/',len(records),flush=True)
  a=Table(wb,'Lema_UPOS',['Lema','UPOS','Frekuenca (fjale UD)'],[34,14,24]);b=Table(wb,'Forma_Lema_FEATS',['Lema','UPOS','Forma','FEATS','Frekuenca (fjale UD)'],[30,13,30,60,24])
  for k,v in forms.most_common():a.add([*k,v])
  for k,v in freq.most_common():b.add([*k,v])
  for t in [docs,a,b]:t.finish()
  if tokenwb:tok.finish();citim.sheet(tokenwb);tokenwb.close();tokenwb=None
 finally:
  if tokenwb:tokenwb.close()
  citim.sheet(wb);wb.close()
 print('Fjale UD ne Excel:',tokens,flush=True)

