import sys
sys.path.insert(0, "/tmp/claude-1000/s/859897741077/scratchpad/seapkgs")
from sea_g2p import SEAPipeline
p = SEAPipeline(lang="vi")
for s in ["da gia ra", "sa xa", "che tre", "ca ka qua", "nga nghe"]:
    print(repr(s), "->", repr(p.run(s)))
