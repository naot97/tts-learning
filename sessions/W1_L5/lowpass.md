# W1_L5 — Lọc thông thấp bằng trung bình cộng
Bài giảng ~13:45–18:40.

Code: `code/lowpass_avg.py`. Tín hiệu cần giữ biến thiên chậm (tần số thấp), nhiễu biến thiên nhanh
(tần số cao) → lấy trung bình vài mẫu cạnh nhau thì nhiễu tự triệt tiêu.

    x̂[n] = 1/(2M+1) · Σ_{m=−M..M} z[n−m]

- **Input:** z[n]; **output:** x̂[n] cùng độ dài. Ngoài biên coi như 0 nên hai đầu bị yếu đi.
- Đây là tích chập `x̂ = h * z` với `h[m] = 1/(2M+1)` khi |m| ≤ M, còn lại bằng 0.
- Cần M mẫu tương lai (không nhân quả); chạy realtime thì bị trễ M mẫu.
- Tính nhanh bằng tổng dồn (cumsum): O(L), không phụ thuộc M.

**Đáp ứng tần số** (N = 2M+1, ω = 2πf/fs):

    H(ω) = sin(Nω/2) / (N · sin(ω/2))

Đây là dạng "sinc tuần hoàn" (bài giảng gọi là sinc). Điểm không đầu tiên ở f = fs/N;
tần số cắt −3 dB xấp xỉ 0,443·fs/N. Có các búp phụ nên đây không phải bộ lọc lý tưởng.

![Lọc trung bình cộng](figures/lowpass_avg.png)

Thử nghiệm: sin 100 Hz + nhiễu trắng, fs = 16 kHz, SNR trước lọc 5,1 dB (bỏ 100 mẫu ở mỗi biên khi đo).

| M | N | Cắt −3 dB | SNR sau lọc |
|---|---|---|---|
| 2 | 5 | ~1443 Hz | 12,4 dB |
| 5 | 11 | ~647 Hz | 16,3 dB |
| 10 | 21 | ~338 Hz | 19,7 dB |
| 40 | 81 | ~88 Hz | 8,8 dB |

M lớn → khử nhiễu mạnh hơn, nhưng cắt xuống dưới 100 Hz thì sin 100 Hz cũng bị yếu đi (còn khoảng 2/3 biên độ).
## Ví dụ tính tay
`z = [3, 9, 6, 12, 9, 15, 12]` (lên chậm + zig-zag nhanh)

| n | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| z | 3 | 9 | 6 | 12 | 9 | 15 | 12 |
| M=1 | 4 | 6 | 9 | 9 | 12 | 12 | 9 |
| M=2 | 3,6 | 6 | 7,8 | 10,2 | 10,8 | 9,6 | 7,2 |

Ví dụ n=1, M=1: (3 + 9 + 6) / 3 = 6. Ở n=0: (0 + 3 + 9) / 3 = 4, giá trị ngoài biên là 0.

## File nghe thử (`audio/lowpass/`)
Từ `speech_clip.wav` (16 kHz), cộng nhiễu trắng độ lệch chuẩn 0,02.

| File | Nội dung | Cắt −3 dB | SNR so với bản sạch | Chỉ lọc bản sạch (méo do lọc) |
|---|---|---|---|---|
| `1_clean.wav` | bản gốc | — | — | — |
| `2_noisy.wav` | thêm nhiễu | — | 12,0 dB | — |
| `3_noisy_M1.wav` | lọc M=1 | ~2,5 kHz | 16,0 dB | 23,9 dB |
| `4_noisy_M3.wav` | lọc M=3 | ~1 kHz | 13,1 dB | 13,9 dB |
| `5_noisy_M10.wav` | lọc M=10 | ~340 Hz | 3,5 dB | 3,5 dB |

**Nhận xét:** với tiếng nói thật chỉ M=1 lợi rõ (+4 dB). M=3 gần như không lợi, M=10 tệ hơn cả không lọc,
vì tiếng nói cũng có nhiều thành phần tần số cao và bộ lọc cắt luôn chúng.
Khác với ví dụ sin 100 Hz, ở đó tín hiệu và nhiễu tách xa nhau về tần số
(đúng điều kiện giảng viên nêu: "well separated in frequency").

Tạo lại (file `.wav` bị `.gitignore` bỏ qua): `cd code && /home/naot/myspace/tts-envs/f5/bin/python lowpass_avg.py`

## Cân bằng âm lượng sau khi lọc
Bộ lọc có gain 1 ở 0 Hz và không tự bù phần năng lượng đã cắt, nên M càng lớn thì càng nhỏ tiếng.
Cân bằng = nhân một hệ số để RMS bằng bản sạch (file `*_balanced.wav`).

| M | Mức so với bản sạch | Gain bù | SNR trước → sau cân bằng |
|---|---|---|---|
| 1 | −0,1 dB | 1,01 | 16,0 → 16,0 dB |
| 3 | −0,9 dB | 1,11 | 13,1 → 13,6 dB |
| 10 | −5,6 dB | 1,90 | 3,5 → 3,7 dB |

Cân bằng chỉ trả lại **độ to**, không trả lại tần số đã mất: M=10 vẫn đục, và nhiễu còn lại cũng được khuếch đại theo.

## Kết quả nghe thử
**M=3 nghe tốt nhất** (tự nghe), dù SNR cao nhất là M=1 (16,0 so với 13,6 dB sau cân bằng).

Giải thích khả dĩ: với nhiễu trắng, trung bình N mẫu giảm công suất nhiễu còn 1/N: M=1 giảm ~4,8 dB, M=3 giảm ~8,5 dB,
nên M=3 ít tiếng xì hơn rõ rệt. SNR lại phạt cả phần méo tiếng do mất tần số cao, mà tai có thể chấp nhận phần đó.
→ SNR không thay được việc nghe.

**Liên hệ cepstral analysis:** làm trơn tương tự trên `log|S(ω)|` (liftering) sẽ giữ được phần biến thiên chậm,
tức đường bao phổ của khoang miệng.

