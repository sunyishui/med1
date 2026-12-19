from graph5 import *
rows=list(csv.DictReader((e.O/'audit/hash_check.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
changed=[r['path'] for r in rows if not Path(r['path']).is_file() or sha(Path(r['path']))!=r['expected']]
print('manifest',len(rows),'changed',len(changed),changed[:3])
raw=read(e.O/'audit/extractions.json')
async def reply(**kw):return item['raw']
g,*_=top.pipeline(top.blocked,reply,top.blocked,top.blocked,top.blocked)
for p in paths:
    item=raw[p.stem]
    before=asyncio.run(g['extract_entities_with_description'](p.read_text(encoding='utf8')))
    nodes,rels,issues=parse(item['raw'],g['clean_str'])
    valid=endpoints(nodes,rels,issues)
    print(p.stem,len(before[0]),len(before[1]),len(nodes),len(rels),len(valid),[x[0] for x in issues])
    assert before[0]==item['baseline']['entities'] and before[1]==item['baseline']['relations']
assert not changed and len(rows)==260
