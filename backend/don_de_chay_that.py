"""Don co so du lieu de bat dau chay THAT.

Chay:  py -3.11 don_de_chay_that.py

GIU LAI:
  - Mon hoc va chuong
  - Cau hoi DA DUYET (kem nguon va giay phep), nhung dat lai moi bo dem
    thong ke ve 0 de so lieu tren web la so lieu that cua nguoi dung that

XOA SACH:
  - Toan bo tai khoan cu, ke ca cac tai khoan mau trong ma nguon
  - Cau hoi dang cho duyet va cau da bi tu choi (ban nhap)
  - De thi, bai lam, diem, nhat ky diem, bao cao
  - Bo nho cau tra loi AI, lich su tro giang, luot dung AI
  - Phien dang nhap, nhat ky dang nhap, don quen mat khau

TAO MOI:
  - Mot tai khoan quan tri, mot giang vien va mot sinh vien de demo,
    moi tai khoan mot mat khau ngau nhien manh, in ra mot lan duy nhat.

Cong cu nay XOA DU LIEU VA KHONG HOAN TAC DUOC, nen no bat go dung mot
cau de xac nhan truoc khi lam gi.
"""
import os
import secrets
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, SessionLocal, engine  # noqa: E402
from models import (  # noqa: E402
    BaiLam, BaoCaoCauHoi, CauHoi, CauHoiDeThi, ChiTietBaiLam, Chuong, DeThi,
    LanDangNhap, LichSuTroGiang, LuotDungAI, NguoiDung, NhatKyDiem,
    MonHoc, PhienDangNhap, TraLoiAI, YeuCauDatLaiMatKhau,
)
from security import bam_mat_khau, tao_muoi  # noqa: E402

XAC_NHAN = "XOA HET"


def mat_khau_manh(do_dai=16):
    """Mat khau ngau nhien, bo cac ky tu de nhin nham khi doc tren man hinh.

    Bo 0/O va 1/l/I: nguoi dung se phai GO LAI mat khau nay bang tay, va
    mot ky tu nhin nham la mot lan dang nhap that bai khong hieu vi sao.
    """
    bang = (string.ascii_lowercase + string.ascii_uppercase
            + string.digits + "@#%+=?")
    for bo in "0O1lI":
        bang = bang.replace(bo, "")
    return "".join(secrets.choice(bang) for _ in range(do_dai))


def dem(db):
    return {
        "nguoi dung": db.query(NguoiDung).count(),
        "mon hoc": db.query(MonHoc).count(),
        "chuong": db.query(Chuong).count(),
        "cau hoi da duyet": db.query(CauHoi).filter(
            CauHoi.trang_thai == "da_duyet").count(),
        "cau hoi khac": db.query(CauHoi).filter(
            CauHoi.trang_thai != "da_duyet").count(),
        "de thi": db.query(DeThi).count(),
        "bai lam": db.query(BaiLam).count(),
        "bao cao": db.query(BaoCaoCauHoi).count(),
        "bo nho AI": db.query(TraLoiAI).count(),
        "lich su tro giang": db.query(LichSuTroGiang).count(),
    }


def in_bang(tieu_de, so):
    print(f"\n  {tieu_de}")
    for k, v in so.items():
        if v is not None:
            print(f"    {k:22} {v}")


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        print("=" * 64)
        print("  DON CO SO DU LIEU DE BAT DAU CHAY THAT")
        print("=" * 64)
        in_bang("Dang co:", dem(db))

        print("\n  Se GIU: mon hoc, chuong, cau hoi da duyet.")
        print("  Se XOA: moi tai khoan, de thi, bai lam, diem, bao cao,")
        print("          cau cho duyet / bi tu choi, bo nho AI, lich su.")
        print("\n  KHONG HOAN TAC DUOC.")
        tra_loi = input(f'\n  Go "{XAC_NHAN}" de dong y, Enter de thoi: ')
        if tra_loi.strip() != XAC_NHAN:
            print("\n  Da huy, khong thay doi gi.\n")
            return 1

        # --- 1. Xoa theo dung thu tu de khong vuong khoa ngoai ---------
        print("\n  Dang xoa...")
        for bang in (ChiTietBaiLam, BaiLam, CauHoiDeThi, DeThi, BaoCaoCauHoi,
                     NhatKyDiem, LichSuTroGiang, LuotDungAI, TraLoiAI,
                     PhienDangNhap, LanDangNhap, YeuCauDatLaiMatKhau):
            so = db.query(bang).delete(synchronize_session=False)
            print(f"    {bang.__tablename__:26} xoa {so}")
        db.commit()

        # Cau hoi chua duyet va cau bi tu choi: day la ban nhap, khong
        # nen mang len ban chay that.
        so = (db.query(CauHoi).filter(CauHoi.trang_thai != "da_duyet")
              .delete(synchronize_session=False))
        print(f"    cau hoi chua duyet         xoa {so}")
        db.commit()

        # --- 2. Dat lai bo dem thong ke tren cau hoi con lai -----------
        # Giu noi dung cau hoi nhung KHONG giu so lieu cu: "cau nay 120
        # luot tra loi, 30% dung" ma thuc ra la do bo kiem thu chay thi
        # la con so noi doi voi nguoi xem.
        so_dat_lai = 0
        for ch in db.query(CauHoi).all():
            ch.so_lan_xuat_hien = 0
            ch.so_lan_tra_loi_dung = 0
            ch.so_lan_bi_bao_cao = 0
            ch.da_cong_diem = False
            ch.nguoi_dong_gop_id = None     # chu cu sap bi xoa
            so_dat_lai += 1
        db.commit()
        print(f"    dat lai thong ke cho       {so_dat_lai} cau hoi")

        # --- 3. Xoa moi tai khoan ---------------------------------------
        so = db.query(NguoiDung).delete(synchronize_session=False)
        db.commit()
        print(f"    nguoi dung                 xoa {so}")

        # --- 4. Tao lai ba tai khoan -----------------------------------
        tao = []
        for ten, ho_ten, vai_tro in (
            (os.environ.get("ADMIN_TEN_DANG_NHAP", "admin").strip() or "admin",
             "Quản trị hệ thống", "admin"),
            ("giangvien", "Giảng viên demo", "giang_vien"),
            ("sinhvien", "Sinh viên demo", "sinh_vien"),
        ):
            # Quan tri co the tu dat mat khau qua bien moi truong; hai tai
            # khoan demo thi luon la mat khau ngau nhien.
            mk = os.environ.get("ADMIN_MAT_KHAU", "").strip() \
                if vai_tro == "admin" else ""
            if len(mk) < 10:
                mk = mat_khau_manh()
            muoi = tao_muoi()
            db.add(NguoiDung(ten_dang_nhap=ten, ho_ten=ho_ten,
                             mat_khau_hash=bam_mat_khau(mk, muoi), muoi=muoi,
                             vai_tro=vai_tro, cho_kich_hoat=False))
            tao.append((ten, mk, vai_tro))
        db.commit()

        # Cau hoi dang khong co chu; gan cho giang vien demo de giao dien
        # khong hien o trong o cot "Nguoi dong gop".
        gv = db.query(NguoiDung).filter(
            NguoiDung.ten_dang_nhap == "giangvien").first()
        if gv:
            db.query(CauHoi).update({CauHoi.nguoi_dong_gop_id: gv.id},
                                    synchronize_session=False)
            db.commit()

        in_bang("Con lai:", dem(db))
        print("\n" + "=" * 64)
        print("  BA TAI KHOAN MOI - CHEP LAI NGAY, KHONG IN LAI LAN NAO NUA")
        print("=" * 64)
        for ten, mk, vai_tro in tao:
            print(f"    {vai_tro:12} {ten:12} {mk}")
        print("=" * 64)
        print("  Doi mat khau sau lan dang nhap dau neu ban muon de nho hon.")
        print("  Dung gui ba dong tren qua tin nhan cong khai.\n")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
