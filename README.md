# OneVoice AI

OneVoice AI là dự án AI biên dành cho OneVoice AI Challenge 2026 do Saigon AI Hub và Qualcomm tổ chức.

MVP đã chốt là **OneVoice STS Guard Mode**: thiết bị dịch giọng nói Việt-Anh ngoại tuyến cho an toàn lao động trong nhà máy và công trường.

## Nguyên Tắc Dự Án

Repo này áp dụng rule bắt buộc trong [AGENTS.md](AGENTS.md):

```text
Không mock. Không fake. Không giả lập kết quả.
```

Nếu chưa có model thật hoặc runtime thật, trạng thái phải ghi là chưa hoàn thành. Không tạo pipeline giả, WAV giả, kết quả benchmark giả hoặc translator rule-based để gọi là đạt phase.

## Trạng Thái Hiện Tại

Phase 1 chưa hoàn thành theo tiêu chuẩn mới vì chưa có pipeline thật.

Việc cần làm tiếp theo:

- Tích hợp VAD thật.
- Tích hợp ASR thật cho tiếng Việt.
- Tích hợp baseline dịch thật Việt -> Anh.
- Tích hợp Piper TTS thật.
- Tạo bộ audio benchmark thật.
- Chạy benchmark thật và lưu kết quả trong `benchmark/outputs/`.

## Pipeline Mục Tiêu

```text
Microphone
  -> VAD thật
  -> ASR thật
  -> Translation model thật
  -> Piper TTS thật
  -> Speaker/WAV thật
```

## Hướng TTS Trên Snapdragon

```text
Piper
  -> ONNX model
  -> QNN / ONNX Runtime QNN EP
  -> Snapdragon NPU
```

Piper chỉ xử lý TTS. ASR và dịch máy cần model riêng.

## Benchmark Hợp Lệ

Benchmark chỉ hợp lệ khi chạy trên implementation thật hoặc baseline thật được nêu rõ nguồn/model.

Metric cần theo dõi:

- ASR: WER/CER.
- Translation: BLEU/chrF/COMET hoặc safety slot score.
- TTS: latency, độ dài audio, file WAV thật có tiếng.
- End-to-end: tổng latency từ input audio đến output audio.
- Safety score: giữ đúng hành động, đối tượng, nguy cơ và mức khẩn cấp.

Chạy benchmark thật:

```powershell
.\.venv\Scripts\python.exe -m app.phase1_benchmark --manifest benchmark/phase1_manifest.csv --output-dir benchmark/outputs
```

Nếu chưa điền case thật vào `benchmark/phase1_manifest.csv`, lệnh này sẽ sinh report `BLOCKED`. Đó là trạng thái đúng, không phải lỗi.

## Tài Liệu

- [docs/PLAN.md](docs/PLAN.md): kế hoạch kỹ thuật ban đầu.
- [docs/phase1.md](docs/phase1.md): tiêu chuẩn Phase 1 theo rule không mock.
- [AGENTS.md](AGENTS.md): instruction bắt buộc cho repo.
