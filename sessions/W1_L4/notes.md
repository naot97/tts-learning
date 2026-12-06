# W1_L4 — Fourier Transform

**Ngày học:**

## Tóm tắt
Fourier Transform (FT) biến một tín hiệu từ **miền thời gian** x(t) sang **miền tần số** X(f): tín hiệu gồm những thành phần hình sin nào, mỗi thành phần mạnh bao nhiêu và lệch pha bao nhiêu. Là cầu nối từ Fourier series (L3) sang phổ (spectrum) và spectrogram dùng trong TTS/ASR.

## Khái niệm chính

### 1. Từ Fourier series đến Fourier transform
- **Fourier series**: tín hiệu *tuần hoàn* chu kỳ T₀ = tổng các sin/cos ở tần số rời rạc k·f₀ (f₀ = 1/T₀).
- Cho T₀ → ∞ (tín hiệu không tuần hoàn): các vạch tần số sát lại nhau (f₀ → 0), tổng biến thành **tích phân** → Fourier transform.
- Ý nghĩa: phổ từ **vạch rời rạc** thành **liên tục**.

### 2. Công thức Fourier transform (liên tục)

**Thuận (time → frequency):**

    X(f) = ∫_{-∞}^{+∞} x(t) · e^{-j2πft} dt

**Ngược (frequency → time):**

    x(t) = ∫_{-∞}^{+∞} X(f) · e^{+j2πft} df

(Dạng tần số góc ω = 2πf: X(ω) = ∫ x(t) e^{-jωt} dt;  x(t) = (1/2π) ∫ X(ω) e^{jωt} dω)

**Giải thích từng thành phần**
| Ký hiệu | Ý nghĩa |
|---|---|
| x(t) | tín hiệu theo thời gian (vd: waveform tiếng nói) |
| X(f) | phổ: số phức, cho biết "lượng" tần số f có trong x(t) |
| e^{-j2πft} | sóng sin phức quay *ngược chiều* ở tần số f |
| j | đơn vị ảo, j² = -1 |
| ∫ … dt | cộng dồn trên toàn bộ thời gian |

**Công thức Euler** (nền tảng để hiểu e^{-j2πft}):

    e^{jθ} = cos θ + j sin θ

nên  e^{-j2πft} = cos(2πft) − j·sin(2πft).

**Trực giác:** nhân x(t) với sóng sin tần số f rồi lấy tích phân = đo **mức độ giống nhau (tương quan)** giữa x(t) và sóng đó.
- Nếu x(t) có thành phần ở tần số f → các nửa chu kỳ cộng cùng dấu → tích phân **lớn**.
- Nếu không có → dương/âm triệt tiêu nhau → tích phân **≈ 0**.

#### Vì sao là 2πft? (2π đổi "chu kỳ" thành "radian")
- Sóng tần số f (Hz) đi được **f·t chu kỳ** sau t giây; 1 chu kỳ = 1 vòng tròn = 2π rad ⇒ góc **θ = 2π·f·t**.
- Ví dụ: f = 1 Hz, t = 0,5 s → θ = π (nửa vòng, cos π = −1); f = 5 Hz, t = 1 s → 10π (5 vòng).
- Gộp ω = 2πf (rad/s): e^{j2πft} = e^{jωt}. Dạng theo ω thì công thức ngược cần thêm hệ số 1/2π; dạng theo f thì không.
- Ở DFT: f_k·t = (k·fs/N)·(n/fs) = kn/N ⇒ e^{-j2πkn/N}.

#### Trực giác điểm quay trên vòng tròn
- e^{jθ} là một điểm chuyển động đều trên đường tròn đơn vị. Điểm quay 1 vòng = tín hiệu đi hết 1 chu kỳ; quay nhanh hơn = f lớn hơn.
- **Chiếu xuống trục ngang → cos θ** (phần thực); **chiếu xuống trục dọc → sin θ** (phần ảo, lệch 90°).
- Hiểu FT như "quấn" tín hiệu quanh gốc: tại mỗi t, điểm quay ở tốc độ f được gán trọng lượng x(t), rồi lấy "trọng tâm".
  - x(t) có tần số f → các điểm lệch về **một phía** → |X(f)| lớn.
  - Không có tần số f → các điểm rải đều quanh vòng → triệt tiêu → X(f) ≈ 0.
  - Hướng của vector tổng = **pha** ∠X(f); độ dài = **biên độ** |X(f)|. Quét f để được cả phổ.
- Tham khảo: 3Blue1Brown, *But what is the Fourier Transform?*

#### Sóng sin phức và A, φ nằm trong X(f)
Một sóng đơn (phasor quay):

    x(t) = A · e^{ j(2πft + φ) } = A·cos(2πft+φ) + j·A·sin(2πft+φ)

(A: biên độ = bán kính; φ: pha ban đầu = góc xuất phát lúc t = 0.) Số mũ **phải có j** — nếu không, e^{2πft} là hàm mũ tăng chứ không phải điểm quay.

Trong công thức ngược, A và φ **không viết riêng** vì đã gộp vào X(f):

    X(f) = |X(f)|·e^{j∠X(f)}        (A ↔ |X(f)|,  φ ↔ ∠X(f))

    x(t) = ∫ X(f)·e^{j2πft} df = ∫ |X(f)| · e^{ j(2πft + ∠X(f)) } df

⇒ Công thức ngược = **cộng chồng vô số điểm quay**: mỗi tần số f đóng góp một điểm quay bán kính |X(f)|, góc xuất phát ∠X(f). Mỗi f có cặp (A, φ) riêng nên gộp thành một hàm phức X(f) (gọi là **phasor / biên độ phức**). df: mỗi dải tần hẹp đóng góp X(f)·df, tích phân cộng tất cả; ở dạng rời rạc thành tổng Σ_k X[k]·e^{j2πkn/N}/N.

**Tín hiệu thực:** x(t) = A·cos(2πft+φ) = (A/2)e^{j(2πft+φ)} + (A/2)e^{-j(2πft+φ)} (hai điểm quay ngược chiều) ⇒ phổ có **hai đỉnh đối xứng ở +f và −f**, nên với FFT chỉ cần xét 0 → Nyquist.

### 3. Biên độ và pha
X(f) là số phức:

    X(f) = |X(f)| · e^{j∠X(f)}

- **|X(f)|** — phổ biên độ (magnitude): tần số f mạnh bao nhiêu. Thường vẽ để xem "phổ" của phoneme.
- **∠X(f)** — phổ pha (phase): sóng đó lệch bao nhiêu so với gốc thời gian.
- Phổ năng lượng/công suất: |X(f)|².
- Dùng cả cos và sin (số phức) để bắt được **pha** bất kỳ: chỉ dùng cos sẽ bỏ sót thành phần lệch pha.

#### Ví dụ: X(f) của một số tín hiệu (A = biên độ)

| x(t) | X(f) |
|---|---|
| A·cos(2πf₀t) | (A/2)·δ(f−f₀) + (A/2)·δ(f+f₀) |
| A·cos(2πf₀t + φ) | (A/2)e^{jφ}·δ(f−f₀) + (A/2)e^{-jφ}·δ(f+f₀) |
| xung chữ nhật cao A, rộng T (\|t\|<T/2) | A·T·sinc(fT),  sinc(x)=sin(πx)/(πx) |
| A·e^{-at}, t ≥ 0 (a>0) | A/(a + j2πf) |
| A·δ(t) | A |
| A (hằng số) | A·δ(f) |

### 4. Biến đổi cho tín hiệu rời rạc (cái ta dùng trong code)
Tín hiệu số x[n], n = 0…N−1, tần số lấy mẫu fs.

**DFT:**

    X[k] = Σ_{n=0}^{N-1} x[n] · e^{-j2πkn/N},   k = 0…N−1

**IDFT:**

    x[n] = (1/N) Σ_{k=0}^{N-1} X[k] · e^{+j2πkn/N}

- Bin k ứng với tần số  **f_k = k · fs / N**.
- Độ phân giải tần số  **Δf = fs / N** (cửa sổ càng dài → phân giải tần số càng mịn).
- Với tín hiệu thực, phổ **đối xứng**: chỉ cần k = 0…N/2 (đến tần số Nyquist = fs/2).
- **FFT** là thuật toán tính DFT nhanh: O(N log N) thay vì O(N²).

### 5. Tính chất quan trọng
| Tính chất | Công thức | Ý nghĩa |
|---|---|---|
| Tuyến tính | a·x₁+b·x₂ ↔ a·X₁+b·X₂ | phổ tổng = tổng các phổ |
| Dịch thời gian | x(t−t₀) ↔ X(f)·e^{-j2πft₀} | chỉ đổi **pha**, biên độ giữ nguyên |
| Co giãn | x(at) ↔ (1/\|a\|)·X(f/a) | nói nhanh (nén thời gian) → phổ giãn rộng |
| Nhân chập | x(t)*h(t) ↔ X(f)·H(f) | lọc trong thời gian = **nhân** trong tần số |
| Parseval | ∫\|x\|²dt = ∫\|X\|²df | bảo toàn năng lượng |

> **Nhân chập ↔ nhân** là tính chất quan trọng nhất cho TTS: mô hình **nguồn–bộ lọc** (source–filter) của L3: tiếng nói s(t) = e(t) * h(t) (kích thích thanh môn * đáp ứng đường phát âm) ⇒ S(f) = E(f)·H(f). Nhờ vậy ta tách được nguồn (pitch/harmonic) và bộ lọc (formant).

### 6. Hạn chế → STFT (liên hệ spectrogram)
FT nhìn **toàn bộ** tín hiệu nên mất thông tin "khi nào". Tiếng nói thay đổi theo thời gian → dùng **Short-Time Fourier Transform**: cắt khung ngắn (~20–25 ms, hop ~10 ms), nhân cửa sổ w[n] (Hann/Hamming), rồi FFT từng khung:

    X[m,k] = Σ_n x[n+mH] · w[n] · e^{-j2πkn/N}

Xếp |X[m,k]| theo thời gian → **spectrogram**; qua bộ lọc mel → **mel-spectrogram**, đầu ra của acoustic model TTS.
- Đánh đổi: cửa sổ dài → phân giải tần số tốt nhưng kém thời gian, và ngược lại (nguyên lý bất định).

## Công thức / hình vẽ
Xem mục "Khái niệm chính" ở trên (công thức thuận/ngược, DFT, STFT).

## Code thực hành (`code/`)
- `code/fourier_simple.py`: vẽ 3 tín hiệu (1 sóng cos, 2 sóng cos, sóng vuông). **Trái: miền thời gian x(t); phải: miền tần số |X(f)|.** Hình: `figures/fourier_simple.png`.
  ```bash
  cd code && uv run --with numpy --with matplotlib python fourier_simple.py
  ```
- Đọc biên độ thật A từ FFT phải nhân **2/N**.
- `code/fourier_demo.py` (bản đầy đủ): tự cài `dft()`/`idft()` và vẽ thêm 4 hình (khôi phục, sóng vuông từng phần, xung→sinc, phoneme). Chưa cần xem, chạy khi muốn.

## Câu hỏi còn mở
- Vì sao dùng số phức e^{jθ} thay vì chỉ cos/sin?
- Chọn độ dài cửa sổ STFT thế nào cho tiếng nói (25 ms vs 50 ms)?
- Pha có quan trọng trong TTS không (vocoder khôi phục pha ra sao: Griffin-Lim vs neural vocoder)?

## Việc cần làm / ôn lại
- [ ] Tự tính tay FT của xung chữ nhật → sinc.
- [ ] Chạy FFT trên 1 phoneme và nhận ra harmonic F0 + formant.
