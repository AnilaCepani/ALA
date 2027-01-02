"""ALA v0.3-base | local corpus exporters. One row per syntactic word."""
import csv,html,shutil,json
from pathlib import Path
import ala
from xml.etree import ElementTree as ET
FEATURES='Case Number Gender Person Tense Mood Voice VerbForm Definite PronType Degree Polarity'.split()
COLS='word tag lemma lempos udid head deprel headlemma headtag'.split()+[x.lower() for x in FEATURES]+'feats xpos surface span spaceafter'.split()
TSV=['docid','source','sentence']+COLS+['deps','misc']
POS=dict(NOUN='n',PROPN='p',VERB='v',AUX='x',ADJ='j',ADV='a',ADP='i',DET='d',PRON='r',NUM='m',CCONJ='c',SCONJ='s',PART='t',INTJ='u',SYM='y',PUNCT='z',X='q')
def escape(x):
    return html.escape(ala.clean(str(x)),quote=False).replace('\t',' ').replace('\n',' ').replace('\r',' ')
def verify_xml(conllu,xml):
    doc=ET.parse(xml).getroot()
    pairs=list(ala.blocks(conllu));sentences=doc.findall('p/s')
    if len(pairs)!=len(sentences):raise ValueError('Numri i fjalive në XML nuk përputhet.')
    for (_,rr),s in zip(pairs,sentences):
        forms=list(ala.surface(rr))
        if len(forms)!=len(s):raise ValueError('Numri i njësive në XML nuk përputhet.')
        for (g,parts),el in zip(forms,s):
            if el.text!=ala.clean(g[1]):raise ValueError('Forma në XML nuk përputhet.')
            if all(p[3]=='PUNCT' for p in parts):
                if el.tag!='c':raise ValueError('Pikësim i pavlefshëm.')
            else:
                for k,j in [('hw',2),('lemma',2),('pos',3),('class',3),('feats',5),('head',6),('deprel',7),('ud_id',0)]:
                    if el.tag!='w' or el.get(k)!='+'.join(ala.clean(p[j]) for p in parts):raise ValueError('XML '+k)
def export(con,folder,records,formats):
    from contextlib import ExitStack
    with ExitStack() as stack:
        vert=tsv=None
        if 'vert' in formats:
            v=folder/'Sketch_Engine';v.mkdir(exist_ok=True)
            vert=stack.enter_context((v/'ALA.vert').open('w',encoding='utf-8',newline=''))
            for fn in ['ALA_config.txt','ALA_wordsketch.wsg','Kolonat.tsv','Kerkime_CQL.txt']:
                shutil.copyfile(Path(__file__).parent/'SKETCH'/fn,v/fn)
        if 'tsv' in formats:
            tsv=csv.writer(stack.enter_context((folder/'ALA.tsv').open('w',encoding='utf-8-sig',newline='')),delimiter='\t',lineterminator='\n')
            tsv.writerow(TSV)
        if not vert and not tsv:return
        shutil.copyfile(Path(__file__).parent/'KORPUSET.txt',folder/'KORPUSET.txt')
        for rec in records:
            key=rec['id'];source=rec['meta']['source']
            if vert:vert.write('<doc id="'+html.escape(key,quote=True)+'" title="'+html.escape(ala.clean(rec['meta']['title']),quote=True).replace('\n',' ').replace('\r',' ').replace('\t',' ')+'">\n<p>\n')
            for j,(_,rr) in enumerate(ala.blocks(con/(key+'.conllu')),1):
                if vert:vert.write('<s>\n')
                words={r[0]:r for r in rr if r[0].isdigit()}
                N=0
                for g,parts in ala.surface(rr):
                    for idx,w in enumerate(parts):
                        N+=1
                        h=words.get(w[6]);features=dict(a.split('=',1) for a in w[5].split('|') if '=' in a)
                        gap='No' if idx<len(parts)-1 or 'SpaceAfter=No' in g[9].split('|') else 'Yes'
                        data=[w[1],w[3],w[2],w[2]+'-'+POS.get(w[3],'q'),w[0],w[6],w[7],h[2] if h else '_',h[3] if h else '_']
                        data += [features.get(k,'_') for k in FEATURES]+[w[5],w[4],g[1],g[0],gap]
                        if len(data)!=len(COLS) or N!=int(w[0]):raise ValueError('Rend i pavlefshëm i fjalëve.')
                        if tsv:tsv.writerow([key,source,j]+data+w[8:10])
                        if vert:
                            vert.write('\t'.join(map(escape,data))+'\n')
                            if gap=='No' and N<len(words):vert.write('<g/>\n')
                if N!=len(words):raise ValueError('Mungojnë fjalë në eksport.')
                if vert:vert.write('</s>\n')
            if vert:vert.write('</p>\n</doc>\n')
