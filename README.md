# Hệ thống ôn luyện cho sinh viên tích hợp AI

Đồ án thực tập — tốt nghiệp.
Sinh viên: Phạm Huy Hiệp — Lớp CNTT2 K24 — Trường Đại học Hải Phòng.
Giảng viên hướng dẫn: ThS. Vũ Thị Sơn.

Website cho sinh viên ôn luyện và giảng viên quản lý ngân hàng câu hỏi,
với hai nguyên tắc xuyên suốt: **mọi câu hỏi phải qua kiểm duyệt** và
**mọi câu hỏi phải khai báo nguồn gốc**.

## Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Backend | Python 3.11 + FastAPI + Uvicorn |
| CSDL | SQLite qua SQLAlchemy 2.0 (tệp `onthi.db`, không cần cài server) |
| Frontend | HTML + CSS + JavaScript thuần, không dùng framework |
| AI | Google Gemini API hoặc Groq API (gói miễn phí), kèm chế độ ngoại tuyến dự phòng |

## Chạy lần đầu

```
py -3.11 -m pip install -r requirements.txt
cd backend
py -3.11 seed.py
py -3.11 -m uvicorn main:app --reload
```

Mở trình duyệt vào `http://127.0.0.1:8000`.
Hoặc nhấp đúp `chay.bat` (Windows) để làm cả ba bước trên.

## Tài khoản mẫu

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Quản trị | admin | admin123 |
| Giảng viên | gv.nhuong | gv123456 |
| Giảng viên | gv.huyen | gv123456 |
| Đơn chờ phê chuẩn | gv.minh | gv123456 (chưa đăng nhập được) |
| Sinh viên | sv.hiep | sv123456 |
| Sinh viên | sv.dat | sv123456 |
| Sinh viên | sv.hoang | sv123456 (hồ sơ để trống, dùng để thử mục Thông tin cá nhân) |

Những tài khoản này chỉ có ở chế độ phát triển. Khi chạy thật
(`CHE_DO=that`) hệ thống chỉ tạo một tài khoản quản trị duy nhất với mật
khẩu lấy từ biến `ADMIN_MAT_KHAU`, không có dữ liệu mẫu nào.

## Quên mật khẩu

Hệ thống không gửi thư điện tử, nên không có liên kết đặt lại mật khẩu
qua email. Thay vào đó:

1. Người quên mật khẩu bấm **Quên mật khẩu?** ở hộp đăng nhập và gửi đơn
   kèm thông tin liên hệ.
2. Đơn hiện ở trang **Người dùng** của quản trị viên, kèm cảnh báo trên
   bảng điều khiển.
3. Quản trị viên đối chiếu, bấm **Mật khẩu** để đặt mật khẩu mới, rồi báo
   lại cho người dùng. Mọi phiên đăng nhập cũ của tài khoản đó bị thu hồi
   ngay.

Tài khoản quản trị gốc (tên đăng nhập lấy từ `ADMIN_TEN_DANG_NHAP`, mặc
định là `admin`) không bị đặt lại mật khẩu, hạ quyền hay khóa bằng đường
này — nếu không, bất kỳ quản trị viên nào cũng chiếm được tài khoản cao
nhất.

## Bật AI thật (tùy chọn)

Đặt khóa API vào tệp `.env` ở thư mục gốc rồi khởi động lại server:

```
GEMINI_API_KEY=khoa_cua_ban
```

Lấy khóa miễn phí tại Google AI Studio (`aistudio.google.com/api-keys`)
hoặc Groq (`console.groq.com`, dùng biến `GROQ_API_KEY`).

Không có khóa thì hệ thống vẫn chạy bình thường bằng thuật toán sinh câu
điền khuyết ngoại tuyến. Dù sinh bằng cách nào, câu hỏi cũng phải qua
kiểm duyệt của giảng viên.

**Trước khi nộp bài, hãy xóa khóa trong `.env`** để không lộ khóa cá nhân.

## Giao diện

Hình ảnh xuyên suốt là trang sổ học liệu có con dấu kiểm duyệt, vì kiểm
duyệt mới là điểm khác biệt của hệ thống chứ không phải việc làm trắc
nghiệm. Màu mực chàm làm nền chính; hoàng yến chỉ dùng cho điểm thưởng,
đỏ son chỉ dùng cho con dấu và thao tác xóa, xanh lá chỉ dùng cho "đã
duyệt" và "trả lời đúng" — nhìn màu là biết nghĩa. Tiêu đề và số liệu
đặt bằng Cambria, nội dung đặt bằng Segoe UI, đều có sẵn trên Windows
nên không cần tải phông từ mạng.

Hệ thống có hai tông màu sáng và tối, đổi bằng nút ☾ / ☀ ở góc trên bên
phải. Lựa chọn được lưu trong trình duyệt. Giao diện hiển thị được trên
cả máy tính và điện thoại, và tắt hiệu ứng chuyển động khi người dùng
đặt chế độ giảm chuyển động trong hệ điều hành.

Menu của mỗi vai trò được đánh số theo đúng trình tự công việc:

**Sinh viên:** 1. Học tập → 2. Tra cứu học liệu → 3. Đóng góp → Cá nhân

**Giảng viên:** Tổng quan → 1. Chuẩn bị học liệu → 2. Kiểm duyệt nội dung
→ 3. Tổ chức kiểm tra → 4. Theo dõi kết quả → Cá nhân

**Quản trị:** như giảng viên, thêm 5. Quản trị hệ thống
(Phê chuẩn tài khoản → Người dùng → Bảo trì hệ thống)

## Chức năng theo vai trò

**Sinh viên**
- Làm bài thi với đề rút ngẫu nhiên, xáo trộn câu và đáp án, đồng hồ đếm ngược
- Xem điểm, đáp án đúng và giải thích từng câu ngay sau khi nộp
- Xem lại chi tiết mọi bài đã làm trong lịch sử
- Theo dõi điểm yếu theo từng chương, tổng hợp từ mọi bài đã làm
- Đóng góp câu hỏi, báo cáo câu hỏi sai, xem bảng xếp hạng
- Cập nhật hồ sơ và đổi mật khẩu

**Giảng viên**
- Quản lý môn học và chương (thêm, sửa, xóa)
- Sinh câu hỏi tự động từ tài liệu bằng AI
- Duyệt, từ chối hoặc sửa trực tiếp câu hỏi trong hàng chờ
- Xử lý báo cáo từ người học
- Tìm kiếm, lọc, sửa, xóa câu hỏi trong ngân hàng (có phân trang)
- Tạo, sửa, xóa đề thi
- Xem phổ điểm, bảng điểm lớp, tải bảng điểm ra CSV
- Xem danh sách câu hỏi có tỷ lệ trả lời đúng thấp nhất

**Quản trị viên**
- Toàn bộ quyền của giảng viên
- Phê chuẩn hoặc từ chối đơn xin quyền giảng viên, có ghi lý do từ chối
- Tự tạo tài khoản dùng được ngay, hệ thống lưu lại ai đã tạo
- Đổi vai trò, khóa và mở khóa tài khoản
- Dọn dẹp bài làm bỏ dở và phiên đăng nhập hết hạn

Có đúng ba đường để một tài khoản có quyền giảng viên: người dùng tự đăng
ký rồi chờ phê chuẩn, quản trị tự tạo, hoặc quản trị nâng vai trò cho một
tài khoản đang có. Không có đường nào khác.

## Các quy tắc bảo đảm an toàn

Những điểm dưới đây được cài đặt ở phía máy chủ, không chỉ ẩn trên giao diện:

1. **Kiểm duyệt bắt buộc.** Câu hỏi chưa duyệt không xuất hiện trong bất
   kỳ đề thi nào. Câu do AI sinh cũng vào hàng chờ như mọi câu hỏi khác.
2. **Bắt buộc khai báo nguồn.** Thiếu nguồn hoặc giấy phép thì máy chủ từ
   chối lưu.
3. **Tài khoản giảng viên cần phê chuẩn.** Nếu ai cũng tự tạo được tài
   khoản giảng viên thì họ tự duyệt câu hỏi và xem được đáp án. Người xin
   quyền phải khai đơn vị công tác và mã cán bộ để quản trị đối chiếu;
   thiếu một trong hai thì máy chủ không nhận đơn. Trong lúc chờ, tài
   khoản bị chặn ngay ở bước đăng nhập chứ không chỉ bị ẩn trên giao diện.
   Đơn bị từ chối thì tài khoản hạ về sinh viên, bị khóa và lưu lại lý do.
4. **Không lộ đáp án khi đang làm bài.** Dữ liệu gửi xuống trình duyệt
   hoàn toàn không chứa đáp án đúng.
5. **Kiểm soát thời gian ở máy chủ.** Mỗi bài làm có hạn nộp lưu trong
   CSDL. Nộp quá hạn vẫn được chấm nhưng không được cộng điểm thưởng.
6. **Mỗi người chỉ báo cáo một câu đúng một lần.** Ngưỡng tính theo số
   người khác nhau, nên một người không thể tự gỡ câu hỏi khỏi hệ thống.
7. **Điểm thưởng chỉ cộng một lần.** Duyệt lại câu hỏi cũ không cộng thêm.
8. **Phiên đăng nhập có hạn 24 giờ.** Đổi mật khẩu hoặc bị khóa tài khoản
   thì mọi phiên bị thu hồi ngay.
9. **Không xóa dữ liệu làm hỏng lịch sử.** Câu hỏi đã dùng trong bài thi
   không xóa được, chỉ có thể từ chối. Đề thi đã có bài nộp cũng vậy.

## Nguồn học liệu

Mỗi câu hỏi bắt buộc khai báo **nguồn** và **giấy phép** mới được lưu.
Ba tầng nguồn được chấp nhận:

1. Văn bản quy phạm pháp luật (Bộ luật Dân sự 2015, Hiến pháp 2013) — trích dẫn công khai.
2. Học liệu mở có giấy phép Creative Commons — phải ghi nguồn đúng theo giấy phép.
3. Nội dung do giảng viên, sinh viên tự biên soạn, hoặc do AI sinh từ hai nguồn trên.

Không dùng giáo trình có bản quyền của nhà xuất bản, không cào đề từ các
trang chia sẻ không rõ nguồn gốc.

## Cấu trúc thư mục

```
OnThiThongMinh/
├── backend/
│   ├── main.py          API chính, toàn bộ endpoint và logic nghiệp vụ
│   ├── models.py        10 bảng dữ liệu và quan hệ giữa chúng
│   ├── schemas.py       Kiểm tra dữ liệu đầu vào
│   ├── database.py      Kết nối SQLite, tự bổ sung cột khi nâng cấp
│   ├── security.py      Băm mật khẩu PBKDF2, phiên có hạn, phân quyền
│   ├── ai_service.py    Gọi Gemini/Groq + thuật toán dự phòng ngoại tuyến
│   ├── seed.py          Nhập dữ liệu mẫu
│   └── kiem_thu.py      Bộ kiểm thử tự động, 137 trường hợp
├── frontend/
│   ├── index.html       Giao diện một trang
│   ├── style.css        Định dạng, hai tông màu sáng và tối
│   └── app.js           Logic phía trình duyệt
├── anh_man_hinh/        33 ảnh chụp các chức năng, dùng cho báo cáo
├── .env                 Khóa API (xóa khóa trước khi nộp bài)
├── requirements.txt
├── chay.bat
└── onthi.db             Tự sinh sau khi chạy seed.py
```

## Dữ liệu mẫu

2 môn học, 7 chương, 40 câu hỏi (37 đã duyệt, 3 chờ duyệt), 4 đề thi,
3 bài thi đã nộp và 1 đơn xin quyền giảng viên đang chờ, để các trang
thống kê và phê chuẩn có số liệu thật ngay từ đầu.

Môn Pháp luật đại cương lấy nội dung từ Bộ luật Dân sự 2015 và Hiến pháp
2013. Môn Đại số tuyến tính do nhóm tác giả tự biên soạn.

## Kiểm thử

Bộ kiểm thử tự động gồm **137 trường hợp** trên 17 nhóm chức năng: xác
thực, phân quyền, phân trang, kiểm tra dữ liệu đầu vào, kiểm duyệt, điểm
thưởng, sửa xóa nội dung, mô-đun AI, đề thi, chấm điểm, xem lại bài, báo
cáo câu hỏi, thống kê, quản trị, hồ sơ, giao diện và cổng phê chuẩn tài
khoản giảng viên.

Mở hai cửa sổ dòng lệnh:

```
cd backend
py -3.11 -m uvicorn main:app --port 8077
```

```
cd backend
py -3.11 kiem_thu.py
```

Bộ kiểm thử chạy lại nhiều lần vẫn cho cùng kết quả.

## Triển khai công khai (Render + Vercel)

Bản chạy trên máy cá nhân dùng SQLite và có sẵn dữ liệu mẫu. Khi mở cho
người ngoài dùng thì **không được** mang nguyên bộ đó lên: mật khẩu của
dữ liệu mẫu nằm công khai trong mã nguồn này.

### Trước khi đẩy lên GitHub

Kiểm tra `.env` **không** nằm trong kho mã nguồn:

```
git status --short | findstr .env
```

Không thấy dòng nào là đúng — `.gitignore` đã loại nó ra. Nếu lỡ đẩy khóa
lên rồi thì phải vào Google AI Studio thu hồi khóa đó và tạo khóa mới;
xóa khỏi lịch sử Git thôi là không đủ, vì bot đã quét được rồi.

### Máy chủ trên Render

Đẩy mã nguồn lên GitHub, vào Render chọn **New → Blueprint** và trỏ tới
kho này. Render đọc `render.yaml` rồi tự dựng máy chủ kèm một cơ sở dữ
liệu PostgreSQL.

Vào tab **Environment** của dịch vụ, điền ba biến:

| Biến | Giá trị |
|---|---|
| `ADMIN_MAT_KHAU` | mật khẩu quản trị, từ 10 ký tự, tự đặt |
| `GEMINI_API_KEY` | khóa Gemini chung (để trống cũng chạy) |
| `NGUON_CHO_PHEP` | địa chỉ giao diện trên Vercel, ví dụ `https://on-thi.vercel.app` |

`KHOA_MA_HOA` và `DATABASE_URL` thì Render tự điền theo `render.yaml`.

Dịch vụ chạy xong, mở tab **Shell** và chạy **một lần duy nhất**:

```
cd backend && python seed.py
```

Vì `CHE_DO=that`, lệnh này chỉ tạo đúng một tài khoản quản trị và không
tạo bất kỳ dữ liệu mẫu nào. Nếu quên đặt `ADMIN_MAT_KHAU` thì nó từ chối
chạy chứ không tự đặt mật khẩu mặc định.

### Giao diện trên Vercel

Sửa `frontend/cau-hinh.js`, điền địa chỉ máy chủ Render (không có dấu
gạch chéo ở cuối):

```js
window.CAU_HINH = {
  DIA_CHI_API: 'https://on-thi-api.onrender.com',
};
```

Đẩy lên GitHub, rồi nhập kho này vào Vercel. `vercel.json` đã khai báo
chỉ phục vụ thư mục `frontend` nên không cần cấu hình thêm.

Hai địa chỉ phải khớp nhau: `NGUON_CHO_PHEP` bên Render là địa chỉ
Vercel, còn `DIA_CHI_API` bên Vercel là địa chỉ Render. Lệch một bên là
trình duyệt chặn mọi lời gọi.

### Những giới hạn cần biết

Gói miễn phí của Render cho máy chủ ngủ sau một thời gian không ai dùng,
nên lần truy cập đầu sau khi ngủ sẽ chờ khoảng nửa phút. Cơ sở dữ liệu
PostgreSQL miễn phí cũng có hạn sử dụng, hết hạn thì phải tạo lại hoặc
chuyển sang gói trả phí.

Khóa Gemini chung bị giới hạn hai tầng: mỗi người 5 lượt một giờ, và
toàn hệ thống 200 lượt một ngày. Người dùng tự thêm khóa riêng thì không
bị giới hạn. Chỉnh hai con số này bằng `GIOI_HAN_LUOT_MOI_GIO` và
`GIOI_HAN_CHUNG_MOI_NGAY`.

### Những việc chưa làm

Hệ thống chưa xác minh địa chỉ email khi đăng ký, chưa có chức năng quên
mật khẩu, và chưa có công cụ sao lưu tự động. Nếu mở cho đông người dùng
thật thì nên bổ sung trước.

## Nâng cấp từ bản cũ

Nếu đã có tệp `onthi.db` từ phiên bản trước, hệ thống tự thêm các cột mới
khi khởi động, không mất dữ liệu. Muốn làm lại từ đầu thì xóa `onthi.db`
rồi chạy lại `seed.py`.
