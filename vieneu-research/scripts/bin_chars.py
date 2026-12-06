import sys, collections
t = open(sys.argv[1], "rb").read().decode("utf-8", errors="ignore")
c = collections.Counter(ch for ch in t if ord(ch) > 127 and ch.isprintable() or 0x300 <= ord(ch) <= 0x36f)
print(len(c), "distinct non-ASCII chars in bin")
print(" ".join(f"{ch}:{n}" for ch, n in c.most_common(80)))
