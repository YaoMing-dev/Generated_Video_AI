---
description: Từ một brief, cho Gemini viết và QC content, chờ duyệt rồi render video trên Flow
---

# Workflow: make-video

1. Hỏi người dùng muốn dùng brief nào. Mặc định là `brief.yaml`, chưa có thì copy từ `brief.example.yaml` rồi hỏi chủ đề để điền vào.
2. Chạy `python -m gfa new <brief>`. Lệnh in ra `RUN_ID=...`, ghi nhớ giá trị này.
3. Mở `runs/<RUN_ID>/script.md`, tóm tắt kịch bản và điểm QC cho người dùng.
4. **Chờ người dùng duyệt.** Người dùng đồng ý thì chạy `python -m gfa approve <RUN_ID>`.
   Nếu người dùng muốn sửa: sửa `runs/<RUN_ID>/script.json` theo ý họ rồi chạy `python -m gfa approve <RUN_ID> --force`.
5. Làm tiếp theo workflow `/flow-render` với `<RUN_ID>`.
