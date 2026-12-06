import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
m = d["model"]
print("type:", m["type"], "| pre_tokenizer:", json.dumps(d.get("pre_tokenizer"))[:200])
print("normalizer:", json.dumps(d.get("normalizer"))[:200])
v = m["vocab"]
print("vocab size:", len(v), "| merges:", len(m.get("merges", [])))
items = sorted(v.items(), key=lambda kv: kv[1])
print("added_tokens:", len(d.get("added_tokens", [])))
for t in d.get("added_tokens", [])[:60]:
    print(t["id"], repr(t["content"]), "special" if t.get("special") else "")
print("---- vocab by id")
print(" ".join(f"{i}:{t}" for t, i in items))
