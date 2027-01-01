# -*- coding: utf-8 -*-
"""ALA v0.4 – Albanian Linguistic Annotator by Anila Çepani.
Anotim lokal: tokenizim, lematizim, morfologji dhe sintaksë; CoNLL-U, XML, Excel.
"""
import argparse, collections, csv, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile
from ala_rules import rules as apply_rules, LEXPATH
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
ALA_VERSION='0.4'
AUTHOR='Anila Çepani'
MANIFEST=json.loads((ROOT/'MANIFESTI_BURIMEVE.json').read_text(encoding='utf-8'))
PROFILE='raw'
def selected():
 p=ROOT/'PROFILI_DEV.json'
 if not p.is_file():raise RuntimeError('Mungon profili i fiksuar. Shpaketo paketen e plote.')
 v=json.loads(p.read_text(encoding='utf-8'))
 if v.get('status')!='DEV_SELECTION_COMPLETE_EXPERIMENTAL' or v.get('model')!='ALA_v0_3.udpipe' or v.get('profile')!='morph' or v.get('dev_sha256')!=MANIFEST['dev_sha256'] or v.get('rules_sha256')!=sha(ROOT/'ala_rules.py') or v.get('lexicon_sha256')!=sha(LEXPATH):raise RuntimeError('Profili i fiksuar nuk perputhet. Shpaketo paketen origjinale.')
 return v
PIPELINE='ALA-0.4-frozen-morph'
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
def run(args,**kw):return subprocess.run([str(x) for x in args],check=True,**kw)
def engine_candidates():
 # Only the executable can be reused: a model is never copied or inferred from cache.
 explicit=os.environ.get('ALA_UDPIPE_EXE')
 if explicit: yield Path(explicit)
 for base in (ROOT/'MODELI_UDPIPE'/'bin',ROOT.parent/'TRAJNIMI_SALT'/'UDPIPE_BIN',ROOT.parent/'MODELI_UDPIPE'/'bin'):
  if base.is_dir():
   for name in ('udpipe.exe','udpipe'):
    yield from sorted(base.rglob(name))
 if os.name=='nt':
  local=os.environ.get('LOCALAPPDATA')
  if local:yield Path(local)/'UDPipeShqipProve'/'bin'/'udpipe.exe'
 found=shutil.which('udpipe')
 if found:yield Path(found)

def pipeline_signature():
 return PIPELINE+':'+PROFILE+':'+sha(ROOT/'ala_rules.py')+':'+sha(LEXPATH)
def model_setup():
 global PROFILE
 config=selected();PROFILE=config['profile'];MODELNAME=config['model'];EXPECTED_SHA=MANIFEST['models'][MODELNAME]
 md=ROOT/'MODELI_UDPIPE'; model=md/MODELNAME
 if not model.is_file():raise RuntimeError('Mungon modeli i ALA-s: MODELI_UDPIPE/'+MODELNAME+'. Shpaketo paketën plotësisht.')
 actual=sha(model)
 if actual!=EXPECTED_SHA:raise RuntimeError('Hash-i i modelit nuk përputhet me ALA v0.4. Mos përdor një model tjetër në vend të tij.')
 errors=[]; seen=set(); exe=None
 for cand in engine_candidates():
  cand=cand.resolve()
  if cand in seen or not cand.is_file():continue
  seen.add(cand)
  try:
   v=run([cand,'--version'],capture_output=True,encoding='utf-8',errors='replace')
   version=(v.stdout+' '+v.stderr).strip()
   if re.search(r'(?<![0-9.])'+re.escape(ENGINE_VERSION)+r'(?![0-9.])',version):
    exe=cand;break
   errors.append(cand.name+': '+version[:100])
  except (OSError,subprocess.CalledProcessError) as e:errors.append(str(e))
 if not exe:
  raise RuntimeError('Nuk u gjet UDPipe '+ENGINE_VERSION+' i ekzekutueshëm. Kopjo skedarin e ekzekutueshëm të UDPipe në MODELI_UDPIPE/bin ose përcakto shtegun e tij te ALA_UDPIPE_EXE. '+('; '.join(errors)[:400]))
 info={'project':'ALA – Albanian Linguistic Annotator','author':AUTHOR,'version':ALA_VERSION,'model':model.name,'sha256':actual,
       'engine_version':ENGINE_VERSION,'engine_sha256':sha(exe),'engine_path':str(exe),'pipeline':pipeline_signature(),'rules_sha256':sha(ROOT/'ala_rules.py'),'lexicon_sha256':sha(LEXPATH),'hybrid':PROFILE!='raw','profile':PROFILE,
       'parser':True,'status':'experimental hybrid pilot; reference evaluation provisional; no retraining'}
 atomic(md/'INFO.json',json.dumps(info,ensure_ascii=False,indent=2).encode('utf-8'))
 print('ALA v'+ALA_VERSION+' | '+AUTHOR+' | modeli i verifikuar: '+model.name,flush=True)
 print('UDPipe '+ENGINE_VERSION+' | '+str(exe),flush=True)
 return exe,model,info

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

def hybrid_write(raw,dest,log):
 """Keep original model output separately. Process and log each sentence.
 A TSV per document is human-readable without an additional dependency."""
 t=dest.with_suffix(dest.suffix+'.tmp')
 logtmp=log.with_suffix(log.suffix+'.tmp')
 fields=['sentence','id','form','field','before','after','rule','reason','status']
 counts=collections.Counter();review=collections.Counter()
 log.parent.mkdir(parents=True,exist_ok=True)
 try:
  with t.open('w',encoding='utf-8',newline='\n') as out, logtmp.open('w',encoding='utf-8-sig',newline='') as lf:
   w=csv.DictWriter(lf,fieldnames=fields,delimiter='\t',lineterminator='\n');w.writeheader()
   for si,(comments,rows) in enumerate(blocks(raw),1):
    new,events=apply_rules(rows,PROFILE)
    if [(r[0],r[1]) for r in rows]!=[(r[0],r[1]) for r in new]:raise ValueError('Rregullat nuk duhet të ndryshojnë tokenizimin.')
    for event in events:
     w.writerow({'sentence':si,**event})
     (counts if event['status']=='KORRIGJUAR' else review)[event['rule']]+=1
    for line in comments:out.write(line+'\n')
    for row in new:out.write('\t'.join(row)+'\n')
    out.write('\n')
  validate_syntax(t)
  os.replace(logtmp,log);os.replace(t,dest)
 finally:
  for p in (t,logtmp):
   if p.exists():p.unlink()
 return dict(counts),dict(review)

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

def get_inputs(demo=False):
 base=ROOT/('PROVE_ALA' if demo else 'TEKSTE_PER_ANOTIM')
 paths=sorted(p for p in base.rglob('*') if p.is_file() and p.suffix.lower()=='.txt' and not p.name.startswith('_'))
 return ('PROVA_ALA' if demo else 'TEKSTET'),[(p,{'id':p.relative_to(base).as_posix(),'title':p.stem,'source':p.relative_to(base).as_posix()}) for p in paths]

def outputdirs(project):return [ROOT/x/project for x in ('REZULTATE_CONLLU','REZULTATE_XML_LANCSBOX','REZULTATE_EXCEL')]
def id_for(meta):
 title=re.sub(r'[^\w.-]+','_',str(meta.get('title','tekst')),flags=re.UNICODE).strip('._')[:55] or 'tekst'
 return title+'_'+hashlib.sha256(meta['id'].encode()).hexdigest()[:12]
def annotate(demo=False,full_excel=False,limit=0):
 import xlsxwriter
 project,inputs=get_inputs(demo)
 if not inputs:raise RuntimeError('Nuk ka tekste TXT. Kopjo tekste UTF-8 ne TEKSTE_PER_ANOTIM.')
 if limit:inputs=inputs[:limit];project+='_PROVE'
 exe,model,info=model_setup(); con,xml,xls=outputdirs(project)
 base=con/'MODELI_BAZE'; logs=xls/'REGJISTRI_I_RREGULLAVE'
 for p in (con,xml,xls,base,logs):p.mkdir(parents=True,exist_ok=True)
 manifest=xls/'manifest.json'; state=xls/'gjendja.json'; previous=json.loads(state.read_text(encoding='utf-8')) if state.exists() else {}; old=previous.get('records',{}) if previous.get('model')==info['sha256'] and previous.get('engine')==info['engine_sha256'] and previous.get('pipeline')==info['pipeline'] else {}
 records={};fail=[]; interrupted=False
 for i,(src,m) in enumerate(inputs,1):
  ident=id_for(m);cp=con/(ident+'.conllu');xp=xml/(ident+'.xml');bp=base/(ident+'.conllu');lp=logs/(ident+'.tsv')
  try:
   fp=sha(src); fingerprint=hashlib.sha256((fp+json.dumps(m,sort_keys=True,ensure_ascii=False)).encode()).hexdigest()
   prior=old.get(ident,{})
   if prior.get('fingerprint')==fingerprint and cp.is_file() and xp.is_file() and bp.is_file() and lp.is_file() and cp.stat().st_size and xp.stat().st_size and prior.get('raw_sha256')==sha(bp) and prior.get('corrected_sha256')==sha(cp) and prior.get('log_sha256')==sha(lp):
    validate_syntax(cp); validate_syntax(bp); ET.parse(xp);r=prior; note='RUAJTUR'
   else:
    # Validate UTF-8 and normalize BOM. No remote service is called.
    data=src.read_text(encoding='utf-8-sig').encode('utf-8'); tmp=bp.with_suffix('.conllu.tmp')
    with tmp.open('wb') as f:run([exe,'--tokenizer=normalized_spaces','--tag','--parse',model],input=data,stdout=f)
    validate_syntax(tmp)
    os.replace(tmp,bp)
    changed,review=hybrid_write(bp,cp,lp)
    ns,n=xml_write(cp,xp,m,info['sha256'])
    r={'id':ident,'fingerprint':fingerprint,'source':str(src),'meta':m,'sentences':ns,'tokens':n,'raw_sha256':sha(bp),'corrected_sha256':sha(cp),'log_sha256':sha(lp),'rule_counts':changed,'review_counts':review};note='OK'
   records[ident]=r
   # Keep completed prior files in checkpoint, even when run interrupted.
   old[ident]=r;atomic(state,json.dumps({'model':info['sha256'],'engine':info['engine_sha256'],'pipeline':info['pipeline'],'records':old},ensure_ascii=False).encode())
   print(f'[{i}/{len(inputs)}] {note}: {src.name} | {r["tokens"]} tokena grafike',flush=True)
  except KeyboardInterrupt:interrupted=True;print('\nNderprere; rezultatet e perfunduara ruhen. Rinis te njejtin BAT.',flush=True);break
  except Exception as e:fail.append({'source':str(src),'error':str(e)});print('GABIM:',src,e,flush=True)
 if not interrupted:
  # Quarantine stale output from changed/removed/failed sources, do not erase.
  for folder,ext in [(con,'.conllu'),(xml,'.xml'),(base,'.conllu'),(logs,'.tsv')]:
   for p in folder.glob('*'+ext):
    if p.stem not in records:
     archive=ROOT/'ARKIV_REZULTATE_TE_VJETRA'/project/(folder.name if folder in (base,logs) else folder.parent.name);archive.mkdir(parents=True,exist_ok=True);target=archive/p.name
     if target.exists():target=archive/(p.stem+'_'+sha(p)[:10]+p.suffix)
     shutil.move(p,target)
  atomic(state,json.dumps({'model':info['sha256'],'engine':info['engine_sha256'],'pipeline':info['pipeline'],'records':records},ensure_ascii=False).encode())
 summary=collections.Counter();review_summary=collections.Counter()
 for rec in records.values():summary.update(rec.get('rule_counts',{}));review_summary.update(rec.get('review_counts',{}))
 report={'project':project,'model':info,'complete':False,'exports_complete':False,'records':list(records.values()),'errors':fail,'rule_counts':dict(summary),'review_counts':dict(review_summary),'changed_fields':sum(summary.values()),'review_flags':sum(review_summary.values())}
 def save_report():atomic(manifest,json.dumps(report,ensure_ascii=False,indent=2).encode())
 save_report()
 atomic(ROOT/'PROJEKTI_I_FUNDIT.txt',project.encode())
 if interrupted:raise RuntimeError('Procesi u ndërpre. Rinis të njëjtin BAT; rezultatet e përfunduara janë ruajtur.')
 if not records:raise RuntimeError('Asnje dokument i anotuar. Kontrollo manifest.json.')
 try:
  excel(project,list(records.values()),full_excel,info)
 except Exception as e:
  report['export_error']=str(e);save_report();raise
 report['exports_complete']=True;report['complete']=not fail;save_report()
 print('RREGULLAT:',sum(summary.values()),'nderhyrje ne fusha |',sum(review_summary.values()),'sinjalizime per shqyrtim',flush=True)
 print('PERFUNDUAR:',project,'|',len(records),'dokumente |',len(fail),'gabime. Shih manifest.json.',flush=True)
 if fail:raise RuntimeError('Disa dokumente nuk u anotuan. Shih manifest.json para përdorimit të korpusit.')

def excel(project,records,full=False,info=None):
 con,_,xls=outputdirs(project)
 with tempfile.TemporaryDirectory(dir=xls,prefix='_excel_') as tmp:
  staging=Path(tmp); export_excel(con,staging,records,full,info)
  for old in xls.glob('TOKENAT_*.xlsx'):
   if not (staging/old.name).exists():
    archive=ROOT/'ARKIV_REZULTATE_TE_VJETRA'/project/'REZULTATE_EXCEL';archive.mkdir(parents=True,exist_ok=True)
    target=archive/(old.stem+'_'+sha(old)[:10]+old.suffix)
    os.replace(old,target)
  for f in staging.glob('*.xlsx'):os.replace(f,xls/f.name)
 print('Excel:',xls/'FREKUENCAT.xlsx',flush=True)

def export_excel(con,xls,records,full,info):
 import citim
 f=xls/'FREKUENCAT.xlsx';wb=book(f)
 overview=Table(wb,'Modeli',['Fusha','Vlera'],[26,90]);
 for k,v in (info or {}).items():overview.add([str(k),str(v)])
 overview.finish()
 corrections=Table(wb,'Rregullat',['Kodi','Fusha të ndryshuara','Sinjalizime për shqyrtim'],[24,28,32])
 rule_counts=collections.Counter();review_counts=collections.Counter()
 for rec in records:rule_counts.update(rec.get('rule_counts',{}));review_counts.update(rec.get('review_counts',{}))
 for code in sorted(rule_counts.keys()|review_counts.keys()):corrections.add([code,rule_counts[code],review_counts[code]])
 corrections.finish()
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

def test_gold():
 exe,model,info=model_setup(); files=sorted((ROOT/'TEST_I_PAVARUR').glob('*.conllu'))
 if not files:raise RuntimeError('Vendos CoNLL-U reference te pavarur ne TEST_I_PAVARUR (jo train/dev).')
 out=['Vleresim i motorit baze UDPipe, pa shtresen hibride ALA v0.4.']
 for flags,label in [(['--tokenize','--tag','--parse'],'Pipeline i plote'),(['--tag','--parse'],'Me tokenizim GOLD')]:
  r=run([exe,'--accuracy',*flags,model,*files],capture_output=True,encoding='utf-8',errors='replace');out.append(label+'\n'+r.stdout+'\n'+r.stderr)
 atomic(ROOT/'VERIFIKIMI'/'TEST_GOLD.txt',('\n'.join(out)).encode());print('\n'.join(out))

def main():
 p=argparse.ArgumentParser(description='ALA v0.4 – Albanian Linguistic Annotator by Anila Çepani')
 p.add_argument('mode',choices=['model','provo','annotate','gold'])
 p.add_argument('--full-excel',action='store_true')
 p.add_argument('--limit',type=int,default=0)
 a=p.parse_args()
 if a.mode=='model':model_setup();print('MODELI GATI.')
 elif a.mode=='provo':annotate(demo=True,full_excel=True)
 elif a.mode=='annotate':annotate(demo=False,full_excel=a.full_excel,limit=a.limit)
 else:test_gold()
if __name__=='__main__':
 try:main()
 except Exception as e:
  print('GABIM: '+str(e),file=sys.stderr,flush=True);sys.exit(1)
