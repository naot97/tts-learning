"""MP3 encoder tự viết (MPEG-1 Layer III, CBR). Chỉ cần numpy.

    python mp3enc.py input.wav output.mp3 [bitrate_kbps]

PCM -> filterbank 32 subband -> MDCT -> mô hình masking -> lượng tử hoá -> Huffman -> frame.
Đơn giản hoá so với encoder thật: chỉ long block, stereo thường (không mid/side),
không bit reservoir, mô hình tâm lý âm học rút gọn.
"""
import sys
import wave

import numpy as np

from iso_tables import HUFF, WINDOW

BITRATES = [None, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
SAMPLERATES = [44100, 48000, 32000]
# Biên các dải hệ số tỉ lệ (scalefactor band) của long block
SFB = {
    44100: [0,4,8,12,16,20,24,30,36,44,52,62,74,90,110,134,162,196,238,288,342,418,576],
    48000: [0,4,8,12,16,20,24,30,36,42,50,60,72,88,106,128,156,190,230,276,330,384,576],
    32000: [0,4,8,12,16,20,24,30,36,44,54,66,82,102,126,156,194,240,296,364,448,550,576],
}
# scalefac_compress -> (slen1, slen2)
SLEN = [(0,0),(0,1),(0,2),(0,3),(3,0),(1,1),(1,2),(1,3),
        (2,1),(2,2),(2,3),(3,1),(3,2),(3,3),(4,2),(4,3)]
LINBITS = {t: 0 for t in (1,2,3,5,6,7,8,9,10,11,12,13,15)}
LINBITS.update(zip(range(16, 32), [1,2,3,4,6,8,10,13,4,5,6,7,8,9,11,13]))


# ---------- 1. Đọc WAV ----------
def read_wav(path):
    """Trả về (mảng [kênh, mẫu] trong [-1, 1], sample rate). Chỉ nhận PCM 16-bit."""
    with wave.open(path, "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() > 2:
            raise ValueError("cần WAV PCM 16-bit, mono hoặc stereo")
        rate, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return data.reshape(-1, ch).T / 32768.0, rate


def resample(x, src, dst, half=32):
    """Nội suy sinc có cửa sổ (MPEG-1 chỉ hỗ trợ 32 / 44.1 / 48 kHz)."""
    n = int(round(x.shape[1] * dst / src))
    t = np.arange(n) * src / dst
    base = np.floor(t).astype(int)
    cutoff = min(1.0, dst / src)
    pad = np.pad(x, ((0, 0), (half, half + 1)))
    out = np.zeros((x.shape[0], n))
    for k in range(-half + 1, half + 1):
        d = t - (base + k)
        h = cutoff * np.sinc(cutoff * d) * (0.5 + 0.5 * np.cos(np.pi * d / half))
        out += pad[:, base + k + half] * h
    return out


# ---------- 2. Biến đổi sang miền tần số ----------
_C = np.array(WINDOW)
_M = np.cos((2 * np.arange(32)[:, None] + 1) * (np.arange(64) - 16) * np.pi / 64)
_n, _k = np.arange(36), np.arange(18)[:, None]
_MDCT = np.cos(np.pi / 72 * (2 * _n + 19) * (2 * _k + 1)) * np.sin(np.pi / 36 * (_n + 0.5)) / 9
_c = np.array([-0.6, -0.535, -0.33, -0.185, -0.095, -0.041, -0.0142, -0.0037])
_CS, _CA = 1 / np.sqrt(1 + _c**2), _c / np.sqrt(1 + _c**2)


def filterbank(x):
    """Polyphase filterbank: cứ 32 mẫu vào cho ra 32 mẫu subband."""
    steps = len(x) // 32
    buf = np.zeros(512)
    out = np.empty((steps, 32))
    for s in range(steps):
        buf[32:] = buf[:-32].copy()
        buf[:32] = x[s * 32:(s + 1) * 32][::-1]     # mẫu mới nhất ở đầu
        y = (_C * buf).reshape(8, 64).sum(axis=0)
        out[s] = _M @ y
    out[1::2, 1::2] *= -1                           # đảo tần cho subband lẻ
    return out


def mdct_granules(sub):
    """Ghép 18 mẫu trước + 18 mẫu hiện tại của mỗi subband -> 18 hệ số; khử alias."""
    n = len(sub) // 18
    prev = np.zeros((18, 32))
    out = np.empty((n, 576))
    for g in range(n):
        cur = sub[g * 18:(g + 1) * 18]
        xr = (_MDCT @ np.vstack([prev, cur])).T.reshape(576)
        prev = cur
        for sb in range(1, 32):                     # nghịch đảo butterfly của decoder
            lo, hi = 18 * sb - 1 - np.arange(8), 18 * sb + np.arange(8)
            a, b = xr[lo].copy(), xr[hi].copy()
            xr[lo] = a * _CS + b * _CA
            xr[hi] = b * _CS - a * _CA
        out[g] = xr
    return out


# ---------- 3. Mô hình tâm lý âm học ----------
class Masking:
    """Ngưỡng nhiễu cho phép ở mỗi scalefactor band (năng lượng MDCT)."""

    def __init__(self, rate):
        self.edges = SFB[rate]
        freq = (np.arange(576) + 0.5) * rate / 1152
        centre = np.array([freq[a:b].mean() for a, b in zip(self.edges, self.edges[1:])])
        bark = 13 * np.arctan(0.00076 * centre) + 3.5 * np.arctan((centre / 7500) ** 2)
        dz = bark[:, None] - bark[None, :]          # [dải bị che, dải che]
        # che lan lên tần số cao (10 dB/Bark) rộng hơn xuống tần số thấp (27 dB/Bark)
        db = np.where(dz >= 0, -10 * dz, 27 * dz)
        self.spread = 10 ** ((db - 16) / 10)        # ngưỡng thấp hơn âm che ~16 dB
        # ngưỡng nghe tuyệt đối (Terhardt); coi sin biên độ tối đa ~ 96 dB SPL
        f = freq / 1000
        ath = 3.64 * f**-0.8 - 6.5 * np.exp(-0.6 * (f - 3.3) ** 2) + 1e-3 * f**4
        # chặn trần 30 dB (không biết người nghe mở to cỡ nào); mỗi dải lấy vạch nhạy nhất
        line = 10 ** ((np.minimum(ath, 30) - 96) / 10)
        self.ath = np.minimum.reduceat(line, self.edges[:-1]) * np.diff(self.edges)

    def __call__(self, xr, prev):
        energy = np.add.reduceat(xr**2, self.edges[:-1])
        frequency = self.spread @ energy
        # temporal (post-)masking: âm mạnh ở granule trước còn che một phần
        thr = np.maximum(frequency, 0.1 * prev)
        return energy, np.maximum(thr, self.ath), frequency


# ---------- 4. Lượng tử hoá + 5. Huffman ----------
class Bits:
    def __init__(self):
        self.value, self.n = 0, 0

    def put(self, v, n):
        self.value = (self.value << n) | int(v)
        self.n += n

    def bytes(self):
        pad = -self.n % 8
        return (self.value << pad).to_bytes((self.n + pad) // 8, "big")


_LEN = {t: np.array(HUFF[t][1]) for t in HUFF}


def best_table(pairs):
    """Chọn bảng Huffman tốn ít bit nhất cho một vùng. Trả về (bảng, số bit)."""
    if len(pairs) == 0 or pairs.max() == 0:
        return 0, 0
    top = pairs.max()
    x, y = np.minimum(pairs, 15).T
    signs = np.count_nonzero(pairs)
    escapes = np.count_nonzero(pairs >= 15)
    best = None
    for t, linbits in LINBITS.items():
        src = t if t < 16 else (16 if t < 24 else 24)
        size = int(round(len(HUFF[src][0]) ** 0.5))
        limit = size - 1 if linbits == 0 else 15 + (1 << linbits) - 1
        if top > limit:
            continue
        bits = _LEN[src][x * size + y].sum() + signs + linbits * escapes
        if best is None or bits < best[1]:
            best = (t, int(bits))
    return best


def layout(ix, edges):
    """Chia phổ: big_values (cặp) | count1 (bộ bốn giá trị 0/1) | đuôi toàn 0."""
    nz = np.nonzero(ix)[0]
    end = 0 if len(nz) == 0 else int(nz[-1]) + 1
    end += end % 2
    big = np.nonzero(ix > 1)[0]
    bv = 0 if len(big) == 0 else int(big[-1]) + 1
    bv += bv % 2
    bv += (end - bv) % 4            # phần count1 phải chia hết cho 4
    if end > 576:
        bv, end = 576, 576
    end = max(end, bv)
    n_sfb = sum(1 for e in edges[1:] if e < bv) + 1
    r0 = min(max(n_sfb // 3, 1), 16) - 1
    r1 = min(max(n_sfb // 3, 1), 8) - 1
    b1 = min(edges[r0 + 1], bv)
    b2 = min(edges[r0 + r1 + 2], bv)
    bits, tables = 0, []
    for a, b in ((0, b1), (b1, b2), (b2, bv)):
        t, n = best_table(ix[a:b].reshape(-1, 2))
        tables.append(t)
        bits += n
    quads = ix[bv:end].reshape(-1, 4)
    index = quads @ np.array([1, 2, 4, 8])      # v + 2w + 4x + 8y
    cost = [int(_LEN[t][index].sum()) for t in (32, 33)]
    sel = int(np.argmin(cost))
    bits += cost[sel] + int(quads.sum())
    return dict(bv=bv, end=end, r0=r0, r1=r1, b1=b1, b2=b2, tables=tables, sel=sel, bits=bits)


def write_spectrum(out, ix, neg, info):
    for a, b, t in zip((0, info["b1"], info["b2"]), (info["b1"], info["b2"], info["bv"]), info["tables"]):
        if t == 0:
            continue
        linbits = LINBITS[t]
        codes, lens = HUFF[t if t < 16 else (16 if t < 24 else 24)]
        size = int(round(len(codes) ** 0.5))
        for i in range(a, b, 2):
            x, y = int(ix[i]), int(ix[i + 1])
            k = min(x, 15) * size + min(y, 15)
            out.put(codes[k], lens[k])
            for v, j in ((x, i), (y, i + 1)):
                if linbits and v >= 15:
                    out.put(v - 15, linbits)
                if v:
                    out.put(neg[j], 1)
    codes, lens = HUFF[32 + info["sel"]]
    for i in range(info["bv"], info["end"], 4):
        k = int(ix[i] + 2 * ix[i + 1] + 4 * ix[i + 2] + 8 * ix[i + 3])
        out.put(codes[k], lens[k])
        for j in range(i, i + 4):
            if ix[j]:
                out.put(neg[j], 1)


def scalefactor_cost(sf):
    """(scalefac_compress, số bit) rẻ nhất chứa được các scalefactor."""
    need1, need2 = int(sf[:11].max()), int(sf[11:21].max())
    fits = [(11 * a + 10 * b, i) for i, (a, b) in enumerate(SLEN)
            if need1 < (1 << a) and need2 < (1 << b)]
    bits, i = min(fits)
    return i, bits


def quantize_granule(xr, model, energy, thr, budget):
    """Hai vòng lặp: trong = chỉnh global_gain cho vừa số bit,
    ngoài = khuếch đại (scalefactor) những dải có nhiễu vượt ngưỡng che."""
    edges = model.edges
    widths = np.diff(edges)
    mag = np.abs(xr)
    mag = np.where(np.repeat(energy < model.ath, widths), 0.0, mag)   # không nghe được -> bỏ
    sf = np.zeros(22, dtype=int)
    best = None
    for _ in range(24):
        amp = mag * np.repeat(2.0 ** (0.5 * sf), widths)

        def attempt(gain):
            ix = np.floor((amp * 2.0 ** (-(gain - 210) / 4)) ** 0.75 + 0.4054).astype(int)
            if ix.max() > 8191 + 15:
                return None
            info = layout(ix, edges)
            compress, sf_bits = scalefactor_cost(sf)
            info.update(gain=gain, ix=ix, compress=compress, total=info["bits"] + sf_bits)
            return info if info["total"] <= budget else None

        lo, hi, found = 0, 255, None
        while lo <= hi:                             # gain nhỏ nhất còn vừa budget
            mid = (lo + hi) // 2
            got = attempt(mid)
            if got:
                found, hi = got, mid - 1
            else:
                lo = mid + 1
        if found is None:
            break
        rec = found["ix"] ** (4 / 3) * 2.0 ** ((found["gain"] - 210) / 4)
        rec *= np.repeat(2.0 ** (-0.5 * sf), widths)
        noise = np.add.reduceat((np.abs(xr) - rec) ** 2, edges[:-1])
        over = noise > thr
        score = float(np.sum(np.log10(noise[over] / thr[over])))
        if best is None or score < best[0]:
            best = (score, found, sf.copy())
        cap = np.r_[np.full(11, 15), np.full(10, 7), 0]     # dải 21 không có scalefactor
        grow = over & (sf < cap) & (energy >= model.ath)
        if not grow.any():
            break
        sf[grow] += 1
    _, info, sf = best
    info["sf"] = sf
    return info


# ---------- 6. Đóng frame ----------
def encode(pcm, rate, kbps=128):
    """pcm: [kênh, mẫu] trong [-1, 1]; trả về bytes của file MP3."""
    if rate not in SAMPLERATES:
        pcm, rate = resample(pcm, rate, 44100), 44100
    if kbps not in BITRATES:
        raise ValueError("bitrate phải là một trong %s" % BITRATES[1:])
    nch = len(pcm)
    frames = (pcm.shape[1] + 1105 + 1151) // 1152       # 1105 = trễ của encoder + decoder
    pcm = np.pad(pcm, ((0, 0), (0, frames * 1152 - pcm.shape[1])))
    spec = [mdct_granules(filterbank(ch)) for ch in pcm]
    model = Masking(rate)
    prev = [np.zeros(22) for _ in range(nch)]
    side_len = 17 if nch == 1 else 32
    out, rest = bytearray(), 0
    for f in range(frames):
        rest += 144000 * kbps % rate
        padding, rest = (1, rest - rate) if rest >= rate else (0, rest)
        size = 144000 * kbps // rate + padding
        room = 8 * (size - 4 - side_len)
        used, coded = 0, []
        for gr in range(2):
            for ch in range(nch):
                xr = spec[ch][2 * f + gr]
                energy, thr, prev[ch] = model(xr, prev[ch])
                # chia đều số bit còn lại (part2_3_length tối đa 4095)
                budget = min((room - used) // (2 * nch - len(coded)), 4095)
                info = quantize_granule(xr, model, energy, thr, budget)
                info["neg"] = (xr < 0).astype(int)
                used += info["total"]
                coded.append(info)

        head = Bits()
        head.put(0xFFFB, 16)                # sync, MPEG-1, Layer III, không CRC
        head.put(BITRATES.index(kbps), 4)
        head.put(SAMPLERATES.index(rate), 2)
        head.put(padding, 1)
        head.put(0, 1)
        head.put(3 if nch == 1 else 0, 2)   # mono / stereo
        head.put(0, 6)
        side = Bits()
        side.put(0, 9)                      # main_data_begin: không dùng reservoir
        side.put(0, 5 if nch == 1 else 3)
        side.put(0, 4 * nch)                # scfsi
        for g in coded:
            side.put(g["total"], 12)
            side.put(g["bv"] // 2, 9)
            side.put(g["gain"], 8)
            side.put(g["compress"], 4)
            side.put(0, 1)                  # window_switching
            for t in g["tables"]:
                side.put(t, 5)
            side.put(g["r0"], 4)
            side.put(g["r1"], 3)
            side.put(0, 2)                  # preflag, scalefac_scale
            side.put(g["sel"], 1)
        main = Bits()
        for g in coded:
            slen1, slen2 = SLEN[g["compress"]]
            for b in range(21):
                main.put(g["sf"][b], slen1 if b < 11 else slen2)
            start = main.n
            write_spectrum(main, g["ix"], g["neg"], g)
            assert main.n - start == g["bits"]
        body = main.bytes()
        out += head.bytes() + side.bytes() + body + bytes(size - 4 - side_len - len(body))
    return bytes(out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    samples, sr = read_wav(sys.argv[1])
    data = encode(samples, sr, int(sys.argv[3]) if len(sys.argv) > 3 else 128)
    with open(sys.argv[2], "wb") as fh:
        fh.write(data)
    print("ghi %s: %d bytes" % (sys.argv[2], len(data)))
