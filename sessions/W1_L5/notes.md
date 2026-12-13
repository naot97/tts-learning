# W1_L5 — Revision: speech perception, masking & cepstral analysis
**Video:** `video.mp4` (symlink tới dub-vi/out)  |  **Ngày học:**

## Cách làm file MP3

### Ý tưởng (theo bài giảng, ~01:00–03:50)
Tai người không nghe được mọi thứ có trong tín hiệu. Phần nào không nghe được thì không cần lưu → file nhỏ đi nhiều.

- **Frequency masking:** tone mạnh che các tone yếu ở tần số lân cận. Ví dụ: có tone mạnh 1000 Hz thì tone yếu hơn ở ~800 Hz và ~1200 Hz bị che, nghe như chỉ có 1000 Hz (tuỳ biên độ tương đối).
- **Temporal masking (~03:54):** âm mạnh che âm yếu ngay trước nó (pre-masking) hoặc ngay sau nó (post-masking).
- Đặt các thành phần bị che về 0 → dữ liệu thưa (nhiều số 0) → mã hoá rất gọn.
- **Lossy:** MP3 không giống tín hiệu gốc, phần đã bỏ không lấy lại được, nhưng nghe gần như CD.

### Các bước của encoder (bổ sung ngoài bài giảng; giảng viên nói cách mô tả trên chỉ là bản rất thô)
1. **Đầu vào PCM** (vd 44,1 kHz, 16-bit), chia thành frame 1152 mẫu (MPEG-1 Layer III).
2. **Biến đổi sang miền tần số:** filterbank 32 subband, rồi MDCT trên từng subband.
3. **Mô hình tâm lý âm học** (chạy song song, dùng FFT): tính ngưỡng che cho từng dải tần.
4. **Lượng tử hoá:** dải nào che được nhiều nhiễu thì lượng tử thô hơn; nhiều hệ số nhỏ thành 0. Đây là chỗ mất thông tin.
5. **Mã Huffman** (không mất mát) để nén các hệ số đã lượng tử.
6. **Đóng gói** header + side info + dữ liệu thành các frame → file `.mp3`.

Bitrate (vd 128 kbps) quyết định số bit được dùng: càng thấp thì càng dễ nghe ra méo.
CD: 44100 × 16 × 2 ≈ 1411 kbps → 128 kbps nhỏ hơn khoảng 11 lần.

## Code thực hành (`code/`)
Encoder tự viết, không dùng ffmpeg/lame, chỉ cần numpy.

    cd code
    PY=/home/naot/myspace/tts-envs/vieneu/bin/python
    $PY mp3enc.py ../../W1_L4/audio/speech_clip.wav ../audio/speech_128k.mp3 128
    $PY check.py  ../../W1_L4/audio/speech_clip.wav ../audio/speech_128k.mp3

| File | Nội dung |
|---|---|
| `mp3enc.py` | đọc WAV → filterbank → MDCT → masking → lượng tử hoá → Huffman → frame |
| `iso_tables.py` | cửa sổ 512 hệ số + bảng Huffman của chuẩn ISO, trích từ mã nguồn `shine` |
| `check.py` | giải mã bằng libsndfile (decoder độc lập) rồi tính SNR |

### Chi tiết từng bước trong `mp3enc.py`
![Từng bước của encoder](figures/pipeline.png)

Vẽ lại hình: `cd code && /home/naot/myspace/tts-envs/f5/bin/python draw_pipeline.py`

Đơn vị xử lý: **granule** = 576 mẫu mỗi kênh; **frame** = 2 granule = 1152 mẫu (~26 ms ở 44,1 kHz).

| Bước | Vào → ra | Việc chính |
|---|---|---|
| 0. Đọc WAV | file → mẫu trong [-1, 1] | resample nếu không phải 32 / 44,1 / 48 kHz |
| 1. Filterbank | 32 mẫu → 32 dải | cửa sổ 512 mẫu, ma trận cosin |
| 2. MDCT | 18 mẫu mỗi dải → 576 hệ số | chồng lấn 50%, khử alias |
| 3. Masking | 576 hệ số → ngưỡng cho 22 band | che theo tần số, theo thời gian, ngưỡng nghe |
| 4. Lượng tử hoá | hệ số → số nguyên | chỉnh `global_gain` và scalefactor; **mất thông tin ở đây** |
| 5. Huffman | số nguyên → bit | không mất thông tin |
| 6. Đóng frame | bit → `.mp3` | header, side info, main data |

#### 0. Đọc WAV — `read_wav`, `resample`
- Nhận PCM 16-bit, mono/stereo; chia 32768 để về [-1, 1].
- MPEG-1 chỉ hỗ trợ 32 / 44,1 / 48 kHz. Tần số khác được nội suy sinc lên 44,1 kHz.
- Đệm số 0 ở cuối để bù độ trễ của bộ lọc.

#### 1. Filterbank — `filterbank`
Chia tín hiệu thành 32 dải tần rộng bằng nhau (ở 44,1 kHz mỗi dải ~689 Hz).
- Giữ buffer 512 mẫu; mỗi lần đẩy vào 32 mẫu mới.
- Nhân cửa sổ: `z[n] = C[n]·x[n]` (n = 0..511).
- Gập 512 → 64: `y[i] = Σ_{j=0..7} z[i + 64j]`.
- Ma trận cosin 64 → 32: `S[k] = Σ_i cos((2k+1)(i−16)π/64) · y[i]`.
- Đảo dấu mẫu lẻ của subband lẻ (sửa phổ bị lật do giảm mẫu).

Vào 32 mẫu, ra 32 mẫu (mỗi dải 1 mẫu). Một granule cho 18 mẫu mỗi dải.

#### 2. MDCT — `mdct_granules`
Chia mịn tiếp: 32 dải × 18 = **576 hệ số tần số** (mỗi vạch ~38 Hz).
- Mỗi dải lấy 36 mẫu (18 của granule trước + 18 hiện tại), nhân cửa sổ sin, ra 18 hệ số. Chồng lấn 50% để không bị gãy ở biên granule.
- **Khử alias:** các dải của filterbank chồng lên nhau. Encoder trộn 8 cặp hệ số ở mỗi biên (butterfly), decoder làm ngược lại.

#### 3. Masking — `Masking`
Trả lời câu hỏi: mỗi dải được phép nhiễu bao nhiêu mà tai không nghe thấy?
576 hệ số được gom thành 22 **scalefactor band** (hẹp ở tần số thấp, rộng ở tần số cao).
1. Năng lượng mỗi band: `E = Σ xr²`.
2. **Frequency masking:** lan năng lượng sang band lân cận trên thang Bark (lên cao giảm 10 dB/Bark, xuống thấp 27 dB/Bark), rồi hạ 16 dB.
3. **Temporal masking:** lấy thêm 0,1 × mức che của granule trước (chỉ post-masking).
4. **Ngưỡng nghe tuyệt đối:** công thức Terhardt.

Ngưỡng của band = giá trị lớn nhất trong (2), (3), (4).

#### 4. Lượng tử hoá — `quantize_granule` (bước mất thông tin)
`ix = floor( (|xr| · 2^(sf/2) · 2^(−(gain−210)/4))^0.75 + 0.4054 )`
- Band có năng lượng dưới ngưỡng nghe tuyệt đối → đặt 0.
- `global_gain`: độ thô chung. Tăng gain → số nhỏ hơn → ít bit hơn, nhiễu nhiều hơn.
- `sf` (scalefactor): khuếch đại riêng từng band để band đó được lượng tử mịn hơn.
- Luỹ thừa 0.75: giá trị lớn bị lượng tử thô hơn giá trị nhỏ.

Hai vòng lặp:
- **Vòng trong:** tìm nhị phân gain nhỏ nhất mà vẫn vừa số bit cho phép.
- **Vòng ngoài:** giải lượng tử, đo nhiễu từng band; band nào vượt ngưỡng thì tăng `sf`, rồi chạy lại (tối đa 24 lần), giữ kết quả tốt nhất.

#### 5. Huffman — `layout`, `best_table`, `write_spectrum` (không mất thông tin)
576 số nguyên được chia 3 phần, theo tần số tăng dần:

| Phần | Giá trị | Cách mã |
|---|---|---|
| big_values | bất kỳ | theo cặp; chia 3 vùng, mỗi vùng chọn bảng tốn ít bit nhất |
| count1 | chỉ 0 hoặc 1 | 4 giá trị một mã (bảng 32 hoặc 33) |
| đuôi | toàn 0 | không ghi |

- Mỗi số khác 0 thêm 1 bit dấu.
- Số ≥ 15 (bảng có linbits): mã 15 rồi ghi phần dư `v − 15` bằng linbits.

#### 6. Đóng frame — `encode`
Mỗi frame gồm:
1. **Header 4 byte:** sync, MPEG-1 Layer III, bitrate, sample rate, padding, mono/stereo.
2. **Side info** (17 byte mono, 32 byte stereo): gain, bảng Huffman, độ dài dữ liệu... của từng granule/kênh.
3. **Main data:** scalefactor + mã Huffman, phần thừa đệm số 0.

Kích thước frame = `floor(144000 × kbps / sample_rate)` byte, thêm 1 byte padding khi cần.
Ví dụ 128 kbps, 44,1 kHz: 417 hoặc 418 byte.
Các frame nối liên tiếp nhau là thành file `.mp3`.

### Kết quả chạy thử
Kết quả với `speech_clip.wav` (16 kHz, được resample lên 44,1 kHz):

| Bitrate | Kích thước | SNR |
|---|---|---|
| 64 kbps | 48 KB | 33,6 dB |
| 128 kbps | 97 KB | 55,1 dB |

SNR không phải thước đo chất lượng nghe: MP3 cố giấu nhiễu dưới ngưỡng che, nên cần nghe thử.

**So với encoder thật:** chỉ long block (âm gõ/bật có thể bị pre-echo), không mid/side stereo,
không bit reservoir, mô hình masking rút gọn.

**Bài học khi viết:** đặt ngưỡng nghe tuyệt đối quá cao làm encoder xoá cả âm trầm,
SNR kẹt ở ~21 dB dù tăng bitrate.

## Định dạng file MP3
Chuẩn: **ISO/IEC 11172-3** (MPEG-1 Audio, Layer III). Phần ghi định dạng trong code: hàm `encode` của `code/mp3enc.py`.

File `.mp3` là chuỗi frame nối liên tiếp, không có header chung cho cả file
(nhiều phần mềm thêm tag ID3 chứa tên bài, ca sĩ; encoder này không thêm).

    [frame 1][frame 2][frame 3]...
    frame = header 4 byte | side info 17/32 byte | main data

**Header (32 bit)**

| Trường | Số bit | Giá trị trong encoder |
|---|---|---|
| sync + version + layer + CRC | 16 | `FF FB` (MPEG-1, Layer III, không CRC) |
| bitrate index | 4 | 9 = 128 kbps |
| sample rate | 2 | 0 = 44,1 kHz |
| padding, private | 1 + 1 | padding đổi theo frame |
| mode, mode extension | 2 + 2 | 3 = mono, 0 = stereo |
| copyright, original, emphasis | 1 + 1 + 2 | 0 |

Ví dụ header đầu của `speech_128k.mp3`: `FF FB 90 C0`.

**Side info:** `main_data_begin` (9 bit), private, `scfsi`; rồi cho mỗi granule × kênh: `part2_3_length`,
`big_values`, `global_gain`, `scalefac_compress`, cờ loại block, `table_select`, `region0/1_count`,
`preflag`, `scalefac_scale`, `count1table_select`.

**Main data:** với mỗi granule × kênh: scalefactor rồi đến mã Huffman.

## Đo chất lượng
| Metric | Loại | Ý nghĩa | Dùng khi |
|---|---|---|---|
| SNR / segmental SNR | khách quan, so sóng | năng lượng tín hiệu / năng lượng sai số (dB) | kiểm tra code; **không phản ánh tốt cái tai nghe** |
| PEAQ (ITU-R BS.1387) | khách quan, cảm nhận | điểm ODG từ 0 (không khác) đến −4 (rất khó chịu) | codec âm thanh, nhạc |
| ViSQOL | khách quan, cảm nhận | dự đoán điểm MOS | tiếng nói và nhạc, mã mở |
| PESQ (P.862), POLQA (P.863) | khách quan, cảm nhận | dự đoán MOS | tiếng nói |
| MOS (ITU-T P.800) | chủ quan | người nghe chấm 1–5 | TTS, thoại |
| MUSHRA (BS.1534), ABX | chủ quan | so nhiều hệ thống / phân biệt được hay không | đánh giá codec |

SNR: `10·log10(Σx² / Σ(x − x̂)²)`, phải căn độ trễ trước (`check.py` làm việc này).
Mới đo SNR; chưa đo metric cảm nhận nào.

## Hiệu quả nén
- **Compression ratio** = kích thước PCM / kích thước MP3 = bitrate PCM / bitrate MP3.
- **Bitrate PCM** = sample rate × số bit × số kênh.
- **Tiết kiệm dung lượng** = 1 − 1/ratio.
- Ratio chỉ có ý nghĩa khi đi kèm chất lượng: so các encoder ở cùng bitrate xem cái nào nghe hay hơn.

| Nguồn so sánh | MP3 128 kbps | MP3 64 kbps |
|---|---|---|
| CD stereo 44,1 kHz (1411 kbps) | 11× (giảm 91%) | 22× (giảm 95%) |
| `speech_clip.wav`: 16 kHz mono (256 kbps) | 2× (giảm 50%) | 4× (giảm 75%) |

Clip tiếng nói nén được ít vì gốc đã ở 16 kHz, còn encoder này resample lên 44,1 kHz trước khi nén.
Encoder CBR nên kích thước chỉ phụ thuộc bitrate và thời lượng: `byte ≈ kbps × 1000 × giây / 8`.

## Lọc thông thấp bằng trung bình cộng
Ghi chú riêng: [lowpass.md](lowpass.md).

## Câu hỏi còn mở

## Việc cần làm / ôn lại
- [ ] Ôn phần cepstral analysis và liftering (~08:00–24:30)
