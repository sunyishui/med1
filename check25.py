"""Validate aggregates. Optional argument: clean checkout of the pinned upstream."""
import ast, json, subprocess, sys
from pathlib import Path
d = json.loads(Path(__file__).with_name("pilot25.json").read_bytes())
rows = d["documents"]
assert len(rows)==25 and sum(x["paragraphs"] for x in rows)==85
for n in [5,25]:
    print(n, {k:sum(x[k] for x in rows[:n]) for k in rows[0]})
    print("hits",sum(q[str(n)]==q["target"] for q in d["questions"]))
assert sum(x["refs"] for x in rows)==26227
assert sum(x["twohop"] for x in rows)==290142
assert d["live"]+d["cache"]==191
if len(sys.argv)>1:
    root=Path(sys.argv[1])
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args]).decode().strip()
    assert git("rev-parse","HEAD")==d["commit"]
    assert not git("status","--porcelain")
    ns={}
    for file,name in [("utils.py","find_index_of_largest"),("retrieve.py","seq_ret")]:
        fn,=[f for f in ast.parse((root/file).read_bytes()).body if isinstance(f,ast.FunctionDef) and f.name==name]
        exec(compile(ast.Module(body=[fn],type_ignores=[]),file,"exec"),ns)
    ns["sys_p"]=""
    class Replay:
        def query(self,*args):
            return [{"s.content":[str(i)],"s.gid":i} for i in order]
    for swap in [False,True]:
        order=list(range(1,26))
        if swap:
            order[2],order[19]=order[19],order[2]
        ratings=iter([d["q3_ratings"][i-1] for i in order])
        ns["call_llm"]=lambda *args:next(ratings)
        chosen=ns["seq_ret"](Replay(),[""])
        print("swapped",swap,"original candidate",chosen)
        assert chosen==(3 if swap else 20)
