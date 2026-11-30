---
description: Render toàn bộ cảnh của một run trên Google Flow, tải video về và báo lại cho controller
---

# Workflow: flow-render

Bạn là agent điều khiển trình duyệt. Python CLI `gfa` là nguồn sự thật duy nhất về việc cần làm.
Luôn chạy lệnh từ thư mục gốc project. Đừng tự sửa `runs/*/state.json`.

## Vòng lặp

1. Chạy `python -m gfa next` (thêm run_id nếu người dùng chỉ định) và đọc JSON trả về.
2. Theo `action`:
   - `wait` → báo `reason` cho người dùng rồi **dừng**.
   - `qc` → chạy `python -m gfa qc-video`, xong quay lại bước 1.
   - `finished` → chạy `python -m gfa report --merge`, gửi tóm tắt cho người dùng rồi **dừng**.
   - `render` → làm phần "Render 1 cảnh" bên dưới, xong quay lại bước 1.

## Render 1 cảnh (trong trình duyệt)

1. Mở `https://labs.google/fx/tools/flow`. Nếu chưa đăng nhập thì **dừng và nhờ người dùng tự đăng nhập**.
2. Mở project đang dùng cho run này. Lần đầu thì tạo project mới, đặt tên đúng bằng `run_id`.
3. Chọn chế độ **Text to Video**. Đặt tỉ lệ khung theo `aspect_ratio`, chọn model Veo mặc định rẻ nhất (Fast) trừ khi người dùng dặn khác, số output = 1.
4. Dán **nguyên văn** `prompt` vào ô nhập. Không sửa, không dịch.
5. Bấm Generate, chờ tới khi clip hiện ra (thường 1–3 phút). Kiểm tra lại mỗi 20–30 giây, không bấm Generate lần nữa.
6. Nếu Flow báo lỗi (bị chặn prompt, hết credit, lỗi server):
   - Chạy lệnh `on_error` trong JSON, điền lý do vào.
   - Nếu là **hết credit** hoặc **CAPTCHA/xác minh** → báo người dùng rồi **dừng hẳn**.
   - Nếu prompt bị chặn → có thể truyền thêm `--new-prompt "..."` với bản viết lại an toàn hơn, giữ nguyên ý.
7. Tải clip về (menu tải xuống, chọn MP4 bản gốc/720p). Chờ file tải xong hẳn (không còn đuôi `.crdownload`).
8. Chạy lệnh `after_download` trong JSON (`python -m gfa done <scene> <run> --file latest`).
   Nếu lệnh báo không thấy file thì tìm file .mp4 vừa tải và truyền `--file "<đường dẫn>"`.

## Luật cứng
- Không nhập mật khẩu, không vượt CAPTCHA, không mua thêm credit hay nâng cấp gói.
- Không bấm xoá project hay xoá clip.
- Mỗi lần chỉ render 1 cảnh, làm tuần tự theo `next`.
- Gặp gì bất thường thì dừng lại hỏi người dùng, đừng đoán.
