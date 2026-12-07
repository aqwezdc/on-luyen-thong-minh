/* ==================================================================
   Hệ thống ôn luyện cho sinh viên tích hợp AI
   Giao diện phía trình duyệt
   ================================================================== */

/* Dia chi may chu API.

   Khi giao dien va may chu nam chung mot noi (chay tren may ca nhan,
   hoac FastAPI tu phuc vu luon thu muc frontend) thi de trong la dung:
   trinh duyet goi ve chinh ten mien dang mo.

   Khi tach doi - vi du giao dien dat tren Vercel, may chu dat tren
   Render - thi phai chi ro may chu nam o dau. Sua tep cau-hinh.js canh
   ben, khong sua tep nay, de moi lan cap nhat ma nguon khong ghi de
   mat cau hinh rieng cua tung noi trien khai. */
const API = (window.CAU_HINH && window.CAU_HINH.DIA_CHI_API) || '';
let token = '';
let toi = null;
let dsMon = [];
let baiHienTai = null;
let boDem = null;
let trangCauHoi = 1;
let soTrangCauHoi = 1;
let thongKeHienTai = null;
// Bang chuyen gioi thieu o trang cong khai
let bcSo = 0;             // trang dang hien
let bcHen = null;         // bo dem tu chuyen
const BC_GIAY = 6;        // giay moi trang

/* Hai hinh con mat, ve bang SVG chu khong dung emoji.

   Emoji 👁 va 🙈 moi he dieu hanh ve mot kieu va moi kieu mot co: tren
   Windows con khi to hon han con mat nen o nhap bi giat mot cai moi lan
   bam. SVG thi o dau cung dung mot net, dung mot co, va an theo mau chu
   cua tong dang dung. */
const MAT_MO = '<svg viewBox="0 0 20 20" width="17" height="17" fill="none" '
  + 'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
  + 'stroke-linejoin="round" aria-hidden="true">'
  + '<path d="M1.5 10S4.6 4.5 10 4.5 18.5 10 18.5 10 15.4 15.5 10 15.5 1.5 10 1.5 10Z"/>'
  + '<circle cx="10" cy="10" r="2.6"/></svg>';
const MAT_NHAM = '<svg viewBox="0 0 20 20" width="17" height="17" fill="none" '
  + 'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
  + 'stroke-linejoin="round" aria-hidden="true">'
  + '<path d="M1.5 10S4.6 4.5 10 4.5 18.5 10 18.5 10 15.4 15.5 10 15.5 1.5 10 1.5 10Z"/>'
  + '<circle cx="10" cy="10" r="2.6"/><path d="M3.5 16.5 16.5 3.5"/></svg>';


const GIAY_PHEP = [
  'Văn bản quy phạm pháp luật - trích dẫn công khai',
  'Tự biên soạn - CC BY 4.0',
  'CC BY 4.0',
  'CC BY-NC-SA 4.0',
  'CC BY-SA 4.0',
  'Được tác giả cho phép sử dụng',
];

/* ---------------- lưu trữ cục bộ an toàn ---------------- */
function luu(khoa, gia_tri) {
  try { localStorage.setItem(khoa, gia_tri); } catch (e) { /* bỏ qua */ }
}
function doc(khoa) {
  try { return localStorage.getItem(khoa); } catch (e) { return null; }
}
function xoaLuuTru() {
  try { localStorage.clear(); } catch (e) { /* bỏ qua */ }
}

/* ---------------- tông màu sáng / tối ---------------- */
function apTong(tong) {
  document.documentElement.setAttribute('data-theme', tong);
  const ky = tong === 'dark' ? '☀' : '☾';
  ['nutTong', 'nutTongDN'].forEach(id => {
    const n = document.getElementById(id);
    if (n) n.textContent = ky;
  });
}
function doiTong() {
  const hienTai = document.documentElement.getAttribute('data-theme');
  const moi = hienTai === 'dark' ? 'light' : 'dark';
  apTong(moi);
  luu('tong', moi);
}
apTong(doc('tong') === 'dark' ? 'dark' : 'light');

/* ---------------- gọi API ---------------- */
async function goi(duongDan, tuyChon = {}) {
  const dauVao = { headers: { 'Content-Type': 'application/json' }, ...tuyChon };
  // Voi FormData phai de trinh duyet tu dat Content-Type, vi no con phai
  // kem theo chuoi phan cach (boundary) ma minh khong biet truoc.
  if (tuyChon.body instanceof FormData) delete dauVao.headers['Content-Type'];
  if (token) dauVao.headers['Authorization'] = 'Bearer ' + token;
  let r;
  try {
    r = await fetch(API + duongDan, dauVao);
  } catch (e) {
    throw new Error('Không kết nối được máy chủ. Kiểm tra server còn chạy không.');
  }
  if (r.status === 401 && toi) {
    xoaLuuTru();
    baoTin('Phiên đăng nhập đã hết hạn, mời bạn đăng nhập lại.', 'y', 6);
    location.reload();
    throw new Error('Hết phiên');
  }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(doiLoi(data));
  return data;
}

/* FastAPI trả lỗi kiểm tra dữ liệu dưới dạng mảng, cần dịch sang câu dễ hiểu */
function doiLoi(data) {
  const d = data && data.detail;
  if (!d) return 'Có lỗi xảy ra, vui lòng thử lại';
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) {
    return d.map(x => {
      const truong = (x.loc || []).filter(t => t !== 'body').join('.');
      return (truong ? truong + ': ' : '') + (x.msg || '').replace('Value error, ', '');
    }).join('; ');
  }
  return 'Dữ liệu gửi lên không hợp lệ';
}

function thoat(s) {
  const d = document.createElement('div');
  d.textContent = s == null ? '' : String(s);
  return d.innerHTML;
}

function hienTB(oId, loai, noiDung, giuLai) {
  const o = document.getElementById(oId);
  if (!o) return;
  o.innerHTML = `<div class="thong-bao tb-${loai}">${noiDung}</div>`;
  if (loai === 'ok' && !giuLai) setTimeout(() => { o.innerHTML = ''; }, 5000);
}

/* ==================================================================
   THÔNG BÁO VÀ HỎI XÁC NHẬN - TỰ VẼ, KHÔNG DÙNG CỦA TRÌNH DUYỆT
   ------------------------------------------------------------------
   alert() va confirm() cua trinh duyet deo chu "127.0.0.1:8000 cho
   biet" hoac ten mien that len dau hop thoai, dung phong chu cua he
   dieu hanh, khong theo tong mau va khong tat duoc. Nhin vao la biet
   ngay trang web khong tu lo duoc phan nay. Hai ham duoi day thay han
   chung:

     baoTin(noi_dung, loai)  - dai bang nho hien o goc, tu tat
     hoiXacNhan(...)         - hop hoi Co/Khong, tra ve Promise<bool>

   hoiXacNhan tra ve Promise nen moi cho goi confirm() cu deu phai doi
   thanh `if (!await hoiXacNhan(...)) return;` trong mot ham async.
   ================================================================== */
/* Khoa / mo cuon trang theo xem con hop thoai nao dang mo khong.

   Truoc day moi cho mo hop thi tu them lop 'khoa-cuon', moi cho dong
   thi tu go ra, va moi cho lai kiem mot danh sach hop khac nhau. Chi
   can MOT loi ra khong go lop la ca trang khong cuon duoc nua - va do
   dung la viec da xay ra: dang nhap tu hop thoai thi hop bi an di
   nhung lop khoa-cuon con nguyen, nen vao he thong xong la khong lan
   chuot xuong duoc o bat ky trang dai nao.

   Gio chi mot ham nay quyet dinh, va no doc trang thai THAT cua trang
   chu khong dua vao viec moi cho tu nho go lop ra. */
function capNhatKhoaCuon() {
  const dangMo = !!document.querySelector(
    '.lop-hoi, #lopPhuDN.hien, .lop-phu.hien');
  document.body.classList.toggle('khoa-cuon', dangMo);
}

function oDaiBang() {
  let o = document.getElementById('oDaiBang');
  if (!o) {
    o = document.createElement('div');
    o.id = 'oDaiBang';
    o.setAttribute('aria-live', 'polite');
    document.body.appendChild(o);
  }
  return o;
}

/* loai: 'ok' | 'loi' | 'y' (luu y) */
function baoTin(noiDung, loai = 'ok', giay = 0) {
  const ky = { ok: '✓', loi: '!', y: 'i' }[loai] || '✓';
  const d = document.createElement('div');
  d.className = 'dai-bang db-' + loai;
  d.innerHTML = `<span class="db-ky">${ky}</span>
    <div class="db-chu">${thoat(noiDung)}</div>
    <button class="db-dong" title="Đóng">✕</button>`;
  const tat = () => {
    d.classList.add('di');
    setTimeout(() => d.remove(), 220);
  };
  d.querySelector('.db-dong').onclick = tat;
  oDaiBang().appendChild(d);
  // Loi de lau hon tin vui: nguoi dung can doc ky hon, va thuong con
  // phai lam gi do voi no.
  setTimeout(tat, (giay || (loai === 'loi' ? 8 : 4)) * 1000);
  return d;
}

function baoLoi(noiDung) { return baoTin(noiDung, 'loi'); }

/* Hop hoi Co/Khong. KHONG dong khi bam ra ngoai: day la cau hoi phai
   tra loi, khong phai cua so tham khao. Esc = chon Khong. */
function hoiXacNhan(tieuDe, noiDung, nhanDong = 'Đồng ý',
                    nguyHiem = false) {
  return new Promise(ketThuc => {
    const lop = document.createElement('div');
    lop.className = 'lop-hoi hien';
    lop.innerHTML = `
      <div class="hop-hoi" role="alertdialog" aria-modal="true">
        <h3>${thoat(tieuDe)}</h3>
        <p>${thoat(noiDung)}</p>
        <div class="hang-nut">
          <button class="phu" data-tra="0">Hủy</button>
          <button data-tra="1" class="${nguyHiem ? 'nguy-hiem' : ''}">${thoat(nhanDong)}</button>
        </div>
      </div>`;
    const dong = (ket) => {
      document.removeEventListener('keydown', phim);
      lop.remove();
      capNhatKhoaCuon();
      ketThuc(ket);
    };
    const phim = e => {
      if (e.key === 'Escape') { e.stopPropagation(); dong(false); }
    };
    lop.querySelectorAll('[data-tra]').forEach(n =>
      n.onclick = () => dong(n.dataset.tra === '1'));
    document.body.appendChild(lop);
    capNhatKhoaCuon();
    document.addEventListener('keydown', phim);
    lop.querySelector('[data-tra="1"]').focus();
  });
}

function ngayGio(chuoi) {
  if (!chuoi) return '';
  const d = new Date(chuoi.endsWith('Z') ? chuoi : chuoi + 'Z');
  return d.toLocaleString('vi-VN', { day: '2-digit', month: '2-digit',
    year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function phutGiay(giay) {
  if (giay == null) return '';
  const p = Math.floor(giay / 60), s = giay % 60;
  return `${p} phút ${String(s).padStart(2, '0')} giây`;
}

function mauTyLe(t) {
  return t >= 70 ? 'var(--luc)' : t >= 40 ? 'var(--vang)' : 'var(--do)';
}

function napGiayPhep(id) {
  const s = document.getElementById(id);
  if (s) s.innerHTML = GIAY_PHEP.map(g => `<option>${thoat(g)}</option>`).join('');
}

/* ---------------- đăng nhập / đăng ký ---------------- */
function doiTab(loai) {
  const laDN = loai === 'dn';
  // Thoat che do quen mat khau TRUOC, vi ham do bat lai bieu mau dang
  // nhap va dat lai tieu de - goi sau thi no ghi de len nhung gi doi tab
  // vua dat, khien chon the Dang ky nhung van thay o dang nhap.
  doiCheDoQuenMatKhau(false);
  document.getElementById('tabDN').classList.toggle('chon', laDN);
  document.getElementById('tabDK').classList.toggle('chon', !laDN);
  document.getElementById('formDangNhap').style.display = laDN ? 'block' : 'none';
  document.getElementById('formDangKy').style.display = laDN ? 'none' : 'block';
  document.getElementById('tieuDeDN').textContent = laDN ? 'Đăng nhập' : 'Tạo tài khoản';
  document.getElementById('phuDeDN').textContent = laDN
    ? 'Nhập tài khoản để vào hệ thống'
    : 'Điền thông tin để bắt đầu ôn luyện';
  document.getElementById('oLoi').innerHTML = '';
  if (!laDN) doiVaiTroDangKy();
}

/* Chon vai tro giang vien thi phai khai don vi va so dien thoai.

   Truong khong cap "ma can bo" nen khong hoi thong tin do. So dien
   thoai la thu quan tri goi duoc de xac minh that truoc khi trao quyen
   duyet cau hoi. */
function doiVaiTroDangKy() {
  const laGV = document.getElementById('dkVaiTro').value === 'giang_vien';
  document.getElementById('oKhaiBaoGV').style.display = laGV ? 'block' : 'none';
  ['dkDonVi', 'dkSoDienThoai'].forEach(id => {
    document.getElementById(id).required = laGV;
  });
  document.getElementById('nutDK').textContent =
    laGV ? 'Gửi đơn xin quyền giảng viên' : 'Tạo tài khoản';
}

async function dangNhap(e) {
  e.preventDefault();
  const nut = document.getElementById('nutDN');
  nut.disabled = true; nut.textContent = 'Đang đăng nhập...';
  try {
    const kq = await goi('/api/dang-nhap', {
      method: 'POST',
      body: JSON.stringify({
        ten_dang_nhap: document.getElementById('dnTen').value.trim(),
        mat_khau: document.getElementById('dnMatKhau').value,
      }),
    });
    token = kq.token;
    toi = kq.nguoi_dung;
    luu('token', token);
    luu('toi', JSON.stringify(toi));
    await vaoHeThong();
  } catch (loi) {
    hienTB('oLoi', 'loi', thoat(loi.message));
  } finally {
    nut.disabled = false; nut.textContent = 'Đăng nhập';
  }
}

async function dangKy(e) {
  e.preventDefault();
  const mk = document.getElementById('dkMatKhau').value;
  const mk2 = document.getElementById('dkMatKhau2').value;
  // Kiem ngay o trinh duyet chu khong doi may chu tra loi: go nham mat
  // khau hai lan khac nhau la loi cua nguoi dung chu khong phai cua du
  // lieu, bao lai ngay thi ho sua duoc ma khong mat mot vong goi mang.
  if (mk !== mk2) {
    hienTB('oLoi', 'loi', 'Hai ô mật khẩu chưa khớp nhau');
    document.getElementById('dkMatKhau2').focus();
    return;
  }
  const nut = document.getElementById('nutDK');
  const nhanCu = nut.textContent;
  nut.disabled = true; nut.textContent = 'Đang tạo tài khoản...';
  try {
    const kq = await goi('/api/dang-ky', {
      method: 'POST',
      body: JSON.stringify({
        ten_dang_nhap: document.getElementById('dkTen').value.trim(),
        mat_khau: mk,
        email: document.getElementById('dkEmail').value.trim(),
        vai_tro: document.getElementById('dkVaiTro').value,
        don_vi: document.getElementById('dkDonVi').value.trim(),
        so_dien_thoai: document.getElementById('dkSoDienThoai').value.trim(),
      }),
    });
    hienTB('oLoi', kq.cho_kich_hoat ? 'y' : 'ok', thoat(kq.thong_bao), true);
    if (!kq.cho_kich_hoat) {
      document.getElementById('dnTen').value = document.getElementById('dkTen').value.trim();
      doiTab('dn');
      hienTB('oLoi', 'ok', 'Đăng ký thành công, mời bạn đăng nhập.', true);
    }
  } catch (loi) {
    hienTB('oLoi', 'loi', thoat(loi.message));
  } finally {
    nut.disabled = false; nut.textContent = nhanCu;
  }
}

async function dangXuat() {
  try { await goi('/api/dang-xuat', { method: 'POST' }); } catch (e) { /* bỏ qua */ }
  xoaLuuTru();
  // Bo dia chi trang cu di, neu khong lan dang nhap sau se nhay thang
  // vao trang ma nguoi truoc dang mo.
  location.replace(location.pathname);
}

/* ==================================================================
   MENU SẮP THEO ĐÚNG TRÌNH TỰ CÔNG VIỆC CỦA TỪNG VAI TRÒ
   ================================================================== */
const MENU = {
  sinh_vien: [
    ['Học tập', [
      // "Bang dieu khien" la tu cua phan mem quan tri, khong phai cua
      // nguoi di hoc. Giang vien va quan tri thi dung van dung.
      ['trang-tong-quan', 'Tổng quan của tôi', '◧'],
      ['trang-de-thi', 'Vào thi', '▶'],
      ['trang-ket-qua', 'Kết quả của tôi', '✓'],
      ['trang-diem-yeu', 'Điểm yếu của tôi', '◐'],
    ]],
    ['Tra cứu học liệu', [
      ['trang-mon-hoc', 'Môn học và chương', '≡'],
      ['trang-ngan-hang', 'Ngân hàng câu hỏi', '⌕'],
    ]],
    ['Đóng góp', [
      ['trang-dong-gop', 'Gửi câu hỏi mới', '✎'],
      ['trang-xep-hang', 'Bảng xếp hạng', '★'],
    ]],
    ['Cá nhân', [
      ['trang-ho-so', 'Thông tin cá nhân', '◉'],
    ]],
  ],
  giang_vien: [
    ['Tổng quan', [
      ['trang-tong-quan', 'Bảng điều khiển', '◧'],
    ]],
    ['Chuẩn bị học liệu', [
      ['trang-mon-hoc', 'Môn học và chương', '≡'],
      ['trang-ai', 'Trợ lý AI', '✦'],
      ['trang-dong-gop', 'Soạn câu hỏi thủ công', '✎'],
    ]],
    ['Kiểm duyệt nội dung', [
      ['trang-kiem-duyet', 'Hàng chờ duyệt', '⚖', 'so_cau_cho_duyet'],
      ['trang-bao-cao', 'Báo cáo từ người học', '⚑', 'so_bao_cao_cho_xu_ly'],
      ['trang-ngan-hang', 'Ngân hàng câu hỏi', '⌕'],
    ]],
    ['Tổ chức kiểm tra', [
      ['trang-tao-de', 'Tạo đề thi', '+'],
      ['trang-de-thi', 'Danh sách đề thi', '▤'],
    ]],
    ['Theo dõi kết quả', [
      ['trang-thong-ke', 'Thống kê điểm lớp', '◫'],
      ['trang-xep-hang', 'Bảng xếp hạng', '★'],
    ]],
    ['Cá nhân', [
      ['trang-ho-so', 'Thông tin cá nhân', '◉'],
    ]],
  ],
};
MENU.admin = [
  ...MENU.giang_vien.slice(0, -1),
  ['Quản trị hệ thống', [
    ['trang-phe-chuan', 'Phê chuẩn tài khoản', '⊕', 'so_tai_khoan_cho_kich_hoat'],
    ['trang-quan-tri', 'Người dùng', '◎'],
    ['trang-he-thong', 'Bảo trì hệ thống', '⚙'],
  ]],
  ['Cá nhân', [['trang-ho-so', 'Thông tin cá nhân', '◉']]],
];

let soLieuTongQuan = {};

function tenTrangTongQuan() {
  return toi && toi.vai_tro === 'sinh_vien'
    ? 'Tổng quan của tôi' : 'Bảng điều khiển';
}

function dungMenu() {
  const nav = document.getElementById('thanhDieuHuong');
  nav.innerHTML = '';
  (MENU[toi.vai_tro] || MENU.sinh_vien).forEach(([nhom, muc]) => {
    const h = document.createElement('div');
    h.className = 'nhom';
    h.textContent = nhom;
    nav.appendChild(h);
    muc.forEach(([id, nhan, ico, khoaDem]) => {
      const a = document.createElement('a');
      a.innerHTML = `<span class="ico">${ico}</span><span>${thoat(nhan)}</span>`;
      a.dataset.trang = id;
      if (khoaDem) a.dataset.dem = khoaDem;
      a.onclick = () => moTrang(id);
      nav.appendChild(a);
    });
  });
  capNhatDemMenu();
}

function capNhatDemMenu() {
  document.querySelectorAll('nav a[data-dem]').forEach(a => {
    const so = soLieuTongQuan[a.dataset.dem] || 0;
    const cu = a.querySelector('.dem');
    if (cu) cu.remove();
    if (so > 0) {
      const s = document.createElement('span');
      s.className = 'dem';
      s.textContent = so;
      a.appendChild(s);
    }
  });
}

const NAP_TRANG = {
  'trang-tong-quan': taiTongQuan,
  'trang-mon-hoc': taiMonHoc,
  'trang-ngan-hang': () => taiCauHoi(1),
  'trang-kiem-duyet': taiHangCho,
  'trang-bao-cao': taiBaoCao,
  'trang-de-thi': taiDeThi,
  'trang-ket-qua': taiKetQua,
  'trang-diem-yeu': taiDiemYeu,
  'trang-xep-hang': taiXepHang,
  'trang-thong-ke': () => Promise.all(
    [taiTongHopDe(), taiChonDeThongKe(), taiCauHoiKho()]),
  'trang-ho-so': taiHoSo,
  'trang-quan-tri': () => Promise.all([taiNguoiDung(), taiDonQuenMatKhau()]),
  'trang-phe-chuan': taiDonChoDuyet,
  'trang-tao-de': () => Promise.all([capNhatSoCauKhaDung(), xemTruocDe()]),
  'trang-ai': taiTongQuanAI,
};

/* Ten trang hien tren thanh tieu de cua trinh duyet. Mot trang web that
   thi moi muc phai co tieu de rieng, de tab va lich su duyet doc duoc. */
const TEN_TRANG = {
  // Tieu de tren thanh dia chi trinh duyet; sinh vien thay ten khac,
  // dat trong dieuHuongTheoDiaChi.
  'trang-tong-quan': 'Bảng điều khiển',
  'trang-mon-hoc': 'Môn học và chương',
  'trang-ngan-hang': 'Ngân hàng câu hỏi',
  'trang-kiem-duyet': 'Hàng chờ kiểm duyệt',
  'trang-bao-cao': 'Báo cáo từ người học',
  'trang-ai': 'Trợ lý AI',
  'trang-dong-gop': 'Soạn câu hỏi',
  'trang-tao-de': 'Tạo đề thi',
  'trang-ds-de': 'Danh sách đề thi',
  'trang-de-thi': 'Vào thi',
  'trang-lam-bai': 'Đang làm bài',
  'trang-ket-qua': 'Kết quả của tôi',
  'trang-diem-yeu': 'Điểm yếu của tôi',
  'trang-xep-hang': 'Bảng xếp hạng',
  'trang-thong-ke': 'Thống kê điểm lớp',
  'trang-ho-so': 'Thông tin cá nhân',
  'trang-quan-tri': 'Quản trị người dùng',
  'trang-phe-chuan': 'Phê chuẩn tài khoản',
  'trang-he-thong': 'Bảo trì hệ thống',
};
const TEN_WEB = 'Hệ thống ôn luyện tích hợp AI';

/* Dieu huong bang dia chi (#trang-...) de nut Back/Forward cua trinh duyet
   va viec tai lai trang deu hoat dong dung. Khong dung pushState trong
   moTrang vi se tao vong lap voi su kien hashchange: moTrang chi ve giao
   dien, con lich su do thanh dia chi quyet dinh. */
let trangHienTai = null;

function dieuHuongTheoDiaChi() {
  if (!toi) return;                       // chua dang nhap thi bo qua
  const id = location.hash.slice(1);
  const dich = TEN_TRANG[id] ? id : 'trang-tong-quan';
  if (dich !== trangHienTai) moTrang(dich);
}
window.addEventListener('hashchange', dieuHuongTheoDiaChi);

async function moTrang(id) {
  if (baiHienTai && id !== 'trang-lam-bai') {
    const dong_y = await hoiXacNhan(
      'Rời khỏi bài thi?',
      'Bạn đang làm bài. Rời khỏi trang này sẽ hủy bài làm và kết quả '
      + 'không được lưu.', 'Rời đi và hủy bài', true);
    if (!dong_y) return;
    huyThi(true);
  }
  trangHienTai = id;
  if (location.hash.slice(1) !== id) location.hash = id;
  // Giau tro giang trong luc dang lam bai. May chu van tu choi giang cac
  // cau cua bai chua nop, day chi la de khong bay ra truoc mat cho moi.
  const dangThi = baiHienTai && id === 'trang-lam-bai';
  document.getElementById('nutTroGiang').hidden = dangThi;
  if (dangThi) document.getElementById('khungTroGiang').hidden = true;
  const ten = id === 'trang-tong-quan' ? tenTrangTongQuan() : TEN_TRANG[id];
  document.title = (ten ? ten + ' · ' : '') + TEN_WEB;
  document.querySelectorAll('.trang').forEach(t => t.classList.remove('hien'));
  const t = document.getElementById(id);
  if (t) t.classList.add('hien');
  document.querySelectorAll('nav a').forEach(a =>
    a.classList.toggle('chon', a.dataset.trang === id));
  window.scrollTo(0, 0);
  const nap = NAP_TRANG[id];
  if (nap) nap().catch(e => console.error(e));
}

async function vaoHeThong() {
  document.getElementById('manKhach').style.display = 'none';
  document.getElementById('lopPhuDN').classList.remove('hien');
  // Dang nhap tu hop thoai: hop dong lai nen phai mo khoa cuon.
  capNhatKhoaCuon();
  document.getElementById('manChinh').style.display = 'block';
  document.getElementById('hienTen').textContent = toi.ho_ten;
  document.getElementById('hienVaiTro').textContent = nhanVaiTro(toi.vai_tro);
  ['aiGiayPhep', 'ggGiayPhep'].forEach(napGiayPhep);
  await taiDanhMuc();
  await lamMoiSoLieu();
  dungMenu();
  document.getElementById('nutTroGiang').hidden = false;
  // Mo lai dung trang ma dia chi dang tro toi, de nguoi dung tai lai
  // trang (F5) hay luu dau trang van quay dung cho cu.
  dieuHuongTheoDiaChi();
}

function nhanVaiTro(v) {
  return { sinh_vien: 'Sinh viên', giang_vien: 'Giảng viên', admin: 'Quản trị viên' }[v] || v;
}

async function lamMoiSoLieu() {
  try {
    const d = await goi('/api/toi');
    toi = { ...toi, ...d };
    luu('toi', JSON.stringify(toi));
    // Chua co diem thuong thi khong hien huy hieu rong
    const oDiem = document.getElementById('hienDiem');
    oDiem.textContent = (d.diem_thuong || 0) + ' điểm';
    oDiem.title = 'Điểm thưởng tích lũy';
    oDiem.style.display = d.diem_thuong ? '' : 'none';
  } catch (e) { /* bỏ qua */ }
  try {
    soLieuTongQuan = await goi('/api/thong-ke/tong-quan');
    capNhatDemMenu();
  } catch (e) { /* bỏ qua */ }
}

/* ---------------- danh mục môn / chương ---------------- */
async function taiDanhMuc() {
  dsMon = await goi('/api/mon-hoc');
  [['locMon', true], ['ggMon', false], ['aiMon', false], ['deMon', false]]
    .forEach(([id, themTatCa]) => {
      const s = document.getElementById(id);
      if (!s) return;
      const cu = s.value;
      s.innerHTML = (themTatCa ? '<option value="">Tất cả môn</option>' : '') +
        dsMon.map(m => `<option value="${m.id}">${thoat(m.ten_mon)}</option>`).join('');
      if (cu && [...s.options].some(o => o.value === cu)) s.value = cu;
    });
  await Promise.all([locDoiMon(), ggDoiMon(), aiDoiMon(), deDoiMon()]);
}

async function napChuong(idMon, idSelect, nhanRong) {
  const s = document.getElementById(idSelect);
  if (!s) return;
  if (!idMon) { s.innerHTML = `<option value="">${nhanRong || '—'}</option>`; return; }
  const ds = await goi('/api/chuong?mon_hoc_id=' + idMon);
  s.innerHTML = (nhanRong ? `<option value="">${nhanRong}</option>` : '') +
    ds.map(c => `<option value="${c.id}">${thoat(c.ten_chuong)} (${c.so_cau_da_duyet} câu)</option>`).join('');
}

const locDoiMon = () => napChuong(document.getElementById('locMon').value, 'locChuong', 'Tất cả chương');
const ggDoiMon = () => napChuong(document.getElementById('ggMon').value, 'ggChuong', '');
const aiDoiMon = () => napChuong(document.getElementById('aiMon').value, 'aiChuong', '');
const deDoiMon = async () => {
  await napChuong(document.getElementById('deMon').value, 'deChuong', 'Cả môn');
  await capNhatSoCauKhaDung();
  if (typeof kieuRaDe === 'function' && kieuRaDe() === 'tu_chon') {
    await napBangChonCau();
  }
};

/* ==================================================================
   TỔNG QUAN
   ================================================================== */
/* ==================================================================
   BẢNG ĐIỀU KHIỂN

   Ba vai trò nhìn thấy ba màn hình khác hẳn nhau, vì ba người này mở
   hệ thống ra với ba câu hỏi khác nhau trong đầu:

     sinh viên  - "hôm nay tôi cần học gì?"
     giảng viên - "có việc gì đang chờ tôi duyệt?"
     quản trị   - "hệ thống có đang chạy ổn không?"

   Trước đây cả ba cùng xem một bộ số liệu toàn hệ thống, nên sinh viên
   phải đọc số người dùng còn admin thì không thấy gì về tình trạng vận
   hành. Mỗi vai trò giờ có hàm vẽ riêng bên dưới.
   ================================================================== */
async function taiTongQuan() {
  const d = await goi('/api/thong-ke/tong-quan');
  soLieuTongQuan = d;
  capNhatDemMenu();

  const gio = new Date().getHours();
  const chao = gio < 11 ? 'Chào buổi sáng' : gio < 18 ? 'Chào buổi chiều' : 'Chào buổi tối';
  document.getElementById('tqChao').textContent = `${chao}, ${toi.ho_ten}`;

  // Khoi rieng cua tung vai tro, dat ngay duoi loi chao.
  const oRieng = document.getElementById('oTrangThaiAI');
  if (toi.vai_tro === 'sinh_vien') await bangSinhVien(d, oRieng);
  else if (toi.vai_tro === 'giang_vien') await bangGiangVien(d, oRieng);
  else await bangQuanTri(d, oRieng);
}

function veOSo(ds) {
  document.getElementById('oTongQuan').innerHTML = ds.map(
    ([n, v, lop]) => `<div class="o-so ${lop || ''}">
      <div class="nhan">${n}</div><div class="so">${v}</div></div>`).join('');
}

function veViecCanLam(viec) {
  document.getElementById('oViecCanLam').innerHTML = viec.length
    ? `<div class="thong-bao tb-y"><b>Việc cần làm</b><div style="margin-top:7px"
         class="danh-sach-gon">${viec.map(([t, p]) =>
        `<div class="muc-gon"><span>${thoat(t)}</span>
         <button class="nho" onclick="moTrang('${p}')">Xử lý</button></div>`).join('')}</div></div>`
    : '';
}

function veLoiTat(ds) {
  document.getElementById('oLoiTat').innerHTML = ds.map(([t, p]) =>
    `<div class="muc-gon"><span>${t}</span>
     <button class="phu nho" onclick="moTrang('${p}')">Mở</button></div>`).join('');
}

/* ---------- SINH VIÊN: hôm nay cần học gì ---------- */
async function bangSinhVien(d, oRieng) {
  const oChao = document.getElementById('tqChao');
  if (oChao && !oChao.textContent.trim()) oChao.textContent = tenTrangTongQuan();
  document.getElementById('tqMoTa').textContent =
    `Kho học liệu đang có ${d.so_cau_da_duyet} câu hỏi đã kiểm duyệt. `
    + 'Dưới đây là việc học của riêng bạn.';

  veOSo([
    ['Bài đã làm', toi.so_bai_da_lam || 0],
    ['Điểm trung bình', toi.diem_trung_binh || 0],
    ['Điểm thưởng', toi.diem_thuong || 0],
    ['Câu đã đóng góp', toi.so_cau_dong_gop || 0],
  ]);

  // Viec can lam cua sinh vien la viec HOC, khong phai viec quan ly.
  let chuaLam = [], yeu = [];
  try {
    const [de, kq, dy] = await Promise.all([
      goi('/api/de-thi'), goi('/api/ket-qua'), goi('/api/diem-yeu'),
    ]);
    const daLam = new Set((kq || []).map(x => x.de_thi_id));
    chuaLam = (de || []).filter(x => !daLam.has(x.id));
    yeu = (dy || []).filter(x => x.ty_le !== null && x.ty_le < 70)
                    .sort((a, b) => a.ty_le - b.ty_le).slice(0, 3);
  } catch (e) { /* bang van hien duoc du thieu mot phan */ }

  const viec = [];
  if (chuaLam.length)
    viec.push([`${chuaLam.length} đề thi bạn chưa làm lần nào`, 'trang-de-thi']);
  if (yeu.length)
    viec.push([`Bạn đang yếu ${yeu.length} chương, nên ôn lại trước khi thi`,
               'trang-diem-yeu']);
  veViecCanLam(viec);

  oRieng.innerHTML = yeu.length
    ? `<h3>Chương bạn đang yếu nhất</h3>
       <p class="nho-xam">Tính trên tất cả các bài bạn đã làm.</p>
       ${yeu.map(c => `<div class="hang-chuong">
         <span>${thoat(c.ten_chuong)}
           <br><span class="nho-xam">${thoat(c.ten_mon || '')}</span></span>
         <span class="so" style="color:var(--do)">${c.ty_le}%</span>
       </div>`).join('')}
       <div class="hang-nut sat">
         <button class="phu nho" onclick="moTrang('trang-diem-yeu')">Xem đầy đủ</button>
         <button class="phu nho" onclick="moTrang('trang-de-thi')">Luyện thêm</button>
       </div>`
    : `<h3>Chương bạn đang yếu nhất</h3>
       <p class="nho-xam">Chưa đủ dữ liệu. Làm vài bài thi là hệ thống chỉ ra
       được bạn yếu chương nào.</p>
       <div class="hang-nut sat">
         <button class="phu nho" onclick="moTrang('trang-de-thi')">Vào thi</button>
       </div>`;

  veLoiTat([['Vào thi ngay', 'trang-de-thi'],
            ['Xem điểm yếu của tôi', 'trang-diem-yeu'],
            ['Kết quả các bài đã làm', 'trang-ket-qua'],
            ['Gửi câu hỏi đóng góp', 'trang-dong-gop']]);
}

/* ---------- GIẢNG VIÊN: có gì đang chờ duyệt ---------- */
async function bangGiangVien(d, oRieng) {
  document.getElementById('tqMoTa').textContent =
    'Tình hình học liệu và lớp học của bạn';

  veOSo([
    ['Câu chờ duyệt', d.so_cau_cho_duyet, d.so_cau_cho_duyet ? 'canh-bao' : ''],
    ['Câu hỏi đã duyệt', d.so_cau_da_duyet],
    ['Câu do AI đề xuất', d.so_cau_sinh_boi_ai],
    ['Báo cáo chờ xử lý', d.so_bao_cao_cho_xu_ly,
     d.so_bao_cao_cho_xu_ly ? 'canh-bao' : ''],
    ['Môn học', d.so_mon_hoc],
    ['Đề thi', d.so_de_thi],
    ['Lượt thi', d.so_luot_thi],
    ['Câu hỏi mỗi đề', d.so_de_thi ? Math.round(d.so_cau_da_duyet / d.so_de_thi) : 0],
  ]);

  const viec = [];
  if (d.so_cau_cho_duyet)
    viec.push([`${d.so_cau_cho_duyet} câu hỏi đang chờ kiểm duyệt`, 'trang-kiem-duyet']);
  if (d.so_bao_cao_cho_xu_ly)
    viec.push([`${d.so_bao_cao_cho_xu_ly} báo cáo từ người học chưa xử lý`, 'trang-bao-cao']);
  veViecCanLam(viec);

  // Giang vien dung AI nhieu nhat, nen trang thai AI van nam o day.
  try {
    const ai = await goi('/api/ai/trang-thai');
    oRieng.innerHTML = `<h3>Trợ lý AI</h3>
      <div class="thong-bao tb-${ai.che_do === 'ngoai_tuyen' ? 'y' : 'ok'}"
           style="margin:8px 0">${thoat(ai.mo_ta)}</div>
      <p class="nho-xam">AI chỉ đề xuất câu hỏi, mọi câu vẫn phải qua tay bạn
      duyệt mới vào được đề thi.</p>
      <div class="hang-nut sat">
        <button class="phu nho" onclick="moTrang('trang-ai')">Mở Trợ lý AI</button>
      </div>`;
  } catch (e) { oRieng.innerHTML = ''; }

  veLoiTat([['Kiểm duyệt câu hỏi', 'trang-kiem-duyet'],
            ['Mở Trợ lý AI', 'trang-ai'],
            ['Tạo đề thi mới', 'trang-tao-de'],
            ['Xem thống kê điểm', 'trang-thong-ke']]);
}

/* ---------- QUẢN TRỊ: hệ thống có chạy ổn không ---------- */
async function bangQuanTri(d, oRieng) {
  document.getElementById('tqMoTa').textContent =
    'Tình trạng vận hành toàn hệ thống';

  veOSo([
    ['Đơn chờ phê chuẩn', d.so_tai_khoan_cho_kich_hoat,
     d.so_tai_khoan_cho_kich_hoat ? 'canh-bao' : ''],
    ['Người dùng', d.so_nguoi_dung],
    ['Câu chờ duyệt', d.so_cau_cho_duyet, d.so_cau_cho_duyet ? 'canh-bao' : ''],
    ['Báo cáo chờ xử lý', d.so_bao_cao_cho_xu_ly,
     d.so_bao_cao_cho_xu_ly ? 'canh-bao' : ''],
  ]);

  const viec = [];
  if (d.so_tai_khoan_cho_kich_hoat)
    viec.push([`${d.so_tai_khoan_cho_kich_hoat} đơn xin quyền giảng viên chờ phê chuẩn`,
               'trang-phe-chuan']);
  if (d.so_cau_cho_duyet)
    viec.push([`${d.so_cau_cho_duyet} câu hỏi đang chờ kiểm duyệt`, 'trang-kiem-duyet']);
  if (d.so_bao_cao_cho_xu_ly)
    viec.push([`${d.so_bao_cao_cho_xu_ly} báo cáo từ người học chưa xử lý`, 'trang-bao-cao']);

  try {
    const h = await goi('/api/admin/suc-khoe');
    // Don quen mat khau chi quan tri xu ly duoc, va nguoi gui dang bi
    // khoa ngoai tai khoan cua ho nen de lau khong duoc.
    if (h.don_quen_mat_khau) {
      viec.unshift([`${h.don_quen_mat_khau} người đang chờ được đặt lại mật khẩu`,
                    'trang-quan-tri']);
    }
    veViecCanLam(viec);
    const hetHanMuc = h.han_muc_ai_con === 0;
    const canhBaoChay = h.che_do_chay === 'phát triển';
    oRieng.innerHTML = `<h3>Tình trạng hệ thống</h3>
      ${canhBaoChay ? `<div class="thong-bao tb-y" style="margin:8px 0">
        Đang chạy ở chế độ phát triển. Khi mở cho người ngoài dùng, đặt
        <code>CHE_DO=that</code> trong tệp .env.</div>` : ''}
      <div class="hang-chuong"><span>Cơ sở dữ liệu</span>
        <span class="so">${thoat(h.co_so_du_lieu)}</span></div>
      <div class="hang-chuong"><span>Mô hình AI</span>
        <span class="so">${h.che_do_ai === 'ngoai_tuyen'
          ? 'ngoại tuyến' : thoat(h.mo_hinh_ai)}</span></div>
      <div class="hang-chuong ${hetHanMuc ? 'thieu' : ''}">
        <span>Hạn mức AI chung còn lại hôm nay</span>
        <span class="so">${h.han_muc_ai_con}/${h.han_muc_ai_tong}</span></div>
      <div class="hang-chuong"><span>Người dùng đã tự đặt khóa AI riêng</span>
        <span class="so">${h.nguoi_co_khoa_rieng}</span></div>
      <div class="hang-chuong"><span>Phiên đăng nhập đang mở</span>
        <span class="so">${h.phien_dang_mo}</span></div>
      <div class="hang-chuong ${h.dang_nhap_sai_24h > 20 ? 'thieu' : ''}">
        <span>Đăng nhập sai trong 24 giờ</span>
        <span class="so">${h.dang_nhap_sai_24h}</span></div>
      <div class="hang-chuong"><span>Tài khoản đang bị khóa</span>
        <span class="so">${h.tai_khoan_bi_khoa}</span></div>
      <div class="hang-chuong ${h.don_quen_mat_khau ? 'thieu' : ''}">
        <span>Đơn quên mật khẩu đang chờ</span>
        <span class="so">${h.don_quen_mat_khau || 0}</span></div>
      ${h.cat_giu_khoa_duoc ? '' : `<div class="thong-bao tb-loi" style="margin-top:10px">
        Chưa đặt <code>KHOA_MA_HOA</code> nên người dùng chưa tự thêm khóa AI
        riêng được.</div>`}
      ${h.dang_nhap_sai_24h > 20 ? `<div class="thong-bao tb-y" style="margin-top:10px">
        Số lần đăng nhập sai khá cao. Xem lại nhật ký nếu nghi có người dò
        mật khẩu.</div>` : ''}`;
  } catch (e) { oRieng.innerHTML = ''; veViecCanLam(viec); }

  veLoiTat([['Phê chuẩn tài khoản giảng viên', 'trang-phe-chuan'],
            ['Quản lý người dùng', 'trang-quan-tri'],
            ['Kiểm duyệt câu hỏi', 'trang-kiem-duyet'],
            ['Bảo trì hệ thống', 'trang-he-thong']]);
}

/* ==================================================================
   MÔN HỌC VÀ CHƯƠNG
   ================================================================== */
async function taiMonHoc() {
  const laGV = toi.vai_tro !== 'sinh_vien';
  document.getElementById('oNutThemMon').innerHTML = laGV
    ? `<button onclick="hopThoaiMon()">+ Thêm môn học</button>` : '';

  const o = document.getElementById('oMonHoc');
  if (!dsMon.length) {
    o.innerHTML = `<div class="the"><div class="trong-rong">
      <span class="bieu-tuong-to">≡</span>
      <p>Chưa có môn học nào. Môn học là nơi chứa các chương, và mỗi câu hỏi
      đều phải thuộc về một chương.</p>
      ${laGV ? '<button onclick="hopThoaiMon()">Thêm môn học đầu tiên</button>'
             : '<p class="nho-xam">Giảng viên sẽ tạo môn học.</p>'}
      </div></div>`;
    return;
  }
  o.innerHTML = '';
  for (const m of dsMon) {
    const ds = await goi('/api/chuong?mon_hoc_id=' + m.id);
    o.innerHTML += `<div class="the">
      <h3>${thoat(m.ten_mon)} <span class="nhan n-xanh">${thoat(m.ma_mon)}</span>
        ${laGV ? `<span class="day-phai gan-nhau">
          <button class="phu nho" onclick="hopThoaiMon(${m.id})">Sửa</button>
          <button class="phu nho" onclick="xoaMon(${m.id})">Xóa</button></span>` : ''}
      </h3>
      <div class="nho-xam" style="margin-bottom:11px">${thoat(m.mo_ta) || 'Chưa có mô tả'}</div>
      ${ds.length ? `<div class="bao-bang"><table><tbody>${ds.map(c => `<tr>
        <td>${thoat(c.ten_chuong)}</td>
        <td class="phai" style="white-space:nowrap">
          <span class="nhan n-duyet">${c.so_cau_da_duyet} câu</span>
          ${laGV && c.so_cau_cho_duyet
            ? `<span class="nhan n-cho">${c.so_cau_cho_duyet} chờ</span>` : ''}
        </td>
        ${laGV ? `<td class="phai" style="white-space:nowrap">
          <button class="phu nho" onclick="hopThoaiChuong(${m.id},${c.id})">Sửa</button>
          <button class="phu nho" onclick="xoaChuong(${c.id})">Xóa</button></td>`
        : `<td class="phai" style="white-space:nowrap">
          <button class="phu nho" ${c.so_cau_da_duyet ? '' : 'disabled'}
            title="${c.so_cau_da_duyet ? 'Xem các câu hỏi của chương này'
                                       : 'Chương này chưa có câu hỏi nào'}"
            onclick="onChuong(${m.id},${c.id})">Ôn chương này</button></td>`}
      </tr>`).join('')}</tbody></table></div>`
      : '<div class="nho-xam">Chưa có chương nào</div>'}
      ${laGV ? `<div class="hang-nut sat">
        <button class="phu nho" onclick="hopThoaiChuong(${m.id})">+ Thêm chương</button></div>` : ''}
    </div>`;
  }
}

/* Bam "On chuong nay" o trang Mon hoc: sang thang Ngan hang cau hoi
   da loc san dung chuong do.

   Truoc day hai trang nay chi de nhin: sinh vien mo ra, thay mot danh
   sach ten chuong, khong bam duoc vao dau. Bay gio chung noi voi nhau. */
async function onChuong(monId, chuongId) {
  await moTrang('trang-ngan-hang');
  const oMon = document.getElementById('locMon');
  if (oMon) {
    oMon.value = String(monId);
    // Doi danh sach chuong nap xong roi moi chon duoc chuong
    await locDoiMon();
  }
  const oChuong = document.getElementById('locChuong');
  if (oChuong) oChuong.value = String(chuongId);
  await taiCauHoi(1);
  document.getElementById('oDanhSachCauHoi')
    .scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function hopThoaiMon(id) {
  const m = id ? dsMon.find(x => x.id === id) : null;
  moHopThoai(m ? 'Sửa môn học' : 'Thêm môn học', `
    <div id="htLoi"></div>
    <label>Mã môn <span class="bat-buoc">*</span></label>
    <input id="htMa" value="${m ? thoat(m.ma_mon) : ''}" placeholder="VD: CSDL">
    <label>Tên môn <span class="bat-buoc">*</span></label>
    <input id="htTen" value="${m ? thoat(m.ten_mon) : ''}" placeholder="VD: Cơ sở dữ liệu">
    <label>Mô tả</label>
    <textarea id="htMoTa" style="min-height:62px">${m ? thoat(m.mo_ta) : ''}</textarea>`,
    async () => {
      const body = JSON.stringify({
        ma_mon: document.getElementById('htMa').value.trim(),
        ten_mon: document.getElementById('htTen').value.trim(),
        mo_ta: document.getElementById('htMoTa').value.trim(),
      });
      await goi('/api/mon-hoc' + (id ? '/' + id : ''),
        { method: id ? 'PUT' : 'POST', body });
      await taiDanhMuc();
      await taiMonHoc();
    });
}

function hopThoaiChuong(monId, chuongId) {
  goi('/api/chuong?mon_hoc_id=' + monId).then(ds => {
    const c = chuongId ? ds.find(x => x.id === chuongId) : null;
    moHopThoai(c ? 'Sửa chương' : 'Thêm chương', `
      <div id="htLoi"></div>
      <label>Tên chương <span class="bat-buoc">*</span></label>
      <input id="htTenC" value="${c ? thoat(c.ten_chuong) : ''}" placeholder="VD: Chương 1. Tổng quan">
      <label>Thứ tự hiển thị</label>
      <input id="htThuTu" type="number" min="1" value="${c ? c.thu_tu : ds.length + 1}">`,
      async () => {
        const than = {
          ten_chuong: document.getElementById('htTenC').value.trim(),
          thu_tu: +document.getElementById('htThuTu').value || 1,
        };
        if (!chuongId) than.mon_hoc_id = monId;
        await goi('/api/chuong' + (chuongId ? '/' + chuongId : ''),
          { method: chuongId ? 'PUT' : 'POST', body: JSON.stringify(than) });
        await taiDanhMuc();
        await taiMonHoc();
      });
  });
}

/* Xoa mot thu co the keo theo du lieu that.

   May chu tra ma 409 kem chuoi "CAN_XAC_NHAN|<thiet hai>" khi thao tac
   se lam mat du lieu. Khi do hoi lai lan hai, lan nay noi ro mat cai gi,
   roi goi lai kem xac_nhan=true. Hoi hai lan nghe phien, nhung xoa nham
   mot chuong co bai lam that thi khong lay lai duoc. */
async function xoaCoCanhBao(duongDan, tieuDe, hoiLanDau, nhanNut) {
  if (!await hoiXacNhan(tieuDe, hoiLanDau, nhanNut, true)) return false;
  try {
    await goi(duongDan, { method: 'DELETE' });
    return true;
  } catch (loi) {
    const tin = String(loi.message || '');
    if (!tin.startsWith('CAN_XAC_NHAN|')) { baoLoi(tin); return false; }
    const thietHai = tin.slice('CAN_XAC_NHAN|'.length);
    if (!await hoiXacNhan('Xác nhận lần nữa', thietHai,
                          'Tôi hiểu, xóa hẳn', true)) return false;
    try {
      const n = duongDan.includes('?') ? '&' : '?';
      const d = await goi(duongDan + n + 'xac_nhan=true', { method: 'DELETE' });
      if (d && d.thong_bao) baoTin(d.thong_bao, 'ok');
      return true;
    } catch (loi2) { baoLoi(loi2.message); return false; }
  }
}

async function xoaMon(id) {
  const xong = await xoaCoCanhBao('/api/mon-hoc/' + id, 'Xóa môn học',
    'Xóa môn học này? Các chương và câu hỏi thuộc môn cũng sẽ mất theo.',
    'Xóa môn học');
  if (!xong) return;
  await taiDanhMuc();
  await taiMonHoc();
}

async function xoaChuong(id) {
  const xong = await xoaCoCanhBao('/api/chuong/' + id, 'Xóa chương',
    'Xóa chương này? Các câu hỏi thuộc chương cũng sẽ mất theo.',
    'Xóa chương');
  if (!xong) return;
  await taiDanhMuc();
  await taiMonHoc();
}

/* ==================================================================
   NGÂN HÀNG CÂU HỎI
   ================================================================== */
const NHAN_KHO = { de: ['n-duyet', 'Dễ'], trung_binh: ['n-cho', 'TB'], kho: ['n-tuchoi', 'Khó'] };
const NHAN_TT = {
  da_duyet: ['n-duyet', 'Đã duyệt'],
  cho_duyet: ['n-cho', 'Chờ duyệt'],
  tu_choi: ['n-tuchoi', 'Từ chối'],
};

function xoaLoc() {
  ['locMon', 'locChuong', 'locTrangThai', 'locDoKho'].forEach(id => {
    const e = document.getElementById(id); if (e) e.value = '';
  });
  document.getElementById('locTuKhoa').value = '';
  document.getElementById('locChiAI').checked = false;
  locDoiMon().then(() => taiCauHoi(1));
}

async function taiCauHoi(trang) {
  trangCauHoi = trang || trangCauHoi;

  // Sinh vien khong duyet cau hoi nen bo loc trang thai vo nghia voi ho:
  // ba lua chon kia deu cho ra bang rong.
  const oTT = document.getElementById('oLocTrangThai');
  if (oTT) oTT.hidden = (toi.vai_tro === 'sinh_vien');
  const oMoTa = document.getElementById('moTaNganHang');
  if (oMoTa) {
    oMoTa.textContent = toi.vai_tro === 'sinh_vien'
      ? 'Tra cứu các câu hỏi đã qua kiểm duyệt để ôn tập'
      : 'Mỗi câu hỏi đều ghi rõ nguồn gốc, giấy phép và trạng thái kiểm duyệt';
  }

  const q = new URLSearchParams();
  const lay = id => (document.getElementById(id) || {}).value || '';
  if (lay('locMon')) q.set('mon_hoc_id', lay('locMon'));
  if (lay('locChuong')) q.set('chuong_id', lay('locChuong'));
  if (lay('locTrangThai')) q.set('trang_thai', lay('locTrangThai'));
  if (lay('locDoKho')) q.set('do_kho', lay('locDoKho'));
  if (lay('locTuKhoa').trim()) q.set('tu_khoa', lay('locTuKhoa').trim());
  if (document.getElementById('locChiAI').checked) q.set('chi_ai', 'true');
  q.set('trang', trangCauHoi);
  q.set('moi_trang', 20);

  const kq = await goi('/api/cau-hoi?' + q.toString());
  soTrangCauHoi = kq.so_trang;
  const laGV = toi.vai_tro !== 'sinh_vien';
  const o = document.getElementById('oDanhSachCauHoi');

  if (!kq.tong) {
    o.innerHTML = `<div class="trong"><span class="bieu-tuong-to">⌕</span>
      Không có câu hỏi nào khớp bộ lọc.</div>`;
    return;
  }

  // Sinh vien va giang vien nhin cung mot kho nhung voi hai muc dich
  // khac han nhau, nen bang cung phai khac:
  //   - Giang vien quan ly kho: can trang thai duyet, ly do tu choi, so
  //     lan bi bao cao, nut Sua/Xoa.
  //   - Sinh vien ON BAI: nhung cot do vo nghia (ho chi thay cau da
  //     duyet), con thu ho can la ma cau hoi de nho tro giang giang lai.
  o.innerHTML = `
    <div class="gan-nhau" style="margin-bottom:11px">
      <span class="chip-loc">${kq.tong} câu hỏi</span>
      <span class="nho-xam">Trang ${kq.trang} / ${kq.so_trang}</span>
    </div>
    ${laGV ? '' : `<p class="nho-xam" style="margin-bottom:11px">
      Đây là các câu đã qua kiểm duyệt. Đáp án đúng không hiện ở đây —
      làm một đề thi để biết mình đúng sai thế nào. Câu nào chưa hiểu thì
      bấm <b>Hỏi trợ giảng</b> để được giảng lại.</p>`}
    <div class="bao-bang"><table>
      <thead><tr>
        <th style="min-width:280px">Nội dung</th><th>Chương</th><th>Độ khó</th>
        <th style="min-width:170px">Nguồn / Giấy phép</th>
        ${laGV ? '<th>Trạng thái</th><th></th>' : '<th></th>'}
      </tr></thead>
      <tbody>${kq.danh_sach.map(c => `<tr>
        <td>${thoat(c.noi_dung)}
          ${c.sinh_boi_ai ? '<span class="nhan n-ai">AI</span>' : ''}
          ${laGV && c.so_lan_xuat_hien ? `<div class="nho-xam">Đã dùng ${c.so_lan_xuat_hien} lần
            đúng ${Math.round((c.so_lan_tra_loi_dung / c.so_lan_xuat_hien) * 100)}%</div>` : ''}
          ${laGV ? '' : `<span class="nhan n-xam" title="Mã câu hỏi, dùng để hỏi trợ giảng">#${c.id}</span>`}
        </td>
        <td>${thoat(c.ten_chuong)}</td>
        <td><span class="nhan ${NHAN_KHO[c.do_kho][0]}">${NHAN_KHO[c.do_kho][1]}</span></td>
        <td class="nho-xam">${thoat(c.nguon)}<br><i>${thoat(c.giay_phep)}</i></td>
        ${laGV ? `<td><span class="nhan ${NHAN_TT[c.trang_thai][0]}">${NHAN_TT[c.trang_thai][1]}</span>
          ${c.ly_do_tu_choi ? `<div class="nho-xam">${thoat(c.ly_do_tu_choi)}</div>` : ''}
          ${c.so_lan_bi_bao_cao ? `<div class="nho-xam">Bị báo cáo ${c.so_lan_bi_bao_cao} lần</div>` : ''}
        </td>
        <td class="phai" style="white-space:nowrap">
          <button class="phu nho" onclick="suaCauHoi(${c.id})">Sửa</button>
          <button class="phu nho" onclick="xoaCauHoi(${c.id})">Xóa</button></td>`
        : `<td class="phai" style="white-space:nowrap">
          <button class="phu nho" onclick="hoiVeCau(${c.id})">✦ Hỏi trợ giảng</button></td>`}
      </tr>`).join('')}</tbody>
    </table></div>
    ${vePhanTrang(kq)}`;
}

function vePhanTrang(kq) {
  if (kq.so_trang <= 1) return '';
  const nut = [];
  const them = (n, nhan) => nut.push(
    `<button class="${n === kq.trang ? 'chon' : ''}" onclick="taiCauHoi(${n})">${nhan || n}</button>`);
  if (kq.trang > 1) nut.push(`<button onclick="taiCauHoi(${kq.trang - 1})">‹</button>`);
  const dau = Math.max(1, kq.trang - 2), cuoi = Math.min(kq.so_trang, dau + 4);
  if (dau > 1) them(1);
  if (dau > 2) nut.push('<span style="padding:5px">…</span>');
  for (let i = dau; i <= cuoi; i++) them(i);
  if (cuoi < kq.so_trang - 1) nut.push('<span style="padding:5px">…</span>');
  if (cuoi < kq.so_trang) them(kq.so_trang);
  if (kq.trang < kq.so_trang) nut.push(`<button onclick="taiCauHoi(${kq.trang + 1})">›</button>`);
  return `<div class="phan-trang">
    <span>Hiển thị ${(kq.trang - 1) * kq.moi_trang + 1}–${Math.min(kq.trang * kq.moi_trang, kq.tong)}
      trong ${kq.tong} câu</span>
    <div class="nut-trang">${nut.join('')}</div></div>`;
}

async function suaCauHoi(id) {
  const kq = await goi('/api/cau-hoi?moi_trang=100');
  let c = kq.danh_sach.find(x => x.id === id);
  if (!c) {
    for (let t = 2; t <= kq.so_trang && !c; t++) {
      const k2 = await goi('/api/cau-hoi?moi_trang=100&trang=' + t);
      c = k2.danh_sach.find(x => x.id === id);
    }
  }
  if (!c) { baoLoi('Không tìm thấy câu hỏi'); return; }

  const chuong = await goi('/api/chuong?mon_hoc_id=' +
    (dsMon.find(m => m.ten_mon === c.ten_mon) || dsMon[0]).id);

  moHopThoai('Sửa câu hỏi #' + c.id, `
    <div id="htLoi"></div>
    <label>Chương</label>
    <select id="scChuong">${chuong.map(x =>
      `<option value="${x.id}" ${x.id === c.chuong_id ? 'selected' : ''}>${thoat(x.ten_chuong)}</option>`).join('')}</select>
    <label>Nội dung câu hỏi <span class="bat-buoc">*</span></label>
    <textarea id="scNoiDung">${thoat(c.noi_dung)}</textarea>
    <div class="hang-loc">
      ${['a', 'b', 'c', 'd'].map(k => `<div><label>Đáp án ${k.toUpperCase()}</label>
        <input id="sc${k.toUpperCase()}" value="${thoat(c['dap_an_' + k])}"></div>`).join('')}
    </div>
    <div class="hang-loc">
      <div><label>Đáp án đúng</label><select id="scDung">${['A', 'B', 'C', 'D'].map(k =>
        `<option ${c.dap_an_dung === k ? 'selected' : ''}>${k}</option>`).join('')}</select></div>
      <div><label>Độ khó</label><select id="scDoKho">
        ${[['de', 'Dễ'], ['trung_binh', 'Trung bình'], ['kho', 'Khó']].map(([v, n]) =>
          `<option value="${v}" ${c.do_kho === v ? 'selected' : ''}>${n}</option>`).join('')}
      </select></div>
    </div>
    <label>Nguồn tài liệu <span class="bat-buoc">*</span></label>
    <input id="scNguon" value="${thoat(c.nguon)}">
    <label>Giấy phép <span class="bat-buoc">*</span></label>
    <input id="scGiayPhep" value="${thoat(c.giay_phep)}">
    <label>Giải thích</label>
    <textarea id="scGiaiThich" style="min-height:62px">${thoat(c.giai_thich || '')}</textarea>
    ${c.trang_thai === 'da_duyet'
      ? '<div class="thong-bao tb-y" style="margin-top:13px">Câu hỏi này đã duyệt. Nếu sửa nội dung hoặc đáp án, nó sẽ quay lại hàng chờ để duyệt lại.</div>'
      : ''}`,
    async () => {
      const g = id2 => document.getElementById(id2).value.trim();
      const r = await goi('/api/cau-hoi/' + c.id, {
        method: 'PUT',
        body: JSON.stringify({
          chuong_id: +document.getElementById('scChuong').value,
          noi_dung: g('scNoiDung'),
          dap_an_a: g('scA'), dap_an_b: g('scB'),
          dap_an_c: g('scC'), dap_an_d: g('scD'),
          dap_an_dung: document.getElementById('scDung').value,
          do_kho: document.getElementById('scDoKho').value,
          nguon: g('scNguon'), giay_phep: g('scGiayPhep'),
          giai_thich: g('scGiaiThich'),
        }),
      });
      await taiCauHoi();
      await lamMoiSoLieu();
      if (r.quay_lai_hang_cho) baoTin('Đã lưu. Câu hỏi quay lại hàng chờ để duyệt lại.', 'y', 7);
    });
}

async function xoaCauHoi(id) {
  const xong = await xoaCoCanhBao('/api/cau-hoi/' + id, 'Xóa câu hỏi',
    'Xóa hẳn câu hỏi này khỏi ngân hàng? Thao tác này không hoàn lại được.',
    'Xóa câu hỏi');
  if (!xong) return;
  await taiCauHoi();
  await lamMoiSoLieu();
}

/* ==================================================================
   ĐÓNG GÓP CÂU HỎI
   ================================================================== */
async function guiCauHoi(e) {
  e.preventDefault();
  const g = id => document.getElementById(id).value.trim();
  try {
    const kq = await goi('/api/cau-hoi', {
      method: 'POST',
      body: JSON.stringify({
        chuong_id: +document.getElementById('ggChuong').value,
        noi_dung: g('ggNoiDung'),
        dap_an_a: g('ggA'), dap_an_b: g('ggB'),
        dap_an_c: g('ggC'), dap_an_d: g('ggD'),
        dap_an_dung: document.getElementById('ggDung').value,
        giai_thich: g('ggGiaiThich'),
        do_kho: document.getElementById('ggDoKho').value,
        nguon: g('ggNguon'),
        giay_phep: document.getElementById('ggGiayPhep').value,
      }),
    });
    hienTB('oTbDongGop', 'ok', thoat(kq.thong_bao));
    ['ggNoiDung', 'ggA', 'ggB', 'ggC', 'ggD', 'ggGiaiThich'].forEach(
      id => { document.getElementById(id).value = ''; });
    await lamMoiSoLieu();
  } catch (loi) { hienTB('oTbDongGop', 'loi', thoat(loi.message)); }
}

/* ==================================================================
   KIỂM DUYỆT
   ================================================================== */
async function taiHangCho() {
  const ds = await goi('/api/cau-hoi/cho-duyet');
  const o = document.getElementById('oHangCho');
  if (!ds.length) {
    o.innerHTML = `<div class="the"><div class="trong">
      <span class="bieu-tuong-to">✓</span><b>Hàng chờ đã sạch</b>
      Câu hỏi mới do giảng viên soạn, sinh viên đóng góp hoặc AI đề xuất
      sẽ dừng ở đây để bạn duyệt.</div></div>`;
    return;
  }
  o.innerHTML = `<div class="nho-xam" style="margin-bottom:11px">
      ${ds.length} câu hỏi đang chờ. Câu bị báo cáo được xếp lên đầu.</div>` +
    ds.map(c => `<div class="the">
      <div class="dinh" style="display:flex;justify-content:space-between;gap:16px;
                               align-items:flex-start;margin-bottom:11px">
        <div class="gan-nhau">
          ${c.sinh_boi_ai ? '<span class="nhan n-ai">Do AI sinh</span>' : ''}
          ${c.so_lan_bi_bao_cao ? `<span class="nhan n-tuchoi">Bị ${c.so_lan_bi_bao_cao} người báo cáo</span>` : ''}
          <span class="nhan n-xam">Câu số ${c.id}</span>
          ${c.nghi_trung ? `<span class="nhan n-tuchoi">Nghi trùng ${c.do_giong}%</span>` : ''}
        </div>
        <div class="dau-moc cho">Chờ<small>kiểm duyệt</small></div>
      </div>
      <div style="font-weight:600;margin-bottom:11px;line-height:1.55">${thoat(c.noi_dung)}</div>
      <div class="bao-bang" style="margin-bottom:11px"><table><tbody>
        ${['a', 'b', 'c', 'd'].map(k => `<tr>
          <td style="width:36px"><b>${k.toUpperCase()}</b></td>
          <td>${thoat(c['dap_an_' + k])}
            ${c.dap_an_dung === k.toUpperCase() ? '<span class="nhan n-duyet">Đáp án đúng</span>' : ''}</td>
        </tr>`).join('')}
      </tbody></table></div>
      ${c.giai_thich ? `<div class="giai-thich">${thoat(c.giai_thich)}</div>` : ''}
      ${c.nghi_trung ? `<div class="khoi-trung">
        <div class="nhan-trung">Giống ${c.do_giong}% với câu
          ${c.nghi_trung.trang_thai === 'da_duyet'
            ? `đã có trong ngân hàng (mã #${c.nghi_trung.id})`
            : `khác cũng đang chờ duyệt (mã #${c.nghi_trung.id})`}</div>
        <div class="cau-trung">${thoat(c.nghi_trung.noi_dung)}</div>
        <div class="hang-nut">
          <button class="phu nho" onclick="hoiAiTrung(${c.id})"
                  title="Nhờ AI xem hai câu này có hỏi cùng một kiến thức không">
            ✦ Hỏi AI xem có trùng không</button>
        </div>
        <div id="aiTrung${c.id}" class="nho-xam"></div>
      </div>` : ''}
      <div class="nho-xam" style="margin-top:11px">
        ${thoat(c.ten_mon)}<span class="ngat"></span>${thoat(c.ten_chuong)}<span class="ngat"></span>Người gửi: ${thoat(c.nguoi_dong_gop || 'Không rõ')}<br>
        Nguồn: ${thoat(c.nguon)}<span class="ngat"></span>Giấy phép: ${thoat(c.giay_phep)}
      </div>
      <div class="hang-nut">
        <button class="luc nho" onclick="duyet(${c.id}, 'cho_duyet')">Duyệt</button>
        <button class="do nho" onclick="tuChoi(${c.id}, 'cho_duyet')">Từ chối</button>
        <button class="phu nho" onclick="suaCauHoi(${c.id})">Sửa trước khi duyệt</button>
      </div>
    </div>`).join('');
}

/* trangThaiCu: trang thai ma nguoi bam DANG NHIN THAY. May chu doi
   chieu lai, neu da khac thi co nguoi vua xu ly xong va thao tac nay bi
   tu choi - de hai giang vien duyet song song khong ghi de len nhau. */
/* Nho AI phan xu mot cap cau nghi trung.

   Chi chay khi giang vien chu dong bam, nen ca he thong chi ton mot
   luot goi cho dung nhung cap con phan van. AI chi dua y kien kem ly
   do; nguoi bam nut van la nguoi quyet dinh duyet hay loai. */
async function hoiAiTrung(id) {
  const o = document.getElementById('aiTrung' + id);
  if (!o) return;
  o.textContent = 'Đang hỏi AI…';
  try {
    const d = await goi(`/api/cau-hoi/${id}/hoi-ai-trung`, { method: 'POST' });
    const trung = d.ket_luan === 'TRUNG';
    o.innerHTML = `<div class="${trung ? 'ai-trung' : 'ai-khac'}">
      <b>${trung ? 'AI cho rằng HAI CÂU TRÙNG Ý NHAU'
                 : 'AI cho rằng ĐÂY LÀ HAI CÂU KHÁC NHAU'}</b>
      ${d.ly_do ? `<div>${thoat(d.ly_do)}</div>` : ''}
      <div class="nho-xam">Đây chỉ là ý kiến tham khảo, quyết định vẫn là của bạn.</div>
    </div>`;
  } catch (loi) {
    o.innerHTML = `<span class="do-chu">${thoat(loi.message)}</span>`;
  }
}

async function duyet(id, trangThaiCu) {
  try {
    const q = trangThaiCu ? '?trang_thai_cu=' + trangThaiCu : '';
    const r = await goi('/api/cau-hoi/' + id + '/duyet' + q, { method: 'POST' });
    hienTB('oTbDuyet', 'ok', thoat(r.thong_bao));
    await taiHangCho();
    await taiDanhMuc();
    await lamMoiSoLieu();
  } catch (loi) { hienTB('oTbDuyet', 'loi', thoat(loi.message)); }
}

function tuChoi(id, trangThaiCu) {
  moHopThoai('Từ chối câu hỏi #' + id, `
    <div id="htLoi"></div>
    <label>Lý do từ chối</label>
    <textarea id="htLyDo" placeholder="Người gửi sẽ nhìn thấy lý do này để biết cần sửa gì"></textarea>`,
    async () => {
      const q = trangThaiCu ? '?trang_thai_cu=' + trangThaiCu : '';
      await goi('/api/cau-hoi/' + id + '/tu-choi' + q, {
        method: 'POST',
        body: JSON.stringify({ ly_do: document.getElementById('htLyDo').value.trim() }),
      });
      hienTB('oTbDuyet', 'ok', 'Đã từ chối câu hỏi.');
      await taiHangCho();
      await lamMoiSoLieu();
    });
}

/* ==================================================================
   BÁO CÁO TỪ NGƯỜI HỌC
   ================================================================== */
async function taiBaoCao() {
  const ds = await goi('/api/bao-cao');
  const o = document.getElementById('oDanhSachBaoCao');
  if (!ds.length) {
    o.innerHTML = `<div class="trong"><span class="bieu-tuong-to">⚑</span>
      Không có báo cáo nào chờ xử lý.</div>`;
    return;
  }
  o.innerHTML = `<div class="bao-bang"><table>
    <thead><tr><th style="min-width:250px">Câu hỏi</th><th>Lý do báo cáo</th>
      <th>Người báo cáo</th><th>Thời điểm</th><th></th></tr></thead>
    <tbody>${ds.map(b => `<tr>
      <td>${thoat(b.noi_dung_cau_hoi)}
        <div class="nho-xam">${thoat(b.ten_chuong)}<span class="ngat"></span>
          <span class="nhan ${NHAN_TT[b.trang_thai_cau_hoi]?.[0] || 'n-xam'}">
          ${NHAN_TT[b.trang_thai_cau_hoi]?.[1] || b.trang_thai_cau_hoi}</span></div></td>
      <td>${thoat(b.ly_do)}</td>
      <td>${thoat(b.nguoi_bao_cao)}</td>
      <td class="nho-xam">${ngayGio(b.ngay_tao)}</td>
      <td class="phai" style="white-space:nowrap">
        <button class="phu nho" onclick="suaCauHoi(${b.cau_hoi_id})">Xem và sửa</button>
        <button class="phu nho" onclick="boQuaBaoCao(${b.id})">Bỏ qua</button></td>
    </tr>`).join('')}</tbody></table></div>`;
}

async function boQuaBaoCao(id) {
  try {
    await goi('/api/bao-cao/' + id + '/bo-qua', { method: 'POST' });
    hienTB('oTbBaoCao', 'ok', 'Đã bỏ qua báo cáo này.');
    await taiBaoCao();
    await lamMoiSoLieu();
  } catch (loi) { hienTB('oTbBaoCao', 'loi', thoat(loi.message)); }
}

/* ==================================================================
   SINH CÂU HỎI BẰNG AI
   ================================================================== */
// Da bo hang so VAN_BAN_MAU va ham dienMau(): do la cong cu de thu
// nhanh khi dang phat trien, khong con cho dung tren mot trang web
// that - giang vien dan tai lieu cua chinh ho vao.


/* Doc chu trong anh trang tai lieu roi do vao o noi dung, de giang vien
   khoi phai go lai ca trang sach. Khong tu sinh cau hoi ngay: giang vien
   van phai doc lai chu vua nhan dang, dien nguon va giay phep. */
async function docAnhTaiLieu(oTep) {
  const tep = oTep.files && oTep.files[0];
  if (!tep) return;
  oTep.value = '';                       // de chon lai dung anh do van chay

  if (tep.size > 8 * 1024 * 1024) {
    hienKetQuaAI('loi', 'Ảnh lớn hơn 8 MB. Hãy chụp lại ở kích thước nhỏ hơn.');
    return;
  }

  hienKetQuaAI('cho', `Đang đọc chữ trong ảnh “${tep.name}”…`);
  try {
    const bieu = new FormData();
    bieu.append('tep', tep);
    const d = await goi('/api/ai/doc-anh', { method: 'POST', body: bieu });

    const o = document.getElementById('aiVanBan');
    o.value = (o.value.trim() ? o.value.trim() + '\n\n' : '') + d.van_ban;
    o.focus();
    hienKetQuaAI('ok',
      `Đã đọc được ${d.so_ky_tu.toLocaleString('vi-VN')} ký tự từ ảnh và chèn `
      + 'vào ô nội dung tài liệu. Hãy đọc lại một lượt để sửa chỗ nhận dạng '
      + 'sai, điền nguồn và giấy phép, rồi mới bấm Sinh câu hỏi.');
  } catch (loi) {
    hienKetQuaAI('loi', loi.message);
  }
}

function hienKetQuaAI(loai, chu) {
  const lop = { ok: 'tb-ok', loi: 'tb-loi', cho: 'tb-y' }[loai] || 'tb-y';
  document.getElementById('oKetQuaAI').innerHTML =
    `<div class="thong-bao ${lop}">${thoat(chu)}</div>`;
}

/* ==================================================================
   TRANG TRO LY AI

   Trang nay khong chi la o nhap lieu. No tra loi cau hoi quan trong
   nhat ve mo-dun AI: AI de xuat duoc bao nhieu cau, giang vien chap
   nhan bao nhieu, va nhung cau do chiem bao nhieu phan ngan hang.
   Ty le chap nhan tinh tren so cau da duoc xu ly, khong tinh cac cau
   con dang cho, nen khong bi lam dep bang cach de cau treo o hang cho.
   ================================================================== */
const NHAN_TRANG_THAI = {
  da_duyet: ['duyet', 'Đã duyệt'],
  cho_duyet: ['cho', 'Chờ duyệt'],
  tu_choi: ['tuchoi', 'Bị từ chối'],
};

async function taiTongQuanAI() {
  const o = document.getElementById('oTongQuanAI');
  const ls = document.getElementById('oLichSuAI');
  let d;
  try {
    d = await goi('/api/ai/tong-quan');
  } catch (err) {
    o.innerHTML = `<div class="thong-bao tb-loi">Không đọc được số liệu AI: ${thoat(err.message)}</div>`;
    return;
  }

  const ngoai = d.che_do === 'ngoai_tuyen';
  const oSo = [
    ['Câu hỏi AI đề xuất', d.ai_tong, ''],
    ['Giảng viên đã duyệt', d.ai_da_duyet, 'nhan-manh'],
    ['Giảng viên từ chối', d.ai_tu_choi, d.ai_tu_choi ? 'canh-bao' : ''],
    ['Đang chờ duyệt', d.ai_cho_duyet, d.ai_cho_duyet ? 'canh-bao' : ''],
  ];

  o.innerHTML = `
    <div class="the" style="margin-bottom:14px">
      <div class="thong-bao tb-${ngoai ? 'y' : 'ok'}" style="margin-bottom:10px">
        ${thoat(d.mo_ta)}
      </div>
      <div class="nho-xam">Mô hình đang dùng:
      ${ngoai ? thoat(d.mo_hinh) : '<code>' + thoat(d.mo_hinh) + '</code>'}.
      ${ngoai
        ? 'Đặt khóa API vào tệp <code>.env</code> ở thư mục gốc để dùng mô hình thật. Không có khóa thì hệ thống vẫn sinh được câu hỏi bằng thuật toán tại chỗ.'
        : 'Hạn mức được tính theo khóa truy cập, nên mọi giảng viên dùng chung một hạn mức.'}
      </div>
    </div>

    <div class="luoi luoi-4" style="margin-bottom:14px">
      ${oSo.map(([n, v, lop]) => `<div class="o-so ${lop}">
        <div class="nhan">${n}</div><div class="so">${v}</div></div>`).join('')}
    </div>

    <div class="the phang" style="margin-bottom:14px">
      <p style="margin:0 0 8px"><b>Tỷ lệ chấp nhận ${d.ty_le_chap_nhan_ai}%</b> —
      trong số câu hỏi do AI đề xuất đã được giảng viên xem xét, có
      ${d.ai_da_duyet} câu được duyệt và ${d.ai_tu_choi} câu bị từ chối.
      Cùng kỳ, câu hỏi do người soạn thủ công có tỷ lệ chấp nhận
      ${d.ty_le_chap_nhan_nguoi}%.</p>
      <p style="margin:0 0 8px">Các câu hỏi do AI đề xuất và đã qua kiểm duyệt
      hiện chiếm <b>${d.ty_trong_ngan_hang}%</b> ngân hàng câu hỏi đang dùng được
      (${d.ai_da_duyet} trên tổng số câu đã duyệt).</p>
      <p class="nho-xam" style="margin:0">Con số bị từ chối không phải là điểm yếu
      cần giấu: nó cho thấy cổng kiểm duyệt đang thực sự hoạt động. Mô hình chỉ có
      quyền đề xuất, không có quyền đưa câu hỏi tới sinh viên.</p>
    </div>`;

  ls.innerHTML = !d.gan_day.length
    ? '<div class="the phang nho-xam">Chưa có câu hỏi nào do AI đề xuất.</div>'
    : `<div class="the phang"><div class="danh-sach-gon">${d.gan_day.map(c => {
        const [lop, nhan] = NHAN_TRANG_THAI[c.trang_thai] || ['cho', c.trang_thai];
        return `<div class="muc-gon">
          <span>${thoat(c.noi_dung.length > 110 ? c.noi_dung.slice(0, 110) + '…' : c.noi_dung)}
          <br><span class="nho-xam">Nguồn: ${thoat(c.nguon || 'chưa ghi')}</span></span>
          <span class="dau-moc ${lop}">${nhan}</span></div>`;
      }).join('')}</div></div>`;
}

async function sinhCauHoi(e) {
  e.preventDefault();
  const nut = document.getElementById('nutSinh');
  nut.disabled = true;
  nut.textContent = 'Đang xử lý...';
  hienTB('oTbAI', 'tin', 'Đang đọc tài liệu và soạn câu hỏi, vui lòng đợi...', true);
  try {
    const kq = await goi('/api/ai/sinh-cau-hoi', {
      method: 'POST',
      body: JSON.stringify({
        chuong_id: +document.getElementById('aiChuong').value,
        van_ban: document.getElementById('aiVanBan').value,
        so_cau: +document.getElementById('aiSoCau').value,
        nguon: document.getElementById('aiNguon').value.trim(),
        giay_phep: document.getElementById('aiGiayPhep').value,
      }),
    });
    const ten = { gemini: 'Google Gemini', groq: 'Groq', ngoai_tuyen: 'ngoại tuyến' }[kq.che_do];
    hienTB('oTbAI', kq.canh_bao ? 'y' : 'ok',
      `Đã sinh <b>${kq.so_cau_da_tao} câu</b> bằng chế độ <b>${ten}</b>.
       ${thoat(kq.canh_bao)}<br>${thoat(kq.thong_bao)}`, true);
    document.getElementById('oKetQuaAI').innerHTML = `<div class="the">
      <h3>Câu hỏi vừa sinh, đang chờ duyệt</h3>
      ${kq.cau_hoi.map(c => `<div class="o-cau-hoi">
        <div class="de-bai">${thoat(c.noi_dung)}</div>
        ${['a', 'b', 'c', 'd'].map(k => `<div class="nho-xam">
          <b>${k.toUpperCase()}.</b> ${thoat(c['dap_an_' + k])}
          ${c.dap_an_dung === k.toUpperCase() ? '<span class="nhan n-duyet">đúng</span>' : ''}
        </div>`).join('')}
      </div>`).join('')}
      <div class="hang-nut">
        <button onclick="moTrang('trang-kiem-duyet')">Sang trang kiểm duyệt</button>
      </div></div>`;
    await lamMoiSoLieu();
    await taiDanhMuc();
    await taiTongQuanAI();   // so lieu dong gop cua AI doi ngay sau khi sinh
  } catch (loi) {
    hienTB('oTbAI', 'loi', thoat(loi.message), true);
  } finally {
    nut.disabled = false;
    nut.textContent = 'Sinh câu hỏi';
  }
}

/* ==================================================================
   ĐỀ THI
   ================================================================== */
async function capNhatSoCauKhaDung() {
  const o = document.getElementById('oSoCauKhaDung');
  if (!o) return;
  const monId = document.getElementById('deMon').value;
  const chuongId = document.getElementById('deChuong').value;
  if (!monId) { o.textContent = ''; return; }
  try {
    const q = new URLSearchParams({ mon_hoc_id: monId, trang_thai: 'da_duyet', moi_trang: 5 });
    if (chuongId) q.set('chuong_id', chuongId);
    const kq = await goi('/api/cau-hoi?' + q.toString());
    xemTruocDe();
    o.innerHTML = `Phạm vi này hiện có <b>${kq.tong}</b> câu hỏi đã duyệt.` +
      (kq.tong < 5 ? ' <span style="color:var(--vang)">Nên duyệt thêm câu hỏi trước khi ra đề.</span>' : '');
  } catch (e) { o.textContent = ''; }
}

/* ---------------- Ra đề: ngẫu nhiên hay tự chọn từng câu ----------------
   Rut ngau nhien tot khi muon moi nguoi mot de khac nhau. Nhung co luc
   giang vien phai ra DUNG mot bo cau: de on tap truoc ky thi, hoac mot
   de chung de ca lop doi chieu diem voi nhau. Truoc day he thong chi
   lam duoc kieu thu nhat. */

//: Cac ma cau hoi giang vien da chon tay, theo dung thu tu chon
let cauDaChon = [];
//: Kho cau hoi dang hien trong bang chon (da loc theo mon/chuong)
let khoChonCau = [];

function kieuRaDe() {
  const o = document.querySelector('input[name="deKieu"]:checked');
  return o ? o.value : 'ngau_nhien';
}

function doiKieuRaDe() {
  const tuChon = kieuRaDe() === 'tu_chon';
  document.getElementById('oChonCau').hidden = !tuChon;
  // De tu chon thi so cau = so cau da chon, khong cho go tay nua, neu
  // khong con so tren man hinh se lech voi de that.
  document.getElementById('oSoCauNhap').hidden = tuChon;
  if (tuChon) napBangChonCau();
  xemTruocDe();
}

async function napBangChonCau() {
  const o = document.getElementById('bangChonCau');
  const monId = document.getElementById('deMon').value;
  if (!monId) {
    o.innerHTML = '<div class="nho-xam" style="padding:12px">Chọn môn học trước.</div>';
    khoChonCau = [];
    return;
  }
  o.innerHTML = '<div class="nho-xam" style="padding:12px">Đang tải câu hỏi...</div>';
  const chuong = document.getElementById('deChuong').value;
  const q = new URLSearchParams({ trang_thai: 'da_duyet', moi_trang: '100', trang: '1' });
  q.set('mon_hoc_id', monId);
  if (chuong) q.set('chuong_id', chuong);
  try {
    const kq = await goi('/api/cau-hoi?' + q.toString());
    khoChonCau = kq.danh_sach;
    // Bo nhung cau da chon nhung khong con trong pham vi vua doi, de
    // khong gui len may chu mot cau thuoc mon khac.
    const conLai = new Set(khoChonCau.map(c => c.id));
    cauDaChon = cauDaChon.filter(id => conLai.has(id));
    veBangChonCau();
  } catch (loi) {
    o.innerHTML = `<div class="thong-bao tb-loi">${thoat(loi.message)}</div>`;
  }
}

function veBangChonCau() {
  const o = document.getElementById('bangChonCau');
  const tu = (document.getElementById('timCauChon').value || '').trim().toLowerCase();
  const ds = tu ? khoChonCau.filter(c => c.noi_dung.toLowerCase().includes(tu))
                : khoChonCau;
  capNhatDemDaChon();
  if (!ds.length) {
    o.innerHTML = `<div class="nho-xam" style="padding:12px">${
      khoChonCau.length ? 'Không có câu nào khớp từ khóa.'
      : 'Phạm vi này chưa có câu hỏi nào đã duyệt.'}</div>`;
    return;
  }
  o.innerHTML = ds.map(c => {
    const i = cauDaChon.indexOf(c.id);
    return `<label class="dong-chon-cau ${i >= 0 ? 'chon' : ''}">
      <input type="checkbox" ${i >= 0 ? 'checked' : ''}
             onchange="doiChonCau(${c.id}, this.checked)">
      <span class="dcc-stt">${i >= 0 ? i + 1 : ''}</span>
      <span class="dcc-chu">${thoat(c.noi_dung)}
        <small class="nho-xam">${thoat(c.ten_chuong)}</small></span>
      <span class="nhan ${NHAN_KHO[c.do_kho][0]}">${NHAN_KHO[c.do_kho][1]}</span>
    </label>`;
  }).join('');
}

function doiChonCau(id, bat) {
  const i = cauDaChon.indexOf(id);
  if (bat && i < 0) cauDaChon.push(id);
  if (!bat && i >= 0) cauDaChon.splice(i, 1);
  // Khong ve lai ca bang: ve lai thi mat vi tri cuon va mat ca o dang
  // duoc chon, bam lien may cau la phai cuon tim lai tu dau. Chi sua
  // dung nhung gi thay doi.
  capNhatSoThuTuChon();
  capNhatDemDaChon();
  xemTruocDe();
}

/* Danh lai so thu tu trong de cho cac dong dang hien. */
function capNhatSoThuTuChon() {
  document.querySelectorAll('#bangChonCau .dong-chon-cau').forEach(dong => {
    const o = dong.querySelector('input');
    const ma = Number((o.getAttribute('onchange').match(/\d+/) || [0])[0]);
    const i = cauDaChon.indexOf(ma);
    dong.classList.toggle('chon', i >= 0);
    dong.querySelector('.dcc-stt').textContent = i >= 0 ? i + 1 : '';
  });
}

function chonHetCauHien() {
  const tu = (document.getElementById('timCauChon').value || '').trim().toLowerCase();
  khoChonCau
    .filter(c => !tu || c.noi_dung.toLowerCase().includes(tu))
    .forEach(c => { if (!cauDaChon.includes(c.id)) cauDaChon.push(c.id); });
  veBangChonCau();
  xemTruocDe();
}

function boChonHetCau() {
  cauDaChon = [];
  veBangChonCau();
  xemTruocDe();
}

function locBangChonCau() { veBangChonCau(); }

function capNhatDemDaChon() {
  const o = document.getElementById('demDaChon');
  if (o) o.textContent = `Đã chọn ${cauDaChon.length} câu`;
}

async function taoDeThi(e) {
  e.preventDefault();
  const chuong = document.getElementById('deChuong').value;
  const tuChon = kieuRaDe() === 'tu_chon';
  if (tuChon && !cauDaChon.length) {
    hienTB('oTbTaoDe', 'loi', 'Hãy chọn ít nhất một câu hỏi cho đề thi.');
    return;
  }
  try {
    const r = await goi('/api/de-thi', {
      method: 'POST',
      body: JSON.stringify({
        ten_de: document.getElementById('deTen').value.trim(),
        mon_hoc_id: +document.getElementById('deMon').value,
        chuong_id: chuong ? +chuong : null,
        so_cau: tuChon ? cauDaChon.length
                       : +document.getElementById('deSoCau').value,
        thoi_gian_phut: +document.getElementById('deThoiGian').value,
        xao_cau_hoi: document.getElementById('deXaoCau').checked,
        xao_dap_an: document.getElementById('deXaoDapAn').checked,
        cong_khai: document.getElementById('deCongKhai').checked,
        kieu_chon: tuChon ? 'tu_chon' : 'ngau_nhien',
        cau_hoi_ids: tuChon ? cauDaChon : [],
      }),
    });
    hienTB('oTbTaoDe', 'ok',
      `Đã tạo đề thi "${thoat(document.getElementById('deTen').value.trim())}" `
      + `gồm ${r.so_cau} câu.`);
    document.getElementById('deTen').value = '';
    if (tuChon) { boChonHetCau(); }
    await lamMoiSoLieu();
  } catch (loi) { hienTB('oTbTaoDe', 'loi', thoat(loi.message)); }
}

async function taiDeThi() {
  const laGV = toi.vai_tro !== 'sinh_vien';
  document.getElementById('deThiTieuDe').textContent = laGV ? 'Danh sách đề thi' : 'Vào thi';
  const ds = await goi('/api/de-thi');
  const o = document.getElementById('oDeThi');
  if (!ds.length) {
    o.innerHTML = `<div class="the"><div class="trong-rong">
      <span class="bieu-tuong-to">▤</span>
      <p>Chưa có đề thi nào. Đề thi rút câu ngẫu nhiên từ kho câu hỏi đã
      kiểm duyệt, nên cần duyệt đủ câu trước khi ra đề.</p>
      <button onclick="moTrang('trang-tao-de')">Tạo đề thi</button>
      </div></div>`;
    return;
  }
  o.innerHTML = ds.map(d => {
    const thieu = d.so_cau_kha_dung < d.so_cau;
    return `<div class="the">
      <h3>${thoat(d.ten_de)}
        ${!d.cong_khai ? '<span class="nhan n-xam">Riêng tư</span>' : ''}</h3>
      <div class="nho-xam" style="margin-bottom:11px">
        ${thoat(d.ten_mon)}<span class="ngat"></span>${thoat(d.ten_chuong)}</div>
      <div class="bao-bang"><table><tbody>
        <tr><td>Số câu</td><td class="phai">${d.so_cau}</td></tr>
        <tr><td>Thời gian</td><td class="phai">${d.thoi_gian_phut} phút</td></tr>
        <tr><td>Lượt đã làm</td><td class="phai">${d.so_luot_lam}</td></tr>
        ${laGV ? `<tr><td>Người tạo</td><td class="phai">${thoat(d.nguoi_tao)}</td></tr>` : ''}
      </tbody></table></div>
      ${thieu ? `<div class="thong-bao tb-y" style="margin-top:11px">
        Ngân hàng chỉ còn ${d.so_cau_kha_dung} câu đã duyệt, chưa đủ ${d.so_cau} câu.</div>` : ''}
      <div class="hang-nut">
        <button onclick="batDauThi(${d.id})" ${thieu ? 'disabled' : ''}>Vào thi</button>
        ${laGV ? `<button class="phu" onclick="suaDeThi(${d.id})">Sửa</button>
          <button class="phu" onclick="xoaDeThi(${d.id})">Xóa</button>` : ''}
      </div>
    </div>`;
  }).join('');
}

async function suaDeThi(id) {
  const ds = await goi('/api/de-thi');
  const d = ds.find(x => x.id === id);
  if (!d) return;
  const chuong = await goi('/api/chuong?mon_hoc_id=' + d.mon_hoc_id);
  moHopThoai('Sửa đề thi', `
    <div id="htLoi"></div>
    <label>Tên đề thi</label><input id="sdTen" value="${thoat(d.ten_de)}">
    <div class="hang-loc">
      <div><label>Môn học</label><select id="sdMon">${dsMon.map(m =>
        `<option value="${m.id}" ${m.id === d.mon_hoc_id ? 'selected' : ''}>${thoat(m.ten_mon)}</option>`).join('')}</select></div>
      <div><label>Phạm vi</label><select id="sdChuong">
        <option value="">Cả môn</option>${chuong.map(c =>
          `<option value="${c.id}" ${c.id === d.chuong_id ? 'selected' : ''}>${thoat(c.ten_chuong)}</option>`).join('')}
      </select></div>
      <div><label>Số câu</label><input id="sdSoCau" type="number" min="1" max="100" value="${d.so_cau}"></div>
      <div><label>Thời gian (phút)</label><input id="sdThoiGian" type="number" min="1" max="300" value="${d.thoi_gian_phut}"></div>
    </div>
    <label class="hang-kiem"><input type="checkbox" id="sdCongKhai" ${d.cong_khai ? 'checked' : ''}>
      Công khai cho sinh viên</label>`,
    async () => {
      const chuongId = document.getElementById('sdChuong').value;
      await goi('/api/de-thi/' + id, {
        method: 'PUT',
        body: JSON.stringify({
          ten_de: document.getElementById('sdTen').value.trim(),
          mon_hoc_id: +document.getElementById('sdMon').value,
          chuong_id: chuongId ? +chuongId : null,
          so_cau: +document.getElementById('sdSoCau').value,
          thoi_gian_phut: +document.getElementById('sdThoiGian').value,
          cong_khai: document.getElementById('sdCongKhai').checked,
        }),
      });
      await taiDeThi();
    });
}

async function xoaDeThi(id) {
  if (!await hoiXacNhan('Xóa đề thi',
      'Xóa đề thi này? Các bài đã nộp của đề sẽ không xem lại được nữa.',
      'Xóa đề thi', true)) return;
  try {
    await goi('/api/de-thi/' + id, { method: 'DELETE' });
    await taiDeThi();
    await lamMoiSoLieu();
  } catch (loi) { hienTB('oTbDeThi', 'loi', thoat(loi.message)); }
}

/* ---------------- làm bài ---------------- */
async function batDauThi(idDe) {
  try {
    const d = await goi('/api/de-thi/' + idDe + '/bat-dau', { method: 'POST' });
    baiHienTai = d;
    document.querySelectorAll('.trang').forEach(t => t.classList.remove('hien'));
    document.getElementById('trang-lam-bai').classList.add('hien');
    document.querySelectorAll('nav a').forEach(a => a.classList.remove('chon'));
    window.scrollTo(0, 0);
    veBaiThi(d);
    chayDongHo(d.con_lai_giay);
  } catch (loi) { baoLoi(loi.message); }
}

function veBaiThi(d) {
  document.getElementById('oBaiThi').innerHTML =
    d.cau_hoi.map(c => `<div class="o-cau-hoi" id="cau-${c.cau_hoi_id}">
      <div class="de-bai"><span class="stt">Câu ${c.thu_tu}.</span>
        <span>${thoat(c.noi_dung)}</span></div>
      ${c.lua_chon.map(l => `
        <label class="lua-chon" onclick="chonDapAn(this)">
          <input type="radio" name="cau_${c.cau_hoi_id}" value="${l.nhan}">
          <span class="nhan-ky">${l.nhan}.</span>
          <span>${thoat(l.noi_dung)}</span>
        </label>`).join('')}
    </div>`).join('') +
    `<div class="hang-nut" style="margin-bottom:34px">
       <button class="luc" onclick="nopBai()">Nộp bài</button>
       <button class="phu" onclick="huyThi()">Hủy, quay lại</button>
     </div>`;
  capNhatTienDo();
}

function chonDapAn(el) {
  el.parentElement.querySelectorAll('.lua-chon').forEach(x => x.classList.remove('chon'));
  el.classList.add('chon');
  // Mot cai nay nho xiu (0.18 giay) nhung lam viec bam dap an co cam
  // giac an tay. Go lop ra truoc roi ep trinh duyet tinh lai, neu khong
  // bam lai dung o cu thi hieu ung khong chay lan hai.
  el.classList.remove('vua-chon');
  void el.offsetWidth;
  el.classList.add('vua-chon');
  // Danh dau ca o cau hoi la da lam, de khi cuon nhanh qua bai van
  // thay ngay con cau nao chua dung toi.
  const oCau = el.closest('.o-cau-hoi');
  if (oCau) oCau.classList.add('da-lam');
  setTimeout(capNhatTienDo, 0);
}

//: Da bao "da tra loi het" chua - chi bao mot lan moi bai
let daBaoLamXong = false;

function capNhatTienDo() {
  if (!baiHienTai) return;
  const xong = baiHienTai.cau_hoi.filter(c =>
    document.querySelector(`input[name="cau_${c.cau_hoi_id}"]:checked`)).length;
  const tong = baiHienTai.so_cau || 1;
  const o = document.getElementById('tienDo');
  if (o) o.textContent = `Đã trả lời ${xong}/${tong} câu`;

  const vach = document.getElementById('vachTienDo');
  if (vach) {
    vach.style.width = Math.round((xong / tong) * 100) + '%';
    vach.classList.toggle('du', xong === tong);
  }
  // Tra loi het thi bao mot cau, khong giuc nop: con thi gio thi xem
  // lai la viec nen lam.
  if (xong === tong && !daBaoLamXong) {
    daBaoLamXong = true;
    baoTin('Đã trả lời hết. Còn thời gian thì xem lại rồi hãy nộp.', 'ok', 6);
  }
}

function chayDongHo(giay) {
  const o = document.getElementById('oDongHo');
  clearInterval(boDem);
  daBaoLamXong = false;

  // Dung khung MOT LAN roi moi giay chi sua lai con so. Truoc day ham
  // nay ve lai ca khung moi giay, nen thanh tien do bi dung lai tu dau
  // moi lan dong ho nhay va khong bao gio chay muot duoc.
  o.innerHTML = `<div class="dh-trai">
      <div class="ten-de">${thoat(baiHienTai.ten_de)}</div>
      <div class="phu-de">${thoat(baiHienTai.ten_mon)}<span class="ngat"></span>${baiHienTai.so_cau} câu
       <span class="ngat"></span><span id="tienDo"></span></div>
      <div class="rt-vach"><div id="vachTienDo" style="width:0%"></div></div>
    </div>
    <div class="dh-phai">
      <div class="dem-gio" id="oDemGio">--:--</div>
      <div class="tien-do">thời gian còn lại</div>
    </div>`;

  const oGio = document.getElementById('oDemGio');
  const ve = () => {
    const p = Math.floor(giay / 60), s = giay % 60;
    oGio.textContent = `${p}:${String(s).padStart(2, '0')}`;
    // Hai muc canh bao chu khong mot: 5 phut doi sang mau vang de nguoi
    // lam bat dau liec dong ho, 1 phut moi chuyen do va nhap nhay.
    o.classList.toggle('sap-het', giay <= 300 && giay > 60);
    o.classList.toggle('gap', giay <= 60);
    capNhatTienDo();
  };
  ve();
  boDem = setInterval(() => {
    giay--;
    if (giay <= 0) {
      clearInterval(boDem);
      baoTin('Đã hết giờ làm bài. Hệ thống tự động nộp bài của bạn.', 'y', 8);
      nopBai(true);
      return;
    }
    ve();
  }, 1000);
}

async function huyThi(khongHoi) {
  if (!khongHoi && !await hoiXacNhan('Hủy bài làm',
      'Hủy bài làm này? Kết quả sẽ không được lưu.',
      'Hủy bài làm', true)) return;
  clearInterval(boDem);
  baiHienTai = null;
  if (!khongHoi) moTrang('trang-de-thi');
}

async function nopBai(tuDong) {
  if (!baiHienTai) return;
  const chuaLam = baiHienTai.cau_hoi.filter(c =>
    !document.querySelector(`input[name="cau_${c.cau_hoi_id}"]:checked`)).length;
  if (!tuDong) {
    const hoi = chuaLam
      ? `Bạn còn ${chuaLam} câu chưa trả lời. Những câu bỏ trống bị tính là sai.`
      : 'Bài làm sẽ được chấm ngay và không sửa lại được.';
    if (!await hoiXacNhan('Nộp bài thi', hoi, 'Nộp bài')) return;
  }
  clearInterval(boDem);

  const dapAn = baiHienTai.cau_hoi.map(c => {
    const chon = document.querySelector(`input[name="cau_${c.cau_hoi_id}"]:checked`);
    return { cau_hoi_id: c.cau_hoi_id, dap_an_chon: chon ? chon.value : null };
  });

  const bai = baiHienTai;
  baiHienTai = null;
  try {
    const kq = await goi('/api/bai-lam/' + bai.bai_lam_id + '/nop', {
      method: 'POST', body: JSON.stringify({ dap_an: dapAn }),
    });
    veKetQuaBai(kq, bai.ten_de);
    await lamMoiSoLieu();
  } catch (loi) {
    baoLoi(loi.message);
    moTrang('trang-de-thi');
  }
}

function veKetQuaBai(kq, tenDe) {
  const o = document.getElementById('oDongHo');
  o.classList.remove('gap', 'sap-het');
  o.innerHTML = `<div><div class="ten-de">Kết quả: ${thoat(tenDe || '')}</div>
    <div class="phu-de">Bài làm đã được chấm xong</div></div>`;
  document.getElementById('oBaiThi').innerHTML = veChiTietKetQua(kq, true);
  chayHieuUngKetQua();
}

/* Chay cac hieu ung cua man ket qua: diem dem len, vong tron ve dan,
   cac thanh theo chuong moc len lech nhau mot nhip.
   Goi SAU khi HTML da nam trong trang. */
function chayHieuUngKetQua() {
  const giam = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const oDiem = document.getElementById('soDiem');
  if (oDiem) {
    const dich = Number(oDiem.dataset.diem) || 0;
    if (giam) oDiem.textContent = dich.toFixed(1);
    else demLenThapPhan(oDiem, dich);
  }

  const vong = document.getElementById('vongDiem');
  if (vong) {
    const den = vong.dataset.den;
    // Doi mot khung hinh roi moi doi gia tri, neu khong trinh duyet gop
    // ca hai lan dat thuoc tinh lam mot va khong con gi de chuyen.
    if (giam) vong.style.strokeDashoffset = den;
    else requestAnimationFrame(() => { vong.style.strokeDashoffset = den; });
  }

  document.querySelectorAll('.vach-chay').forEach((v, i) => {
    const dich = v.style.getPropertyValue('--dich');
    if (giam) { v.style.width = dich; return; }
    setTimeout(() => { v.style.width = dich; }, 260 + i * 90);
  });
}

/* Dem len co mot chu so thap phan, dung cho diem (7.5). demLen() o
   tren chi chay voi so nguyen. */
function demLenThapPhan(o, dich) {
  const batDau = performance.now();
  const DAI = 900;
  const buoc = luc => {
    const t = Math.min(1, (luc - batDau) / DAI);
    const d = 1 - Math.pow(1 - t, 3);
    o.textContent = (dich * d).toFixed(1);
    if (t < 1) requestAnimationFrame(buoc);
  };
  requestAnimationFrame(buoc);
}

/* Mot cau sau khi nop bai.

   Noi that va noi viec lam duoc tiep theo, khong khen suong. Diem thap
   ma vo tay thi nguoi hoc biet ngay la may noi cho co, con mang nhiec
   thi ho bo luon - ca hai deu phan tac dung. Cau nao co the chi ra
   chuong hut nhieu nhat thi chi luon, de nguoi hoc biet lam gi tiep. */
function loiSauBai(diem, tyLe, kq) {
  const yeu = (kq.theo_chuong || [])
    .filter(c => c.tong >= 2 && c.ty_le < 60)
    .sort((a, b) => a.ty_le - b.ty_le)[0];

  if (tyLe === 1) return 'Đúng cả bài. Thử một đề khó hơn xem sao.';
  if (diem >= 9) return 'Gần như trọn vẹn — chỉ còn vài câu lẻ để gỡ nốt.';
  if (diem >= 8) return yeu
    ? `Nắm bài khá chắc. Gỡ nốt ${yeu.ten_chuong} là đẹp.`
    : 'Nắm bài khá chắc rồi.';
  if (diem >= 6.5) return yeu
    ? `Qua được rồi. Phần hụt nhiều nhất là ${yeu.ten_chuong}.`
    : 'Qua được rồi, ôn thêm chút nữa cho chắc.';
  if (diem >= 5) return yeu
    ? `Vừa đủ qua. Ôn lại ${yeu.ten_chuong} trước khi thi thật.`
    : 'Vừa đủ qua. Xem lại các câu sai bên dưới rồi làm lại một lượt.';
  if (diem >= 3) return yeu
    ? `Chưa qua, nhưng hụt chủ yếu ở ${yeu.ten_chuong} — ôn đúng phần đó là lên.`
    : 'Chưa qua. Xem lại các câu sai bên dưới, hỏi trợ giảng câu nào chưa hiểu.';
  return 'Phần này còn mới với bạn. Đọc lại lời giải từng câu bên dưới, '
       + 'hỏi trợ giảng chỗ nào chưa thông, rồi làm lại.';
}

function veChiTietKetQua(kq, vuaNop) {
  const theoChuong = kq.theo_chuong.map(c => `
    <div style="margin-bottom:11px">
      <div style="display:flex;justify-content:space-between;font-size:13.5px;margin-bottom:3px">
        <span>${thoat(c.ten_chuong)}</span>
        <span><b>${c.dung}/${c.tong}</b> (${c.ty_le}%)</span>
      </div>
      <div class="vach"><div class="vach-chay" style="width:0%;--dich:${Math.max(c.ty_le, 2)}%;background:${mauTyLe(c.ty_le)}"></div></div>
    </div>`).join('');

  const chiTiet = kq.chi_tiet.map(c => `<div class="o-cau-hoi">
    <div class="de-bai">
      <span class="stt">Câu ${c.thu_tu}.</span>
      <span>${thoat(c.noi_dung)}</span>
      <span class="nhan n-xam" title="Mã câu hỏi, dùng để hỏi trợ giảng">#${c.cau_hoi_id}</span>
      <span class="nhan ${c.dung ? 'n-duyet' : 'n-tuchoi'}">${c.dung ? 'Đúng' : 'Sai'}</span>
    </div>
    ${(c.lua_chon || []).map(l => {
      let lop = '';
      if (l.nhan === c.dap_an_dung) lop = 'dung';
      else if (l.nhan === c.da_chon) lop = 'sai';
      return `<div class="lua-chon ${lop}" style="cursor:default">
        <span class="nhan-ky">${l.nhan}.</span><span>${thoat(l.noi_dung)}</span>
        ${l.nhan === c.da_chon ? '<span class="nhan n-xam day-phai">bạn chọn</span>' : ''}
      </div>`;
    }).join('')}
    ${!c.da_chon ? '<div class="nho-xam">Bạn không trả lời câu này</div>' : ''}
    ${c.giai_thich ? `<div class="giai-thich"><b>Giải thích:</b> ${thoat(c.giai_thich)}</div>` : ''}
    <div class="hang-nut sat">
      <button class="phu nho" onclick="hoiVeCau(${c.cau_hoi_id})">
        ✦ Nhờ trợ giảng giảng lại</button>
      <button class="phu nho" onclick="baoCao(${c.cau_hoi_id})">Báo cáo câu hỏi này</button>
    </div>
  </div>`).join('');

  const diem = kq.diem;
  const tyLe = kq.tong_so_cau ? kq.so_cau_dung / kq.tong_so_cau : 0;
  const mau = diem >= 5 ? 'var(--luc)' : 'var(--do)';
  const CHU_VI = 326.7;   // chu vi vong tron ban kinh 52

  return `
    <div class="the o-ket-qua">
      <div class="kq-vong">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle class="kq-nen" cx="60" cy="60" r="52"></circle>
          <circle class="kq-chay" id="vongDiem" cx="60" cy="60" r="52"
                  stroke="${mau}"
                  stroke-dasharray="${CHU_VI}"
                  stroke-dashoffset="${CHU_VI}"
                  data-den="${(CHU_VI * (1 - tyLe)).toFixed(1)}"></circle>
        </svg>
        <div class="kq-giua">
          <div class="diem-to" id="soDiem" style="color:${mau}"
               data-diem="${diem}">0.0</div>
          <div class="kq-nhan">điểm</div>
        </div>
      </div>
      <div class="kq-loi">${thoat(loiSauBai(diem, tyLe, kq))}</div>
      <div style="text-align:center;color:var(--chu-nhat);margin-top:5px">
        Đúng <b>${kq.so_cau_dung}/${kq.tong_so_cau}</b> câu<!--
        -->${vuaNop && kq.diem_thuong_nhan_duoc ? `, nhận <b>${kq.diem_thuong_nhan_duoc}</b> điểm thưởng` : ''}<!--
        -->${kq.thoi_gian_lam_giay != null ? `, làm trong ${phutGiay(kq.thoi_gian_lam_giay)}` : ''}
      </div>
      ${kq.nop_tre ? `<div class="thong-bao tb-y" style="margin-top:13px">
        Bài nộp sau thời gian quy định nên không được cộng điểm thưởng.</div>` : ''}
    </div>
    <div class="the"><h3>Mức độ nắm bài theo chương</h3>${theoChuong}</div>
    <div class="the phang" style="background:transparent;border:none;padding:0;margin-bottom:6px">
      <h3 style="margin:14px 0 10px">Xem lại từng câu</h3></div>
    ${chiTiet}
    <div class="hang-nut" style="margin-bottom:34px">
      <button onclick="moTrang('trang-de-thi')">Về danh sách đề</button>
      <button class="phu" onclick="moTrang('trang-ket-qua')">Lịch sử làm bài</button>
      <button class="phu" onclick="moTrang('trang-diem-yeu')">Điểm yếu của tôi</button>
    </div>`;
}

function baoCao(idCau) {
  moHopThoai('Báo cáo câu hỏi', `
    <div id="htLoi"></div>
    <p class="nho-xam" style="margin-bottom:9px">
      Báo cáo của bạn gửi thẳng tới giảng viên phụ trách. Câu hỏi vẫn dùng
      bình thường cho tới khi giảng viên xem xét — không có chuyện câu hỏi
      tự bị gỡ vì nhiều người báo cáo. Mỗi người chỉ báo cáo một lần.</p>
    <label>Sai ở chỗ nào <span class="bat-buoc">*</span></label>
    <textarea id="htLyDoBC" placeholder="VD: đáp án đúng phải là C chứ không phải B, vì Điều 651 ghi..."></textarea>
    <small class="goi-y">Viết cụ thể giúp giảng viên kiểm chứng nhanh. Ít nhất 10 ký tự.</small>`,
    async () => {
      const ly_do = document.getElementById('htLyDoBC').value.trim();
      if (ly_do.length < 10)
        throw new Error('Hãy nêu rõ câu hỏi sai ở chỗ nào, ít nhất 10 ký tự');
      const kq = await goi('/api/cau-hoi/' + idCau + '/bao-cao', {
        method: 'POST', body: JSON.stringify({ ly_do }),
      });
      baoTin(kq.thong_bao || 'Đã gửi báo cáo tới giảng viên. Cảm ơn bạn.',
             'ok', 7);
    });
}

/* ==================================================================
   KẾT QUẢ VÀ ĐIỂM YẾU
   ================================================================== */
async function taiKetQua() {
  const ds = await goi('/api/ket-qua');
  const o = document.getElementById('oKetQua');
  if (!ds.length) {
    o.innerHTML = `<div class="trong"><span class="bieu-tuong-to">✓</span>
      Bạn chưa làm bài thi nào.<br>
      <button style="margin-top:13px" onclick="moTrang('trang-de-thi')">Vào thi ngay</button></div>`;
    return;
  }
  const diem = ds.map(b => b.diem || 0);
  const tb = (diem.reduce((a, b) => a + b, 0) / diem.length).toFixed(2);
  o.innerHTML = `
    <div class="luoi luoi-4" style="margin-bottom:16px">
      <div class="o-so"><div class="nhan">Bài đã làm</div><div class="so">${ds.length}</div></div>
      <div class="o-so"><div class="nhan">Điểm trung bình</div><div class="so">${tb}</div></div>
      <div class="o-so"><div class="nhan">Điểm cao nhất</div><div class="so">${Math.max(...diem)}</div></div>
      <div class="o-so"><div class="nhan">Số bài đạt</div><div class="so">${diem.filter(d => d >= 5).length}</div></div>
    </div>
    <div class="bao-bang"><table>
      <thead><tr><th>Đề thi</th><th>Môn</th><th class="giua">Điểm</th>
        <th class="giua">Số câu đúng</th><th>Ngày nộp</th><th></th></tr></thead>
      <tbody>${ds.map(b => `<tr>
        <td>${thoat(b.ten_de)}${b.nop_tre ? '<span class="nhan n-cho">nộp trễ</span>' : ''}</td>
        <td class="nho-xam">${thoat(b.ten_mon)}</td>
        <td class="giua"><b style="color:${b.diem >= 5 ? 'var(--luc)' : 'var(--do)'}">${b.diem}</b></td>
        <td class="giua">${b.so_cau_dung}/${b.tong_so_cau}</td>
        <td class="nho-xam">${ngayGio(b.ngay_nop)}</td>
        <td class="phai"><button class="phu nho" onclick="xemLaiBai(${b.id})">Xem lại</button></td>
      </tr>`).join('')}</tbody></table></div>`;
}

async function xemLaiBai(id) {
  // Nho trang goc de nguoi dung quay ve dung cho vua dung, thay vi bi
  // ket lai o man hinh xem bai khong co loi ra.
  const tuTrang = trangHienTai || 'trang-ket-qua';
  try {
    const kq = await goi('/api/bai-lam/' + id);
    document.querySelectorAll('.trang').forEach(t => t.classList.remove('hien'));
    document.getElementById('trang-lam-bai').classList.add('hien');
    window.scrollTo(0, 0);
    const o = document.getElementById('oDongHo');
    o.classList.remove('gap', 'sap-het');
    o.innerHTML = `<div><div class="ten-de">Xem lại: ${thoat(kq.ten_de)}</div>
      <div class="phu-de">Nộp lúc ${ngayGio(kq.ngay_nop)}</div></div>
      <button class="phu nho" onclick="moTrang('${tuTrang}')">← Quay lại</button>`;
    document.getElementById('oBaiThi').innerHTML = veChiTietKetQua(kq, false);
    // Xem lai bai cu cung chay hieu ung, neu khong vong tron dung o 0
    // va diem dung o 0.0 - trong nhu man hinh bi hong.
    chayHieuUngKetQua();
  } catch (loi) { baoLoi(loi.message); }
}

async function taiDiemYeu() {
  const ds = await goi('/api/diem-yeu');
  const o = document.getElementById('oDiemYeu');
  if (!ds.length) {
    o.innerHTML = `<div class="trong-rong"><span class="bieu-tuong-to">◔</span>
      <p>Chưa đủ dữ liệu để chỉ ra điểm yếu. Làm ít nhất một bài thi là hệ
      thống tính được bạn đúng bao nhiêu phần trăm ở từng chương.</p>
      <button onclick="moTrang('trang-de-thi')">Vào thi</button></div>`;
    return;
  }
  // Xep chuong yeu nhat len dau: trang nay de biet NEN ON GI TRUOC,
  // nen thu tu phai tra loi dung cau hoi do.
  ds.sort((a, b) => a.ty_le - b.ty_le);
  const yeu = ds.filter(c => c.ty_le < 60);

  // Moi chuong phai bam duoc vao. Truoc day trang nay chi ve ra may cai
  // thanh mau roi de do: nguoi hoc biet minh yeu Chuong 3 nhung khong
  // co duong nao di tiep tu day.
  o.innerHTML = `
    ${yeu.length ? `<div class="thong-bao tb-y">
      Bạn nên ôn lại ${yeu.length} chương có tỷ lệ đúng dưới 60%. Yếu nhất là
      <b>${thoat(yeu[0].ten_chuong)}</b> — bấm <b>Ôn chương này</b> ở dòng đầu
      để xem lại các câu của chương đó.</div>`
      : '<div class="thong-bao tb-ok">Bạn đang nắm tốt tất cả các chương đã học. Thử một đề khó hơn xem sao.</div>'}
    ${ds.map(c => `<div class="dong-diem-yeu ${c.ty_le < 60 ? 'yeu' : ''}">
      <div class="dy-dau">
        <span><b>${thoat(c.ten_chuong)}</b>
          <span class="nho-xam"><span class="ngat"></span>${thoat(c.ten_mon)}</span></span>
        <span class="dy-so">${c.dung}/${c.tong} câu (<b>${c.ty_le}%</b>)</span>
      </div>
      <div class="vach"><div style="width:${Math.max(c.ty_le, 2)}%;background:${mauTyLe(c.ty_le)}"></div></div>
      <div class="hang-nut sat">
        <button class="phu nho" onclick="onChuong(${c.mon_hoc_id},${c.chuong_id})">
          Ôn chương này</button>
        <button class="phu nho" onclick="moTrang('trang-de-thi')">
          Làm một đề ${thoat(c.ten_mon)}</button>
      </div>
    </div>`).join('')}`;
}

/* ==================================================================
   BẢNG XẾP HẠNG
   ================================================================== */
async function taiXepHang() {
  const ds = await goi('/api/bang-xep-hang');
  const o = document.getElementById('oXepHang');
  if (!ds.length) {
    o.innerHTML = `<div class="trong-rong">
      <p>Chưa ai có điểm thưởng. Bảng sẽ có tên ngay khi có người đóng góp
      câu hỏi được duyệt hoặc hoàn thành bài thi.</p></div>`;
    veViTriToi([]);
    return;
  }
  // Ba hang dau duoc buc, phan con lai la bang. Doi chieu bang ID chu
  // khong phai ho ten: hai nguoi trung ten se cung bi to sang, con ai
  // de ten trong thi khop nham voi nguoi khac.
  const laToi = n => n.id === toi.id;
  const buc = ds.slice(0, 3);
  const con = ds.slice(3);
  const HUY = ['🥇', '🥈', '🥉'];
  const THU = ['Nhất', 'Nhì', 'Ba'];

  o.innerHTML = `
    ${buc.length ? `<div class="buc-xep-hang">
      ${buc.map(n => `<div class="buc ${laToi(n) ? 'toi' : ''} buc-${n.hang}">
        <div class="buc-huy">${HUY[n.hang - 1]}</div>
        <div class="buc-ten">${thoat(n.ho_ten)}
          ${laToi(n) ? '<span class="nhan n-xanh">bạn</span>' : ''}</div>
        ${n.lop ? `<div class="buc-lop">${thoat(n.lop)}</div>` : ''}
        <div class="buc-diem">${n.diem_thuong}<small>điểm</small></div>
        <div class="buc-phu">${n.so_bai_da_lam} bài · ${n.so_cau_dong_gop} câu đóng góp</div>
        <div class="buc-thu">Hạng ${THU[n.hang - 1]}</div>
      </div>`).join('')}
    </div>` : ''}
    ${con.length ? `<div class="bao-bang"><table>
      <thead><tr><th class="giua" style="width:56px">Hạng</th><th>Họ tên</th>
        <th class="giua">Bài đã làm</th><th class="giua">Điểm TB</th>
        <th class="giua">Câu đóng góp</th><th class="giua">Điểm thưởng</th></tr></thead>
      <tbody>${con.map(n => `<tr class="${laToi(n) ? 'hang-toi' : ''}">
        <td class="giua"><b>${n.hang}</b></td>
        <td>${thoat(n.ho_ten)}
          ${laToi(n) ? '<span class="nhan n-xanh">bạn</span>' : ''}
          ${n.lop ? `<div class="nho-xam">${thoat(n.lop)}</div>` : ''}</td>
        <td class="giua">${n.so_bai_da_lam}</td>
        <td class="giua">${n.so_bai_da_lam ? n.diem_trung_binh : '—'}</td>
        <td class="giua">${n.so_cau_dong_gop}</td>
        <td class="giua"><b style="color:var(--chinh)">${n.diem_thuong}</b></td>
      </tr>`).join('')}</tbody></table></div>` : ''}`;
  veViTriToi(ds);
}

/* ==================================================================
   THỐNG KÊ
   ================================================================== */
async function taiChonDeThongKe() {
  const ds = await goi('/api/de-thi');
  const s = document.getElementById('tkDeThi');
  s.innerHTML = ds.map(d =>
    `<option value="${d.id}">${thoat(d.ten_de)} (${d.so_luot_lam} lượt)</option>`).join('');
  if (!ds.length) s.innerHTML = '<option value="">Chưa có đề thi</option>';
}

async function xemThongKe() {
  const id = document.getElementById('tkDeThi').value;
  if (!id) return;
  const d = await goi('/api/thong-ke/de-thi/' + id);
  thongKeHienTai = id;
  const o = document.getElementById('oThongKe');
  if (!d.so_bai) {
    o.innerHTML = `<div class="the"><div class="trong-rong">
      <span class="bieu-tuong-to">◫</span>
      <p>Chưa có sinh viên nào nộp bài đề này. Kiểm tra xem đề đã được công
      khai cho sinh viên chưa.</p>
      <button class="phu" onclick="moTrang('trang-ds-de')">Xem danh sách đề</button>
      </div></div>`;
    return;
  }
  const maxCot = Math.max(...d.pho_diem.map(p => p.so_luong), 1);
  o.innerHTML = `
    <div class="luoi luoi-4" style="margin-bottom:16px">
      <div class="o-so"><div class="nhan">Bài đã nộp</div><div class="so">${d.so_bai}</div></div>
      <div class="o-so"><div class="nhan">Điểm trung bình</div><div class="so">${d.diem_trung_binh}</div></div>
      <div class="o-so"><div class="nhan">Điểm cao nhất</div><div class="so">${d.diem_cao_nhat}</div></div>
      <div class="o-so"><div class="nhan">Tỷ lệ đạt (≥5)</div><div class="so">${d.ty_le_dat}%</div></div>
    </div>
    <div class="the">
      <h3>Phổ điểm</h3>
      <div style="display:flex;align-items:flex-end;gap:11px;height:165px;padding-top:11px">
        ${d.pho_diem.map(p => `
          <div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;height:100%;justify-content:flex-end">
            <div style="font-size:13px;font-weight:700">${p.so_luong}</div>
            <div style="width:100%;background:var(--chinh);border-radius:5px 5px 0 0;
              height:${(p.so_luong / maxCot) * 100}%;min-height:${p.so_luong ? '6px' : '2px'};
              opacity:${p.so_luong ? 1 : .22}"></div>
            <div class="nho-xam" style="white-space:nowrap">${p.khoang}</div>
          </div>`).join('')}
      </div>
    </div>
    <div class="the">
      <h3>Bảng điểm chi tiết
        <button class="phu nho day-phai" onclick="taiBangDiem()">Tải CSV</button></h3>
      <div class="bao-bang"><table>
        <thead><tr><th class="giua" style="width:52px">#</th><th>Sinh viên</th><th>Tài khoản</th>
          <th class="giua">Điểm</th><th class="giua">Đúng</th><th>Nộp lúc</th><th></th></tr></thead>
        <tbody>${d.bai_lam.map((b, i) => `<tr>
          <td class="giua">${i + 1}</td>
          <td>${thoat(b.sinh_vien)}${b.nop_tre ? '<span class="nhan n-cho">trễ</span>' : ''}</td>
          <td class="nho-xam">${thoat(b.ten_dang_nhap)}</td>
          <td class="giua"><b style="color:${b.diem >= 5 ? 'var(--luc)' : 'var(--do)'}">${b.diem}</b></td>
          <td class="giua">${b.so_cau_dung}/${b.tong_so_cau}</td>
          <td class="nho-xam">${ngayGio(b.ngay_nop)}</td>
          <td class="phai"><button class="phu nho" onclick="xemLaiBai(${b.bai_lam_id})">Xem bài</button></td>
        </tr>`).join('')}</tbody>
      </table></div>
    </div>`;
}

function taiBangDiem() {
  const id = document.getElementById('tkDeThi').value;
  if (!id) { baoLoi('Chưa chọn đề thi'); return; }
  // Tải kèm mã xác thực nên phải lấy qua fetch rồi tạo liên kết tạm
  fetch('/api/thong-ke/de-thi/' + id + '/xuat', {
    headers: { Authorization: 'Bearer ' + token },
  }).then(r => {
    if (!r.ok) throw new Error('Không tải được bảng điểm');
    return r.blob();
  }).then(b => {
    const url = URL.createObjectURL(b);
    const a = document.createElement('a');
    a.href = url;
    a.download = `BangDiem_De${id}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }).catch(e => baoLoi(e.message));
}

async function taiCauHoiKho() {
  const ds = await goi('/api/thong-ke/cau-hoi-kho');
  const o = document.getElementById('oCauHoiKho');
  if (!ds.length) {
    o.innerHTML = `<div class="trong"><span class="bieu-tuong-to">◍</span>
      Chưa đủ dữ liệu. Cần câu hỏi xuất hiện ít nhất 3 lần trong các bài thi.</div>`;
    return;
  }
  // Xep cau co ty le dung THAP NHAT len dau: do la cau can giang lai
  // truoc tien, va cung la cau dang nghi nhat ve chat luong.
  ds.sort((a, b) => a.ty_le_dung - b.ty_le_dung
                 || b.so_lan_xuat_hien - a.so_lan_xuat_hien);
  o.innerHTML = `<p class="nho-xam" style="margin-bottom:13px">
      Xếp theo tỷ lệ đúng thấp nhất trước. Hai cách đọc bảng này: câu nào
      nhiều người sai thì nên giảng lại phần đó; còn câu khai báo là
      <b>Dễ</b> mà tỷ lệ đúng rất thấp thì nhiều khả năng bản thân câu hỏi
      tối nghĩa hoặc đáp án có vấn đề.</p>
    <div class="bao-bang"><table>
    <thead><tr><th style="min-width:260px">Nội dung</th><th>Chương</th>
      <th class="giua">Độ khó khai báo</th><th class="giua">Số lần dùng</th>
      <th class="giua">Tỷ lệ đúng</th><th></th></tr></thead>
    <tbody>${ds.map(c => `<tr>
      <td>${thoat(c.noi_dung)}</td>
      <td class="nho-xam">${thoat(c.ten_chuong)}</td>
      <td class="giua"><span class="nhan ${NHAN_KHO[c.do_kho_khai_bao][0]}">${NHAN_KHO[c.do_kho_khai_bao][1]}</span></td>
      <td class="giua">${c.so_lan_xuat_hien}</td>
      <td class="giua"><b style="color:${mauTyLe(c.ty_le_dung)}">${c.ty_le_dung}%</b></td>
      <td class="phai"><button class="phu nho" onclick="suaCauHoi(${c.id})">Xem và sửa</button></td>
    </tr>`).join('')}</tbody></table></div>`;
}

/* ==================================================================
   HỒ SƠ
   ================================================================== */
async function taiHoSo() {
  taiHanMucAI();          // chay song song, khong bat trang doi nhau
  const d = await goi('/api/toi');
  toi = { ...toi, ...d };
  const laSV = d.vai_tro === 'sinh_vien';
  // Ho ten de trong luc dang ky thi may chu tam luu bang ten dang nhap.
  // Khong do nguyen chuoi do vao o nhap, neu khong nguoi dung tuong minh
  // da khai ho ten that roi.
  document.getElementById('hsHoTen').value =
    d.ho_ten === d.ten_dang_nhap ? '' : (d.ho_ten || '');
  document.getElementById('hsEmail').value = d.email || '';
  document.getElementById('hsSoDienThoai').value = d.so_dien_thoai || '';
  document.getElementById('hsMaSinhVien').value = d.ma_sinh_vien || '';
  document.getElementById('hsLop').value = d.lop || '';
  document.getElementById('hsNganh').value = d.nganh || '';
  document.getElementById('hsDonVi').value = d.don_vi || '';
  document.getElementById('oHoSoSinhVien').style.display = laSV ? 'block' : 'none';
  document.getElementById('oHoSoGiangVien').style.display = laSV ? 'none' : 'block';

  document.getElementById('oTomTatHoSo').innerHTML = `
    <div class="bao-bang"><table><tbody>
      <tr><td>Tên đăng nhập</td><td class="phai"><b>${thoat(d.ten_dang_nhap)}</b></td></tr>
      <tr><td>Vai trò</td><td class="phai">${nhanVaiTro(d.vai_tro)}</td></tr>
      ${laSV ? `
      <tr><td>Mã sinh viên</td><td class="phai">${thoat(d.ma_sinh_vien) || '<span class="nho-xam">chưa điền</span>'}</td></tr>
      <tr><td>Lớp</td><td class="phai">${thoat(d.lop) || '<span class="nho-xam">chưa điền</span>'}</td></tr>
      <tr><td>Ngành</td><td class="phai">${thoat(d.nganh) || '<span class="nho-xam">chưa điền</span>'}</td></tr>`
      : `<tr><td>Đơn vị</td><td class="phai">${thoat(d.don_vi) || '<span class="nho-xam">chưa điền</span>'}</td></tr>`}
      ${laSV ? `
      <tr><td>Điểm thưởng</td><td class="phai"><b style="color:var(--chinh)">${d.diem_thuong}</b></td></tr>
      <tr><td>Câu đã đóng góp</td><td class="phai">${d.so_cau_dong_gop}</td></tr>
      <tr><td>Bài thi đã làm</td><td class="phai">${d.so_bai_da_lam}</td></tr>
      <tr><td>Điểm trung bình</td><td class="phai">${d.so_bai_da_lam ? d.diem_trung_binh : '—'}</td></tr>`
      : `
      <tr><td>Câu hỏi đã soạn</td><td class="phai">${d.so_cau_dong_gop}</td></tr>
      <tr><td>Câu đã kiểm duyệt</td><td class="phai">${d.so_cau_da_duyet ?? 0}</td></tr>`}
      <tr><td>Tham gia từ</td><td class="phai">${ngayGio(d.ngay_tao)}</td></tr>
    </tbody></table></div>`;

  // Khoi diem thuong chi co nghia voi sinh vien. Giang vien khong bao
  // gio co diem (diem thuong la cua nguoi hoc, va bang xep hang cung
  // chi liet ke sinh vien), nen hien "Diem thuong 0" kem mot lich su
  // rong chi lam ho tuong he thong dem sai.
  const oKhoiDiem = document.getElementById('khoiLichSuDiem');
  if (oKhoiDiem) oKhoiDiem.hidden = !laSV;
  if (laSV) {
    document.getElementById('oLichSuDiem').innerHTML = d.lich_su_diem.length
      ? `<div class="bao-bang"><table><tbody>${d.lich_su_diem.map(n => `<tr>
          <td>${thoat(n.ly_do)}<div class="nho-xam">${ngayGio(n.ngay)}</div></td>
          <td class="phai"><b style="color:var(--luc)">+${n.so_diem}</b></td>
        </tr>`).join('')}</tbody></table></div>`
      : `<div class="trong-rong">
          <div class="tr-ky">★</div>
          <b>Chưa có điểm thưởng nào</b>
          <p>Làm xong một bài thi được +5 điểm, bài từ 8.0 trở lên thêm +10,
          và mỗi câu hỏi bạn gửi được giảng viên duyệt được +10.</p>
          <button onclick="moTrang('trang-de-thi')">Vào thi</button>
        </div>`;
  }
}

async function luuHoSo(e) {
  e.preventDefault();
  try {
    await goi('/api/ho-so', {
      method: 'PUT',
      body: JSON.stringify({
        ho_ten: document.getElementById('hsHoTen').value.trim(),
        email: document.getElementById('hsEmail').value.trim(),
        so_dien_thoai: document.getElementById('hsSoDienThoai').value.trim(),
        ma_sinh_vien: document.getElementById('hsMaSinhVien').value.trim(),
        lop: document.getElementById('hsLop').value.trim(),
        nganh: document.getElementById('hsNganh').value.trim(),
        don_vi: document.getElementById('hsDonVi').value.trim(),
      }),
    });
    hienTB('oTbHoSo', 'ok', 'Đã lưu thông tin cá nhân.');
    await lamMoiSoLieu();
    document.getElementById('hienTen').textContent = toi.ho_ten;
    await taiHoSo();
  } catch (loi) { hienTB('oTbHoSo', 'loi', thoat(loi.message)); }
}

async function doiMatKhau(e) {
  e.preventDefault();
  const moi = document.getElementById('mkMoi').value;
  if (moi !== document.getElementById('mkLai').value) {
    hienTB('oTbMatKhau', 'loi', 'Hai lần nhập mật khẩu mới không khớp nhau.');
    return;
  }
  try {
    await goi('/api/doi-mat-khau', {
      method: 'POST',
      body: JSON.stringify({
        mat_khau_cu: document.getElementById('mkCu').value,
        mat_khau_moi: moi,
      }),
    });
    baoTin('Đã đổi mật khẩu. Mời bạn đăng nhập lại.', 'ok', 6);
    xoaLuuTru();
    location.reload();
  } catch (loi) { hienTB('oTbMatKhau', 'loi', thoat(loi.message)); }
}

/* ==================================================================
   QUẢN TRỊ
   ================================================================== */
function trangThaiTaiKhoan(n) {
  if (n.cho_kich_hoat) return '<span class="nhan n-cho">Chờ phê chuẩn</span>';
  if (n.khoa) return '<span class="nhan n-tuchoi">Đã khóa</span>';
  return '<span class="nhan n-duyet">Hoạt động</span>';
}

async function taiNguoiDung() {
  const q = new URLSearchParams();
  const tk = document.getElementById('qtTuKhoa').value.trim();
  const vt = document.getElementById('qtVaiTro').value;
  const tt = document.getElementById('qtTrangThai').value;
  if (tk) q.set('tu_khoa', tk);
  if (vt) q.set('vai_tro', vt);
  if (tt === 'cho') q.set('chi_cho_duyet', 'true');
  let ds = await goi('/api/admin/nguoi-dung?' + q.toString());
  if (tt === 'khoa') ds = ds.filter(n => n.khoa);
  if (tt === 'hoat_dong') ds = ds.filter(n => !n.khoa && !n.cho_kich_hoat);

  const o = document.getElementById('oNguoiDung');
  if (!ds.length) {
    o.innerHTML = `<div class="trong"><b>Không có người dùng nào khớp</b>
      Đổi từ khóa hoặc bỏ bộ lọc để xem lại toàn bộ danh sách.</div>`;
    return;
  }

  o.innerHTML = `<div class="bao-bang"><table>
    <thead><tr><th>Họ tên</th><th>Tài khoản</th><th>Vai trò</th>
      <th>Đơn vị công tác</th>
      <th class="giua">Điểm</th><th class="giua">Đóng góp</th>
      <th>Trạng thái</th><th>Tham gia</th><th></th></tr></thead>
    <tbody>${ds.map(n => `<tr>
      <td>${thoat(n.ho_ten)}${n.email ? `<div class="nho-xam">${thoat(n.email)}</div>` : ''}</td>
      <td class="nho-xam">${thoat(n.ten_dang_nhap)}</td>
      <td>${nhanVaiTro(n.vai_tro)}</td>
      <td class="nho-xam">${n.don_vi ? thoat(n.don_vi) : '—'}
        ${n.so_dien_thoai ? `<div>${thoat(n.so_dien_thoai)}</div>` : ''}
        ${n.ma_can_bo ? `<div>${thoat(n.ma_can_bo)}</div>` : ''}
        ${n.nguoi_phe_chuan ? `<div>Phê chuẩn bởi ${thoat(n.nguoi_phe_chuan)}</div>` : ''}</td>
      <td class="giua so-lieu">${n.diem_thuong}</td>
      <td class="giua so-lieu">${n.so_cau_dong_gop}</td>
      <td>${trangThaiTaiKhoan(n)}
        ${n.ly_do_tu_choi ? `<div class="nho-xam">Từ chối: ${thoat(n.ly_do_tu_choi)}</div>` : ''}
        ${n.khoa_dong_gop ? '<div class="nho-xam">Đang khóa quyền đóng góp</div>' : ''}
        ${n.khoa_bao_cao ? '<div class="nho-xam">Đang khóa quyền báo cáo</div>' : ''}</td>
      <td class="nho-xam">${ngayGio(n.ngay_tao)}</td>
      <td class="phai hang-thao-tac">
        ${n.cho_kich_hoat
          ? `<button class="luc nho" onclick="pheChuan(${n.id})">Phê chuẩn</button>` : ''}
        <button class="phu nho" onclick="doiVaiTro(${n.id},'${n.vai_tro}')">Vai trò</button>
        <button class="phu nho" onclick="hopThoaiDatLaiMatKhau(${n.id},'${thoat(n.ten_dang_nhap)}')"
                title="Đặt mật khẩu mới cho người này">Mật khẩu</button>
        <button class="phu nho" onclick="doiKhoa(${n.id})">${n.khoa ? 'Mở khóa' : 'Khóa'}</button>
        ${n.id !== (toi && toi.id)
          ? `<button class="do nho" onclick="xoaNguoiDung(${n.id}, '${thoat(n.ten_dang_nhap)}')"
                     title="Xóa hẳn tài khoản và mọi dữ liệu cá nhân">Xóa</button>` : ''}
        ${(n.khoa_dong_gop || n.khoa_bao_cao)
          ? `<button class="phu nho" onclick="moKhoaDongGop(${n.id})"
                     title="Cho người này gửi câu hỏi và báo cáo trở lại">Mở đóng góp</button>` : ''}
      </td>
    </tr>`).join('')}</tbody></table></div>`;
}

/* Xoa han mot tai khoan.

   Khoa tai khoan chi chan dang nhap, nguoi do van con tren bang xep
   hang - khong du de don cac tai khoan thu nghiem. Dung chung duong
   xoaCoCanhBao nen may chu se bat xac nhan lan hai va noi ro cai gi
   se mat truoc khi that su xoa. */
async function xoaNguoiDung(id, ten) {
  const xong = await xoaCoCanhBao('/api/nguoi-dung/' + id,
    'Xóa tài khoản ' + ten,
    'Xóa hẳn tài khoản này? Mọi bài làm, điểm và dữ liệu cá nhân của họ '
    + 'sẽ mất, và họ biến khỏi bảng xếp hạng.', 'Xóa tài khoản');
  if (!xong) return;
  await taiNguoiDung();
  await lamMoiSoLieu();
}

/* Mo lai quyen dong gop va bao cao cho mot nguoi hoc.

   Khoa tu dong chi la cai phanh khi mot tai khoan lien tuc gui cau hong
   hoac bao cao bua. Nguoi that su muon dong gop ma lo tay van phai co
   duong quay lai, va duong do di qua giang vien chu khong qua bo dem. */
async function moKhoaDongGop(id) {
  if (!await hoiXacNhan('Mở lại quyền đóng góp',
      'Cho người này gửi câu hỏi và báo cáo trở lại? Bộ đếm vi phạm sẽ '
      + 'được đưa về 0.', 'Mở lại')) return;
  try {
    const d = await goi(`/api/nguoi-dung/${id}/mo-khoa-dong-gop`,
                        { method: 'POST' });
    baoTin(d.thong_bao, 'ok');
    await taiNguoiDung();
  } catch (loi) { baoLoi(loi.message); }
}

/* ------------------------------------------------------------------
   PHE CHUAN TAI KHOAN GIANG VIEN
   Quyen giang vien cho phep duyet cau hoi va xem dap an, nen khong
   the de ai cung tu tao duoc. Moi don deu phai co don vi va ma can
   bo de quan tri doi chieu.
   ------------------------------------------------------------------ */
async function taiDonChoDuyet() {
  const ds = await goi('/api/admin/nguoi-dung?chi_cho_duyet=true');
  const o = document.getElementById('oDonChoDuyet');
  if (!ds.length) {
    o.innerHTML = `<div class="the"><div class="trong">
      <b>Không có đơn nào đang chờ</b>
      Đơn xin quyền giảng viên mới sẽ hiện ở đây kèm đơn vị công tác và số
      điện thoại để bạn đối chiếu.</div></div>`;
    return;
  }
  o.innerHTML = ds.map(n => `
    <div class="the-don">
      <div class="dinh">
        <div>
          <h4>${thoat(n.ho_ten)}</h4>
          <div class="nho-xam">${thoat(n.ten_dang_nhap)}
            ${n.email ? `<span class="ngat"></span>${thoat(n.email)}` : ''}</div>
        </div>
        <div class="dau-moc cho">Chờ<small>phê chuẩn</small></div>
      </div>
      <dl class="khai-bao">
        <div><dt>Đơn vị công tác</dt><dd>${n.don_vi ? thoat(n.don_vi) : 'Không khai'}</dd></div>
        <div><dt>Số điện thoại</dt><dd>${n.so_dien_thoai ? thoat(n.so_dien_thoai) : 'Không khai'}</dd></div>
        <div><dt>Ngày gửi đơn</dt><dd>${ngayGio(n.ngay_tao)}</dd></div>
      </dl>
      <div class="hang-nut">
        <button class="luc" onclick="pheChuan(${n.id})">Phê chuẩn</button>
        <button class="phu" onclick="hopThoaiTuChoi(${n.id},'${thoat(n.ho_ten)}')">Từ chối</button>
      </div>
    </div>`).join('');
}

async function pheChuan(id) {
  const laTrangPC = document.getElementById('trang-phe-chuan').classList.contains('hien');
  const oTb = laTrangPC ? 'oTbPheChuan' : 'oTbQuanTri';
  try {
    const r = await goi('/api/admin/nguoi-dung/' + id + '/kich-hoat', { method: 'POST' });
    hienTB(oTb, 'ok', thoat(r.thong_bao));
    if (laTrangPC) await taiDonChoDuyet(); else await taiNguoiDung();
    await lamMoiSoLieu();
  } catch (loi) { hienTB(oTb, 'loi', thoat(loi.message)); }
}

function hopThoaiTuChoi(id, hoTen) {
  moHopThoai('Từ chối đơn xin quyền giảng viên', `
    <div id="htLoi"></div>
    <p style="margin-bottom:10px">Đơn của <b>${hoTen}</b> sẽ bị từ chối.
      Tài khoản được giữ lại ở vai trò sinh viên và bị khóa, kèm lý do dưới đây,
      để sau này còn tra được ai đã xin quyền và vì sao không được chấp thuận.</p>
    <label>Lý do từ chối <span class="bat-buoc">*</span></label>
    <textarea id="htLyDo" style="min-height:76px"
      placeholder="VD: Số điện thoại gọi không liên lạc được, đơn vị công tác không đúng"></textarea>`,
    async () => {
      const ly_do = document.getElementById('htLyDo').value.trim();
      if (ly_do.length < 3) throw new Error('Hãy ghi rõ lý do từ chối');
      await goi('/api/admin/nguoi-dung/' + id + '/tu-choi', {
        method: 'POST', body: JSON.stringify({ ly_do }),
      });
      await taiDonChoDuyet();
      await lamMoiSoLieu();
      hienTB('oTbPheChuan', 'ok', 'Đã từ chối đơn và ghi lại lý do.');
    }, 'Từ chối đơn');
}

function hopThoaiTaoTaiKhoan() {
  moHopThoai('Tạo tài khoản', `
    <div id="htLoi"></div>
    <p class="nho-xam" style="margin-bottom:4px">
      Tài khoản tạo ở đây dùng được ngay và hệ thống lưu lại tên bạn là
      người đã tạo.</p>
    <div class="hang-loc" style="margin-top:14px">
      <div><label>Họ và tên <span class="bat-buoc">*</span></label>
        <input id="htHoTen" placeholder="VD: Nguyễn Văn An"></div>
      <div><label>Tên đăng nhập <span class="bat-buoc">*</span></label>
        <input id="htTenDN" placeholder="VD: gv.an"></div>
    </div>
    <div class="hang-loc" style="margin-top:12px">
      <div><label>Mật khẩu <span class="bat-buoc">*</span></label>
        <input id="htMatKhau" type="text" value="gv123456"></div>
      <div><label>Vai trò</label>
        <select id="htVaiTroMoi">
          <option value="giang_vien">Giảng viên</option>
          <option value="sinh_vien">Sinh viên</option>
          <option value="admin">Quản trị viên</option>
        </select></div>
    </div>
    <div class="hang-loc" style="margin-top:12px">
      <div><label>Đơn vị công tác</label>
        <input id="htDonVi" placeholder="VD: Khoa Công nghệ thông tin"></div>
      <div><label>Số điện thoại</label><input id="htSoDienThoai" type="tel" placeholder="VD: 0912345678"></div>
    </div>
    <label>Email</label><input id="htEmail" type="email" placeholder="không bắt buộc">`,
    async () => {
      const than = {
        ho_ten: document.getElementById('htHoTen').value.trim(),
        ten_dang_nhap: document.getElementById('htTenDN').value.trim(),
        mat_khau: document.getElementById('htMatKhau').value,
        vai_tro: document.getElementById('htVaiTroMoi').value,
        don_vi: document.getElementById('htDonVi').value.trim(),
        so_dien_thoai: document.getElementById('htSoDienThoai').value.trim(),
        email: document.getElementById('htEmail').value.trim(),
      };
      if (than.ho_ten.length < 2) throw new Error('Hãy nhập họ và tên');
      if (than.ten_dang_nhap.length < 3) throw new Error('Tên đăng nhập cần từ 3 ký tự');
      if (than.mat_khau.length < 4) throw new Error('Mật khẩu cần từ 4 ký tự');
      const r = await goi('/api/admin/nguoi-dung', {
        method: 'POST', body: JSON.stringify(than),
      });
      if (document.getElementById('trang-quan-tri').classList.contains('hien')) {
        await taiNguoiDung();
        hienTB('oTbQuanTri', 'ok', thoat(r.thong_bao));
      } else {
        await taiDonChoDuyet();
        hienTB('oTbPheChuan', 'ok', thoat(r.thong_bao));
      }
    }, 'Tạo tài khoản');
}

async function doiKhoa(id) {
  try {
    const r = await goi('/api/admin/nguoi-dung/' + id + '/khoa', { method: 'POST' });
    hienTB('oTbQuanTri', 'ok', thoat(r.thong_bao));
    await taiNguoiDung();
  } catch (loi) { hienTB('oTbQuanTri', 'loi', thoat(loi.message)); }
}

/* --- Quan tri dat lai mat khau cho nguoi dung ---
   Day la duong duy nhat de lay lai mot tai khoan quen mat khau, vi he
   thong khong gui duoc thu dien tu. Hai rang buoc nam o may chu chu
   khong o day: khong dung duoc len tai khoan quan tri goc, va khong tu
   dat lai cho chinh minh. */
function hopThoaiDatLaiMatKhau(id, ten) {
  moHopThoai('Đặt lại mật khẩu cho ' + ten, `
    <div id="htLoi"></div>
    <div class="thong-bao tb-y" style="margin-bottom:12px">
      Đặt xong, mọi phiên đăng nhập của tài khoản này bị thu hồi ngay.
      Bạn phải tự báo mật khẩu mới cho họ — hệ thống không gửi thư tự động.
      Hãy nhắc họ đổi lại mật khẩu sau khi đăng nhập được.
    </div>
    <label for="htMatKhauMoi">Mật khẩu mới <span class="bat-buoc">*</span></label>
    <div class="o-mat-khau">
      <input id="htMatKhauMoi" type="text" minlength="6" value="${thoat(matKhauNgauNhien())}">
      <button type="button" class="mat-nhin" title="Sinh mật khẩu khác"
              aria-label="Sinh mật khẩu khác"
              onclick="document.getElementById('htMatKhauMoi').value=matKhauNgauNhien()">⟳</button>
    </div>
    <small class="goi-y">Ít nhất 6 ký tự. Để nguyên chuỗi gợi ý ở trên cũng
      được — chép lại rồi gửi cho người dùng.</small>`,
    async () => {
      const mk = document.getElementById('htMatKhauMoi').value;
      if (mk.length < 6) throw new Error('Mật khẩu mới phải từ 6 ký tự');
      const r = await goi('/api/admin/nguoi-dung/' + id + '/dat-lai-mat-khau', {
        method: 'POST', body: JSON.stringify({ mat_khau_moi: mk }),
      });
      baoTin(r.thong_bao, 'ok', 9);
      await taiNguoiDung();
      if (typeof taiDonQuenMatKhau === 'function') await taiDonQuenMatKhau();
    }, 'Đặt mật khẩu mới');
}

/* Chuoi de doc, de doc qua dien thoai: khong co l/1/O/0 de khoi doc
   nham, va co dau gach giua cho de chep lai. */
function matKhauNgauNhien() {
  const chu = 'abcdefghijkmnpqrstuvwxyz';
  const so = '23456789';
  const lay = (nguon, n) => Array.from(
    { length: n },
    () => nguon[Math.floor(Math.random() * nguon.length)]).join('');
  return lay(chu, 4) + '-' + lay(so, 3) + '-' + lay(chu, 3);
}

/* --- Đơn quên mật khẩu đang chờ --- */
async function taiDonQuenMatKhau() {
  const o = document.getElementById('oDonQuenMK');
  if (!o) return;
  let ds = [];
  try { ds = await goi('/api/admin/don-quen-mat-khau'); } catch (e) { return; }
  if (!ds.length) {
    o.innerHTML = `<div class="trong-rong">
      <div class="tr-ky">✉</div>
      <b>Không có đơn nào đang chờ</b>
      <p>Khi ai đó bấm “Quên mật khẩu?” ở màn đăng nhập, đơn của họ hiện ở
      đây kèm thông tin liên hệ. Hệ thống không gửi thư tự động, nên bạn đặt
      mật khẩu mới rồi báo lại cho họ.</p></div>`;
    return;
  }
  o.innerHTML = `<div class="bao-bang"><table>
    <thead><tr><th>Tài khoản</th><th>Liên hệ</th><th>Lời nhắn</th>
      <th>Gửi lúc</th><th></th></tr></thead>
    <tbody>${ds.map(d => `<tr>
      <td><b>${thoat(d.ten_dang_nhap)}</b>
        ${d.ho_ten ? `<div class="nho-xam">${thoat(d.ho_ten)}</div>` : ''}</td>
      <td class="nho-xam">${thoat(d.lien_he) || '—'}</td>
      <td class="nho-xam">${thoat(d.loi_nhan) || '—'}</td>
      <td class="nho-xam">${ngayGio(d.ngay_tao)}</td>
      <td class="phai" style="white-space:nowrap">
        ${d.nguoi_dung_id
          ? `<button class="nho" onclick="hopThoaiDatLaiMatKhau(${d.nguoi_dung_id},'${thoat(d.ten_dang_nhap)}')">Đặt lại mật khẩu</button>`
          : '<span class="nho-xam">không còn tài khoản</span>'}
        <button class="phu nho" onclick="boQuaDonQuenMK(${d.id})">Bỏ qua</button>
      </td>
    </tr>`).join('')}</tbody></table></div>`;
}

async function boQuaDonQuenMK(id) {
  if (!await hoiXacNhan('Bỏ qua đơn',
      'Đánh dấu đơn này là đã xử lý và ẩn khỏi danh sách?', 'Bỏ qua')) return;
  try {
    await goi('/api/admin/don-quen-mat-khau/' + id + '/bo-qua', { method: 'POST' });
    await taiDonQuenMatKhau();
  } catch (loi) { baoLoi(loi.message); }
}

function doiVaiTro(id, hienTai) {
  moHopThoai('Đổi vai trò người dùng', `
    <div id="htLoi"></div>
    <p class="nho-xam" style="margin-bottom:9px">
      Đổi vai trò sẽ thu hồi mọi phiên đăng nhập của người này.</p>
    <label>Vai trò mới</label>
    <select id="htVaiTro">
      ${[['sinh_vien', 'Sinh viên'], ['giang_vien', 'Giảng viên'], ['admin', 'Quản trị viên']]
        .map(([v, n]) => `<option value="${v}" ${v === hienTai ? 'selected' : ''}>${n}</option>`).join('')}
    </select>`,
    async () => {
      await goi('/api/admin/nguoi-dung/' + id + '/vai-tro', {
        method: 'PUT',
        body: JSON.stringify({ vai_tro: document.getElementById('htVaiTro').value }),
      });
      await taiNguoiDung();
    });
}

async function donDep() {
  if (!await hoiXacNhan('Dọn dẹp hệ thống',
      'Xóa các bài làm bỏ dở quá 6 giờ và các phiên đăng nhập đã hết hạn. '
      + 'Bài đã nộp và ngân hàng câu hỏi không bị ảnh hưởng.',
      'Chạy dọn dẹp')) return;
  try {
    const r = await goi('/api/admin/don-dep', { method: 'POST' });
    hienTB('oTbHeThong', 'ok', thoat(r.thong_bao), true);
  } catch (loi) { hienTB('oTbHeThong', 'loi', thoat(loi.message)); }
}

/* ==================================================================
   HỘP THOẠI DÙNG CHUNG
   ================================================================== */
let xuLyLuu = null;
let nhanNutLuu = 'Lưu';

/* Nut xac nhan noi dung dung viec se xay ra, nen nhan cua no doi theo
   tung hop thoai thay vi luc nao cung la "Luu". */
function moHopThoai(tieuDe, noiDung, khiLuu, nhanLuu) {
  nhanNutLuu = nhanLuu || 'Lưu';
  document.getElementById('htTieuDe').textContent = tieuDe;
  document.getElementById('htThan').innerHTML = noiDung;
  document.getElementById('htChan').innerHTML = `
    <button class="phu" onclick="dongHopThoai()">Hủy</button>
    <button id="htNutLuu" onclick="luuHopThoai()">${thoat(nhanNutLuu)}</button>`;
  xuLyLuu = khiLuu;
  // #lopPhu la hop thoai dung chung; #lopPhuDN la hop dang nhap. Lan
  // truoc nham hai id nay nen bam "Vai tro" trong trang quan tri lai ra
  // bang dang nhap.
  document.getElementById('lopPhu').classList.add('hien');
  capNhatKhoaCuon();
  setTimeout(() => {
    const o = document.querySelector('#htThan input, #htThan select, #htThan textarea');
    if (o) o.focus();
  }, 60);
}

function dongHopThoai() {
  document.getElementById('lopPhu').classList.remove('hien');
  capNhatKhoaCuon();
  xuLyLuu = null;
}

async function luuHopThoai() {
  if (!xuLyLuu) return;
  const nut = document.getElementById('htNutLuu');
  nut.disabled = true;
  nut.textContent = 'Đang lưu...';
  try {
    await xuLyLuu();
    dongHopThoai();
  } catch (loi) {
    const o = document.getElementById('htLoi');
    if (o) o.innerHTML = `<div class="thong-bao tb-loi">${thoat(loi.message)}</div>`;
    else baoLoi(loi.message);
  } finally {
    nut.disabled = false;
    nut.textContent = nhanNutLuu;
  }
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') dongHopThoai();
});

/* ==================================================================
   KHỞI ĐỘNG
   ================================================================== */
(function khoiDong() {
  gapNutMat();

  /* Hien trang cong khai cho khach. Goi khi chua dang nhap, hoac khi
     phien cu da het han. */
  function raTrangKhach() {
    document.getElementById('manKhach').style.display = 'block';
    taiTrangKhach();
  }

  const t = doc('token');
  const n = doc('toi');
  if (!t || !n) { raTrangKhach(); return; }

  token = t;
  try {
    toi = JSON.parse(n);
  } catch (e) {
    xoaLuuTru(); raTrangKhach(); return;
  }

  goi('/api/toi')
    .then(() => vaoHeThong())
    .catch(() => {
      xoaLuuTru(); token = ''; toi = null;
      raTrangKhach();
    });
})();

/* ==================================================================
   TRO GIANG AI

   Dat o goc man hinh de nguoi hoc hoi ngay khi dang xem ket qua hay
   dang on tap, khong phai roi trang. Phia may chu tu choi giang nhung
   cau dang nam trong bai thi chua nop, nen o day khong can giau gi -
   quy tac chan nam o mot cho duy nhat.
   ================================================================== */
let tgDangGui = false;

const LOI_CHAO_TG =
  'Chào bạn. Mình giảng lại các câu hỏi ôn tập trong hệ thống — vì sao '
  + 'một phương án đúng hay sai, một khái niệm trong câu đó nghĩa là gì.'
  + '\n\nĐiền mã câu hỏi vào ô bên dưới rồi hỏi. Mã nằm ngay cạnh mỗi '
  + 'câu ở Ngân hàng câu hỏi và ở trang Kết quả của tôi.'
  + '\n\nMình chỉ hỗ trợ trong phạm vi bài tập, ngoài ra mình không trả '
  + 'lời được.';

// Chi tai lich su mot lan cho moi phien mo trang. Mo ra dong vao nhieu
// lan trong cung mot phien thi khung chat van con nguyen o do, tai lai
// chi lam mat nhung gi vua hoi xong.
let tgDaTaiLichSu = false;

/* Toi da bao nhieu cau mot luot hoi. Phai khop voi SO_CAU_MOI_LUOT ben
   may chu; o day chi de bao som cho nguoi dung, con cho chan that nam
   o may chu. */
const SO_CAU_MOI_LUOT = 3;

function moTroGiang() {
  document.getElementById('nutTroGiang').hidden = true;
  const k = document.getElementById('khungTroGiang');
  k.hidden = false;
  if (!tgDaTaiLichSu) {
    tgDaTaiLichSu = true;
    taiLichSuTroGiang();
    taiGoiYMaCau();
  }
  document.getElementById('tgNoiDung').focus();
}

/* Do cac cau vua lam sai vao o goi y cua o ma cau hoi.

   Khong ai nho duoc ma cau hoi sau khi dong trang ket qua, nen neu phai
   nho so thi tinh nang hoi tro giang chi dung duoc khi dang mo san bai
   lam o tab khac. Hong thi thoi, chi mat phan goi y chu o nhap van go
   tay duoc binh thuong. */
async function taiGoiYMaCau() {
  const o = document.getElementById('tgGoiYMa');
  if (!o) return;
  let ds = [];
  try {
    ds = await goi('/api/toi/cau-lam-sai');
  } catch (e) {
    return;
  }
  if (!Array.isArray(ds) || !ds.length) return;
  o.innerHTML = '';
  for (const c of ds) {
    const t = document.createElement('option');
    t.value = c.id;
    t.label = `Câu ${c.id} — ${c.noi_dung}`;
    o.appendChild(t);
  }
}

/* Dung lai khung chat tu nhat ky tren may chu, de tai lai trang hay doi
   may van doc lai duoc nhung gi da tung duoc giang. Luu o may chu chu
   khong phai trong trinh duyet: nguoi hoc o phong may truong, hom sau
   ngoi may khac, ma lich su van con. */
async function taiLichSuTroGiang() {
  const o = document.getElementById('tgLoiNhan');
  let dong = [];
  try {
    const d = await goi('/api/ai/tro-giang/lich-su');
    dong = d.lich_su || [];
  } catch (loi) {
    // Mat lich su khong duoc phep chan nguoi hoc hoi cau moi.
    dong = [];
  }
  if (!o.children.length) {
    themLoiNhan('may', LOI_CHAO_TG);
  }
  if (!dong.length) {
    capNhatNutXoaLichSu(0);
    return;
  }
  const vach = document.createElement('div');
  vach.className = 'tg-vach';
  vach.textContent = `Lịch sử ${dong.length} lượt hỏi trước`;
  o.appendChild(vach);

  for (const d of dong) {
    themLoiNhan('toi', `[Câu ${d.cau_hoi_id}] ${d.noi_dung_hoi}`);
    const bong = themLoiNhan('may', d.tra_loi);
    const nhan = CHU_THICH_CHE_DO[d.che_do] || 'Trả lời do AI soạn';
    ghiChuThich(bong, `${nhan} · ${gioPhutNgay(d.ngay_gio)}`);
  }
  const het = document.createElement('div');
  het.className = 'tg-vach';
  het.textContent = 'Hết lịch sử — câu hỏi mới ở dưới';
  o.appendChild(het);
  o.scrollTop = o.scrollHeight;
  capNhatNutXoaLichSu(dong.length);
}

function gioPhutNgay(iso) {
  if (!iso) return '';
  // May chu ghi gio UTC khong kem hau to; them 'Z' de trinh duyet doi
  // dung sang gio may nguoi dung thay vi hieu nham la gio dia phuong.
  const t = new Date(/[Z+]/.test(iso) ? iso : iso + 'Z');
  if (isNaN(t)) return '';
  return t.toLocaleString('vi-VN',
    { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' });
}

function capNhatNutXoaLichSu(so) {
  const n = document.getElementById('tgXoaLichSu');
  if (n) n.hidden = !so;
}

async function xoaLichSuTroGiang() {
  const dong_y = await hoiXacNhan(
    'Xoá lịch sử trò chuyện?',
    'Toàn bộ các lượt hỏi trợ giảng đã lưu của bạn sẽ bị xoá và không lấy '
    + 'lại được. Các câu hỏi trong ngân hàng không bị ảnh hưởng.',
    'Xoá lịch sử', true);
  if (!dong_y) return;
  try {
    const d = await goi('/api/ai/tro-giang/lich-su', { method: 'DELETE' });
    document.getElementById('tgLoiNhan').innerHTML = '';
    themLoiNhan('may', LOI_CHAO_TG);
    capNhatNutXoaLichSu(0);
    baoTin(d.thong_bao || 'Đã xoá lịch sử trò chuyện.', 'tot');
  } catch (loi) {
    baoTin(loi.message || 'Không xoá được lịch sử.', 'loi');
  }
}

function dongTroGiang() {
  document.getElementById('khungTroGiang').hidden = true;
  document.getElementById('nutTroGiang').hidden = false;
}

function themLoiNhan(loai, chu, nguon) {
  const o = document.getElementById('tgLoiNhan');
  const d = document.createElement('div');
  d.className = 'tg-bong ' + loai;
  d.textContent = chu;
  if (nguon) {
    const n = document.createElement('span');
    n.className = 'nguon';
    n.textContent = nguon;
    d.appendChild(n);
  }
  o.appendChild(d);
  o.scrollTop = o.scrollHeight;
  return d;
}

async function guiTroGiang(e) {
  e.preventDefault();
  if (tgDangGui) return;

  const oNoiDung = document.getElementById('tgNoiDung');
  const oMa = document.getElementById('tgMaCau');
  const noiDung = oNoiDung.value.trim();
  if (noiDung.length < 3) {
    oNoiDung.focus();
    themLoiNhan('loi', 'Hãy viết rõ bạn chưa hiểu chỗ nào, ít nhất 3 ký tự.');
    return;
  }

  // Ma cau hoi bat buoc. Tro giang chi giang lai cac cau on tap trong
  // he thong - khong co ma thi khong co gi de giang, va cung de tranh
  // bien no thanh mot khung chat chung.
  // Nhan nhieu ma: "12, 25 26" hay "12;25" deu duoc. Nguoi go vao o
  // nay dang vua mo bai lam ra doi chieu, khong nen bat ho go dung mot
  // kieu dau phan cach.
  const cacMa = [];
  for (const phan of String(oMa.value).split(/[^0-9]+/)) {
    const n = parseInt(phan, 10);
    if (n > 0 && !cacMa.includes(n)) cacMa.push(n);
  }
  if (!cacMa.length) {
    oMa.focus();
    themLoiNhan('loi', 'Hãy nhập mã câu hỏi bạn muốn hỏi. Mã nằm ngay cạnh '
      + 'mỗi câu trong Ngân hàng câu hỏi và trong bài làm đã nộp. '
      + `Hỏi nhiều câu thì ngăn bằng dấu phẩy, tối đa ${SO_CAU_MOI_LUOT} câu.`);
    return;
  }
  if (cacMa.length > SO_CAU_MOI_LUOT) {
    oMa.focus();
    themLoiNhan('loi', `Mỗi lượt hỏi tối đa ${SO_CAU_MOI_LUOT} câu, bạn đang `
      + `nhập ${cacMa.length} mã. Mỗi câu tính một lượt hạn mức, và gộp nhiều `
      + 'quá thì câu trả lời dài đến mức bị cắt ngang.');
    return;
  }

  themLoiNhan('toi', `[Câu ${cacMa.join(', ')}] ${noiDung}`);
  oNoiDung.value = '';

  tgDangGui = true;
  document.getElementById('tgGui').disabled = true;
  document.getElementById('tgTrangThai').textContent = 'Đang soạn câu trả lời…';
  const bong = themLoiNhan('may', '…');

  try {
    await nhanTungManh(noiDung, cacMa, bong);
  } catch (loi) {
    bong.remove();
    themLoiNhan('loi', loi.message);
  } finally {
    tgDangGui = false;
    document.getElementById('tgGui').disabled = false;
    document.getElementById('tgTrangThai').textContent = 'Sẵn sàng';
    oNoiDung.focus();
  }
}

const CHU_THICH_CHE_DO = {
  bo_nho: 'Trả lời đã có sẵn từ lần hỏi trước',
  ngoai_tuyen: 'Trả lời từ phần giải thích đã được giảng viên duyệt',
  du_phong: 'Mô hình đang bận — đây là phần giải thích đã được giảng viên duyệt',
};

/* Doc dong su kien tu may chu va do chu vao bong chat ngay khi nhan duoc.
   Khong dung EventSource vi no chi gui duoc GET, ma minh can gui kem the
   dang nhap o phan dau va noi dung cau hoi o phan than. */
async function nhanTungManh(noiDung, cacMa, bong) {
  const r = await fetch(API + '/api/ai/tro-giang-dong', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + token,
    },
    body: JSON.stringify({
      noi_dung: noiDung,
      cau_hoi_id: cacMa[0],
      cau_hoi_them: cacMa.slice(1),
    }),
  });

  if (!r.ok) {
    const d = await r.json().catch(() => ({}));
    throw new Error(doiLoi(d));
  }

  const doc = r.body.getReader();
  const giaiMa = new TextDecoder();
  let dem = '';
  let chu = '';

  for (;;) {
    const { value, done } = await doc.read();
    if (done) break;
    dem += giaiMa.decode(value, { stream: true });

    // Moi su kien ket thuc bang mot dong trong; phan con lai giu lai cho
    // lan doc sau vi mot goi tin co the bi cat doi giua chung.
    const phan = dem.split('\n\n');
    dem = phan.pop();

    for (const khoi of phan) {
      const dong = khoi.split('\n').find(x => x.startsWith('data:'));
      if (!dong) continue;
      let su;
      try { su = JSON.parse(dong.slice(5).trim()); } catch (e) { continue; }

      if (su.loai === 'manh') {
        chu += su.chu;
        bong.textContent = chu;
        document.getElementById('tgLoiNhan').scrollTop = 1e9;
      } else if (su.loai === 'xong') {
        ghiChuThich(bong, CHU_THICH_CHE_DO[su.che_do]
          || 'Trả lời do AI soạn dựa trên tư liệu đã kiểm duyệt — hãy đối chiếu lại với giáo trình');
      } else if (su.loai === 'loi') {
        if (chu) ghiChuThich(bong, '⚠ ' + su.thong_bao);
        else { bong.remove(); themLoiNhan('loi', su.thong_bao); }
      }
    }
  }

  if (!chu && bong.textContent === '…') {
    bong.remove();
    themLoiNhan('loi', 'Máy chủ không trả về nội dung nào. Thử lại giúp mình nhé.');
  }
}

function ghiChuThich(bong, chu) {
  const n = document.createElement('span');
  n.className = 'nguon';
  n.textContent = chu;
  bong.appendChild(n);
}

/* Mo tro giang san voi mot ma cau hoi, dung cho nut ben canh tung cau
   o trang ket qua. */
function hoiVeCau(ma) {
  moTroGiang();
  document.getElementById('tgMaCau').value = ma;
  const o = document.getElementById('tgNoiDung');
  o.value = 'Giảng lại giúp mình câu này với, mình chưa hiểu vì sao lại chọn đáp án đó.';
  o.focus();
}

/* Enter de gui, Shift+Enter de xuong dong.

   O nhap la textarea chu khong phai input, nen mac dinh Enter chi xuong
   dong - nguoi dung phai roi tay khoi ban phim di bam nut, moi luot hoi
   deu vuong mot nhip. Nhung van phai giu duong xuong dong that, vi cau
   hoi dai ca chuc dong la chuyen binh thuong.

   e.isComposing: go tieng Viet kieu Telex bang Unikey thi dau cau con
   dang duoc ghep, luc do Enter la de CHOT chu chu khong phai de gui.
   Khong chan thi cau hoi bi gui di giua chung mot tu. */
(function gan_phim_tro_giang() {
  const o = document.getElementById('tgNoiDung');
  if (!o) return;
  o.addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.shiftKey || e.isComposing || e.keyCode === 229)
      return;
    e.preventDefault();
    document.getElementById('tgBieuMau')
            .dispatchEvent(new Event('submit', { cancelable: true }));
  });
})();


/* ==================================================================
   KHOA AI RIENG CUA NGUOI DUNG

   Vi sao can: tat ca nguoi dung dung chung mot khoa cua he thong thi
   han muc chia ra rat mong, cang dong nguoi cang vo nghia. Ai muon dung
   nhieu thi tu lay khoa mien phi cua Google va dan vao day - tu do ho
   tieu han muc cua chinh minh va khong con bi gioi han.

   Khoa duoc ma hoa o may chu va KHONG BAO GIO duoc gui nguoc ve day,
   nen o man hinh nay chi hien duoc dang rut gon kieu AQ.Ab…efgh.
   ================================================================== */
async function taiHanMucAI() {
  const o = document.getElementById('oHanMucAI');
  let d;
  try {
    d = await goi('/api/toi/han-muc-ai');
  } catch (loi) {
    o.innerHTML = `<div class="thong-bao tb-loi">${thoat(loi.message)}</div>`;
    return;
  }

  if (d.co_khoa_rieng) {
    o.innerHTML = `
      <div class="thong-bao tb-ok">Đang dùng khóa riêng của bạn
        (<code>${thoat(d.mat_na)}</code>) — không giới hạn số lượt hỏi AI.</div>
      <p class="nho-xam">Khóa được mã hóa trước khi lưu và không bao giờ được
      gửi lại về trình duyệt, kể cả cho chính bạn. Nếu lỡ lộ khóa ở nơi khác,
      hãy thu hồi nó trong Google AI Studio rồi dán khóa mới vào đây.</p>
      <div class="hang-nut sat">
        <button class="do nho" onclick="xoaKhoaAI()">Xóa khóa riêng</button>
      </div>`;
    return;
  }

  const het = d.con_lai === 0;
  const hetChung = d.chung_con_lai === 0;
  o.innerHTML = `
    <div class="thong-bao ${het || hetChung ? 'tb-loi' : 'tb-y'}">
      ${hetChung
        ? 'Khóa chung của hệ thống đã hết lượt trong hôm nay.'
        : `Đang dùng khóa chung của hệ thống — còn
           <b>${d.con_lai}/${d.gioi_han_moi_gio}</b> lượt hỏi AI trong giờ này.`}
    </div>
    <p>Khóa chung chỉ để dùng thử. Thêm khóa Gemini của riêng bạn thì
    <b>không còn giới hạn</b>, vì khi đó bạn dùng hạn mức của chính mình.
    Khóa miễn phí và lấy mất khoảng một phút.</p>

    ${d.may_chu_cat_giu_duoc ? `
      <details class="huong-dan">
        <summary>Hướng dẫn lấy khóa Gemini miễn phí — 4 bước</summary>
        <ol>
          <li>Mở <b>aistudio.google.com/apikey</b> trên trình duyệt và đăng nhập
          bằng tài khoản Google của bạn.</li>
          <li>Bấm nút <b>Create API key</b> (Tạo khóa API). Nếu được hỏi chọn
          dự án, cứ chọn dự án có sẵn hoặc tạo mới, tên gì cũng được.</li>
          <li>Google hiện ra một chuỗi bắt đầu bằng <code>AQ.…</code> (khóa cấp
          từ tháng 5/2026) hoặc <code>AIza…</code> (khóa cũ). Bấm <b>Copy key</b>
          để lấy chuỗi đầy đủ — đừng bôi đen chuỗi rút gọn trong bảng danh sách,
          vì chuỗi đó bị cắt bớt nên dán vào sẽ không dùng được.</li>
          <li>Quay lại đây, dán vào ô bên dưới rồi bấm <b>Lưu khóa</b>.</li>
        </ol>
        <p class="nho-xam"><b>Vài điều nên biết.</b> Khóa này miễn phí và Google
        không hỏi thẻ ngân hàng. Khóa gắn với tài khoản Google của bạn, nên đừng
        chia sẻ cho người khác. Hệ thống mã hóa khóa trước khi lưu và không bao
        giờ hiện lại khóa gốc, kể cả cho bạn — nên hãy tự giữ một bản nếu cần
        dùng ở nơi khác. Muốn thu hồi thì vào lại trang trên của Google và xóa
        khóa đó, lúc đó khóa ở đây cũng mất tác dụng.</p>
      </details>

      <form onsubmit="luuKhoaAI(event)">
        <div class="hang-o">
          <div class="o-nhap">
            <label for="oKhoaAI">Dán khóa Gemini vào đây</label>
            <input type="password" id="oKhoaAI" autocomplete="off"
                   placeholder="AQ.… hoặc AIza…" minlength="20"
                   maxlength="200" required>
          </div>
        </div>
        <div class="hang-nut sat"><button type="submit">Lưu khóa</button></div>
      </form>
      <p class="nho-xam">Khóa được mã hóa trước khi lưu. Bạn xóa đi lúc nào
      cũng được.</p>`
    : `<div class="thong-bao tb-loi">Máy chủ chưa cấu hình biến
       <code>KHOA_MA_HOA</code> nên tạm thời chưa nhận khóa riêng. Hệ thống từ
       chối lưu còn hơn cất giữ khóa của bạn một cách thiếu an toàn.</div>`}`;
}

async function luuKhoaAI(e) {
  e.preventDefault();
  const o = document.getElementById('oKhoaAI');
  try {
    const d = await goi('/api/toi/khoa-ai', {
      method: 'PUT',
      body: JSON.stringify({ khoa: o.value.trim() }),
    });
    o.value = '';
    baoTin(d.thong_bao);
    await taiHanMucAI();
  } catch (loi) { baoLoi(loi.message); }
}

async function xoaKhoaAI() {
  if (!await hoiXacNhan('Xóa khóa riêng',
      'Xóa khóa Gemini riêng của bạn? Sau đó bạn quay lại dùng khóa chung '
      + 'của hệ thống và bị giới hạn số lượt hỏi mỗi giờ.',
      'Xóa khóa', true)) return;
  try {
    const d = await goi('/api/toi/khoa-ai', { method: 'DELETE' });
    baoTin(d.thong_bao);
    await taiHanMucAI();
  } catch (loi) { baoLoi(loi.message); }
}

/* ==================================================================
   TRANG CÔNG KHAI

   Khách chưa đăng nhập vào thẳng trang giới thiệu, không phải màn đăng
   nhập. Mục đích: cho người ta thấy hệ thống làm được gì trước khi bắt
   họ tạo tài khoản.

   Dữ liệu ở đây lấy từ các điểm cuối /api/cong-khai/*, vốn đã được viết
   để không bao giờ trả về đáp án đúng hay tên thật của ai.
   ================================================================== */
async function taiTrangKhach() {
  gapMenuKhach();
  dungBangChay();
  const oSo = document.getElementById('khachSoLieu');
  const oMon = document.getElementById('khachMonHoc');
  const oCau = document.getElementById('khachCauHoi');

  try {
    const [tq, mon, cau] = await Promise.all([
      goi('/api/cong-khai/tong-quan'),
      goi('/api/cong-khai/mon-hoc'),
      goi('/api/cong-khai/cau-hoi-mau'),
    ]);

    oSo.innerHTML = [
      ['Câu hỏi đã kiểm duyệt', tq.so_cau_hoi],
      ['Môn học', tq.so_mon_hoc],
      ['Đề thi đang mở', tq.so_de_thi],
      ['Lượt làm bài', tq.so_luot_thi],
    ].map(([n, v]) => `<div class="o-so hien-dan"><div class="nhan">${n}</div>
      <div class="so" data-so="${v}">0</div></div>`).join('');
    // Dem len tu 0 cho bon o so lieu. Lam sau khi da ve xong HTML.
    oSo.querySelectorAll('.so[data-so]').forEach(
      o => demLen(o, Number(o.dataset.so) || 0));

    oMon.innerHTML = !mon.length
      ? '<div class="the phang nho-xam">Chưa có môn học nào.</div>'
      : mon.map(m => `<div class="the hien-dan">
          <h3>${thoat(m.ten_mon)}</h3>
          ${m.mo_ta ? `<p class="nho-xam">${thoat(m.mo_ta)}</p>` : ''}
          <p><b>${m.so_cau_hoi}</b> câu hỏi đã duyệt · <b>${m.so_chuong}</b> chương</p>
          <ul class="khach-chuong">${m.chuong.map(c =>
            `<li>${thoat(c)}</li>`).join('')}</ul>
        </div>`).join('');

    oCau.innerHTML = !cau.length
      ? '<div class="the phang nho-xam">Chưa có câu hỏi nào được duyệt.</div>'
      : cau.map(c => `<div class="the khach-cau hien-dan">
          <div class="nhan-hang">
            ${c.sinh_boi_ai ? '<span class="nhan n-ai">Do AI đề xuất</span>' : ''}
            <span class="nhan n-xam">${thoat(c.do_kho || 'trung bình')}</span>
          </div>
          <p class="de-bai">${thoat(c.noi_dung)}</p>
          <ol class="khach-dap-an">${c.dap_an.map(d =>
            `<li>${thoat(d)}</li>`).join('')}</ol>
          <div class="nho-xam">Nguồn: ${thoat(c.nguon)}
            ${c.giay_phep ? ' · Giấy phép: ' + thoat(c.giay_phep) : ''}</div>
        </div>`).join('');
  } catch (loi) {
    oSo.innerHTML = `<div class="thong-bao tb-loi">Không kết nối được máy chủ: ${thoat(loi.message)}</div>`;
  }
  ngamHienDan();
}

/* Nut "Xem he thong lam duoc gi" o trang mo dua thang sang muc Tinh
   nang, khong cuon xuong giua trang nua. */
function xemThu() { moMucKhach('tinh-nang'); }

/* ==================================================================
   TRANG CÔNG KHAI: CHUYỂN MỤC VÀ BĂNG CHUYỀN GIỚI THIỆU
   ================================================================== */

/* Mo mot muc cua trang cong khai.

   Moi muc la mot trang rieng chu khong phai mot doan trong trang cuon
   dai: don tat ca vao mot trang thi nguoi xem khong biet he thong co
   nhung gi, va nhung thu quan trong bi chon o giua. */
function moMucKhach(ten) {
  const menu = document.getElementById('menuKhach');
  if (!menu) return;
  const dich = document.getElementById('mk-' + ten);
  if (!dich) return;

  document.querySelectorAll('.muc-khach').forEach(m => {
    m.hidden = (m !== dich);
  });
  menu.querySelectorAll('button').forEach(n =>
    n.classList.toggle('chon', n.dataset.muc === ten));

  // Doi muc thi ve dau trang, nhu moi trang web khac. Khong dung
  // behavior:'smooth' o day: nguoi dung vua bam menu nen ho cho mot
  // trang moi, cuon tu tu lai thanh ra cham chap.
  window.scrollTo({ top: 0 });
  dich.classList.remove('vao');
  void dich.offsetWidth;      // ep trinh duyet tinh lai de chay lai hieu ung
  dich.classList.add('vao');
  ngamHienDan(dich);
  // Bang chuyen chi chay khi dang o muc co no, khong de no quay vong
  // trong mot muc an di.
  if (ten === 'gioi-thieu') batBangChay(); else tatBangChay();
}

function gapMenuKhach() {
  const menu = document.getElementById('menuKhach');
  if (!menu) return;
  menu.querySelectorAll('button').forEach(n =>
    n.addEventListener('click', () => moMucKhach(n.dataset.muc)));
}

/* ---------------- Băng chuyền giới thiệu ----------------
   Cac trang noi tu chuyen, moi trang mo phong mot man hinh that.
   Bien trang thai khai bao o dau tep (bcSo, bcHen, BC_GIAY): dat o day
   thi dungBangChay() chay truoc khi doc toi dong `let` se vap vao vung
   chet cua `let` va nem loi. */

function bcCacTrang() {
  return [...document.querySelectorAll('#bangChay .bc-trang')];
}

function veBangChay(so, nguoiBam) {
  const trang = bcCacTrang();
  if (!trang.length) return;
  bcSo = (so + trang.length) % trang.length;
  trang.forEach((t, i) => t.classList.toggle('hien', i === bcSo));
  const day = document.getElementById('bcChamDay');
  if (day) {
    [...day.children].forEach((c, i) => {
      c.classList.toggle('chon', i === bcSo);
      c.setAttribute('aria-selected', i === bcSo ? 'true' : 'false');
    });
  }
  // Nguoi dung tu bam thi dem lai tu dau, neu khong trang vua chon co
  // the bi doi di sau nua giay. Nhung neu con tro van dang nam trong
  // bang chuyen thi de yen: chinh cac nut bam cung nam trong do, bat
  // lai o day se lam bang chuyen chay tiep ngay duoi tay nguoi dung.
  const o = document.getElementById('bangChay');
  if (nguoiBam && !(o && (o.matches(':hover') || o.contains(document.activeElement)))) {
    batBangChay();
  }
}

function bangChayToi() { veBangChay(bcSo + 1, true); }
function bangChayLui() { veBangChay(bcSo - 1, true); }

function batBangChay() {
  tatBangChay();
  // May dat che do giam chuyen dong thi khong tu chay: nguoi dung van
  // bam cham hoac mui ten de xem tung trang.
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  bcHen = setInterval(() => {
    // Tab an di thi dung lai, khong quay vong trong nen vo ich.
    if (document.hidden) return;
    veBangChay(bcSo + 1);
  }, BC_GIAY * 1000);
}

function tatBangChay() {
  if (bcHen) { clearInterval(bcHen); bcHen = null; }
}

function dungBangChay() {
  const o = document.getElementById('bangChay');
  const day = document.getElementById('bcChamDay');
  if (!o || !day) return;

  day.setAttribute('role', 'tablist');
  day.innerHTML = bcCacTrang().map((t, i) => `
    <button type="button" role="tab" class="bc-cham${i ? '' : ' chon'}"
            aria-selected="${i ? 'false' : 'true'}"
            title="${thoat(t.dataset.ten || '')}"
            onclick="veBangChay(${i}, true)">
      <span>${thoat(t.dataset.ten || '')}</span></button>`).join('');

  // Dung lai khi nguoi dung dang doc hoac dang dung ban phim o trong.
  o.addEventListener('mouseenter', tatBangChay);
  o.addEventListener('mouseleave', batBangChay);
  o.addEventListener('focusin', tatBangChay);
  o.addEventListener('focusout', batBangChay);
  o.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') { e.preventDefault(); bangChayToi(); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); bangChayLui(); }
  });

  // Vuot ngang tren dien thoai
  let x0 = null;
  o.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; },
                     { passive: true });
  o.addEventListener('touchend', e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 45) (dx < 0 ? bangChayToi : bangChayLui)();
    x0 = null;
  }, { passive: true });

  veBangChay(0);
  batBangChay();
}

/* ---------------- Hiện dần khi cuộn tới ----------------
   Cac the mang lop .hien-dan nam im o duoi mot chut va trong suot, khi
   cuon toi thi noi len. Chi chay mot lan cho moi the. */
function ngamHienDan(trong) {
  const cac = [...(trong || document).querySelectorAll('.hien-dan:not(.da-hien)')];
  if (!cac.length) return;
  if (!('IntersectionObserver' in window)
      || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    cac.forEach(n => n.classList.add('da-hien'));
    return;
  }
  const mat = new IntersectionObserver((muc, chinh_no) => {
    muc.forEach(m => {
      if (!m.isIntersecting) return;
      // Cac the cung mot hang hien lech nhau mot chut cho co nhip, chu
      // khong bat ra cung luc nhu mot manh.
      const i = cac.indexOf(m.target);
      m.target.style.transitionDelay = ((i % 4) * 70) + 'ms';
      m.target.classList.add('da-hien');
      chinh_no.unobserve(m.target);
    });
  }, { rootMargin: '0px 0px -60px 0px', threshold: 0.08 });
  cac.forEach(n => mat.observe(n));
}

/* ---------------- Số đếm lên ----------------
   Chay tu 0 toi so that trong khoang nua giay. Chi de o bon o so lieu
   tren trang gioi thieu. */
function demLen(o, dich) {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches
      || dich <= 0 || dich > 100000) {
    o.textContent = dich;
    return;
  }
  const batDau = performance.now();
  const DAI = 650;
  const buoc = luc => {
    const t = Math.min(1, (luc - batDau) / DAI);
    // Cham dan ve cuoi cho giong mot con so dung lai, khong phai mot
    // bo dem bi cat ngang.
    const d = 1 - Math.pow(1 - t, 3);
    o.textContent = Math.round(dich * d);
    if (t < 1) requestAnimationFrame(buoc);
  };
  requestAnimationFrame(buoc);
}

/* Mo hop dang nhap. `loi_moi` la cau giai thich vi sao can dang nhap -
   dung khi khach bam vao mot chuc nang can quyen. */
function moHopDangNhap(che_do, loi_moi) {
  doiTab(che_do === 'dk' ? 'dk' : 'dn');
  document.getElementById('loiMoiDangNhap').innerHTML = loi_moi
    ? `<div class="thong-bao tb-y">${thoat(loi_moi)}</div>` : '';
  document.getElementById('oLoi').innerHTML = '';
  document.getElementById('lopPhuDN').classList.add('hien');
  capNhatKhoaCuon();
  setTimeout(() => {
    const o = document.getElementById(che_do === 'dk' ? 'dkTen' : 'dnTen');
    if (o) o.focus();
  }, 60);
}

/* Dong hop dang nhap.

   KHONG dong khi bam ra ngoai hop. Nguoi dung dang go dở mot bieu mau
   ma lo tay bam trat ra nen thi mat sach nhung gi vua go, va hop da co
   san nut X lan phim Esc de dong. */
function dongHopDangNhap() {
  document.getElementById('lopPhuDN').classList.remove('hien');
  doiCheDoQuenMatKhau(false);
  capNhatKhoaCuon();
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape'
      && document.getElementById('lopPhuDN').classList.contains('hien')) {
    dongHopDangNhap();
  }
});

/* --- Con mat xem mat khau da go ---
   Go nham mat khau roi bi bao sai ma khong biet minh go sai o dau la
   mot trong nhung ly do hay gap nhat khien nguoi ta bo cuoc o buoc
   dang nhap. */
function hienMatKhau(nut, oId) {
  const o = document.getElementById(oId);
  if (!o) return;
  const dangAn = o.type === 'password';
  o.type = dangAn ? 'text' : 'password';
  nut.innerHTML = dangAn ? MAT_NHAM : MAT_MO;
  nut.title = dangAn ? 'Ẩn mật khẩu' : 'Hiện mật khẩu';
  nut.setAttribute('aria-label', nut.title);
  o.focus();
}

/* Dat hinh con mat vao moi nut .mat-nhin co san trong trang. Chay mot
   lan luc khoi dong, de HTML khong phai nhung ca doan SVG sau lan. */
function gapNutMat() {
  document.querySelectorAll('.mat-nhin[data-mat]').forEach(n => {
    n.innerHTML = MAT_MO;
  });
}

/* --- Quên mật khẩu ---
   He thong khong gui duoc thu dien tu nen khong lam duoc lien ket dat
   lai mat khau qua email. Thay vao do nguoi dung gui don, quan tri
   vien doi chieu roi dat mat khau moi va bao lai. */
function doiCheDoQuenMatKhau(bat) {
  const o = document.getElementById('formQuenMK');
  if (!o) return;
  // Dang khong o che do quen mat khau ma lai bao tat: khong co gi de
  // lam, va neu cu chay tiep thi ham nay bat lai bieu mau dang nhap,
  // de len trang thai ma doi tab vua dat.
  if (!bat && o.style.display === 'none') return;
  o.style.display = bat ? 'block' : 'none';
  document.getElementById('formDangNhap').style.display = bat ? 'none' : 'block';
  document.querySelector('.tab-dn').style.display = bat ? 'none' : 'flex';
  document.querySelector('.dn-tro-giup').style.display = bat ? 'none' : 'block';
  document.getElementById('tieuDeDN').textContent =
    bat ? 'Quên mật khẩu' : 'Đăng nhập';
  document.getElementById('phuDeDN').textContent = bat
    ? 'Gửi đơn để quản trị viên đặt lại mật khẩu cho bạn'
    : 'Nhập tài khoản để vào hệ thống';
  document.getElementById('oLoi').innerHTML = '';
  if (bat) {
    const t = document.getElementById('qmkTen');
    t.value = document.getElementById('dnTen').value.trim();
    setTimeout(() => t.focus(), 60);
  }
}

async function guiDonQuenMatKhau(su_kien) {
  su_kien.preventDefault();
  const nut = document.getElementById('nutQMK');
  nut.disabled = true;
  try {
    const d = await goi('/api/quen-mat-khau', {
      method: 'POST',
      body: JSON.stringify({
        ten_dang_nhap: document.getElementById('qmkTen').value.trim(),
        lien_he: document.getElementById('qmkLienHe').value.trim(),
        loi_nhan: document.getElementById('qmkLoiNhan').value.trim(),
      }),
    });
    doiCheDoQuenMatKhau(false);
    hienTB('oLoi', 'ok', thoat(d.thong_bao), true);
    document.getElementById('qmkLienHe').value = '';
    document.getElementById('qmkLoiNhan').value = '';
  } catch (loi) {
    hienTB('oLoi', 'loi', thoat(loi.message), true);
  } finally {
    nut.disabled = false;
  }
}

/* Goi khi khach bam vao mot chuc nang can dang nhap. */
function canDangNhap(viec) {
  moHopDangNhap('dn',
    `Bạn cần đăng nhập để ${viec}. Chưa có tài khoản thì chọn thẻ Đăng ký.`);
}

/* ==================================================================
   BA KHOI BO SUNG CHO CAC TRANG TRUOC DAY BO TRONG NUA MAN HINH

   Nguyen tac: lap cho trong bang NOI DUNG CO ICH, khong phai keo gian
   nhung thu dang co cho day man hinh.
   ================================================================== */

/* --- Trang Tao de thi: cot phai xem truoc kho cau se rut ra --- */
/* Dem so cau da chon tay theo tung chuong, de giang vien nhin ra de
   co bi lech han ve mot chuong khong. */
function vePhanBoChuongDaChon() {
  if (!cauDaChon.length) return '<p class="nho-xam">Chưa chọn câu nào.</p>';
  const theoId = new Map(khoChonCau.map(c => [c.id, c]));
  const dem = new Map();
  cauDaChon.forEach(id => {
    const c = theoId.get(id);
    if (!c) return;
    dem.set(c.ten_chuong, (dem.get(c.ten_chuong) || 0) + 1);
  });
  return [...dem.entries()].map(([ten, n]) =>
    `<div class="hang-chuong"><span>${thoat(ten)}</span>
      <span class="so">${n}</span></div>`).join('');
}

async function xemTruocDe() {
  const o = document.getElementById('oXemTruocDe');
  if (!o) return;
  const monId = document.getElementById('deMon').value;
  if (!monId) {
    o.innerHTML = `<h3>Đề sẽ được rút như thế nào</h3>
      <p class="nho-xam">Chọn môn học và phạm vi ở bên trái để xem số câu
      đã kiểm duyệt đang có.</p>`;
    return;
  }
  const chuongId = document.getElementById('deChuong').value;

  // De tu chon thi khong co gi de "rut": so cau la so cau da chon, va
  // ai lam de nay cung gap dung bo cau do.
  if (kieuRaDe() === 'tu_chon') {
    const n = cauDaChon.length;
    o.innerHTML = `
      <h3>Đề này gồm những câu nào</h3>
      <p>Đề gồm <b>${n}</b> câu bạn tự chọn. Mọi sinh viên làm đề này đều
      gặp đúng ${n} câu đó${document.getElementById('deXaoCau').checked
        ? ', chỉ khác thứ tự câu' : ', theo đúng thứ tự bạn chọn'}.</p>
      <div class="thong-bao ${n ? 'tb-ok' : 'tb-y'}" style="margin:10px 0">
        ${n ? 'Đề đã sẵn sàng. Bấm Tạo đề thi để lưu lại.'
            : 'Chưa chọn câu nào. Tích vào các câu trong bảng bên trái.'}
      </div>
      <h3 style="margin-top:16px">Phân bổ theo chương</h3>
      ${vePhanBoChuongDaChon()}`;
    return;
  }

  const soCau = parseInt(document.getElementById('deSoCau').value, 10) || 0;

  try {
    // /api/mon-hoc chi tra ve thong tin mon, danh sach chuong nam o
    // diem cuoi rieng /api/chuong?mon_hoc_id=...
    const dsChuong = await goi('/api/chuong?' +
      new URLSearchParams({ mon_hoc_id: monId }));
    const canXet = chuongId
      ? (dsChuong || []).filter(c => String(c.id) === String(chuongId))
      : (dsChuong || []);

    // Dem so cau da duyet cua tung chuong, chay song song cho nhanh.
    const dem = await Promise.all(canXet.map(c =>
      goi('/api/cau-hoi?' + new URLSearchParams({
        chuong_id: c.id, trang_thai: 'da_duyet', moi_trang: 5,
      })).then(k => k.tong).catch(() => 0)));

    const tong = dem.reduce((a, b) => a + b, 0);
    const du = tong >= soCau;

    o.innerHTML = `
      <h3>Đề sẽ được rút như thế nào</h3>
      <p>Hệ thống rút ngẫu nhiên <b>${soCau}</b> câu từ
      <b>${tong}</b> câu đã kiểm duyệt trong phạm vi bạn chọn.</p>
      <div class="thong-bao ${du ? 'tb-ok' : 'tb-loi'}" style="margin:10px 0">
        ${du
          ? 'Kho câu hỏi đủ để ra đề. Mỗi sinh viên nhận một bộ câu khác nhau.'
          : `Chỉ còn ${tong} câu, không đủ ${soCau} câu. Hãy duyệt thêm câu hỏi
             hoặc giảm số câu của đề.`}
      </div>
      <h3 style="margin-top:16px">Câu đã duyệt theo chương</h3>
      ${canXet.map((c, i) => `<div class="hang-chuong ${dem[i] ? '' : 'thieu'}">
          <span>${thoat(c.ten_chuong)}</span>
          <span class="so">${dem[i]}</span>
        </div>`).join('') || '<p class="nho-xam">Môn này chưa có chương nào.</p>'}
      <p class="nho-xam" style="margin-top:14px">Chỉ câu đã qua kiểm duyệt mới
      được rút. Câu đang chờ duyệt hoặc bị từ chối không bao giờ vào đề.</p>`;
  } catch (loi) {
    o.innerHTML = `<div class="thong-bao tb-loi">${thoat(loi.message)}</div>`;
  }
}

/* --- Trang Thong ke: bang tong hop moi de, hien ngay khi mo trang --- */
async function taiTongHopDe() {
  const o = document.getElementById('oTongHopDe');
  if (!o) return;
  try {
    const ds = await goi('/api/thong-ke/tat-ca-de');
    if (!ds.length) {
      o.innerHTML = `<div class="the phang trong-rong">
        <p>Chưa có đề thi nào.</p>
        <button onclick="moTrang('trang-tao-de')">Tạo đề thi đầu tiên</button>
      </div>`;
      return;
    }
    const chuaThi = ds.filter(d => !d.so_luot).length;
    o.innerHTML = `<div class="the">
      <h3>Tổng hợp các đề thi</h3>
      <p class="nho-xam">${ds.length} đề, ${chuaThi} đề chưa ai làm.
      Bấm vào tên đề để xem phổ điểm chi tiết.</p>
      <table><thead><tr>
        <th>Đề thi</th><th class="phai">Lượt thi</th>
        <th class="phai">Điểm TB</th><th class="phai">Cao nhất</th>
        <th class="phai">Dưới 5</th>
      </tr></thead><tbody>
      ${ds.map(d => `<tr>
        <td><a href="#" onclick="chonDeThongKe(${d.id});return false">${thoat(d.ten_de)}</a>
          ${d.cong_khai ? '' : '<span class="nhan n-xam">Riêng tư</span>'}</td>
        <td class="phai">${d.so_luot}</td>
        <td class="phai">${d.diem_tb === null ? '—'
          : `<b class="${d.diem_tb < 5 ? 'chu-do' : ''}">${d.diem_tb}</b>`}</td>
        <td class="phai">${d.diem_cao === null ? '—' : d.diem_cao}</td>
        <td class="phai">${d.so_luot ? d.so_duoi_5 : '—'}</td>
      </tr>`).join('')}
      </tbody></table></div>`;
  } catch (loi) {
    o.innerHTML = `<div class="thong-bao tb-loi">${thoat(loi.message)}</div>`;
  }
}

function chonDeThongKe(id) {
  const o = document.getElementById('tkDeThi');
  o.value = String(id);
  xemThongKe();
  document.querySelector('#trang-thong-ke .tieu-de-phu')
    .scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* --- Trang Xep hang: khoi "vi tri cua ban" o cot phai --- */
function veViTriToi(ds) {
  const o = document.getElementById('oViTriToi');
  if (!o || !toi) return;
  // Doi chieu bang ID. Truoc day doi chieu bang `ten_dang_nhap`, ma
  // bang xep hang khong he tra ve truong do - nen phep so sanh LUON
  // sai, va o "Vi tri cua ban" bao "ban chua co diem thuong nao" ngay
  // ca khi nguoi dung dang dung hang nhi trong chinh bang ben canh.
  const i = ds.findIndex(x => x.id === toi.id);
  if (i < 0) {
    o.innerHTML = `<h3>Vị trí của bạn</h3>
      <p class="nho-xam">Bạn chưa có điểm thưởng nào. Đóng góp một câu hỏi
      được duyệt hoặc hoàn thành một bài thi là có tên trong bảng.</p>
      <div class="hang-nut sat">
        <button class="phu nho" onclick="moTrang('trang-dong-gop')">Gửi câu hỏi</button>
      </div>`;
    return;
  }
  const t = ds[i];
  const tren = i > 0 ? ds[i - 1].diem_thuong - t.diem_thuong : 0;
  o.innerHTML = `<h3>Vị trí của bạn</h3>
    <div class="luoi luoi-2" style="margin:10px 0">
      <div class="o-so"><div class="nhan">Hạng</div><div class="so">${i + 1}</div></div>
      <div class="o-so nhan-manh"><div class="nhan">Điểm thưởng</div>
        <div class="so">${t.diem_thuong}</div></div>
    </div>
    <p class="nho-xam">${i === 0
      ? 'Bạn đang dẫn đầu bảng đóng góp.'
      : `Còn <b>${tren}</b> điểm nữa là vượt được hạng ${i}.`}</p>`;
}
