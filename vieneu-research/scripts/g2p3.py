import sys
sys.path.insert(0, "/tmp/claude-1000/s/859897741077/scratchpad/seapkgs")
from sea_g2p import SEAPipeline
p = SEAPipeline(lang="vi")
tests = [
 "Hôm nay, trời đẹp quá! Bạn có đi không? Có (chắc chắn): mình đi; nhé...",
 "Tôi dùng Python và machine learning để train model.",
 "Hello world, this is a test.",
 "Anh ấy nói: \"Tôi thích pizza\" - thật không?",
 "Em ăn cơm chưa?",
 "thanh điệu: ba bá bà bả bã bạ",
]
for s in tests:
    print(repr(s)); print("  ->", repr(p.run(s)))
