"""Vẽ từng bước của encoder trên một granule thật -> ../figures/pipeline.png (cần numpy, matplotlib)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

import mp3enc as m

BLUE, ORANGE, INK, MUTED = "#2a78d6", "#eb6834", "#0b0b0b", "#66655f"
KBPS = 128

x, rate = m.read_wav("../../W1_L4/audio/speech_clip.wav")
x, rate = m.resample(x, rate, 44100), 44100
sub = m.filterbank(np.pad(x[0], (0, 2304)))
spec = m.mdct_granules(sub)
g = int(np.argmax((spec[:x.shape[1] // 576] ** 2).sum(axis=1)))     # granule to nhất

model, prev = m.Masking(rate), np.zeros(22)
for i in range(g + 1):
    energy, thr, prev = model(spec[i], prev)
header_side = 4 + 17
frame_bytes = 144000 * KBPS // rate
budget = 8 * (frame_bytes - header_side) // 2
info = m.quantize_granule(spec[g], model, energy, thr, budget)
ix = info["ix"]
edges = np.array(model.edges)
freq = (np.arange(576) + 0.5) * rate / 1152 / 1000                  # kHz

plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c9c8c2", "text.color": INK,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})
fig = plt.figure(figsize=(13, 19), facecolor="#fcfcfb")
grid = fig.add_gridspec(7, 2, width_ratios=[1, 1.7], hspace=0.75, wspace=0.12,
                        left=0.03, right=0.97, top=0.945, bottom=0.03)
fig.suptitle("MP3 encoder: một granule (576 mẫu, ~13 ms) đi qua từng bước", fontsize=15)


def step(row, title, inp, work, out):
    text = fig.add_subplot(grid[row, 0])
    text.axis("off")
    text.text(0, 1.08, title, fontsize=13, fontweight="bold", va="top")
    for y, label, body in ((0.82, "INPUT", inp), (0.54, "LÀM GÌ", work), (0.18, "OUTPUT", out)):
        text.text(0, y, label, fontsize=9, color=BLUE, fontweight="bold", va="top")
        text.text(0.17, y, body, va="top", linespacing=1.4)
    if row < 6:
        text.text(0.5, -0.32, "↓", fontsize=22, color=MUTED, ha="center")
    ax = fig.add_subplot(grid[row, 1])
    ax.set_facecolor("#fcfcfb")
    return ax


ax = step(0, "0. Đọc WAV", "file WAV PCM 16-bit\n16 kHz, mono",
          "đưa về [-1, 1]\nresample lên 44,1 kHz", "mảng mẫu; cắt thành\ngranule 576 mẫu")
t = np.arange(x.shape[1]) / rate
ax.plot(t, x[0], color=BLUE, lw=0.6)
ax.axvspan(g * 576 / rate, (g + 1) * 576 / rate, color=ORANGE, alpha=0.6)
ax.set(title="Cả clip (vạch cam: granule đang xét)", xlabel="giây", ylabel="biên độ")

ax = step(1, "1. Filterbank", "576 mẫu theo thời gian",
          "cứ 32 mẫu vào: cửa sổ 512\n+ ma trận cosin", "bảng 32 dải × 18 mẫu")
db = 20 * np.log10(np.abs(sub[g * 18:(g + 1) * 18]).T + 1e-6)
im = ax.imshow(db, origin="lower", aspect="auto", cmap="Blues", vmin=db.max() - 60)
ax.set(title="Output: độ lớn từng dải theo thời gian (đậm = mạnh)", xlabel="mẫu trong dải (0–17)", ylabel="dải (0–31)")
fig.colorbar(im, ax=ax, label="dB", pad=0.01)

level = 20 * np.log10(np.abs(spec[g]) + 1e-7)
ax = step(2, "2. MDCT + khử alias", "32 dải × 18 mẫu\n(+ 18 mẫu của granule trước)",
          "chia mịn mỗi dải thành\n18 vạch; trộn biên các dải", "576 hệ số tần số xr\n(mỗi vạch ~38 Hz)")
ax.plot(freq, level, color=BLUE, lw=0.8)
ax.set(title="Output: phổ 576 hệ số", xlabel="kHz", ylabel="dB", ylim=(-120, level.max() + 8))


def bands(values):
    return 10 * np.log10(values / np.diff(edges) + 1e-14)           # trung bình mỗi vạch


ax = step(3, "3. Masking", "576 hệ số xr", "gom 22 band; tính mức\nnhiễu tai không nghe được",
          "22 ngưỡng")
kedge = edges * rate / 1152 / 1000
ax.stairs(bands(energy), kedge, color=BLUE, lw=2, label="năng lượng tín hiệu", baseline=None)
ax.stairs(bands(thr), kedge, color=ORANGE, lw=2, label="ngưỡng che (nhiễu dưới mức này: không nghe)", baseline=None)
ax.legend(frameon=False, fontsize=9)
ax.set(title="Output: ngưỡng so với tín hiệu", xlabel="kHz", ylabel="dB / vạch")

ax = step(4, "4. Lượng tử hoá (mất tin)", "576 hệ số xr + 22 ngưỡng",
          "chia cho bước lượng tử,\nlàm tròn; chỉnh gain và\nscalefactor cho vừa bit",
          "576 số nguyên ix\nglobal_gain = %d\n%d số bằng 0" % (info["gain"], (ix == 0).sum()))
ax.vlines(freq, 0, ix, color=BLUE, lw=1)
ax.set_yscale("symlog", linthresh=1)
ax.set(title="Output: số nguyên (thang log)", xlabel="kHz", ylabel="ix")

ax = step(5, "5. Huffman (không mất)", "576 số nguyên", "chia 3 phần; số hay gặp\nnhận mã ngắn",
          "%d bit cho phổ\n(+ %d bit scalefactor)" % (info["bits"], info["total"] - info["bits"]))
parts = [(0, info["bv"], "big_values\n(mã theo cặp)", 0.30), (info["bv"], info["end"], "count1\n(0/1, mã bộ 4)", 0.16),
         (info["end"], 576, "toàn 0\n(không ghi)", 0.05)]
ax.vlines(np.arange(576), 0, ix, color=BLUE, lw=1)
ax.set_yscale("symlog", linthresh=1)
top = max(ix.max(), 1) * 30
for a, b, name, alpha in parts:
    if b > a:
        ax.axvspan(a, b, color=MUTED, alpha=alpha, lw=0)
        ax.text((a + b) / 2, top / 1.3, "%s\n%d số" % (name, b - a), ha="center", va="top", fontsize=9)
ax.set(title="Cách chia 576 số trước khi mã hoá", xlabel="vạch tần số (0–575)", ylabel="ix", ylim=(0, top), xlim=(0, 576))

main_bytes = frame_bytes - header_side
ax = step(6, "6. Đóng frame", "bit của 2 granule\n+ thông số của chúng", "ghép header, side info,\nmain data",
          "1 frame %d hoặc %d byte\nnối các frame = file .mp3" % (frame_bytes, frame_bytes + 1))
ax.axis("off")
ax.set(xlim=(0, 100), ylim=(0, 10), title="Một frame mono %d kbps (không vẽ đúng tỉ lệ)" % KBPS)
left = 0
for name, width, color in (("header\n4 byte", 13, "#cde2fb"), ("side info\n17 byte", 19, "#9ec5f4"),
                           ("main data: granule 1", 34, "#e8e7e2"), ("main data: granule 2", 34, "#e8e7e2")):
    ax.add_patch(Rectangle((left, 3), width, 4, facecolor=color, edgecolor="#fcfcfb", lw=2))
    ax.text(left + width / 2, 5, name, ha="center", va="center", fontsize=10)
    left += width
ax.text(66, 1.8, "tổng main data %d byte, thừa thì đệm 0" % main_bytes, ha="center", color=MUTED)

fig.savefig("../figures/pipeline.png", dpi=110)
print("ok", g, info["gain"], info["bits"], info["total"], budget)
