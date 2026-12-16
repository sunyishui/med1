import json
from pathlib import Path

data = json.loads(Path(__file__).with_name("metrics.json").read_text())
rows = data["documents"]
totals = {key: sum(row[key] for row in rows) for key in rows[0]}
assert totals == dict(nodes=73, relations=28, raw_refs=0, refs=4702, twohop=49153)
print(totals)
s = data["seconds"]
for n, q in [(5, 5), (25, 5), (25, 25)]:
    seconds = (s["extract"] + s["summary"]) * n / 5
    seconds += s["rating"] * n * q / 25
    seconds += (s["answer1"] + s["answer2"]) * q / 5
    print(n, "papers", q, "questions", 3*n+n*q+2*q, "requests", round(seconds/60, 1), "API minutes")
