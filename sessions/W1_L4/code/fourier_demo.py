#!/usr/bin/env python3
"""Fourier transform thuận / ngược + hình minh họa — W1_L4.

Gồm:
  1. dft()  / idft()  : tự cài từ công thức (O(N^2)), đối chiếu với np.fft
  2. Demo 1: tín hiệu tổng hợp x(t) = sum A_i cos(2π f_i t + φ_i)
             -> phổ biên độ |X|, phổ pha ∠X -> IDFT khôi phục lại x(t)
  3. Demo 2: khôi phục dần bằng K thành phần mạnh nhất (cộng chồng các điểm quay)
  4. Demo 3: xung chữ nhật -> sinc  (hẹp trong thời gian <-> rộng trong tần số)
  5. Demo 4: một đoạn phoneme thật (--wav) -> thấy harmonic F0 và formant

Chạy:
  uv run --with numpy --with scipy --with matplotlib python fourier_demo.py
  ... fourier_demo.py --wav ../../W1_L3/figures/wav/AA.wav
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG = Path(__file__).resolve().parent.parent / "figures"


# --------------------------------------------------------------------------
# DFT / IDFT tự cài từ công thức
#   X[k] = sum_n x[n] e^{-j2πkn/N}        x[n] = (1/N) sum_k X[k] e^{+j2πkn/N}
# --------------------------------------------------------------------------
def dft(x):
    N = len(x)
    n = np.arange(N)
    k = n.reshape(-1, 1)
    W = np.exp(-2j * np.pi * k * n / N)      # ma trận N x N: hàng k = điểm quay tần số k
    return W @ x


def idft(X):
    N = len(X)
    k = np.arange(N)
    n = k.reshape(-1, 1)
    W = np.exp(+2j * np.pi * n * k / N)
    return (W @ X) / N


def freqs(N, fs):
    return np.arange(N) * fs / N             # f_k = k fs / N


def savefig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    p = FIG / name
    fig.savefig(p, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("saved", p)


# --------------------------------------------------------------------------
# Demo 1: thuận + ngược
# --------------------------------------------------------------------------
def demo_roundtrip():
    fs, N = 1000, 1000                        # 1 giây -> Δf = 1 Hz, mỗi bin = 1 Hz
    t = np.arange(N) / fs
    comps = [(1.0, 5, 0.0), (0.6, 20, np.pi / 3), (0.3, 50, -np.pi / 2)]   # (A, f, φ)
    x = sum(A * np.cos(2 * np.pi * f * t + p) for A, f, p in comps)

    X = dft(x)
    print("max |dft - np.fft.fft| =", np.max(np.abs(X - np.fft.fft(x))))
    xr = idft(X).real
    print("max |x - idft(dft(x))| =", np.max(np.abs(x - xr)))

    f = freqs(N, fs)
    half = N // 2
    mag = np.abs(X) / N * 2                   # *2/N: đọc ra đúng biên độ A của sóng cos
    ph = np.angle(X)
    ph_masked = np.where(mag > 1e-6, ph, np.nan)   # pha chỉ có nghĩa khi biên độ > 0

    fig, ax = plt.subplots(2, 3, figsize=(15, 7))
    ax[0, 0].plot(t, x, lw=1)
    ax[0, 0].set(title="x(t): tổng 3 sóng cos", xlabel="t (s)", ylabel="biên độ")
    for A, fr, p in comps:
        ax[0, 0].plot(t, A * np.cos(2 * np.pi * fr * t + p), lw=.6, alpha=.5,
                      label=f"A={A}, f={fr}Hz, φ={p:.2f}")
    ax[0, 0].legend(fontsize=7, loc="upper right"); ax[0, 0].set_xlim(0, .3)

    ax[0, 1].stem(f[:80], mag[:80], basefmt=" ")
    ax[0, 1].set(title="Phổ biên độ |X[k]|·2/N  (đỉnh = A)", xlabel="f (Hz)", ylabel="|X|")
    for A, fr, p in comps:
        ax[0, 1].annotate(f"A={A}", (fr, A), textcoords="offset points", xytext=(4, 4), fontsize=8)

    ax[0, 2].stem(f[:80], ph_masked[:80], basefmt=" ")
    ax[0, 2].set(title="Phổ pha ∠X[k] (chỉ tại đỉnh) = φ", xlabel="f (Hz)", ylabel="rad")
    for A, fr, p in comps:
        ax[0, 2].annotate(f"φ={p:.2f}", (fr, p), textcoords="offset points", xytext=(4, 4), fontsize=8)

    ax[1, 0].plot(f[:half], np.abs(X)[:half] / N * 2, lw=.8, label="nửa +f")
    ax[1, 0].plot(f[half:] - fs, np.abs(X)[half:] / N * 2, lw=.8, label="nửa −f")
    ax[1, 0].set(title="Phổ hai phía: đối xứng ±f (tín hiệu thực)", xlabel="f (Hz)")
    ax[1, 0].set_xlim(-80, 80); ax[1, 0].legend()

    ax[1, 1].plot(t, x, lw=2, alpha=.5, label="x(t) gốc")
    ax[1, 1].plot(t, xr, "--", lw=1, label="IDFT(DFT(x))")
    ax[1, 1].set(title="Biến đổi ngược khôi phục tín hiệu", xlabel="t (s)")
    ax[1, 1].set_xlim(0, .3); ax[1, 1].legend()

    ax[1, 2].semilogy(t, np.abs(x - xr) + 1e-18, lw=.8)
    ax[1, 2].set(title="Sai số |x − x̂| (~1e-13 = sai số làm tròn)", xlabel="t (s)")
    fig.suptitle("Fourier thuận (time→freq) và ngược (freq→time)")
    fig.tight_layout()
    savefig(fig, "fft_roundtrip.png")


# --------------------------------------------------------------------------
# Demo 2: khôi phục dần bằng K thành phần (cộng chồng các điểm quay)
# --------------------------------------------------------------------------
def demo_partial_reconstruction():
    N, fs = 1000, 1000
    t = np.arange(N) / fs
    x = np.where((t % 0.2) < 0.1, 1.0, -1.0)  # sóng vuông 5 Hz: nhiều harmonic lẻ
    X = np.fft.fft(x)
    order = np.argsort(-np.abs(X))            # xếp thành phần từ mạnh -> yếu
    fig, ax = plt.subplots(2, 3, figsize=(15, 7), sharex=True, sharey=True)
    for a, K in zip(ax.ravel(), [2, 6, 10, 20, 50, 200]):
        Xk = np.zeros_like(X)
        Xk[order[:K]] = X[order[:K]]          # chỉ giữ K bin mạnh nhất
        xk = np.fft.ifft(Xk).real
        a.plot(t, x, lw=1, alpha=.4, label="x(t)")
        a.plot(t, xk, lw=1.2, label=f"K={K} bin")
        a.set_title(f"giữ {K} thành phần ({K // 2} sóng cos)"); a.set_xlim(0, .4); a.legend(fontsize=8)
    fig.suptitle("Càng cộng nhiều điểm quay → càng giống tín hiệu gốc (sóng vuông 5 Hz)")
    fig.tight_layout()
    savefig(fig, "fft_partial_reconstruction.png")


# --------------------------------------------------------------------------
# Demo 3: xung chữ nhật -> sinc
# --------------------------------------------------------------------------
def demo_rect_sinc():
    fs, N, A = 1000, 8000, 1.0
    t = (np.arange(N) - N // 2) / fs
    f = np.fft.fftshift(np.fft.fftfreq(N, 1 / fs))
    fig, ax = plt.subplots(2, 3, figsize=(15, 6))
    for j, T in enumerate([0.02, 0.05, 0.2]):
        x = np.where(np.abs(t) < T / 2, A, 0.0)
        X = np.fft.fftshift(np.fft.fft(np.fft.ifftshift(x))) / fs   # ≈ tích phân liên tục
        ax[0, j].plot(t, x); ax[0, j].set(title=f"xung A={A}, T={T}s", xlabel="t (s)")
        ax[0, j].set_xlim(-.25, .25)
        ax[1, j].plot(f, X.real, label="DFT (chuẩn hoá /fs)")
        ax[1, j].plot(f, A * T * np.sinc(f * T), "--", label="A·T·sinc(fT)")
        ax[1, j].set(title=f"X(0)=A·T={A * T:.3f};  cắt 0 tại ±1/T={1 / T:.0f}Hz", xlabel="f (Hz)")
        ax[1, j].set_xlim(-150, 150); ax[1, j].legend(fontsize=8)
    fig.suptitle("Xung càng hẹp trong thời gian → phổ càng rộng")
    fig.tight_layout()
    savefig(fig, "fft_rect_sinc.png")


# --------------------------------------------------------------------------
# Demo 4: đoạn phoneme thật
# --------------------------------------------------------------------------
def demo_wav(path):
    from scipy.io import wavfile
    fs, x = wavfile.read(path)
    x = x.astype(float)
    if x.ndim > 1:
        x = x.mean(1)
    x /= np.max(np.abs(x)) + 1e-12
    mid = len(x) // 2
    N = int(0.04 * fs)                        # cửa sổ 40 ms
    seg = x[mid - N // 2: mid + N // 2] * np.hanning(N)
    nfft = 8192
    X = np.fft.rfft(seg, nfft)
    f = np.fft.rfftfreq(nfft, 1 / fs)
    db = 20 * np.log10(np.abs(X) + 1e-9)

    fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
    ax[0].plot(np.arange(N) / fs * 1000, seg); ax[0].set(title=f"{Path(path).stem}: 40 ms (nhân Hann)", xlabel="ms")
    ax[1].plot(f, db); ax[1].set(title="Phổ biên độ (dB): vạch harmonic F0 + đường bao formant",
                                 xlabel="Hz", xlim=(0, 5000))
    fig.tight_layout()
    savefig(fig, f"fft_wav_{Path(path).stem}.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", help="đường dẫn file wav (vd phoneme AA.wav)")
    a = ap.parse_args()
    demo_roundtrip()
    demo_partial_reconstruction()
    demo_rect_sinc()
    if a.wav:
        demo_wav(a.wav)
