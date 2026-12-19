from live5 import e,top,paths,data,save,read,sha
import re,asyncio,contextlib,csv,subprocess
from pathlib import Path
from entity_retrieval import rank_entities,expand_neighbours
mapping={'DISEASE':'DISEASE OR SYNDROME','MEDICATION':'PHARMACOLOGIC SUBSTANCE'}
def parse(raw,clean):
    nodes={};rels=[];issues=[]
    for i,line in enumerate(raw.removesuffix('\n').strip().removesuffix('<|COMPLETE|>').split('##')):
        s=line.strip()
        if not s:continue
        if not (s.startswith('(') and s.endswith(')')):
            issues.append([i,'outer delimiters',s]);continue
        a=list(map(clean,s[1:-1].split('<|>')))
        if len(a)<4 or not all(a[:4]):
            issues.append([i,'required field',s]);continue
        kind,n,t,d=a[:4];n=n.upper();t=t.upper()
        if kind=='entity' and len(a)==4 and re.fullmatch('[A-Z0-9 _/-]{1,80}',t):
            if n in nodes:issues.append([i,'duplicate entity',s]);continue
            nodes[n]=dict(entity_name=n,entity_type=t,description=d)
        elif kind=='relationship' and len(a) in (4,5):
            rels.append(dict(src=n,tgt=t,description=d,strength=a[4] if len(a)==5 else ''))
        else:issues.append([i,'schema',s])
    return list(nodes.values()),rels,issues
def endpoints(nodes,rels,issues):
    ids={x['entity_name'] for x in nodes}
    ok=[]
    for r in rels:
        if {r['src'],r['tgt']}<=ids:ok.append(r)
        else:issues.append(['missing endpoint',r])
    return ok
def init(session,complete):
    db=e.Query(session)
    assert db.scalar('MATCH (n) RETURN count(n)')==0
    enc=e.encoder()
    def emb(s):return next(iter(enc.embed([s]))).tolist()
    g,u,*_=top.pipeline(top.blocked,complete,emb,top.blocked,top.blocked)
    for file in ['umls_graph.json','middle.json']:
        graph=read(e.S/file)
        texts=[f"{x['name']} | {x['type']} | {x.get('context','')}" for x in graph['nodes']]
        for n,v in zip(graph['nodes'],enc.embed(texts,batch_size=32),strict=True):n['embedding']=v.tolist()
        e.add_graph(db,graph)
    e.add_edges(db,'UMLS',read(e.W/'20261215-215834/direct.json'))
    e.log['middle_refs']=len(u['ref_link'](db,'UMLS','PrimeKG'))
    e.checkpoint()
    return db,g,u,emb
def build(db,g,u,gid,nodes,rels,condition=None):
    assert nodes
    vectors={}
    for n in nodes:
        x=n['entity_name'];d=n['description'];t=n['entity_type']
        vectors[x+': '+d]=f'{x} | {mapping.get(t,t)} | {d}'
    embed=g['get_embedding']
    g['get_embedding']=lambda text:embed(vectors[text])
    create=g['create_neo4j_nodes_and_relationships']
    create(db,nodes,[],gid)
    g['get_embedding']=embed
    assert db.scalar('MATCH(n {gid:$g}) SET n.key=n.id,n.original_type=head(labels(n)) RETURN count(n)',g=gid)==len(nodes)
    for old,new in mapping.items():
        db.query(f'MATCH(n:{old} {{gid:$g}}) REMOVE n:{old} SET n:\x60{new}\x60',dict(g=gid))
    count=len(u['ref_link'](db,'PrimeKG',gid))
    refs=db.query("""MATCH(a {gid:$g})-[:REFERENCE]->(b {gid:'PrimeKG'})
    RETURN a.id AS src,b.key AS mid,b.id AS name,b.type AS category,b.external_id AS origin,
    gds.similarity.cosine(a.embedding,b.embedding) AS score ORDER BY src,mid""",dict(g=gid))
    assert len(refs)==count and all(x['score']>.6 for x in refs)
    save(e.home/(gid+'-refs.json'),refs)
    if condition:rels=condition(nodes,refs)
    create(db,[],rels,gid)
    edges=db.query('MATCH(a {gid:$g})-[r]->(b {gid:$g}) RETURN a.id AS source,b.id AS target,r.description AS description ORDER BY source,target',dict(g=gid))
    assert sorted((r['src'],r['tgt'],r['description']) for r in rels)==sorted((r['source'],r['target'],r['description']) for r in edges)
    vs=db.query('MATCH(n {gid:$g}) RETURN n.id AS id,n.embedding AS embedding,n.description AS description,n.original_type AS category ORDER BY id',dict(g=gid))
    save(e.home/(gid+'-graph.json'),[vs,edges])
    return vs,edges,count
def local(q,emb,vs,edges):
    v=emb(q)
    ranked=rank_entities(v,vs,60)
    hood={s['id']:expand_neighbours([s['id']],edges,mode='hops',limit=16,directed=False) for s in ranked}
    return dict(query=q,vector=v,ranked=ranked,neighbours=hood)
def audit():
    assert subprocess.check_output(['git','-C',e.T,'rev-parse','HEAD']).decode().strip()==e.SHA
    assert not subprocess.check_output(['git','-C',e.T,'status','--porcelain'])
    files=[*paths,data/'questions.json',e.S/'middle.json',e.S/'umls_graph.json',e.W/'20261215-215834/direct.json',*Path(__file__).parent.glob('*.py'),e.O/'audit/extractions.json']
    e.log.update(inputs={str(p):sha(p) for p in files},mode='P0',Nu=60,ku=16)
    return ()
def replay(session):
    raw=read(e.O/'audit/extractions.json')
    async def cached(**kw):return reply
    db,g,u,emb=init(session,cached)
    e.log.update(mode='whole document cache only',docs={})
    for p in paths:
        k=p.stem;reply=raw[k]['raw']
        before=asyncio.run(g['extract_entities_with_description'](p.read_text(encoding='utf8')))
        nodes,rels,issues=parse(reply,g['clean_str'])
        valid=endpoints(nodes,rels,issues)
        save(e.home/(k+'.json'),dict(before=before,nodes=nodes,rels=rels,issues=issues))
        vs,edges,n=build(db,g,u,'p'+k,nodes,valid)
        save(e.home/(k+'-local.json'),local(read(data/'questions.json')[k],emb,vs,edges))
        e.log['docs'][k]=[len(before[0]),len(before[1]),len(nodes),len(rels),len(edges),n]
        e.checkpoint()
    save(e.home/'counts.json',e.counts(db))
    save(e.out/'queries.json',db.calls)
if __name__=='__main__':
    e.audit=audit;e.execute=replay;e.main()
