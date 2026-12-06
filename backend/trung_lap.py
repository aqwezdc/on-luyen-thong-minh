"""Phat hien cau hoi trung lap truoc khi no toi tay giang vien.

Vi sao can: mot tram nguoi cung dong gop thi hang cho se day nhung cau
hoi ve cung mot y, chi khac vai chu. Giang vien doc het so do vua mat
thi gio vua de lot - hai nguoi duyet song song con co the duyet nham
ca hai ban cua cung mot cau.

Cach lam chia hai muc, co chu dich:

  1. TRUNG HET  -> huy ngay, khong lam phien ai. "Trung het" o day tinh
     tren noi dung DA CHUAN HOA, nen doi hoa thuong, thua khoang trang
     hay dau cham cuoi cau deu bi bat.

  2. GAN GIONG  -> van vao hang cho nhung co danh dau, kem ma cau giong
     nhat de giang vien dat canh nhau ma doi chieu. KHONG tu huy, vi
     hai cau cung chu de nhung hoi hai thu khac nhau van co the giong
     nhau toi tam muoi phan tram - tu huy la giet nham cau tot.

Toan bo chay bang thuat toan, khong goi mo hinh: nguoi gui bam xong la
biet ket qua ngay, khong ton luot AI nao, va mat mang van chay.
"""
import hashlib
import re
import unicodedata
from difflib import SequenceMatcher

# KHONG co nguong "giong bao nhieu thi tu huy". Chi cau trung HET sau
# khi chuan hoa moi bi huy, va phep do la so sanh ma bam chu khong phai
# do phan tram. Ly do: hai cau khac han nhau van co the giong nhau toi
# chin muoi bay phan tram neu chung chi khac mot tu - "Dieu 609" va
# "Dieu 610" la hai cau hoi khac nhau hoan toan. Tu huy theo phan tram
# la giet nham cau tot, ma cau tot bi giet thi khong ai biet ma cuu.
#
# Giong tu muc nay tro len thi danh dau de giang vien doi chieu.
NGUONG_NGHI_CAO = 0.90
# Giong tu muc nay thi danh dau de giang vien xem lai.
NGUONG_NGHI = 0.70
# Chi so sanh ky voi nhung cau da qua duoc phep loc tho nay, de khong
# phai chay SequenceMatcher voi ca ngan hang.
NGUONG_LOC_THO = 0.45

BO_DAU_CAU = re.compile(r"[^\w\s]", re.UNICODE)
NHIEU_TRANG = re.compile(r"\s+")


def chuan_hoa(chu: str) -> str:
    """Dua mot cau ve dang so sanh duoc.

    Bo hoa thuong, dau cau va khoang trang thua. KHONG bo dau tieng
    Viet: "co" va "cho" la hai tu khac nhau, bo dau di thi hai cau khac
    han nhau co the bi coi la mot.
    """
    chu = unicodedata.normalize("NFC", (chu or "").strip().lower())
    chu = BO_DAU_CAU.sub(" ", chu)
    return NHIEU_TRANG.sub(" ", chu).strip()


def ma_bam(chu: str) -> str:
    return hashlib.sha256(chuan_hoa(chu).encode("utf-8")).hexdigest()


def _bo_tu(chu: str) -> set:
    return set(chuan_hoa(chu).split())


def do_giong(a: str, b: str) -> float:
    """Muc do giong nhau giua hai cau, tu 0 den 1."""
    ca, cb = chuan_hoa(a), chuan_hoa(b)
    if not ca or not cb:
        return 0.0
    if ca == cb:
        return 1.0
    return SequenceMatcher(None, ca, cb).ratio()


def tim_cau_giong(noi_dung: str, kho) -> tuple:
    """Tim cau giong nhat trong kho.

    kho la danh sach (ma_cau, noi_dung). Tra ve (ma_cau, do_giong) hoac
    (None, 0.0). Loc tho bang ty le tu chung truoc roi moi so ky, vi
    SequenceMatcher dat hon han phep giao hai tap hop.
    """
    tu_moi = _bo_tu(noi_dung)
    if not tu_moi:
        return None, 0.0

    tot_nhat, diem_nhat = None, 0.0
    for ma, cu in kho:
        tu_cu = _bo_tu(cu)
        if not tu_cu:
            continue
        chung = len(tu_moi & tu_cu) / max(len(tu_moi), len(tu_cu))
        if chung < NGUONG_LOC_THO:
            continue
        d = do_giong(noi_dung, cu)
        if d > diem_nhat:
            tot_nhat, diem_nhat = ma, d
            if diem_nhat >= 0.999:
                break
    return tot_nhat, diem_nhat
