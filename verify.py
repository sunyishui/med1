import json
from pathlib import Path

data = json.loads(Path(__file__).with_name("metrics.json").read_text())
rows = data["documents"]
totals = {key: sum(row[key] for row in rows) for key in rows[0]}
assert totals == dict(nodes=73, relations=28, raw_refs=0, refs=4702, twohop=49153)
print(totals)
