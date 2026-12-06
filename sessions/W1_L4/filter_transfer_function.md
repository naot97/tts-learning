# Filter & Transfer function — hệ thống tín hiệu (W1_L4)

*Nguồn: phần "systems & filters" của L4 (~7:47 → 31:00 theo video gốc tiếng Anh; timestamp trong bản dub có thể lệch). Phần có đánh dấu **[mở rộng]** là mình bổ sung cho đủ ý, giảng viên không nói trực tiếp.*

## 1. Hệ thống (system) là gì
Hệ thống = thứ nhận tín hiệu vào x(n), xử lý, trả tín hiệu ra y(n).

    x(n) ──► [ SYSTEM ] ──► y(n)

Ví dụ giảng viên đưa ra: kênh truyền điện thoại (gió, nhiễu), micro (sóng âm → điện áp), và quan trọng nhất cho TTS: **miệng/đường phát âm** cũng là một hệ thống.

## 2. Hai tính chất cần nhớ: tuyến tính + bất biến thời gian (LTI)
| Tính chất | Ý nghĩa |
|---|---|
| Tuyến tính | x₁→y₁, x₂→y₂ thì **x₁+x₂ → y₁+y₂** (cộng), và **a·x → a·y** (nhân hằng số) |
| Bất biến thời gian | trễ đầu vào bao nhiêu thì đầu ra trễ bấy nhiêu |

Còn có nhân quả (causal: chỉ phụ thuộc quá khứ + hiện tại) và ổn định (đầu vào hữu hạn → đầu ra không "nổ"). Với xử lý số, không nhân quả vẫn được vì ta lưu đệm dữ liệu rồi nhìn trước.

## 3. Đáp ứng xung h(n) và phép nhân chập
- Đưa vào một **xung** δ(n) (rất ngắn, nhọn), đo đầu ra → đó là **đáp ứng xung h(n)**. Chỉ cần đo **một lần**.
- Với hệ LTI, đầu vào bất kỳ x(n) cho đầu ra:

      y(n) = Σ_k x(k)·h(n−k)  =  x(n) * h(n)      (nhân chập, convolution)

  Không cần cho tín hiệu qua hệ thống thật, vẫn tính được y(n).

## 4. Transfer function / đáp ứng tần số H(ω)
Lấy Fourier transform hai vế (L4 nhấn mạnh tính chất này):

    nhân chập ở thời gian   ⟺   NHÂN ở tần số

    y(n) = x(n) * h(n)   ⟺   Y(ω) = X(ω) · H(ω)

Suy ra **transfer function**:

    H(ω) = Y(ω) / X(ω)  =  FT{ h(n) }

- H(ω) chính là Fourier transform của đáp ứng xung. Nó mô tả hệ thống **tác động lên từng tần số thế nào**.
- H(ω) là số phức: **|H(ω)|** = hệ thống khuếch đại/làm yếu tần số ω bao nhiêu lần; **∠H(ω)** = làm trễ/lệch pha bao nhiêu.
- Cùng một thông tin, hai cách nhìn (như hai mặt của đồng xu 5 rupee): `h(n)` ở miền thời gian, `H(ω)` ở miền tần số.

> Dùng trực giác điểm quay (mục 2 của `notes.md`): mỗi tần số ω là một điểm quay; hệ thống **co/giãn bán kính** của nó thành |H(ω)| lần và **xoay thêm góc** ∠H(ω).

## 5. Filter = hệ thống dùng để "giữ cái cần, bỏ cái không cần"
Ví dụ của giảng viên (~21:00): tín hiệu mong muốn nằm ở **tần số thấp** (tam giác lớn), nhiễu nằm ở **tần số cao** (hai tam giác nhỏ). Thiết kế filter có:
- |H(ω)| = **1** ở vùng cần giữ,
- |H(ω)| = **0** ở vùng cần loại.

Nhân X(ω)·H(ω) thì phần nhiễu bị xoá, đầu ra chỉ còn tín hiệu sạch. Đây là bộ lọc **thông thấp** lý tưởng.

**[mở rộng]** Các loại filter theo hình dạng |H(ω)|:

| Loại | Giữ | Bỏ |
|---|---|---|
| Thông thấp (low-pass) | tần số thấp | cao |
| Thông cao (high-pass) | cao | thấp |
| Thông dải (band-pass) | một dải giữa | hai đầu |
| Chắn dải / notch | mọi thứ | một dải hẹp (vd nhiễu 50 Hz) |

Filter thật không cắt vuông được (không có |H| nhảy thẳng 1→0), nên khi thiết kế người ta đặt **spec**: vùng giữ, vùng loại, và vùng chuyển tiếp.

## 6. Mô tả hệ thống bằng phương trình sai phân (difference equation)
Lớp hệ thống quan trọng nhất ("95% trường hợp" theo giảng viên) là dạng **hữu tỉ (rational)**:

    y(n) = Σ_{k=1}^{N} a_k · y(n−k)  +  Σ_{r=0}^{M} b_r · x(n−r)
            └── quá khứ của đầu ra ──┘    └── hiện tại + quá khứ của đầu vào ──┘

(Giống phương trình vi phân ở liên tục, nhưng dùng mẫu rời rạc.) Lấy **z-transform** thì ra tỉ số hai đa thức theo z:

    H(z) = Σ b_r z^{-r}  /  (1 − Σ a_k z^{-k})  =  B(z) / A(z)

**Liên hệ z-transform với Fourier:** z-transform có dạng Σ x(n)·z^{-n}. Đặt **z = e^{jω}** (điểm trên vòng tròn đơn vị) thì nó thành đúng Fourier transform rời rạc Σ x(n)·e^{-jωn}. Vì vậy z-transform là dạng **tổng quát hơn** của Fourier, và:

    H(ω) = H(z) tại z = e^{jω}

Đây là cách tính transfer function từ hệ số b, a.

## 7. FIR và IIR
| | FIR (đáp ứng xung hữu hạn) | IIR (đáp ứng xung vô hạn) |
|---|---|---|
| Điều kiện | mọi a_k = 0 | có a_k ≠ 0 |
| y(n) phụ thuộc | chỉ **đầu vào** (hiện tại + quá khứ) | cả **đầu ra quá khứ** (hồi tiếp) |
| H(z) | chỉ có tử số B(z) | có B(z)/A(z) |
| Trường hợp riêng | | b = 0 (chỉ còn a_k) → y(n) = Σ a_k y(n−k) = **dự đoán tuyến tính (LPC)** |

## 8. Zero và pole
Phân tích B(z) và A(z) thành nhân tử theo nghiệm:
- **Zero** = nghiệm của **tử số** B(z). Tại đó H = 0 → tần số này bị **dập tắt**.
- **Pole** = nghiệm của **mẫu số** A(z). Gần pole thì H → ∞ → tần số này bị **khuếch đại mạnh**, tức **cộng hưởng (resonance)**.

Giảng viên lưu ý: phải cẩn thận với pole (ví dụ cầu Tacoma Narrows sập vì cộng hưởng với gió). Zero thì "xử lý được", pole mới nguy hiểm/quan trọng.

**[mở rộng]** Pole nằm càng gần vòng tròn đơn vị (tại góc ω₀) thì đỉnh cộng hưởng ở ω₀ càng nhọn và cao; pole nằm ngoài vòng tròn đơn vị thì hệ **không ổn định** (đầu ra phình to).

## 9. Vì sao quan trọng với TTS: mô hình nguồn–bộ lọc
Đây là lý do giảng viên dạy cả phần này (~29:42):

    kích thích x(n)  ──►  [ filter h(n) = MIỆNG ]  ──►  tiếng nói s(n)
    (dây thanh rung)       (đường phát âm)

- **x(n)**: kích thích từ thanh môn (dây thanh).
- **Filter = miệng/đường phát âm**, mô hình bằng bộ lọc IIR (dạng toàn cực, kiểu LPC).
- **Pole** của filter ↔ **formant** (các đỉnh cộng hưởng); mỗi vị trí miệng/lưỡi cho một bộ pole–zero khác ↔ một âm khác.
- Trong miền tần số: **S(ω) = X(ω) · H(ω)** (nguồn nhân bộ lọc). Chính là cái ta thấy ở phổ phoneme: vạch harmonic F0 (từ X) nhân đường bao formant (từ H).

## 10. Lọc bằng convolution (FIR) **[mở rộng]**
*(Mục 10–12 mình bổ sung theo kiến thức chuẩn, giảng viên không đọc từng công thức.)*

**Ý chính:** lọc một tín hiệu = nhân chập nó với một dãy hệ số nhỏ h gọi là **kernel** (hay "tap"). Đổi kernel là đổi loại filter.

    y(n) = Σ_{k=0}^{K-1} h(k) · x(n−k)        (K = số tap)

Cách hiểu: với mỗi mẫu n, lấy K mẫu gần nhất của x, nhân với h rồi cộng lại, tức một **trung bình có trọng số** trượt dọc theo tín hiệu.

**Ví dụ số:** x = [1, 2, 3, 4], kernel h = [0,5; 0,5] (trung bình 2 mẫu)

    y = [0,5; 1,5; 2,5; 3,5; 2,0]      (np.convolve; 2,0 ở cuối là phần đuôi do tín hiệu hết)

**Kernel khác nhau, filter khác nhau**
| Kernel h | Là filter gì |
|---|---|
| [1/M, 1/M, …, 1/M] | trung bình trượt: **thông thấp** (làm mượt) |
| [1, −0,97] | **pre-emphasis**: thông cao nhẹ (nhấn tần số cao, hay dùng trong xử lý tiếng nói) |
| [1, −1] | sai phân: thông cao (bắt chỗ tín hiệu thay đổi) |
| sinc cắt ngắn × cửa sổ | thông thấp gần lý tưởng |

**Nối với phần transfer function:** đây là trường hợp FIR (mọi a_k = 0), nên

    H(ω) = Σ_k h(k) · e^{-jωk}        (chính là DFT của kernel h)

Muốn biết kernel là filter loại nào, **lấy FFT của h** rồi nhìn |H(ω)|.

**Tính nhanh:** nhân chập trực tiếp tốn K phép nhân cho mỗi mẫu. Với kernel dài thì dùng tính chất "nhân chập ⟺ nhân" ở mục 4: FFT cả x lẫn h, nhân hai phổ, rồi IFFT (cách `scipy.signal.fftconvolve` làm).

**Liên hệ deep learning:** một lớp **Conv1D** chính là một **bộ filter FIR** có kernel được *học*, không thiết kế tay. Vì vậy các tầng đầu của mạng xử lý audio thô (vocoder, encoder) hay học ra những filter thông dải, giống bộ lọc mel ở mục dưới.

## 11. Mel filterbank, giải thích chi tiết **[mở rộng]**

### 11.1 Vì sao cần thang mel
Tai người nghe tần số theo kiểu **log**: phân biệt rất tốt ở tần số thấp (100 Hz vs 200 Hz khác hẳn), kém ở tần số cao (7000 Hz vs 7100 Hz gần như giống nhau). Phổ FFT lại chia tần số **đều** (mỗi bin 40 Hz chẳng hạn), nên tốn quá nhiều bin cho vùng cao mà tai không phân biệt được. Thang **mel** bẻ trục tần số cho khớp với thính giác.

### 11.2 Công thức đổi Hz ↔ mel

    m = 2595 · log10(1 + f / 700)            f = 700 · (10^{m/2595} − 1)

- Gần như **tuyến tính dưới ~1000 Hz** và **log phía trên**. Mốc: 1000 Hz ≈ 1000 mel.
- Ví dụ: 4000 Hz ≈ 2146 mel; 8000 Hz ≈ 2840 mel. Dải từ 4000 đến 8000 Hz chỉ chiếm khoảng 700 mel, còn dải 0–1000 Hz chiếm 1000 mel.
- Có biến thể dùng 1127·ln(1 + f/700), cho cùng kết quả.

### 11.3 Cách dựng bộ lọc (từng bước)
Giả sử fs = 16 kHz, n_fft = 512 (257 bin tần số), M = 40 filter.
1. Chọn dải tần f_min = 0, f_max = fs/2 = 8000 Hz.
2. Đổi f_min, f_max sang mel.
3. Chia **đều** khoảng mel đó thành **M + 2 điểm** (M filter cần M + 2 điểm mép/đỉnh).
4. Đổi M + 2 điểm đó ngược về Hz. Ở Hz, chúng **sát nhau ở thấp, thưa ở cao**.
5. Đổi sang chỉ số bin FFT: bin = floor((n_fft + 1) · f / fs).
6. Filter thứ m là **hình tam giác** với ba điểm: l = điểm m−1, c = điểm m (đỉnh = 1), r = điểm m+1:

       H_m(k) = (k − l)/(c − l)   khi l ≤ k < c      (đi lên)
       H_m(k) = (r − k)/(r − c)   khi c ≤ k < r      (đi xuống)
       H_m(k) = 0                  ở nơi khác

Kết quả: ma trận **H** kích thước M × 257. Mỗi hàng là một tam giác; các tam giác **chồng lấn** nhau một nửa. Tam giác thấp thì hẹp, tam giác cao thì rộng.

(Có kiểu chuẩn hoá **Slaney**: chia mỗi tam giác cho độ rộng để diện tích bằng nhau. librosa dùng kiểu này mặc định.)

### 11.4 Áp dụng lên tiếng nói
Mỗi frame STFT có phổ công suất |X[t,k]|² (257 giá trị). Nhân với ma trận H:

    mel[t, m] = Σ_k H_m(k) · |X[t,k]|²           ⟹  mel = H @ |STFT|²
    log-mel[t, m] = log(mel[t, m] + ε)

- Mỗi filter m **gom năng lượng** của một dải tần lại thành **một con số**.
- Phổ 257 bin được nén thành 40 hoặc 80 số mỗi frame.
- Lấy **log** để giống cách tai nghe độ to (cũng theo log) và để nén dải động.

### 11.5 Pipeline đầy đủ

    waveform
       │  (pre-emphasis, tuỳ chọn)
       ▼
    cắt frame 25 ms, bước 10 ms, nhân cửa sổ Hann
       ▼
    FFT mỗi frame ──► |X|²        (đây là STFT, xem mục 6 của notes.md)
       ▼
    nhân ma trận mel filterbank H
       ▼
    log                            ──►  log-mel spectrogram
       ▼  (chỉ khi cần MFCC)
    DCT, giữ 13 hệ số đầu          ──►  MFCC

- **MFCC** = log-mel rồi DCT để khử tương quan giữa các kênh. Hiện nay các mạng sâu thường dùng thẳng **log-mel** (hay gọi fbank), MFCC ít dùng hơn.

### 11.6 Tính chất cần nhớ
- **Mất pha:** chỉ giữ biên độ nên không khôi phục lại waveform trực tiếp được. Phải dùng **vocoder** (HiFi-GAN…) để quay về âm thanh.
- **Mất chi tiết ở tần số cao:** harmonic F0 ở vùng cao bị gộp mờ, nhưng đường bao formant vẫn rõ. Vì vậy mel-spectrogram mang tốt "âm gì" nhưng chi tiết cao độ thì kém hơn.
- Số kênh thường dùng: **80** cho TTS/vocoder, **40–80** cho ASR.

### 11.7 Code dựng filterbank (đã chạy thử, ra ma trận 40 × 257, mỗi hàng đều khác 0)
```python
import numpy as np
def hz2mel(f): return 2595 * np.log10(1 + f / 700)
def mel2hz(m): return 700 * (10 ** (m / 2595) - 1)

def mel_filterbank(fs=16000, n_fft=512, n_mels=40, fmin=0, fmax=None):
    fmax = fmax or fs / 2
    hz_pts = mel2hz(np.linspace(hz2mel(fmin), hz2mel(fmax), n_mels + 2))
    bins = np.floor((n_fft + 1) * hz_pts / fs).astype(int)
    H = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        l, c, r = bins[m - 1], bins[m], bins[m + 1]
        for k in range(l, c): H[m - 1, k] = (k - l) / (c - l)
        for k in range(c, r): H[m - 1, k] = (r - k) / (r - c)
    return H            # log_mel = np.log(H @ power_spec + 1e-8)
```

## 12. Liên hệ ASR (và TTS) **[mở rộng]**
Log-mel spectrogram là **cầu nối chung** của hai bài toán ngược nhau:

    ASR:   âm thanh ──► log-mel ──► mô hình (encoder) ──► chữ
    TTS:   chữ ──► mô hình (acoustic model) ──► log-mel ──► vocoder ──► âm thanh

- **ASR:** log-mel (thường 80 kênh, frame 25 ms, bước 10 ms) là **đầu vào** của mô hình. Whisper cũng dùng log-mel 80 kênh (bản large-v3 dùng 128).
- **TTS:** log-mel là **đầu ra trung gian** của acoustic model, rồi vocoder biến nó thành waveform.
- Cả hai đều dựa trên chuỗi đã học: **filter** (convolution) ⟶ **STFT** (Fourier từng frame) ⟶ **mel** (nén theo thính giác).
- Các tầng conv ở đầu mô hình ASR cũng là filter FIR học được (mục 10), thường dùng để **giảm số frame** (subsampling) trước khi vào encoder.

## Tóm tắt một dòng
Hệ LTI được mô tả hoàn toàn bởi **h(n)** (thời gian) hoặc **H(ω) = Y/X** (tần số); filter là hệ thống có |H(ω)| được thiết kế để giữ/bỏ tần số; **pole của H ↔ formant** của tiếng nói.

## Câu hỏi còn mở
- Cách tính H(ω) cụ thể từ hệ số a_k, b_r (vẽ |H| từ pole–zero)?
- LPC tìm a_k từ một frame tiếng nói như thế nào (autocorrelation, Levinson)?
- FIR và IIR chọn cái nào khi thiết kế filter thực tế (pha tuyến tính vs. số hệ số)?
