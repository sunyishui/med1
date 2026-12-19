import sys,contextlib,time,json,hashlib,os
from pathlib import Path
sys.path.insert(0,os.environ.get('MEDGRAPH_ADAPTERS',str(Path(__file__).resolve().parent.parent)))
import experiment as e,top,pilot,lab
from experiment import save,read,sha
root=e.W/'p0'
data=e.W/'candidate5'
paths=sorted((data/'texts').glob('*.txt'),key=lambda p:int(p.stem))
assert len(paths)==5
pilot.paths=paths
class Cache:
    stage='chunk'
    def create(self,**kw):
        req=dict(version='p0.1',stage=self.stage,model=lab.model,params=kw)
        key=hashlib.sha256(json.dumps(req,sort_keys=True).encode()).hexdigest()
        p=root/(key+'.json')
        hit=p.exists()
        if not hit:
            ans=transport.create(**kw)
            save(p,dict(request=req,response=ans,time=e.now(),source=str(run),call=transport.calls))
        with (run/'events.jsonl').open('a') as f:print(json.dumps([e.now(),self.stage,key,hit]),file=f)
        return read(p)['response']
client=Cache()
def factory(**kw):
    from langchain_community.chat_models import ChatOpenAI
    kw.update(model=lab.model)
    return ChatOpenAI(client=client,async_client=client,max_retries=0,**kw)
def split():
    chunk=top.chunker(factory)
    ns=chunk.__globals__
    get=ns['get_propositions']
    def trace(text,*args):
        ps=get(text,*args)
        assert ps
        paragraphs.append(dict(text=text,propositions=ps))
        return ps
    ns['get_propositions']=trace
    base=ns['AgenticChunker']
    class Record(base):
        def add_proposition(self,proposition):
            lengths={k:len(v['propositions']) for k,v in self.chunks.items()}
            super().add_proposition(proposition)
            k,=[k for k,v in self.chunks.items() if len(v['propositions'])>lengths.get(k,0)]
            order.append(k)
            save(run/(p.stem+'-partial.json'),[paragraphs,order,self.chunks])
    ns['AgenticChunker']=Record
    import random,uuid
    for p in paths:
        paragraphs=[];order=[]
        rng=random.Random(sha(p))
        ns['uuid']=type('Stable',(),dict(uuid4=lambda:uuid.UUID(int=rng.getrandbits(128))))
        with (run/(p.stem+'.txt')).open('w',encoding='utf8') as f,contextlib.redirect_stdout(f):
            chunks=chunk(p.read_text(encoding='utf8'))
        assert len(order)==sum(len(x['propositions']) for x in paragraphs)
        save(run/(p.stem+'.json'),dict(hash=sha(p),paragraphs=paragraphs,order=order,chunks=chunks,detail=read(run/(p.stem+'-partial.json'))[2]))
        print(p.stem,len(order),len(chunks),flush=True)
if __name__=='__main__':
    run=root/time.strftime('%Y%m%d-%H%M%S')
    run.mkdir(parents=True)
    e.home=run
    print(run,flush=True)
    with lab.paramiko.SSHClient() as c:
        if os.name=='nt' and Path(__file__).with_name('vault5.py').exists():
            import vault5
            lab.prompt=lambda label:vault5.required('ssh' if 'SSH' in label else 'api')
        lab.connect(c)
        transport=pilot.Transport(c,lab.prompt('API Key').strip())
        split()
        import paper5
        paper5.start(run,client,2,1)
        paper5.start(run,client,5,5)
