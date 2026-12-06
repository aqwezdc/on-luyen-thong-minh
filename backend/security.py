"""Bam mat khau va xac thuc phien dang nhap."""
import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import SO_GIO_PHIEN, NguoiDung, PhienDangNhap

VONG_LAP = 120_000


def tao_muoi() -> str:
    return secrets.token_hex(16)


def bam_mat_khau(mat_khau: str, muoi: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", mat_khau.encode("utf-8"), muoi.encode("utf-8"), VONG_LAP
    ).hex()


def kiem_tra_mat_khau(mat_khau: str, muoi: str, hash_luu: str) -> bool:
    return secrets.compare_digest(bam_mat_khau(mat_khau, muoi), hash_luu)


def tao_token() -> str:
    return secrets.token_urlsafe(32)


def han_phien() -> datetime:
    return datetime.utcnow() + timedelta(hours=SO_GIO_PHIEN)


def nguoi_dung_hien_tai(
    authorization: str = Header(default=""),
    db: Session = Depends(get_db),
) -> NguoiDung:
    token = authorization.replace("Bearer ", "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Bạn chưa đăng nhập")

    phien = db.query(PhienDangNhap).filter(PhienDangNhap.token == token).first()
    if not phien:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập không hợp lệ")

    # Phien het han thi xoa luon cho sach CSDL
    if phien.ngay_het_han and phien.ngay_het_han < datetime.utcnow():
        db.delete(phien)
        db.commit()
        raise HTTPException(
            status_code=401, detail="Phiên đăng nhập đã hết hạn, mời đăng nhập lại"
        )

    nd = phien.nguoi_dung
    if nd.khoa:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa")
    if nd.cho_kich_hoat:
        raise HTTPException(
            status_code=403,
            detail="Tài khoản đang chờ quản trị viên kích hoạt",
        )
    return nd


def yeu_cau_giang_vien(nd: NguoiDung = Depends(nguoi_dung_hien_tai)) -> NguoiDung:
    if nd.vai_tro not in ("giang_vien", "admin"):
        raise HTTPException(
            status_code=403, detail="Chức năng này chỉ dành cho giảng viên"
        )
    return nd


def yeu_cau_admin(nd: NguoiDung = Depends(nguoi_dung_hien_tai)) -> NguoiDung:
    if nd.vai_tro != "admin":
        raise HTTPException(
            status_code=403, detail="Chức năng này chỉ dành cho quản trị viên"
        )
    return nd


# ==================================================================
#   CAT GIU KHOA API CUA NGUOI DUNG
#
#   Nguoi dung co the tu dan khoa Gemini cua ho vao. Khoa do la tai san
#   cua ho: lo ra la nguoi khac tieu het han muc, tham chi phat sinh chi
#   phi. Vi vay khoa KHONG BAO GIO duoc luu tho trong co so du lieu, va
#   cung khong bao gio duoc tra nguoc ve trinh duyet.
# ==================================================================
import base64 as _b64
import hashlib as _hashlib
import os as _os

from cryptography.fernet import Fernet, InvalidToken


def _lay_khoa_ma_hoa():
    """Sinh khoa Fernet tu bien moi truong KHOA_MA_HOA.

    Khong co bien nay thi tra ve None, va he thong se TU CHOI luu khoa
    cua nguoi dung. Day la chu y: thieu cau hinh thi tu choi han, chu
    khong am tham luu tho - mat an toan ma nguoi dung khong he biet thi
    nguy hiem hon la bao loi.
    """
    bi_mat = _os.environ.get("KHOA_MA_HOA", "").strip()
    if not bi_mat:
        return None
    # Fernet doi khoa 32 byte ma hoa base64. Bam chuoi bi mat cua nguoi
    # quan tri de ra dung do dai do.
    bam = _hashlib.sha256(bi_mat.encode()).digest()
    return Fernet(_b64.urlsafe_b64encode(bam))


def co_the_luu_khoa() -> bool:
    return _lay_khoa_ma_hoa() is not None


def ma_hoa_khoa(khoa_tho: str) -> str:
    may = _lay_khoa_ma_hoa()
    if may is None:
        raise ValueError(
            "Máy chủ chưa đặt biến KHOA_MA_HOA nên chưa thể cất giữ khóa an "
            "toàn. Hãy báo quản trị viên bổ sung biến này vào tệp .env.")
    return may.encrypt(khoa_tho.encode()).decode()


def giai_ma_khoa(da_ma_hoa: str):
    """Tra ve khoa tho, hoac None neu khong giai ma duoc.

    Giai ma that bai thuong do KHOA_MA_HOA bi doi sau khi da luu. Khi do
    tra ve None de he thong quay sang dung khoa chung, thay vi lam hong
    ca luot hoi cua nguoi dung.
    """
    may = _lay_khoa_ma_hoa()
    if may is None or not da_ma_hoa:
        return None
    try:
        return may.decrypt(da_ma_hoa.encode()).decode()
    except (InvalidToken, ValueError):
        return None


def che_khoa(khoa_tho: str) -> str:
    """Dang rut gon de hien cho nguoi dung tu nhan ra khoa cua minh."""
    khoa_tho = (khoa_tho or "").strip()
    if len(khoa_tho) <= 8:
        return "••••"
    return khoa_tho[:4] + "…" + khoa_tho[-4:]
