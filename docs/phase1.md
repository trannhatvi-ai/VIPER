# OneVoice AI - Phase 1

## Nguyên Tắc Bắt Buộc

Từ Phase 1 trở đi, dự án áp dụng nguyên tắc:

```text
Không mock. Không fake. Không giả lập kết quả.
```

Nếu chưa có model thật hoặc runtime thật, trạng thái phải ghi là chưa hoàn thành. Không tạo pipeline giả để làm đẹp báo cáo.

## MVP Đã Chốt

**OneVoice STS Guard Mode**: thiết bị dịch giọng nói Việt-Anh ngoại tuyến cho an toàn lao động trong nhà máy và công trường.

Mục tiêu sản phẩm:

- Dịch giọng nói sang giọng nói.
- Ưu tiên offline/on-device.
- Tập trung vào câu an toàn lao động, cảnh báo nguy hiểm và điều phối ngắn.
- Hướng triển khai trên Snapdragon.

## Kiến Trúc Phase 1

Phase 1 cần tiến tới pipeline thật:

```text
Microphone
  -> VAD thật
  -> ASR thật
  -> Translation model thật
  -> Piper TTS thật
  -> Speaker/WAV thật
```

Nhánh TTS mục tiêu:

```text
Piper
  -> ONNX model
  -> QNN / ONNX Runtime QNN EP
  -> Snapdragon NPU
```

## Benchmark Hợp Lệ

Benchmark Phase 1 chỉ hợp lệ nếu chạy qua implementation thật.

Metric cần có:

- ASR: WER/CER trên audio tiếng Việt thật.
- Translation: BLEU/chrF/COMET hoặc đánh giá slot an toàn trên output thật.
- TTS: thời gian tổng hợp, độ dài audio, kiểm tra file WAV thật có tiếng.
- End-to-end: tổng latency từ input audio đến output audio.
- Safety score: giữ đúng hành động, đối tượng, nguy cơ và mức khẩn cấp.

Lệnh chạy benchmark thật:

```powershell
.\.venv\Scripts\python.exe -m app.phase1_benchmark --manifest benchmark/phase1_manifest.csv --output-dir benchmark/outputs
```

Manifest cần điền dữ liệu thật tại `benchmark/phase1_manifest.csv`:

```csv
id,input_audio,reference_text,transcript_text,translation_text,output_audio,expected_slots_json
```

Ý nghĩa:

- `input_audio`: file WAV tiếng Việt thật.
- `reference_text`: transcript chuẩn do người nghe gõ lại.
- `transcript_text`: transcript thật từ ASR.
- `translation_text`: bản dịch thật từ model/engine dịch.
- `output_audio`: file WAV thật từ Piper.
- `expected_slots_json`: slot an toàn kỳ vọng, ví dụ `{"action":["stop"],"object":["machine"]}`.

Nếu manifest chưa có case thật hoặc thiếu output thật, benchmark sẽ trả `BLOCKED`, không trả kết quả đạt giả.

## Trạng Thái Hiện Tại

Chưa hoàn thành Phase 1 theo tiêu chuẩn mới vì chưa có pipeline thật.

Việc cần làm tiếp theo:

- Chọn model VAD thật.
- Chọn model ASR thật.
- Chọn baseline dịch thật.
- Tích hợp Piper thật.
- Tạo bộ audio benchmark thật.
- Chạy benchmark và lưu kết quả thật.

## Definition Of Done Cho Phase 1

Phase 1 chỉ được xem là đạt khi:

- Có ít nhất một audio tiếng Việt thật đi qua pipeline.
- Có transcript thật từ ASR.
- Có bản dịch thật từ model hoặc engine dịch thật.
- Có audio tiếng Anh thật từ Piper.
- Có report benchmark lưu lại trong `benchmark/outputs/`.
- Không có mock hoặc fake artifact trong kết quả.
