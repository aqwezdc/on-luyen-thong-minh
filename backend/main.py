"""Hệ thống ôn luyện cho sinh viên tích hợp AI.

Đồ án thực tập - tốt nghiệp.
Chạy:  py -3.11 -m uvicorn main:app --reload   (từ thư mục backend)
"""
import csv
import io
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timedelta

from fastapi import (Depends, FastAPI, File, Header, HTTPException, Query, Request,
                     Response, UploadFile)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ai_service
import schemas
import trung_lap
from database import (
    LA_SQLITE, Base, SessionLocal, engine, get_db, nang_cap_cau_truc,
)
from models import (LanDangNhap, LuotDungAI, TraLoiAI, 
    AN_HAN_NOP_BAI, DIEM_DONG_GOP_DUOC_DUYET, DIEM_HOAN_THANH_BAI_THI,
    DIEM_THUONG_DIEM_CAO,
    BaiLam, BaoCaoCauHoi, CauHoi, ChiTietBaiLam, Chuong, DeThi, MonHoc,
    CauHoiDeThi, LichSuTroGiang, NguoiDung, NhatKyDiem, PhienDangNhap,
    YeuCauDatLaiMatKhau,
)
from security import (
    bam_mat_khau, che_khoa, co_the_luu_khoa, giai_ma_khoa, han_phien,
    kiem_tra_mat_khau, ma_hoa_khoa, nguoi_dung_hien_tai, tao_muoi,
    tao_token, yeu_cau_admin, yeu_cau_giang_vien,
)

Base.metadata.create_all(bind=engine)
nang_cap_cau_truc()

CHE_DO_THAT = os.environ.get("CHE_DO", "").strip().lower() == "that"

# Chan do mat khau: qua nhieu lan sai trong khoang thoi gian nay thi
# tam khoa. Dat o day de doi duoc qua bien moi truong khi can.
SO_LAN_SAI_TOI_DA = int(os.environ.get("SO_LAN_SAI_TOI_DA", "8"))
KHOA_DANG_NHAP_PHUT = int(os.environ.get("KHOA_DANG_NHAP_PHUT", "15"))


def tu_khoi_tao():
    """Tao tai khoan quan tri va nap hoc lieu khi CSDL con hoan toan rong.

    Vi sao can: goi mien phi cua Render khong cho mo Shell, nen khong co
    cach nao chay tay seed.py mot lan sau khi trien khai. Khong co buoc
    nay thi may chu chay dung nhung khong ai dang nhap duoc va khong co
    mot cau hoi nao - coi nhu khong dung duoc.

    Ba rang buoc de khong bao gio dam vao du lieu that:
      1. Chi chay khi bang nguoi dung RONG. Da co mot tai khoan la thoi
         ngay, nen khoi dong lai bao nhieu lan cung khong ghi de gi.
      2. Khong co ADMIN_MAT_KHAU tu 10 ky tu thi KHONG tao gi ca. Tha de
         nguoi trien khai thay loi con hon tu dat mot mat khau mac dinh
         tren mot trang web cong khai.
      3. Hong thi chi in canh bao, khong chan may chu khoi dong.
    """
    db = SessionLocal()
    try:
        if db.query(NguoiDung).first():
            return                      # da co du lieu, khong dong vao

        mat_khau = os.environ.get("ADMIN_MAT_KHAU", "").strip()
        ten = os.environ.get("ADMIN_TEN_DANG_NHAP", "admin").strip() or "admin"
        if len(mat_khau) < 10:
            print("\n" + "!" * 68)
            print("!  CSDL dang rong ma chua dat ADMIN_MAT_KHAU (toi thieu 10")
            print("!  ky tu), nen he thong KHONG tao tai khoan quan tri nao.")
            print("!  Dat bien do trong muc Environment roi trien khai lai.")
            print("!" * 68 + "\n")
            return

        muoi = tao_muoi()
        db.add(NguoiDung(ten_dang_nhap=ten, ho_ten="Quản trị hệ thống",
                         mat_khau_hash=bam_mat_khau(mat_khau, muoi),
                         muoi=muoi, vai_tro="admin", cho_kich_hoat=False))
        db.commit()
        print(f"[khoi tao] Da tao tai khoan quan tri: {ten}")
    except Exception as loi:
        db.rollback()
        print(f"[khoi tao] Khong tao duoc tai khoan quan tri: {loi}")
        return
    finally:
        db.close()

    # Nap hoc lieu tu noi_dung.json. Ham nap() tu bo qua nhung gi da co
    # nen goi lai nhieu lan khong sinh ban sao.
    try:
        import noi_dung
        noi_dung.nap()
    except Exception as loi:
        print(f"[khoi tao] Khong nap duoc noi_dung.json: {loi}")


tu_khoi_tao()


def canh_bao_mat_khau_mac_dinh():
    """Keu to neu he thong chay that ma van con tai khoan mat khau mac dinh.

    Mat khau cua du lieu mau nam cong khai trong ma nguon. Neu lo chay
    seed.py o che do phat trien roi dem len may chu that, ai doc ma nguon
    cung dang nhap duoc bang quyen quan tri. Kiem o day de loi do khong
    nam im cho den luc co nguoi khai thac.
    """
    if not CHE_DO_THAT:
        return
    from security import kiem_tra_mat_khau as _kt
    db = SessionLocal()
    try:
        dinh = []
        for ten, mk in (("admin", "admin123"), ("gv.nhuong", "gv123456"),
                        ("gv.huyen", "gv123456"), ("sv.hiep", "sv123456"),
                        ("sv.dat", "sv123456"), ("sv.hoang", "sv123456")):
            nd = db.query(NguoiDung).filter(
                NguoiDung.ten_dang_nhap == ten).first()
            if nd and _kt(mk, nd.muoi, nd.mat_khau_hash):
                dinh.append(ten)
        if dinh:
            print("=" * 68)
            print("  CANH BAO BAO MAT NGHIEM TRONG")
            print("  Cac tai khoan sau dang dung mat khau mac dinh cua du")
            print("  lieu mau, ma mat khau do nam cong khai trong ma nguon:")
            print("      " + ", ".join(dinh))
            print("  Hay doi mat khau ngay, hoac xoa va khoi tao lai bang")
            print("  CHE_DO=that truoc khi mo cho nguoi ngoai truy cap.")
            print("=" * 68)
    except Exception as loi:
        # Khong nuot loi am tham: mot loi o day nghia la canh bao bao mat
        # khong chay, ma do la dung luc can no nhat.
        print("!! KHONG KIEM TRA DUOC MAT KHAU MAC DINH:", repr(loi))
        print("!! Hay tu kiem tra lai cac tai khoan mau truoc khi mo cong.")
    finally:
        db.close()


canh_bao_mat_khau_mac_dinh()

app = FastAPI(
    title="Hệ thống ôn luyện cho sinh viên tích hợp AI",
    version="2.0",
)
# Khi frontend va backend nam o hai ten mien khac nhau (vi du giao dien
# tren Vercel, may chu tren Render) thi trinh duyet chi cho goi qua lai
# neu may chu cho phep ten mien do. Dat NGUON_CHO_PHEP trong .env, cach
# nhau bang dau phay:
#   NGUON_CHO_PHEP=https://on-thi.vercel.app,https://onthi.example.com
# De trong thi cho phep tat ca - tien khi chay thu tren may ca nhan,
# nhung khi chay that nen liet ke ro de bot be mat tan cong.
_nguon = os.environ.get("NGUON_CHO_PHEP", "").strip()
NGUON_CHO_PHEP = [x.strip() for x in _nguon.split(",") if x.strip()] or ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=NGUON_CHO_PHEP,
    allow_methods=["*"],
    allow_headers=["*"],
)

if CHE_DO_THAT and NGUON_CHO_PHEP == ["*"]:
    # Khong tu dung may chu: dang chay that ma sap thi he thong, chi de
    # sua mot bien moi truong, thi con te hon. Nhung phai keu that to.
    print("\n" + "!" * 68)
    print("!  CANH BAO: dang chay CHE_DO=that ma NGUON_CHO_PHEP de trong.")
    print("!  May chu dang nhan yeu cau tu BAT KY trang web nao.")
    print("!  Hay dat NGUON_CHO_PHEP = dia chi giao dien tren Vercel, vi du")
    print("!     NGUON_CHO_PHEP=https://on-thi.vercel.app")
    print("!" * 68 + "\n")


@app.middleware("http")
async def them_tieu_de_bao_mat(yeu_cau: Request, goi_tiep):
    """Mot vai tieu de HTTP giup trinh duyet tu bao ve nguoi dung.

    Khong thay the duoc viec kiem tra o phia may chu, nhung chan duoc
    mot so kieu tan cong pho bien ma khong ton gi.
    """
    tra_loi = await goi_tiep(yeu_cau)
    # Khong cho trang khac nhung minh vao the <iframe> - chan clickjacking.
    tra_loi.headers["X-Frame-Options"] = "DENY"
    # Khong doan lai kieu tep: tep tai len duoc phuc vu dung kieu da khai.
    tra_loi.headers["X-Content-Type-Options"] = "nosniff"
    # Khong gui dia chi trang hien tai sang ten mien khac.
    tra_loi.headers["Referrer-Policy"] = "same-origin"
    # Khong trang nao can may anh, micro hay vi tri cua nguoi dung.
    tra_loi.headers["Permissions-Policy"] = \
        "camera=(), microphone=(), geolocation=()"
    if CHE_DO_THAT:
        # Chi bat khi chay that: tren may ca nhan dung http nen bat vao
        # se lam trinh duyet tu chuyen sang https va khong vao duoc.
        tra_loi.headers["Strict-Transport-Security"] = \
            "max-age=31536000; includeSubDomains"
    return tra_loi

THU_MUC_GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC_WEB = os.path.join(THU_MUC_GOC, "frontend")


# ==================================================================
#                           TIỆN ÍCH
# ==================================================================
def lay_hoac_bao_loi(db: Session, lop, id_ban_ghi, ten: str):
    ban_ghi = db.get(lop, id_ban_ghi)
    if not ban_ghi:
        raise HTTPException(404, f"Không tìm thấy {ten}")
    return ban_ghi


def cong_diem(db: Session, nguoi_dung: NguoiDung, so_diem: int, ly_do: str):
    nguoi_dung.diem_thuong = (nguoi_dung.diem_thuong or 0) + so_diem
    db.add(NhatKyDiem(nguoi_dung_id=nguoi_dung.id, so_diem=so_diem, ly_do=ly_do))


def tom_tat_nguoi_dung(nd: NguoiDung):
    return {
        "id": nd.id,
        "ten_dang_nhap": nd.ten_dang_nhap,
        "ho_ten": nd.ho_ten,
        "email": nd.email or "",
        "vai_tro": nd.vai_tro,
        "diem_thuong": nd.diem_thuong or 0,
        "so_cau_dong_gop": nd.so_cau_dong_gop or 0,
        "ma_sinh_vien": nd.ma_sinh_vien or "",
        "lop": nd.lop or "",
        "nganh": nd.nganh or "",
        "so_dien_thoai": nd.so_dien_thoai or "",
        "don_vi": nd.don_vi or "",
    }


def tom_tat_cau_hoi(ch: CauHoi, kem_dap_an=True):
    data = {
        "id": ch.id,
        "chuong_id": ch.chuong_id,
        "ten_chuong": ch.chuong.ten_chuong if ch.chuong else "",
        # Giao dien chon cau cho de thi can biet cau thuoc mon nao de
        # loc, chu ten mon thi khong tra cuu nguoc duoc.
        "mon_hoc_id": ch.chuong.mon_hoc_id if ch.chuong else None,
        "ten_mon": ch.chuong.mon_hoc.ten_mon if ch.chuong else "",
        "noi_dung": ch.noi_dung,
        "dap_an_a": ch.dap_an_a,
        "dap_an_b": ch.dap_an_b,
        "dap_an_c": ch.dap_an_c,
        "dap_an_d": ch.dap_an_d,
        "do_kho": ch.do_kho,
        "nguon": ch.nguon,
        "giay_phep": ch.giay_phep,
        "sinh_boi_ai": bool(ch.sinh_boi_ai),
        "trang_thai": ch.trang_thai,
        "ly_do_tu_choi": ch.ly_do_tu_choi or "",
        "nguoi_dong_gop": ch.nguoi_dong_gop.ho_ten if ch.nguoi_dong_gop else "",
        "so_lan_bi_bao_cao": ch.so_lan_bi_bao_cao or 0,
        "so_lan_xuat_hien": ch.so_lan_xuat_hien or 0,
        "so_lan_tra_loi_dung": ch.so_lan_tra_loi_dung or 0,
        "ngay_tao": ch.ngay_tao.isoformat() if ch.ngay_tao else None,
    }
    if kem_dap_an:
        data["dap_an_dung"] = ch.dap_an_dung
        data["giai_thich"] = ch.giai_thich or ""
    return data


def cau_hoi_da_dung_chua(db: Session, cau_hoi_id: int) -> bool:
    """Câu hỏi đã xuất hiện trong bài làm nào chưa."""
    return db.query(ChiTietBaiLam).filter(
        ChiTietBaiLam.cau_hoi_id == cau_hoi_id
    ).first() is not None


# ==================================================================
#                          TÀI KHOẢN
# ==================================================================
def dia_chi_that(yeu_cau: Request) -> str:
    """Dia chi mang that cua nguoi dung, khong phai cua may trung gian.

    Chay that thi he thong nam sau mot may chu trung gian cua Render hay
    Vercel. Khi do request.client.host la dia chi cua CHINH may trung
    gian do, giong het nhau voi moi nguoi dung - lay no lam moc chan lam
    dung thi mot nguoi pham loi la ca truong bi chan. Dia chi that nam
    o tieu de X-Forwarded-For, phan tu dau tien.

    Luu y: tieu de nay nguoi gui tu dat duoc, nen no chi dang tin khi
    may chu that su dung sau mot may trung gian - dung truong hop cua
    minh. Dung no de DEM va CHAN LAM DUNG thi chap nhan duoc; tuyet doi
    khong dung no de phan quyen hay xac thuc.
    """
    chuyen_tiep = yeu_cau.headers.get("x-forwarded-for", "")
    if chuyen_tiep:
        dau = chuyen_tiep.split(",")[0].strip()
        if dau:
            return dau[:60]
    return (yeu_cau.client.host if yeu_cau.client else "")[:60]


# Chan tao tai khoan hang loat. Khong co han nay thi mot may chay kich
# ban tao duoc hang nghin tai khoan ao trong vai phut: moi tai khoan lai
# duoc 5 luot hoi AI mien phi moi gio, va bang xep hang, hang cho duyet,
# danh sach nguoi dung deu thanh rac. Dat theo GIO va theo NGAY: gio de
# chan dot tao nhanh, ngay de chan kieu tao ri rich ca buoi.
#
# Con so chon de khong vuong nguoi that: mot phong may hay mot mang wifi
# ca lop di ra cung mot dia chi, nen 8 tai khoan mot gio va 30 mot ngay
# van du cho mot buoi huong dan dang ky.
SO_TAI_KHOAN_MOI_IP_GIO = int(os.environ.get("SO_TAI_KHOAN_MOI_IP_GIO", "8"))
SO_TAI_KHOAN_MOI_IP_NGAY = int(os.environ.get("SO_TAI_KHOAN_MOI_IP_NGAY", "30"))


# Yeu cau den THANG tu chinh may chu thi khong tinh han. Chay that thi
# moi nguoi dung deu di qua may trung gian cua Render, nen khong ai cham
# toi duoc dia chi nay; no chi xuat hien khi chay thu tren may ca nhan
# va khi chay bo kiem thu. Khong mo them duong nao cho ke xau: tu ngoai
# Internet khong co cach nao lam yeu cau cua minh hien ra la 127.0.0.1.
DIA_CHI_NOI_BO = ("127.0.0.1", "::1", "localhost", "testclient")


def kiem_han_dang_ky(db: Session, ip: str):
    if not ip or ip in DIA_CHI_NOI_BO:
        return
    gio = db.query(func.count(NguoiDung.id)).filter(
        NguoiDung.ip_dang_ky == ip,
        NguoiDung.ngay_tao >= datetime.utcnow() - timedelta(hours=1)).scalar() or 0
    ngay = db.query(func.count(NguoiDung.id)).filter(
        NguoiDung.ip_dang_ky == ip,
        NguoiDung.ngay_tao >= datetime.utcnow() - timedelta(days=1)).scalar() or 0
    if gio >= SO_TAI_KHOAN_MOI_IP_GIO or ngay >= SO_TAI_KHOAN_MOI_IP_NGAY:
        raise HTTPException(
            429,
            "Máy của bạn vừa tạo khá nhiều tài khoản nên hệ thống tạm dừng "
            "để tránh bị lạm dụng. Hãy thử lại sau một giờ, hoặc liên hệ "
            "giảng viên nếu cả lớp cần đăng ký cùng lúc.")


@app.post("/api/dang-ky")
def dang_ky(du_lieu: schemas.DangKyIn, yeu_cau: Request,
            db: Session = Depends(get_db)):
    """Sinh viên dùng được ngay. Giảng viên phải chờ quản trị kích hoạt.

    Nếu ai cũng tự tạo được tài khoản giảng viên thì họ tự duyệt câu hỏi
    và xem được đáp án, phá vỡ toàn bộ quy trình kiểm duyệt.
    """
    ip = dia_chi_that(yeu_cau)
    kiem_han_dang_ky(db, ip)

    trung = db.query(NguoiDung).filter(
        NguoiDung.ten_dang_nhap == du_lieu.ten_dang_nhap
    ).first()
    if trung:
        raise HTTPException(400, "Tên đăng nhập đã tồn tại")

    cho_duyet = du_lieu.vai_tro == "giang_vien"
    muoi = tao_muoi()
    nd = NguoiDung(
        ten_dang_nhap=du_lieu.ten_dang_nhap,
        mat_khau_hash=bam_mat_khau(du_lieu.mat_khau, muoi),
        muoi=muoi,
        # Ho ten khong bat buoc o buoc dang ky. De trong thi tam lay ten
        # dang nhap lam ten hien thi, nguoi dung sua lai sau o muc Thong
        # tin ca nhan - van hon la bat ho dien ngay luc chua tin tuong gi
        # he thong.
        ho_ten=du_lieu.ho_ten.strip() or du_lieu.ten_dang_nhap,
        email=du_lieu.email.strip(),
        vai_tro=du_lieu.vai_tro,
        cho_kich_hoat=cho_duyet,
        don_vi=du_lieu.don_vi.strip(),
        so_dien_thoai=du_lieu.so_dien_thoai.strip(),
        ip_dang_ky=ip,
    )
    db.add(nd)
    db.commit()
    db.refresh(nd)
    return {
        "thong_bao": (
            "Đã gửi đơn xin quyền giảng viên. Quản trị viên sẽ đối chiếu "
            "đơn vị công tác và số điện thoại trước khi phê chuẩn."
            if cho_duyet else "Đăng ký thành công, mời bạn đăng nhập"
        ),
        "cho_kich_hoat": cho_duyet,
        "nguoi_dung": tom_tat_nguoi_dung(nd),
    }


#: Mot ten dang nhap chi gui duoc nhieu nhat bay nhieu don trong 24 gio.
GIOI_HAN_DON_QUEN_MAT_KHAU = 3


@app.post("/api/quen-mat-khau")
def quen_mat_khau(du_lieu: schemas.QuenMatKhauIn, yeu_cau: Request,
                  db: Session = Depends(get_db)):
    """Gui don xin dat lai mat khau cho quan tri vien.

    He thong khong gui thu dien tu nen khong lam lien ket dat lai mat
    khau qua email duoc. Don nay vao thang bang dieu khien cua quan tri,
    quan tri doi chieu rôi dat mat khau moi va bao lai cho nguoi gui.

    Cau tra loi KHONG noi tai khoan co ton tai hay khong. Neu noi, bat
    ky ai cung do duoc danh sach tai khoan that cua he thong chi bang
    cach thu lan luot cac ten.
    """
    ip = dia_chi_that(yeu_cau)
    tra_loi = {"thong_bao": (
        "Đã ghi nhận. Nếu tên đăng nhập này có thật, quản trị viên sẽ "
        "liên hệ lại theo thông tin bạn để lại.")}

    n = db.query(NguoiDung).filter(
        NguoiDung.ten_dang_nhap == du_lieu.ten_dang_nhap).first()
    if not n:
        return tra_loi

    gan_day = db.query(func.count(YeuCauDatLaiMatKhau.id)).filter(
        YeuCauDatLaiMatKhau.ten_dang_nhap == du_lieu.ten_dang_nhap,
        YeuCauDatLaiMatKhau.ngay_tao >= datetime.utcnow() - timedelta(hours=24),
    ).scalar() or 0
    if gan_day >= GIOI_HAN_DON_QUEN_MAT_KHAU:
        return tra_loi

    db.add(YeuCauDatLaiMatKhau(
        ten_dang_nhap=du_lieu.ten_dang_nhap,
        lien_he=du_lieu.lien_he.strip(),
        loi_nhan=du_lieu.loi_nhan.strip(),
        dia_chi_ip=ip,
    ))
    db.commit()
    return tra_loi


@app.post("/api/dang-nhap")
def dang_nhap(du_lieu: schemas.DangNhapIn, yeu_cau: Request,
              db: Session = Depends(get_db)):
    ten = du_lieu.ten_dang_nhap.strip().lower()
    ip = dia_chi_that(yeu_cau)

    # Chan do mat khau. Dem theo CA ten dang nhap LAN dia chi IP: dem
    # theo ten thi ke tan cong doi sang ten khac la thoat, dem theo IP
    # thi mot nguoi dung chung mang voi ke tan cong se bi va lay. Co ca
    # hai thi vua chan duoc do mat khau mot tai khoan, vua chan duoc do
    # tran lan nhieu tai khoan tu mot may.
    moc = datetime.utcnow() - timedelta(minutes=KHOA_DANG_NHAP_PHUT)
    q = db.query(LanDangNhap).filter(LanDangNhap.ngay_gio >= moc,
                                     LanDangNhap.thanh_cong.is_(False))
    sai_theo_ten = q.filter(LanDangNhap.ten_dang_nhap == ten).count()
    sai_theo_ip = q.filter(LanDangNhap.dia_chi_ip == ip).count() if ip else 0
    if sai_theo_ten >= SO_LAN_SAI_TOI_DA or sai_theo_ip >= SO_LAN_SAI_TOI_DA * 3:
        raise HTTPException(
            429,
            f"Đã nhập sai quá nhiều lần. Vui lòng thử lại sau "
            f"{KHOA_DANG_NHAP_PHUT} phút.")

    nd = db.query(NguoiDung).filter(NguoiDung.ten_dang_nhap == ten).first()

    def ghi_nhat_ky(thanh_cong):
        db.add(LanDangNhap(ten_dang_nhap=ten[:50],
                           nguoi_dung_id=nd.id if nd else None,
                           thanh_cong=thanh_cong, dia_chi_ip=ip[:60]))
        db.commit()

    if not nd or not kiem_tra_mat_khau(du_lieu.mat_khau, nd.muoi, nd.mat_khau_hash):
        ghi_nhat_ky(False)
        con = SO_LAN_SAI_TOI_DA - sai_theo_ten - 1
        them = f" Còn {con} lần thử." if 0 < con <= 3 else ""
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu." + them)
    if nd.khoa:
        raise HTTPException(403, "Tài khoản đã bị khóa")
    if nd.cho_kich_hoat:
        raise HTTPException(403, "Tài khoản đang chờ quản trị viên kích hoạt")

    # Dọn các phiên đã hết hạn của chính người này
    db.query(PhienDangNhap).filter(
        PhienDangNhap.nguoi_dung_id == nd.id,
        PhienDangNhap.ngay_het_han < datetime.utcnow(),
    ).delete(synchronize_session=False)

    token = tao_token()
    db.add(PhienDangNhap(
        token=token, nguoi_dung_id=nd.id, ngay_het_han=han_phien()
    ))
    ghi_nhat_ky(True)
    return {"token": token, "nguoi_dung": tom_tat_nguoi_dung(nd)}


@app.get("/api/toi/lich-su-dang-nhap")
def lich_su_dang_nhap(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                      db: Session = Depends(get_db)):
    """Cho nguoi dung tu xem ai da dang nhap vao tai khoan cua ho.

    Hien ca lan that bai: neu thay nhieu lan sai tu dia chi la, nguoi
    dung biet co ke dang do mat khau cua minh ma doi mat khau.
    """
    ds = (db.query(LanDangNhap)
          .filter(LanDangNhap.ten_dang_nhap == nd.ten_dang_nhap)
          .order_by(LanDangNhap.ngay_gio.desc()).limit(20).all())
    return [{"ngay_gio": l.ngay_gio, "thanh_cong": bool(l.thanh_cong),
             "dia_chi_ip": l.dia_chi_ip or ""} for l in ds]


@app.post("/api/dang-xuat")
def dang_xuat(authorization: str = Header(default=""),
              nd: NguoiDung = Depends(nguoi_dung_hien_tai),
              db: Session = Depends(get_db)):
    """Dong DUNG phien cua may dang dung, khong dong cac may khac.

    Truoc day ham nay xoa het moi phien cua tai khoan, nen dang nhap o
    may tinh va o dien thoai roi dang xuat mot ben la ben kia bi da ra
    luon - nguoi dung khong hieu vi sao minh bi dang xuat. Mat khau doi
    hay bi quan tri dat lai thi van thu hoi tat ca, vi luc do dung la
    phai duoi het moi phien.
    """
    token = authorization.replace("Bearer ", "").strip()
    q = db.query(PhienDangNhap).filter(PhienDangNhap.nguoi_dung_id == nd.id)
    if token:
        q = q.filter(PhienDangNhap.token == token)
    q.delete(synchronize_session=False)
    db.commit()
    return {"thong_bao": "Đã đăng xuất"}


@app.get("/api/toi")
def thong_tin_toi(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                  db: Session = Depends(get_db)):
    lich_su = db.query(NhatKyDiem).filter(
        NhatKyDiem.nguoi_dung_id == nd.id
    ).order_by(NhatKyDiem.id.desc()).limit(15).all()

    so_bai = db.query(func.count(BaiLam.id)).filter(
        BaiLam.sinh_vien_id == nd.id, BaiLam.da_nop.is_(True)
    ).scalar()
    diem_tb = db.query(func.avg(BaiLam.diem)).filter(
        BaiLam.sinh_vien_id == nd.id, BaiLam.da_nop.is_(True)
    ).scalar()

    data = tom_tat_nguoi_dung(nd)
    data["so_bai_da_lam"] = so_bai or 0
    data["diem_trung_binh"] = round(diem_tb, 2) if diem_tb else 0
    # Giang vien khong co diem thuong va khong lam bai, nen thay vao do
    # dem so cau ho da kiem duyet - do moi la viec cua ho.
    if nd.vai_tro != "sinh_vien":
        data["so_cau_da_duyet"] = db.query(func.count(CauHoi.id)).filter(
            CauHoi.nguoi_duyet_id == nd.id,
            CauHoi.trang_thai == "da_duyet").scalar() or 0
    data["ngay_tao"] = nd.ngay_tao.isoformat() if nd.ngay_tao else None
    data["lich_su_diem"] = [
        {"so_diem": n.so_diem, "ly_do": n.ly_do,
         "ngay": n.ngay_tao.isoformat() if n.ngay_tao else None}
        for n in lich_su
    ]
    return data


@app.put("/api/ho-so")
def cap_nhat_ho_so(du_lieu: schemas.CapNhatHoSoIn,
                   nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                   db: Session = Depends(get_db)):
    """Moi truong deu tuy chon: nguoi dung dien duoc den dau thi dien.

    Ho ten de trong thi quay ve hien ten dang nhap chu khong de ten rong,
    vi ten hien thi con dung o bang xep hang va o phan cau hoi dong gop.
    """
    nd.ho_ten = du_lieu.ho_ten or nd.ten_dang_nhap
    nd.email = du_lieu.email
    nd.so_dien_thoai = du_lieu.so_dien_thoai
    if nd.vai_tro == "sinh_vien":
        nd.ma_sinh_vien = du_lieu.ma_sinh_vien
        nd.lop = du_lieu.lop
        nd.nganh = du_lieu.nganh
    else:
        # Giang vien va quan tri khai don vi cong tac thay cho lop/nganh.
        nd.don_vi = du_lieu.don_vi
    db.commit()
    return {"thong_bao": "Đã lưu thông tin cá nhân",
            "nguoi_dung": tom_tat_nguoi_dung(nd)}


@app.post("/api/doi-mat-khau")
def doi_mat_khau(du_lieu: schemas.DoiMatKhauIn,
                 nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                 db: Session = Depends(get_db)):
    """Đổi mật khẩu xong thì mọi phiên cũ bị thu hồi, phải đăng nhập lại."""
    if not kiem_tra_mat_khau(du_lieu.mat_khau_cu, nd.muoi, nd.mat_khau_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng")
    if du_lieu.mat_khau_cu == du_lieu.mat_khau_moi:
        raise HTTPException(400, "Mật khẩu mới phải khác mật khẩu cũ")

    nd.muoi = tao_muoi()
    nd.mat_khau_hash = bam_mat_khau(du_lieu.mat_khau_moi, nd.muoi)
    db.query(PhienDangNhap).filter(
        PhienDangNhap.nguoi_dung_id == nd.id
    ).delete(synchronize_session=False)
    db.commit()
    return {"thong_bao": "Đã đổi mật khẩu, mời bạn đăng nhập lại"}


# ==================================================================
#                       MÔN HỌC VÀ CHƯƠNG
# ==================================================================
@app.get("/api/mon-hoc")
def danh_sach_mon(db: Session = Depends(get_db)):
    ket_qua = []
    for m in db.query(MonHoc).order_by(MonHoc.ma_mon).all():
        so_cau = db.query(func.count(CauHoi.id)).join(Chuong).filter(
            Chuong.mon_hoc_id == m.id, CauHoi.trang_thai == "da_duyet"
        ).scalar()
        ket_qua.append({
            "id": m.id, "ma_mon": m.ma_mon, "ten_mon": m.ten_mon,
            "mo_ta": m.mo_ta or "", "so_cau_da_duyet": so_cau,
            "so_chuong": len(m.chuong),
        })
    return ket_qua


@app.post("/api/mon-hoc")
def them_mon(du_lieu: schemas.MonHocIn,
             nd: NguoiDung = Depends(yeu_cau_giang_vien),
             db: Session = Depends(get_db)):
    if db.query(MonHoc).filter(MonHoc.ma_mon == du_lieu.ma_mon).first():
        raise HTTPException(400, "Mã môn đã tồn tại")
    m = MonHoc(**du_lieu.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "ten_mon": m.ten_mon, "thong_bao": "Đã thêm môn học"}


@app.put("/api/mon-hoc/{mon_hoc_id}")
def sua_mon(mon_hoc_id: int, du_lieu: schemas.MonHocIn,
            nd: NguoiDung = Depends(yeu_cau_giang_vien),
            db: Session = Depends(get_db)):
    m = lay_hoac_bao_loi(db, MonHoc, mon_hoc_id, "môn học")
    trung = db.query(MonHoc).filter(
        MonHoc.ma_mon == du_lieu.ma_mon, MonHoc.id != mon_hoc_id
    ).first()
    if trung:
        raise HTTPException(400, "Mã môn đã thuộc về môn học khác")
    m.ma_mon = du_lieu.ma_mon
    m.ten_mon = du_lieu.ten_mon
    m.mo_ta = du_lieu.mo_ta
    db.commit()
    return {"thong_bao": "Đã cập nhật môn học"}


# ==================================================================
#   XOA SACH MOT NHANH DU LIEU
#
#   Truoc day khong xoa duoc cau hoi da xuat hien trong bai thi, ma
#   cung khong xoa duoc chuong vi chuong con cau hoi - thanh ra mot
#   vong lap kin: du lieu thu nghiem lam ban he thong vinh vien.
#
#   Gio cho xoa, nhung bat go xac nhan va noi ro cai gi se mat. Diem so
#   da cham cua sinh vien KHONG doi, vi diem duoc luu san tren bai lam;
#   thu mat la dong chi tiet cua rieng cau do khi xem lai bai.
# ==================================================================
def xoa_sach_cau_hoi(db: Session, ma_cau: list) -> dict:
    """Xoa han cac cau hoi cung moi dong du lieu tro toi chung."""
    if not ma_cau:
        return {"cau_hoi": 0, "dong_bai_lam": 0}
    dem = (db.query(func.count(ChiTietBaiLam.id))
           .filter(ChiTietBaiLam.cau_hoi_id.in_(ma_cau)).scalar() or 0)
    for bang, cot in ((ChiTietBaiLam, ChiTietBaiLam.cau_hoi_id),
                      (CauHoiDeThi, CauHoiDeThi.cau_hoi_id),
                      (BaoCaoCauHoi, BaoCaoCauHoi.cau_hoi_id),
                      (LichSuTroGiang, LichSuTroGiang.cau_hoi_id),
                      (TraLoiAI, TraLoiAI.cau_hoi_id)):
        db.query(bang).filter(cot.in_(ma_cau)).delete(
            synchronize_session=False)
    db.query(CauHoi).filter(CauHoi.id.in_(ma_cau)).delete(
        synchronize_session=False)
    return {"cau_hoi": len(ma_cau), "dong_bai_lam": dem}


def xoa_sach_de_thi(db: Session, ma_de: list) -> dict:
    """Xoa han cac de thi cung toan bo bai lam cua chung."""
    if not ma_de:
        return {"de_thi": 0, "bai_lam": 0}
    ma_bai = [x[0] for x in db.query(BaiLam.id)
              .filter(BaiLam.de_thi_id.in_(ma_de)).all()]
    if ma_bai:
        db.query(ChiTietBaiLam).filter(
            ChiTietBaiLam.bai_lam_id.in_(ma_bai)).delete(
            synchronize_session=False)
        db.query(BaiLam).filter(BaiLam.id.in_(ma_bai)).delete(
            synchronize_session=False)
    db.query(CauHoiDeThi).filter(CauHoiDeThi.de_thi_id.in_(ma_de)).delete(
        synchronize_session=False)
    db.query(DeThi).filter(DeThi.id.in_(ma_de)).delete(
        synchronize_session=False)
    return {"de_thi": len(ma_de), "bai_lam": len(ma_bai)}


def can_xac_nhan(xac_nhan: bool, thiet_hai: str):
    """Chan lai mot lan neu thao tac se lam mat du lieu that."""
    if not xac_nhan:
        raise HTTPException(409, "CAN_XAC_NHAN|" + thiet_hai)


@app.delete("/api/mon-hoc/{mon_hoc_id}")
def xoa_mon(mon_hoc_id: int, xac_nhan: bool = False,
            nd: NguoiDung = Depends(yeu_cau_giang_vien),
            db: Session = Depends(get_db)):
    """Xoa mon hoc keo theo moi chuong, cau hoi va de thi thuoc mon do."""
    m = lay_hoac_bao_loi(db, MonHoc, mon_hoc_id, "môn học")
    ma_chuong = [x[0] for x in db.query(Chuong.id)
                 .filter(Chuong.mon_hoc_id == mon_hoc_id).all()]
    ma_cau = ([x[0] for x in db.query(CauHoi.id)
               .filter(CauHoi.chuong_id.in_(ma_chuong)).all()]
              if ma_chuong else [])
    dk = [DeThi.mon_hoc_id == mon_hoc_id]
    if ma_chuong:
        dk.append(DeThi.chuong_id.in_(ma_chuong))
    ma_de = [x[0] for x in db.query(DeThi.id).filter(or_(*dk)).all()]

    if ma_chuong or ma_cau or ma_de:
        phan = []
        if ma_chuong:
            phan.append(f"{len(ma_chuong)} chương")
        if ma_cau:
            phan.append(f"{len(ma_cau)} câu hỏi")
        if ma_de:
            so_bai = (db.query(func.count(BaiLam.id))
                      .filter(BaiLam.de_thi_id.in_(ma_de)).scalar() or 0)
            phan.append(f"{len(ma_de)} đề thi"
                        + (f" cùng {so_bai} lượt làm bài" if so_bai else ""))
        can_xac_nhan(
            xac_nhan,
            "Xóa môn học này sẽ xóa luôn " + ", ".join(phan)
            + ". Thao tác không hoàn tác được.")

    xoa_sach_de_thi(db, ma_de)
    xoa_sach_cau_hoi(db, ma_cau)
    if ma_chuong:
        db.query(Chuong).filter(Chuong.id.in_(ma_chuong)).delete(
            synchronize_session=False)
    db.delete(m)
    db.commit()
    return {"thong_bao": "Đã xóa môn học"}


@app.get("/api/chuong")
def danh_sach_chuong(mon_hoc_id: int = Query(...), db: Session = Depends(get_db)):
    ds = db.query(Chuong).filter(
        Chuong.mon_hoc_id == mon_hoc_id
    ).order_by(Chuong.thu_tu, Chuong.id).all()
    ket_qua = []
    for c in ds:
        so_duyet = db.query(func.count(CauHoi.id)).filter(
            CauHoi.chuong_id == c.id, CauHoi.trang_thai == "da_duyet"
        ).scalar()
        so_cho = db.query(func.count(CauHoi.id)).filter(
            CauHoi.chuong_id == c.id, CauHoi.trang_thai == "cho_duyet"
        ).scalar()
        ket_qua.append({
            "id": c.id, "ten_chuong": c.ten_chuong, "thu_tu": c.thu_tu,
            "so_cau_da_duyet": so_duyet, "so_cau_cho_duyet": so_cho,
        })
    return ket_qua


@app.post("/api/chuong")
def them_chuong(du_lieu: schemas.ChuongIn,
                nd: NguoiDung = Depends(yeu_cau_giang_vien),
                db: Session = Depends(get_db)):
    lay_hoac_bao_loi(db, MonHoc, du_lieu.mon_hoc_id, "môn học")
    c = Chuong(**du_lieu.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "ten_chuong": c.ten_chuong, "thong_bao": "Đã thêm chương"}


@app.put("/api/chuong/{chuong_id}")
def sua_chuong(chuong_id: int, du_lieu: schemas.ChuongSuaIn,
               nd: NguoiDung = Depends(yeu_cau_giang_vien),
               db: Session = Depends(get_db)):
    c = lay_hoac_bao_loi(db, Chuong, chuong_id, "chương")
    c.ten_chuong = du_lieu.ten_chuong
    c.thu_tu = du_lieu.thu_tu
    db.commit()
    return {"thong_bao": "Đã cập nhật chương"}


@app.delete("/api/chuong/{chuong_id}")
def xoa_chuong(chuong_id: int, xac_nhan: bool = False,
               nd: NguoiDung = Depends(yeu_cau_giang_vien),
               db: Session = Depends(get_db)):
    """Xoa chuong keo theo moi cau hoi va de thi thuoc chuong do.

    Truoc day phai xoa tay tung cau hoi truoc, ma cau da dung lai khong
    xoa duoc - thanh ra chuong khong bao gio xoa noi.
    """
    c = lay_hoac_bao_loi(db, Chuong, chuong_id, "chương")
    ma_cau = [x[0] for x in db.query(CauHoi.id)
              .filter(CauHoi.chuong_id == chuong_id).all()]
    ma_de = [x[0] for x in db.query(DeThi.id)
             .filter(DeThi.chuong_id == chuong_id).all()]
    if ma_cau or ma_de:
        phan = []
        if ma_cau:
            phan.append(f"{len(ma_cau)} câu hỏi")
        if ma_de:
            so_bai = (db.query(func.count(BaiLam.id))
                      .filter(BaiLam.de_thi_id.in_(ma_de)).scalar() or 0)
            phan.append(f"{len(ma_de)} đề thi"
                        + (f" cùng {so_bai} lượt làm bài" if so_bai else ""))
        can_xac_nhan(
            xac_nhan,
            f"Xóa chương này sẽ xóa luôn " + " và ".join(phan)
            + ". Thao tác không hoàn tác được.")
    k1 = xoa_sach_de_thi(db, ma_de)
    k2 = xoa_sach_cau_hoi(db, ma_cau)
    db.delete(c)
    db.commit()
    return {"thong_bao": f"Đã xóa chương, {k2['cau_hoi']} câu hỏi và "
                         f"{k1['de_thi']} đề thi"}


# ==================================================================
#                          CÂU HỎI
# ==================================================================
@app.get("/api/cau-hoi")
def danh_sach_cau_hoi(
    mon_hoc_id: int = None, chuong_id: int = None, trang_thai: str = None,
    tu_khoa: str = "", do_kho: str = None, chi_ai: bool = False,
    trang: int = Query(1, ge=1), moi_trang: int = Query(20, ge=5, le=100),
    nd: NguoiDung = Depends(nguoi_dung_hien_tai),
    db: Session = Depends(get_db),
):
    """Trả về có phân trang. Sinh viên chỉ thấy câu đã duyệt và câu mình gửi."""
    q = db.query(CauHoi).join(Chuong)
    if mon_hoc_id:
        q = q.filter(Chuong.mon_hoc_id == mon_hoc_id)
    if chuong_id:
        q = q.filter(CauHoi.chuong_id == chuong_id)
    if trang_thai:
        q = q.filter(CauHoi.trang_thai == trang_thai)
    if do_kho:
        q = q.filter(CauHoi.do_kho == do_kho)
    if chi_ai:
        q = q.filter(CauHoi.sinh_boi_ai.is_(True))
    if tu_khoa.strip():
        mau = f"%{tu_khoa.strip()}%"
        q = q.filter(or_(
            CauHoi.noi_dung.like(mau), CauHoi.nguon.like(mau),
            CauHoi.dap_an_a.like(mau), CauHoi.dap_an_b.like(mau),
            CauHoi.dap_an_c.like(mau), CauHoi.dap_an_d.like(mau),
        ))

    if nd.vai_tro == "sinh_vien":
        q = q.filter(or_(
            CauHoi.trang_thai == "da_duyet",
            CauHoi.nguoi_dong_gop_id == nd.id,
        ))

    tong = q.count()
    ds = (q.order_by(CauHoi.id.desc())
           .offset((trang - 1) * moi_trang).limit(moi_trang).all())
    kem = nd.vai_tro in ("giang_vien", "admin")
    return {
        "tong": tong,
        "trang": trang,
        "moi_trang": moi_trang,
        "so_trang": max(1, -(-tong // moi_trang)),
        "danh_sach": [tom_tat_cau_hoi(c, kem_dap_an=kem) for c in ds],
    }


# Tran so cau duoc phep cho duyet cung luc, tinh theo muc tin nhiem.
# Khong dat mot con so co dinh cho moi nguoi: gioi han theo tai khoan la
# vo nghia khi tai khoan mien phi va tao trong nam giay. Thay vao do,
# QUYEN dong gop phai KIEM duoc - tai khoan vua lap khong mang theo
# quyen gi, nen lap bao nhieu tai khoan ao cung khong gui them duoc cau
# nao neu khong chiu lam bai thi that.
SO_CHO_DUYET_KHOI_DAU = 1
SO_CHO_DUYET_TOI_DA = 10
SO_LAN_TU_CHOI_THI_KHOA = 3
SO_BAO_CAO_SAI_THI_KHOA = 3


def so_cau_da_duyet_cua(db: Session, nd: NguoiDung) -> int:
    """Dem thang trong CSDL thay vi giu mot cot rieng.

    Giu them mot cot la giu them mot thu co the lech: giang vien xoa hay
    tu choi lai mot cau thi cot do sai ngay, ma sai theo huong NOI LONG
    - dung thu de tinh quyen thi khong duoc phep sai kieu do.
    """
    return (db.query(func.count(CauHoi.id))
            .filter(CauHoi.nguoi_dong_gop_id == nd.id,
                    CauHoi.trang_thai == "da_duyet").scalar() or 0)


def suat_dong_gop(db: Session, nd: NguoiDung) -> int:
    """Duoc phep co bao nhieu cau dang cho duyet cung mot luc.

    Moi cau tung duoc duyet mo them mot suat. Nguoi dong gop that se
    rong cua dan, con tai khoan lap ra de spam mai mai chi co mot suat.
    """
    return min(SO_CHO_DUYET_TOI_DA,
               SO_CHO_DUYET_KHOI_DAU + so_cau_da_duyet_cua(db, nd))


def kiem_quyen_dong_gop(db: Session, nd: NguoiDung):
    """Ba cua ai cung phai di qua truoc khi gui duoc mot cau hoi.

    Giang vien va quan tri khong vuong cua nao - ho la nguoi kiem duyet.
    """
    if nd.vai_tro in ("giang_vien", "admin"):
        return

    if nd.khoa_dong_gop:
        raise HTTPException(
            403,
            "Quyền đóng góp câu hỏi của bạn đang tạm khóa do nhiều câu gửi "
            "lên không đạt. Hãy liên hệ giảng viên để được mở lại.")

    # Cua 1: phai la nguoi THAT SU co hoc. Mot tai khoan lap ra de spam
    # se phai ngoi lam het mot bai thi cho MOI tai khoan - dat gap nhieu
    # lan viec bam dang ky.
    da_thi = (db.query(BaiLam.id)
              .filter(BaiLam.sinh_vien_id == nd.id,
                      BaiLam.da_nop.is_(True)).first())
    if not da_thi:
        raise HTTPException(
            403,
            "Hãy làm và nộp ít nhất một bài thi trước khi gửi câu hỏi đóng "
            "góp. Có làm bài thì mới biết câu hỏi trong hệ thống đang ra "
            "theo kiểu nào.")

    # Cua 2: so cau duoc treo cho duyet lon dan theo so cau da duoc duyet.
    dang_cho = (db.query(func.count(CauHoi.id))
                .filter(CauHoi.nguoi_dong_gop_id == nd.id,
                        CauHoi.trang_thai == "cho_duyet").scalar() or 0)
    suat = suat_dong_gop(db, nd)
    if dang_cho >= suat:
        raise HTTPException(
            429,
            f"Bạn đang có {dang_cho} câu chờ giảng viên duyệt, đã hết suất "
            f"({suat} câu). Hãy đợi các câu này được xử lý — mỗi câu được "
            "duyệt sẽ mở thêm một suất cho bạn.")


def kho_so_sanh(db: Session, chuong_id: int, bo_qua: int = None):
    """Cac cau dang co trong CUNG MOT MON, de doi chieu trung lap.

    So trong pham vi mon chu khong rieng chuong: nguoi dong gop rat hay
    chon nham chuong, va mot cau trung van la trung du no nam o chuong
    nao. Cung khong so ca ngan hang, vi cau cua mon khac thi gan nhu
    chac chan khong trung, ma so het thi cham.
    """
    c = db.query(Chuong).filter(Chuong.id == chuong_id).first()
    if not c:
        return []
    q = (db.query(CauHoi.id, CauHoi.noi_dung)
         .join(Chuong, Chuong.id == CauHoi.chuong_id)
         .filter(Chuong.mon_hoc_id == c.mon_hoc_id,
                 CauHoi.trang_thai.in_(("da_duyet", "cho_duyet"))))
    if bo_qua:
        q = q.filter(CauHoi.id != bo_qua)
    return q.all()


def soat_trung_lap(db: Session, noi_dung: str, chuong_id: int,
                   bo_qua: int = None):
    """Tra ve (ma_cau_trung_het, ma_cau_nghi_trung, do_giong_phan_tram)."""
    khoa = trung_lap.ma_bam(noi_dung)
    c = db.query(Chuong).filter(Chuong.id == chuong_id).first()
    trung = None
    if c:
        trung = (db.query(CauHoi)
                 .join(Chuong, Chuong.id == CauHoi.chuong_id)
                 .filter(Chuong.mon_hoc_id == c.mon_hoc_id,
                         CauHoi.khoa_trung == khoa,
                         CauHoi.trang_thai.in_(("da_duyet", "cho_duyet")),
                         CauHoi.id != (bo_qua or -1))
                 .first())
    if trung:
        return trung, None, 100

    ma, diem = trung_lap.tim_cau_giong(
        noi_dung, kho_so_sanh(db, chuong_id, bo_qua))
    if ma and diem >= trung_lap.NGUONG_NGHI:
        return None, ma, round(diem * 100)
    return None, None, 0


def dap_lai_trung(cu: CauHoi) -> str:
    """Loi bao khi cau gui len trung voi mot cau da co.

    Neu cau cu dang cho duyet thi KHONG he lo noi dung cua no: do la bai
    nguoi khac gui len, chua ai duyet, khong co ly do gi cho nguoi la
    doc duoc.
    """
    if cu.trang_thai == "cho_duyet":
        return ("Đã có người gửi một câu hỏi y hệt và câu đó đang chờ "
                "giảng viên duyệt, nên câu của bạn không được ghi lại. "
                "Hãy thử đóng góp một câu khác.")
    return (f"Câu hỏi này đã có trong ngân hàng (mã #{cu.id}), nên không "
            "được ghi lại. Bạn xem lại ở mục Ngân hàng câu hỏi nhé.")


@app.post("/api/cau-hoi")
def dong_gop_cau_hoi(du_lieu: schemas.CauHoiIn,
                     nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                     db: Session = Depends(get_db)):
    """Giang vien soan thi vao thang ngan hang; sinh vien thi qua hang cho.

    Bat giang vien tu bam duyet cau cua chinh minh la mot thu tuc thua:
    ho chinh la nguoi co tham quyen duyet, va he thong van ghi lai ho la
    nguoi duyet nen van truy duoc trach nhiem.
    """
    try:
        du_lieu.kiem_tra_bon_dap_an()
    except ValueError as loi:
        raise HTTPException(400, str(loi))
    lay_hoac_bao_loi(db, Chuong, du_lieu.chuong_id, "chương")
    kiem_quyen_dong_gop(db, nd)

    # Loc trung lap TRUOC khi ghi. Cau trung het thi huy luon, khong de
    # no vao hang cho lam ton thi gio cua giang vien; cau gan giong thi
    # van nhan nhung danh dau de giang vien doi chieu.
    trung, nghi, giong = soat_trung_lap(db, du_lieu.noi_dung,
                                        du_lieu.chuong_id)
    if trung:
        raise HTTPException(409, dap_lai_trung(trung))

    tu_duyet = nd.vai_tro in ("giang_vien", "admin")
    ch = CauHoi(
        **du_lieu.model_dump(exclude={"sinh_boi_ai"}),
        sinh_boi_ai=False,
        nguoi_dong_gop_id=nd.id,
        trang_thai="da_duyet" if tu_duyet else "cho_duyet",
        khoa_trung=trung_lap.ma_bam(du_lieu.noi_dung),
        nghi_trung_id=nghi,
        do_giong=giong if nghi else 0,
    )
    if tu_duyet:
        ch.nguoi_duyet_id = nd.id
        ch.ngay_duyet = datetime.utcnow()
    db.add(ch)
    nd.so_cau_dong_gop = (nd.so_cau_dong_gop or 0) + 1
    db.commit()
    db.refresh(ch)
    return {"id": ch.id, "trang_thai": ch.trang_thai,
            "thong_bao": ("Đã thêm câu hỏi vào ngân hàng"
                          if tu_duyet
                          else "Đã gửi câu hỏi, chờ giảng viên kiểm duyệt")}


@app.put("/api/cau-hoi/{cau_hoi_id}")
def sua_cau_hoi(cau_hoi_id: int, du_lieu: schemas.CauHoiIn,
                nd: NguoiDung = Depends(yeu_cau_giang_vien),
                db: Session = Depends(get_db)):
    """Giảng viên sửa trực tiếp thay vì bắt người gửi làm lại từ đầu.

    Câu đã duyệt mà bị sửa nội dung thì quay lại hàng chờ, để thay đổi
    cũng phải qua kiểm duyệt như mọi câu hỏi khác.
    """
    try:
        du_lieu.kiem_tra_bon_dap_an()
    except ValueError as loi:
        raise HTTPException(400, str(loi))
    ch = lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")
    lay_hoac_bao_loi(db, Chuong, du_lieu.chuong_id, "chương")

    doi_noi_dung = (
        ch.noi_dung != du_lieu.noi_dung
        or ch.dap_an_dung != du_lieu.dap_an_dung
        or ch.dap_an_a != du_lieu.dap_an_a or ch.dap_an_b != du_lieu.dap_an_b
        or ch.dap_an_c != du_lieu.dap_an_c or ch.dap_an_d != du_lieu.dap_an_d
    )
    for truong, gia_tri in du_lieu.model_dump(exclude={"sinh_boi_ai"}).items():
        setattr(ch, truong, gia_tri)

    if doi_noi_dung and ch.trang_thai == "da_duyet":
        ch.trang_thai = "cho_duyet"
        ch.nguoi_duyet_id = None
        ch.ngay_duyet = None
    db.commit()
    return {
        "thong_bao": "Đã cập nhật câu hỏi",
        "trang_thai": ch.trang_thai,
        "quay_lai_hang_cho": doi_noi_dung and ch.trang_thai == "cho_duyet",
    }


@app.delete("/api/cau-hoi/{cau_hoi_id}")
def xoa_cau_hoi(cau_hoi_id: int, xac_nhan: bool = False,
                nd: NguoiDung = Depends(yeu_cau_giang_vien),
                db: Session = Depends(get_db)):
    """Xoa han mot cau hoi, ke ca cau da tung xuat hien trong bai thi.

    Cau da dung thi hoi lai mot lan truoc khi xoa. Diem so da cham cua
    sinh vien khong doi - diem duoc luu san tren bai lam; thu mat chi la
    dong chi tiet cua rieng cau nay khi xem lai bai.

    Neu chi muon cau hoi bien khoi cac de thi moi ma van giu nguyen bai
    cu thi dung chuc nang Tu choi, khong can xoa.
    """
    lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")
    dem = (db.query(func.count(ChiTietBaiLam.id))
           .filter(ChiTietBaiLam.cau_hoi_id == cau_hoi_id).scalar() or 0)
    if dem:
        can_xac_nhan(
            xac_nhan,
            f"Câu hỏi này đã xuất hiện trong {dem} lượt làm bài. Xóa hẳn "
            "thì các lượt đó mất dòng chi tiết của riêng câu này khi xem "
            "lại, điểm đã chấm vẫn giữ nguyên. Nếu chỉ muốn câu không còn "
            "vào đề mới thì dùng Từ chối thay vì xóa.")
    kq = xoa_sach_cau_hoi(db, [cau_hoi_id])
    db.commit()
    return {"thong_bao": "Đã xóa câu hỏi"
                         + (f" và {kq['dong_bai_lam']} dòng trong các bài "
                            "làm cũ" if kq["dong_bai_lam"] else "")}


def gianh_quyen_xu_ly(db: Session, ch: CauHoi, trang_thai_cu: str = None):
    """Chan hai giang vien xu ly de len nhau cung mot cau.

    Vai nguoi duyet song song thi rat de hai nguoi mo cung mot cau trong
    hang cho. Truoc day nguoi bam sau am tham ghi de len quyet dinh cua
    nguoi bam truoc - duyet mot cau vua bi tu choi, hoac nguoc lai, ma
    khong ai hay biet.

    Cach kiem: giao dien gui kem TRANG THAI NO DANG NHIN THAY. Neu trang
    thai that da khac di thi co nguoi vua xu ly xong, va thao tac nay bi
    tu choi. Khong chan cung theo kieu "chi duoc xu ly cau dang cho
    duyet", vi giang vien van can duyet lai mot cau da duyet de dong cac
    bao cao ve no - do la thao tac hop le, khong phai tranh chap.
    """
    if not trang_thai_cu or trang_thai_cu == ch.trang_thai:
        return
    ai = (ch.nguoi_duyet.ho_ten or ch.nguoi_duyet.ten_dang_nhap) \
        if ch.nguoi_duyet else "người khác"
    viec = {"da_duyet": "duyệt", "tu_choi": "từ chối"}.get(
        ch.trang_thai, "xử lý")
    raise HTTPException(
        409,
        f"Câu hỏi này vừa được {ai} {viec} rồi, bạn không ghi đè lên được. "
        "Hàng chờ sẽ tự làm mới để bạn thấy đúng tình hình hiện tại.")


@app.get("/api/cau-hoi/cho-duyet")
def hang_cho_duyet(nd: NguoiDung = Depends(yeu_cau_giang_vien),
                   db: Session = Depends(get_db)):
    ds = (db.query(CauHoi).filter(CauHoi.trang_thai == "cho_duyet")
          .order_by(CauHoi.do_giong.desc(),
                    CauHoi.so_lan_bi_bao_cao.desc(), CauHoi.id).all())
    # Lay mot luot noi dung cac cau bi nghi trung, thay vi mot truy van
    # cho moi cau trong hang cho.
    ma_nghi = [c.nghi_trung_id for c in ds if c.nghi_trung_id]
    doi_chieu = {}
    if ma_nghi:
        for x in db.query(CauHoi).filter(CauHoi.id.in_(ma_nghi)).all():
            doi_chieu[x.id] = {"id": x.id, "noi_dung": x.noi_dung,
                               "trang_thai": x.trang_thai}
    kq = []
    for c in ds:
        d = tom_tat_cau_hoi(c)
        if c.nghi_trung_id and c.nghi_trung_id in doi_chieu:
            d["nghi_trung"] = doi_chieu[c.nghi_trung_id]
            d["do_giong"] = c.do_giong or 0
        kq.append(d)
    return kq


@app.post("/api/cau-hoi/{cau_hoi_id}/duyet")
def duyet_cau_hoi(cau_hoi_id: int, trang_thai_cu: str = None,
                  nd: NguoiDung = Depends(yeu_cau_giang_vien),
                  db: Session = Depends(get_db)):
    ch = lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")
    gianh_quyen_xu_ly(db, ch, trang_thai_cu)
    ch.trang_thai = "da_duyet"
    ch.ly_do_tu_choi = ""
    ch.nguoi_duyet_id = nd.id
    ch.ngay_duyet = datetime.utcnow()
    ch.so_lan_bi_bao_cao = 0
    db.query(BaoCaoCauHoi).filter(
        BaoCaoCauHoi.cau_hoi_id == cau_hoi_id
    ).update({"da_xu_ly": True}, synchronize_session=False)

    # Diem thuong la chuyen cua SINH VIEN. Giang vien soan cau hoi la
    # viec cua ho, va bang xep hang cung chi liet ke sinh vien - cong
    # diem cho giang vien thi diem do khong hien o dau ca, chi lam ho
    # mo trang ca nhan ra va thay mot con so 0 kho hieu.
    #
    # Chi cong mot lan cho moi cau (da_cong_diem), va khong cong cho
    # nguoi tu duyet cau cua chinh minh.
    cong_cho = None
    if (not ch.da_cong_diem and ch.nguoi_dong_gop
            and ch.nguoi_dong_gop_id != nd.id
            and ch.nguoi_dong_gop.vai_tro == "sinh_vien"):
        cong_diem(db, ch.nguoi_dong_gop, DIEM_DONG_GOP_DUOC_DUYET,
                  f"Câu hỏi #{ch.id} được duyệt")
        ch.da_cong_diem = True
        cong_cho = ch.nguoi_dong_gop.ho_ten or ch.nguoi_dong_gop.ten_dang_nhap
    db.commit()
    return {
        # Noi ro cong cho AI. Cau "cong 10 diem cho nguoi dong gop" lam
        # chinh nguoi vua bam Duyet tuong minh duoc cong, roi mo trang
        # ca nhan ra khong thay gi va nghi he thong hong.
        "thong_bao": "Đã duyệt câu hỏi" + (
            f". Cộng {DIEM_DONG_GOP_DUOC_DUYET} điểm thưởng cho {cong_cho}."
            if cong_cho else "."),
        "trang_thai": ch.trang_thai,
    }


@app.post("/api/cau-hoi/{cau_hoi_id}/tu-choi")
def tu_choi_cau_hoi(cau_hoi_id: int, du_lieu: schemas.DuyetIn,
                    trang_thai_cu: str = None,
                    nd: NguoiDung = Depends(yeu_cau_giang_vien),
                    db: Session = Depends(get_db)):
    ch = lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")
    gianh_quyen_xu_ly(db, ch, trang_thai_cu)
    ch.trang_thai = "tu_choi"
    ch.ly_do_tu_choi = (du_lieu.ly_do or "").strip() or "Không đạt yêu cầu"
    ch.nguoi_duyet_id = nd.id
    ch.ngay_duyet = datetime.utcnow()
    db.query(BaoCaoCauHoi).filter(
        BaoCaoCauHoi.cau_hoi_id == cau_hoi_id
    ).update({"da_xu_ly": True}, synchronize_session=False)

    # Dem so lan bi tu choi cua nguoi gui. Nguoi gui nghiem tuc thi thinh
    # thoang bi tu choi mot cau la binh thuong, nen chi khoa khi CHUA co
    # cau nao duoc duyet - tuc la ca qua trinh dong gop chi toan cau hong.
    them = ""
    nguoi = ch.nguoi_dong_gop
    if nguoi and nguoi.vai_tro == "sinh_vien":
        nguoi.so_cau_bi_tu_choi = (nguoi.so_cau_bi_tu_choi or 0) + 1
        if (nguoi.so_cau_bi_tu_choi >= SO_LAN_TU_CHOI_THI_KHOA
                and so_cau_da_duyet_cua(db, nguoi) == 0
                and not nguoi.khoa_dong_gop):
            nguoi.khoa_dong_gop = True
            them = (f" Tài khoản {nguoi.ten_dang_nhap} đã bị khóa quyền "
                    "đóng góp vì gửi lên nhiều câu không đạt mà chưa có "
                    "câu nào được duyệt.")
    db.commit()
    return {"thong_bao": "Đã từ chối câu hỏi." + them}


@app.post("/api/cau-hoi/{cau_hoi_id}/hoi-ai-trung")
def hoi_ai_trung(cau_hoi_id: int,
                 nd: NguoiDung = Depends(yeu_cau_giang_vien),
                 db: Session = Depends(get_db)):
    """Nho mo hinh phan xu mot cap cau nghi trung.

    Chi chay khi giang vien chu dong bam, va chi voi cap ma thuat toan
    da danh dau san - nen toan he thong chi ton mot luot goi cho dung
    nhung truong hop con phan van that. Mo hinh chi dua y kien, nguoi
    bam nut van la nguoi quyet dinh.
    """
    ch = lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")
    if not ch.nghi_trung_id:
        raise HTTPException(400, "Câu này không bị đánh dấu nghi trùng")
    cu = db.query(CauHoi).filter(CauHoi.id == ch.nghi_trung_id).first()
    if not cu:
        raise HTTPException(404, "Câu đối chiếu không còn trong hệ thống")

    khoa_rieng = khoa_ai_cua(nd)
    kiem_han_muc(db, nd, khoa_rieng)
    try:
        kq = ai_service.so_hai_cau_trung(ch.noi_dung, cu.noi_dung, khoa_rieng)
    except ValueError as loi:
        raise HTTPException(400, str(loi))
    except RuntimeError as loi:
        raise HTTPException(502, str(loi))
    ghi_luot_dung(db, nd, khoa_rieng)
    return {"ket_luan": kq["ket_luan"], "ly_do": kq["ly_do"],
            "do_giong": ch.do_giong or 0, "cau_doi_chieu_id": cu.id}


@app.post("/api/cau-hoi/{cau_hoi_id}/bao-cao")
def bao_cao_cau_hoi(cau_hoi_id: int, du_lieu: schemas.BaoCaoIn,
                    nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                    db: Session = Depends(get_db)):
    """Báo cáo một câu hỏi sai cho giảng viên xem lại.

    Hai rang buoc, ca hai deu de chong lam dung:

    1. PHAI TUNG LAM CAU DO trong mot bai da nop. Truoc day bat ky tai
       khoan nao cung goi duoc diem cuoi nay cho MOI ma cau hoi, khong
       can thi, khong can nhin thay cau hoi bao gio. Ke xau chi can tao
       vai tai khoan roi chay mot vong lap qua het cac ma la bao cao
       duoc ca ngan hang.
    2. Moi nguoi bao cao mot cau dung mot lan, va phai neu ly do.

    Bao cao KHONG con tu dong go cau hoi khoi de thi nua. Truoc day du
    ba nguoi bao cao la cau tu quay ve hang cho - nghia la ba tai khoan
    ao du suc rut het ngan hang cau hoi ra khoi he thong. Gio bao cao
    chi la mot don gui toi giang vien; chi giang vien moi quyet dinh go
    hay giu, va do la cach duy nhat dung voi luan diem cua ca he thong:
    con nguoi kiem duyet, khong phai so dem.
    """
    ch = lay_hoac_bao_loi(db, CauHoi, cau_hoi_id, "câu hỏi")

    # Giang vien va quan tri sua truc tiep duoc nen khong can bao cao;
    # ho cung khong phai lam bai nen khong qua duoc kiem tra duoi day.
    if nd.vai_tro == "sinh_vien":
        if nd.khoa_bao_cao:
            raise HTTPException(
                403,
                "Quyền báo cáo của bạn đang tạm khóa do nhiều lần báo cáo "
                "không đúng. Hãy liên hệ giảng viên để được mở lại.")
        da_lam = (db.query(ChiTietBaiLam.id)
                  .join(BaiLam, BaiLam.id == ChiTietBaiLam.bai_lam_id)
                  .filter(ChiTietBaiLam.cau_hoi_id == cau_hoi_id,
                          BaiLam.sinh_vien_id == nd.id,
                          BaiLam.da_nop.is_(True))
                  .first())
        if not da_lam:
            raise HTTPException(
                403, "Bạn chỉ báo cáo được câu hỏi đã gặp trong một bài thi "
                     "mình đã nộp.")

    da_bao = db.query(BaoCaoCauHoi).filter(
        BaoCaoCauHoi.cau_hoi_id == cau_hoi_id,
        BaoCaoCauHoi.nguoi_bao_cao_id == nd.id,
    ).first()
    if da_bao:
        raise HTTPException(400, "Bạn đã báo cáo câu hỏi này rồi")

    db.add(BaoCaoCauHoi(
        cau_hoi_id=cau_hoi_id, nguoi_bao_cao_id=nd.id,
        ly_do=du_lieu.ly_do.strip(),
    ))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Bạn đã báo cáo câu hỏi này rồi")

    so_nguoi = db.query(func.count(func.distinct(
        BaoCaoCauHoi.nguoi_bao_cao_id
    ))).filter(
        BaoCaoCauHoi.cau_hoi_id == cau_hoi_id,
        BaoCaoCauHoi.da_xu_ly.is_(False),
    ).scalar()
    ch.so_lan_bi_bao_cao = so_nguoi
    db.commit()
    return {
        "thong_bao": "Đã gửi báo cáo tới giảng viên. Câu hỏi vẫn dùng bình "
                     "thường cho tới khi giảng viên xem xét.",
        "so_lan_bi_bao_cao": so_nguoi,
        "quay_lai_hang_cho": False,
    }


@app.delete("/api/nguoi-dung/{nguoi_dung_id}")
def xoa_nguoi_dung(nguoi_dung_id: int, xac_nhan: bool = False,
                   nd: NguoiDung = Depends(yeu_cau_admin),
                   db: Session = Depends(get_db)):
    """Xoa han mot tai khoan cung moi dau vet ca nhan cua no.

    Khoa tai khoan chi chan dang nhap, nguoi do van con tren bang xep
    hang va trong moi thong ke - khong du de don cac tai khoan thu
    nghiem. Cho nen can them duong xoa han nay.

    Hai thu KHONG bi xoa theo, co chu dich:

      - Cau hoi DA DUYET ma nguoi do dong gop: day la hoc lieu that, co
        the da co sinh vien khac lam roi. He thong giu lai cau hoi va
        chi xoa ten nguoi dong gop. Muon bo han thi xoa tung cau rieng.
      - De thi ho da tao: giu lai de, chi xoa ten nguoi tao, vi xoa de
        la xoa luon bai lam cua nhung nguoi khac.

    Nhung cau ho gui ma CHUA duoc duyet hoac DA bi tu choi thi xoa het:
    do la ban nhap cua rieng ho, giu lai chi lam ban hang cho.
    """
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")

    # Hai cua chan, de khong tu khoa minh ra ngoai he thong.
    if n.id == nd.id:
        raise HTTPException(
            400, "Không xóa được tài khoản bạn đang đăng nhập. Hãy nhờ "
                 "một quản trị viên khác xóa giúp.")
    if n.vai_tro == "admin":
        con_lai = (db.query(func.count(NguoiDung.id))
                   .filter(NguoiDung.vai_tro == "admin",
                           NguoiDung.id != n.id).scalar() or 0)
        if con_lai == 0:
            raise HTTPException(
                400, "Đây là tài khoản quản trị duy nhất còn lại. Xóa nó "
                     "thì không ai vào được trang quản trị nữa.")

    ma_bai = [x[0] for x in db.query(BaiLam.id)
              .filter(BaiLam.sinh_vien_id == n.id).all()]
    ma_nhap = [x[0] for x in db.query(CauHoi.id)
               .filter(CauHoi.nguoi_dong_gop_id == n.id,
                       CauHoi.trang_thai != "da_duyet").all()]
    so_duyet = (db.query(func.count(CauHoi.id))
                .filter(CauHoi.nguoi_dong_gop_id == n.id,
                        CauHoi.trang_thai == "da_duyet").scalar() or 0)
    so_de = (db.query(func.count(DeThi.id))
             .filter(DeThi.nguoi_tao_id == n.id).scalar() or 0)

    phan = []
    if ma_bai:
        phan.append(f"{len(ma_bai)} lượt làm bài cùng toàn bộ điểm")
    if ma_nhap:
        phan.append(f"{len(ma_nhap)} câu hỏi chưa được duyệt")
    phan.append("mọi báo cáo, lịch sử trò chuyện và nhật ký điểm")
    thiet_hai = (f"Xóa hẳn tài khoản {n.ten_dang_nhap} sẽ xóa luôn "
                 + ", ".join(phan) + ". Tài khoản cũng biến mất khỏi bảng "
                 "xếp hạng và mọi thống kê.")
    if so_duyet or so_de:
        giu = []
        if so_duyet:
            giu.append(f"{so_duyet} câu hỏi đã duyệt")
        if so_de:
            giu.append(f"{so_de} đề thi")
        thiet_hai += (" Riêng " + " và ".join(giu) + " vẫn được giữ lại "
                      "trong hệ thống, chỉ xóa tên người tạo.")
    thiet_hai += " Thao tác không hoàn tác được."
    can_xac_nhan(xac_nhan, thiet_hai)

    # 1. Du lieu ca nhan: xoa sach
    if ma_bai:
        db.query(ChiTietBaiLam).filter(
            ChiTietBaiLam.bai_lam_id.in_(ma_bai)).delete(
            synchronize_session=False)
        db.query(BaiLam).filter(BaiLam.id.in_(ma_bai)).delete(
            synchronize_session=False)
    for bang, cot in ((BaoCaoCauHoi, BaoCaoCauHoi.nguoi_bao_cao_id),
                      (NhatKyDiem, NhatKyDiem.nguoi_dung_id),
                      (LichSuTroGiang, LichSuTroGiang.nguoi_dung_id),
                      (LuotDungAI, LuotDungAI.nguoi_dung_id),
                      (PhienDangNhap, PhienDangNhap.nguoi_dung_id),
                      (LanDangNhap, LanDangNhap.nguoi_dung_id)):
        db.query(bang).filter(cot == n.id).delete(synchronize_session=False)
    db.query(YeuCauDatLaiMatKhau).filter(
        YeuCauDatLaiMatKhau.ten_dang_nhap == n.ten_dang_nhap).delete(
        synchronize_session=False)

    # 2. Ban nhap cua rieng ho: xoa
    xoa_sach_cau_hoi(db, ma_nhap)

    # 3. Hoc lieu chung: giu, chi xoa ten
    for cot in (CauHoi.nguoi_dong_gop_id, CauHoi.nguoi_duyet_id):
        db.query(CauHoi).filter(cot == n.id).update(
            {cot: None}, synchronize_session=False)
    db.query(DeThi).filter(DeThi.nguoi_tao_id == n.id).update(
        {DeThi.nguoi_tao_id: None}, synchronize_session=False)

    ten = n.ten_dang_nhap
    db.delete(n)
    db.commit()
    print(f"[quan tri] {nd.ten_dang_nhap} da xoa tai khoan {ten}")
    return {"thong_bao": f"Đã xóa tài khoản {ten} cùng "
                         f"{len(ma_bai)} lượt làm bài và "
                         f"{len(ma_nhap)} câu hỏi chưa duyệt"}


@app.post("/api/nguoi-dung/{nguoi_dung_id}/mo-khoa-dong-gop")
def mo_khoa_dong_gop(nguoi_dung_id: int,
                     nd: NguoiDung = Depends(yeu_cau_giang_vien),
                     db: Session = Depends(get_db)):
    """Mo lai quyen dong gop va bao cao cho mot nguoi hoc.

    Khoa tu dong chi la cai phanh, khong phai ban an. Nguoi that su muon
    dong gop ma lo gui vai cau hong van phai co duong quay lai, va duong
    do di qua giang vien chu khong qua mot bo dem.
    """
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    if n.vai_tro != "sinh_vien":
        raise HTTPException(400, "Chỉ áp dụng cho tài khoản sinh viên")
    n.khoa_dong_gop = False
    n.khoa_bao_cao = False
    n.so_cau_bi_tu_choi = 0
    n.so_bao_cao_bi_bo_qua = 0
    db.commit()
    return {"thong_bao": f"Đã mở lại quyền đóng góp và báo cáo cho "
                         f"{n.ho_ten or n.ten_dang_nhap}"}


@app.get("/api/bao-cao")
def danh_sach_bao_cao(chua_xu_ly: bool = True,
                      nd: NguoiDung = Depends(yeu_cau_giang_vien),
                      db: Session = Depends(get_db)):
    q = db.query(BaoCaoCauHoi)
    if chua_xu_ly:
        q = q.filter(BaoCaoCauHoi.da_xu_ly.is_(False))
    ds = q.order_by(BaoCaoCauHoi.id.desc()).limit(200).all()
    return [{
        "id": b.id,
        "cau_hoi_id": b.cau_hoi_id,
        "noi_dung_cau_hoi": b.cau_hoi.noi_dung if b.cau_hoi else "",
        "trang_thai_cau_hoi": b.cau_hoi.trang_thai if b.cau_hoi else "",
        "ten_chuong": b.cau_hoi.chuong.ten_chuong if b.cau_hoi else "",
        "ly_do": b.ly_do,
        "nguoi_bao_cao": b.nguoi_bao_cao.ho_ten if b.nguoi_bao_cao else "",
        "da_xu_ly": bool(b.da_xu_ly),
        "ngay_tao": b.ngay_tao.isoformat() if b.ngay_tao else None,
    } for b in ds]


@app.post("/api/bao-cao/{bao_cao_id}/bo-qua")
def bo_qua_bao_cao(bao_cao_id: int,
                   nd: NguoiDung = Depends(yeu_cau_giang_vien),
                   db: Session = Depends(get_db)):
    b = lay_hoac_bao_loi(db, BaoCaoCauHoi, bao_cao_id, "báo cáo")
    b.da_xu_ly = True
    if b.cau_hoi:
        con_lai = db.query(func.count(func.distinct(
            BaoCaoCauHoi.nguoi_bao_cao_id
        ))).filter(
            BaoCaoCauHoi.cau_hoi_id == b.cau_hoi_id,
            BaoCaoCauHoi.da_xu_ly.is_(False),
        ).scalar()
        b.cau_hoi.so_lan_bi_bao_cao = con_lai

    # Bo qua nghia la bao cao khong dung. Vai lan thi khong sao, nhung
    # bao cao bua lien tuc la mot kieu pha hoai khac: no bat giang vien
    # doc lai nhung cau khong co van de gi.
    them = ""
    nguoi = b.nguoi_bao_cao
    if nguoi and nguoi.vai_tro == "sinh_vien":
        nguoi.so_bao_cao_bi_bo_qua = (nguoi.so_bao_cao_bi_bo_qua or 0) + 1
        if (nguoi.so_bao_cao_bi_bo_qua >= SO_BAO_CAO_SAI_THI_KHOA
                and not nguoi.khoa_bao_cao):
            nguoi.khoa_bao_cao = True
            them = (f" Tài khoản {nguoi.ten_dang_nhap} đã bị khóa quyền "
                    "báo cáo vì nhiều lần báo cáo không đúng.")
    db.commit()
    return {"thong_bao": "Đã bỏ qua báo cáo này." + them}


# ==================================================================
#                             AI
# ==================================================================
@app.get("/api/ai/trang-thai")
def trang_thai_ai():
    che_do = ai_service.che_do_hien_tai()
    mo_ta = {
        "gemini": "Đang dùng Google Gemini API",
        "groq": "Đang dùng Groq API",
        "ngoai_tuyen": "Chưa cấu hình API key, đang dùng chế độ ngoại tuyến",
    }
    return {"che_do": che_do, "mo_ta": mo_ta[che_do]}


#   HAI TANG GIOI HAN CHO KHOA CHUNG
#
#   Tang 1 - moi nguoi moi gio: du de dung thu va thay AI huu ich, khong
#   du de hoc lau dai bang khoa chua. Ai can dung nhieu thi them khoa
#   rieng.
#
#   Tang 2 - toan he thong moi ngay: tang 1 mot minh thi vo hieu, vi ke
#   xau chi can dang ky nhieu tai khoan la co nhieu suat. Tran chung nay
#   moi la thu bao ve han muc cua chu he thong: du co bao nhieu tai
#   khoan ao di nua, tong so luot goi bang khoa chung trong mot ngay van
#   khong vuot qua con so nay.
#
#   Nguoi CO khoa rieng khong bi tinh vao ca hai tang: ho tieu han muc
#   cua chinh ho.
GIOI_HAN_LUOT_MOI_GIO = int(os.environ.get("GIOI_HAN_LUOT_MOI_GIO", "5"))
GIOI_HAN_CHUNG_MOI_NGAY = int(
    os.environ.get("GIOI_HAN_CHUNG_MOI_NGAY", "200"))


def khoa_ai_cua(nd: NguoiDung) -> str:
    """Khoa Gemini rieng cua nguoi dung, hoac chuoi rong neu chua dat."""
    return giai_ma_khoa(nd.khoa_ai_ma_hoa or "") or ""


def kiem_han_muc(db: Session, nd: NguoiDung, khoa_rieng: str,
                 so_luot: int = 1):
    """Chan bot nguoi dung khoa chung khi ho goi qua day trong mot gio.

    Khong dem va khong chan nguoi dung khoa rieng: ho tra bang han muc
    cua chinh minh, he thong khong co ly do gi de han che ho.
    """
    if khoa_rieng:
        return

    # Tang 2 truoc: tran chung cua ca he thong trong mot ngay.
    moc_ngay = datetime.utcnow() - timedelta(days=1)
    chung = db.query(LuotDungAI).filter(LuotDungAI.ngay_gio >= moc_ngay).count()
    if chung + so_luot > GIOI_HAN_CHUNG_MOI_NGAY:
        raise HTTPException(
            429,
            "Khóa AI chung của hệ thống đã dùng hết lượt trong hôm nay. "
            "Vào Thông tin cá nhân để thêm khóa Gemini của riêng bạn — khóa lấy "
            "miễn phí và bạn sẽ dùng được ngay, không phải chờ.")

    # Tang 1: han muc rieng cua tung nguoi trong mot gio.
    moc_gio = datetime.utcnow() - timedelta(hours=1)
    da_dung = (db.query(LuotDungAI)
               .filter(LuotDungAI.nguoi_dung_id == nd.id,
                       LuotDungAI.ngay_gio >= moc_gio).count())
    # so_luot > 1 khi hoi nhieu cau mot luot. Phai con du cho CA nhom
    # chu khong phai con mot cho la cho di: neu khong, ai cung gop ba
    # cau vao luot cuoi cung de lay gap ba phan con lai.
    if da_dung + so_luot > GIOI_HAN_LUOT_MOI_GIO:
        con = max(0, GIOI_HAN_LUOT_MOI_GIO - da_dung)
        if so_luot > 1 and con:
            raise HTTPException(
                429,
                f"Bạn đang hỏi {so_luot} câu một lúc, mỗi câu tính một lượt, "
                f"mà trong giờ này bạn chỉ còn {con} lượt. Hãy hỏi ít câu hơn, "
                "đợi sang giờ sau, hoặc vào Thông tin cá nhân để thêm khóa "
                "Gemini của riêng bạn.")
        raise HTTPException(
            429,
            f"Bạn đã dùng hết {GIOI_HAN_LUOT_MOI_GIO} lượt hỏi AI miễn phí "
            "trong một giờ. Hãy đợi sang giờ sau, hoặc vào Thông tin cá nhân để "
            "thêm khóa Gemini của riêng bạn — khóa lấy miễn phí trong khoảng "
            "một phút và sau đó bạn không còn bị giới hạn nữa.")


def ghi_luot_dung(db: Session, nd: NguoiDung, khoa_rieng: str,
                  so_luot: int = 1):
    """Ghi so luot da tieu. Hoi ba cau mot luot thi tinh ba luot.

    Vi sao khong tinh mot: cai ton kem la so cau phai giang, khong phai
    so lan bam nut. Tinh mot thi chi can gop cau lai la lach duoc han
    muc, va han muc chung cua ca truong can di ma khong ai hieu vi sao.
    """
    if khoa_rieng:
        return
    for _ in range(max(1, so_luot)):
        db.add(LuotDungAI(nguoi_dung_id=nd.id))
    db.commit()


@app.put("/api/toi/khoa-ai")
def dat_khoa_ai(du_lieu: schemas.KhoaAIIn,
                nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                db: Session = Depends(get_db)):
    """Nguoi dung tu dat khoa Gemini cua rieng minh.

    Khoa duoc ma hoa truoc khi luu va khong bao gio duoc tra nguoc ve
    trinh duyet - chi tra ve dang rut gon de chu nhan tu nhan ra.
    """
    if not co_the_luu_khoa():
        raise HTTPException(
            503, "Máy chủ chưa đặt biến KHOA_MA_HOA trong tệp .env nên chưa "
                 "thể cất giữ khóa một cách an toàn. Hệ thống từ chối lưu "
                 "thay vì lưu khóa của bạn ở dạng không mã hóa.")
    khoa = du_lieu.khoa.strip()
    try:
        nd.khoa_ai_ma_hoa = ma_hoa_khoa(khoa)
    except ValueError as loi:
        raise HTTPException(503, str(loi))
    nd.khoa_ai_mat_na = che_khoa(khoa)
    db.commit()
    return {"thong_bao": "Đã lưu khóa riêng của bạn. Từ giờ các lượt hỏi AI "
                         "sẽ dùng khóa này và không bị giới hạn số lượt.",
            "mat_na": nd.khoa_ai_mat_na, "co_khoa_rieng": True}


@app.delete("/api/toi/khoa-ai")
def xoa_khoa_ai(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                db: Session = Depends(get_db)):
    nd.khoa_ai_ma_hoa = ""
    nd.khoa_ai_mat_na = ""
    db.commit()
    return {"thong_bao": "Đã xóa khóa riêng. Bạn quay lại dùng khóa chung "
                         f"của hệ thống, tối đa {GIOI_HAN_LUOT_MOI_GIO} lượt "
                         "hỏi AI mỗi giờ.",
            "co_khoa_rieng": False}


@app.get("/api/toi/han-muc-ai")
def han_muc_ai(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
               db: Session = Depends(get_db)):
    """Cho nguoi dung thay ho con bao nhieu luot va dang dung khoa nao."""
    khoa_rieng = khoa_ai_cua(nd)
    moc_gio = datetime.utcnow() - timedelta(hours=1)
    moc_ngay = datetime.utcnow() - timedelta(days=1)
    da_dung = (db.query(LuotDungAI)
               .filter(LuotDungAI.nguoi_dung_id == nd.id,
                       LuotDungAI.ngay_gio >= moc_gio).count())
    chung = db.query(LuotDungAI).filter(LuotDungAI.ngay_gio >= moc_ngay).count()
    return {
        "co_khoa_rieng": bool(khoa_rieng),
        "mat_na": nd.khoa_ai_mat_na or "",
        "may_chu_cat_giu_duoc": co_the_luu_khoa(),
        "gioi_han_moi_gio": None if khoa_rieng else GIOI_HAN_LUOT_MOI_GIO,
        "da_dung_trong_gio": 0 if khoa_rieng else da_dung,
        "con_lai": None if khoa_rieng
                   else max(0, GIOI_HAN_LUOT_MOI_GIO - da_dung),
        "chung_con_lai": None if khoa_rieng
                         else max(0, GIOI_HAN_CHUNG_MOI_NGAY - chung),
        "chung_moi_ngay": None if khoa_rieng else GIOI_HAN_CHUNG_MOI_NGAY,
    }


def khoa_bo_nho(cau_hoi_id, noi_dung: str, ngu_canh: str = "") -> str:
    """Khoa tra cuu bo nho cau tra loi.

    Chuan hoa truoc khi bam: bo khoang trang thua va khong phan biet hoa
    thuong, de "Giai thich giup minh" va "giai thich giup minh " duoc coi
    la mot. Khong co gang chuan hoa sau hon the, vi doan sai hai cau khac
    nhau la mot thi nguoi hoc nhan ve cau tra loi lac de.

    cau_hoi_id nhan mot ma hoac mot danh sach ma. Danh sach duoc sap xep
    truoc khi bam, de "12, 25" va "25, 12" ra cung mot khoa - cung mot
    cau hoi thi khong co ly do goi mo hinh hai lan.

    ngu_canh PHAI nam trong khoa. Bo nho nay dung CHUNG cho ca truong:
    neu cau tra loi duoc soan dua tren vai luot hoi truoc cua mot nguoi
    ma khoa lai khong ghi dieu do, thi nguoi thu hai hoi dung cau ay se
    nhan ve cau tra loi soan cho hoan canh cua nguoi thu nhat - vua sai
    vua la ro ri chuyen hoc cua nguoi khac.
    """
    if isinstance(cau_hoi_id, (list, tuple, set)):
        phan_ma = ",".join(str(m) for m in sorted(cau_hoi_id)) or "0"
    else:
        phan_ma = str(cau_hoi_id or 0)
    goc = f"{phan_ma}|{' '.join(noi_dung.lower().split())}"
    if ngu_canh:
        goc += "|" + hashlib.sha256(ngu_canh.encode()).hexdigest()
    return hashlib.sha256(goc.encode()).hexdigest()


def doc_bo_nho(db: Session, khoa: str):
    ban_ghi = db.query(TraLoiAI).filter(TraLoiAI.khoa == khoa).first()
    if not ban_ghi:
        return None
    ban_ghi.so_lan_dung = (ban_ghi.so_lan_dung or 1) + 1
    db.commit()
    return ban_ghi.tra_loi


DAU_HIEU_HONG_MA = ("Ã", "á»", "áº", "â€", "Ä‘", "Æ°")


def hong_ma(chu: str) -> bool:
    """Doan xem chuoi co phai la chu UTF-8 bi doc nham ISO-8859-1 khong.

    Chu tieng Viet that khong bao gio chua nhung cum nay, con chu hong ma
    thi gan nhu chac chan co it nhat mot cum.
    """
    return any(d in chu for d in DAU_HIEU_HONG_MA)


def sua_hong_ma(chu: str) -> str:
    """Dung lai chu da bi doc nham. Khong sua duoc thi tra ve nguyen xi.

    Phep bien doi nay khong mat mat: byte UTF-8 bi doc thanh ISO-8859-1
    thi ma hoa nguoc lai bang ISO-8859-1 se ra dung byte goc.
    """
    if not chu or not hong_ma(chu):
        return chu
    try:
        sua = chu.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return chu
    return chu if hong_ma(sua) else sua


def don_bo_nho_hong_ma():
    """Sua cac cau tra loi da tro vao bo nho tu truoc khi vA loi ma ky tu.

    Truoc ban va nay, chu tu Google bi doc nham roi duoc CAT VAO bo nho,
    nen sua phan doc thoi van chua du: nguoi hoc hoi lai dung cau cu se
    van nhan ve chuoi rac tu bo nho, mai mai, va khong ton luot nao nen
    cung khong co gi thuc day no duoc sinh lai.
    """
    db = SessionLocal()
    try:
        sua_duoc = bo_di = 0
        for ban_ghi in db.query(TraLoiAI).all():
            if not hong_ma(ban_ghi.tra_loi or ""):
                continue
            lanh = sua_hong_ma(ban_ghi.tra_loi)
            if lanh != ban_ghi.tra_loi:
                ban_ghi.tra_loi = lanh
                sua_duoc += 1
            else:
                db.delete(ban_ghi)      # khong cuu duoc thi hoi lai mo hinh
                bo_di += 1

        # Nhat ky rieng cua tung nguoi hoc cung bi hong ma tu cung mot
        # nguyen nhan, va day moi la cho nguoi ta NHIN THAY lau nhat: bo
        # nho dung chung con co ngay bi hoi lai, con dong nhat ky thi nam
        # do mai. Khac bo nho o cho khong duoc phep xoa - do la ghi chep
        # hoc tap cua ho - nen cuu duoc thi sua, khong cuu duoc thi de
        # nguyen con hon lam mat.
        sua_nk = 0
        for dong in db.query(LichSuTroGiang).all():
            for cot in ("tra_loi", "noi_dung_hoi"):
                cu = getattr(dong, cot) or ""
                if not hong_ma(cu):
                    continue
                lanh = sua_hong_ma(cu)
                if lanh != cu:
                    setattr(dong, cot, lanh)
                    sua_nk += 1

        if sua_duoc or bo_di or sua_nk:
            db.commit()
            print(f"[bo nho AI] sua {sua_duoc} cau tra loi bi hong ma, "
                  f"bo {bo_di} cau khong cuu duoc, "
                  f"sua {sua_nk} dong nhat ky tro giang.")
    finally:
        db.close()


def bu_khoa_trung():
    """Tinh khoa chong trung cho cac cau da co tu truoc.

    Cot nay moi them nen cau cu deu dang rong - khong bu thi phep bat
    trung chi hoat dong voi cau gui sau nay, con ca ngan hang cu thi
    van gui trung thoai mai.
    """
    db = SessionLocal()
    try:
        ds = (db.query(CauHoi)
              .filter(or_(CauHoi.khoa_trung.is_(None),
                          CauHoi.khoa_trung == "")).all())
        if not ds:
            return
        for c in ds:
            c.khoa_trung = trung_lap.ma_bam(c.noi_dung)
        db.commit()
        print(f"[chong trung] da tinh khoa cho {len(ds)} cau hoi cu.")
    except Exception as loi:
        db.rollback()
        print(f"[chong trung] khong tinh duoc khoa: {loi}")
    finally:
        db.close()


bu_khoa_trung()
don_bo_nho_hong_ma()


# Giu lai bao nhieu luot hoi dap gan nhat cho moi nguoi. Khong de khong
# gioi han: mot nguoi hoi ca nam thi bang nay phinh mai, con nguoi hoc
# thi khong bao gio keo nguoc len den cau hoi tu thang truoc.
SO_LICH_SU_GIU_LAI = 100
SO_LICH_SU_TRA_VE = 30


def ghi_lich_su_tro_giang(db: Session, nguoi_dung_id: int, cau_hoi_id,
                          noi_dung_hoi: str, tra_loi: str, che_do: str):
    """Ghi mot luot hoi dap vao nhat ky rieng cua nguoi hoc.

    Khong bao gio de viec ghi nhat ky lam hong cau tra loi: nguoi hoc da
    nhan duoc chu roi, mot su co khi ghi so khong duoc phep bien thanh
    thong bao loi tren man hinh ho.
    """
    tra_loi = (tra_loi or "").strip()
    if not tra_loi:
        return
    try:
        db.add(LichSuTroGiang(
            nguoi_dung_id=nguoi_dung_id, cau_hoi_id=cau_hoi_id,
            noi_dung_hoi=(noi_dung_hoi or "").strip()[:2000],
            tra_loi=sua_hong_ma(tra_loi)[:20000], che_do=che_do))
        db.commit()

        # Cat bot phan qua cu. Lay moc la dong thu SO_LICH_SU_GIU_LAI tinh
        # tu moi nhat, roi xoa tat ca nhung gi cu hon moc do.
        moc = (db.query(LichSuTroGiang.id)
               .filter(LichSuTroGiang.nguoi_dung_id == nguoi_dung_id)
               .order_by(LichSuTroGiang.id.desc())
               .offset(SO_LICH_SU_GIU_LAI).first())
        if moc:
            (db.query(LichSuTroGiang)
             .filter(LichSuTroGiang.nguoi_dung_id == nguoi_dung_id,
                     LichSuTroGiang.id <= moc[0])
             .delete(synchronize_session=False))
            db.commit()
    except Exception as loi:
        db.rollback()
        print(f"[lich su tro giang] khong ghi duoc: {loi}")


@app.get("/api/ai/tro-giang/lich-su")
def lich_su_tro_giang(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                      db: Session = Depends(get_db)):
    """Nhat ky hoi dap cua CHINH nguoi dang dang nhap, cu truoc moi sau.

    Khong nhan tham so id nguoi dung: nhat ky nay chi mo cho chu cua no,
    nen khong co cho nao de ai do doi so sang xem nhat ky nguoi khac.
    """
    dong = (db.query(LichSuTroGiang)
            .filter(LichSuTroGiang.nguoi_dung_id == nd.id)
            .order_by(LichSuTroGiang.id.desc())
            .limit(SO_LICH_SU_TRA_VE).all())
    return {"so_dong": len(dong), "lich_su": [
        {"id": d.id, "cau_hoi_id": d.cau_hoi_id,
         "noi_dung_hoi": d.noi_dung_hoi,
         "tra_loi": sua_hong_ma(d.tra_loi or ""),
         "che_do": d.che_do,
         "ngay_gio": d.ngay_gio.isoformat() if d.ngay_gio else None}
        for d in reversed(dong)]}


@app.delete("/api/ai/tro-giang/lich-su")
def xoa_lich_su_tro_giang(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                          db: Session = Depends(get_db)):
    """Nguoi hoc tu xoa nhat ky cua minh. Chi xoa duoc cua chinh minh."""
    so = (db.query(LichSuTroGiang)
          .filter(LichSuTroGiang.nguoi_dung_id == nd.id)
          .delete(synchronize_session=False))
    db.commit()
    return {"thong_bao": f"Đã xoá {so} lượt hỏi trong lịch sử trò chuyện.",
            "so_da_xoa": so}


def ghi_bo_nho(db: Session, khoa: str, cau_hoi_id, noi_dung: str,
               tra_loi: str, che_do: str):
    """Chi nho cau tra loi that cua mo hinh.

    Khong nho ban du phong hay ban ngoai tuyen: do la loi tam thoi, nho
    lai thi nguoi hoc se mac ket voi cau tra loi kem ngay ca khi mo hinh
    da hoat dong tro lai.
    """
    if che_do not in ("gemini", "groq") or not tra_loi.strip():
        return
    # Khong bao gio cat chu hong ma vao bo nho. Mot lan cat nham la moi
    # nguoi hoi cau do deu nhan rac, va vi doc tu bo nho khong ton luot
    # nen khong co gi lam no sinh lai.
    if hong_ma(tra_loi):
        print("[bo nho AI] tu choi cat mot cau tra loi bi hong ma.")
        return
    if db.query(TraLoiAI).filter(TraLoiAI.khoa == khoa).first():
        return
    db.add(TraLoiAI(khoa=khoa, cau_hoi_id=cau_hoi_id, cau_hoi_goc=noi_dung,
                    tra_loi=tra_loi, che_do=che_do))
    db.commit()


def tu_lieu_cho_tro_giang(db: Session, nd: NguoiDung, cau_hoi_id):
    """Gom tu lieu duoc phep dua cho mo hinh, kem kiem tra rang buoc.

    Tach rieng de hai duong - tra loi mot lan va hien chu dan - dung
    chung dung mot bo quy tac. Neu moi duong tu kiem tra lay thi som muon
    cung lech nhau, va cho lech do chinh la lo hong.
    """
    # Khong con duong nao vao day ma khong co ma cau hoi (schema da
    # chan), nhung giu lai lop kiem nay de neu sau co ai goi ham tu cho
    # khac thi van khong lot.
    if not cau_hoi_id:
        raise HTTPException(
            400, "Trợ giảng chỉ giảng lại các câu hỏi ôn tập trong hệ thống. "
                 "Hãy nhập mã câu hỏi bạn muốn hỏi.")
    ch = db.get(CauHoi, cau_hoi_id)
    if not ch or ch.trang_thai != "da_duyet":
        raise HTTPException(404, "Không tìm thấy câu hỏi đã duyệt với mã này")

    if nd.vai_tro == "sinh_vien":
        dang_thi = (db.query(ChiTietBaiLam)
                    .join(BaiLam, BaiLam.id == ChiTietBaiLam.bai_lam_id)
                    .filter(BaiLam.sinh_vien_id == nd.id,
                            BaiLam.da_nop.is_(False),
                            ChiTietBaiLam.cau_hoi_id == ch.id)
                    .first())
        if dang_thi:
            raise HTTPException(
                403, "Câu hỏi này đang nằm trong bài thi bạn chưa nộp. "
                     "Hãy nộp bài xong rồi quay lại hỏi nhé.")

    tu_lieu = (
        f"Câu hỏi (mã {ch.id}): {ch.noi_dung}\n"
        f"A. {ch.dap_an_a}\nB. {ch.dap_an_b}\n"
        f"C. {ch.dap_an_c}\nD. {ch.dap_an_d}\n"
        f"Đáp án đúng: {ch.dap_an_dung}\n"
        f"Giải thích của giảng viên: {ch.giai_thich or '(chưa có)'}\n"
        f"Nguồn tài liệu: {ch.nguon or '(chưa ghi)'}"
    )
    return tu_lieu, (ch.giai_thich or "")


# Hoi nhieu cau mot luot. Tran nay la tran THAT, dat o may chu: lop
# chan trong schema chi de chan som cho re, con day moi la cho quyet
# dinh. Ba cau la vua: cau tra loi con doc duoc, va con kip trong han
# chot truoc khi nguoi hoc bo di.
SO_CAU_MOI_LUOT = 3

# Vai luot gan nhat duoc dua vao loi nhac de hieu nguoi hoc dang noi
# tiep y gi. Lay it thoi: moi luot them vao la loi nhac dai them, cham
# them, va cang nhieu chu la cang de lam mo hinh lac khoi cau dang hoi.
SO_LUOT_NGU_CANH = 3
DAI_MOT_LUOT_NGU_CANH = 600


def ma_cau_hoi_cua(du_lieu) -> list:
    """Gop cau_hoi_id va cau_hoi_them thanh mot danh sach sach se.

    Bo trung va giu nguyen thu tu nguoi hoc go vao - ho go "12, 25, 26"
    thi cau tra loi cung nen giang theo dung thu tu do. Cat bot phan
    vuot tran thay vi bao loi: nguoi go nham mot ma thua khong dang bi
    chan ca luot hoi.
    """
    ds = [du_lieu.cau_hoi_id]
    for m in (du_lieu.cau_hoi_them or []):
        if m not in ds:
            ds.append(m)
    return ds[:SO_CAU_MOI_LUOT]


def tu_lieu_nhieu_cau(db: Session, nd: NguoiDung, ds_ma: list):
    """Gom tu lieu cho ca nhom cau hoi. Tra ve (tu_lieu, giai_thich_san).

    Moi ma deu di qua dung bo kiem tra cu cua tu_lieu_cho_tro_giang, nen
    khong the nhet mot ma chua duyet hay mot cau dang nam trong bai thi
    chua nop vao giua nhom de doc trom.
    """
    cac_phan, cac_giai_thich = [], []
    for ma in ds_ma:
        tu_lieu, giai_thich = tu_lieu_cho_tro_giang(db, nd, ma)
        cac_phan.append(tu_lieu)
        if giai_thich.strip():
            cac_giai_thich.append(f"Câu {ma}: {giai_thich.strip()}")
    return "\n\n---\n\n".join(cac_phan), "\n\n".join(cac_giai_thich)


def ngu_canh_gan_day(db: Session, nd: NguoiDung, ds_ma: list) -> str:
    """Vai luot hoi dap gan nhat cua CHINH nguoi nay ve CHINH cac cau do.

    Gioi han trong dung cac ma dang hoi, khong phai toan bo nhat ky. Hai
    ly do: lay het thi loi nhac phinh ra va mo hinh de tra loi lac sang
    cau cu, va cau hoi lan dau se khong bao gio dung duoc bo nho dem
    chung nua (vi khoa co ngu_canh) - tuc la tu lam hao han muc.
    """
    if not ds_ma:
        return ""
    cac_dong = (db.query(LichSuTroGiang)
                .filter(LichSuTroGiang.nguoi_dung_id == nd.id,
                        LichSuTroGiang.cau_hoi_id.in_(ds_ma))
                .order_by(LichSuTroGiang.id.desc())
                .limit(SO_LUOT_NGU_CANH).all())
    if not cac_dong:
        return ""
    phan = []
    for d in reversed(cac_dong):          # cu truoc, moi sau
        phan.append(
            f"- Sinh viên hỏi (câu {d.cau_hoi_id}): "
            f"{(d.noi_dung_hoi or '')[:DAI_MOT_LUOT_NGU_CANH]}\n"
            f"  Đã trả lời: {(d.tra_loi or '')[:DAI_MOT_LUOT_NGU_CANH]}")
    return "\n".join(phan)


# ==================================================================
#                      TRANG CONG KHAI
#
#   Khach chua dang nhap xem duoc he thong lam gi truoc khi quyet dinh
#   tao tai khoan. Nguyen tac khi viet nhung diem cuoi nay:
#
#   1. KHONG BAO GIO tra ve dap_an_dung hay giai_thich. Cau hoi da duyet
#      chinh la cau hoi dang nam trong cac de thi; lo dap an o day la
#      lam hong moi ky thi tren he thong.
#   2. Khong tra ve ten that cua bat ky ai. Day la du lieu ca nhan cua
#      sinh vien va giang vien, khong co ly do gi de nguoi la doc duoc.
#   3. Chi tra ve so lieu tong hop va noi dung da qua kiem duyet.
# ==================================================================
@app.get("/api/cong-khai/tong-quan")
def cong_khai_tong_quan(db: Session = Depends(get_db)):
    da_duyet = db.query(CauHoi).filter(CauHoi.trang_thai == "da_duyet").count()
    return {
        "so_mon_hoc": db.query(MonHoc).count(),
        "so_chuong": db.query(Chuong).count(),
        "so_cau_hoi": da_duyet,
        "so_de_thi": db.query(DeThi).filter(DeThi.cong_khai.is_(True)).count(),
        "so_luot_thi": db.query(BaiLam).filter(BaiLam.da_nop.is_(True)).count(),
        "so_cau_ai": db.query(CauHoi).filter(
            CauHoi.trang_thai == "da_duyet",
            CauHoi.sinh_boi_ai.is_(True)).count(),
    }


@app.get("/api/cong-khai/mon-hoc")
def cong_khai_mon_hoc(db: Session = Depends(get_db)):
    ds = []
    for m in db.query(MonHoc).order_by(MonHoc.id).all():
        chuong = db.query(Chuong).filter(Chuong.mon_hoc_id == m.id).all()
        so_cau = (db.query(CauHoi)
                  .join(Chuong, Chuong.id == CauHoi.chuong_id)
                  .filter(Chuong.mon_hoc_id == m.id,
                          CauHoi.trang_thai == "da_duyet").count())
        ds.append({"ten_mon": m.ten_mon, "mo_ta": m.mo_ta or "",
                   "so_chuong": len(chuong), "so_cau_hoi": so_cau,
                   "chuong": [c.ten_chuong for c in chuong]})
    return ds


@app.get("/api/cong-khai/cau-hoi-mau")
def cong_khai_cau_hoi_mau(db: Session = Depends(get_db)):
    """Vai cau hoi da duyet lam vi du, CO TINH khong kem dap an.

    Khach xem duoc chat luong cau hoi va cach ghi nguon, nhung khong
    biet dap an nao dung - neu tra ve ca dap an thi chi can mo trang chu
    la tra duoc bai thi.
    """
    # Lay ngau nhien thay vi lay cau moi nhat: trang chu doi noi dung moi
    # lan tai lai, va khong bi dinh nhung cau vua them vao con dang tho.
    # Chi lay cau co ghi nguon - do la diem ma de tai muon khoe.
    ds = (db.query(CauHoi)
          .filter(CauHoi.trang_thai == "da_duyet",
                  CauHoi.nguon != "", CauHoi.nguon.isnot(None))
          .order_by(func.random()).limit(3).all())
    return [{
        "noi_dung": c.noi_dung,
        "dap_an": [c.dap_an_a, c.dap_an_b, c.dap_an_c, c.dap_an_d],
        "nguon": c.nguon or "",
        "giay_phep": c.giay_phep or "",
        "sinh_boi_ai": bool(c.sinh_boi_ai),
        "do_kho": c.do_kho or "",
    } for c in ds]


@app.post("/api/ai/tro-giang-dong")
def tro_giang_dong(du_lieu: schemas.HoiTroGiangIn,
                   nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                   db: Session = Depends(get_db)):
    """Tra loi theo kieu hien chu dan, de nguoi hoc khong phai ngoi doi.

    Tra ve mot dong su kien (text/event-stream). Rang buoc ve quyen va ve
    bai thi duoc kiem tra TRUOC khi bat dau gui, nen mot cau bi tu choi
    van nhan duoc ma loi HTTP dung chu khong phai loi nam giua dong.
    """
    ds_ma = ma_cau_hoi_cua(du_lieu)
    tu_lieu, giai_thich_san = tu_lieu_nhieu_cau(db, nd, ds_ma)
    ngu_canh = ngu_canh_gan_day(db, nd, ds_ma)
    khoa = khoa_bo_nho(ds_ma, du_lieu.noi_dung, ngu_canh)
    khoa_rieng = khoa_ai_cua(nd)
    so_cau = len(ds_ma)
    # Kiem han muc o day, TRUOC khi bat dau gui dong du lieu. Neu de vao
    # trong ham sinh thi nguoi dung nhan ma 200 roi moi thay loi nam giua
    # dong, rat kho hieu.
    if not doc_bo_nho(db, khoa):
        kiem_han_muc(db, nd, khoa_rieng, so_cau)

    def goi_su_kien(loai, du):
        return f"data: {json.dumps({'loai': loai, **du}, ensure_ascii=False)}\n\n"

    def nho_lai(tra_loi, che_do):
        """Ghi vao nhat ky rieng. Goi o MOI duong tra loi thanh cong.

        Ke ca duong lay tu bo nho chung hay ban du phong: voi nguoi hoc
        thi do van la mot luot da hoi va da duoc tra loi, mo lai trang
        ma thieu no thi nhat ky coi nhu thung.
        """
        ghi_lich_su_tro_giang(db, nd.id, du_lieu.cau_hoi_id,
                              du_lieu.noi_dung, tra_loi, che_do)

    def dong_du_lieu():
        san = doc_bo_nho(db, khoa)
        if san:
            yield goi_su_kien("manh", {"chu": san})
            nho_lai(san, "bo_nho")
            yield goi_su_kien("xong", {"che_do": "bo_nho"})
            return

        if ai_service.che_do_hien_tai(khoa_rieng) != "gemini":
            tra_loi, che_do = ai_service.tra_loi_sinh_vien(
                du_lieu.noi_dung, tu_lieu, giai_thich_san, khoa_rieng,
                ngu_canh, so_cau)
            yield goi_su_kien("manh", {"chu": tra_loi})
            nho_lai(tra_loi, che_do)
            yield goi_su_kien("xong", {"che_do": che_do})
            return

        gom = []
        try:
            for manh in ai_service.tra_loi_sinh_vien_dong(
                    du_lieu.noi_dung, tu_lieu, khoa_rieng, ngu_canh, so_cau):
                gom.append(manh)
                yield goi_su_kien("manh", {"chu": manh})
        except Exception as loi:
            if gom:
                # Da gui duoc mot phan roi moi dut; bao ro de nguoi hoc
                # khong tuong day la toan bo cau tra loi.
                yield goi_su_kien("loi", {"thong_bao": "Mất kết nối giữa chừng."})
                return
            # Chua gui duoc chu nao thi con kip quay ve ban du phong.
            try:
                tra_loi, che_do = ai_service.tra_loi_sinh_vien(
                    du_lieu.noi_dung, tu_lieu, giai_thich_san, khoa_rieng,
                    ngu_canh, so_cau)
                yield goi_su_kien("manh", {"chu": tra_loi})
                nho_lai(tra_loi, che_do)
                yield goi_su_kien("xong", {"che_do": che_do})
            except Exception:
                yield goi_su_kien("loi", {
                    "thong_bao": ai_service._giai_thich_loi(loi)})
            return

        tron = "".join(gom).strip()
        ghi_bo_nho(db, khoa, du_lieu.cau_hoi_id, du_lieu.noi_dung,
                   tron, "gemini")
        ghi_luot_dung(db, nd, khoa_rieng, so_cau)
        nho_lai(tron, "gemini")
        yield goi_su_kien("xong", {"che_do": "gemini"})

    return StreamingResponse(
        dong_du_lieu(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/ai/tro-giang")
def tro_giang(du_lieu: schemas.HoiTroGiangIn,
              nd: NguoiDung = Depends(nguoi_dung_hien_tai),
              db: Session = Depends(get_db)):
    """Tra loi mot lan, dung khi trinh duyet khong doc duoc dong du lieu.

    Dung chung tu_lieu_cho_tro_giang() voi duong hien chu dan, nen moi
    rang buoc - chi giang cau da duyet, chan cau dang nam trong bai thi
    chua nop - deu giong het nhau o ca hai duong.
    """
    ds_ma = ma_cau_hoi_cua(du_lieu)
    tu_lieu, giai_thich_san = tu_lieu_nhieu_cau(db, nd, ds_ma)
    ngu_canh = ngu_canh_gan_day(db, nd, ds_ma)
    khoa = khoa_bo_nho(ds_ma, du_lieu.noi_dung, ngu_canh)
    so_cau = len(ds_ma)

    # Doc bo nho TRUOC khi kiem han muc: cau da co san khong goi API nen
    # khong ton han muc cua ai ca, khong co ly do gi de tinh vao gioi han.
    san = doc_bo_nho(db, khoa)
    if san:
        ghi_lich_su_tro_giang(db, nd.id, du_lieu.cau_hoi_id,
                              du_lieu.noi_dung, san, "bo_nho")
        return {"tra_loi": san, "che_do": "bo_nho",
                "cau_hoi_id": du_lieu.cau_hoi_id, "cac_ma": ds_ma}

    khoa_rieng = khoa_ai_cua(nd)
    kiem_han_muc(db, nd, khoa_rieng, so_cau)

    try:
        tra_loi, che_do = ai_service.tra_loi_sinh_vien(
            du_lieu.noi_dung, tu_lieu, giai_thich_san, khoa_rieng,
            ngu_canh, so_cau)
    except ValueError as loi:
        raise HTTPException(400, str(loi))
    except RuntimeError as loi:
        raise HTTPException(502, str(loi))

    ghi_bo_nho(db, khoa, du_lieu.cau_hoi_id, du_lieu.noi_dung, tra_loi, che_do)
    ghi_luot_dung(db, nd, khoa_rieng, so_cau)
    ghi_lich_su_tro_giang(db, nd.id, du_lieu.cau_hoi_id,
                          du_lieu.noi_dung, tra_loi, che_do)
    return {"tra_loi": tra_loi, "che_do": che_do,
            "cau_hoi_id": du_lieu.cau_hoi_id, "cac_ma": ds_ma}


@app.post("/api/ai/doc-anh")
async def doc_anh(tep: UploadFile = File(...),
                  nd: NguoiDung = Depends(yeu_cau_giang_vien),
                  db: Session = Depends(get_db)):
    """Doc chu trong anh trang tai lieu de giang vien khoi phai go lai.

    Chi tra ve van ban. Giang vien van phai tu dien nguon va giay phep roi
    bam sinh cau hoi nhu thuong - buoc kiem duyet khong duoc rut ngan chi
    vi tai lieu den tu anh.
    """
    if (tep.content_type or "") not in (
            "image/png", "image/jpeg", "image/webp"):
        raise HTTPException(400, "Chỉ nhận ảnh PNG, JPG hoặc WEBP")
    du_lieu = await tep.read()
    if not du_lieu:
        raise HTTPException(400, "Tệp ảnh rỗng")
    try:
        khoa_rieng = khoa_ai_cua(nd)
        kiem_han_muc(db, nd, khoa_rieng)
        chu = ai_service.doc_chu_tu_anh(du_lieu, tep.content_type, khoa_rieng)
        ghi_luot_dung(db, nd, khoa_rieng)
    except ValueError as loi:
        raise HTTPException(400, str(loi))
    except RuntimeError as loi:
        raise HTTPException(502, str(loi))
    return {"van_ban": chu, "so_ky_tu": len(chu)}


@app.get("/api/ai/tong-quan")
def tong_quan_ai(nd: NguoiDung = Depends(yeu_cau_giang_vien),
                 db: Session = Depends(get_db)):
    """So lieu dong gop cua AI vao ngan hang cau hoi.

    Muc dich khong phai khoe so luong cau AI sinh ra, ma cho thay ty le
    duoc giang vien chap nhan: AI chi de xuat, quyen quyet dinh van thuoc
    ve con nguoi. Day la con so chung minh cho nguyen tac kiem duyet bat
    buoc ma de tai dat ra.
    """
    che_do = ai_service.che_do_hien_tai()
    mo_ta = {
        "gemini": "Đang dùng Google Gemini API",
        "groq": "Đang dùng Groq API",
        "ngoai_tuyen": "Chưa cấu hình API key, đang dùng chế độ ngoại tuyến",
    }
    ten_mo_hinh = {
        # Ten mo hinh THUC SU dang chay, khong phai ten cau hinh:
        # he thong tu nhay sang mo hinh khac khi mo hinh uu tien
        # hong, nen hai cai nay co the khac nhau.
        "gemini": ai_service.mo_hinh_hien_tai(),
        "groq": ai_service.GROQ_MODEL,
        "ngoai_tuyen": "Bộ sinh câu hỏi tại chỗ (không gọi mạng)",
    }

    def dem(sinh_boi_ai, trang_thai=None):
        q = db.query(CauHoi).filter(CauHoi.sinh_boi_ai == sinh_boi_ai)
        if trang_thai:
            q = q.filter(CauHoi.trang_thai == trang_thai)
        return q.count()

    ai_tong = dem(True)
    ai_duyet = dem(True, "da_duyet")
    ai_cho = dem(True, "cho_duyet")
    ai_tu_choi = dem(True, "tu_choi")
    nguoi_tong = dem(False)
    nguoi_duyet = dem(False, "da_duyet")
    nguoi_tu_choi = dem(False, "tu_choi")

    def ty_le(a, b):
        return round(a * 100 / b) if b else 0

    gan_day = (db.query(CauHoi)
               .filter(CauHoi.sinh_boi_ai == True)  # noqa: E712
               .order_by(CauHoi.id.desc()).limit(10).all())

    return {
        "che_do": che_do,
        "mo_ta": mo_ta[che_do],
        "mo_hinh": ten_mo_hinh[che_do],
        "ai_tong": ai_tong,
        "ai_da_duyet": ai_duyet,
        "ai_cho_duyet": ai_cho,
        "ai_tu_choi": ai_tu_choi,
        # Ty le chap nhan tinh tren so cau da duoc giang vien xu ly,
        # khong tinh cac cau con dang cho duyet.
        "ty_le_chap_nhan_ai": ty_le(ai_duyet, ai_duyet + ai_tu_choi),
        "nguoi_tong": nguoi_tong,
        "ty_le_chap_nhan_nguoi": ty_le(nguoi_duyet, nguoi_duyet + nguoi_tu_choi),
        "ty_trong_ngan_hang": ty_le(ai_duyet, ai_duyet + nguoi_duyet),
        "gan_day": [{
            "id": c.id,
            "noi_dung": c.noi_dung,
            "trang_thai": c.trang_thai,
            "nguon": c.nguon or "",
        } for c in gan_day],
    }


@app.post("/api/ai/sinh-cau-hoi")
def sinh_cau_hoi_bang_ai(du_lieu: schemas.SinhCauHoiIn,
                         nd: NguoiDung = Depends(yeu_cau_giang_vien),
                         db: Session = Depends(get_db)):
    """Sinh câu hỏi từ tài liệu. Luôn lưu ở trạng thái chờ duyệt."""
    lay_hoac_bao_loi(db, Chuong, du_lieu.chuong_id, "chương")
    try:
        ds, che_do, canh_bao = ai_service.sinh_cau_hoi(
            du_lieu.van_ban, du_lieu.so_cau
        )
    except ValueError as loi:
        raise HTTPException(400, str(loi))

    da_tao = []
    bo_qua = 0
    for c in ds:
        # Loại luôn câu có đáp án trùng nhau, khỏi làm phiền giảng viên
        lua_chon = {c["dap_an_a"].strip().lower(), c["dap_an_b"].strip().lower(),
                    c["dap_an_c"].strip().lower(), c["dap_an_d"].strip().lower()}
        if len(lua_chon) < 4 or not c["noi_dung"].strip():
            bo_qua += 1
            continue
        ch = CauHoi(
            chuong_id=du_lieu.chuong_id,
            nguon=du_lieu.nguon,
            giay_phep=du_lieu.giay_phep,
            sinh_boi_ai=True,
            trang_thai="cho_duyet",
            nguoi_dong_gop_id=nd.id,
            **c,
        )
        db.add(ch)
        da_tao.append(ch)

    if not da_tao:
        raise HTTPException(400, "Không sinh được câu hỏi hợp lệ từ tài liệu này")
    db.commit()
    for ch in da_tao:
        db.refresh(ch)

    if bo_qua:
        canh_bao = (canh_bao + " " if canh_bao else "") + \
            f"Đã loại {bo_qua} câu không hợp lệ."
    return {
        "so_cau_da_tao": len(da_tao),
        "che_do": che_do,
        "canh_bao": canh_bao,
        "thong_bao": "Câu hỏi đã được đưa vào hàng chờ kiểm duyệt",
        "cau_hoi": [tom_tat_cau_hoi(c) for c in da_tao],
    }


# ==================================================================
#                           ĐỀ THI
# ==================================================================
def dem_cau_kha_dung(db: Session, mon_hoc_id: int, chuong_id=None) -> int:
    q = db.query(func.count(CauHoi.id)).join(Chuong).filter(
        Chuong.mon_hoc_id == mon_hoc_id, CauHoi.trang_thai == "da_duyet"
    )
    if chuong_id:
        q = q.filter(CauHoi.chuong_id == chuong_id)
    return q.scalar()


@app.get("/api/de-thi")
def danh_sach_de_thi(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                     db: Session = Depends(get_db)):
    q = db.query(DeThi)
    if nd.vai_tro == "sinh_vien":
        q = q.filter(DeThi.cong_khai.is_(True))
    ket_qua = []
    for d in q.order_by(DeThi.id.desc()).all():
        so_lan_lam = db.query(func.count(BaiLam.id)).filter(
            BaiLam.de_thi_id == d.id, BaiLam.da_nop.is_(True)
        ).scalar()
        ket_qua.append({
            "id": d.id, "ten_de": d.ten_de,
            "mon_hoc_id": d.mon_hoc_id,
            "chuong_id": d.chuong_id,
            "ten_mon": d.mon_hoc.ten_mon if d.mon_hoc else "",
            "ten_chuong": d.chuong.ten_chuong if d.chuong else "Cả môn",
            "so_cau": d.so_cau, "thoi_gian_phut": d.thoi_gian_phut,
            "cong_khai": bool(d.cong_khai), "so_luot_lam": so_lan_lam,
            "nguoi_tao": d.nguoi_tao.ho_ten if d.nguoi_tao else "",
            "kieu_chon": d.kieu_chon or "ngau_nhien",
            # De tu chon: so cau dung duoc chinh la so cau da chon va con
            # o trang thai da duyet. De ngau nhien: ca kho trong pham vi.
            "so_cau_kha_dung": (
                sum(1 for x in d.cau_hoi_chon
                    if x.cau_hoi.trang_thai == "da_duyet")
                if d.kieu_chon == "tu_chon"
                else dem_cau_kha_dung(db, d.mon_hoc_id, d.chuong_id)),
        })
    return ket_qua


def dat_cau_hoi_tu_chon(db: Session, d: DeThi, cau_hoi_ids: list[int]):
    """Ghi danh sach cau hoi giang vien chon tay cho mot de thi.

    Kiem tung cau: phai ton tai, phai DA DUYET, va phai thuoc pham vi
    mon/chuong cua de. Khong kiem thi mot loi go nham ma cau hoi se
    bien de thi thanh de cua mon khac, hoac dua cau chua duyet toi
    sinh vien - dung thu ma ca he thong nay sinh ra de chan.
    """
    d.cau_hoi_chon.clear()
    db.flush()
    if not cau_hoi_ids:
        return

    ds = db.query(CauHoi).join(Chuong).filter(
        CauHoi.id.in_(cau_hoi_ids)).all()
    theo_id = {c.id: c for c in ds}

    for ma in cau_hoi_ids:
        c = theo_id.get(ma)
        if not c:
            raise HTTPException(400, f"Không tìm thấy câu hỏi #{ma}")
        if c.trang_thai != "da_duyet":
            raise HTTPException(
                400, f"Câu hỏi #{ma} chưa được duyệt nên không đưa vào đề được")
        if c.chuong.mon_hoc_id != d.mon_hoc_id:
            raise HTTPException(
                400, f"Câu hỏi #{ma} không thuộc môn học của đề thi")
        if d.chuong_id and c.chuong_id != d.chuong_id:
            raise HTTPException(
                400, f"Câu hỏi #{ma} không thuộc chương đã chọn cho đề thi")

    for i, ma in enumerate(cau_hoi_ids, start=1):
        db.add(CauHoiDeThi(de_thi_id=d.id, cau_hoi_id=ma, thu_tu=i))


@app.post("/api/de-thi")
def tao_de_thi(du_lieu: schemas.DeThiIn,
               nd: NguoiDung = Depends(yeu_cau_giang_vien),
               db: Session = Depends(get_db)):
    lay_hoac_bao_loi(db, MonHoc, du_lieu.mon_hoc_id, "môn học")
    if du_lieu.chuong_id:
        c = lay_hoac_bao_loi(db, Chuong, du_lieu.chuong_id, "chương")
        if c.mon_hoc_id != du_lieu.mon_hoc_id:
            raise HTTPException(400, "Chương không thuộc môn học đã chọn")

    # Chi de RUT NGAU NHIEN moi can kho du so cau. De tu chon thi so cau
    # bang dung so cau da chon nen khong co chuyen thieu.
    if du_lieu.kieu_chon == "ngau_nhien":
        co_san = dem_cau_kha_dung(db, du_lieu.mon_hoc_id, du_lieu.chuong_id)
        if co_san < du_lieu.so_cau:
            raise HTTPException(
                400,
                f"Chỉ có {co_san} câu đã duyệt trong phạm vi này, "
                f"không đủ {du_lieu.so_cau} câu",
            )

    than = du_lieu.model_dump()
    cau_ids = than.pop("cau_hoi_ids", [])
    d = DeThi(**than, nguoi_tao_id=nd.id)
    db.add(d)
    db.flush()
    dat_cau_hoi_tu_chon(db, d, cau_ids)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "ten_de": d.ten_de, "so_cau": d.so_cau,
            "thong_bao": "Đã tạo đề thi"}


@app.put("/api/de-thi/{de_thi_id}")
def sua_de_thi(de_thi_id: int, du_lieu: schemas.DeThiIn,
               nd: NguoiDung = Depends(yeu_cau_giang_vien),
               db: Session = Depends(get_db)):
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    lay_hoac_bao_loi(db, MonHoc, du_lieu.mon_hoc_id, "môn học")
    if du_lieu.chuong_id:
        c = lay_hoac_bao_loi(db, Chuong, du_lieu.chuong_id, "chương")
        if c.mon_hoc_id != du_lieu.mon_hoc_id:
            raise HTTPException(400, "Chương không thuộc môn học đã chọn")
    if du_lieu.kieu_chon == "ngau_nhien":
        co_san = dem_cau_kha_dung(db, du_lieu.mon_hoc_id, du_lieu.chuong_id)
        if co_san < du_lieu.so_cau:
            raise HTTPException(400, f"Chỉ có {co_san} câu đã duyệt, không đủ")

    than = du_lieu.model_dump()
    cau_ids = than.pop("cau_hoi_ids", [])
    for truong, gia_tri in than.items():
        setattr(d, truong, gia_tri)
    dat_cau_hoi_tu_chon(db, d, cau_ids)
    db.commit()
    return {"thong_bao": "Đã cập nhật đề thi"}


@app.get("/api/de-thi/{de_thi_id}/cau-hoi-da-chon")
def cau_hoi_da_chon(de_thi_id: int,
                    nd: NguoiDung = Depends(yeu_cau_giang_vien),
                    db: Session = Depends(get_db)):
    """Danh sach cau giang vien da chon tay cho de thi, dung thu tu."""
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    return [{"id": x.cau_hoi.id, "thu_tu": x.thu_tu,
             "noi_dung": x.cau_hoi.noi_dung,
             "ten_chuong": x.cau_hoi.chuong.ten_chuong,
             "do_kho": x.cau_hoi.do_kho,
             "trang_thai": x.cau_hoi.trang_thai}
            for x in d.cau_hoi_chon]


@app.delete("/api/de-thi/{de_thi_id}")
def xoa_de_thi(de_thi_id: int,
               nd: NguoiDung = Depends(yeu_cau_giang_vien),
               db: Session = Depends(get_db)):
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    so_bai = db.query(func.count(BaiLam.id)).filter(
        BaiLam.de_thi_id == de_thi_id, BaiLam.da_nop.is_(True)
    ).scalar()
    if so_bai:
        raise HTTPException(
            400,
            f"Đề thi đã có {so_bai} bài nộp nên không xóa được. "
            "Hãy chuyển đề sang chế độ riêng tư để ẩn khỏi sinh viên.",
        )
    db.delete(d)
    db.commit()
    return {"thong_bao": "Đã xóa đề thi"}


@app.post("/api/de-thi/{de_thi_id}/bat-dau")
def bat_dau_lam_bai(de_thi_id: int,
                    nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                    db: Session = Depends(get_db)):
    """Rút ngẫu nhiên câu hỏi, xáo thứ tự câu và thứ tự đáp án."""
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    if not d.cong_khai and nd.vai_tro == "sinh_vien":
        raise HTTPException(403, "Đề thi này chưa được công khai")

    if d.kieu_chon == "tu_chon":
        # De tu chon: dung dung nhung cau giang vien da chon, theo thu
        # tu do. Van phai loc lai trang thai: mot cau co the bi giang
        # vien go xuong hang cho SAU khi de da duoc tao.
        kho = [x.cau_hoi for x in d.cau_hoi_chon
               if x.cau_hoi.trang_thai == "da_duyet"]
        if not kho:
            raise HTTPException(
                400, "Đề thi này chưa có câu hỏi nào dùng được. "
                     "Giảng viên cần chọn lại câu hỏi cho đề.")
        if len(kho) < len(d.cau_hoi_chon):
            # Bao cho nguoi lam biet de khong tuong he thong tinh thieu
            # cau cua minh
            print(f"[de thi {d.id}] {len(d.cau_hoi_chon) - len(kho)} cau da bi "
                  f"go khoi trang thai da duyet, de con {len(kho)} cau")
    else:
        q = db.query(CauHoi).join(Chuong).filter(
            Chuong.mon_hoc_id == d.mon_hoc_id, CauHoi.trang_thai == "da_duyet"
        )
        if d.chuong_id:
            q = q.filter(CauHoi.chuong_id == d.chuong_id)
        kho = q.all()
        if len(kho) < d.so_cau:
            raise HTTPException(
                400,
                f"Ngân hàng chỉ còn {len(kho)} câu đã duyệt, không đủ {d.so_cau} câu. "
                "Có thể một số câu đã bị giảng viên gỡ xuống hàng chờ.",
            )

    # Dọn bài làm dở của chính người này ở cùng đề, tránh rác tích tụ
    bai_do = db.query(BaiLam).filter(
        BaiLam.de_thi_id == de_thi_id,
        BaiLam.sinh_vien_id == nd.id,
        BaiLam.da_nop.is_(False),
    ).all()
    for b in bai_do:
        db.delete(b)

    if d.kieu_chon == "tu_chon":
        chon = list(kho)              # da dung thu tu giang vien dat
        if d.xao_cau_hoi:
            random.shuffle(chon)
    else:
        chon = random.sample(kho, d.so_cau)
        if not d.xao_cau_hoi:
            chon.sort(key=lambda c: c.id)
    so_cau_that = len(chon)

    bat_dau = datetime.utcnow()
    bai = BaiLam(
        de_thi_id=d.id, sinh_vien_id=nd.id, tong_so_cau=so_cau_that,
        thoi_gian_bat_dau=bat_dau,
        han_nop=bat_dau + timedelta(minutes=d.thoi_gian_phut),
    )
    db.add(bai)
    db.flush()

    ds_cau = []
    for i, ch in enumerate(chon, start=1):
        nhan = ["A", "B", "C", "D"]
        goc = {"A": ch.dap_an_a, "B": ch.dap_an_b,
               "C": ch.dap_an_c, "D": ch.dap_an_d}
        if d.xao_dap_an:
            random.shuffle(nhan)
        db.add(ChiTietBaiLam(
            bai_lam_id=bai.id, cau_hoi_id=ch.id, thu_tu=i,
            thu_tu_dap_an=",".join(nhan),
        ))
        ch.so_lan_xuat_hien = (ch.so_lan_xuat_hien or 0) + 1
        ds_cau.append({
            "thu_tu": i,
            "cau_hoi_id": ch.id,
            "noi_dung": ch.noi_dung,
            "do_kho": ch.do_kho,
            "lua_chon": [
                {"nhan": "ABCD"[k], "noi_dung": goc[nhan[k]]} for k in range(4)
            ],
        })
    db.commit()

    con_lai = (bai.han_nop - datetime.utcnow()).total_seconds()
    return {
        "bai_lam_id": bai.id,
        "ten_de": d.ten_de,
        "ten_mon": d.mon_hoc.ten_mon if d.mon_hoc else "",
        "thoi_gian_phut": d.thoi_gian_phut,
        "con_lai_giay": max(0, int(con_lai)),
        "so_cau": d.so_cau,
        "cau_hoi": ds_cau,
    }


@app.post("/api/bai-lam/{bai_lam_id}/nop")
def nop_bai(bai_lam_id: int, du_lieu: schemas.NopBaiIn,
            nd: NguoiDung = Depends(nguoi_dung_hien_tai),
            db: Session = Depends(get_db)):
    bai = lay_hoac_bao_loi(db, BaiLam, bai_lam_id, "bài làm")
    if bai.sinh_vien_id != nd.id:
        raise HTTPException(403, "Đây không phải bài làm của bạn")
    if bai.da_nop:
        raise HTTPException(400, "Bài làm đã được nộp")

    # Hết giờ thì vẫn chấm nhưng đánh dấu nộp trễ, có ân hạn cho độ trễ mạng
    nop_tre = False
    if bai.han_nop:
        qua_han = (datetime.utcnow() - bai.han_nop).total_seconds()
        if qua_han > AN_HAN_NOP_BAI:
            nop_tre = True

    chon_theo_cau = {d.cau_hoi_id: (d.dap_an_chon or "").upper()
                     for d in du_lieu.dap_an}
    so_dung = 0
    ket_qua_chi_tiet = []

    for ct in sorted(bai.chi_tiet, key=lambda x: x.thu_tu):
        nhan_hien_thi = ct.thu_tu_dap_an.split(",")
        chon = chon_theo_cau.get(ct.cau_hoi_id, "")
        goc = ""
        if chon in ("A", "B", "C", "D"):
            goc = nhan_hien_thi["ABCD".index(chon)]
        ct.dap_an_chon = goc
        ct.dung = (goc == ct.cau_hoi.dap_an_dung)
        if ct.dung:
            so_dung += 1
            ct.cau_hoi.so_lan_tra_loi_dung = \
                (ct.cau_hoi.so_lan_tra_loi_dung or 0) + 1

        vi_tri_dung = "ABCD"[nhan_hien_thi.index(ct.cau_hoi.dap_an_dung)]
        ket_qua_chi_tiet.append({
            "thu_tu": ct.thu_tu,
            "cau_hoi_id": ct.cau_hoi_id,
            "noi_dung": ct.cau_hoi.noi_dung,
            "lua_chon": [
                {"nhan": "ABCD"[k],
                 "noi_dung": getattr(ct.cau_hoi, "dap_an_" + nhan_hien_thi[k].lower())}
                for k in range(4)
            ],
            "da_chon": chon,
            "dap_an_dung": vi_tri_dung,
            "dung": ct.dung,
            "giai_thich": ct.cau_hoi.giai_thich or "",
            "ten_chuong": ct.cau_hoi.chuong.ten_chuong,
        })

    bai.so_cau_dung = so_dung
    bai.diem = round(so_dung / bai.tong_so_cau * 10, 2) if bai.tong_so_cau else 0
    bai.da_nop = True
    bai.nop_tre = nop_tre
    bai.thoi_gian_nop = datetime.utcnow()

    # Nộp trễ vẫn được chấm nhưng không cộng điểm thưởng
    diem_nhan = 0
    if not nop_tre:
        cong_diem(db, nd, DIEM_HOAN_THANH_BAI_THI, f"Hoàn thành bài thi #{bai.id}")
        diem_nhan = DIEM_HOAN_THANH_BAI_THI
        if bai.diem >= 8:
            cong_diem(db, nd, DIEM_THUONG_DIEM_CAO,
                      f"Đạt {bai.diem} điểm bài #{bai.id}")
            diem_nhan += DIEM_THUONG_DIEM_CAO
    db.commit()

    theo_chuong = {}
    for r in ket_qua_chi_tiet:
        o = theo_chuong.setdefault(r["ten_chuong"], {"dung": 0, "tong": 0})
        o["tong"] += 1
        o["dung"] += 1 if r["dung"] else 0

    giay_lam = None
    if bai.thoi_gian_bat_dau:
        giay_lam = int((bai.thoi_gian_nop - bai.thoi_gian_bat_dau).total_seconds())

    return {
        "bai_lam_id": bai.id,
        "diem": bai.diem,
        "so_cau_dung": so_dung,
        "tong_so_cau": bai.tong_so_cau,
        "nop_tre": nop_tre,
        "thoi_gian_lam_giay": giay_lam,
        "diem_thuong_nhan_duoc": diem_nhan,
        "chi_tiet": ket_qua_chi_tiet,
        "theo_chuong": [
            {"ten_chuong": k, "dung": v["dung"], "tong": v["tong"],
             "ty_le": round(v["dung"] / v["tong"] * 100)}
            for k, v in sorted(theo_chuong.items(),
                               key=lambda x: x[1]["dung"] / x[1]["tong"])
        ],
    }


@app.get("/api/bai-lam/{bai_lam_id}")
def xem_lai_bai_lam(bai_lam_id: int,
                    nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                    db: Session = Depends(get_db)):
    """Xem lại chi tiết một bài đã nộp, kèm đáp án đúng và giải thích."""
    bai = lay_hoac_bao_loi(db, BaiLam, bai_lam_id, "bài làm")
    if bai.sinh_vien_id != nd.id and nd.vai_tro == "sinh_vien":
        raise HTTPException(403, "Đây không phải bài làm của bạn")
    if not bai.da_nop:
        raise HTTPException(400, "Bài làm này chưa nộp")

    chi_tiet, theo_chuong = [], {}
    for ct in sorted(bai.chi_tiet, key=lambda x: x.thu_tu):
        nhan = ct.thu_tu_dap_an.split(",")
        vi_tri_dung = "ABCD"[nhan.index(ct.cau_hoi.dap_an_dung)]
        da_chon = ""
        if ct.dap_an_chon in ("A", "B", "C", "D"):
            da_chon = "ABCD"[nhan.index(ct.dap_an_chon)]
        chi_tiet.append({
            "thu_tu": ct.thu_tu,
            "cau_hoi_id": ct.cau_hoi_id,
            "noi_dung": ct.cau_hoi.noi_dung,
            "lua_chon": [
                {"nhan": "ABCD"[k],
                 "noi_dung": getattr(ct.cau_hoi, "dap_an_" + nhan[k].lower())}
                for k in range(4)
            ],
            "da_chon": da_chon,
            "dap_an_dung": vi_tri_dung,
            "dung": bool(ct.dung),
            "giai_thich": ct.cau_hoi.giai_thich or "",
            "ten_chuong": ct.cau_hoi.chuong.ten_chuong,
        })
        o = theo_chuong.setdefault(ct.cau_hoi.chuong.ten_chuong,
                                   {"dung": 0, "tong": 0})
        o["tong"] += 1
        o["dung"] += 1 if ct.dung else 0

    return {
        "bai_lam_id": bai.id,
        "ten_de": bai.de_thi.ten_de if bai.de_thi else "",
        "sinh_vien": bai.sinh_vien.ho_ten if bai.sinh_vien else "",
        "diem": bai.diem,
        "so_cau_dung": bai.so_cau_dung,
        "tong_so_cau": bai.tong_so_cau,
        "nop_tre": bool(bai.nop_tre),
        "ngay_nop": bai.thoi_gian_nop.isoformat() if bai.thoi_gian_nop else None,
        "chi_tiet": chi_tiet,
        "theo_chuong": [
            {"ten_chuong": k, "dung": v["dung"], "tong": v["tong"],
             "ty_le": round(v["dung"] / v["tong"] * 100)}
            for k, v in sorted(theo_chuong.items(),
                               key=lambda x: x[1]["dung"] / x[1]["tong"])
        ],
    }


@app.get("/api/ket-qua")
def ket_qua_cua_toi(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                    db: Session = Depends(get_db)):
    ds = db.query(BaiLam).filter(
        BaiLam.sinh_vien_id == nd.id, BaiLam.da_nop.is_(True)
    ).order_by(BaiLam.id.desc()).all()
    return [{
        "id": b.id, "ten_de": b.de_thi.ten_de if b.de_thi else "",
        "ten_mon": b.de_thi.mon_hoc.ten_mon if b.de_thi and b.de_thi.mon_hoc else "",
        "diem": b.diem, "so_cau_dung": b.so_cau_dung,
        "tong_so_cau": b.tong_so_cau, "nop_tre": bool(b.nop_tre),
        "ngay_nop": b.thoi_gian_nop.isoformat() if b.thoi_gian_nop else None,
    } for b in ds]


@app.get("/api/diem-yeu")
def diem_yeu_cua_toi(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                     db: Session = Depends(get_db)):
    """Tổng hợp tỷ lệ đúng theo chương trên toàn bộ bài đã làm."""
    ds = db.query(
        # Tra ve ca ID chuong va ID mon, khong chi ten: giao dien can
        # chung de dua nguoi hoc thang toi dung chuong do, chu ten thi
        # khong tra cuu nguoc duoc va de trung nhau giua cac mon.
        Chuong.id, Chuong.ten_chuong, MonHoc.id, MonHoc.ten_mon,
        func.count(ChiTietBaiLam.id).label("tong"),
        func.sum(func.cast(ChiTietBaiLam.dung, type_=func.count().type)).label("dung"),
    ).select_from(ChiTietBaiLam).join(
        BaiLam, ChiTietBaiLam.bai_lam_id == BaiLam.id
    ).join(CauHoi, ChiTietBaiLam.cau_hoi_id == CauHoi.id
    ).join(Chuong, CauHoi.chuong_id == Chuong.id
    ).join(MonHoc, Chuong.mon_hoc_id == MonHoc.id
    ).filter(
        BaiLam.sinh_vien_id == nd.id, BaiLam.da_nop.is_(True)
    # Phai liet ke day du cac cot duoc chon vao GROUP BY. SQLite de dai
    # cho qua va tu chon bua mot dong, nhung PostgreSQL tu choi dung theo
    # chuan SQL - viet day du thi chay duoc tren ca hai.
    ).group_by(Chuong.id, Chuong.ten_chuong, MonHoc.id, MonHoc.ten_mon).all()

    ket_qua = []
    for chuong_id, ten_chuong, mon_hoc_id, ten_mon, tong, dung in ds:
        dung = int(dung or 0)
        ket_qua.append({
            "chuong_id": chuong_id, "ten_chuong": ten_chuong,
            "mon_hoc_id": mon_hoc_id, "ten_mon": ten_mon,
            "tong": tong, "dung": dung,
            "ty_le": round(dung / tong * 100) if tong else 0,
        })
    ket_qua.sort(key=lambda x: x["ty_le"])
    return ket_qua


@app.get("/api/toi/cau-lam-sai")
def cau_lam_sai_cua_toi(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                        db: Session = Depends(get_db)):
    """Cac cau nguoi nay vua lam sai, de o ma cau hoi goi y san.

    Vi sao can: muon hoi tro giang thi phai nho ma cau hoi, ma khong ai
    nho noi mot con so sau khi dong trang ket qua. Khong co cho goi y
    thi tinh nang nay chi dung duoc khi nguoi hoc dang mo san bai lam o
    tab khac.

    Chi tra ve cau cua CHINH nguoi dang dang nhap, va bo cac cau dang
    nam trong bai thi chua nop - cung dung mot rang buoc nhu tro giang,
    neu khong thi day thanh duong vong de biet minh lam sai cau nao
    ngay giua luc dang thi.
    """
    dang_thi = {m for (m,) in db.query(ChiTietBaiLam.cau_hoi_id)
                .join(BaiLam, BaiLam.id == ChiTietBaiLam.bai_lam_id)
                .filter(BaiLam.sinh_vien_id == nd.id,
                        BaiLam.da_nop.is_(False)).all()}

    ds = (db.query(ChiTietBaiLam.cau_hoi_id, CauHoi.noi_dung)
          .join(BaiLam, BaiLam.id == ChiTietBaiLam.bai_lam_id)
          .join(CauHoi, CauHoi.id == ChiTietBaiLam.cau_hoi_id)
          .filter(BaiLam.sinh_vien_id == nd.id,
                  BaiLam.da_nop.is_(True),
                  ChiTietBaiLam.dung.is_(False),
                  CauHoi.trang_thai == "da_duyet")
          .order_by(ChiTietBaiLam.id.desc())
          .limit(80).all())

    ket_qua, da_co = [], set()
    for ma, noi_dung in ds:
        if ma in da_co or ma in dang_thi:
            continue
        da_co.add(ma)
        gon = " ".join((noi_dung or "").split())
        ket_qua.append({"id": ma,
                        "noi_dung": gon[:70] + ("…" if len(gon) > 70 else "")})
        if len(ket_qua) >= 20:
            break
    return ket_qua


# ==================================================================
#                          THỐNG KÊ
# ==================================================================
@app.get("/api/thong-ke/tat-ca-de")
def thong_ke_tat_ca_de(nd: NguoiDung = Depends(yeu_cau_giang_vien),
                       db: Session = Depends(get_db)):
    """Bang tong hop moi de thi: bao nhieu luot, diem trung binh, cao nhat.

    De trang Thong ke co noi dung ngay khi vua mo, thay vi mot o chon de
    nam tren man hinh trong. Giang vien nhin mot luot la biet de nao lop
    lam kem nhat ma dao sau vao de do.
    """
    ds = []
    for d in db.query(DeThi).order_by(DeThi.id.desc()).all():
        bai = (db.query(BaiLam)
               .filter(BaiLam.de_thi_id == d.id, BaiLam.da_nop.is_(True))
               .all())
        diem = [b.diem for b in bai if b.diem is not None]
        ds.append({
            "id": d.id,
            "ten_de": d.ten_de,
            "cong_khai": bool(d.cong_khai),
            "so_cau": d.so_cau,
            "so_luot": len(diem),
            "diem_tb": round(sum(diem) / len(diem), 2) if diem else None,
            "diem_cao": max(diem) if diem else None,
            "diem_thap": min(diem) if diem else None,
            "so_duoi_5": sum(1 for x in diem if x < 5),
        })
    return ds


@app.get("/api/thong-ke/de-thi/{de_thi_id}")
def thong_ke_de_thi(de_thi_id: int,
                    nd: NguoiDung = Depends(yeu_cau_giang_vien),
                    db: Session = Depends(get_db)):
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    ds = db.query(BaiLam).filter(
        BaiLam.de_thi_id == de_thi_id, BaiLam.da_nop.is_(True)
    ).all()
    if not ds:
        return {"ten_de": d.ten_de, "so_bai": 0, "bai_lam": [], "pho_diem": []}

    diem = [b.diem or 0 for b in ds]
    moc = [("0 - 2", 0, 2), ("2 - 4", 2, 4), ("4 - 5", 4, 5),
           ("5 - 6.5", 5, 6.5), ("6.5 - 8", 6.5, 8), ("8 - 10", 8, 10.01)]
    pho = [{"khoang": t, "so_luong": len([x for x in diem if a <= x < b])}
           for t, a, b in moc]

    return {
        "ten_de": d.ten_de,
        "so_bai": len(ds),
        "diem_trung_binh": round(sum(diem) / len(diem), 2),
        "diem_cao_nhat": max(diem),
        "diem_thap_nhat": min(diem),
        "so_dat": len([x for x in diem if x >= 5]),
        "ty_le_dat": round(len([x for x in diem if x >= 5]) / len(diem) * 100),
        "pho_diem": pho,
        "bai_lam": [{
            "bai_lam_id": b.id,
            "sinh_vien": b.sinh_vien.ho_ten if b.sinh_vien else "",
            "ten_dang_nhap": b.sinh_vien.ten_dang_nhap if b.sinh_vien else "",
            "diem": b.diem, "so_cau_dung": b.so_cau_dung,
            "tong_so_cau": b.tong_so_cau, "nop_tre": bool(b.nop_tre),
            "ngay_nop": b.thoi_gian_nop.isoformat() if b.thoi_gian_nop else None,
        } for b in sorted(ds, key=lambda x: -(x.diem or 0))],
    }


@app.get("/api/thong-ke/de-thi/{de_thi_id}/xuat")
def xuat_bang_diem(de_thi_id: int,
                   nd: NguoiDung = Depends(yeu_cau_giang_vien),
                   db: Session = Depends(get_db)):
    """Xuất bảng điểm ra CSV, mở được bằng Excel."""
    d = lay_hoac_bao_loi(db, DeThi, de_thi_id, "đề thi")
    ds = db.query(BaiLam).filter(
        BaiLam.de_thi_id == de_thi_id, BaiLam.da_nop.is_(True)
    ).order_by(BaiLam.diem.desc()).all()

    bo_dem = io.StringIO()
    ghi = csv.writer(bo_dem)
    ghi.writerow(["STT", "Họ tên", "Tài khoản", "Điểm",
                  "Số câu đúng", "Tổng số câu", "Nộp trễ", "Thời điểm nộp"])
    for i, b in enumerate(ds, start=1):
        ghi.writerow([
            i,
            b.sinh_vien.ho_ten if b.sinh_vien else "",
            b.sinh_vien.ten_dang_nhap if b.sinh_vien else "",
            b.diem, b.so_cau_dung, b.tong_so_cau,
            "Có" if b.nop_tre else "",
            b.thoi_gian_nop.strftime("%d/%m/%Y %H:%M") if b.thoi_gian_nop else "",
        ])

    ten_tep = f"BangDiem_De{d.id}.csv"
    # BOM de Excel hien dung tieng Viet
    noi_dung = "﻿" + bo_dem.getvalue()
    return Response(
        content=noi_dung.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ten_tep}"'},
    )


@app.get("/api/thong-ke/tong-quan")
def thong_ke_tong_quan(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                       db: Session = Depends(get_db)):
    """So lieu noi bo. Trang khach da co /api/cong-khai/tong-quan rieng,
    voi it con so hon, nen duong nay khong can mo cho nguoi la."""
    return {
        "so_nguoi_dung": db.query(func.count(NguoiDung.id)).scalar(),
        "so_mon_hoc": db.query(func.count(MonHoc.id)).scalar(),
        "so_cau_da_duyet": db.query(func.count(CauHoi.id)).filter(
            CauHoi.trang_thai == "da_duyet").scalar(),
        "so_cau_cho_duyet": db.query(func.count(CauHoi.id)).filter(
            CauHoi.trang_thai == "cho_duyet").scalar(),
        "so_cau_sinh_boi_ai": db.query(func.count(CauHoi.id)).filter(
            CauHoi.sinh_boi_ai.is_(True)).scalar(),
        "so_de_thi": db.query(func.count(DeThi.id)).scalar(),
        "so_luot_thi": db.query(func.count(BaiLam.id)).filter(
            BaiLam.da_nop.is_(True)).scalar(),
        "so_bao_cao_cho_xu_ly": db.query(func.count(BaoCaoCauHoi.id)).filter(
            BaoCaoCauHoi.da_xu_ly.is_(False)).scalar(),
        "so_tai_khoan_cho_kich_hoat": db.query(func.count(NguoiDung.id)).filter(
            NguoiDung.cho_kich_hoat.is_(True)).scalar(),
    }


@app.get("/api/thong-ke/cau-hoi-kho")
def cau_hoi_kho_nhat(nd: NguoiDung = Depends(yeu_cau_giang_vien),
                     db: Session = Depends(get_db)):
    """Câu hỏi có tỷ lệ trả lời đúng thấp nhất, để xem lại chất lượng đề."""
    ds = db.query(CauHoi).filter(
        CauHoi.so_lan_xuat_hien >= 3, CauHoi.trang_thai == "da_duyet"
    ).all()
    bang = []
    for c in ds:
        ty_le = round((c.so_lan_tra_loi_dung or 0) / c.so_lan_xuat_hien * 100)
        bang.append({
            "id": c.id, "noi_dung": c.noi_dung,
            "ten_chuong": c.chuong.ten_chuong if c.chuong else "",
            "do_kho_khai_bao": c.do_kho,
            "so_lan_xuat_hien": c.so_lan_xuat_hien,
            "ty_le_dung": ty_le,
        })
    bang.sort(key=lambda x: x["ty_le_dung"])
    return bang[:30]


@app.get("/api/bang-xep-hang")
def bang_xep_hang(nd: NguoiDung = Depends(nguoi_dung_hien_tai),
                  db: Session = Depends(get_db)):
    """Bang xep hang theo diem thuong. CHI nguoi da dang nhap xem duoc.

    Bang nay co ho ten, lop va diem trung binh cua tung sinh vien. Do la
    thong tin hoc tap ca nhan: trong truong thi binh thuong, nhung de mo
    cho ca Internet doc thi thanh chuyen khac. Nguoi ngoai khong co ly
    do gi phai biet ban X lop Y duoc trung binh bao nhieu diem.

    Tra ve ca so bai da lam va diem trung binh, khong chi diem thuong:
    chi mot con so diem thuong thi khong doc ra duoc gi - nguoi dung
    bang nay la ai, cham lam bai hay lam it ma diem cao.

    Co ca `id` de giao dien danh dau dung dong cua nguoi dang xem. Doi
    chieu bang HO TEN thi hai nguoi trung ten se cung duoc to sang, va
    ai de ten trong thi khop nham voi nguoi khac.
    """
    ds = db.query(NguoiDung).filter(
        NguoiDung.vai_tro == "sinh_vien", NguoiDung.khoa.is_(False)
    ).order_by(NguoiDung.diem_thuong.desc(),
               NguoiDung.so_cau_dong_gop.desc()).limit(20).all()
    if not ds:
        return []

    # Mot truy van cho ca bang thay vi mot truy van moi nguoi
    ma = [n.id for n in ds]
    thong_ke = dict()
    for sv_id, so_bai, diem_tb in db.query(
        BaiLam.sinh_vien_id,
        func.count(BaiLam.id),
        func.avg(BaiLam.diem),
    ).filter(
        BaiLam.sinh_vien_id.in_(ma), BaiLam.da_nop.is_(True)
    ).group_by(BaiLam.sinh_vien_id).all():
        thong_ke[sv_id] = (so_bai or 0, round(float(diem_tb or 0), 1))

    ket_qua = []
    for i, n in enumerate(ds, start=1):
        so_bai, diem_tb = thong_ke.get(n.id, (0, 0))
        ket_qua.append({
            "hang": i, "id": n.id,
            "ho_ten": n.ho_ten or n.ten_dang_nhap,
            "lop": n.lop or "",
            "diem_thuong": n.diem_thuong or 0,
            "so_cau_dong_gop": n.so_cau_dong_gop or 0,
            "so_bai_da_lam": so_bai,
            "diem_trung_binh": diem_tb,
        })
    return ket_qua


# ==================================================================
#                          QUẢN TRỊ
# ==================================================================
def tom_tat_quan_tri(n: NguoiDung):
    return {
        **tom_tat_nguoi_dung(n),
        "khoa": bool(n.khoa),
        "cho_kich_hoat": bool(n.cho_kich_hoat),
        "don_vi": n.don_vi or "",
        "ma_can_bo": n.ma_can_bo or "",
        "so_dien_thoai": n.so_dien_thoai or "",
        "nguoi_phe_chuan": n.nguoi_phe_chuan or "",
        "ngay_phe_chuan": n.ngay_phe_chuan.isoformat() if n.ngay_phe_chuan else None,
        "ly_do_tu_choi": n.ly_do_tu_choi or "",
        "khoa_dong_gop": bool(n.khoa_dong_gop),
        "khoa_bao_cao": bool(n.khoa_bao_cao),
        "ngay_tao": n.ngay_tao.isoformat() if n.ngay_tao else None,
    }


@app.get("/api/admin/nguoi-dung")
def ds_nguoi_dung(tu_khoa: str = "", vai_tro: str = None,
                  chi_cho_duyet: bool = False,
                  nd: NguoiDung = Depends(yeu_cau_admin),
                  db: Session = Depends(get_db)):
    q = db.query(NguoiDung)
    if tu_khoa.strip():
        mau = f"%{tu_khoa.strip()}%"
        q = q.filter(or_(
            NguoiDung.ho_ten.like(mau), NguoiDung.ten_dang_nhap.like(mau),
            NguoiDung.email.like(mau),
        ))
    if vai_tro:
        q = q.filter(NguoiDung.vai_tro == vai_tro)
    if chi_cho_duyet:
        q = q.filter(NguoiDung.cho_kich_hoat.is_(True))
    return [tom_tat_quan_tri(n) for n in
            q.order_by(NguoiDung.cho_kich_hoat.desc(), NguoiDung.id).all()]


@app.post("/api/admin/nguoi-dung")
def tao_nguoi_dung(du_lieu: schemas.TaoNguoiDungIn,
                   nd: NguoiDung = Depends(yeu_cau_admin),
                   db: Session = Depends(get_db)):
    """Quan tri tao tai khoan truc tiep, dung duoc ngay.

    Day la duong hop phap duy nhat de co mot tai khoan giang vien ma
    khong qua buoc phe chuan: chinh quan tri da dung ten minh tao ra no.
    """
    trung = db.query(NguoiDung).filter(
        NguoiDung.ten_dang_nhap == du_lieu.ten_dang_nhap
    ).first()
    if trung:
        raise HTTPException(400, "Tên đăng nhập đã tồn tại")
    muoi = tao_muoi()
    moi = NguoiDung(
        ten_dang_nhap=du_lieu.ten_dang_nhap,
        mat_khau_hash=bam_mat_khau(du_lieu.mat_khau, muoi),
        muoi=muoi,
        ho_ten=du_lieu.ho_ten.strip(),
        email=du_lieu.email.strip(),
        vai_tro=du_lieu.vai_tro,
        cho_kich_hoat=False,
        don_vi=du_lieu.don_vi.strip(),
        so_dien_thoai=du_lieu.so_dien_thoai.strip(),
        nguoi_phe_chuan=nd.ten_dang_nhap,
        ngay_phe_chuan=datetime.utcnow(),
    )
    db.add(moi)
    db.commit()
    db.refresh(moi)
    return {"thong_bao": f"Đã tạo tài khoản {moi.ten_dang_nhap}",
            "nguoi_dung": tom_tat_quan_tri(moi)}


# Ten dang nhap cua tai khoan quan tri goc. Tai khoan nay khong ai ha
# quyen, khoa hay tu choi duoc - ke ca mot admin khac. Neu khong co lop
# bao ve nay, chi can mot tai khoan admin bi chiem la ke tan cong ha
# quyen tat ca admin con lai va chiem tron he thong.
ADMIN_GOC = os.environ.get("ADMIN_TEN_DANG_NHAP", "admin").strip().lower()


def bao_ve_quan_tri(db: Session, n: NguoiDung, viec: str):
    """Chan moi thao tac co the lam he thong mat quyen quan tri.

    Ba lop:
      1. Tai khoan quan tri goc la bat kha xam pham.
      2. Khong duoc ha quyen hay khoa admin cuoi cung con hoat dong.
      3. (Kiem o tung diem cuoi) khong tu thao tac len chinh minh.
    """
    if n.ten_dang_nhap == ADMIN_GOC:
        raise HTTPException(
            403, f"Không thể {viec} tài khoản quản trị gốc. Đây là tài khoản "
                 "bảo đảm hệ thống luôn có người quản trị.")

    if n.vai_tro != "admin":
        return
    con_lai = (db.query(NguoiDung)
               .filter(NguoiDung.vai_tro == "admin",
                       NguoiDung.khoa.is_(False),
                       NguoiDung.id != n.id).count())
    if con_lai == 0:
        raise HTTPException(
            400, f"Không thể {viec} quản trị viên cuối cùng đang hoạt động. "
                 "Hãy chỉ định một quản trị viên khác trước.")


@app.post("/api/admin/nguoi-dung/{nguoi_dung_id}/tu-choi")
def tu_choi_tai_khoan(nguoi_dung_id: int, du_lieu: schemas.TuChoiTaiKhoanIn,
                      nd: NguoiDung = Depends(yeu_cau_admin),
                      db: Session = Depends(get_db)):
    """Tu choi mot don xin quyen giang vien.

    Tai khoan khong bi xoa de con dau vet ai da xin va bi tu choi vi sao,
    nhung bi ha ve vai tro sinh vien va khoa lai.
    """
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    bao_ve_quan_tri(db, n, "từ chối")
    if not n.cho_kich_hoat:
        raise HTTPException(400, "Tài khoản này không có đơn nào đang chờ")
    n.cho_kich_hoat = False
    n.vai_tro = "sinh_vien"
    n.khoa = True
    n.ly_do_tu_choi = du_lieu.ly_do.strip()
    n.nguoi_phe_chuan = nd.ten_dang_nhap
    n.ngay_phe_chuan = datetime.utcnow()
    db.query(PhienDangNhap).filter(
        PhienDangNhap.nguoi_dung_id == n.id
    ).delete(synchronize_session=False)
    db.commit()
    return {"thong_bao": f"Đã từ chối đơn của {n.ten_dang_nhap}"}


@app.post("/api/admin/nguoi-dung/{nguoi_dung_id}/khoa")
def khoa_mo_tai_khoan(nguoi_dung_id: int,
                      nd: NguoiDung = Depends(yeu_cau_admin),
                      db: Session = Depends(get_db)):
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    if n.id == nd.id:
        raise HTTPException(400, "Không thể tự khóa tài khoản của mình")
    if not n.khoa:                      # chi kiem khi dang di KHOA lai
        bao_ve_quan_tri(db, n, "khóa")
    n.khoa = not n.khoa
    if n.khoa:
        db.query(PhienDangNhap).filter(
            PhienDangNhap.nguoi_dung_id == n.id
        ).delete(synchronize_session=False)
    db.commit()
    return {"khoa": n.khoa,
            "thong_bao": "Đã khóa tài khoản" if n.khoa else "Đã mở khóa tài khoản"}


@app.post("/api/admin/nguoi-dung/{nguoi_dung_id}/kich-hoat")
def kich_hoat_tai_khoan(nguoi_dung_id: int,
                        nd: NguoiDung = Depends(yeu_cau_admin),
                        db: Session = Depends(get_db)):
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    if not n.cho_kich_hoat:
        raise HTTPException(400, "Tài khoản này không ở trạng thái chờ phê chuẩn")
    n.cho_kich_hoat = False
    n.ly_do_tu_choi = ""
    n.nguoi_phe_chuan = nd.ten_dang_nhap
    n.ngay_phe_chuan = datetime.utcnow()
    db.commit()
    return {"thong_bao": f"Đã phê chuẩn tài khoản {n.ten_dang_nhap}"}


@app.put("/api/admin/nguoi-dung/{nguoi_dung_id}/vai-tro")
def doi_vai_tro(nguoi_dung_id: int, du_lieu: schemas.VaiTroIn,
                nd: NguoiDung = Depends(yeu_cau_admin),
                db: Session = Depends(get_db)):
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    if n.id == nd.id:
        raise HTTPException(400, "Không thể tự đổi vai trò của mình")
    if du_lieu.vai_tro != "admin":      # chi kiem khi dang HA quyen
        bao_ve_quan_tri(db, n, "hạ quyền")
    n.vai_tro = du_lieu.vai_tro
    n.cho_kich_hoat = False
    n.nguoi_phe_chuan = nd.ten_dang_nhap
    n.ngay_phe_chuan = datetime.utcnow()
    db.query(PhienDangNhap).filter(
        PhienDangNhap.nguoi_dung_id == n.id
    ).delete(synchronize_session=False)
    db.commit()
    return {"thong_bao": f"Đã đổi vai trò thành {du_lieu.vai_tro}"}


@app.post("/api/admin/nguoi-dung/{nguoi_dung_id}/dat-lai-mat-khau")
def dat_lai_mat_khau(nguoi_dung_id: int, du_lieu: schemas.DatLaiMatKhauIn,
                     nd: NguoiDung = Depends(yeu_cau_admin),
                     db: Session = Depends(get_db)):
    """Quan tri dat mat khau moi cho nguoi da quen mat khau.

    Hai rang buoc:
      1. Khong dung duoc len tai khoan quan tri goc. Neu dung duoc thi
         bat ky quan tri nao cung chiem duoc tai khoan cao nhat, va moi
         bao ve dat len tai khoan do thanh vo nghia.
      2. Khong tu dat lai cho chinh minh o day - viec do da co muc Doi
         mat khau, co kiem mat khau cu.
    Dat xong thi moi phien dang nhap cua nguoi do bi thu hoi: neu ho bi
    chiem tai khoan, ke chiem bi day ra ngay.
    """
    n = lay_hoac_bao_loi(db, NguoiDung, nguoi_dung_id, "người dùng")
    if n.id == nd.id:
        raise HTTPException(
            400, "Hãy dùng mục Đổi mật khẩu để đổi mật khẩu của chính bạn")
    if n.ten_dang_nhap == ADMIN_GOC:
        raise HTTPException(
            403, "Không thể đặt lại mật khẩu của tài khoản quản trị gốc.")

    n.muoi = tao_muoi()
    n.mat_khau_hash = bam_mat_khau(du_lieu.mat_khau_moi, n.muoi)
    db.query(PhienDangNhap).filter(
        PhienDangNhap.nguoi_dung_id == n.id
    ).delete(synchronize_session=False)
    # Danh dau moi don cua nguoi nay la da xu ly
    db.query(YeuCauDatLaiMatKhau).filter(
        YeuCauDatLaiMatKhau.ten_dang_nhap == n.ten_dang_nhap,
        YeuCauDatLaiMatKhau.da_xu_ly.is_(False),
    ).update({"da_xu_ly": True, "nguoi_xu_ly": nd.ten_dang_nhap,
              "ngay_xu_ly": datetime.utcnow()},
             synchronize_session=False)
    db.commit()
    return {"thong_bao": f"Đã đặt mật khẩu mới cho {n.ten_dang_nhap}. "
                         "Mọi phiên đăng nhập cũ của tài khoản này đã bị thu hồi."}


@app.get("/api/admin/don-quen-mat-khau")
def ds_don_quen_mat_khau(da_xu_ly: bool = False,
                         nd: NguoiDung = Depends(yeu_cau_admin),
                         db: Session = Depends(get_db)):
    ds = (db.query(YeuCauDatLaiMatKhau)
          .filter(YeuCauDatLaiMatKhau.da_xu_ly.is_(da_xu_ly))
          .order_by(YeuCauDatLaiMatKhau.ngay_tao.desc()).limit(50).all())
    ket_qua = []
    for d in ds:
        n = db.query(NguoiDung).filter(
            NguoiDung.ten_dang_nhap == d.ten_dang_nhap).first()
        ket_qua.append({
            "id": d.id,
            "ten_dang_nhap": d.ten_dang_nhap,
            "nguoi_dung_id": n.id if n else None,
            "ho_ten": n.ho_ten if n else "",
            "lien_he": d.lien_he or "",
            "loi_nhan": d.loi_nhan or "",
            "da_xu_ly": bool(d.da_xu_ly),
            "nguoi_xu_ly": d.nguoi_xu_ly or "",
            "ngay_tao": d.ngay_tao.isoformat() if d.ngay_tao else None,
        })
    return ket_qua


@app.post("/api/admin/don-quen-mat-khau/{don_id}/bo-qua")
def bo_qua_don_quen_mat_khau(don_id: int,
                             nd: NguoiDung = Depends(yeu_cau_admin),
                             db: Session = Depends(get_db)):
    d = lay_hoac_bao_loi(db, YeuCauDatLaiMatKhau, don_id, "đơn")
    d.da_xu_ly = True
    d.nguoi_xu_ly = nd.ten_dang_nhap
    d.ngay_xu_ly = datetime.utcnow()
    db.commit()
    return {"thong_bao": "Đã bỏ qua đơn này"}


@app.get("/api/admin/suc-khoe")
def suc_khoe_he_thong(nd: NguoiDung = Depends(yeu_cau_admin),
                      db: Session = Depends(get_db)):
    """Tinh trang van hanh, chi danh cho quan tri vien.

    Day la nhung con so giang vien khong can va khong nen thay: phien
    dang nhap dang mo, so lan dang nhap sai, han muc AI chung con lai.
    Co no thi bang dieu khien cua admin khac han bang cua giang vien,
    thay vi hai vai tro nhin chung mot man hinh.
    """
    gio_qua = datetime.utcnow() - timedelta(hours=24)
    ngay_qua = datetime.utcnow() - timedelta(days=1)

    sai = (db.query(LanDangNhap)
           .filter(LanDangNhap.ngay_gio >= gio_qua,
                   LanDangNhap.thanh_cong.is_(False)).count())
    thanh_cong = (db.query(LanDangNhap)
                  .filter(LanDangNhap.ngay_gio >= gio_qua,
                          LanDangNhap.thanh_cong.is_(True)).count())
    da_dung_ai = (db.query(LuotDungAI)
                  .filter(LuotDungAI.ngay_gio >= ngay_qua).count())

    return {
        "che_do_ai": ai_service.che_do_hien_tai(),
        "mo_hinh_ai": ai_service.mo_hinh_hien_tai(),
        "danh_sach_mo_hinh": ai_service.danh_sach_mo_hinh(),
        "cat_giu_khoa_duoc": co_the_luu_khoa(),
        "phien_dang_mo": db.query(PhienDangNhap).filter(
            PhienDangNhap.ngay_het_han > datetime.utcnow()).count(),
        "dang_nhap_thanh_cong_24h": thanh_cong,
        "dang_nhap_sai_24h": sai,
        "luot_ai_hom_nay": da_dung_ai,
        "han_muc_ai_con": max(0, GIOI_HAN_CHUNG_MOI_NGAY - da_dung_ai),
        "han_muc_ai_tong": GIOI_HAN_CHUNG_MOI_NGAY,
        "nguoi_co_khoa_rieng": db.query(NguoiDung).filter(
            NguoiDung.khoa_ai_ma_hoa != "",
            NguoiDung.khoa_ai_ma_hoa.isnot(None)).count(),
        "tai_khoan_bi_khoa": db.query(NguoiDung).filter(
            NguoiDung.khoa.is_(True)).count(),
        "don_quen_mat_khau": db.query(YeuCauDatLaiMatKhau).filter(
            YeuCauDatLaiMatKhau.da_xu_ly.is_(False)).count(),
        "co_so_du_lieu": "PostgreSQL" if not LA_SQLITE else "SQLite",
        "che_do_chay": "thật" if CHE_DO_THAT else "phát triển",
    }


@app.post("/api/admin/don-dep")
def don_dep(nd: NguoiDung = Depends(yeu_cau_admin),
            db: Session = Depends(get_db)):
    """Xóa bài làm bỏ dở quá hạn và phiên đăng nhập hết hiệu lực."""
    moc = datetime.utcnow() - timedelta(hours=6)
    bai_rac = db.query(BaiLam).filter(
        BaiLam.da_nop.is_(False), BaiLam.thoi_gian_bat_dau < moc
    ).all()
    so_bai = len(bai_rac)
    for b in bai_rac:
        db.delete(b)
    so_phien = db.query(PhienDangNhap).filter(
        PhienDangNhap.ngay_het_han < datetime.utcnow()
    ).delete(synchronize_session=False)
    db.commit()
    return {
        "thong_bao": f"Đã dọn {so_bai} bài làm bỏ dở và {so_phien} phiên hết hạn",
        "so_bai_lam": so_bai, "so_phien": so_phien,
    }


# ==================================================================
#                         GIAO DIỆN
# ==================================================================
if os.path.isdir(THU_MUC_WEB):
    # Giu /static cho tuong thich voi duong dan cu.
    app.mount("/static", StaticFiles(directory=THU_MUC_WEB), name="static")

    @app.get("/")
    def trang_chu():
        return FileResponse(os.path.join(THU_MUC_WEB, "index.html"))

    # Giao dien dung duong dan tuong doi (style.css, app.js) de con mang
    # len Vercel chay doc lap duoc. Khi FastAPI phuc vu luon giao dien
    # thi phai tra duoc nhung tep do ngay o goc ten mien.
    @app.get("/{ten_tep:path}", include_in_schema=False)
    def tep_giao_dien(ten_tep: str):
        # Khong de duong dan tro ra ngoai thu muc frontend: ".." hay
        # duong dan tuyet doi deu bi tu choi truoc khi cham vao o dia.
        if not ten_tep or ten_tep.startswith("/") or ".." in ten_tep:
            raise HTTPException(404, "Không tìm thấy")
        duong = os.path.normpath(os.path.join(THU_MUC_WEB, ten_tep))
        if not duong.startswith(THU_MUC_WEB + os.sep):
            raise HTTPException(404, "Không tìm thấy")
        if not os.path.isfile(duong):
            raise HTTPException(404, "Không tìm thấy")
        return FileResponse(duong)
