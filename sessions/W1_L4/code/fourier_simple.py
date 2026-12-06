"""Trái: miền thời gian x(t).  Phải: miền tần số |X(f)|."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
WAV = HERE.parent.parent / "W1_L3/figures/wav/AA.wav"   # phoneme AA (tổng hợp ở L3)

# ---- 3 tín hiệu ví dụ: (tên, x(t), fs, xlim thời gian (s), xlim tần số (Hz)) ----
fs = 1000
t = np.arange(fs) / fs
cos = lambda A, f: A * np.cos(2 * np.pi * f * t)
rows = [
    ("1 sóng: A=1, f=5Hz",               cos(1, 5),                    fs, 0.5, 100),
    ("2 sóng: A=1,f=5Hz + A=0.5,f=20Hz", cos(1, 5) + cos(0.5, 20),     fs, 0.5, 100),
    ("sóng vuông 5Hz",                   np.sign(np.sin(2*np.pi*5*t)), fs, 0.5, 100),
]

# ---- phoneme AA: lấy 40 ms ở giữa file ----
fs_w, w = wavfile.read(WAV)
w = w.astype(float)
w /= np.max(np.abs(w))
mid, n = len(w) // 2, int(0.04 * fs_w)
seg = w[mid - n // 2: mid + n // 2]
rows.append(("phoneme AA (40 ms)", seg, fs_w, 0.04, 5000))

fig, ax = plt.subplots(len(rows), 2, figsize=(11, 10))
for i, (name, x, fs_i, tmax, fmax) in enumerate(rows):
    N = len(x)
    X = np.fft.rfft(x)                     # Fourier thuận
    f = np.fft.rfftfreq(N, 1 / fs_i)       # trục tần số (Hz)
    mag = np.abs(X) * 2 / N                # *2/N để đỉnh = biên độ A

    ax[i, 0].plot(np.arange(N) / fs_i, x)
    ax[i, 0].set(title=name, xlabel="thời gian (s)", ylabel="x(t)", xlim=(0, tmax))
    ax[i, 1].plot(f, mag) if i == 3 else ax[i, 1].stem(f, mag, basefmt=" ")
    ax[i, 1].set(title="phổ |X(f)|", xlabel="tần số (Hz)", ylabel="biên độ", xlim=(0, fmax))

fig.tight_layout()
fig.savefig(HERE.parent / "figures/fourier_simple.png", dpi=120)
print("saved figures/fourier_simple.png")
