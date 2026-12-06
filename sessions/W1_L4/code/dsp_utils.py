"""Hàm dùng chung: đọc audio, STFT, mel filterbank."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "audio"
FIG = HERE.parent / "figures"


def load_clip(name="speech_clip.wav"):
    fs, x = wavfile.read(AUDIO / name)
    x = x.astype(float)
    return fs, x / np.max(np.abs(x))


def save_wav(name, fs, x):
    x = x / max(np.max(np.abs(x)), 1e-9) * 0.9          # chuẩn hoá để không bị clip
    p = AUDIO / name
    p.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(p, fs, (x * 32767).astype(np.int16))


def stft_power(x, n_fft=512, win_len=400, hop=160):
    """Cắt frame 25 ms (400 mẫu @16k), bước 10 ms, nhân Hann, FFT -> |X|^2. Trả về (frames, bins)."""
    win = np.hanning(win_len)
    n = 1 + (len(x) - win_len) // hop
    return np.array([np.abs(np.fft.rfft(x[m*hop: m*hop+win_len] * win, n_fft)) ** 2 for m in range(n)])


def hz2mel(f): return 2595 * np.log10(1 + f / 700)
def mel2hz(m): return 700 * (10 ** (m / 2595) - 1)


def mel_filterbank(fs=16000, n_fft=512, n_mels=40, fmin=0, fmax=None):
    """Ma trận H (n_mels x n_fft/2+1): mỗi hàng là 1 filter tam giác trên trục mel."""
    fmax = fmax or fs / 2
    hz_pts = mel2hz(np.linspace(hz2mel(fmin), hz2mel(fmax), n_mels + 2))
    bins = np.floor((n_fft + 1) * hz_pts / fs).astype(int)
    H = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        l, c, r = bins[m - 1], bins[m], bins[m + 1]
        for k in range(l, c): H[m - 1, k] = (k - l) / (c - l)
        for k in range(c, r): H[m - 1, k] = (r - k) / (r - c)
    return H


def to_db(p, floor_db=-80):
    db = 10 * np.log10(p + 1e-12)
    return np.maximum(db - db.max(), floor_db)          # đỉnh = 0 dB
