"""Lọc thông thấp bằng trung bình cộng (moving average), theo bài giảng W1_L5.

    x_hat[n] = 1/(2M+1) * sum_{m=-M..M} z[n-m]

Tự viết, không dùng np.convolve / scipy. Chạy: python lowpass_avg.py
"""
import os
import wave

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mp3enc import read_wav


def moving_average(z, M):
    """Trung bình 2M+1 mẫu quanh n; ngoài biên coi như 0. O(len(z)) nhờ tổng dồn."""
    N = 2 * M + 1
    total = np.concatenate([[0.0], np.cumsum(np.pad(z, M))])
    return (total[N:] - total[:-N]) / N


def moving_average_naive(z, M):
    """Viết đúng theo công thức, dễ đọc nhưng chậm: O(len(z) * (2M+1))."""
    out = np.zeros(len(z))
    for n in range(len(z)):
        for m in range(-M, M + 1):
            if 0 <= n - m < len(z):
                out[n] += z[n - m]
    return out / (2 * M + 1)


def response(f, M, fs):
    """|H(f)| = |sin(N*w/2) / (N*sin(w/2))|, w = 2*pi*f/fs, N = 2M+1."""
    N, w = 2 * M + 1, 2 * np.pi * np.maximum(f, 1e-9) / fs
    return np.abs(np.sin(N * w / 2) / (N * np.sin(w / 2)))


def snr(clean, y):
    return 10 * np.log10(np.sum(clean**2) / np.sum((y - clean) ** 2))


def main():
    fs = 16000
    t = np.arange(int(0.05 * fs)) / fs
    clean = np.sin(2 * np.pi * 100 * t)                          # x: biến thiên chậm
    z = clean + 0.4 * np.random.default_rng(0).standard_normal(len(t))  # cộng nhiễu

    assert np.allclose(moving_average(z, 5), moving_average_naive(z, 5))

    print("SNR trước lọc: %.1f dB" % snr(clean[100:-100], z[100:-100]))
    for M in (2, 5, 10, 40):
        y = moving_average(z, M)
        f = np.arange(1.0, fs / 2)
        cutoff = f[np.argmax(response(f, M, fs) < 2 ** -0.5)]
        print("M=%2d N=%2d cắt -3 dB ~ %4d Hz | SNR %.1f dB"
              % (M, 2 * M + 1, cutoff, snr(clean[100:-100], y[100:-100])))

    fig, ax = plt.subplots(3, 1, figsize=(11, 9), constrained_layout=True)
    ax[0].plot(t * 1000, z, color="#b9b8b2", lw=0.8, label="z = x + nhiễu")
    ax[0].plot(t * 1000, clean, color="#0b0b0b", lw=1, ls="--", label="x gốc")
    ax[0].plot(t * 1000, moving_average(z, 10), color="#2a78d6", lw=2, label="lọc, M=10")
    ax[0].set(title="Miền thời gian", xlabel="ms")
    ax[1].plot(t * 1000, clean, color="#0b0b0b", lw=1, ls="--", label="x gốc")
    ax[1].plot(t * 1000, moving_average(z, 40), color="#eb6834", lw=2, label="M=40: lọc quá tay")
    ax[1].set(title="Cửa sổ quá dài làm mất cả tín hiệu", xlabel="ms")
    f = np.linspace(0, fs / 2, 2000)
    for M, color in ((2, "#1baf7a"), (10, "#2a78d6"), (40, "#eb6834")):
        ax[2].plot(f, 20 * np.log10(response(f, M, fs) + 1e-6), color=color, lw=1.5, label="M=%d" % M)
    ax[2].set(title="Đáp ứng tần số |H(f)|", xlabel="Hz", ylabel="dB", ylim=(-60, 3))
    for a in ax:
        a.legend(loc="upper right")
    fig.savefig("../figures/lowpass_avg.png", dpi=110)

    make_samples()


def save_wav(path, x, rate):
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(np.round(np.clip(x, -1, 32767 / 32768) * 32768).astype("<i2").tobytes())


def make_samples(out="../audio/lowpass"):
    """File nghe thử + vài mẫu số để đối chiếu input/output."""
    os.makedirs(out, exist_ok=True)
    speech, rate = read_wav("../../W1_L4/audio/speech_clip.wav")
    clean = speech[0]
    noisy = clean + 0.02 * np.random.default_rng(0).standard_normal(len(clean))
    save_wav(out + "/1_clean.wav", clean, rate)
    save_wav(out + "/2_noisy.wav", noisy, rate)
    print("nhiễu vào: SNR %.1f dB" % snr(clean, noisy))
    for i, M in enumerate((1, 3, 10), start=3):
        y = moving_average(noisy, M)
        save_wav("%s/%d_noisy_M%d.wav" % (out, i, M), y, rate)
        print("M=%2d: SNR %.1f dB | chỉ lọc bản sạch: %.1f dB"
              % (M, snr(clean, y), snr(clean, moving_average(clean, M))))

    # cân bằng âm lượng: nhân một hệ số để RMS bằng bản sạch (không để vượt đỉnh)
    rms = lambda v: np.sqrt(np.mean(v**2))
    for i, M in enumerate((1, 3, 10), start=3):
        y = moving_average(noisy, M)
        g = min(rms(clean) / rms(y), 0.999 / np.abs(y).max())
        save_wav("%s/%d_noisy_M%d_balanced.wav" % (out, i, M), g * y, rate)
        print("M=%2d: mức %.1f dB so với bản sạch | gain %.2f (+%.1f dB) | sau cân bằng %.1f dB, SNR %.1f dB"
              % (M, 20 * np.log10(rms(y) / rms(clean)), g, 20 * np.log10(g),
                 20 * np.log10(rms(g * y) / rms(clean)), snr(clean, g * y)))

    z = np.array([3, 9, 6, 12, 9, 15, 12], dtype=float)
    for M in (1, 2):
        print("z =", z.astype(int).tolist(), "M=%d ->" % M, np.round(moving_average(z, M), 2).tolist())


if __name__ == "__main__":
    main()
