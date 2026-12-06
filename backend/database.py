"""Cau hinh ket noi co so du lieu va tu dong bo sung cot moi.

Mac dinh dung SQLite trong mot tep, de chay thu tren may ca nhan khong
phai cai dat gi them. Khi trien khai that cho nhieu nguoi dung, dat bien
moi truong DATABASE_URL tro toi PostgreSQL:

    DATABASE_URL=postgresql+psycopg2://nguoi_dung:mat_khau@may_chu:5432/ten_db

Toan bo truy van trong du an deu viet bang SQLAlchemy ORM chu khong phai
SQL tho, nen doi he quan tri chi can doi dong dia chi nay.
"""
import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "onthi.db")
DATABASE_URL = os.environ.get("DATABASE_URL") or f"sqlite:///{DB_PATH}"

# Render, Heroku va vai nha cung cap khac tra dia chi bat dau bang
# "postgres://". SQLAlchemy 2.0 khong con nhan dang nay va bao loi ngay
# luc khoi dong, rat kho hieu neu khong biet truoc. Doi sang dang chuan
# o day de nguoi trien khai khong phai sua tay dia chi ma nha cung cap
# tu sinh ra.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://",
                                        "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://",
                                        "postgresql+psycopg2://", 1)

LA_SQLITE = DATABASE_URL.startswith("sqlite")

# check_same_thread chi co y nghia voi SQLite. Voi PostgreSQL thi thay
# bang pool_pre_ping de tu phat hien va thay the ket noi da bi may chu
# dong - chuyen thuong gap khi may chu CSDL o xa va may nho roi.
if LA_SQLITE:
    engine = create_engine(DATABASE_URL,
                           connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=1800)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Cac cot duoc them o phien ban sau. Khi nguoi dung cap nhat ma nguon ma
# van giu tep onthi.db cu, ham duoi day tu them cot con thieu de khong
# phai xoa du lieu lam lai tu dau.
#   SAI  = kieu logic dung chung cho ca hai he quan tri. SQLite khong co
#          kieu boolean that nen viet 0, con PostgreSQL bat buoc FALSE.
#   NGAY = SQLite goi la DATETIME, PostgreSQL goi la TIMESTAMP.
SAI = "BOOLEAN DEFAULT 0" if LA_SQLITE else "BOOLEAN DEFAULT FALSE"
NGAY = "DATETIME" if LA_SQLITE else "TIMESTAMP"

COT_BO_SUNG = {
    "nguoi_dung": [
        ("cho_kich_hoat", SAI),
        ("don_vi", "VARCHAR(150) DEFAULT ''"),
        ("ma_can_bo", "VARCHAR(40) DEFAULT ''"),
        ("nguoi_phe_chuan", "VARCHAR(50) DEFAULT ''"),
        ("ngay_phe_chuan", NGAY),
        ("ly_do_tu_choi", "VARCHAR(300) DEFAULT ''"),
        ("khoa_ai_ma_hoa", "TEXT DEFAULT ''"),
        ("khoa_ai_mat_na", "VARCHAR(40) DEFAULT ''"),
        ("so_dien_thoai", "VARCHAR(20) DEFAULT ''"),
        ("ma_sinh_vien", "VARCHAR(30) DEFAULT ''"),
        ("lop", "VARCHAR(50) DEFAULT ''"),
        ("nganh", "VARCHAR(100) DEFAULT ''"),
        ("ip_dang_ky", "VARCHAR(60) DEFAULT ''"),
        ("khoa_dong_gop", SAI),
        ("so_cau_bi_tu_choi", "INTEGER DEFAULT 0"),
        ("khoa_bao_cao", SAI),
        ("so_bao_cao_bi_bo_qua", "INTEGER DEFAULT 0"),
    ],
    "phien_dang_nhap": [("ngay_het_han", NGAY)],
    "cau_hoi": [("da_cong_diem", SAI),
                ("khoa_trung", "VARCHAR(64) DEFAULT ''"),
                ("nghi_trung_id", "INTEGER"),
                ("do_giong", "INTEGER DEFAULT 0")],
    "bai_lam": [("han_nop", NGAY), ("nop_tre", SAI)],
    "de_thi": [("kieu_chon", "VARCHAR(20) DEFAULT 'ngau_nhien'")],
}


def nang_cap_cau_truc():
    """Them cac cot con thieu vao CSDL dang co, khong lam mat du lieu."""
    kiem_tra = inspect(engine)
    bang_hien_co = set(kiem_tra.get_table_names())
    with engine.begin() as ket_noi:
        for ten_bang, cac_cot in COT_BO_SUNG.items():
            if ten_bang not in bang_hien_co:
                continue
            dang_co = {c["name"] for c in kiem_tra.get_columns(ten_bang)}
            for ten_cot, kieu in cac_cot:
                if ten_cot not in dang_co:
                    ket_noi.execute(text(
                        f"ALTER TABLE {ten_bang} ADD COLUMN {ten_cot} {kieu}"
                    ))
