"""Validate persisted evidence without model calls or reopening the database."""
import sys,json,hashlib
from pathlib import Path
def load(p):return json.loads(p.read_bytes())
def verify(result):
    r=load(result)
    assert r['exit']==r['shutdown']==0 and len(r['docs'])==5
    h=Path(r['home'])
    counts=load(h/'counts.json')
    summary=dict(start=r['start'],end=r['end'],upstream=r['commit'],mode=r['mode'],exit=r['exit'],shutdown=r['shutdown'],documents=r['docs'],middle_refs=r['middle_refs'],directions_checked=0)
    for k,row in r['docs'].items():
        a=load(h/(k+'.json'))
        vs,edges=load(h/('p'+k+'-graph.json'))
        refs=load(h/('p'+k+'-refs.json'))
        local=load(h/(k+'-local.json'))
        ids={n['id'] for n in vs}
        valid=sorted((x['src'],x['tgt'],x['description']) for x in a['rels'] if {x['src'],x['tgt']}<=ids)
        actual=sorted((x['source'],x['target'],x['description']) for x in edges)
        assert valid==actual
        assert row==[len(a['before'][0]),len(a['before'][1]),len(vs),len(a['rels']),len(edges),len(refs)]
        assert len(local['vector'])==384 and all(len(n['embedding'])==384 for n in vs)
        assert set(local['neighbours'])==ids and all(x['score']>.6 for x in refs)
        assert all((x['source'],x['target'],x['description']) in actual for hood in local['neighbours'].values() for x in hood['edges'])
        summary['directions_checked']+=len(edges)
    assert sum(x['total'] for x in counts['edges'] if x['predicate']=='REFERENCE')==r['middle_refs']+sum(v[-1] for v in r['docs'].values())
    print(json.dumps(summary,indent=2))
if __name__=='__main__':verify(Path(sys.argv[1]))
