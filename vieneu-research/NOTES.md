# VieNeu-TTS v3 Turbo — ghi chú nghiên cứu

Nguồn: repo `pnnbao97/VieNeu-TTS` (clone ở `/home/naot/myspace/VieNeu-TTS`), file `tokenizer.json` tải từ Hugging Face `pnnbao-ump/VieNeu-TTS-v3-Turbo`, và gói PyPI `sea-g2p` 0.11.0 (đã chạy thử).
Ngày ghi: 2026-12-06.

Ký hiệu độ tin cậy: **[code]** đọc thẳng từ source/file; **[chạy]** thấy khi chạy thử; **[suy luận]** mình suy ra; **[chưa rõ]** chưa kiểm chứng.

---

## 1. Tổng quan
- Facade `Vieneu(mode=...)` (`src/vieneu/factory.py`). Mặc định `v3turbo`; còn `v3nano` (24 kHz, ONNX, 48M) và các mode legacy v1/v2 (`standard`, `fast`, `turbo`, `remote`, `xpu`). [code]
- Pipeline: văn bản → chuẩn hoá + sea-g2p → chuỗi IPA → tokenizer (419) → model → mã audio RVQ → codec MOSS decode → 48 kHz. [code]
- Model ~0.1B (model card). Ước tính của mình từ config ≈ 131M (chưa đếm trên checkpoint). [suy luận]

## 2. Kiến trúc model (`modeling_v3_turbo.py`, `configuration_v3_turbo.py`)
- Đầu vào mỗi hàng: 17 kênh = 1 kênh text + 16 kênh audio (16 codebook RVQ, mỗi mã 0..1023). Embedding các kênh được **cộng** lại; ô audio đệm (id 1024) bị mask về 0. [code]
- Speaker embedding 192-d → `xvec_proj` (Linear 192→768 + LayerNorm) → cộng vào **mọi hàng**. [code]
- Backbone: `Qwen3Model` dựng từ `Qwen3Config` (không `from_pretrained`): 12 layer, d=768, 12 q-head / 4 kv-head, FFN 3072, RoPE θ=1e6, context 2048. Embedding gốc của Qwen bị thay bằng `text_embeddings` 419×768. [code]
- Acoustic decoder (cục bộ): 2 layer, 8 head (head_dim 96), FFN 2048, không RoPE (dùng `slot_pos_emb`), có KV cache riêng. Sinh 16 mã tuần tự: slot0 = hidden `h_t`, slot1 = embedding token text, rồi mã k conditioned trên mã k−1. [code]
- Weight tying: `text_lm_head` với `text_embeddings`; `audio_lm_heads[ch]` với `audio_embeddings[ch]`. [code]
- Sampling mặc định: temperature 0.8, top-k 25, top-p 0.95, repetition penalty 1.2 (cửa sổ trượt), `max_new_frames` 300. [code]
- Điểm đáng chú ý nhất theo mình: tách backbone lớn (1 bước/frame) và acoustic decoder nhỏ (16 mã/frame), tương tự CSM/Moshi/Fish-Speech (so sánh theo trí nhớ). [suy luận]

## 3. Prompt, prefill và vòng sinh (`inference_v3_turbo.py`)
- Prompt (T, 17): hàng text `[style, tps, phoneme…, tpe]` (cột audio = 1024) rồi hàng ref `[ref_slot, 16 mã của clip mẫu]` (tuỳ chọn). [code]
- **Prefill**: backbone chạy một lần trên cả prompt, lưu KV cache; hidden hàng cuối = `h` cho frame đầu. Chưa sinh audio. [code]
- **Decode**: mỗi vòng sinh 16 mã của frame; nếu `text_lm_head` ra EOS thì dừng; không thì xếp frame vừa sinh thành **1 hàng mới** (cột 0 = `speech_generation_start` cố định, cột 1–16 = 16 mã vừa sinh), embedding rồi đưa vào backbone cùng `past_key_values`. [code]
- Backbone attend toàn bộ prompt và mọi frame đã sinh (không thấy sliding window), tối đa 2048 vị trí. Acoustic decoder chỉ nhìn frame hiện tại. Cửa sổ `repetition_window` chỉ dùng cho repetition penalty. [code/suy luận]
- Guard: trần frame ≈ 24 + 2.0·len(phoneme), sàn 0.25 frame/ký tự phoneme, phát hiện babble và thử lại tối đa 2 lần. [code]

## 4. Codec, frame, RVQ
- Codec: MOSS-Audio-Tokenizer-Nano (OpenMOSS), 48 kHz. [code]
- 16 mã/frame là **16 tầng RVQ** (tầng đầu thô, các tầng sau tinh chỉnh phần dư), **không phải 16 tần số**. Cộng 16 vector → một vector latent → decoder ra waveform. [kiến thức RVQ chuẩn]
- Latent chứa cả giọng, ngữ điệu, cảm xúc. [suy luận]
- Kích thước frame: có `T = n_padded / 3840` trong docstring → có thể 3840 mẫu = 80 ms ở 48 kHz. **[chưa rõ]** (lúc đầu mình nói ~20 ms là chưa kiểm chứng).

## 5. Voice cloning
- Một file audio mẫu → `prepare_reference`: cắt ≤ 8 s, denoise ONNX (→ 44.1 kHz), `speaker_encoder.onnx` → `speaker_emb` 192-d, MOSS encode → `ref_codes`. Dùng **cả hai** theo mặc định. `use_ref_codes=False` chỉ dùng speaker_emb (ổn định hơn); giữ ref_codes thì giống giọng hơn. [code]
- Speaker encoder: ONNX **đóng băng**, đầu vào fbank 80-d (16 kHz), đầu ra 192-d; chỉ `xvec_proj` được train. [code]
- Nguồn gốc encoder (có thể là họ CAM++/ERes2Net của Alibaba): **[chưa rõ]**, repo không ghi.
- `ref_drop_rate=0.45` trong config → lúc train bỏ ref_codes ở 45% mẫu. [code]
- `ref_codes` không đi kèm text của clip mẫu (`ref_phonemes` không dùng) → giống "mẫu giọng để tiếp nối", không phải cặp ví dụ text–audio. [code]
- Prompt kiểu ngôn ngữ tự nhiên ("giọng buồn, đọc chậm") **không có**. Điều khiển qua: clip mẫu, tag `<|emotion_0..7|>` (README ghi thử nghiệm), tag `<en>`. Tham số `style` bị bỏ qua (cố định "tự nhiên"). [code]
- Fine-tune LoRA 1 giọng (`finetune/`): train chỉ với speaker_emb, không dùng ref in-context. [code]

## 6. Tokenizer 419 (đã tải `tokenizer.json`)
- BPE cấp byte (NFC, pre-tokenizer regex kiểu GPT-2/Qwen), vocab 419, **119 merge**. File gốc và `update/` giống hệt. [code]
- Cấu trúc: 44 token đặc biệt (ID 0–43) + 256 byte gốc (ID 44–299) + 119 merge (ID 300–418). [code]
- Token đặc biệt: 0–2 pad/bos/eos; 3–4 TEXT_PROMPT_START/END; 5–6 SPEECH_GENERATION_START/END; 7 audio_ref_slot; 8–15 emotion_0..7; 16–25 style_0..9 (config chỉ đặt tên 3 cái đầu: tu_nhien, tin_tuc, doc_truyen); 26–42 reserved (17); 43 unk. [code]
- 119 merge **không học từ corpus**: không có merge ghép hai ký hiệu thành cụm. Chỉ gồm: (a) 34 merge ghép byte của ký tự IPA ngoài ASCII (33 ký tự đọc được + 1 trung gian cho `ᵻ` 3 byte); (b) 85 merge dạng "dấu cách + ký tự" (`Ġa`…, `Ġ.` `Ġ?` `Ġ,` `Ġ1 Ġ2 Ġ4 Ġ5 Ġ6`…). [code]
- 33 ký tự: `æ ç ð ŋ ɐ ɑ ɔ ɗ ə ɚ ɛ ɜ ɡ ɣ ɪ ɬ ɲ ɹ ɾ ʃ ʊ ʌ ʒ ʔ ʲ θ ᵻ`, trọng âm `ˈ ˌ`, độ dài `ː`, dấu kết hợp `̃ ̩ ̪`. Đều có trong `sea_g2p.bin`. [code]
- Lý do cần merge: ký tự ngoài ASCII nhiều byte, không merge thì thành 2 token. → mỗi ký hiệu ≈ 1 token. [suy luận]
- Thiếu `Ġg` và `Ġq`: sea-g2p dùng `ɡ` (U+0261) thay `g` ASCII → gợi ý danh sách dựng từ ký hiệu thật. [suy luận]
- Phân loại 33 ký tự: đặc trưng Việt (`ɗ ɲ ɣ`, `̪`), đặc trưng Anh (`θ ð æ ɪ ʊ ʌ ɚ ɹ ᵻ`), dùng chung (`ŋ ʃ ɛ ɔ ə ɑ ɐ ɜ ɡ`), hiếm (`ʒ ç ɬ ɾ ʔ ʲ`: chưa thấy phát ra), và `ˈ ˌ ː` + dấu kết hợp (không phải âm vị). Âm vị ASCII (`p b t d k m n s z f v h l w j`…) nằm trong bảng byte. [suy luận]
- Phỏng đoán sai ban đầu đã bỏ: "375 âm vị" (thực tế 256 là bảng byte). Tokenizer **không** thiết kế riêng cho tiếng Việt; phần tiếng Việt nằm ở sea-g2p.
- Không tìm thấy script tạo tokenizer trong repo. Nguồn gốc 119 merge là suy luận.

## 7. sea-g2p (PyPI 0.11.0, tác giả Phạm Nguyễn Ngọc Bảo, Apache-2.0)
- Cùng tác giả với VieNeu; repo `github.com/pnnbao97/sea-g2p`. Gồm lớp bọc Python + lõi Rust (`sea_g2p_rs.abi3.so`) + dữ liệu `sea_g2p.bin`. Chạy **trước** tokenizer: chữ → chuẩn hoá → IPA. [code]
- Thanh điệu [chạy]: ngang = không ký hiệu; sắc = `ɜ`; huyền = `2`; hỏi = `4`; ngã = `5`; nặng = `6`. Ví dụ: `má → mˈaːɜ`, `mà → mˌaː2`, `mả → mˈaː4`, `mã → mˈaː5`, `mạ → mˈaː6`.
- Gộp phụ âm [chạy]: `d`, `gi` → `z`; `r` → `ɹ`; `s`, `x` → `s`; `ch`, `tr` → `tʃ`. Không rõ chuẩn giọng vùng nào. `ư` → `y`, `ơ` → `əː` (từ ví dụ "chưa", "cơm").
- Tiếng Anh dùng IPA Anh: `Python → pˈaɪθən`, `machine → məʃˈiːn`, `pizza → pˈiːtsə`. Cùng một bộ ký hiệu cho Việt và Anh. [chạy]
- Dấu câu chuẩn hoá về `, . ! ?`: `:` và `;` → `,`; `...` → `.`; ngoặc và `-` bị bỏ. [chạy]
- Số được đọc thành chữ ("2024" → "…nghìn…"). Một chỗ lạ ở ví dụ năm 2024 (thiếu "hai" thứ hai?): chưa kiểm tra. [chạy]
- Ký hiệu lạ: `anh → ˈe-ɲ` (gạch ngang giữa từ), chưa rõ nghĩa. `ɜ` trùng giữa sắc tiếng Việt và nguyên âm tiếng Anh (`wˈɜːld`). Ảnh hưởng thực tế: chưa rõ.
- Ràng buộc phiên bản: đầu ra sea-g2p phải khớp tokenizer lúc train. Chưa kiểm tra phiên bản `pyproject.toml` của VieNeu ghim.

## 8. Vì sao nghe như người Việt nói tiếng Việt
- IPA chỉ là nhãn → ID → embedding do model học; âm thanh thực đến từ ~10.000 giờ audio Anh–Việt và clip mẫu/speaker_emb. Ngữ điệu, ngắt nghỉ do model tự sinh. Tỷ lệ dữ liệu Việt/Anh, vùng giọng: **[chưa rõ]**. Chưa tự nghe thử audio. [suy luận]
- Vai trò G2P: chuẩn hoá số/ngày/viết tắt, quyết định cách đọc, ghi thanh điệu thành ký hiệu rõ; vocab nhỏ, cần ít dữ liệu hơn, sửa được từng từ (`phoneme_dict`). Đánh đổi: lỗi G2P thành lỗi TTS. [suy luận]

## 9. Serving (`v3_turbo_serve/`, `apps/openai_speech.py`)
- 3 tầng: engine đơn → batch engine (CUDA graph cho cả frame, ≤32 hàng) → stream scheduler (continuous batching, ring KV cache, sampling theo từng hàng, 1 phiên codec streaming/hàng). [code]
- Số đo trong comment (RTX 3060, 2026-09-15): 1 stream first audio ~115 ms; 16 stream đồng thời median 185 ms, RTF xấu nhất 0.59; codec là nút cổ chai (~65 ms + 2.5 ms/slot). Chưa tự đo lại. [code]
- CPU: `onnx_runtime_lite.py` (3 graph ONNX + NumPy, không cần torch). API OpenAI-compatible ở `apps/openai_speech.py`. [code]
- Bảo mật: codec MOSS cần `trust_remote_code`, chỉ tin đúng repo id chính thức; khác thì cần `VIENEU_TRUST_REMOTE_CODE=1`. [code]

## 10. Tác giả và dữ liệu
- Docstring: "designed and trained from scratch on ~10,000 hours of English–Vietnamese speech by Phạm Nguyễn Ngọc Bảo". Phonemizer sea-g2p cùng tác giả; codec MOSS của OpenMOSS-Team; backbone dùng lớp Qwen3 của `transformers`. Đây là lời tác giả tự ghi; repo không có code huấn luyện, dữ liệu, log. [code]
- Số giọng preset: nguồn nêu 20/23/25 (mâu thuẫn). [chưa rõ]
- Model Anh gần nhất theo trí nhớ: Sesame CSM, Fish-Speech/OpenAudio, Moshi (kiến trúc); VALL-E, VoiceCraft (đầu vào phoneme). Chưa tra lại. [chưa rõ]

## 11. Việc còn mở
1. Mở `speaker_encoder.onnx` để xác định kiến trúc/nguồn.
2. Chạy sea-g2p trên tập văn bản lớn, đếm tần suất từng ký hiệu (xem ký hiệu hiếm có dùng không, `ɜ` có lẫn không, quy tắc thanh điệu).
3. Kiểm tra phiên bản sea-g2p ghim trong `pyproject.toml` của VieNeu.
4. Xác nhận độ dài frame của codec (3840 mẫu?).
5. Nghe thử audio: cùng một câu với vài giọng, bật/tắt `use_ref_codes`.
6. Đọc `finetune/vieneu_lora/model.py` (LoRA gắn vào module nào, loss/label).

## 12. File liên quan
- Sơ đồ: https://claude.ai/artifact/T2FLjJtvLjB7zZk2FaSS7n (technical design), https://claude.ai/artifact/6wMyHyoR98ZUuympBrX9oj (kiến trúc model). Hai trang có vài chỗ đã lỗi thời: "~20 ms/frame" (mục 4) và cách mô tả vòng sinh chưa nêu `speech_generation_start` ở cột 0 (mục 3).
- `tokenizer.json`, `update_tokenizer.json` và các script phân tích nằm cùng thư mục này.
