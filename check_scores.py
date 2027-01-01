"""Check released aggregate data using the standard library."""
from pathlib import Path
import csv
p=Path(__file__).resolve().parent/'results'
with (p/'document_scores.tsv').open() as f:
    data=list(csv.DictReader(f,delimiter='\t'))
keys=set()
for row in data:
    key=tuple(row[k] for k in ('scope','genre','model','metric'))
    if key in keys:
        raise ValueError(key)
    keys.add(key)
    c,g,s,a=[int(row[k]) for k in ['correct','reference','predicted','aligned']]
    pct=100*c/a if row['metric']=='Lemmas' else 200*c/(g+s)
    if abs(pct-float(row['score_pct']))>1e-6:
        raise ValueError(key)
    if row['genre']=='Overall':
        groups=[r for r in data if r['genre']!='Overall' and all(r[k]==row[k] for k in ['scope','model','metric'])]
        for k in ['correct','reference','predicted','aligned']:
            if len(groups)!=5 or sum(int(r[k]) for r in groups)!=int(row[k]):
                raise ValueError((key,k))
if len(keys)!=168:
    raise ValueError(len(keys))
print('168 scores and 28 sets of pooled counts verified.')
