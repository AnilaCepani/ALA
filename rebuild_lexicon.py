"""Reconstruct the frozen ALA v0.4 lexical resource locally from the authorised base train file."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, hashlib, json

ROOT=Path(__file__).resolve().parent
def digest(data):
    return hashlib.sha256(data).hexdigest()

def reconstruct(source):
    raw=source.read_bytes()
    manifest=json.loads((ROOT/'MANIFESTI_BURIMEVE.json').read_bytes())
    expected=manifest['training_manifest']['ndarjet']['ALA-train-baze.conllu']['sha256']
    if digest(raw)!=expected:
        raise ValueError('Wrong input. Supply the exact original training partition.')
    groups=defaultdict(Counter)
    for line in raw.decode('utf-8-sig').splitlines():
        w=line.split('\t')
        if w[0].isdigit() and w[3] in {'ADJ','ADV','VERB','NOUN'}:
            groups[w[1].casefold()+'\t'+w[3]][w[2]]+=1
    entries={}; variants=0
    for pair,lemmas in groups.items():
        normalized={s.casefold() for s in lemmas}
        n=sum(lemmas.values())
        if len(normalized)==1 and n>=3:
            entries[pair]={'lemma':normalized.pop(),'n':n}
            variants+=int(len(lemmas)>1)
    data={'source':'SALT-train.conllu, train only; no dev/test or benchmark used',
          'sha256':expected,'min_count':3,'entries':entries}
    encoded=json.dumps(data,ensure_ascii=False,indent=2).encode('utf8')
    profile=json.loads((ROOT/'PROFILI_DEV.json').read_bytes())
    if digest(encoded)!=profile['lexicon_sha256']:
        raise ValueError('Reconstruction differs from frozen profile. No output written.')
    return encoded,variants

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('base',type=Path)
    ap.add_argument('--check',action='store_true',help='Verify without writing')
    args=ap.parse_args()
    encoded,variants=reconstruct(args.base)
    target=ROOT/'RREGULLAT'/'lema_train.json'
    if target.exists() and target.read_bytes()!=encoded:
        raise ValueError('Different resource already exists. Refusing to overwrite.')
    if not args.check and not target.exists():
        target.parent.mkdir(exist_ok=True)
        with target.open('xb') as f:f.write(encoded)
    entries=json.loads(encoded)['entries']
    print(json.dumps(dict(sha256=digest(encoded),entries=len(entries),
        occurrences=sum(v['n'] for v in entries.values()),case_variants=variants,
        by_upos=Counter(k.split('\t')[1] for k in entries)),indent=2))
if __name__=='__main__':main()
