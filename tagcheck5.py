"""Exercise first aggregation cutoff only. Never fabricate a parent."""
from live5 import e,read,save,paths
from tag_tree import TagTree
from itertools import combinations
import math,json,re
if __name__=='__main__':
    src=e.W/'20261215-230401/events.jsonl'
    keys=[x['key'] for x in map(json.loads,src.read_text().splitlines()) if x['kind']=='summary']
    groups=[]
    for x in map(json.loads,src.read_text().splitlines()):
        if x['kind']=='extract':groups.append([])
        if x['kind']=='summary':groups[-1].append(x['key'])
    tags={}
    for p,group in zip(paths,groups,strict=True):
        tags[p.stem]={}
        for key in group:
            item=read(e.W/'batch-cache'/(key+'.json'))
            for k,v in re.findall(r'^([A-Z_]+):[ \t]*(\S[^\n]*)$',item['reply'],re.M):
                tags[p.stem][k]=(tags[p.stem].get(k,'')+' '+v).strip()
        assert tags[p.stem]
    enc=e.encoder()
    texts=sorted(set(f'{k}: {v}' for d in tags.values() for k,v in d.items()))
    vectors=dict(zip(texts,enc.embed(texts,batch_size=8),strict=True))
    class StopBeforeParent(Exception):pass
    def stop(items):raise StopBeforeParent
    tree=TagTree(vectors.__getitem__,stop)
    try:tree.build(tags)
    except StopBeforeParent:pass
    pairs=tree.events[0]['pairs']
    assert len(pairs)==10
    out=dict(source=str(src),keys=keys,summary_fields=tags,pairs=pairs,cutoff=pairs[math.ceil(.2*len(pairs))-1][0],status='whole-doc only, stopped before first parent generation')
    dest=e.W/'p0'/('tagcheck-'+e.dt.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
    save(dest,out)
    print(dest,len(texts),pairs[:2])
