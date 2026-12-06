# Học TTS (Text-to-Speech)

Học theo **session** = từng video bài giảng (nguồn: `../dub-vi/out`, đã lồng tiếng Việt).

## Cấu trúc
| Đường dẫn | Nội dung |
|---|---|
| `sessions/Wx_Ly/video.mp4` | symlink tới video (không copy) |
| `sessions/Wx_Ly/notes.md` | ghi chú của session |
| `sessions/Wx_Ly/code/` | code thực hành |
| `sessions/Wx_Ly/figures/` | hình, spectrogram |
| `sessions/_template.md` | mẫu ghi chú |
| `papers/` | reading list + PDF |
| `datasets/`, `experiments/`, `samples/` | dữ liệu, thử nghiệm, audio mẫu |

Thêm session mới: tạo `sessions/Wx_Ly/`, copy `_template.md` thành `notes.md`, symlink video từ `dub-vi/out`.

## Tiến độ sessions
- [ ] W1_L1 — Course introduction
- [ ] W1_L2 — DSP fundamentals (sampling, quantization, Fourier basics)
- [ ] W1_L3 — Fourier series, speech production & phoneme representation
