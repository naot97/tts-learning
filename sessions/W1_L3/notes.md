# W1_L3 — Fourier series, speech production & phoneme representation
**Video:** `video.mp4` (symlink tới dub-vi/out)  |  **Ngày học:**

## Tóm tắt
## Khái niệm chính

### Vowel (nguyên âm) vs Phoneme (âm vị)  *(~12:50 → 19:00, tóm lại ở ~29:25 và ~30:20)*

**Ý chính:** *vowel* chỉ là **một nhóm con** của *phoneme*. Phoneme là đơn vị cơ bản của tiếng nói; vowel là loại phoneme có rung thanh và không bị cản trở trong đường phát âm.

| | Vowel (nguyên âm) | Phoneme (âm vị) |
|---|---|---|
| Là gì | Một loại âm nói | **Mọi** đơn vị âm cơ bản của lời nói (nguyên âm + phụ âm + ...) |
| Tương đương ở ngôn ngữ viết | A, E, I, O, U | Bảng chữ cái (alphabet) |
| Quan hệ | Tập con của phoneme | Tập cha, gồm vowel, diphthong, semivowel, consonant |
| Tính chất | Luôn có voicing (thanh môn đóng/mở) | Vowel có voicing; consonant thì hữu thanh hoặc vô thanh |

**Viết khác nói**
- Tiếng Anh viết có 5 vowel (A, E, I, O, U) nhưng tiếng nói có nhiều hơn (ah, ee, aw, ay, oh, uh, ...). Thường khoảng 10–12 vowel trong đa số ngôn ngữ.
- "ah" và "ah" khác nhau vì **vị trí lưỡi khác** nên tần số tạo ra khác. Đó là hai vowel khác nhau.
- Tiếng Hindi (Devanagari) mang tính **phonemic**: chữ viết gần như tương ứng 1-1 với âm nói. Tiếng Anh thì không (nên cần bảng phiên âm / G2P).

**Phoneme như "chữ cái của lời nói"**
- Ghép chữ cái → từ: a + n + d → "and".
- Ghép phoneme → lời nói: "boy" = /b/ + /oi/ (nguyên âm đôi). Ở đây "ba âm" theo lời giảng là /b/, /o/, /i/, trong đó /o/ + /i/ liền nhau tạo thành diphthong.

**Phân loại phoneme (tiếng Anh)**
- **Vowels**: phân theo vị trí lưỡi *front / mid / back*. Ví dụ: beat, bit, bob.
- **Diphthongs**: tổ hợp 2 vowel đọc nhanh liên tiếp. Ví dụ: boy, vote, bought.
- **Semivowels**: nằm giữa vowel và consonant.
- **Consonants**: nasals, stops (có hai nhóm: không rung / có rung thanh).
- Hai trục phân biệt: **voicing** (thanh môn rung hay không) và **place of articulation** (vị trí lưỡi).

> Liên hệ TTS: acoustic model thường nhận **chuỗi phoneme** (qua G2P) thay vì chữ cái, vì phoneme gần với âm thật hơn. Tiếng Việt: chú ý thêm thanh điệu (tone) đi kèm nguyên âm.

## Công thức / hình vẽ
## Code thực hành (`code/`)
- `code/phoneme_spectra.py`: tổng hợp 36 phoneme tiếng Anh (nguồn–bộ lọc) và vẽ phổ FFT + đường bao LPC. Hình ra `figures/spectra_<loại>.png`, `figures/vowel_space_f1_f2.png`.
  ```bash
  cd code && uv run --with numpy --with scipy --with matplotlib python phoneme_spectra.py --save-wav
  ```
## Câu hỏi còn mở
## Việc cần làm / ôn lại
