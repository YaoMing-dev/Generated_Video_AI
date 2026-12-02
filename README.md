# Gemini Flow Studio

App chạy trên máy tính của bạn để làm video ngắn bằng AI:

**Gemini viết kịch bản → tự kiểm tra chất lượng → bạn duyệt → render từng cảnh trên Google Flow → Gemini chấm từng clip → ghép thành video hoàn chỉnh.**

Mọi thứ chạy cục bộ trên máy bạn, dùng tài khoản Google và API key của chính bạn.

## ⬇ [Tải bản mới nhất cho Windows (.zip)](https://github.com/YaoMing-dev/Generated_Video_AI/releases/latest/download/GeminiFlowStudio-windows.zip)

Giải nén, bấm đúp **`GeminiFlowStudio.exe`** là chạy. **Không cần cài Python, không cần build.**

> Tải ở link trên hoặc ở mục **Releases** bên phải trang. **Đừng** bấm nút xanh *Code → Download ZIP*: nút đó chỉ có source code, không có file exe.

---

## Mục lục
1. [Cần chuẩn bị gì](#1-cần-chuẩn-bị-gì)
2. [Cài đặt và mở app](#2-cài-đặt-và-mở-app)
3. [Setup lần đầu (bắt buộc)](#3-setup-lần-đầu-bắt-buộc)
4. [Làm video đầu tiên](#4-làm-video-đầu-tiên)
5. [Các mục trong app](#5-các-mục-trong-app)
6. [Lỗi thường gặp](#6-lỗi-thường-gặp)
7. [Báo lỗi cho người phát triển](#7-báo-lỗi-cho-người-phát-triển)
8. [Dành cho người dùng nâng cao](#8-dành-cho-người-dùng-nâng-cao)

---

## 1. Cần chuẩn bị gì

| Thứ cần có | Ghi chú |
|---|---|
| Máy Windows 10/11 | |
| **Google Chrome** hoặc **Microsoft Edge** | Dùng để đăng nhập Google |
| **Tài khoản Google** dùng được [Google Flow](https://labs.google/fx/tools/flow) | Flow dùng credit của tài khoản. Nên dùng tài khoản phụ |
| **Gemini API key** | Lấy miễn phí, hướng dẫn ở [bước 3.3](#33-kết-nối-gemini-api-key) |
| *(Tuỳ chọn)* ffmpeg | Chỉ cần nếu muốn app tự ghép các cảnh thành 1 video |

---

## 2. Cài đặt và mở app

1. Tải file [**GeminiFlowStudio-windows.zip**](https://github.com/YaoMing-dev/Generated_Video_AI/releases/latest/download/GeminiFlowStudio-windows.zip).
2. Chuột phải vào file ZIP, chọn **Extract All...** để giải nén, ví dụ ra `D:\GeminiFlowStudio`.
   Phải giải nén ra thư mục; bấm đúp chạy thẳng trong file ZIP sẽ không được.
3. Mở thư mục `GeminiFlowStudio`, **bấm đúp `GeminiFlowStudio.exe`**.
   - App mở trong vài giây, trình duyệt tự vào `http://127.0.0.1:8765`.
4. **Không tắt cửa sổ đen** trong lúc dùng app. Tắt cửa sổ đó là tắt app.

Những lần sau chỉ cần bấm đúp `GeminiFlowStudio.exe`. Bấm thêm lần nữa trong lúc app đang chạy thì nó chỉ mở lại trang web.

**Cập nhật bản mới:** tải ZIP mới, giải nén đè lên thư mục cũ. Dữ liệu (dự án, icon, phiên đăng nhập) nằm ở thư mục lưu bạn chọn, còn cài đặt và API key nằm trong file `.env` cạnh file exe. Giải nén đè lên thư mục cũ thì cả hai đều được giữ nguyên.

> Nếu Windows hiện cảnh báo **"Windows protected your PC"**, bấm **More info** rồi **Run anyway**. Cảnh báo này hiện vì app chưa mua chứng chỉ ký số, không phải virus.

---

## 3. Setup lần đầu (bắt buộc)

Lần đầu mở, app hiện màn hình setup gồm 3 bước. **Chưa xong cả 3 bước thì chưa dùng được app**, và phải xong bước trước mới qua được bước sau.

### 3.1. Chọn nơi lưu dữ liệu

Đây là thư mục chứa toàn bộ dữ liệu của app: kịch bản, video, thư viện icon và phiên đăng nhập Google.

1. Giữ đường dẫn gợi ý sẵn (`Documents\GeminiFlowStudio`), hoặc bấm **Chọn thư mục...** để chọn chỗ khác.
2. Nên chọn ổ còn nhiều dung lượng, vì video chiếm khá nhiều chỗ.
3. Bấm **Lưu và tiếp tục**.

App tự tạo các thư mục `runs`, `icons`, `browser-profile` bên trong.

### 3.2. Đăng nhập tài khoản Google

1. Bấm **Mở cửa sổ đăng nhập**. Một cửa sổ Chrome **riêng của app** sẽ mở ra trang đăng nhập Google.
2. Đăng nhập như bình thường, kể cả bước xác minh 2 lớp nếu có.
3. Đăng nhập xong thì **để nguyên cửa sổ Chrome đó**, quay lại trang setup. Trang sẽ tự nhận ra và chuyển sang bước tiếp theo sau vài giây.

Một vài điều nên biết:
- Cửa sổ này tách biệt hoàn toàn với Chrome bạn dùng hằng ngày, không đụng tới tab hay tài khoản trong Chrome chính.
- **App không nhìn thấy và không lưu mật khẩu.** Bạn gõ mật khẩu thẳng vào trang của Google. App chỉ kiểm tra xem đã đăng nhập hay chưa.
- Phiên đăng nhập được lưu lại, lần sau mở app không phải đăng nhập lại.

### 3.3. Kết nối Gemini API key

1. Mở [aistudio.google.com/apikey](https://aistudio.google.com/apikey), đăng nhập Google nếu được hỏi.
2. Bấm **Create API key**, rồi copy key vừa tạo (bắt đầu bằng `AIza...`).
3. Quay lại app, dán key vào ô rồi bấm **Kiểm tra và lưu**.
   - App gọi thử Gemini bằng key này. **Key chạy được thì mới được lưu.**
   - Key sai hoặc bị khoá thì app báo lỗi và không cho đi tiếp.

Key chỉ lưu trong file `.env` ngay trong thư mục app trên máy bạn. Mỗi lần mở app sẽ kiểm tra lại key; nếu key bị thu hồi, app sẽ yêu cầu nhập key mới.

### 3.4. Hoàn tất

Xong 3 bước, bấm **Xem hướng dẫn**. App mở trang **Hướng dẫn & checklist**:
- **Checklist 8 bước** tự đánh dấu khi bạn làm xong từng việc. Mục nào chưa làm có nút **Làm ngay**.
- Phần giải thích quy trình và câu hỏi thường gặp.

> Nếu sau này bạn đăng xuất Google, xoá phiên đăng nhập hoặc key hỏng, app sẽ chặn tạo video và đưa bạn về lại màn hình setup.

---

## 4. Làm video đầu tiên

### Bước 0 (tuỳ chọn): Nhập sản phẩm
Làm video quảng bá sản phẩm thì vào **Sản phẩm → Thêm sản phẩm**:
- Điền tên, mô tả, **điểm nổi bật** (mỗi dòng 1 ý), giá, khuyến mãi, khách hàng mục tiêu, link, lưu ý.
- Bấm **Lưu và thêm ảnh**, rồi kéo thả ảnh sản phẩm (tối đa 8 ảnh, JPG/PNG/WebP). Nên dùng ảnh rõ, nền trơn, chụp vài góc.
- Bấm **Tạo video cho sản phẩm này**: form tạo video tự chọn sẵn sản phẩm và điền chủ đề.

Gemini đọc cả thông tin lẫn ảnh, mô tả đúng hình dáng sản phẩm trong prompt, và **chỉ dùng thông tin bạn nhập, không bịa tính năng hay giá**. QC chấm thêm tiêu chí "đúng sản phẩm". Trên trang dự án có sẵn ảnh sản phẩm để tải về, dùng làm ảnh tham chiếu khi tạo video trên Flow.

### Bước 1: Viết brief
Vào **Tạo video mới**, chọn sản phẩm nếu có, rồi điền:
- **Chủ đề** (bắt buộc). Ví dụ: *Một ngày của cô mèo cam làm barista ở quán cà phê Hà Nội*.
- Bấm chọn nền tảng, tỉ lệ khung (9:16 dọc hoặc 16:9 ngang), ngôn ngữ thoại.
- **Thời lượng:** bấm **10 giây** hoặc **15 giây** (mặc định), hoặc **Tuỳ chỉnh** để nhập số giây một lần. App tự chia cảnh, mỗi cảnh tối đa 8 giây (giới hạn 1 clip của Veo), ví dụ 15 giây ra 2 cảnh.
- **Nhân vật:** mô tả ngoại hình thật cụ thể để nhân vật giống nhau ở mọi cảnh. Ví dụ: *Mèo cam mập, mắt xanh lá, đeo tạp dề nâu nhỏ viền trắng*.
- Những thứ bắt buộc có hoặc cần tránh.

Bấm **Viết kịch bản**. Gemini sẽ viết kịch bản rồi tự chấm 7 tiêu chí; chưa đạt thì tự sửa, tối đa 3 vòng. Tiến trình hiện ngay bên dưới.

### Bước 2: Duyệt kịch bản
App mở trang dự án. Đọc từng cảnh gồm lời thoại, chữ trên màn hình và **prompt cho Flow**.
- Muốn sửa prompt thì sửa trực tiếp trong ô, rồi bấm **Lưu prompt**.
- Điểm QC chi tiết nằm ở mục **Kết quả QC kịch bản** cuối trang.
- Ưng rồi thì bấm **Duyệt và bắt đầu render**.

> Bước duyệt có mục đích: tránh tốn credit Flow cho kịch bản chưa ổn.

### Bước 3: Render từng cảnh trên Flow
Với mỗi cảnh:
1. Bấm **Bắt đầu render**. App tự copy prompt và mở Google Flow trong cửa sổ Chrome của app (đã đăng nhập sẵn).
2. Trên Flow: chọn **Text to Video**, chọn đúng tỉ lệ khung, dán prompt (Ctrl+V) rồi bấm **Generate**.
3. Chờ clip tạo xong (thường 1–3 phút), rồi **tải clip về** dạng MP4.
4. Quay lại app, bấm **Lấy video vừa tải**. App tự tìm file MP4 mới nhất trong thư mục Downloads.
   - Không tìm thấy thì bấm **Chọn file** để chọn clip bằng tay.
   - Flow báo lỗi (bị chặn prompt, hết credit...) thì bấm **Báo lỗi**, có thể sửa prompt rồi thử lại.

### Bước 4: QC video
Khi có clip, bấm **Gemini QC video**. Gemini xem từng clip và chấm 3 tiêu chí: khớp prompt, chất lượng hình, nhất quán nhân vật.
- **Đạt:** cảnh chuyển sang "Đạt".
- **Chưa đạt:** cảnh quay lại hàng chờ, kèm prompt đã được sửa để render lại.
- Bạn cũng có thể tự **Duyệt tay** hoặc bấm **Render lại** nếu không ưng.

### Bước 5: Xuất video
Khi mọi cảnh đều "Đạt":
- Bấm **Ghép video** để ra file `final.mp4`, rồi **Tải final.mp4**. Cần cài ffmpeg, xem [mục 6](#6-lỗi-thường-gặp).
- Caption và hashtag gợi ý nằm ở mục **Nhân vật, caption, hashtag**, có nút copy.

---

## 5. Các mục trong app

| Mục | Dùng để |
|---|---|
| **Hướng dẫn & checklist** | Xem tiến độ, checklist và hướng dẫn |
| **Tạo video mới** | Nhập brief, chọn sản phẩm (nếu có), cho Gemini viết kịch bản |
| **Sản phẩm** | Lưu thông tin và ảnh sản phẩm để dùng lại cho nhiều video |
| **Dự án** | Danh sách mọi video đã tạo, mở ra để duyệt, render, QC, xuất |
| **Thư viện icon** | Kho icon dùng chung: kéo thả file SVG, PNG, WebP, JPG, GIF, ICO vào. Mỗi icon có nút copy mã SVG, copy link, tải về, xoá |
| **Tài khoản & API** | Xem trạng thái đăng nhập Google, đăng xuất hoặc đổi tài khoản, thay hoặc kiểm tra lại API key |
| **Cài đặt** | Đổi nơi lưu, chọn model Gemini, điểm QC tối thiểu, số lần render lại, thư mục tải về, trình duyệt |

Dữ liệu nằm trong thư mục bạn chọn ở bước setup:
```
<thư mục lưu>\
  runs\<mã dự án>\     kịch bản, điểm QC, videos\, final.mp4
  products\            thông tin và ảnh sản phẩm
  icons\               thư viện icon
  browser-profile\     phiên đăng nhập Google của cửa sổ app
```

---

## 6. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Bấm exe mà không thấy gì / bị antivirus chặn | Kiểm tra đã giải nén chưa. Nếu antivirus xoá file, thêm thư mục app vào danh sách cho phép rồi giải nén lại |
| Trình duyệt không tự mở | Tự mở `http://127.0.0.1:8765` |
| Google báo **"Trình duyệt này có thể không an toàn"** | Đóng cửa sổ đăng nhập rồi bấm lại. Nếu vẫn bị: vào **Cài đặt**, đổi trình duyệt sang Edge (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`), rồi đăng nhập lại |
| Đã đăng nhập mà setup **vẫn báo chưa đăng nhập** | Giữ cửa sổ Chrome của app đang mở, bấm **Kiểm tra lại**. Nếu vẫn không được, vào **Tài khoản & API** và bấm **Xoá phiên** rồi đăng nhập lại |
| API key bị từ chối | Tạo key mới ở AI Studio, copy đủ toàn bộ key, không dư dấu cách |
| Viết kịch bản chậm hoặc báo lỗi 429 | Gói free của Gemini giới hạn số lần gọi mỗi phút. App tự thử lại, cứ chờ |
| **Lấy video vừa tải** báo không thấy file | Chờ tải xong hẳn (không còn file `.crdownload`), hoặc dùng **Chọn file**. Nếu Chrome lưu ở chỗ khác Downloads, sửa trong **Cài đặt → Thư mục tải về** |
| **Ghép video** báo thiếu ffmpeg | Mở PowerShell, chạy `winget install ffmpeg`, rồi tắt và mở lại app |
| Cổng 8765 đang bị dùng | Có thể app đang chạy ở cửa sổ khác. Tắt cửa sổ đen cũ rồi mở lại |

---

## 7. Báo lỗi cho người phát triển

Gặp lỗi thì gửi kèm:
1. **Ảnh chụp màn hình** trang app lúc bị lỗi.
2. **Nội dung trong cửa sổ đen** của app: bôi đen chữ rồi bấm Ctrl+C để copy, hoặc chụp màn hình cửa sổ đó.
3. Bạn đang làm tới bước nào trong [mục 4](#4-làm-video-đầu-tiên).

> **Đừng gửi API key, mật khẩu, file `.env` hay thư mục `browser-profile`** cho bất kỳ ai.

---

## 8. Dành cho người dùng nâng cao

<details>
<summary>Chạy bằng dòng lệnh, dùng với agent Antigravity, tuỳ chỉnh prompt</summary>

### Chạy từ source code (cần Python 3.10+)
```powershell
pip install -r requirements.txt
python -m gfa web
```
Hoặc bấm đúp `start.bat` (tự tạo môi trường và cài thư viện).

### Phát hành bản exe mới
Mỗi lần push lên nhánh `main` (trừ khi chỉ sửa file `.md`), GitHub Actions tự build và đăng release mới kèm file ZIP (`.github/workflows/release.yml`). Build tay trên máy: `pip install pyinstaller` rồi `python build.py`, file ra ở `dist/`.

### Dùng với agent Antigravity
1. Mở thư mục app trong Antigravity.
2. Tự đăng nhập Google Flow trong trình duyệt của Antigravity. Agent không đăng nhập hộ.
3. Trong khung chat của agent, gõ `/make-video` (cả quy trình) hoặc `/flow-render` (chỉ phần render cho dự án đã duyệt).

Agent đọc `AGENTS.md` và các file trong `.agent/workflows/`. Trang dự án trên web tự cập nhật theo tiến độ của agent.

### Lệnh CLI
| Lệnh | Việc |
|---|---|
| `python -m gfa new brief.yaml` | Viết và QC kịch bản, tạo dự án (`--auto-approve` để bỏ bước duyệt) |
| `python -m gfa approve [run]` | Duyệt (`--force` nếu QC chưa đạt) |
| `python -m gfa next [run]` | Lấy cảnh cần render (JSON) |
| `python -m gfa done 2 [run] --file latest` | Nhận video mới nhất trong Downloads cho cảnh 2 |
| `python -m gfa fail 2 [run] --reason "..."` | Báo lỗi render |
| `python -m gfa qc-video [run]` | Gemini chấm clip |
| `python -m gfa status [run]` / `list` | Xem tiến độ |
| `python -m gfa report [run] --merge` | Báo cáo và ghép `final.mp4` |

`[run]` bỏ trống thì lấy dự án mới nhất.

### Tuỳ chỉnh
- Giọng văn, cách viết prompt cho Veo, tiêu chí QC: `gfa/prompts.py`.
- Kiểm tra cứng không cần AI (số cảnh, độ dài prompt, từ cấm): hàm `hard_checks` trong `gfa/content.py`.
- Ngưỡng điểm, số vòng sửa, số lần render lại: trang **Cài đặt** hoặc file `.env` (xem mẫu ở `.env.example`).

### Bảo mật
Web chỉ nghe trên `127.0.0.1`, chặn Host lạ, và mọi lệnh ghi phải có header `X-GFA`, nên trang web khác không gọi trộm được app. Clip gửi lên Gemini để QC sẽ bị xoá ngay sau khi chấm.

</details>
