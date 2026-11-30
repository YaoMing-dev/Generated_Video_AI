# Hướng dẫn cho agent (Antigravity)

Project này là controller cho pipeline: **Gemini API viết và QC content → Google Flow tạo video → Gemini QC video**.

- Phần content và QC do Python CLI làm (`python -m gfa ...`). Agent **không** tự viết kịch bản.
- Agent chỉ lo phần trình duyệt trên Google Flow, làm theo `.agent/workflows/flow-render.md`.
- Muốn biết việc tiếp theo thì luôn hỏi `python -m gfa next`. Kết quả trả về dạng JSON.
- Không nhập mật khẩu, không vượt CAPTCHA, không mua credit. Gặp những thứ này thì dừng và báo người dùng.
- Không sửa code trong `gfa/` trừ khi người dùng yêu cầu.
