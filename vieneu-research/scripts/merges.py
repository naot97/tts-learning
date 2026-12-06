import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
mg = d["model"]["merges"]
print(len(mg))
print(" | ".join(m if isinstance(m,str) else " ".join(m) for m in mg))
