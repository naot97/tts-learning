import sys
sys.path.insert(0, "/tmp/claude-1000/s/859897741077/scratchpad/seapkgs")
from sea_g2p import SEAPipeline
p = SEAPipeline(lang="vi")
for s in ["ma má mả mã mạ mà", "Xin chào, hôm nay trời đẹp quá.", "Tôi học machine learning năm 2024.", "bán 3 con gà"]:
    out = p.run(s) if hasattr(p, "run") else p(s)
    print(repr(s), "->", repr(out))
