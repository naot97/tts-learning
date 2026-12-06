#!/usr/bin/env python3
"""Vẽ phổ Fourier (tần số) của các phoneme tiếng Anh — W1_L3.

Không cần dữ liệu: mỗi phoneme được TỔNG HỢP bằng mô hình nguồn–bộ lọc
(source-filter) với các giá trị formant xấp xỉ từ tài liệu (Peterson & Barney 1952,
Klatt 1980). Đây là mô phỏng để học, không phải ghi âm thật; formant của người thật
thay đổi theo giọng.  Nếu có file ghi âm thật, dùng --wav-dir để vẽ thay thế.

  source  : chuỗi xung thanh môn (hữu thanh) hoặc nhiễu trắng (vô thanh)
  filter  : các bộ cộng hưởng (formant) mô phỏng đường phát âm
  output  : FFT (Hann) + đường bao LPC để thấy rõ formant

Chạy:
  uv run --with numpy --with scipy --with matplotlib python phoneme_spectra.py
  ... phoneme_spectra.py --phonemes IY AA UW S SH --show
  ... phoneme_spectra.py --wav-dir ./my_recordings      # IY.wav, AA.wav, ...
"""
import argparse
from pathlib import Path

import numpy as np
from scipy.linalg import solve_toeplitz
from scipy.interpolate import PchipInterpolator
from scipy.signal import iirnotch, lfilter, resample_poly

FS = 16000

# --------------------------------------------------------------------------
# Bảng phoneme (ARPAbet).  F = [F1, F2, F3] (Hz).  Diphthong có F_end.
# --------------------------------------------------------------------------
V = "vowel"
PHONEMES = {
    # ---- vowels (nguyên âm đơn) ----
    "IY": dict(ipa="i",  cat=V, ex="beat",  F=[270, 2290, 3010]),
    "IH": dict(ipa="ɪ",  cat=V, ex="bit",   F=[390, 1990, 2550]),
    "EH": dict(ipa="ɛ",  cat=V, ex="bet",   F=[530, 1840, 2480]),
    "AE": dict(ipa="æ",  cat=V, ex="bat",   F=[660, 1720, 2410]),
    "AA": dict(ipa="ɑ",  cat=V, ex="bob",   F=[730, 1090, 2440]),
    "AO": dict(ipa="ɔ",  cat=V, ex="bought", F=[570, 840, 2410]),
    "UH": dict(ipa="ʊ",  cat=V, ex="book",  F=[440, 1020, 2240]),
    "UW": dict(ipa="u",  cat=V, ex="boot",  F=[300, 870, 2240]),
    "AH": dict(ipa="ʌ",  cat=V, ex="but",   F=[640, 1190, 2390]),
    "ER": dict(ipa="ɝ",  cat=V, ex="bird",  F=[490, 1350, 1690]),
    # ---- diphthongs (nguyên âm đôi): formant trượt từ F -> F_end ----
    "EY": dict(ipa="eɪ", cat="diphthong", ex="bay",  F=[530, 1840, 2480], F_end=[390, 1990, 2550]),
    "AY": dict(ipa="aɪ", cat="diphthong", ex="buy",  F=[730, 1090, 2440], F_end=[390, 1990, 2550]),
    "OY": dict(ipa="ɔɪ", cat="diphthong", ex="boy",  F=[570, 840, 2410],  F_end=[390, 1990, 2550]),
    "AW": dict(ipa="aʊ", cat="diphthong", ex="how",  F=[730, 1090, 2440], F_end=[440, 1020, 2240]),
    "OW": dict(ipa="oʊ", cat="diphthong", ex="vote", F=[570, 840, 2410],  F_end=[440, 1020, 2240]),
    # ---- semivowels (bán nguyên âm) ----
    "W":  dict(ipa="w", cat="semivowel", ex="we",  F=[300, 610, 2200]),
    "Y":  dict(ipa="j", cat="semivowel", ex="yes", F=[280, 2200, 2900]),
    "R":  dict(ipa="r", cat="semivowel", ex="red", F=[310, 1060, 1380]),
    "L":  dict(ipa="l", cat="semivowel", ex="let", F=[360, 1300, 2800]),
    # ---- nasals (âm mũi): formant thấp + điểm không (antiformant) ----
    "M":  dict(ipa="m", cat="nasal", ex="me",   F=[250, 1200, 2200], zero=1000),
    "N":  dict(ipa="n", cat="nasal", ex="no",   F=[250, 1700, 2500], zero=1600),
    "NG": dict(ipa="ŋ", cat="nasal", ex="sing", F=[250, 2000, 2700], zero=2300),
    # ---- fricatives (âm xát): nhiễu qua bộ cộng hưởng ----
    "F":  dict(ipa="f", cat="fricative", ex="fan",   noise=[(4500, 4000)], hp=0, voiced=False),
    "TH": dict(ipa="θ", cat="fricative", ex="thin",  noise=[(5000, 4000)], hp=0, voiced=False),
    "S":  dict(ipa="s", cat="fricative", ex="sit",   noise=[(5500, 900)], hp=2, voiced=False),
    "SH": dict(ipa="ʃ", cat="fricative", ex="ship",  noise=[(2700, 700), (4200, 1200)], hp=2, voiced=False),
    "V":  dict(ipa="v", cat="fricative", ex="van",   noise=[(4500, 4000)], hp=0, voiced=True),
    "DH": dict(ipa="ð", cat="fricative", ex="this",  noise=[(5000, 4000)], hp=0, voiced=True),
    "Z":  dict(ipa="z", cat="fricative", ex="zoo",   noise=[(5500, 900)], hp=2, voiced=True),
    "ZH": dict(ipa="ʒ", cat="fricative", ex="vision", noise=[(2700, 700), (4200, 1200)], hp=2, voiced=True),
    "HH": dict(ipa="h", cat="fricative", ex="hat",   aspirate=[730, 1090, 2440]),
    # ---- stops (âm tắc): tiếng nổ (burst) ngắn ----
    "P":  dict(ipa="p", cat="stop", ex="pat", burst=(1200, 1500), voiced=False),
    "B":  dict(ipa="b", cat="stop", ex="bat", burst=(1200, 1500), voiced=True),
    "T":  dict(ipa="t", cat="stop", ex="tap", burst=(4000, 2500), voiced=False),
    "D":  dict(ipa="d", cat="stop", ex="dad", burst=(4000, 2500), voiced=True),
    "K":  dict(ipa="k", cat="stop", ex="cap", burst=(2200, 1200), voiced=False),
    "G":  dict(ipa="g", cat="stop", ex="gap", burst=(2200, 1200), voiced=True),
}
CATEGORIES = ["vowel", "diphthong", "semivowel", "nasal", "fricative", "stop"]
BW = [60, 90, 120]  # băng thông F1..F3 (Hz)


# --------------------------------------------------------------------------
# Tổng hợp
# --------------------------------------------------------------------------
def resonator(f, bw, fs=FS):
    """Bộ cộng hưởng bậc 2, độ lợi DC = 1.  Trả về (b, a)."""
    r = np.exp(-np.pi * bw / fs)
    a1, a2 = -2 * r * np.cos(2 * np.pi * f / fs), r * r
    return [1 + a1 + a2], [1, a1, a2]


def glottal_source(n, f0, fs=FS):
    """Chuỗi xung thanh môn, dốc -6 dB/oct."""
    x = np.zeros(n)
    x[:: int(fs / f0)] = 1.0
    x = lfilter([1], [1, -0.97], x)                  # dốc -6 dB/oct; cộng bức xạ ở môi -> phổ ra phẳng như hình bài giảng
    return x


def formant_filter(x, formants, bws=BW, fs=FS):
    """Mắc nối tiếp các bộ cộng hưởng (formant tĩnh)."""
    for f, bw in zip(formants, bws):
        x = lfilter(*resonator(f, bw, fs), x)
    return x


def formant_filter_glide(x, f_start, f_end, bws=BW, fs=FS, block=80):
    """Formant trượt tuyến tính f_start -> f_end (diphthong), giữ trạng thái bộ lọc."""
    f_start, f_end = np.asarray(f_start, float), np.asarray(f_end, float)
    n_blocks = int(np.ceil(len(x) / block))
    zis = [np.zeros(2) for _ in f_start]
    y = np.zeros(len(x))
    for b in range(n_blocks):
        sl = slice(b * block, (b + 1) * block)
        seg = x[sl]
        # đứng yên 20% đầu & cuối, trượt ở giữa -> phổ đầu/cuối rõ hai nguyên âm
        t = np.clip((b / max(n_blocks - 1, 1) - 0.2) / 0.6, 0, 1)
        for i, (fa, fb, bw) in enumerate(zip(f_start, f_end, bws)):
            seg, zis[i] = lfilter(*resonator(fa + t * (fb - fa), bw, fs), seg, zi=zis[i])
        y[sl] = seg
    return y


def radiate(x):
    """Bức xạ ở môi ≈ vi phân bậc nhất (+6 dB/oct)."""
    return lfilter([1, -0.97], [1], x)


def synthesize(key, dur=0.4, f0=100, fs=FS, seed=0):
    """Trả về (tín hiệu, [thời điểm phân tích (s)], độ dài cửa sổ (s))."""
    p, rng, n = PHONEMES[key], np.random.default_rng(seed), int(dur * fs)
    voice = glottal_source(n, f0, fs)
    noise = rng.standard_normal(n)
    mid, win = [dur / 2], 0.060

    if "F_end" in p:                                  # diphthong
        y = radiate(formant_filter_glide(voice, p["F"], p["F_end"], fs=fs))
        mid, win = [0.10 * dur, 0.90 * dur], 0.060
    elif p["cat"] in (V, "semivowel"):                # nguyên âm / bán nguyên âm
        y = radiate(formant_filter(voice, p["F"], fs=fs))
    elif p["cat"] == "nasal":                         # F1 thấp, miệng đóng + notch
        b, a = iirnotch(p["zero"], Q=p["zero"] / 300, fs=fs)
        y = radiate(lfilter(b, a, formant_filter(voice, p["F"], bws=[60, 150, 200], fs=fs)))
    elif "aspirate" in p:                             # /h/: nhiễu qua formant nguyên âm kế tiếp
        y = formant_filter(noise, p["aspirate"], bws=[150, 200, 250], fs=fs)
    elif p["cat"] == "fricative":                     # nhiễu qua bộ cộng hưởng rộng
        y = sum(lfilter(*resonator(f, bw, fs), noise) * (1 if i == 0 else 0.7)
                for i, (f, bw) in enumerate(p["noise"]))
        for _ in range(p["hp"]):                      # lọc thông cao: /s/, /ʃ/ ít năng lượng < 2 kHz
            y = radiate(y)
        if p["voiced"]:                               # "voice bar": hài âm thấp (< 500 Hz)
            y = y + 0.8 * lfilter(*resonator(250, 150, fs), voice) * y.std() / voice.std()
    else:                                             # stop: im lặng + burst ngắn
        y = np.zeros(n)
        c, bw = p["burst"]
        t0, nb = int(0.45 * dur * fs), int(0.015 * fs)          # burst 15 ms
        y[t0:t0 + nb] = radiate(lfilter(*resonator(c, bw, fs), noise[:nb]))
        if p["voiced"]:
            y[t0 - int(0.05 * fs):t0] += 0.05 * lfilter(*resonator(250, 150, fs), voice)[:int(0.05 * fs)]
        mid, win = [t0 / fs + 0.0075], 0.015                      # chỉ phân tích đúng đoạn burst
    return y / (np.abs(y).max() + 1e-12), mid, win


# --------------------------------------------------------------------------
# Phân tích: FFT + đường bao LPC
# --------------------------------------------------------------------------
def spectrum_db(x, fs, t_center, win, nfft=4096):
    """FFT cửa sổ Hann quanh t_center; trả (freqs, dB, đoạn đã cắt)."""
    n = int(win * fs)
    i0 = int(np.clip(t_center * fs - n // 2, 0, len(x) - n))
    seg = x[i0:i0 + n] * np.hanning(n)
    spec = np.abs(np.fft.rfft(seg, nfft))
    return np.fft.rfftfreq(nfft, 1 / fs), 20 * np.log10(spec + 1e-9), x[i0:i0 + n]


def lpc_envelope_db(seg, fs, nfft=4096, order=None):
    """Đường bao phổ bằng LPC (autocorrelation); cho thấy rõ đỉnh formant."""
    order = order or int(fs / 1000) + 2
    s = np.append(seg[0], seg[1:] - 0.97 * seg[:-1]) * np.hanning(len(seg))     # pre-emphasis
    r = np.correlate(s, s, "full")[len(s) - 1:len(s) + order]
    a = np.concatenate([[1], -solve_toeplitz(r[:order] + 1e-9 * r[0] * np.eye(order)[0], r[1:order + 1])])
    h = np.abs(np.fft.rfft(a, nfft))
    return 20 * np.log10(1 / (h + 1e-9))


def load_wav(path, fs=FS):
    from scipy.io import wavfile
    sr, x = wavfile.read(path)
    x = x.astype(float)
    x = x.mean(1) if x.ndim > 1 else x
    if sr != fs:
        x = resample_poly(x, fs, sr)
    return x / (np.abs(x).max() + 1e-12)


# --------------------------------------------------------------------------
# Vẽ
# --------------------------------------------------------------------------
HARMONIC = ("vowel", "diphthong", "semivowel", "nasal")   # có cấu trúc hài âm (hữu thanh)


def estimate_f0(x, fs=FS, lo=70, hi=300):
    """f0 ước lượng bằng tự tương quan (dùng cho ghi âm thật)."""
    x = x - x.mean()
    ac = np.correlate(x, x, "full")[len(x) - 1:]
    a, b = int(fs / hi), int(fs / lo)
    return fs / (a + np.argmax(ac[a:b]))


def harmonic_bars(f, mag, f0, fmax):
    """Biên độ tại các hài âm k*f0 (đỉnh lớn nhất quanh mỗi k*f0)."""
    fk = np.arange(1, int(fmax / f0) + 1) * f0
    amp = np.array([mag[np.abs(f - x) < f0 / 4].max() for x in fk])
    return fk, amp


def plot_phoneme(ax, key, y, times, win, f0, fs=FS, nominal=True):
    """Kiểu hình trong bài giảng: thanh dọc = hài âm (biên độ tuyến tính),
    đường chấm = đường bao phổ (LPC).  Âm vô thanh: phổ liên tục thay cho thanh."""
    p = PHONEMES[key]
    colors = ["#222222", "#d6541f"]
    harm = p["cat"] in HARMONIC
    fmax = 4000 if harm else fs / 2
    for k, t in enumerate(times):
        f, db, seg = spectrum_db(y, fs, t, win)
        mag = 10 ** (db / 20)
        env = 10 ** (lpc_envelope_db(seg, fs, order=12 if not harm else None) / 20)
        lab = ("đầu" if k == 0 else "cuối") if len(times) > 1 else None
        if harm:
            fk, amp = harmonic_bars(f, mag, f0, fmax)
            off = (k - (len(times) - 1) / 2) * 0.3 * f0 if len(times) > 1 else 0      # diphthong: 2 bộ thanh cạnh nhau
            ax.bar(fk + off, amp / amp.max(), width=0.25 * f0 if len(times) > 1 else 0.3 * f0,
                   color=colors[k], label=lab)
            xs = np.linspace(fk[0], fk[-1], 600)           # đường chấm nối đỉnh các hài âm = đường bao
            ax.plot(xs, PchipInterpolator(fk, amp / amp.max())(xs), color=colors[k] if k else "k", ls=":", lw=1.8)
        else:
            sel = f <= fmax
            smooth = np.convolve(mag, np.ones(41) / 41, "same")                 # làm trơn ~160 Hz: nhiễu có đỉnh ngẫu nhiên
            ref = smooth[f > 800].max()
            ax.fill_between(f[sel], 0, np.minimum(smooth[sel] / ref * 0.85, 1.12), color="#bbbbbb", lw=0)
            ax.plot(f, env / env[f > 800].max() * 0.85, color="k", ls=":", lw=1.8)
    if nominal and "F" in p:      # F1..F3 mục tiêu
        for i, fr in enumerate(p["F"]):
            ax.text(fr, 1.02, f"F{i+1}", fontsize=7, color="#888", ha="center")
    for fr, _ in p.get("noise", []) + ([p["burst"]] if "burst" in p else []):
        ax.axvline(fr, color="#888", ls="--", lw=0.8)          # tâm cộng hưởng của nhiễu
    ax.set(xlim=(0, fmax), ylim=(0, 1.12), yticks=[])
    ax.set_title(f"[{p['ipa']}] {key} as in \"{p['ex'].upper()}\"", fontsize=10)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    if len(times) > 1:
        ax.legend(fontsize=7, loc="upper right", frameon=False)


def plot_category(cat, keys, signals, out_dir, show):
    import matplotlib.pyplot as plt
    keys = [k for k in keys if PHONEMES[k]["cat"] == cat]
    if not keys:
        return
    cols = min(3, len(keys))
    rows = int(np.ceil(len(keys) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(4.6 * cols, 2.7 * rows), squeeze=False, sharex=True)
    for ax, k in zip(axes.flat, keys):
        y, times, win, nominal, f0 = signals[k]
        plot_phoneme(ax, k, y, times, win, f0, nominal=nominal)
    for ax in list(axes.flat)[len(keys):]:
        ax.axis("off")
    for ax in axes[-1]:
        ax.set_xlabel("Tần số (Hz)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Biên độ (tuyến tính)")
    fig.suptitle(f"Phổ Fourier — {cat}  (thanh = hài âm; vùng xám = phổ nhiễu; chấm = đường bao)", fontsize=11)
    fig.tight_layout()
    path = out_dir / f"spectra_{cat}.png"
    fig.savefig(path, dpi=130)
    print("wrote", path)
    if not show:
        plt.close(fig)


def plot_all(keys, signals, out_dir, show, cols=6):
    """Gộp tất cả phoneme vào MỘT hình lớn; mỗi nhóm bắt đầu ở một hàng mới."""
    import matplotlib.pyplot as plt
    groups = [(c, [k for k in keys if PHONEMES[k]["cat"] == c]) for c in CATEGORIES]
    groups = [(c, ks) for c, ks in groups if ks]
    rows = sum(int(np.ceil(len(ks) / cols)) for _, ks in groups)
    fig, axes = plt.subplots(rows, cols, figsize=(3.4 * cols, 2.3 * rows), squeeze=False)
    r = 0
    for cat, ks in groups:
        n_rows = int(np.ceil(len(ks) / cols))
        for i in range(n_rows * cols):
            ax = axes[r + i // cols, i % cols]
            if i >= len(ks):
                ax.axis("off")
                continue
            y, times, win, nominal, f0 = signals[ks[i]]
            plot_phoneme(ax, ks[i], y, times, win, f0, nominal=nominal)
            ax.tick_params(labelsize=7)
            ax.title.set_fontsize(9)
            if i % cols == 0:
                ax.set_ylabel(cat.upper(), fontsize=10, fontweight="bold")
        r += n_rows
    fig.suptitle("Phổ Fourier của các phoneme tiếng Anh  (thanh = hài âm, vùng xám = phổ nhiễu, chấm = đường bao;  "
                 "trục x: Hz, 0–4000 cho âm hữu thanh, 0–8000 cho âm xát/tắc)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    path = out_dir / "spectra_all.png"
    fig.savefig(path, dpi=110)
    print("wrote", path)
    if not show:
        plt.close(fig)


def plot_vowel_space(keys, out_dir):
    """Biểu đồ F1–F2 (vowel chart): F2 trục ngang đảo, F1 trục dọc đảo -> giống vị trí lưỡi."""
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 5))
    for k in keys:
        p = PHONEMES[k]
        if p["cat"] not in (V, "diphthong") or "F" not in p:
            continue
        f1, f2 = p["F"][:2]
        if "F_end" in p:
            e1, e2 = p["F_end"][:2]
            ax.annotate("", xy=(e2, e1), xytext=(f2, f1), arrowprops=dict(arrowstyle="->", color="#d6541f", lw=1.2))
        ax.plot(f2, f1, "o", color="#2a6fdb")
        ax.text(f2, f1, f" {p['ipa']}", fontsize=12, va="bottom")
    ax.invert_xaxis(); ax.invert_yaxis()
    ax.set(xlabel="F2 (Hz)  ← trước ... sau →", ylabel="F1 (Hz)  ↑ lưỡi cao ... thấp ↓",
           title="Vowel space (F1–F2); mũi tên = diphthong")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = out_dir / "vowel_space_f1_f2.png"
    fig.savefig(path, dpi=130)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phonemes", nargs="*", default=list(PHONEMES), help="ARPAbet, mặc định: tất cả")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "figures"))
    ap.add_argument("--f0", type=float, default=100, help="tần số cơ bản (Hz) của nguồn hữu thanh")
    ap.add_argument("--wav-dir", help="thư mục chứa <ARPABET>.wav (ghi âm thật) để dùng thay tổng hợp")
    ap.add_argument("--save-wav", action="store_true", help="lưu âm thanh tổng hợp để nghe")
    ap.add_argument("--show", action="store_true", help="hiện cửa sổ matplotlib")
    args = ap.parse_args()

    import matplotlib
    if not args.show:
        matplotlib.use("Agg")
    keys = [k.upper() for k in args.phonemes]
    bad = [k for k in keys if k not in PHONEMES]
    if bad:
        ap.error(f"phoneme không có trong bảng: {bad}. Hợp lệ: {list(PHONEMES)}")
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    signals = {}
    for k in keys:
        wav = Path(args.wav_dir) / f"{k}.wav" if args.wav_dir else None
        if wav and wav.exists():
            y = load_wav(wav)
            mid = len(y) // 2
            signals[k] = (y, [len(y) / FS / 2], 0.060, False, estimate_f0(y[mid - 400:mid + 400]))   # đoạn giữa
        else:
            y, times, win = synthesize(k, f0=args.f0)
            signals[k] = (y, times, win, True, args.f0)
            if args.save_wav:
                from scipy.io import wavfile
                (out / "wav").mkdir(exist_ok=True)
                wavfile.write(out / "wav" / f"{k}.wav", FS, (y * 0.8 * 32767).astype(np.int16))

    for cat in CATEGORIES:
        plot_category(cat, keys, signals, out, args.show)
    plot_all(keys, signals, out, args.show)
    plot_vowel_space(keys, out)
    if args.show:
        import matplotlib.pyplot as plt
        plt.show()


if __name__ == "__main__":
    main()
