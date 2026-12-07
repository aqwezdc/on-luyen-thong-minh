"""Cac lop du lieu vao/ra cua API, kem quy tac kiem tra."""
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


def _khong_rong(v: str, ten: str) -> str:
    if not v or not v.strip():
        raise ValueError(f"{ten} không được để trống")
    return v.strip()


MAT_KHAU_QUA_DE = {
    "123456", "1234567", "12345678", "123456789", "1234567890",
    "password", "matkhau", "123123", "111111", "000000", "abc123",
    "qwerty", "iloveyou", "admin123", "sinhvien", "giangvien",
    "12345", "654321", "aaaaaa", "123321", "khongbiet",
}


def kiem_mat_khau(mat_khau: str, ten_dang_nhap: str = "") -> str:
    """Chan nhung mat khau ma mot nguoi la doan ra trong vai lan thu.

    Khong ep ky tu dac biet hay chu hoa: quy tac kieu do chi khien nguoi
    dung dat "Matkhau@123" roi ghi ra giay. Chan dung ba truong hop that
    su nguy hiem: nam trong danh sach mat khau pho bien nhat, trung voi
    ten dang nhap, va chi gom mot ky tu lap lai.
    """
    mk = (mat_khau or "").strip()
    thuong = mk.lower()
    if thuong in MAT_KHAU_QUA_DE:
        raise ValueError(
            "Mật khẩu này nằm trong danh sách bị đoán ra đầu tiên. "
            "Hãy chọn mật khẩu khác.")
    if ten_dang_nhap and thuong == ten_dang_nhap.strip().lower():
        raise ValueError("Mật khẩu không được trùng với tên đăng nhập")
    if len(set(mk)) == 1:
        raise ValueError("Mật khẩu không được chỉ gồm một ký tự lặp lại")
    return mk


def kiem_so_dien_thoai(v: str, bat_buoc: bool = False) -> str:
    """Kiem so dien thoai o muc du de chan go nham, khong hon.

    Khong rang buoc dau so nha mang: dau so thay doi theo nam, va mot
    so giang vien dung so co dinh co ma vung. Chi doi chuoi so hop ly
    sau khi bo dau cach, dau cham va dau gach noi.
    """
    v = (v or "").strip()
    if not v:
        if bat_buoc:
            raise ValueError("Số điện thoại không được để trống")
        return ""
    gon = v.replace(" ", "").replace(".", "").replace("-", "")
    so = gon[1:] if gon.startswith("+") else gon
    if not so.isdigit() or not (8 <= len(so) <= 15):
        raise ValueError("Số điện thoại không hợp lệ (chỉ gồm chữ số, "
                         "8 đến 15 chữ số, có thể bắt đầu bằng dấu +)")
    return gon


class DangKyIn(BaseModel):
    """Buoc dang ky hoi cang it cang tot.

    Chi ten dang nhap va mat khau la bat buoc voi sinh vien. Ho ten, ma
    sinh vien, lop, nganh deu dien sau o muc Thong tin ca nhan - hoi het
    ngay tu dau thi phan lon nguoi ta bo di giua chung. Rieng nguoi xin
    quyen giang vien van phai khai don vi va so dien thoai, vi quyen do
    cho phep duyet cau hoi va xem dap an nen quan tri phai xac minh duoc.
    """
    ten_dang_nhap: str = Field(min_length=3, max_length=50)
    mat_khau: str = Field(min_length=6, max_length=100)
    ho_ten: str = ""
    email: str = ""
    vai_tro: str = "sinh_vien"
    don_vi: str = ""
    so_dien_thoai: str = ""

    @field_validator("ten_dang_nhap")
    @classmethod
    def kiem_ten(cls, v):
        v = v.strip().lower()
        if not all(c.isalnum() or c in "._-" for c in v):
            raise ValueError("Tên đăng nhập chỉ gồm chữ, số và các ký tự . _ -")
        return v

    @field_validator("vai_tro")
    @classmethod
    def kiem_vai_tro(cls, v):
        if v not in ("sinh_vien", "giang_vien"):
            raise ValueError("Vai trò chỉ được là sinh viên hoặc giảng viên")
        return v

    @model_validator(mode="after")
    def kiem_ho_so_giang_vien(self):
        """Xin quyen giang vien thi phai khai don vi va so dien thoai.

        Khong co hai thong tin nay thi quan tri khong biet dua vao dau
        de xet don, nen don bi chan ngay tu buoc nhap du lieu. Dung
        model_validator de bat ca truong hop nguoi goi API bo han hai
        truong nay thay vi gui chuoi rong.
        """
        self.ho_ten = self.ho_ten.strip()
        self.mat_khau = kiem_mat_khau(self.mat_khau, self.ten_dang_nhap)
        if self.vai_tro != "giang_vien":
            return self
        if not self.don_vi.strip():
            raise ValueError("Đơn vị công tác không được để trống")
        self.don_vi = self.don_vi.strip()
        self.so_dien_thoai = kiem_so_dien_thoai(self.so_dien_thoai, bat_buoc=True)
        return self


class TaoNguoiDungIn(BaseModel):
    """Quan tri tu tao tai khoan, dung ngay khong qua buoc phe chuan."""
    ten_dang_nhap: str = Field(min_length=3, max_length=50)
    mat_khau: str = Field(min_length=4, max_length=100)
    ho_ten: str = Field(min_length=2, max_length=100)
    email: str = ""
    vai_tro: str = "giang_vien"
    don_vi: str = ""
    so_dien_thoai: str = ""

    @field_validator("so_dien_thoai")
    @classmethod
    def kiem_sdt(cls, v):
        return kiem_so_dien_thoai(v)

    @field_validator("ten_dang_nhap")
    @classmethod
    def kiem_ten(cls, v):
        v = v.strip().lower()
        if not all(c.isalnum() or c in "._-" for c in v):
            raise ValueError("Tên đăng nhập chỉ gồm chữ, số và các ký tự . _ -")
        return v

    @field_validator("vai_tro")
    @classmethod
    def kiem_vai_tro(cls, v):
        if v not in ("sinh_vien", "giang_vien", "admin"):
            raise ValueError("Vai trò không hợp lệ")
        return v


class TuChoiTaiKhoanIn(BaseModel):
    ly_do: str = Field(min_length=3, max_length=300)


class DangNhapIn(BaseModel):
    ten_dang_nhap: str
    mat_khau: str


class DoiMatKhauIn(BaseModel):
    mat_khau_cu: str
    mat_khau_moi: str = Field(min_length=6, max_length=100)

    @field_validator("mat_khau_moi")
    @classmethod
    def kiem_moi(cls, v):
        # Chan o day nua, khong chi o buoc dang ky: doi mat khau sang mot
        # chuoi de doan thi cung ho hong y het nhu dat no tu dau.
        return kiem_mat_khau(v)


class CapNhatHoSoIn(BaseModel):
    """Thong tin ca nhan, dien sau khi dang nhap va deu tuy chon.

    Ho ten de trong thi he thong hien ten dang nhap, khong chan luu.
    """
    ho_ten: str = Field(default="", max_length=100)
    email: str = ""
    ma_sinh_vien: str = Field(default="", max_length=30)
    lop: str = Field(default="", max_length=50)
    nganh: str = Field(default="", max_length=100)
    so_dien_thoai: str = Field(default="", max_length=20)
    don_vi: str = Field(default="", max_length=150)

    @field_validator("ho_ten", "ma_sinh_vien", "lop", "nganh", "don_vi", "email")
    @classmethod
    def cat_khoang_trang(cls, v):
        return (v or "").strip()

    @field_validator("so_dien_thoai")
    @classmethod
    def kiem_sdt(cls, v):
        return kiem_so_dien_thoai(v)


class DatLaiMatKhauIn(BaseModel):
    """Quan tri dat lai mat khau cho mot nguoi dung da quen mat khau."""
    mat_khau_moi: str = Field(min_length=6, max_length=100)


class QuenMatKhauIn(BaseModel):
    """Don xin dat lai mat khau, khong can dang nhap."""
    ten_dang_nhap: str = Field(min_length=3, max_length=50)
    lien_he: str = Field(default="", max_length=150)
    loi_nhan: str = Field(default="", max_length=400)

    @field_validator("ten_dang_nhap")
    @classmethod
    def chuan_ten(cls, v):
        return v.strip().lower()


class MonHocIn(BaseModel):
    ma_mon: str = Field(min_length=1, max_length=20)
    ten_mon: str = Field(min_length=2, max_length=150)
    mo_ta: str = ""

    @field_validator("ma_mon")
    @classmethod
    def chuan_ma(cls, v):
        return v.strip().upper()


class ChuongIn(BaseModel):
    mon_hoc_id: int
    ten_chuong: str = Field(min_length=2, max_length=200)
    thu_tu: int = Field(default=1, ge=1, le=999)


class ChuongSuaIn(BaseModel):
    ten_chuong: str = Field(min_length=2, max_length=200)
    thu_tu: int = Field(default=1, ge=1, le=999)


class CauHoiIn(BaseModel):
    chuong_id: int
    noi_dung: str
    dap_an_a: str
    dap_an_b: str
    dap_an_c: str
    dap_an_d: str
    dap_an_dung: str
    giai_thich: str = ""
    do_kho: str = "trung_binh"
    nguon: str
    giay_phep: str
    sinh_boi_ai: bool = False

    @field_validator("noi_dung", "dap_an_a", "dap_an_b", "dap_an_c", "dap_an_d",
                     "nguon", "giay_phep")
    @classmethod
    def khong_de_trong(cls, v, info):
        return _khong_rong(v, info.field_name.replace("_", " "))

    @field_validator("dap_an_dung")
    @classmethod
    def kiem_dap_an(cls, v):
        v = (v or "").strip().upper()
        if v not in ("A", "B", "C", "D"):
            raise ValueError("Đáp án đúng phải là A, B, C hoặc D")
        return v

    @field_validator("do_kho")
    @classmethod
    def kiem_do_kho(cls, v):
        return v if v in ("de", "trung_binh", "kho") else "trung_binh"

    def kiem_tra_bon_dap_an(self):
        """Bon dap an phai khac nhau, neu khong cau hoi vo nghia."""
        ds = [self.dap_an_a.strip().lower(), self.dap_an_b.strip().lower(),
              self.dap_an_c.strip().lower(), self.dap_an_d.strip().lower()]
        if len(set(ds)) < 4:
            raise ValueError("Bốn đáp án phải khác nhau")


class DuyetIn(BaseModel):
    ly_do: str = ""


class KhoaAIIn(BaseModel):
    """Khoa Gemini rieng ma nguoi dung tu dat."""
    khoa: str = Field(min_length=20, max_length=200)

    @field_validator("khoa")
    @classmethod
    def kiem_dang_khoa(cls, v):
        v = v.strip()
        if " " in v or "\n" in v:
            raise ValueError("Khóa không được chứa khoảng trắng")
        return v


class HoiTroGiangIn(BaseModel):
    """Mot luot hoi cua sinh vien gui cho tro giang AI.

    cau_hoi_id BAT BUOC. Tro giang chi la cho de giang lai mot cau hoi
    on tap cu the, khong phai mot khung chat chung.

    Chan o day chu khong chi dan mo hinh "dung tra loi linh tinh": loi
    nhac la thu nguoi dung co the uon duoc, con rang buoc nay thi
    khong. Khong co ma cau hoi thi yeu cau bi tu choi ngay, chua ton
    mot luot goi API nao.
    """
    noi_dung: str = Field(min_length=3, max_length=1000)
    cau_hoi_id: int = Field(gt=0)

    # Hoi nhieu cau mot luot. cau_hoi_id van la cau THU NHAT va van bat
    # buoc - giu vay thi moi duong cu (nhat ky, bo nho dem, cac ban kiem
    # thu) khong phai viet lai, va khong co duong nao goi duoc tro giang
    # ma khong kem it nhat mot ma cau hoi.
    #
    # Chan so luong o ngay day, truoc khi cham toi co so du lieu: khong
    # chan thi ai do gui mot nghin ma la may chu ngoi doc mot nghin cau
    # hoi roi ghep thanh mot loi nhac khong lo. Tran that nam o may chu
    # (SO_CAU_MOI_LUOT), day chi la lop chan som cho re.
    cau_hoi_them: List[int] = Field(default_factory=list, max_length=8)

    @field_validator("cau_hoi_them")
    @classmethod
    def kiem_ma_them(cls, v):
        if any(m <= 0 for m in v):
            raise ValueError("Mã câu hỏi phải là số dương")
        return v


class SinhCauHoiIn(BaseModel):
    chuong_id: int
    van_ban: str
    so_cau: int = Field(default=5, ge=1, le=20)
    nguon: str
    giay_phep: str

    @field_validator("nguon", "giay_phep")
    @classmethod
    def khong_de_trong(cls, v, info):
        return _khong_rong(v, info.field_name)


class DeThiIn(BaseModel):
    """Mot de thi, theo mot trong hai kieu ra de.

    ngau_nhien: moi luot thi rut `so_cau` cau bat ky trong pham vi da
      chon, nen hai nguoi ngoi canh nhau khong trung de.
    tu_chon:    de gom dung nhung cau trong `cau_hoi_ids`, dung thu tu
      do. `so_cau` khi do lay theo so cau da chon, khong nhan tu nguoi
      goi - de so cau tren man hinh khong bao gio lech voi de that.
    """
    ten_de: str = Field(min_length=2, max_length=200)
    mon_hoc_id: int
    chuong_id: Optional[int] = None
    so_cau: int = Field(default=10, ge=1, le=100)
    thoi_gian_phut: int = Field(default=15, ge=1, le=300)
    xao_cau_hoi: bool = True
    xao_dap_an: bool = True
    cong_khai: bool = True
    kieu_chon: str = "ngau_nhien"
    cau_hoi_ids: List[int] = []

    @field_validator("kieu_chon")
    @classmethod
    def kiem_kieu(cls, v):
        if v not in ("ngau_nhien", "tu_chon"):
            raise ValueError("Kiểu ra đề không hợp lệ")
        return v

    @model_validator(mode="after")
    def kiem_cau_tu_chon(self):
        if self.kieu_chon != "tu_chon":
            self.cau_hoi_ids = []
            return self
        # Bo trung ma giu nguyen thu tu giang vien da chon
        da_co, sach = set(), []
        for i in self.cau_hoi_ids:
            if i not in da_co:
                da_co.add(i)
                sach.append(i)
        if not sach:
            raise ValueError("Hãy chọn ít nhất một câu hỏi cho đề thi")
        if len(sach) > 100:
            raise ValueError("Một đề thi nhiều nhất 100 câu")
        self.cau_hoi_ids = sach
        self.so_cau = len(sach)
        return self


class DapAnIn(BaseModel):
    cau_hoi_id: int
    dap_an_chon: Optional[str] = None


class NopBaiIn(BaseModel):
    dap_an: List[DapAnIn] = []


class BaoCaoIn(BaseModel):
    ly_do: str = Field(min_length=10, max_length=500)


class VaiTroIn(BaseModel):
    vai_tro: str

    @field_validator("vai_tro")
    @classmethod
    def kiem_vai_tro(cls, v):
        if v not in ("sinh_vien", "giang_vien", "admin"):
            raise ValueError("Vai trò không hợp lệ")
        return v
