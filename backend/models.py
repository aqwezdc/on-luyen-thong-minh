"""Cac bang du lieu cua he thong on luyen."""
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base

# Cac gia tri dung chung
VAI_TRO = ("sinh_vien", "giang_vien", "admin")
TRANG_THAI_CAU_HOI = ("cho_duyet", "da_duyet", "tu_choi")
DO_KHO = ("de", "trung_binh", "kho")

# Diem thuong
DIEM_DONG_GOP_DUOC_DUYET = 10
DIEM_HOAN_THANH_BAI_THI = 5
DIEM_THUONG_DIEM_CAO = 10   # cong them neu dat tu 8.0 tro len

# Khong con nguong tu dong go cau hoi. Truoc day du 3 nguoi bao cao la
# cau hoi tu quay ve hang cho - nghia la ba tai khoan ao du suc rut ca
# ngan hang cau hoi ra khoi he thong. Bao cao gio chi la mot don gui
# toi giang vien; chi con nguoi moi quyet dinh go hay giu.

# Han su dung cua mot phien dang nhap (gio)
SO_GIO_PHIEN = 24

# An han khi nop bai (giay) - bu cho do tre mang
AN_HAN_NOP_BAI = 30


class NguoiDung(Base):
    __tablename__ = "nguoi_dung"

    id = Column(Integer, primary_key=True, index=True)
    ten_dang_nhap = Column(String(50), unique=True, nullable=False, index=True)
    mat_khau_hash = Column(String(200), nullable=False)
    muoi = Column(String(50), nullable=False)
    ho_ten = Column(String(100), nullable=False)
    email = Column(String(120), default="")
    vai_tro = Column(String(20), nullable=False, default="sinh_vien")
    diem_thuong = Column(Integer, default=0)
    so_cau_dong_gop = Column(Integer, default=0)
    khoa = Column(Boolean, default=False)
    # Tai khoan giang vien tu dang ky phai cho admin phe chuan
    cho_kich_hoat = Column(Boolean, default=False)
    # Khoa Gemini rieng cua nguoi dung, luu duoi dang da ma hoa. Nguoi co
    # khoa rieng thi dung han muc cua chinh ho nen khong bi gioi han luot;
    # nguoi khong co thi dung khoa chung cua he thong va bi gioi han.
    khoa_ai_ma_hoa = Column(Text, default="")
    khoa_ai_mat_na = Column(String(40), default="")
    # Nguoi xin quyen giang vien phai khai don vi va so dien thoai, neu
    # khong thi quan tri khong co can cu nao de xet don. Truong khong cap
    # "ma can bo" nen khong hoi thong tin do; so dien thoai la thu quan
    # tri goi duoc de xac minh that.
    don_vi = Column(String(150), default="")
    so_dien_thoai = Column(String(20), default="")
    # Giu lai de khong lam hong du lieu cu da nhap truoc day; khong con
    # hoi o buoc dang ky nua.
    ma_can_bo = Column(String(40), default="")
    # Ho so hoc tap: deu KHONG bat buoc, nguoi dung tu dien sau khi dang
    # nhap o muc Thong tin ca nhan. Dang ky chi can ten dang nhap va mat
    # khau, hoi them o buoc do chi lam nguoi ta bo di.
    ma_sinh_vien = Column(String(30), default="")
    lop = Column(String(50), default="")
    nganh = Column(String(100), default="")
    # Ai phe chuan, vao luc nao, va neu tu choi thi vi ly do gi
    nguoi_phe_chuan = Column(String(50), default="")
    ngay_phe_chuan = Column(DateTime)
    ly_do_tu_choi = Column(String(300), default="")
    # Quyen dong gop va bao cao la quyen KIEM DUOC, khong phai quyen cap
    # san luc dang ky. Tai khoan tao ra de spam thi khong mang theo quyen
    # gi, vi no chua lam bai thi nao va chua co cau nao duoc duyet.
    khoa_dong_gop = Column(Boolean, default=False)
    so_cau_bi_tu_choi = Column(Integer, default=0)
    khoa_bao_cao = Column(Boolean, default=False)
    so_bao_cao_bi_bo_qua = Column(Integer, default=0)

    # Dia chi mang luc dang ky. Dung de chan mot may tu tao hang loat
    # tai khoan ao - khong de xac dinh danh tinh ai.
    ip_dang_ky = Column(String(60), default="", index=True)
    ngay_tao = Column(DateTime, default=datetime.utcnow, index=True)

    cau_hoi_dong_gop = relationship(
        "CauHoi", back_populates="nguoi_dong_gop",
        foreign_keys="CauHoi.nguoi_dong_gop_id",
    )
    bai_lam = relationship("BaiLam", back_populates="sinh_vien")


class PhienDangNhap(Base):
    __tablename__ = "phien_dang_nhap"

    id = Column(Integer, primary_key=True)
    token = Column(String(80), unique=True, index=True, nullable=False)
    nguoi_dung_id = Column(Integer, ForeignKey("nguoi_dung.id"), nullable=False)
    ngay_tao = Column(DateTime, default=datetime.utcnow)
    ngay_het_han = Column(DateTime)

    nguoi_dung = relationship("NguoiDung")


class MonHoc(Base):
    __tablename__ = "mon_hoc"

    id = Column(Integer, primary_key=True, index=True)
    ma_mon = Column(String(20), unique=True, nullable=False)
    ten_mon = Column(String(150), nullable=False)
    mo_ta = Column(Text, default="")
    ngay_tao = Column(DateTime, default=datetime.utcnow)

    chuong = relationship(
        "Chuong", back_populates="mon_hoc", cascade="all, delete-orphan"
    )


class Chuong(Base):
    __tablename__ = "chuong"

    id = Column(Integer, primary_key=True, index=True)
    mon_hoc_id = Column(Integer, ForeignKey("mon_hoc.id"), nullable=False)
    ten_chuong = Column(String(200), nullable=False)
    thu_tu = Column(Integer, default=1)

    mon_hoc = relationship("MonHoc", back_populates="chuong")
    cau_hoi = relationship(
        "CauHoi", back_populates="chuong", cascade="all, delete-orphan"
    )


class CauHoi(Base):
    """Moi cau hoi deu phai khai bao nguon va giay phep truoc khi duyet."""
    __tablename__ = "cau_hoi"

    id = Column(Integer, primary_key=True, index=True)
    chuong_id = Column(Integer, ForeignKey("chuong.id"), nullable=False)
    noi_dung = Column(Text, nullable=False)
    dap_an_a = Column(Text, nullable=False)
    dap_an_b = Column(Text, nullable=False)
    dap_an_c = Column(Text, nullable=False)
    dap_an_d = Column(Text, nullable=False)
    dap_an_dung = Column(String(1), nullable=False)   # A / B / C / D
    giai_thich = Column(Text, default="")
    do_kho = Column(String(20), default="trung_binh")

    # Truy xuat nguon goc
    nguon = Column(String(300), nullable=False, default="")
    giay_phep = Column(String(100), nullable=False, default="")
    sinh_boi_ai = Column(Boolean, default=False)

    # Kiem duyet
    trang_thai = Column(String(20), default="cho_duyet", index=True)
    ly_do_tu_choi = Column(Text, default="")
    nguoi_dong_gop_id = Column(Integer, ForeignKey("nguoi_dung.id"))
    nguoi_duyet_id = Column(Integer, ForeignKey("nguoi_dung.id"))
    ngay_duyet = Column(DateTime)
    ngay_tao = Column(DateTime, default=datetime.utcnow)
    da_cong_diem = Column(Boolean, default=False)

    # Thong ke
    so_lan_xuat_hien = Column(Integer, default=0)
    so_lan_tra_loi_dung = Column(Integer, default=0)
    so_lan_bi_bao_cao = Column(Integer, default=0)

    # Chong cau hoi trung lap. khoa_trung la ma bam cua noi dung da
    # chuan hoa - dung de bat cau trung het trong mot phep tra bang chi
    # muc, khong phai duyet ca ngan hang. Hai cot con lai ghi lai cau
    # giong nhat tim duoc va muc do giong, de giang vien doi chieu.
    khoa_trung = Column(String(64), index=True, default="")
    nghi_trung_id = Column(Integer, ForeignKey("cau_hoi.id"))
    do_giong = Column(Integer, default=0)

    chuong = relationship("Chuong", back_populates="cau_hoi")
    nguoi_dong_gop = relationship(
        "NguoiDung", foreign_keys=[nguoi_dong_gop_id],
        back_populates="cau_hoi_dong_gop",
    )
    nguoi_duyet = relationship("NguoiDung", foreign_keys=[nguoi_duyet_id])


class DeThi(Base):
    __tablename__ = "de_thi"

    id = Column(Integer, primary_key=True, index=True)
    ten_de = Column(String(200), nullable=False)
    mon_hoc_id = Column(Integer, ForeignKey("mon_hoc.id"), nullable=False)
    chuong_id = Column(Integer, ForeignKey("chuong.id"))   # None = ca mon
    so_cau = Column(Integer, default=10)
    # "ngau_nhien": moi luot thi rut ngau nhien so_cau tu kho cua mon
    # hoac cua chuong. "tu_chon": giang vien chon tay tung cau, de thi
    # luon gom dung nhung cau do.
    #
    # Rut ngau nhien tot khi muon moi nguoi mot de khac nhau, nhung co
    # luc giang vien phai ra dung mot bo cau: on tap truoc ky thi, hoac
    # mot de chung de ca lop doi chieu diem voi nhau.
    kieu_chon = Column(String(20), default="ngau_nhien")
    thoi_gian_phut = Column(Integer, default=15)
    xao_cau_hoi = Column(Boolean, default=True)
    xao_dap_an = Column(Boolean, default=True)
    cong_khai = Column(Boolean, default=True)
    nguoi_tao_id = Column(Integer, ForeignKey("nguoi_dung.id"))
    ngay_tao = Column(DateTime, default=datetime.utcnow)

    mon_hoc = relationship("MonHoc")
    chuong = relationship("Chuong")
    nguoi_tao = relationship("NguoiDung")
    bai_lam = relationship(
        "BaiLam", back_populates="de_thi", cascade="all, delete-orphan"
    )
    cau_hoi_chon = relationship(
        "CauHoiDeThi", back_populates="de_thi",
        cascade="all, delete-orphan", order_by="CauHoiDeThi.thu_tu",
    )


class CauHoiDeThi(Base):
    """Cac cau hoi giang vien chon tay cho mot de thi.

    Chi dung khi DeThi.kieu_chon == "tu_chon"; de rut ngau nhien thi
    bang nay rong.
    """
    __tablename__ = "cau_hoi_de_thi"
    __table_args__ = (
        UniqueConstraint("de_thi_id", "cau_hoi_id", name="uq_de_thi_cau_hoi"),
    )

    id = Column(Integer, primary_key=True)
    de_thi_id = Column(Integer, ForeignKey("de_thi.id"), nullable=False, index=True)
    cau_hoi_id = Column(Integer, ForeignKey("cau_hoi.id"), nullable=False, index=True)
    thu_tu = Column(Integer, default=1)

    de_thi = relationship("DeThi", back_populates="cau_hoi_chon")
    cau_hoi = relationship("CauHoi")


class BaiLam(Base):
    __tablename__ = "bai_lam"

    id = Column(Integer, primary_key=True, index=True)
    de_thi_id = Column(Integer, ForeignKey("de_thi.id"), nullable=False)
    sinh_vien_id = Column(Integer, ForeignKey("nguoi_dung.id"), nullable=False)
    thoi_gian_bat_dau = Column(DateTime, default=datetime.utcnow)
    thoi_gian_nop = Column(DateTime)
    han_nop = Column(DateTime)          # tinh san khi bat dau lam bai
    diem = Column(Float)
    so_cau_dung = Column(Integer, default=0)
    tong_so_cau = Column(Integer, default=0)
    da_nop = Column(Boolean, default=False)
    nop_tre = Column(Boolean, default=False)

    de_thi = relationship("DeThi", back_populates="bai_lam")
    sinh_vien = relationship("NguoiDung", back_populates="bai_lam")
    chi_tiet = relationship(
        "ChiTietBaiLam", back_populates="bai_lam", cascade="all, delete-orphan"
    )


class ChiTietBaiLam(Base):
    __tablename__ = "chi_tiet_bai_lam"

    id = Column(Integer, primary_key=True)
    bai_lam_id = Column(Integer, ForeignKey("bai_lam.id"), nullable=False)
    cau_hoi_id = Column(Integer, ForeignKey("cau_hoi.id"), nullable=False)
    thu_tu = Column(Integer, default=1)
    thu_tu_dap_an = Column(String(20), default="A,B,C,D")  # ket qua xao dap an
    dap_an_chon = Column(String(1))
    dung = Column(Boolean, default=False)

    bai_lam = relationship("BaiLam", back_populates="chi_tiet")
    cau_hoi = relationship("CauHoi")


class BaoCaoCauHoi(Base):
    """Sinh vien bao cao cau hoi sai/mo ho -> quay lai hang cho duyet.

    Rang buoc duy nhat (cau_hoi_id, nguoi_bao_cao_id) bao dam moi nguoi
    chi bao cao mot cau hoi dung mot lan, tranh viec mot nguoi tu minh
    go bo cau hoi khoi he thong.
    """
    __tablename__ = "bao_cao_cau_hoi"
    __table_args__ = (
        UniqueConstraint("cau_hoi_id", "nguoi_bao_cao_id", name="uq_bao_cao"),
    )

    id = Column(Integer, primary_key=True)
    cau_hoi_id = Column(Integer, ForeignKey("cau_hoi.id"), nullable=False)
    nguoi_bao_cao_id = Column(Integer, ForeignKey("nguoi_dung.id"), nullable=False)
    ly_do = Column(Text, nullable=False)
    da_xu_ly = Column(Boolean, default=False)
    ngay_tao = Column(DateTime, default=datetime.utcnow)

    cau_hoi = relationship("CauHoi")
    nguoi_bao_cao = relationship("NguoiDung")


class NhatKyDiem(Base):
    """Lich su cong diem thuong, de minh bach voi nguoi dung."""
    __tablename__ = "nhat_ky_diem"

    id = Column(Integer, primary_key=True)
    nguoi_dung_id = Column(Integer, ForeignKey("nguoi_dung.id"), nullable=False)
    so_diem = Column(Integer, nullable=False)
    ly_do = Column(String(200), nullable=False)
    ngay_tao = Column(DateTime, default=datetime.utcnow)

    nguoi_dung = relationship("NguoiDung")


class TraLoiAI(Base):
    """Bo nho cac cau tra loi cua tro giang, de khoi hoi lai mo hinh.

    Sinh vien cung mot lop thuong vuong dung nhung cho giong nhau, nen
    cau hoi trung lap rat nhieu. Luu lai cau tra loi dau tien thi nguoi
    thu hai duoc tra loi tuc thi, khong ton them luot goi API - vua
    nhanh hon vua do ganh han muc khi nhieu nguoi dung cung luc.
    """
    __tablename__ = "tra_loi_ai"

    id = Column(Integer, primary_key=True)
    khoa = Column(String(64), unique=True, index=True, nullable=False)
    cau_hoi_id = Column(Integer, ForeignKey("cau_hoi.id"))
    cau_hoi_goc = Column(Text, nullable=False)
    tra_loi = Column(Text, nullable=False)
    che_do = Column(String(20), default="gemini")
    so_lan_dung = Column(Integer, default=1)
    ngay_tao = Column(DateTime, default=datetime.utcnow)


class LuotDungAI(Base):
    """Ghi lai tung luot goi AI bang KHOA CHUNG cua he thong.

    Chi ghi khi nguoi dung xai khoa chung. Ai dung khoa rieng thi tieu
    han muc cua chinh ho nen khong can dem, va cung khong nen dem - do
    la viec rieng cua ho.
    """
    __tablename__ = "luot_dung_ai"

    id = Column(Integer, primary_key=True)
    nguoi_dung_id = Column(Integer, ForeignKey("nguoi_dung.id"),
                           nullable=False, index=True)
    ngay_gio = Column(DateTime, default=datetime.utcnow, index=True)


class LanDangNhap(Base):
    """Nhat ky tung lan dang nhap, dung va sai.

    Phuc vu hai viec: chan do mat khau (dem so lan sai gan day) va cho
    nguoi dung tu thay lich su dang nhap cua minh de phat hien nguoi la.
    Khong luu mat khau da thu - biet mat khau sai cung khong giup gi, ma
    nguoi dung thuong go nham mat khau cua dich vu khac vao day.
    """
    __tablename__ = "lan_dang_nhap"

    id = Column(Integer, primary_key=True)
    ten_dang_nhap = Column(String(50), index=True, nullable=False)
    nguoi_dung_id = Column(Integer, ForeignKey("nguoi_dung.id"))
    thanh_cong = Column(Boolean, default=False)
    dia_chi_ip = Column(String(60), default="")
    ngay_gio = Column(DateTime, default=datetime.utcnow, index=True)


class YeuCauDatLaiMatKhau(Base):
    """Don xin dat lai mat khau, do chinh nguoi quen mat khau gui len.

    He thong khong gui duoc thu dien tu (khong co may chu thu, va dua
    chuc nang gui thu vao thi phai giu bi mat tai khoan thu do), nen
    khong lam duoc lien ket "dat lai mat khau" gui qua email nhu cac
    trang lon. Thay vao do: nguoi quen mat khau gui don, quan tri vien
    doi chieu rồi dat lai mat khau va bao lai cho ho. Cham hon nhung
    that, va khong mo them mot duong vao he thong.
    """
    __tablename__ = "yeu_cau_dat_lai_mat_khau"

    id = Column(Integer, primary_key=True)
    ten_dang_nhap = Column(String(50), index=True, nullable=False)
    lien_he = Column(String(150), default="")
    loi_nhan = Column(String(400), default="")
    dia_chi_ip = Column(String(60), default="")
    da_xu_ly = Column(Boolean, default=False)
    nguoi_xu_ly = Column(String(50), default="")
    ngay_tao = Column(DateTime, default=datetime.utcnow, index=True)
    ngay_xu_ly = Column(DateTime)


class LichSuTroGiang(Base):
    """Lich su hoi dap voi tro giang, luu rieng cho tung nguoi hoc.

    Khac han bang tra_loi_ai: bang do la BO NHO DUNG CHUNG, danh theo noi
    dung cau hoi, cot de khoi goi lai mo hinh. Bang nay la NHAT KY RIENG
    cua tung nguoi - ai hoi gi, luc nao, nhan duoc gi - de mo lai trang
    van con, va de nguoi hoc doc lai cho minh tung duoc giang.

    Hai thu khong gop lam mot duoc: bo nho dung chung thi moi cau chi co
    mot ban ghi du muoi nguoi cung hoi, con nhat ky thi moi nguoi phai co
    dong rieng cua minh.

    Khong co duong nao cho nguoi khac doc nhat ky nay, ke ca quan tri:
    no la ghi chep hoc tap ca nhan, lo ra thi thanh ra cong khai chuyen
    ai dang yeu cho nao.
    """
    __tablename__ = "lich_su_tro_giang"

    id = Column(Integer, primary_key=True)
    nguoi_dung_id = Column(Integer, ForeignKey("nguoi_dung.id"),
                           index=True, nullable=False)
    cau_hoi_id = Column(Integer, ForeignKey("cau_hoi.id"))
    noi_dung_hoi = Column(Text, nullable=False)
    tra_loi = Column(Text, nullable=False)
    che_do = Column(String(20), default="gemini")
    ngay_gio = Column(DateTime, default=datetime.utcnow, index=True)
