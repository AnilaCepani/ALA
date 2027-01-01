"""ALA v0.4 – transparent candidate post-processing by the project of Anila Çepani.
Rules use token morphology and dependency context, not sentence-specific replacements.
Preserve original rows, return per-field decisions and review flags.
"""
from pathlib import Path
import json, collections

LEXPATH=Path(__file__).resolve().parent/'RREGULLAT'/'lema_train.json'
LEX=json.loads(LEXPATH.read_text(encoding='utf-8'))['entries']
CURATED={}
def paradigm(pos,lemma,forms):
 for form in forms.split():CURATED[(form,pos)]=lemma
paradigm('NOUN','student','student studenti studentin studentit studentë studentët studentëve studentësh')
paradigm('NOUN','libër','libër libri librin librit libra librat librave librash')
paradigm('VERB','dua','dua duam doni duan doja doje donte donim donit donin desha deshe deshi deshëm deshët deshën dashur')
paradigm('VERB','jap','jap jep japim jepni japin jepja jepje jepte jepnim jepnit jepnin dhashë dha dhamë dhatë dhanë dhënë')
CONTROL={'dua','dëshiroj','filloj','vazhdoj','përpiqem','synoj','vendos','nis'}
REPORT={'them','tregoj','deklaroj','njoftoj','shpjegoj','pohoj','premtoj','shkruaj'}
TRANSITIVE_PURPOSE={'lexoj','kuptoj','shqyrtoj','analizoj','shpjegoj','vlerësoj','përshkruaj','studioj','kontrolloj','verifikoj'}
TRANSFER={'jap','dhuroj','dërgoj','dorëzoj','shpërndaj','caktoj'}
IMP_FORMS={
 'kisha':('1','Sing'),'kishe':('2','Sing'),'kishte':('3','Sing'),
 'kishim':('1','Plur'),'kishit':('2','Plur'),'kishin':('3','Plur'),
 'isha':('1','Sing'),'ishe':('2','Sing'),'ishte':('3','Sing'),
 'ishim':('1','Plur'),'ishit':('2','Plur'),'ishin':('3','Plur')}
TIME_FORMS={'nesërmen','pasnesërmen','hënën','martën','mërkurën','enjten','premten','shtunën','dielën'}
FIELDS=['ID','FORM','LEMMA','UPOS','XPOS','FEATS','HEAD','DEPREL','DEPS','MISC']
def feats(r):return dict(x.split('=',1) for x in r[5].split('|') if '=' in x)
def encode(d):return '|'.join(k+'='+v for k,v in sorted(d.items())) or '_'
def rules(rows, profile="full"):
 if profile=="raw":return [r.copy() for r in rows],[]
 if profile not in ("full","morph"):raise ValueError("Profil i panjohur")
 rows=[r.copy() for r in rows]; before=[r.copy() for r in rows]
 events=[]; words={int(r[0]):r for r in rows if r[0].isdigit()}
 def change(r,i,val,rule,reason):
  if profile=="morph" and rule.startswith(("S","P","N")):return
  if str(val)==r[i]:return
  events.append({'id':r[0],'form':r[1],'field':FIELDS[i],'before':r[i],'after':str(val),'rule':rule,'reason':reason,'status':'KORRIGJUAR'})
  r[i]=str(val)
 def setf(r,rule,reason,**vals):
  d=feats(r);d.update(vals);change(r,5,encode(d),rule,reason)
 def flag(r,rule,reason):
  events.append({'id':r[0],'form':r[1],'field':'','before':'','after':'','rule':rule,'reason':reason,'status':'PER_SHQYRTIM'})
 def dep(r,k):return r[6]==str(k)
 def mark(n,k,form):
  return n in words and words[n][1].casefold()==form and words[n][3] in ('PART','SCONJ') and dep(words[n],k) and words[n][7]=='mark'
 def children(k,rel=None):return [w for w in words.values() if dep(w,k) and (rel is None or w[7].split(':')[0]==rel)]
 def lower(k):return words.get(k,['',''])[1].casefold()
 def imp(r):return feats(r).get('Tense')=='Imp' or r[1].casefold() in IMP_FORMS
 def same_agreement(a,b):
  x,y=feats(a),feats(b)
  return all(x.get(t) and x.get(t)==y.get(t) for t in ('Person','Number'))
 def is_purpose(k):
  return mark(k-2,k,'për') and mark(k-1,k,'të') and feats(words[k]).get('VerbForm')=='Part'
 def is_future(k):
  return mark(k-2,k,'do') and mark(k-1,k,'të') and words[k-2][3]=='PART'
 def is_cond_po(k):return mark(k-2,k,'po') and mark(k-1,k,'të') and imp(words[k])
 def allows_nom_acc(r):
  f=feats(r)
  return r[3]=='NOUN' and f.get('Number')=='Plur' and f.get('Definite')=='Def' and r[1].casefold().endswith('t')
 # Conservative lemma layer. Ignore proper nouns and noninitial capitalized lexical words.
 for k,r in words.items():
  form=r[1].casefold(); key=(form,r[3])
  if k!=1 and r[1]!=form:continue
  if key in CURATED:
   change(r,2,CURATED[key],'L01','Paradigmë leksikore e dokumentuar manualisht')
  elif form+'\t'+r[3] in LEX:
   v=LEX[form+'\t'+r[3]]
   change(r,2,v['lemma'],'L02','Lemë e njëjtë për formën dhe UPOS në të paktën 3 raste train (pa test)')
 # Finite verbal features. Never treat a participle as a subjunctive.
 for k,r in words.items():
  if r[3]!='VERB':continue
  f=feats(r);form=r[1].casefold()
  if form=='dua' and f.get('VerbForm')!='Part' and (is_future(k) or not any(c[1].casefold()=='do' and c[7]=='mark' for c in children(k))):
   mood='Sub' if mark(k-1,k,'të') and not is_future(k) else 'Ind'
   tense='Fut' if is_future(k) else 'Pres'
   setf(r,'M01','Forma dua identifikon vetën e parë njëjës; koha sipas ndërtimit',Mood=mood,Tense=tense,Number='Sing',Person='1',Voice='Act')
  if is_purpose(k):
   h=words.get(int(r[6])) if r[6].isdigit() else None
   if h and r[7]=='advcl' and h[3] in ('VERB','AUX') and not children(k,'nsubj') and not children(k,'aux') and not children(k,'cop'):
    change(r,7,'advmod','S01R','Për të + pjesore rrethanore sipas konventës ALA; jo njësi kallëzuesore e shtjelluar')
   elif h and r[7] in ('advmod','advcl') and h[3]=='NOUN' and not children(int(h[0]),'cop') and not children(k,'nsubj'):
    # Only an unambiguous nominal head in an already linked construction.
    change(r,7,'acl','S07','Paskajore përcaktore e varur nga emri; jo rrethanor')
   continue
  if f.get('VerbForm')=='Part':continue
  markers=[c for c in children(k,'mark') if c[3]=='PART' and c[1].casefold()=='të' and int(c[0])<k]
  modal=[c for c in children(k,'aux') if c[3]=='AUX' and c[1].casefold()=='mund' and int(c[0])<k]
  if modal and any(int(m[0])<int(modal[0][0]) for m in markers) and any(int(m[0])>int(modal[0][0]) for m in markers) and f.get('Mood') in ('Ind','Sub') and f.get('Tense') in ('Pres','Fut'):
   setf(r,'M07','Ndërtim modal me dy shënjues të; folja e brendshme në lidhore',Mood='Sub',Tense='Pres')
   continue
  if is_future(k):
   if imp(r):
    # Only a clear conditional protasis attached to the same main verb.
    hyp=any(j<k and is_cond_po(j) and words[j][6]==str(k) and words[j][7] in ('advcl','dislocated') for j in words)
    head=words.get(int(r[6])) if r[6].isdigit() else None
    reported=head and r[7]=='ccomp' and head[2].casefold() in REPORT and feats(head).get('Tense') in ('Past','Imp')
    if hyp:setf(r,'M02','Apodozë hipotetike me protazë po të + e pakryer',Mood='Cnd',Tense='Pres')
    elif reported:setf(r,'M03R','E ardhmja e së shkuarës në ligjëratë të zhdrejtë; treguese e pakryer',Mood='Ind',Tense='Imp')
    else:flag(r,'Q01','Do të + e pakryer: dallimi kushtore/e ardhme e së shkuarës kërkon kontekst')
   elif feats(r).get('Tense') in ('Pres','Fut') and feats(r).get('Mood') in ('Ind','Sub'):
    setf(r,'M04','Do të + formë e tashme, me dy shenjues të varur nga folja',Mood='Ind',Tense='Fut')
  elif (mark(k-1,k,'të') or (k>2 and mark(k-2,k,'të') and words[k-1][3]=='PRON' and dep(words[k-1],k))) and not any(c[1].casefold() in ('do','për') and c[7]=='mark' for c in children(k)):
   if is_cond_po(k):
    extra={}
    if form in IMP_FORMS:
     extra={'Person':IMP_FORMS[form][0],'Number':IMP_FORMS[form][1]}
    setf(r,'M05','Protazë po të + formë e pakryer',Mood='Sub',Tense='Imp',**extra)
    if r[7]=='dislocated' and r[6].isdigit() and int(r[6]) in words and words[int(r[6])][3]=='VERB' and is_future(int(r[6])):
     change(r,7,'advcl','S02','Fjali kushtore, jo gjymtyrë e shkëputur')
   elif f.get('Mood') in ('Ind','Sub','Cnd') and f.get('Tense') in ('Pres','Imp'):
    setf(r,'M06','Të si PART/mark me folje të shtjelluar; jo do të dhe jo për të + pjesore',Mood='Sub')
  # Correct controlled complement only for first/second-person agreement.
  if r[7]=='ccomp' and mark(k-1,k,'të') and not is_future(k) and feats(r).get('Mood')=='Sub' and r[6].isdigit():
   head=words.get(int(r[6]))
   if head and head[2].casefold() in CONTROL and same_agreement(head,r) and feats(r).get('Person') in ('1','2') and not children(k,'nsubj'):
    change(r,7,'xcomp','S03','Plotësor me kontroll të subjektit, përputhje e vetës I/II dhe numrit')
 # Revisit the apodosis if the protasis has just been corrected in the same sentence.
 for k,r in words.items():
  if r[3]=='VERB' and is_future(k) and imp(r) and any(j<k and is_cond_po(j) and words[j][6]==str(k) and words[j][7]=='advcl' for j in words):
   setf(r,'M02','Apodozë hipotetike me protazë po të + e pakryer',Mood='Cnd',Tense='Pres')
 # Nominal object of a transitive nonfinite purpose clause (only syncretic definite plural).
 for k,r in words.items():
  if r[3]=='VERB' and is_purpose(k) and r[2].casefold() in TRANSITIVE_PURPOSE and r[7]=='advmod':
   subj=children(k,'nsubj')
   if len(subj)==1 and not children(k,'obj') and int(subj[0][0])>k and allows_nom_acc(subj[0]) and subj[0][7]=='nsubj':
    n=subj[0];setf(n,'S04','Emër i shquar shumës, kundrinor i pjesores kalimtare në ndërtim qëllimor',Case='Acc')
    change(n,7,'obj','S04','Kundrinor i pjesores; jo kryefjalë e asaj strukture qëllimore')
 # Transfer passive: an overt dative recipient, u marked passive, one plural object, no subject, agreement.
 for k,r in words.items():
  if r[3]!='VERB' or r[2].casefold() not in TRANSFER:continue
  u=[c for c in children(k) if c[1].casefold()=='u' and c[3]=='AUX' and c[7]=='aux:pass']
  if not u:continue
  rec=[c for c in children(k,'iobj') if feats(c).get('Case')=='Dat' and c[3]=='NOUN']
  obj=children(k,'obj')
  if rec and len(obj)==1 and not children(k,'nsubj') and allows_nom_acc(obj[0]) and int(obj[0][0])>k and feats(r).get('Number')=='Plur' and feats(obj[0]).get('Case')=='Acc':
   setf(r,'P01','Folje transferimi me u pësore, marrës dhanore dhe temë shumës',Voice='Pass')
   n=obj[0];setf(n,'P01','Tema e ndërtimit pësor, përputhje e numrit',Case='Nom')
   change(n,7,'nsubj:pass','P01','Tema është kryefjala e pësorit')
  elif feats(r).get('Voice')=='Act':flag(r,'Q02','U AUX/aux:pass me Voice=Act; verifiko ndërtimin e plotë')
 # Repair particularly implausible attachment of a coordinated verb to a noun,
 # when the immediately preceding clause has only one verb and that verb is the root.
 for k,r in words.items():
  if r[3]!='VERB' or r[7]!='conj' or not r[6].isdigit():continue
  h=words.get(int(r[6]));cc=[c for c in children(k,'cc') if c[3]=='CCONJ']
  earlier=[(j,w) for j,w in words.items() if j<k and w[3]=='VERB']
  if h and h[3]=='NOUN' and len(cc)==1 and len(earlier)==1 and earlier[0][1][7]=='root' and int(cc[0][0])>earlier[0][0] and int(cc[0][0])>int(h[0]):
   change(r,6,str(earlier[0][0]),'S05','Bashkërenditje foljore: folja e parë është rrënjë, jo emri vartës')
 # Temporal nominal expression, kept as original UPOS pending convention.
 for k,r in words.items():
  if r[7]=='xcomp' and r[3] in ('NOUN','ADJ') and lower(k) in TIME_FORMS and lower(k-1)=='të' and words.get(k-1,['','','',''])[3]=='DET' and dep(words[k-1],k):
   h=words.get(int(r[6])) if r[6].isdigit() else None
   if h and h[3]=='VERB':
    change(r,7,'obl','S06','Sintagmë emërore kohore me nyjën të; jo plotësor kallëzuesor')
    if r[3]=='ADJ':flag(r,'Q03','Mbiemër i emërzuar kohor: verifiko UPOS dhe lemën sipas konventës')
 # Limited lexical pattern së foluri after pushoj; preserve dependent structure.
 for k,r in words.items():
  h=words.get(int(r[6])) if r[6].isdigit() else None
  if r[1].casefold()=='foluri' and h and h[3]=='VERB' and h[2].casefold()=='pushoj' and r[7] in ('obj','xcomp','ccomp') and k>1 and lower(k-1)=='së' and dep(words[k-1],k) and words[k-1][3] in ('DET','PART'):
   change(words[k-1],3,'PART','N01','Shënjues i formës së pashtjelluar')
   change(words[k-1],5,'_','N01','Jo nyjë emërore')
   change(words[k-1],7,'mark','N01','Shënjues i formës së pashtjelluar')
   change(r,2,'flas','N01','Pjesore e foljes flas')
   change(r,3,'VERB','N01','Formë e pashtjelluar foljore')
   change(r,5,'VerbForm=Part','N01','Formë e pashtjelluar')
   change(r,7,'xcomp','N01','Plotësor i foljes pushoj')
   for c in children(k,'nmod'):
    if any(d[2].casefold()=='për' and d[3]=='ADP' for d in children(int(c[0]),'case')):
     change(c,7,'obl','N01','Grup parafjalor i foljes')
 # Do not re-root an ambiguous predication: label the outer subject only
 # when the verbal head/copula are already identified and agreement differentiates them.
 for k,r in words.items():
  if r[3]!='VERB' or r[7]!='root' or feats(r).get('Mood')!='Sub' or not any(c[1].casefold()=='të' and c[7]=='mark' for c in children(k)):continue
  cop=[c for c in children(k,'cop') if c[3]=='AUX' and c[2].casefold()=='jam']
  subj=[c for c in children(k,'nsubj') if c[7]=='nsubj' and c[3]=='NOUN' and c[2].casefold() in ('detyrë','qëllim')]
  if len(cop)==1 and len(subj)==1:
   sn=feats(subj[0]).get('Number');cn=feats(cop[0]).get('Number');vn=feats(r).get('Number')
   if sn and cn==sn and vn and vn!=sn and feats(subj[0]).get('Case')=='Nom':
    change(subj[0],7,'nsubj:outer','N02','Kryefjalë e jashtme; përputhet me kopulën, jo me foljen e brendshme')
   else:flag(subj[0],'Q04','Predikim me kopulë dhe lidhore; verifiko kryefjalën e jashtme')
 # Validate amended tree before returning; revert entire sentence on invalid structure.
 try:
  assert sorted(words)==list(range(1,len(words)+1))
  assert sum(r[6]=='0' and r[7]=='root' for r in words.values())==1
  assert sum(r[6]=='0' for r in words.values())==1 and sum(r[7]=='root' for r in words.values())==1
  for k in words:
   seen=set();j=k
   while j:
    assert j not in seen and j in words;seen.add(j);j=int(words[j][6])
 except (AssertionError,ValueError,KeyError):
  return before,[{'id':'','form':'','field':'','before':'','after':'','rule':'Q00','reason':'Pema pas korrigjimit rezultoi e pavlefshme; u ruajt modeli bazë','status':'PER_SHQYRTIM'}]
 return rows,events
