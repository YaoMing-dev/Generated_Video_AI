# gemini-flow-agent

Bộ điều khiển nội bộ: **Gemini viết content → QC tự động → bạn duyệt → agent Antigravity render trên Google Flow → Gemini QC video → ghép file.**

```
brief.yaml ─► gfa new ─► Gemini viết ─► QC (7 tiêu chí) ─► sửa (≤3 vòng) ─► script.md
                                                                        │ gfa approve
Antigravity agent ◄──── gfa next (JSON: prompt, tỉ lệ khung) ◄──────────┘
   │ mở Flow, dán prompt, generate, tải MP4
   └──► gfa done N --file latest ─► gfa qc-video ─► đạt: done / lỗi: render lại bằng prompt đã sửa
                                                          └─► gfa report --merge ─► final.mp4
```

## Chạy nhanh (Windows)

1. Cài [Python 3.10+](https://www.python.org/downloads/). Khi cài nhớ tick **Add python.exe to PATH**.
2. Tải repo về (Code → Download ZIP rồi giải nén, hoặc `git clone`).
3. Bấm đúp **`start.bat`**. Lần đầu sẽ mất 1–2 phút để cài thư viện, sau đó trình duyệt tự mở app.
4. Làm theo màn hình setup: chọn chỗ lưu, đăng nhập Google, dán Gemini API key (lấy free ở aistudio.google.com/apikey).

Cần có Chrome hoặc Edge trên máy để đăng nhập Google.

## Cài đặt thủ công

```powershell
pip install -r requirements.txt
```

## Chạy giao diện web

```powershell
python -m gfa web
```

Trình duyệt sẽ mở `http://127.0.0.1:8765`. Lần đầu mở, app bắt buộc setup theo 3 bước, xong bước trước mới qua được bước sau:

1. **Chọn chỗ lưu dữ liệu.** Kịch bản, video, thư viện icon và phiên đăng nhập Google đều nằm trong thư mục này.
2. **Đăng nhập Google.** App mở một cửa sổ Chrome riêng, người dùng tự đăng nhập. App chỉ kiểm tra cookie đăng nhập qua cổng debug nội bộ, không thấy mật khẩu.
3. **Gemini API key.** Key phải kiểm tra chạy được mới được lưu. Mỗi lần mở app sẽ kiểm tra lại, key bị thu hồi thì phải setup lại.

Setup xong, app tự mở trang **Hướng dẫn & checklist**. Checklist tự đánh dấu theo tiến độ thật. Nếu sau này bị đăng xuất hoặc key hỏng, app chặn tạo video và đưa người dùng về lại màn hình setup.

Các mục trong web: Hướng dẫn & checklist · Tạo video mới · Dự án · Thư viện icon (kéo thả SVG/PNG..., copy mã SVG, copy link, tải về) · Tài khoản & API · Cài đặt.

Web chỉ nghe trên 127.0.0.1, chặn Host lạ, và mọi lệnh ghi đều phải có header `X-GFA`, để trang web khác không gọi trộm được.

Muốn ghép thành 1 file thì cài thêm ffmpeg: `winget install ffmpeg`.

## Dùng với Antigravity

1. Mở thư mục này trong Antigravity.
2. Tự đăng nhập Google Flow trong trình duyệt của Antigravity (agent sẽ không đăng nhập hộ).
3. Trong khung chat của agent, gõ **`/make-video`** (cả quy trình) hoặc **`/flow-render`** (chỉ phần render cho run đã duyệt).

Agent đọc `AGENTS.md` và các file trong `.agent/workflows/`. Mọi trạng thái nằm trong `runs/<run_id>/state.json`, nên nếu agent dừng giữa chừng thì cứ gọi lại `/flow-render` là chạy tiếp.

## Lệnh tay

| Lệnh | Việc |
|---|---|
| `python -m gfa new brief.yaml` | Viết + QC content, tạo run (`--auto-approve` để bỏ bước duyệt) |
| `python -m gfa approve [run]` | Duyệt (`--force` sau khi sửa tay `script.json`) |
| `python -m gfa next [run]` | Lấy cảnh cần render (JSON cho agent) |
| `python -m gfa done 2 [run] --file latest` | Nhận video mới nhất trong Downloads cho cảnh 2 |
| `python -m gfa fail 2 [run] --reason "..." [--new-prompt "..."]` | Báo lỗi, đưa cảnh về hàng chờ |
| `python -m gfa qc-video [run]` | Gemini xem clip và chấm, clip lỗi thì đưa về render lại |
| `python -m gfa status [run]` / `list` | Xem tiến độ |
| `python -m gfa report [run] --merge` | Báo cáo + ghép `final.mp4` |

`[run]` bỏ trống thì mặc định lấy run mới nhất.

## Cấu trúc một run

```
runs/20261130-180000-mot-ngay-cua-co-meo/
  brief.yaml       script.json   script.md   qc_content.json
  state.json       videos/scene_01_try1.mp4 ...
  report.md        concat.txt    final.mp4
```

## Tuỳ chỉnh
- Giọng văn, cách viết prompt, tiêu chí QC: sửa trong `gfa/prompts.py`.
- Kiểm tra cứng không cần LLM (số cảnh, độ dài prompt, từ cấm): `hard_checks` trong `gfa/content.py`.
- Ngưỡng điểm, số vòng sửa, số lần render lại: chỉnh trong `.env`.

## Lưu ý
- Dùng Gemini API ở gói free sẽ có giới hạn số request/phút. Code đã tự retry khi bị 429.
- Tự động hoá giao diện web Flow có rủi ro: Google đổi giao diện thì agent phải tự thích nghi, và chạy dày có thể bị giới hạn. Nên dùng tài khoản phụ và làm tuần tự.
- QC video upload clip lên Gemini File API. File sẽ bị xoá ngay sau khi chấm.
