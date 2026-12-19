"""Paper supplements, separate from whole-document cache replay."""
import json,asyncio
from graph5 import e,init,build,local,audit,parse,endpoints,paths,data,read,save,sha
from tag_tree import TagTree
categories="Symptoms, Patient History, Body Functions, Medication, Anatomical Structure, Body Measurement, Laboratory Data, Problem, Procedure, Severity"
def start(run,client,documents,questions):
    def ask(stage,system,content):
        client.stage=stage
        ans=client.create(messages=[dict(role='system',content=system),dict(role='user',content=content)],temperature=0,max_tokens=4096)
        return ans['choices'][0]['message']['content']
    def tags(items):
        raw=ask('tags','Summarize only stated information as a JSON object with concise nonempty string values. Omit absent categories. Use these categories: '+categories,json.dumps(items,ensure_ascii=False))
        d=json.loads(raw[raw.index('{'):raw.rindex('}')+1])
        assert d and all(k in categories.split(', ') and isinstance(v,str) and v.strip() for k,v in d.items())
        return d
    def execute(session):
        async def complete(model,prompt,system_prompt):
            replies.append(ask('extract',system_prompt,prompt))
            return replies[-1]
        db,g,u,emb=init(session,complete)
        leaves={};graphs={}
        e.log.update(mode='live P0 with exact cache',split=str(run),graphs={},questions={})
        for p in paths[:documents]:
            doc=read(run/(p.stem+'.json'))
            assert doc['hash']==sha(p)
            for i,text in enumerate(doc['chunks']):
                gid='p'+p.stem+'c'+str(i)
                assert 0<len(text)<=3000,'official extraction would truncate'
                replies=[]
                initial=asyncio.run(g['extract_entities_with_description'](text))
                nodes,_,issues=parse(replies[-1],g['clean_str'])
                save(e.home/(gid+'-initial.json'),[text,initial,replies,issues])
                def condition(nodes,refs):
                    by={}
                    for x in refs:by.setdefault(x['src'],[]).append([x['mid'],x['name'],x['category']])
                    raw=ask('condition','Identify directed relationships among the listed entities in this chunk, using associated PrimeKG references as background only. Use exact entity names. Output only ("relationship"<|>source<|>target<|>description<|>strength) separated by ##. End with <|COMPLETE|>.',json.dumps(dict(text=text,entities=nodes,references=by)))
                    _,rels,errors=parse(raw,g['clean_str'])
                    valid=endpoints(nodes,rels,errors)
                    save(e.home/(gid+'-condition.json'),[raw,valid,errors])
                    if errors:raise ValueError('inspect conditional relations')
                    return valid
                vs,edges,n=build(db,g,u,gid,nodes,[],condition)
                graphs[gid]=(vs,edges)
                leaves[gid]=tags([nodes,edges])
                e.log['graphs'][gid]=[len(vs),len(edges),n]
                e.checkpoint()
        tree=TagTree(emb,tags).build(leaves)
        save(e.home/'tree.json',tree.export())
        save(e.home/'counts.json',e.counts(db))
        assert any(n.children for n in tree.nodes.values())
        for key,q in list(read(data/'questions.json').items())[:questions]:
            query=tags(q)
            route=tree.route(query)
            gid=route['graph_id']
            vs,edges=graphs[gid]
            selection=local(q,emb,vs,edges)
            ids={x['id'] for h in selection['neighbours'].values() for x in h['nodes']}
            payload=dict(question=q,entities=[(x['id'],x['description']) for x in vs if x['id'] in ids],relations=[x for x in edges if x['source'] in ids and x['target'] in ids])
            first=ask('answer','Answer the question using only the supplied graph. Indicate insufficient evidence.',json.dumps(payload))
            final,steps=tree.refine(q,first,route,lambda prompt:ask('refine','Use only the provided evidence.',prompt))
            assert [x['node_id'] for x in steps]==[x['node_id'] for x in route['path'][:-1]][::-1]
            save(e.home/(key+'-qa.json'),dict(query=query,route=route,selection=selection,payload=payload,initial=first,steps=steps,final=final))
            e.log['questions'][key]=[gid,len(steps)]
            e.checkpoint()
        save(e.out/'queries.json',db.calls)
        assert any(n for gid,n in e.log['questions'].values())
    e.audit=audit;e.execute=execute;e.main()
