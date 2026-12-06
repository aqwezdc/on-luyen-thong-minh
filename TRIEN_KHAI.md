# Đưa hệ thống lên chạy thật

Kiến trúc khi chạy thật:

```
  Người dùng  →  Vercel (giao diện)  →  Render (máy chủ API)  →  PostgreSQL
                 frontend/              backend/                 trên Render
```

> **Có thể bỏ Vercel.** Máy chủ trên Render đã tự phục vụ luôn giao diện.
> Nếu sát giờ thuyết trình mà Vercel trục trặc, chỉ cần địa chỉ Render là
> web chạy đầy đủ. Vercel cho tốc độ tải nhanh hơn và một tên miền đẹp hơn,
> chỉ vậy thôi.

---

## Bước 0 — Dọn dữ liệu trên máy mình (làm trước, chỉ một lần)

```bat
cd backend
py -3.11 noi_dung.py xuat
```

Lệnh này ghi ra `noi_dung.json` ở thư mục gốc, chứa môn học, chương và các
câu hỏi **đã duyệt** — không có tài khoản, mật khẩu, bài làm hay điểm của
ai. Mở tệp đó ra xem một lượt và **xoá các câu thử nghiệm, câu gõ nhầm,
câu chưa ghi nguồn**. Xem nhanh bằng:

```bat
py -3.11 noi_dung.py xem
```

Sau đó dọn CSDL trên máy mình (tuỳ chọn — chỉ làm nếu muốn máy mình cũng
sạch; không ảnh hưởng tới bản chạy thật):

```bat
py -3.11 don_de_chay_that.py
```

Công cụ này giữ môn học, chương, câu hỏi đã duyệt; xoá mọi tài khoản, đề
thi, bài làm, điểm, báo cáo, bộ nhớ AI, lịch sử; rồi tạo lại ba tài khoản
mới với mật khẩu ngẫu nhiên mạnh. **Chép ba mật khẩu đó lại ngay** — nó
chỉ in ra một lần.

---

## Bước 1 — Đẩy mã nguồn lên GitHub

```bat
cd C:\Users\admin\Downloads\OnThiThongMinh
git init
git add .
git status
```

**Dừng lại đọc kỹ kết quả `git status`.** Trong danh sách **không được có**
`.env` và không được có `onthi.db`. Nếu thấy một trong hai, dừng lại —
`.gitignore` có vấn đề. `.env` chứa khoá Gemini thật: đẩy lên kho công khai
thì trong vài phút sẽ có bot quét được và dùng hết hạn mức.

```bat
git commit -m "He thong on luyen tich hop AI"
git branch -M main
git remote add origin https://github.com/<ten-cua-ban>/on-thi-thong-minh.git
git push -u origin main
```

---

## Bước 2 — Máy chủ trên Render

1. Vào <https://render.com>, đăng nhập bằng GitHub.
2. **New → Blueprint**, chọn kho vừa đẩy lên. Render đọc `render.yaml` và
   tự dựng cả máy chủ lẫn PostgreSQL.
3. Vào dịch vụ `on-thi-api` → tab **Environment**, điền ba biến:

   | Biến | Giá trị |
   |---|---|
   | `ADMIN_MAT_KHAU` | mật khẩu quản trị, **từ 10 ký tự**, tự đặt |
   | `GEMINI_API_KEY` | khoá Gemini (để trống thì trợ giảng chạy chế độ ngoại tuyến) |
   | `NGUON_CHO_PHEP` | địa chỉ Vercel, điền ở bước 3 — tạm để trống |

   `KHOA_MA_HOA` và `DATABASE_URL` Render tự điền, không đụng vào.

4. Đợi build xong, mở tab **Shell** của dịch vụ và chạy một lần:

   ```bash
   cd backend
   python seed.py
   python noi_dung.py nap
   ```

   Lệnh đầu tạo tài khoản quản trị (vì `CHE_DO=that` nên nó **không** tạo
   tài khoản hay câu hỏi mẫu nào). Lệnh sau nạp ngân hàng câu hỏi.

5. Mở `https://<ten-dich-vu>.onrender.com` — web phải chạy được ngay.

---

## Bước 3 — Giao diện trên Vercel

1. Vào <https://vercel.com>, **Add New → Project**, chọn cùng kho đó.
2. Framework để **Other**. Các ô Build Command / Output Directory cứ để
   nguyên — `vercel.json` đã khai `outputDirectory: frontend`.
3. Deploy. Lấy địa chỉ, ví dụ `https://on-thi.vercel.app`.
4. Mở `frontend/cau-hinh.js`, điền địa chỉ Render vào (**không có dấu gạch
   chéo ở cuối**):

   ```js
   window.CAU_HINH = {
     DIA_CHI_API: 'https://on-thi-api.onrender.com',
   };
   ```

   Commit và push — Vercel tự triển khai lại.
5. Quay lại Render → Environment → đặt
   `NGUON_CHO_PHEP=https://on-thi.vercel.app` rồi lưu. Thiếu bước này thì
   trình duyệt chặn mọi lời gọi vì khác tên miền, và web sẽ trắng dữ liệu.

---

## Bước 4 — Kiểm tra trước khi thuyết trình

- [ ] Mở địa chỉ Vercel ở cửa sổ ẩn danh — trang khách hiện đầy đủ
- [ ] Đăng ký một tài khoản sinh viên mới, đăng nhập được
- [ ] Vào thi một đề, nộp bài, xem lại kết quả
- [ ] Hỏi trợ giảng AI một câu — có chữ chạy ra trong khoảng 3–5 giây,
      **tiếng Việt hiển thị đúng dấu**
- [ ] Tải lại trang, mở lại trợ giảng — lịch sử trò chuyện còn nguyên
- [ ] Đăng nhập quản trị, xem được danh sách người dùng
- [ ] Mở trên điện thoại, không có thanh cuộn ngang

---

## Ba điều phải biết về bản miễn phí của Render

1. **Máy chủ ngủ sau 15 phút không ai dùng.** Lần gọi đầu sau khi ngủ mất
   khoảng **50 giây** mới dậy. Trước buổi thuyết trình **15 phút, hãy mở
   trang một lần** để đánh thức nó. Đang trình bày mà màn hình quay vòng
   gần một phút thì rất khó chịu.
2. **PostgreSQL miễn phí có hạn sử dụng.** Render sẽ gửi thư báo trước khi
   hết. Hết hạn là mất dữ liệu, nên thỉnh thoảng chạy lại
   `py -3.11 noi_dung.py xuat` để giữ một bản ngân hàng câu hỏi trên máy.
3. **Hạn mức AI.** Hệ thống chặn mỗi người 5 lượt hỏi AI mỗi giờ và toàn hệ
   thống 200 lượt mỗi ngày trên khoá chung. Ai muốn dùng thoải mái thì tự
   dán khoá Gemini riêng ở mục Thông tin cá nhân — khoá được mã hoá trước
   khi lưu và không bao giờ trả ngược về trình duyệt. Đổi hai con số này
   bằng biến `GIOI_HAN_LUOT_MOI_GIO` và `GIOI_HAN_CHUNG_MOI_NGAY`.

---

## Khi có sự cố

| Hiện tượng | Nguyên nhân thường gặp |
|---|---|
| Web trắng, không có dữ liệu | Thiếu `NGUON_CHO_PHEP`, hoặc `DIA_CHI_API` sai / có dấu `/` ở cuối |
| Đăng nhập báo sai mật khẩu | Chưa chạy `python seed.py` trên Shell của Render |
| Vào thi báo không có đề | Chưa chạy `python noi_dung.py nap`, hoặc chưa tạo đề thi |
| Trợ giảng báo "đang bận" | Chạy `python kiem_ai.py` để biết khoá hỏng, hết hạn mức, hay Google quá tải |
| Chữ tiếng Việt thành ký tự lạ | Chạy lại máy chủ — nó tự sửa bộ nhớ đệm khi khởi động |
| Lần đầu vào rất lâu | Render đang đánh thức máy chủ, xem mục trên |
