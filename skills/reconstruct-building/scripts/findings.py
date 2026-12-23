"""Turn thousands of audit rows into a short repair list, grouped by the pair of objects involved.
  findings.py qa [rows]
Start with the largest group: one wrong dimension usually explains hundreds of rows. Each line gives
a sample position to open in the viewport. A group may be excused only after looking at that position."""
import sys,json,collections
from pathlib import Path
def report(folder,rows=25):
    d=Path(folder);a=json.loads((d/'audit.json').read_text());names=json.loads((d/'lookup.json').read_text())['objects'];f=a['findings'];print(a['scene'],a['sha256'][:12],{k:(v if isinstance(v,int) else len(v)) for k,v in f.items()})
    g=collections.defaultdict(list)
    for r in (d/'scan.risk').read_text().splitlines(): v=r.split();g[tuple(sorted((names[int(v[0])],names[int(v[3])])))].append(tuple(round(float(q),2) for q in v[11:14]))
    out=dict(near=sorted(((len(v),*k,v[0]) for k,v in g.items()),reverse=True));print('\nNear-coplanar pairs')
    for r in out['near'][:rows]: print(f'{r[0]:6d}  {r[1]}  |  {r[2]}  at {r[3]}')
    b=collections.Counter((r[0],r[2]) for r in f['unapproved']);out['blocked']=b.most_common();print('\nBlocked openings')
    for (o,n),c in out['blocked'][:rows]: print(f'{c:6d}  {o}  by  {n}')
    q=collections.defaultdict(list)
    for r in (d/'scan.gaps').read_text().splitlines():
        v=r.split()
        if len(v)>10: q[names[int(v[1])]].append((round(float(v[4])*1000,1),tuple(round(float(x),2) for x in v[8:11])))
    out['loose']=sorted(((len(v),k,max(v)) for k,v in q.items()),reverse=True);print('\nDetached parts, widest gap')
    for n,k,(mm,p) in out['loose'][:rows]: print(f'{n:6d}  {k}  {mm} mm at {p}')
    if f['failed_probes']: print('\nFailed probes');[print(json.dumps(p)) for p in f['failed_probes']]
    return out
if __name__=='__main__': report(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 25)
