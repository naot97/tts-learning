"""Lọc nhiễu bằng convolution: x_noisy * h -> x_filtered.   (h = kernel FIR thông dải 90–4000 Hz)

Nhiễu thêm vào (đều NẰM NGOÀI dải tiếng nói thì filter mới tách được):
  - tiếng ù 50 Hz (như nhiễu điện)
  - nhiễu trắng tần số cao (> 5 kHz, như tiếng xì)
"""
import numpy as np
from scipy.signal import firwin, freqz
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dsp_utils import load_clip, save_wav, stft_power, to_db, FIG

rng = np.random.default_rng(0)
fs, clean = load_clip()
t = np.arange(len(clean)) / fs

# ---- 1. thêm nhiễu ----
hum = 0.15 * np.sin(2 * np.pi * 50 * t)
white = rng.standard_normal(len(clean))
hiss = 0.04 * np.convolve(white, firwin(101, 5000, pass_zero=False, fs=fs), mode="same")  # chỉ giữ > 5 kHz
noisy = clean + hum + hiss

# ---- 2. kernel FIR thông dải 90–4000 Hz, rồi LỌC = NHÂN CHẬP ----
h = firwin(1601, [90, 4000], pass_zero=False, fs=fs)      # 1601 hệ số (tap)
filtered = np.convolve(noisy, h, mode="same")            # y = x * h

def snr(ref, x):                                          # SNR (dB) so với bản sạch
    return 10 * np.log10(np.sum(ref**2) / np.sum((x - ref) ** 2))
print(f"SNR trước lọc: {snr(clean, noisy):.1f} dB;  sau lọc: {snr(clean, filtered):.1f} dB")

save_wav("convolution/1_clean.wav", fs, clean)
save_wav("convolution/2_noisy.wav", fs, noisy)
save_wav("convolution/3_denoised.wav", fs, filtered)

# ---- 3. hình ----
def avg_db(x):
    p = stft_power(x, n_fft=1024, win_len=1024).mean(0)
    return 10 * np.log10(p + 1e-12)
f = np.fft.rfftfreq(1024, 1 / fs)
w, Hf = freqz(h, worN=2048, fs=fs)

fig, ax = plt.subplots(2, 2, figsize=(13, 8))
ax[0, 0].plot(f, avg_db(noisy), label="có nhiễu", lw=.8)
ax[0, 0].plot(f, avg_db(filtered), label="sau lọc (convolution)", lw=.8)
ax[0, 0].plot(f, avg_db(clean), label="gốc sạch", lw=.8, alpha=.6)
ax[0, 0].set(title="Phổ trung bình (dB)", xlabel="Hz", ylabel="dB", xlim=(0, 8000)); ax[0, 0].legend(fontsize=8)
ax[0, 0].annotate("hum 50 Hz", (50, avg_db(noisy)[3]), xytext=(700, avg_db(noisy).max() - 5), arrowprops=dict(arrowstyle="->"), fontsize=8)
ax[0, 1].plot(w, 20 * np.log10(np.abs(Hf) + 1e-9))
ax[0, 1].set(title="Đáp ứng tần số |H(f)| của kernel h (1601 tap)", xlabel="Hz", ylabel="dB", ylim=(-90, 5), xlim=(0, 8000))
for a, x, name in [(ax[1, 0], noisy, "Spectrogram: có nhiễu"), (ax[1, 1], filtered, "Spectrogram: sau lọc")]:
    S = to_db(stft_power(x))
    a.imshow(S.T, origin="lower", aspect="auto", cmap="magma", vmin=-70, vmax=0, extent=[0, len(x) / fs, 0, fs / 2])
    a.set(title=name, xlabel="thời gian (s)", ylabel="Hz")
fig.tight_layout()
fig.savefig(FIG / "denoise_convolution.png", dpi=120)
print("saved figures/denoise_convolution.png, audio/convolution/*.wav")
