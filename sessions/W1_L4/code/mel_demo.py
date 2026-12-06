"""Spectrogram thường (257 bin tần số đều) vs mel-spectrogram (40 dải theo thang mel)."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import librosa
from dsp_utils import load_clip, save_wav, stft_power, mel_filterbank, to_db, FIG

fs, x = load_clip()
P = stft_power(x)                              # (frames, 257)  |X|^2
H = mel_filterbank(fs=fs, n_fft=512, n_mels=40)  # (40, 257)
M = P @ H.T                                    # (frames, 40)   mel = H @ |STFT|^2
print("spectrogram:", P.shape, "-> mel:", M.shape)

T = len(x) / fs
fig, ax = plt.subplots(2, 2, figsize=(13, 8), gridspec_kw=dict(height_ratios=[1.4, 1]))
ax[0, 0].imshow(to_db(P).T, origin="lower", aspect="auto", cmap="magma", vmin=-70, vmax=0, extent=[0, T, 0, fs / 2])
ax[0, 0].set(title=f"Spectrogram thường: {P.shape[1]} bin, chia đều theo Hz", xlabel="thời gian (s)", ylabel="Hz")
ax[0, 1].imshow(to_db(M).T, origin="lower", aspect="auto", cmap="magma", vmin=-70, vmax=0, extent=[0, T, 0, M.shape[1]])
ax[0, 1].set(title=f"Mel-spectrogram: {M.shape[1]} dải mel", xlabel="thời gian (s)", ylabel="chỉ số dải mel")
f = np.fft.rfftfreq(512, 1 / fs)
for m in range(H.shape[0]):
    ax[1, 0].plot(f, H[m], lw=.8)
ax[1, 0].set(title="40 filter tam giác: hẹp ở tần số thấp, rộng ở tần số cao", xlabel="Hz", ylabel="trọng số")
ax[1, 1].plot(f, 2595 * np.log10(1 + f / 700))
ax[1, 1].set(title="Thang mel: m = 2595·log10(1 + f/700)", xlabel="Hz", ylabel="mel")
fig.tight_layout()
fig.savefig(FIG / "spectrogram_vs_mel.png", dpi=120)
print("saved figures/spectrogram_vs_mel.png")

# ---- Audio từ mel: mel -> phổ tuyến tính (giả nghịch đảo) -> Griffin-Lim đoán lại pha ----
# Mel đã VỨT pha và gộp bin nên không khôi phục chính xác được; kết quả nghe "méo/robot".
P_hat = np.maximum(np.linalg.pinv(H) @ M.T, 0)           # (257, frames) công suất ước lượng
wave = librosa.griffinlim(np.sqrt(P_hat), n_iter=64, hop_length=160, win_length=400, n_fft=512)
save_wav("mel/1_original.wav", fs, x)
save_wav("mel/2_from_mel40.wav", fs, wave)
print("saved audio/mel/1_original.wav, audio/mel/2_from_mel40.wav")
