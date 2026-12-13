"""Kiểm tra: giải mã MP3 bằng decoder độc lập (libsndfile, cần `soundfile`) rồi so với WAV gốc.

    python check.py input.wav output.mp3
"""
import sys

import numpy as np
import soundfile as sf

from mp3enc import SAMPLERATES, read_wav, resample

ref, rate = read_wav(sys.argv[1])
if rate not in SAMPLERATES:
    ref, rate = resample(ref, rate, 44100), 44100
dec, dec_rate = sf.read(sys.argv[2], always_2d=True)
dec = dec.T
assert dec_rate == rate and len(dec) == len(ref), (dec_rate, dec.shape, ref.shape)

n = ref.shape[1]
probe = slice(0, min(n, 3 * rate))
lags = range(0, 2400)
delay = max(lags, key=lambda d: np.dot(ref[0, probe], dec[0, d:d + probe.stop]))
out = dec[:, delay:delay + n]
err = out - ref[:, :out.shape[1]]
snr = 10 * np.log10(np.sum(ref**2) / np.sum(err**2))
gain = np.sum(out * ref) / np.sum(ref**2)
print("trễ %d mẫu | hệ số biên độ %.4f | SNR %.1f dB" % (delay, gain, snr))
