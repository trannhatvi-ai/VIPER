# OneVoice AI Challenge — Hướng Kỹ Thuật & Kế Hoạch MVP

# 1. Hướng Đi Chính

## Hướng sản phẩm nên làm

Thiết bị phiên dịch giọng nói realtime offline dành cho:

- công nhân nhà máy
- logistics
- công trường
- nhân sự đa quốc gia

Trọng tâm:

```text
Tiếng Việt là trung tâm
Độ trễ thấp
Chống ồn tốt
Edge AI
Offline hoàn toàn
```

---

# 2. Vì Sao Hướng Này Mạnh

Cuộc thi tập trung vào:

- Edge AI
- Offline AI
- Môi trường nhiều tiếng ồn
- Người dùng tay bận
- Giao tiếp realtime

Vì vậy hướng chiến thắng KHÔNG phải:

```text
giọng nói hay nhất
```

Mà là:

```text
hệ thống AI realtime usable nhất ngoài đời
```

---

# 3. MVP Đề Xuất

## Mục tiêu Phase 1

```text
Giọng nói tiếng Việt
→ Transcript tiếng Việt
→ Dịch sang tiếng Anh
→ Đọc ra tiếng Anh
```

Phải chạy local.

Không phụ thuộc cloud.

---

# 4. Pipeline Phase 1

```text
Mic Input
→ VAD
→ ASR
→ Translation
→ TTS
→ Speaker Output
```

---

# 5. Stack Đề Xuất

| Thành phần | Công nghệ |
|---|---|
| VAD | Silero VAD |
| ASR | faster-whisper |
| Translation | Qwen2.5-1.5B / small MT |
| TTS | Piper |
| Runtime | Python |
| Deployment | ONNX |
| Optimization | TensorRT / Qualcomm QNN |

---

# 6. Vì Sao Piper Quan Trọng

## Ưu điểm của Piper

- Offline hoàn toàn
- Lightweight
- Dùng ONNX
- Chạy CPU nhanh
- Hợp edge device
- Dễ deploy

Rất hợp cho:

```text
độ trễ thấp
edge AI
Snapdragon deployment
```

---

# 7. Piper + Qualcomm AI Hub

Nhiều người hiểu nhầm rằng Piper không liên quan Qualcomm AI Hub.

Thực tế Piper rất hợp vì:

```text
Piper dùng model ONNX
```

Cho phép:

```text
ONNX
→ QNN
→ Snapdragon NPU acceleration
```

---

# 8. Hướng Kỹ Thuật Mạnh Nhất

## Architecture đúng hướng

```text
ASR → ONNX/QNN
Translation → ONNX/QNN
Piper TTS → ONNX/QNN
```

---

# 9. Qualcomm AI Hub Dùng Để Làm Gì

Qualcomm AI Hub hỗ trợ:

- quantization
- profiling
- Snapdragon deployment
- compile QNN
- tối ưu latency

---

# 10. Mindset Engineering Quan Trọng

Mentor thường quan tâm:

```text
deployment
latency
optimization
edge inference
```

nhiều hơn:

```text
model AI thật to
```

---

# 11. Điểm Khác Biệt Mạnh

## Vietnamese-first Safety Translator

Tập trung vào:

- câu lệnh an toàn
- giao tiếp công trường
- từ vựng logistics/nhà máy
- robustness trong môi trường ồn

Ví dụ:

```text
"Dừng máy ngay!"
→
"Stop the machine immediately!"
```

---

# 12. Những Điều Không Nên Ưu Tiên

## KHÔNG nên tập trung sớm vào:

- voice cloning
- expressive speech
- model quá lớn
- UI đẹp
- hardware quá sớm

Vì sẽ tăng:

- latency
- độ phức tạp
- khó deploy
- thiếu ổn định

---

# 13. Thứ Tự Ưu Tiên Đúng

## Priority 1

Pipeline chạy được.

---

## Priority 2

Latency thấp.

---

## Priority 3

Chống ồn tốt.

---

## Priority 4

Tối ưu edge deployment.

---

## Priority 5

Polish sản phẩm.

---

# 14. Điều Kiện Thành Công Phase 1

Hệ thống có thể:

```text
1. nghe tiếng Việt
2. transcript đúng cơ bản
3. dịch được
4. đọc tiếng Anh
5. tổng latency dưới 5 giây
```

thì Phase 1 đã thành công.

---

# 15. Các Phase Tiếp Theo

## Phase 2

Streaming realtime pipeline.

Bao gồm:

- chunk inference
- async pipeline
- partial transcription
- partial translation

---

## Phase 3

Edge optimization.

Bao gồm:

```text
PyTorch
→ ONNX
→ FP16
→ INT8
→ TensorRT/QNN
```

---

# 16. Lợi Thế Cạnh Tranh Hiện Tại

Lợi thế mạnh hiện tại:

- kinh nghiệm ONNX
- TensorRT optimization
- deployment mindset
- edge AI engineering

Nhiều team build được AI demo.

Ít team build được:

```text
hệ thống realtime edge AI deployable
```

Đó là hướng mạnh nhất cho cuộc thi này.

---

# 17. Chiến Lược Cuối Cùng

## Hướng đi tối ưu

```text
Model nhỏ
+ latency thấp
+ Snapdragon optimization
+ realtime usability
+ offline inference
```

Hướng này thực tế mạnh hơn:

```text
AI expressive quá lớn
```

trong bối cảnh cuộc thi này.