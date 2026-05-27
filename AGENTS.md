# Project Instructions

## No Mock Policy

Không bao giờ triển khai mock, fake, stub giả lập, synthetic result, hoặc artifact giả để gọi là hoàn thành.

Quy tắc áp dụng cho toàn bộ repo:

- Không dùng mock pipeline để thay thế model thật.
- Không dùng rule-based translator để giả lập model dịch.
- Không tạo WAV im lặng hoặc artifact giả để giả lập TTS.
- Không báo benchmark từ dữ liệu giả hoặc output giả là kết quả phase.
- Nếu model thật, thiết bị thật hoặc dependency thật chưa sẵn sàng, phải ghi rõ là chưa hoàn thành thay vì dựng mock.
- Benchmark chỉ hợp lệ khi chạy qua implementation thật hoặc một baseline thật được nêu rõ nguồn/model.
- Prototype chỉ được xem là đạt khi có đường chạy thật end-to-end hoặc từng module thật được đo riêng.

Nếu cần làm nhanh, hãy làm scope nhỏ hơn nhưng thật.

