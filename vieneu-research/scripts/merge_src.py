import json, sys, re
def b2u():
    bs = list(range(33,127))+list(range(161,173))+list(range(174,256))
    cs = bs[:]; n=0
    for b in range(256):
        if b not in bs: bs.append(b); cs.append(256+n); n+=1
    return dict(zip([chr(c) for c in cs], bs))
u2b = b2u()
def dec(s):
    try: return bytes(u2b[c] for c in s).decode("utf-8")
    except Exception: return None
A = json.load(open(sys.argv[1], encoding="utf-8"))["model"]
B = json.load(open(sys.argv[2], encoding="utf-8"))["model"]
ma = [m if isinstance(m,str) else " ".join(m) for m in A["merges"]]
mb = [m if isinstance(m,str) else " ".join(m) for m in B["merges"]]
print("update merges", len(ma), "| root merges", len(mb), "| same:", ma == mb)
print("only in update:", [m for m in ma if m not in mb][:10])
print("only in root:", [m for m in mb if m not in ma][:10])
# IPA chars = first-class merges without leading Ġ and whose result decodes to non-ASCII
chars = []
for m in ma:
    l, r = m.split(" ")
    t = l + r
    if not t.startswith("Ġ"):
        d = dec(t)
        chars.append((t, d))
print("non-space merges:", len(chars))
print("decoded chars:", " ".join(f"{d}" for t, d in chars))
bin_ = open(sys.argv[3], "rb").read()
txt = bin_.decode("utf-8", errors="ignore")
print("found in sea_g2p.bin:", " ".join(d for t, d in chars if d and d in txt))
print("not found:", " ".join(d for t, d in chars if d and d not in txt))
