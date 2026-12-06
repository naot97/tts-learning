"""STFT: cắt tiếng nói thành nhiều frame ngắn, mỗi frame làm 1 lần Fourier -> spectrogram."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
fs, x = wavfile.read(HERE.parent / "audio/speech_clip.wav")
x = x.astype(float) / np.max(np.abs(x))

frame_len = int(0.025 * fs)    # 25 ms = 400 mẫu
hop = int(0.010 * fs)          # bước 10 ms
win = np.hanning(frame_len)
n_frames = 1 + (len(x) - frame_len) // hop

# mỗi frame: cắt -> nhân cửa sổ -> FFT
S = np.array([np.abs(np.fft.rfft(x[m*hop : m*hop+frame_len] * win)) for m in range(n_frames)])
S_db = 20 * np.log10(S + 1e-8)
S_db -= S_db.max()                          # đỉnh cao nhất = 0 dB
f = np.fft.rfftfreq(frame_len, 1 / fs)
print(f"{n_frames} frame, mỗi frame {frame_len} mẫu -> {S.shape[1]} bin tần số (Δf={fs/frame_len:.0f} Hz)")

t = np.arange(len(x)) / fs
t_frames = np.arange(n_frames) * hop / fs
picks = [int(np.argmax(S.sum(1)))]          # frame mạnh nhất
picks += [int(n_frames * 0.15), int(n_frames * 0.55)]
colors = ["tab:red", "tab:green", "tab:orange"]

fig = plt.figure(figsize=(12, 8))
gs = fig.add_gridspec(3, 3, height_ratios=[1, 1.4, 1])
a0 = fig.add_subplot(gs[0, :]); a1 = fig.add_subplot(gs[1, :], sharex=a0)
a0.plot(t, x, lw=.6)
a0.set(title="Miền thời gian: tiếng nói", ylabel="x(t)")
a1.imshow(S_db.T, origin="lower", aspect="auto", vmin=-70, vmax=0, cmap="magma",
          extent=[0, t_frames[-1] + frame_len / fs, 0, fs / 2])
a1.set(title="Spectrogram = mỗi cột là Fourier của 1 frame 25 ms", xlabel="thời gian (s)",
       ylabel="tần số (Hz)", ylim=(0, 5000))
for m, c in zip(picks, colors):
    for a in (a0, a1):
        a.axvspan(m*hop/fs, m*hop/fs + frame_len/fs, color=c, alpha=.35)
for j, (m, c) in enumerate(zip(picks, colors)):
    a = fig.add_subplot(gs[2, j])
    a.plot(f, S_db[m], color=c, lw=.8)
    a.set(title=f"phổ của frame tại {m*hop/fs:.2f}s", xlabel="Hz", ylim=(-80, 0), xlim=(0, 5000))
    if j == 0: a.set_ylabel("dB")
fig.tight_layout()
fig.savefig(HERE.parent / "figures/stft_speech.png", dpi=120)
print("saved figures/stft_speech.png")
