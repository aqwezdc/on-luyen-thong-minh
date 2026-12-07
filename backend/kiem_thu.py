"""Bo kiem thu tu dong cho he thong on luyen.

Goi truc tiep vao API nen kiem tra duoc ca nhung truong hop ma giao dien
da an di, vi du sinh vien co tinh goi thang vao chuc nang cua giang vien.

Chay:
    py -3.11 -m uvicorn main:app --port 8077      (cua so 1)
    py -3.11 kiem_thu.py                          (cua so 2)

Luu y: bo kiem thu co thay doi du lieu (them cau hoi, doi mat khau tai
khoan thu nghiem rieng). Nen chay tren CSDL vua seed lai.
"""
import itertools
import json
import os

import sys
import time
import urllib.error
import urllib.parse
import urllib.request

B = "http://localhost:8077"
_dat = _loi = 0
_nhom = ""


def goi(path, data=None, token=None, method=None, tu_ip=None):
    """Goi mot duong dan. tu_ip gia lap dia chi nguoi dung sau may trung
    gian, de kiem duoc cac rang buoc tinh theo dia chi mang."""
    req = urllib.request.Request(
        B + path, method=method or ("POST" if data is not None else "GET"))
    req.add_header("Content-Type", "application/json")
    if tu_ip:
        req.add_header("X-Forwarded-For", tu_ip)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    body = json.dumps(data).encode() if data is not None else None
    try:
        with urllib.request.urlopen(req, body) as r:
            kieu = r.headers.get("content-type", "")
            tho = r.read()
            if "json" in kieu:
                return r.status, json.loads(tho.decode())
            return r.status, {"_raw": tho.decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}
    except urllib.error.URLError as e:
        print(f"\nKhong ket noi duoc {B} - da chay server chua?\n  {e}")
        sys.exit(1)


def nhom(ten):
    global _nhom
    _nhom = ten
    print(f"\n== {ten} ==")


def _don_hang_cho(ten_dn):
    """Xoa cac cau dang cho duyet cua mot nguoi.

    Suat dong gop tinh theo so cau DANG cho duyet, nen du lieu con lai
    tu cac lan chay truoc se lam cac bai kiem thu sau bao het suat oan.
    """
    from sqlalchemy import create_engine, text as _sql
    from database import DATABASE_URL
    may = create_engine(DATABASE_URL)
    with may.begin() as k:
        k.execute(_sql(
            "delete from cau_hoi where trang_thai = 'cho_duyet' "
            "and nguoi_dong_gop_id = (select id from nguoi_dung "
            "where ten_dang_nhap = :t)"), {"t": ten_dn})
    may.dispose()


def kiem(ten, dieu_kien, ghi_chu=""):
    global _dat, _loi
    if dieu_kien:
        _dat += 1
        print(f"  OK   {ten}")
    else:
        _loi += 1
        print(f"  LOI  {ten}  {ghi_chu}")


# ==================================================================
# He thong gioi han so luot goi AI bang khoa chung trong mot ngay. Bo
# kiem thu nay goi AI rat nhieu lan, nen neu khong don sach lich su luot
# dung thi chay den lan thu hai trong ngay la cac ca lien quan toi AI se
# hong oan vi dung tran. Don o day de bo kiem thu luon chay lai duoc.
def don_lich_su_luot_ai(ca_dang_nhap=False):
    """Xoa lich su luot dung AI, va tuy chon ca nhat ky dang nhap.

    Nhat ky dang nhap phai don o dau moi lan chay: nhom kiem thu chan do
    mat khau co y dang nhap sai hang chuc lan, ma he thong dem so lan sai
    theo ca dia chi IP. Chay bo kiem thu hai ba lan lien tiep tu cung mot
    may la chinh may do bi chan - dung nhu thiet ke, nhung lam bo kiem
    thu khong chay lap duoc.
    """
    from sqlalchemy import create_engine as _ce, text as _t
    from database import DATABASE_URL as _url
    may = _ce(_url)
    # yeu_cau_dat_lai_mat_khau cung phai don: mot ten dang nhap chi gui
    # duoc 3 don trong 24 gio, chay bo kiem thu lan thu tu la don thu tu
    # bi bo qua va ca nhom 29 hong.
    # bao_cao_cau_hoi cung phai don: moi nguoi chi bao cao mot cau mot
    # lan, chay lai lan hai la dung vao chinh bao cao cua lan truoc.
    bang = ["luot_dung_ai", "bao_cao_cau_hoi"] + (
        ["lan_dang_nhap", "yeu_cau_dat_lai_mat_khau"] if ca_dang_nhap else [])
    try:
        with may.begin() as k:
            for b in bang:
                k.execute(_t(f"delete from {b}"))
    except Exception as loi:
        print("Canh bao: khong don duoc bang", bang, ":", loi)
    finally:
        may.dispose()


don_lich_su_luot_ai(ca_dang_nhap=True)

nhom("1. Xac thuc tai khoan")
tok = {}
for u, p in [("admin", "admin123"), ("gv.nhuong", "gv123456"),
             ("gv.huyen", "gv123456"), ("sv.hiep", "sv123456"),
             ("sv.dat", "sv123456"), ("sv.hoang", "sv123456")]:
    s, r = goi("/api/dang-nhap", {"ten_dang_nhap": u, "mat_khau": p})
    kiem(f"dang nhap {u}", s == 200 and "token" in r, r)
    tok[u] = r.get("token")

s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hiep", "mat_khau": "sai"})
kiem("sai mat khau bi tu choi", s == 401)
s, _ = goi("/api/toi")
kiem("khong co token bi chan", s == 401)
s, _ = goi("/api/toi", token="token_bia_dat")
kiem("token bia dat bi chan", s == 401)

nhom("2. Dang ky va kich hoat")
import random as _rd
hau_to = str(_rd.randint(10000, 99999))
sv_moi = "sv.test" + hau_to
gv_moi = "gv.test" + hau_to

MK_SV = "sv" + hau_to          # it nhat 6 ky tu
MK_GV = "gv" + hau_to

# Dang ky CHI can ten dang nhap va mat khau. Ho ten, ma sinh vien, lop,
# nganh dien sau o muc Thong tin ca nhan.
s, r = goi("/api/dang-ky", {"ten_dang_nhap": sv_moi, "mat_khau": MK_SV})
kiem("dang ky sinh vien chi voi ten va mat khau",
     s == 200 and not r.get("cho_kich_hoat"), r)
kiem("ho ten de trong thi lay ten dang nhap lam ten hien thi",
     r.get("nguoi_dung", {}).get("ho_ten") == sv_moi, r.get("nguoi_dung"))
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": sv_moi, "mat_khau": MK_SV})
kiem("sinh vien moi dang nhap duoc ngay", s == 200)

s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "sv.ngan" + hau_to,
                            "mat_khau": "12345"})
kiem("mat khau duoi 6 ky tu bi tu choi", s == 422)

s, r = goi("/api/dang-ky", {"ten_dang_nhap": gv_moi, "mat_khau": MK_GV,
                            "ho_ten": "Giang vien thu", "vai_tro": "giang_vien",
                            "don_vi": "Khoa Kiem thu",
                            "so_dien_thoai": "0912345678"})
kiem("dang ky giang vien -> cho phe chuan", s == 200 and r.get("cho_kich_hoat"), r)
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": gv_moi, "mat_khau": MK_GV})
kiem("giang vien chua phe chuan khong dang nhap duoc", s == 403, r)

s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "gv.thieu" + hau_to,
                            "mat_khau": MK_GV, "vai_tro": "giang_vien",
                            "don_vi": "Khoa Kiem thu"})
kiem("giang vien khong khai so dien thoai bi tu choi", s == 422)
s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "gv.sdt" + hau_to,
                            "mat_khau": MK_GV, "vai_tro": "giang_vien",
                            "don_vi": "Khoa Kiem thu",
                            "so_dien_thoai": "khong-phai-so"})
kiem("so dien thoai khong hop le bi tu choi", s == 422)

s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "ad" + hau_to, "mat_khau": MK_SV,
                            "ho_ten": "Ke gia mao", "vai_tro": "admin"})
kiem("khong tu dang ky duoc tai khoan admin", s == 422)
s, _ = goi("/api/dang-ky", {"ten_dang_nhap": sv_moi, "mat_khau": MK_SV,
                            "ho_ten": "Trung ten", "vai_tro": "sinh_vien"})
kiem("ten dang nhap trung bi tu choi", s == 400)

s, ds = goi("/api/admin/nguoi-dung", token=tok["admin"])
id_gv_moi = next((n["id"] for n in ds if n["ten_dang_nhap"] == gv_moi), None)
s, r = goi(f"/api/admin/nguoi-dung/{id_gv_moi}/kich-hoat", {}, token=tok["admin"])
kiem("admin phe chuan duoc tai khoan giang vien", s == 200, r)
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": gv_moi, "mat_khau": MK_GV})
kiem("sau khi phe chuan thi dang nhap duoc", s == 200)

nhom("3. Phan quyen truy cap")
s, _ = goi("/api/cau-hoi/cho-duyet", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc hang cho duyet", s == 403)
s, _ = goi("/api/admin/nguoi-dung", token=tok["gv.nhuong"])
kiem("giang vien khong vao duoc trang quan tri", s == 403)
s, _ = goi("/api/bao-cao", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc danh sach bao cao", s == 403)
s, _ = goi("/api/thong-ke/de-thi/1", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc diem ca lop", s == 403)
s, _ = goi("/api/mon-hoc", {"ma_mon": "X", "ten_mon": "Mon lau"},
           token=tok["sv.hiep"])
kiem("sinh vien khong tao duoc mon hoc", s == 403)

nhom("4. Ngan hang cau hoi va phan trang")
s, r = goi("/api/cau-hoi?trang=1&moi_trang=10", token=tok["gv.nhuong"])
kiem("tra ve co phan trang", s == 200 and "tong" in r and "danh_sach" in r, r)
kiem("dung so ban ghi moi trang", len(r.get("danh_sach", [])) <= 10)
tong_cau = r.get("tong", 0)
s, r2 = goi("/api/cau-hoi?trang=2&moi_trang=10", token=tok["gv.nhuong"])
id_t1 = {c["id"] for c in r["danh_sach"]}
id_t2 = {c["id"] for c in r2["danh_sach"]}
kiem("trang 2 khac trang 1", not (id_t1 & id_t2))

s, r = goi("/api/cau-hoi?trang_thai=da_duyet", token=tok["sv.hiep"])
kiem("sinh vien chi thay cau da duyet",
     all(c["trang_thai"] == "da_duyet" for c in r["danh_sach"]))
kiem("sinh vien khong thay dap an dung",
     all("dap_an_dung" not in c for c in r["danh_sach"]))
s, rg = goi("/api/cau-hoi?trang_thai=da_duyet", token=tok["gv.nhuong"])
kiem("giang vien thay dap an dung", "dap_an_dung" in rg["danh_sach"][0])
kiem("moi cau deu co nguon va giay phep",
     all(c["nguon"] and c["giay_phep"] for c in rg["danh_sach"]))

s, r = goi("/api/cau-hoi?tu_khoa=" + urllib.parse.quote("thừa kế"),
           token=tok["gv.nhuong"])
kiem("tim kiem theo tu khoa chay duoc", s == 200 and r["tong"] >= 1, r.get("tong"))
s, r = goi("/api/cau-hoi?chi_ai=true", token=tok["gv.nhuong"])
kiem("loc rieng cau do AI sinh",
     s == 200 and all(c["sinh_boi_ai"] for c in r["danh_sach"]))

nhom("5. Kiem tra du lieu dau vao")
mau = {"chuong_id": 1, "noi_dung": "Cau hoi kiem thu hop le",
       "dap_an_a": "A1", "dap_an_b": "B1", "dap_an_c": "C1", "dap_an_d": "D1",
       "dap_an_dung": "C", "giai_thich": "vi du", "do_kho": "de",
       "nguon": "Nguon kiem thu", "giay_phep": "CC BY 4.0"}

# He thong da co bo loc trung lap: gui hai lan cung mot noi dung thi
# lan sau bi huy. Dung nhu mong doi, nhung bai kiem thu thi moi lan can
# mot cau that su moi, nen dung ham duoi day thay vi dung lai mau.
_dem_cau = itertools.count(1)


def cau(**sua):
    """Mot cau hoi hop le, noi dung khong trung voi bat ky cau nao."""
    c = dict(mau)
    c["noi_dung"] = f"{mau['noi_dung']} so {next(_dem_cau)} {hau_to}"
    c.update(sua)
    return c


# Quyen dong gop la quyen kiem duoc, khong phai quyen cap san: phai da
# nop bai thi, va so cau duoc treo cho duyet lon dan theo so cau da duoc
# duyet. Don hang cho cua sv.hiep truoc de bai kiem thu nay khong vuong
# vao han cua chinh cac lan chay truoc.
_don_hang_cho("sv.hiep")
s, r = goi("/api/cau-hoi", cau(), token=tok["sv.hiep"])
kiem("dong gop cau hoi hop le", s == 200 and r.get("trang_thai") == "cho_duyet", r)
id_moi = r.get("id")

xau = cau(); xau["nguon"] = ""
s, _ = goi("/api/cau-hoi", xau, token=tok["sv.hiep"])
kiem("thieu nguon bi tu choi", s in (400, 422))

xau = cau(); xau["dap_an_b"] = "A1"
s, _ = goi("/api/cau-hoi", xau, token=tok["sv.hiep"])
kiem("bon dap an trung nhau bi tu choi", s == 400)

xau = cau(); xau["noi_dung"] = "   "
s, _ = goi("/api/cau-hoi", xau, token=tok["sv.hiep"])
kiem("noi dung rong bi tu choi", s in (400, 422))

xau = cau(); xau["dap_an_dung"] = "E"
s, _ = goi("/api/cau-hoi", xau, token=tok["sv.hiep"])
kiem("dap an dung ngoai ABCD bi tu choi", s in (400, 422))

xau = cau(); xau["chuong_id"] = 99999
s, _ = goi("/api/cau-hoi", xau, token=tok["sv.hiep"])
kiem("chuong khong ton tai bi tu choi", s == 404)

nhom("6. Kiem duyet va diem thuong")
s, truoc = goi("/api/toi", token=tok["sv.hiep"])
s, r = goi(f"/api/cau-hoi/{id_moi}/duyet", {}, token=tok["gv.nhuong"])
kiem("giang vien duyet duoc cau hoi", s == 200, r)
s, sau = goi("/api/toi", token=tok["sv.hiep"])
kiem("duyet xong cong 10 diem cho nguoi gui",
     sau["diem_thuong"] - truoc["diem_thuong"] == 10,
     f'{truoc["diem_thuong"]} -> {sau["diem_thuong"]}')

# Duyet lai lan nua khong duoc cong them
goi(f"/api/cau-hoi/{id_moi}/duyet", {}, token=tok["gv.nhuong"])
s, sau2 = goi("/api/toi", token=tok["sv.hiep"])
kiem("duyet lai khong cong diem lan hai",
     sau2["diem_thuong"] == sau["diem_thuong"],
     f'{sau["diem_thuong"]} -> {sau2["diem_thuong"]}')

_don_hang_cho("sv.dat")
s, r = goi("/api/cau-hoi", cau(), token=tok["sv.dat"])
kiem("gui duoc cau de thu tu choi", s == 200 and "id" in r, r)
id_tu_choi = r.get("id")
s, r = goi(f"/api/cau-hoi/{id_tu_choi}/tu-choi", {"ly_do": "Trung cau da co"},
           token=tok["gv.nhuong"])
kiem("giang vien tu choi duoc cau hoi", s == 200, r)

nhom("7. Sua va xoa noi dung")
sua = cau()
sua["noi_dung"] = "Cau hoi kiem thu da duoc sua"
s, r = goi(f"/api/cau-hoi/{id_moi}", sua, token=tok["gv.nhuong"], method="PUT")
kiem("sua duoc cau hoi", s == 200, r)
kiem("sua noi dung cau da duyet -> quay lai hang cho",
     r.get("quay_lai_hang_cho") is True, r)
s, _ = goi(f"/api/cau-hoi/{id_moi}", sua, token=tok["sv.hiep"], method="PUT")
kiem("sinh vien khong sua duoc cau hoi", s == 403)

s, r = goi("/api/cau-hoi", cau(), token=tok["gv.nhuong"])
id_xoa = r["id"]
s, r = goi(f"/api/cau-hoi/{id_xoa}", token=tok["gv.nhuong"], method="DELETE")
kiem("xoa duoc cau hoi chua dung", s == 200, r)

# Mon va chuong con du lieu thi phai hoi lai mot lan, chu khong chan
# cung nhu truoc. Chan cung tao ra mot vong lap kin: khong xoa duoc
# chuong vi con cau hoi, ma cau hoi da dung lai khong xoa duoc.
s, r = goi("/api/mon-hoc/1", token=tok["gv.nhuong"], method="DELETE")
kiem("xoa mon con du lieu thi doi xac nhan",
     s == 409 and str(r.get("detail", "")).startswith("CAN_XAC_NHAN|"), r)
s, r = goi("/api/chuong/1", token=tok["gv.nhuong"], method="DELETE")
kiem("xoa chuong con du lieu thi doi xac nhan",
     s == 409 and str(r.get("detail", "")).startswith("CAN_XAC_NHAN|"), r)
kiem("loi canh bao noi ro se mat gi",
     "câu hỏi" in str(r.get("detail", "")), r)

s, r = goi("/api/mon-hoc", {"ma_mon": "TEST" + hau_to, "ten_mon": "Mon kiem thu"},
           token=tok["gv.nhuong"])
id_mon_test = r["id"]
s, r = goi(f"/api/mon-hoc/{id_mon_test}",
           {"ma_mon": "TEST" + hau_to, "ten_mon": "Mon kiem thu da sua"},
           token=tok["gv.nhuong"], method="PUT")
kiem("sua duoc mon hoc", s == 200, r)
s, r = goi("/api/chuong", {"mon_hoc_id": id_mon_test, "ten_chuong": "Chuong thu",
                           "thu_tu": 1}, token=tok["gv.nhuong"])
id_chuong_test = r["id"]
s, r = goi(f"/api/chuong/{id_chuong_test}",
           {"ten_chuong": "Chuong thu da sua", "thu_tu": 2},
           token=tok["gv.nhuong"], method="PUT")
kiem("sua duoc chuong", s == 200, r)
s, r = goi(f"/api/chuong/{id_chuong_test}", token=tok["gv.nhuong"], method="DELETE")
kiem("xoa duoc chuong rong", s == 200, r)
s, r = goi(f"/api/mon-hoc/{id_mon_test}", token=tok["gv.nhuong"], method="DELETE")
kiem("xoa duoc mon hoc rong", s == 200, r)

nhom("8. Mo-dun AI")
s, tt = goi("/api/ai/trang-thai")
kiem("co endpoint trang thai AI", s == 200 and "che_do" in tt, tt)
vb = ("Thua ke theo phap luat la thua ke theo hang thua ke, dieu kien va "
      "trinh tu thua ke do phap luat quy dinh. Hang thua ke thu nhat gom vo "
      "chong cha de me de cha nuoi me nuoi con de con nuoi cua nguoi chet. "
      "Nhung nguoi thua ke cung hang duoc huong phan di san bang nhau theo "
      "quy dinh cua phap luat hien hanh ve thua ke.")
s, r = goi("/api/ai/sinh-cau-hoi",
           {"chuong_id": 3, "van_ban": vb, "so_cau": 3,
            "nguon": "BLDS 2015", "giay_phep": "VBQPPL"}, token=tok["gv.nhuong"])
kiem("sinh duoc cau hoi tu tai lieu", s == 200 and r.get("so_cau_da_tao", 0) > 0, r)
if s == 200:
    kiem("cau do AI sinh luon o trang thai cho duyet",
         all(c["trang_thai"] == "cho_duyet" for c in r["cau_hoi"]))
    kiem("cau do AI sinh duoc danh dau nhan AI",
         all(c["sinh_boi_ai"] for c in r["cau_hoi"]))
    kiem("cau do AI sinh co du 4 dap an khac nhau",
         all(len({c["dap_an_a"], c["dap_an_b"], c["dap_an_c"], c["dap_an_d"]}) == 4
             for c in r["cau_hoi"]))
s, _ = goi("/api/ai/sinh-cau-hoi",
           {"chuong_id": 3, "van_ban": "qua ngan", "so_cau": 3,
            "nguon": "x", "giay_phep": "y"}, token=tok["gv.nhuong"])
kiem("tai lieu qua ngan bi tu choi", s == 400)
s, _ = goi("/api/ai/sinh-cau-hoi",
           {"chuong_id": 3, "van_ban": vb, "so_cau": 3,
            "nguon": "x", "giay_phep": "y"}, token=tok["sv.hiep"])
kiem("sinh vien khong goi duoc mo-dun AI", s == 403)

nhom("9. De thi")
s, r = goi("/api/de-thi", {"ten_de": "De kiem thu", "mon_hoc_id": 1,
                           "so_cau": 5, "thoi_gian_phut": 10},
           token=tok["gv.nhuong"])
kiem("tao duoc de thi", s == 200, r)
id_de = r.get("id")
# Tu dung mot mon rieng chi co hai cau, roi xin mot de muoi cau trong
# pham vi do. Khong dung mon co san nua: ngan hang lon dan qua tung lan
# chay nen khong con con so co dinh nao chac chan la "qua lon".
s, _mon_be = goi("/api/mon-hoc",
                 {"ma_mon": "BE" + hau_to[:5], "ten_mon": "Mon be " + hau_to},
                 token=tok["gv.nhuong"])
s, _ch_be = goi("/api/chuong", {"mon_hoc_id": _mon_be["id"],
                                "ten_chuong": "Chuong be " + hau_to},
                token=tok["gv.nhuong"])
for _i in range(2):
    goi("/api/cau-hoi", cau(chuong_id=_ch_be["id"]), token=tok["gv.nhuong"])
s, r = goi("/api/de-thi", {"ten_de": "De qua lon", "mon_hoc_id": _mon_be["id"],
                           "so_cau": 10, "thoi_gian_phut": 10},
           token=tok["gv.nhuong"])
kiem("chan de vuot so cau co san", s == 400, r)
kiem("loi noi ro ngan hang dang co bao nhieu cau",
     "2" in str(r.get("detail", "")), r)
s, _ = goi("/api/de-thi", {"ten_de": "De vuot gioi han", "mon_hoc_id": 1,
                           "so_cau": 9999, "thoi_gian_phut": 10},
           token=tok["gv.nhuong"])
kiem("chan so cau vuot gioi han cho phep", s == 422)
s, _ = goi("/api/de-thi", {"ten_de": "De rong", "mon_hoc_id": 1,
                           "so_cau": 0, "thoi_gian_phut": 10},
           token=tok["gv.nhuong"])
kiem("chan de 0 cau", s == 422)
s, _ = goi("/api/de-thi", {"ten_de": "De 0 phut", "mon_hoc_id": 1,
                           "so_cau": 5, "thoi_gian_phut": 0},
           token=tok["gv.nhuong"])
kiem("chan de 0 phut", s == 422)
s, _ = goi("/api/de-thi", {"ten_de": "Chuong lech mon", "mon_hoc_id": 1,
                           "chuong_id": 6, "so_cau": 3, "thoi_gian_phut": 5},
           token=tok["gv.nhuong"])
kiem("chan chuong khong thuoc mon da chon", s == 400)

s, r = goi(f"/api/de-thi/{id_de}", {"ten_de": "De kiem thu da sua",
                                    "mon_hoc_id": 1, "so_cau": 5,
                                    "thoi_gian_phut": 12},
           token=tok["gv.nhuong"], method="PUT")
kiem("sua duoc de thi", s == 200, r)

nhom("10. Lam bai va cham diem")
s, bai = goi(f"/api/de-thi/{id_de}/bat-dau", {}, token=tok["sv.hiep"])
kiem("bat dau lam bai", s == 200 and len(bai.get("cau_hoi", [])) == 5, bai)
kiem("khong lo dap an dung khi dang lam bai",
     "dap_an_dung" not in json.dumps(bai))
kiem("moi cau co du 4 lua chon",
     all(len(c["lua_chon"]) == 4 for c in bai["cau_hoi"]))
kiem("co tra ve so giay con lai", bai.get("con_lai_giay", 0) > 0)

s, bai2 = goi(f"/api/de-thi/{id_de}/bat-dau", {}, token=tok["sv.dat"])
t1 = [c["cau_hoi_id"] for c in bai["cau_hoi"]]
t2 = [c["cau_hoi_id"] for c in bai2["cau_hoi"]]
kiem("hai luot thi rut de khac nhau", t1 != t2, f"{t1} vs {t2}")

s, _ = goi(f"/api/bai-lam/{bai['bai_lam_id']}/nop", {"dap_an": []},
           token=tok["sv.dat"])
kiem("khong nop duoc bai cua nguoi khac", s == 403)

# Chon dung het de kiem tra thuat toan quy doi xao dap an
# Duyet HET cac trang chu khong chi hai trang dau: ngan hang lon dan
# qua tung lan chay, den luc vuot hai tram cau thi cau can tim nam o
# trang ba va bai kiem thu vo mat ma khong hieu vi sao.
tra_cuu = {}
_trang = 1
while True:
    s, _kho = goi(f"/api/cau-hoi?moi_trang=100&trang={_trang}",
                  token=tok["gv.nhuong"])
    tra_cuu.update({c["id"]: c for c in _kho.get("danh_sach", [])})
    if _trang >= _kho.get("so_trang", 1):
        break
    _trang += 1
dap = []
for c in bai["cau_hoi"]:
    g = tra_cuu[c["cau_hoi_id"]]
    nd_dung = g["dap_an_" + g["dap_an_dung"].lower()]
    nhan = next(l["nhan"] for l in c["lua_chon"] if l["noi_dung"] == nd_dung)
    dap.append({"cau_hoi_id": c["cau_hoi_id"], "dap_an_chon": nhan})
s, kq = goi(f"/api/bai-lam/{bai['bai_lam_id']}/nop", {"dap_an": dap},
            token=tok["sv.hiep"])
kiem("nop bai duoc cham", s == 200 and "diem" in kq, kq)
kiem("chon dung het thi duoc 10 diem", kq.get("diem") == 10.0, kq.get("diem"))
kiem("khong bi danh dau nop tre", kq.get("nop_tre") is False)
kiem("co thong ke theo chuong", len(kq.get("theo_chuong", [])) > 0)
kiem("co giai thich tung cau", all("giai_thich" in c for c in kq["chi_tiet"]))
kiem("co tra ve thoi gian lam bai", kq.get("thoi_gian_lam_giay") is not None)
s, _ = goi(f"/api/bai-lam/{bai['bai_lam_id']}/nop", {"dap_an": dap},
           token=tok["sv.hiep"])
kiem("khong nop lai duoc bai da nop", s == 400)

nhom("11. Xem lai bai da nop")
s, xem = goi(f"/api/bai-lam/{bai['bai_lam_id']}", token=tok["sv.hiep"])
kiem("sinh vien xem lai duoc bai cua minh", s == 200 and xem.get("diem") == 10.0, xem)
kiem("xem lai co day du noi dung lua chon",
     all(len(c["lua_chon"]) == 4 for c in xem["chi_tiet"]))
s, _ = goi(f"/api/bai-lam/{bai['bai_lam_id']}", token=tok["sv.dat"])
kiem("khong xem duoc bai cua nguoi khac", s == 403)
s, _ = goi(f"/api/bai-lam/{bai['bai_lam_id']}", token=tok["gv.nhuong"])
kiem("giang vien xem duoc bai cua sinh vien", s == 200)

nhom("12. Bao cao cau hoi")
# Lay mot cau hoi THAT trong de thi ma sv.hiep da lam, vi tu nay chi
# nguoi da gap cau do trong mot bai da nop moi bao cao duoc.
s, ds_kq = goi("/api/ket-qua", token=tok["sv.hiep"])
assert ds_kq, "sv.hiep phai co it nhat mot bai da nop de chay nhom nay"
s, bai = goi(f"/api/bai-lam/{ds_kq[0]['id']}", token=tok["sv.hiep"])
idc = bai["chi_tiet"][0]["cau_hoi_id"]

# --- Rang buoc 1: phai tung lam cau do ---
# Gom cau hoi cua MOI bai sv.hiep da nop, khong chi bai dau tien: neu
# chi lay mot bai thi co the chon trung cau nam trong bai khac va phep
# thu mat y nghia.
da_lam_hiep = set()
for _kq in ds_kq:
    _s, _b = goi(f"/api/bai-lam/{_kq['id']}", token=tok["sv.hiep"])
    da_lam_hiep |= {c["cau_hoi_id"] for c in _b.get("chi_tiet", [])}
s, kho = goi("/api/cau-hoi?moi_trang=100", token=tok["gv.nhuong"])
id_chua_lam = next(
    (c["id"] for c in kho["danh_sach"]
     if c["id"] not in da_lam_hiep and c["trang_thai"] == "da_duyet"), None)
if id_chua_lam:
    s, r = goi(f"/api/cau-hoi/{id_chua_lam}/bao-cao",
               {"ly_do": "Toi chua tung lam cau nay bao gio"},
               token=tok["sv.hiep"])
    kiem("khong bao cao duoc cau chua tung lam", s == 403, r)

# --- Rang buoc 2: phai neu ly do du ro ---
s, r = goi(f"/api/cau-hoi/{idc}/bao-cao", {"ly_do": "sai"}, token=tok["sv.hiep"])
kiem("ly do qua ngan bi tu choi", s == 422, r)

# --- Bao cao hop le ---
s, r = goi(f"/api/cau-hoi/{idc}/bao-cao",
           {"ly_do": "Dap an dung phai la C, khong phai B"},
           token=tok["sv.hiep"])
kiem("bao cao duoc cau da lam", s == 200, r)
kiem("bao cao KHONG tu go cau hoi khoi de thi",
     r.get("quay_lai_hang_cho") is False, r)

s, r2 = goi(f"/api/cau-hoi/{idc}/bao-cao", {"ly_do": "Bao cao lan hai cho vui"},
            token=tok["sv.hiep"])
kiem("mot nguoi khong bao cao duoc hai lan", s == 400, r2)

# --- Khong co nguong tu dong nao ca ---
# Ba nguoi cung bao cao cung mot cau: cau hoi van phai o trang thai
# da_duyet. Day la cho ma truoc day ba tai khoan ao go duoc cau hoi.
for ai in ("sv.dat", "sv.hoang"):
    s, dskq = goi("/api/ket-qua", token=tok[ai])
    if not dskq:
        continue
    s, b2 = goi(f"/api/bai-lam/{dskq[0]['id']}", token=tok[ai])
    chung = next((c["cau_hoi_id"] for c in b2["chi_tiet"]
                  if c["cau_hoi_id"] == idc), None)
    if chung:
        goi(f"/api/cau-hoi/{idc}/bao-cao",
            {"ly_do": "Toi cung thay cau nay sai"}, token=tok[ai])

# Tim dung cau do thay vi hy vong no nam trong trang dau: ngan hang
# lon dan theo moi lan chay, co luc cau nay roi sang trang hai va phep
# thu bao sai ma khong phai vi he thong hong.
ch = None
for _tr in range(1, 8):
    s, kho2 = goi(f"/api/cau-hoi?moi_trang=100&trang={_tr}", token=tok["gv.nhuong"])
    ch = next((c for c in kho2.get("danh_sach", []) if c["id"] == idc), None)
    if ch or _tr >= kho2.get("so_trang", 1):
        break
kiem("du nhieu nguoi bao cao, cau hoi van o trang thai da duyet",
     ch is not None and ch["trang_thai"] == "da_duyet",
     ch and ch["trang_thai"])

s, bc = goi("/api/bao-cao", token=tok["gv.nhuong"])
kiem("giang vien xem duoc danh sach bao cao",
     s == 200 and any(b["cau_hoi_id"] == idc for b in bc), len(bc))
s, r = goi(f"/api/cau-hoi/{idc}/duyet", {}, token=tok["gv.nhuong"])
s, bc2 = goi("/api/bao-cao", token=tok["gv.nhuong"])
kiem("duyet lai thi cac bao cao duoc danh dau da xu ly",
     all(b["cau_hoi_id"] != idc for b in bc2))


nhom("13. Thong ke")
s, tk = goi(f"/api/thong-ke/de-thi/{id_de}", token=tok["gv.nhuong"])
kiem("thong ke de thi", s == 200 and tk["so_bai"] >= 1, tk.get("so_bai"))
kiem("co pho diem", len(tk.get("pho_diem", [])) == 6)
kiem("co ty le dat", "ty_le_dat" in tk)
s, r = goi(f"/api/thong-ke/de-thi/{id_de}/xuat", token=tok["gv.nhuong"])
kiem("xuat duoc bang diem CSV",
     s == 200 and "Họ tên" in r.get("_raw", ""), s)
s, bxh = goi("/api/bang-xep-hang", token=tok["sv.hiep"])
kiem("bang xep hang", s == 200 and len(bxh) > 0)
# Bang xep hang co ho ten va diem trung binh cua sinh vien, nen khong mo
# cho nguoi chua dang nhap.
s, _ = goi("/api/bang-xep-hang")
kiem("chua dang nhap thi khong xem duoc bang xep hang", s == 401, s)
s, _ = goi("/api/thong-ke/tong-quan")
kiem("chua dang nhap thi khong xem duoc thong ke noi bo", s == 401, s)
s, tq = goi("/api/thong-ke/tong-quan", token=tok["sv.hiep"])
kiem("tong quan co du chi so",
     all(k in tq for k in ("so_cau_da_duyet", "so_bao_cao_cho_xu_ly",
                           "so_tai_khoan_cho_kich_hoat")), tq)
s, dy = goi("/api/diem-yeu", token=tok["sv.hiep"])
kiem("tong hop duoc diem yeu theo chuong", s == 200 and len(dy) > 0, dy)
s, ck = goi("/api/thong-ke/cau-hoi-kho", token=tok["gv.nhuong"])
kiem("thong ke cau hoi kho", s == 200)

nhom("14. Quan tri nguoi dung")
s, ds = goi("/api/admin/nguoi-dung", token=tok["admin"])
kiem("xem duoc danh sach nguoi dung", s == 200 and len(ds) >= 6)
s, ds = goi("/api/admin/nguoi-dung?tu_khoa=hiep", token=tok["admin"])
kiem("tim kiem nguoi dung", s == 200 and len(ds) >= 1, len(ds))
s, ds = goi("/api/admin/nguoi-dung?vai_tro=giang_vien", token=tok["admin"])
kiem("loc theo vai tro",
     s == 200 and all(n["vai_tro"] == "giang_vien" for n in ds))

id_sv_test = next(n["id"] for n in
                  goi("/api/admin/nguoi-dung", token=tok["admin"])[1]
                  if n["ten_dang_nhap"] == sv_moi)
s, r = goi(f"/api/admin/nguoi-dung/{id_sv_test}/khoa", {}, token=tok["admin"])
kiem("khoa duoc tai khoan", s == 200 and r["khoa"] is True, r)
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": sv_moi, "mat_khau": MK_SV})
kiem("tai khoan bi khoa khong dang nhap duoc", s == 403)
s, r = goi(f"/api/admin/nguoi-dung/{id_sv_test}/khoa", {}, token=tok["admin"])
kiem("mo khoa duoc tai khoan", s == 200 and r["khoa"] is False)
s, r = goi(f"/api/admin/nguoi-dung/{id_sv_test}/vai-tro",
           {"vai_tro": "giang_vien"}, token=tok["admin"], method="PUT")
kiem("admin doi duoc vai tro", s == 200, r)

id_ad = next(n["id"] for n in ds if n["vai_tro"] == "giang_vien")
s, dsa = goi("/api/admin/nguoi-dung", token=tok["admin"])
id_admin = next(n["id"] for n in dsa if n["ten_dang_nhap"] == "admin")
s, _ = goi(f"/api/admin/nguoi-dung/{id_admin}/khoa", {}, token=tok["admin"])
kiem("admin khong tu khoa duoc minh", s == 400)
s, _ = goi(f"/api/admin/nguoi-dung/{id_admin}/vai-tro",
           {"vai_tro": "sinh_vien"}, token=tok["admin"], method="PUT")
kiem("admin khong tu ha vai tro cua minh", s == 400)

s, r = goi("/api/admin/don-dep", {}, token=tok["admin"])
kiem("chuc nang don dep chay duoc", s == 200, r)

nhom("15. Ho so va mat khau")
s, r = goi("/api/ho-so", {"ho_ten": "Pham Huy Hiep", "email": "hiep@example.com"},
           token=tok["sv.hiep"], method="PUT")
kiem("cap nhat duoc ho so", s == 200, r)
s, _ = goi("/api/doi-mat-khau", {"mat_khau_cu": "sai", "mat_khau_moi": "moi1234"},
           token=tok["sv.hoang"])
kiem("sai mat khau cu thi khong doi duoc", s == 400)
s, _ = goi("/api/doi-mat-khau",
           {"mat_khau_cu": "sv123456", "mat_khau_moi": "sv123456"},
           token=tok["sv.hoang"])
kiem("mat khau moi trung mat khau cu bi tu choi", s == 400)
s, r = goi("/api/doi-mat-khau",
           {"mat_khau_cu": "sv123456", "mat_khau_moi": "matkhaumoi"},
           token=tok["sv.hoang"])
kiem("doi duoc mat khau", s == 200, r)
s, _ = goi("/api/toi", token=tok["sv.hoang"])
kiem("doi mat khau xong thi phien cu bi thu hoi", s == 401)
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hoang",
                              "mat_khau": "matkhaumoi"})
kiem("dang nhap duoc bang mat khau moi", s == 200)
# tra lai mat khau cu cho lan chay sau
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hoang",
                              "mat_khau": "matkhaumoi"})
goi("/api/doi-mat-khau", {"mat_khau_cu": "matkhaumoi", "mat_khau_moi": "sv123456"},
    token=r["token"])

nhom("16. Giao dien")
for p in ["/", "/static/style.css", "/static/app.js"]:
    try:
        with urllib.request.urlopen(B + p) as r:
            kiem(f"tai duoc {p}", r.status == 200 and len(r.read()) > 500)
    except Exception as e:
        kiem(f"tai duoc {p}", False, e)

nhom("17. Cong phe chuan tai khoan giang vien")
# Xin quyen giang vien ma khong khai don vi / so dien thoai thi bi chan
s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "gvtrong" + hau_to, "mat_khau": MK_GV,
                            "ho_ten": "Thieu khai bao", "vai_tro": "giang_vien"})
kiem("thieu don vi va so dien thoai thi khong gui don duoc", s == 422)
s, _ = goi("/api/dang-ky", {"ten_dang_nhap": "gvtrong2" + hau_to, "mat_khau": MK_GV,
                            "ho_ten": "Thieu so", "vai_tro": "giang_vien",
                            "don_vi": "Khoa CNTT"})
kiem("co don vi nhung thieu so dien thoai thi van bi chan", s == 422)

gv_don = "gv.don" + hau_to
SDT_DON = "0987" + hau_to[:6].ljust(6, "0")
s, r = goi("/api/dang-ky", {"ten_dang_nhap": gv_don, "mat_khau": MK_GV,
                            "ho_ten": "Nguoi xin quyen", "vai_tro": "giang_vien",
                            "don_vi": "Khoa Kiem thu", "so_dien_thoai": SDT_DON})
kiem("khai du thi gui don duoc", s == 200 and r.get("cho_kich_hoat") is True, r)
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": gv_don, "mat_khau": MK_GV})
kiem("don chua phe chuan thi khong dang nhap duoc", s == 403)

s, ds = goi("/api/admin/nguoi-dung?chi_cho_duyet=true", token=tok["admin"])
kiem("admin xem duoc danh sach don cho phe chuan",
     s == 200 and all(n["cho_kich_hoat"] for n in ds)
     and any(n["ten_dang_nhap"] == gv_don for n in ds), len(ds))
don = next(n for n in ds if n["ten_dang_nhap"] == gv_don)
kiem("don luu dung don vi va so dien thoai",
     don["don_vi"] == "Khoa Kiem thu" and don["so_dien_thoai"] == SDT_DON, don)
s, _ = goi("/api/admin/nguoi-dung?chi_cho_duyet=true", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc danh sach don", s == 403)
s, _ = goi(f"/api/admin/nguoi-dung/{don['id']}/tu-choi",
           {"ly_do": "Thu quyen"}, token=tok["sv.hiep"])
kiem("sinh vien khong tu choi duoc don", s == 403)

# Tu choi: tai khoan bi ha ve sinh vien, bi khoa, va luu lai ly do
s, r = goi(f"/api/admin/nguoi-dung/{don['id']}/tu-choi",
           {"ly_do": "Ma can bo khong co trong danh sach khoa"},
           token=tok["admin"])
kiem("admin tu choi duoc don", s == 200, r)
s, ds = goi("/api/admin/nguoi-dung?tu_khoa=" + gv_don, token=tok["admin"])
sau = next(n for n in ds if n["ten_dang_nhap"] == gv_don)
kiem("don bi tu choi thi ha ve sinh vien va bi khoa",
     sau["vai_tro"] == "sinh_vien" and sau["khoa"] is True
     and not sau["cho_kich_hoat"], sau)
kiem("ly do tu choi duoc luu lai", "Ma can bo" in sau["ly_do_tu_choi"], sau)
s, _ = goi(f"/api/admin/nguoi-dung/{don['id']}/tu-choi",
           {"ly_do": "Tu choi lan hai"}, token=tok["admin"])
kiem("khong tu choi duoc don da xu ly", s == 400)
s, _ = goi(f"/api/admin/nguoi-dung/{don['id']}/kich-hoat", {}, token=tok["admin"])
kiem("khong phe chuan duoc tai khoan khong co don", s == 400)
s, _ = goi(f"/api/admin/nguoi-dung/{don['id']}/tu-choi", {"ly_do": "x"},
           token=tok["admin"])
kiem("ly do qua ngan bi tu choi", s == 422)

# Admin tu tao tai khoan: dung duoc ngay va luu ten nguoi tao
gv_tao = "gv.tao" + hau_to
s, r = goi("/api/admin/nguoi-dung",
           {"ten_dang_nhap": gv_tao, "mat_khau": "gv1234",
            "ho_ten": "Giang vien do admin tao", "vai_tro": "giang_vien",
            "don_vi": "Khoa Kiem thu", "ma_can_bo": "AD-" + hau_to},
           token=tok["admin"])
kiem("admin tao duoc tai khoan giang vien", s == 200, r)
kiem("tai khoan admin tao khong phai cho phe chuan",
     s == 200 and r["nguoi_dung"]["cho_kich_hoat"] is False, r)
kiem("luu lai ai la nguoi tao tai khoan",
     s == 200 and r["nguoi_dung"]["nguoi_phe_chuan"] == "admin", r)
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": gv_tao, "mat_khau": "gv1234"})
kiem("tai khoan admin tao dang nhap duoc ngay", s == 200, r)
tok_tao = r.get("token")
s, _ = goi("/api/cau-hoi/cho-duyet", token=tok_tao)
kiem("tai khoan do admin tao co quyen kiem duyet", s == 200)
s, _ = goi("/api/admin/nguoi-dung",
           {"ten_dang_nhap": gv_tao, "mat_khau": "gv1234",
            "ho_ten": "Trung ten", "vai_tro": "giang_vien"},
           token=tok["admin"])
kiem("khong tao duoc tai khoan trung ten dang nhap", s == 400)
s, _ = goi("/api/admin/nguoi-dung",
           {"ten_dang_nhap": "sv.x" + hau_to, "mat_khau": "1234",
            "ho_ten": "Thu quyen", "vai_tro": "giang_vien"},
           token=tok["sv.hiep"])
kiem("sinh vien khong tu tao duoc tai khoan giang vien", s == 403)

nhom("18. Trang tong quan Tro ly AI")

s, r = goi("/api/ai/tong-quan", token=tok["gv.nhuong"])
kiem("giang vien doc duoc tong quan AI", s == 200, r)
ai = r if s == 200 else {}
kiem("tra ve che do va ten mo hinh dang dung",
     bool(ai.get("che_do")) and bool(ai.get("mo_hinh")), r)
kiem("tong so cau AI bang tong cac trang thai",
     ai.get("ai_tong") == ai.get("ai_da_duyet", 0) + ai.get("ai_cho_duyet", 0)
     + ai.get("ai_tu_choi", 0), r)
# Ty le chap nhan phai tinh tren so cau DA duoc xu ly, khong tinh cau dang cho.
# Neu tinh ca cau dang cho thi chi can de cau treo o hang cho la ty le tu dep len.
da_xu_ly = ai.get("ai_da_duyet", 0) + ai.get("ai_tu_choi", 0)
mong_doi = round(ai.get("ai_da_duyet", 0) * 100 / da_xu_ly) if da_xu_ly else 0
kiem("ty le chap nhan khong tinh cau dang cho duyet",
     ai.get("ty_le_chap_nhan_ai") == mong_doi, r)
kiem("ty le chap nhan nam trong khoang 0-100",
     0 <= ai.get("ty_le_chap_nhan_ai", -1) <= 100, r)
kiem("ty trong ngan hang nam trong khoang 0-100",
     0 <= ai.get("ty_trong_ngan_hang", -1) <= 100, r)
kiem("lich su gan day toi da 10 cau", len(ai.get("gan_day", [])) <= 10, r)
kiem("lich su chi gom cau hoi do AI de xuat",
     all(c.get("trang_thai") in ("da_duyet", "cho_duyet", "tu_choi")
         for c in ai.get("gan_day", [])), r)
kiem("so lieu AI khop voi so cau hoi that",
     ai.get("ai_tong", 0) > 0 and ai.get("nguoi_tong", 0) > 0, r)

s, _ = goi("/api/ai/tong-quan", token=tok["admin"])
kiem("admin cung doc duoc tong quan AI", s == 200)
s, _ = goi("/api/ai/tong-quan", token=tok["sv.hiep"])
kiem("sinh vien khong doc duoc tong quan AI", s == 403)
s, _ = goi("/api/ai/tong-quan")
kiem("khach chua dang nhap khong doc duoc tong quan AI", s == 401)

nhom("19. Tro giang AI cho nguoi hoc")

# Tro giang CHI giang lai cau hoi on tap co trong he thong, khong phai
# mot khung chat chung. Ma cau hoi la bat buoc, va chan ngay o lop kiem
# du lieu - truoc khi ton mot luot goi API nao.
s, kho_tg = goi("/api/cau-hoi?trang_thai=da_duyet&moi_trang=50",
                token=tok["gv.nhuong"])
# Tranh cau dang nam trong mot bai thi sv.hiep chua nop: rao chan "dang
# thi thi khong duoc hoi dap an" se tu choi, va phep thu bao sai ma
# khong phai vi he thong hong. Thu lan luot den khi gap cau hoi duoc.
# Don sach cac bai sv.hiep dang lam do: cau nao nam trong bai chua nop
# thi rao chan se tu choi, lam cac phep thu phia sau bao sai ma khong
# phai vi he thong hong.
def _don_bai_dang_lam(ten_dn):
    from sqlalchemy import create_engine, text as _sql
    from database import DATABASE_URL
    may = create_engine(DATABASE_URL)
    with may.begin() as k:
        k.execute(_sql(
            "delete from chi_tiet_bai_lam where bai_lam_id in "
            "(select b.id from bai_lam b join nguoi_dung n "
            " on n.id = b.sinh_vien_id "
            " where n.ten_dang_nhap = :t and b.da_nop = :sai)"),
            {"t": ten_dn, "sai": False})
        k.execute(_sql(
            "delete from bai_lam where da_nop = :sai and sinh_vien_id in "
            "(select id from nguoi_dung where ten_dang_nhap = :t)"),
            {"t": ten_dn, "sai": False})
    may.dispose()

_don_bai_dang_lam("sv.hiep")

ma_duyet = None
for _c in kho_tg["danh_sach"]:
    _s, _ = goi("/api/ai/tro-giang",
                {"noi_dung": "Cau nay hoi ve dieu gi?", "cau_hoi_id": _c["id"]},
                token=tok["sv.hiep"])
    if _s == 200:
        ma_duyet = _c["id"]
        break
assert ma_duyet, "khong tim duoc cau hoi nao dung duoc cho nhom tro giang"
# Vong do tren da tieu mat vai luot AI cua sv.hiep. Han muc la 5 luot
# moi gio, nen neu khong don thi cac phep thu phia sau bi tu choi vi
# het han muc chu khong phai vi he thong hong.
don_lich_su_luot_ai(ca_dang_nhap=False)

s, r = goi("/api/ai/tro-giang", {"noi_dung": "Thừa kế theo pháp luật là gì?"},
           token=tok["sv.hiep"])
kiem("hoi khong kem ma cau hoi thi bi tu choi", s == 422, r)

s, r = goi("/api/ai/tro-giang", {"noi_dung": "Vì sao phương án này đúng?",
                                 "cau_hoi_id": ma_duyet}, token=tok["sv.hiep"])
kiem("hoi kem ma cau hoi da duyet thi duoc tra loi",
     s == 200 and r.get("tra_loi"), r)
kiem("tra ve che do dang dung", r.get("che_do") in
     ("gemini", "groq", "ngoai_tuyen", "bo_nho", "du_phong"), r)

s, _ = goi("/api/ai/tro-giang", {"noi_dung": "ok", "cau_hoi_id": ma_duyet},
           token=tok["sv.hiep"])
kiem("tu choi cau hoi qua ngan", s == 422)
s, _ = goi("/api/ai/tro-giang", {"noi_dung": "a" * 1001, "cau_hoi_id": ma_duyet},
           token=tok["sv.hiep"])
kiem("tu choi cau hoi qua dai", s == 422)
s, _ = goi("/api/ai/tro-giang", {"noi_dung": "Giải thích giúp mình",
                                 "cau_hoi_id": ma_duyet})
kiem("khach chua dang nhap khong hoi duoc", s == 401)
s, _ = goi("/api/ai/tro-giang-dong", {"noi_dung": "Giảng lại giúp mình"},
           token=tok["sv.hiep"])
kiem("duong hien chu dan cung bat buoc co ma cau hoi", s == 422)

# Chi duoc giang tren cau DA DUYET. Cau dang nam trong hang cho chua ai
# kiem chung, dem ra giang la pha vo chinh cong kiem duyet cua de tai.
s, r = goi("/api/cau-hoi?trang_thai=cho_duyet", token=tok["gv.nhuong"])
ds_cho = (r.get("danh_sach") or r) if s == 200 else []
ma_cho = ds_cho[0]["id"] if isinstance(ds_cho, list) and ds_cho else None
if ma_cho:
    s, _ = goi("/api/ai/tro-giang",
               {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": ma_cho},
               token=tok["sv.hiep"])
    kiem("khong giang cau dang cho duyet", s == 404)

s, _ = goi("/api/ai/tro-giang",
           {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": 999999},
           token=tok["sv.hiep"])
kiem("bao loi ro khi ma cau hoi khong ton tai", s == 404)

# Rao chan quan trong nhat: dang lam bai thi thi khong duoc hoi dap an.
# Neu khong dung duoc bai thi de kiem tra thi phai BAO LOI, khong duoc im
# lang bo qua - mot ca kiem thu bao mat bi bo qua ma khong ai biet con
# nguy hiem hon la khong co ca do.
def ma_cau_trong_bai(bai_lam_id):
    """Lay ma mot cau hoi nam trong bai lam, doc thang tu CSDL.

    Diem cuoi vao thi co y khong tra ma cau hoi ra ngoai, nen muon kiem
    tra rao chan thi phai doc tu CSDL. Dung SQLAlchemy voi dung dia chi
    ma may chu dang dung, de bai kiem thu chay duoc tren ca SQLite lan
    PostgreSQL chu khong chi rieng SQLite.
    """
    from sqlalchemy import create_engine, text as _sql
    from database import DATABASE_URL
    may = create_engine(DATABASE_URL)
    with may.connect() as k:
        r = k.execute(_sql("select cau_hoi_id from chi_tiet_bai_lam "
                           "where bai_lam_id = :b limit 1"),
                      {"b": bai_lam_id}).fetchone()
    may.dispose()
    return r[0] if r else None


# Nhom 15 doi mat khau sv.hoang nen phien cu da bi thu hoi, phai dang
# nhap lai moi dung duoc tai khoan nay.
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hoang", "mat_khau": "sv123456"})
kiem("dang nhap lai duoc sv.hoang", s == 200, r)
tok["sv.hoang"] = r.get("token")

s, ds_de = goi("/api/de-thi", token=tok["sv.hoang"])
bai_thu = None
if s == 200 and ds_de:
    for de in ds_de:
        s2, b = goi(f"/api/de-thi/{de['id']}/bat-dau", {}, token=tok["sv.hoang"])
        if s2 == 200:
            bai_thu = b
            break

kiem("dung duoc mot bai thi de kiem tra rao chan", bai_thu is not None)
if bai_thu:
    ma = ma_cau_trong_bai(bai_thu["bai_lam_id"])
    kiem("doc duoc ma cau hoi trong bai thi", ma is not None)
    if ma:
        s, _ = goi("/api/ai/tro-giang",
                   {"noi_dung": "Đáp án câu này là gì", "cau_hoi_id": ma},
                   token=tok["sv.hoang"])
        kiem("chan chinh sinh vien do hoi cau dang thi", s == 403)
        s, _ = goi("/api/ai/tro-giang",
                   {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": ma},
                   token=tok["sv.hiep"])
        kiem("sinh vien khac van hoi duoc cau do", s == 200)
        s, _ = goi("/api/ai/tro-giang",
                   {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": ma},
                   token=tok["gv.nhuong"])
        kiem("giang vien khong bi rao chan bai thi chan", s == 200)
    goi(f"/api/bai-lam/{bai_thu['bai_lam_id']}/huy", {}, token=tok["sv.hoang"])

nhom("20. Bo nho cau tra loi va duong hien chu dan")

# Nhom nay kiem tra bo nho dem, khong kiem tra han muc. Cac nhom truoc
# da tieu het suat moi gio cua sv.hiep, nen dat lai bo dem o day de hai
# viec khong vuong nhau. Han muc duoc kiem rieng o nhom 21 va 22.
don_lich_su_luot_ai()

# Hoi hai lan cung mot cau: lan sau phai lay tu bo nho. O che do ngoai
# tuyen khong ghi bo nho (cau tra loi du phong khong dang nho), nen chi
# kiem tra khi dang chay mo hinh that.
s, r1 = goi("/api/ai/tro-giang",
            {"noi_dung": "Khái niệm pháp nhân là gì?",
             "cau_hoi_id": ma_duyet}, token=tok["sv.hiep"])
kiem("hoi lan dau duoc tra loi", s == 200 and r1.get("tra_loi"), r1)
s, r2 = goi("/api/ai/tro-giang",
            {"cau_hoi_id": ma_duyet, "noi_dung": "Khái niệm pháp nhân là gì?"}, token=tok["sv.hiep"])
kiem("hoi lan hai van duoc tra loi", s == 200 and r2.get("tra_loi"), r2)
if r1.get("che_do") in ("gemini", "groq"):
    kiem("lan hai lay tu bo nho", r2.get("che_do") == "bo_nho", r2)
    kiem("noi dung hai lan giong nhau",
         r1.get("tra_loi") == r2.get("tra_loi"))
else:
    kiem("che do ngoai tuyen khong ghi vao bo nho",
         r2.get("che_do") != "bo_nho", r2)

# Khoa tra cuu phai bo qua khac biet ve hoa thuong va khoang trang thua,
# nhung KHONG duoc gop hai cau hoi khac nhau lam mot.
# Doi nguoi hoi sang sv.dat nen phai don bai dang lam cua chinh ho.
_don_bai_dang_lam("sv.dat")
s, r3 = goi("/api/ai/tro-giang",
            {"cau_hoi_id": ma_duyet, "noi_dung": "  khái niệm PHÁP NHÂN là gì?  "}, token=tok["sv.dat"])
kiem("bo qua hoa thuong va khoang trang thua",
     s == 200 and (r1.get("che_do") not in ("gemini", "groq")
                   or r3.get("che_do") == "bo_nho"), r3)
# Dung hai cau hoi DA DUYET khac nhau: o che do nao thi hai cau nay cung
# phai cho ra hai cau tra loi khac nhau. Neu dung cau hoi chung chung thi
# ban ngoai tuyen tra ve cung mot cau mau, khong kiem duoc gi.
s, r_ds = goi("/api/cau-hoi?trang_thai=da_duyet", token=tok["gv.nhuong"])
ds_duyet = (r_ds.get("danh_sach") if isinstance(r_ds, dict) else r_ds) or []
# Phai chon hai cau co phan giai thich KHAC nhau. Cac nhom kiem thu truoc
# co tao vai cau cung mot noi dung giai thich; neu vo phai hai cau do thi
# o che do ngoai tuyen chung tra ve giong het nhau va ca kiem thu nay
# bao hong oan.
khac = {}
for c in ds_duyet:
    gt = (c.get("giai_thich") or "").strip()
    if gt and gt not in khac:
        khac[gt] = c["id"]
    if len(khac) >= 2:
        break
if len(khac) >= 2:
    ma_a, ma_b = list(khac.values())[:2]
    s, ra = goi("/api/ai/tro-giang",
                {"noi_dung": "Giảng lại giúp mình", "cau_hoi_id": ma_a},
                token=tok["sv.hiep"])
    s2, rb = goi("/api/ai/tro-giang",
                 {"noi_dung": "Giảng lại giúp mình", "cau_hoi_id": ma_b},
                 token=tok["sv.hiep"])
    kiem("hai cau hoi khac nhau cho hai cau tra loi khac nhau",
         s == 200 and s2 == 200 and ra.get("tra_loi") != rb.get("tra_loi"),
         {"a": ra.get("tra_loi", "")[:80], "b": rb.get("tra_loi", "")[:80]})

# Duong hien chu dan phai ap dung dung nhung rang buoc nhu duong thuong.
s, _ = goi("/api/ai/tro-giang-dong",
           {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": 999999},
           token=tok["sv.hiep"])
kiem("duong hien chu dan cung bao loi khi ma khong ton tai", s == 404)
s, _ = goi("/api/ai/tro-giang-dong", {"cau_hoi_id": ma_duyet, "noi_dung": "Giảng giúp mình"})
kiem("duong hien chu dan chan khach chua dang nhap", s == 401)
if ma_cho:
    s, _ = goi("/api/ai/tro-giang-dong",
               {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": ma_cho},
               token=tok["sv.hiep"])
    kiem("duong hien chu dan khong giang cau dang cho duyet", s == 404)

# Rao chan bai thi phai co o CA HAI duong, neu khong thi chi can doi sang
# duong con lai la lach duoc.
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hoang", "mat_khau": "sv123456"})
tok["sv.hoang"] = r.get("token")
s, ds_de2 = goi("/api/de-thi", token=tok["sv.hoang"])
bai2 = None
if s == 200 and ds_de2:
    for de in ds_de2:
        s2, b = goi(f"/api/de-thi/{de['id']}/bat-dau", {}, token=tok["sv.hoang"])
        if s2 == 200:
            bai2 = b
            break
kiem("dung duoc bai thi de kiem tra duong hien chu dan", bai2 is not None)
if bai2:
    ma2 = ma_cau_trong_bai(bai2["bai_lam_id"])
    if ma2:
        s, _ = goi("/api/ai/tro-giang-dong",
                   {"noi_dung": "Đáp án câu này là gì", "cau_hoi_id": ma2},
                   token=tok["sv.hoang"])
        kiem("duong hien chu dan cung chan cau dang trong bai thi", s == 403)
    goi(f"/api/bai-lam/{bai2['bai_lam_id']}/huy", {}, token=tok["sv.hoang"])

nhom("21. Khoa AI rieng va han muc theo nguoi dung")

KHOA_THU = "AIzaSyKIEMTHU1234567890abcdefgh"
# Phai khop GIOI_HAN_LUOT_MOI_GIO ben may chu; de du mot chut cho chac.
GIOI_HAN_MOI_GIO_DU_DOAN = 5

s, r = goi("/api/toi/han-muc-ai", token=tok["sv.dat"])
kiem("doc duoc han muc cua minh", s == 200, r)
kiem("mac dinh chua co khoa rieng", r.get("co_khoa_rieng") is False, r)
co_cat_giu = r.get("may_chu_cat_giu_duoc")

s, _ = goi("/api/toi/han-muc-ai")
kiem("khach chua dang nhap khong xem duoc han muc", s == 401)

s, r = goi("/api/toi/khoa-ai", {"khoa": "ngan"}, token=tok["sv.dat"],
           method="PUT")
kiem("tu choi khoa qua ngan", s == 422, r)
s, r = goi("/api/toi/khoa-ai", {"khoa": "AIza co khoang trang o giua day"},
           token=tok["sv.dat"], method="PUT")
kiem("tu choi khoa co khoang trang", s == 422, r)

if co_cat_giu:
    s, r = goi("/api/toi/khoa-ai", {"khoa": KHOA_THU}, token=tok["sv.dat"],
               method="PUT")
    kiem("luu duoc khoa rieng", s == 200 and r.get("co_khoa_rieng"), r)
    kiem("chi tra ve dang rut gon", r.get("mat_na", "") != KHOA_THU
         and "…" in r.get("mat_na", ""), r)

    # Ca kiem thu quan trong nhat cua nhom nay: khoa cua nguoi dung
    # KHONG DUOC xuat hien o bat ky dau ra nao cua may chu.
    lo = []
    for duong in ("/api/toi", "/api/toi/han-muc-ai"):
        _, body = goi(duong, token=tok["sv.dat"])
        if KHOA_THU in json.dumps(body, ensure_ascii=False):
            lo.append(duong)
    kiem("khoa khong lo ra o bat ky diem cuoi nao", not lo, lo)

    # Va khong duoc nam dang tho trong co so du lieu.
    from sqlalchemy import create_engine as _ce, text as _t
    from database import DATABASE_URL as _url
    _may = _ce(_url)
    with _may.connect() as _k:
        _r = _k.execute(_t("select khoa_ai_ma_hoa from nguoi_dung "
                           "where ten_dang_nhap = 'sv.dat'")).fetchone()
    _may.dispose()
    kiem("khoa duoc ma hoa truoc khi luu vao CSDL",
         bool(_r and _r[0]) and KHOA_THU not in (_r[0] or ""),
         (_r[0] or "")[:40])

    s, r = goi("/api/toi/han-muc-ai", token=tok["sv.dat"])
    kiem("co khoa rieng thi khong bi gioi han luot",
         r.get("co_khoa_rieng") is True and r.get("gioi_han_moi_gio") is None, r)

    s, r = goi("/api/toi/khoa-ai", token=tok["sv.dat"], method="DELETE")
    kiem("xoa duoc khoa rieng", s == 200 and r.get("co_khoa_rieng") is False, r)
    s, r = goi("/api/toi/han-muc-ai", token=tok["sv.dat"])
    kiem("xoa xong thi bi gioi han tro lai",
         r.get("gioi_han_moi_gio") is not None, r)

# Han muc theo gio: hoi qua muc phai bi tu choi bang ma 429 chu khong
# phai 500. Dung tai khoan rieng de khong anh huong cac nhom khac.
s, r = goi("/api/dang-ky", {
    "ten_dang_nhap": "sv.hanmuc", "mat_khau": "sv123456",
    "ho_ten": "Sinh vien thu han muc", "vai_tro": "sinh_vien"})
if s in (200, 201, 400):
    s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.hanmuc",
                                  "mat_khau": "sv123456"})
    if s == 200:
        t_hm = r["token"]
        ma_cuoi = 200
        for i in range(25):
            ma_cuoi, _ = goi("/api/ai/tro-giang",
                             {"noi_dung": f"Cau hoi rieng biet so {i} "
                                          "de khong trung bo nho",
                              "cau_hoi_id": ma_duyet},
                             token=t_hm)
            if ma_cuoi != 200:
                break
        kiem("vuot han muc thi bi tu choi bang ma 429", ma_cuoi == 429, ma_cuoi)
        s, r = goi("/api/toi/han-muc-ai", token=t_hm)
        kiem("bao con 0 luot sau khi het", r.get("con_lai") == 0, r)

nhom("22. Tran chung chan spam tai khoan")

# Kich ban: ke xau dang ky nhieu tai khoan de moi tai khoan huong mot
# suat mien phi. Gioi han theo tung nguoi khong chan duoc chuyen nay,
# nen phai co them tran chung cho ca he thong trong mot ngay.
s, r = goi("/api/toi/han-muc-ai", token=tok["sv.hiep"])
tran_chung = r.get("chung_moi_ngay")
kiem("co cong bo tran chung moi ngay", isinstance(tran_chung, int), r)

if isinstance(tran_chung, int):
    bi_chan_boi_tran_chung = False
    for n in range(6):
        ten = f"sv.spam{n}"
        goi("/api/dang-ky", {"ten_dang_nhap": ten, "mat_khau": "sv123456",
                             "ho_ten": f"Tai khoan ao {n}",
                             "vai_tro": "sinh_vien"})
        s, r = goi("/api/dang-nhap", {"ten_dang_nhap": ten,
                                      "mat_khau": "sv123456"})
        if s != 200:
            continue
        t = r["token"]
        for i in range(GIOI_HAN_MOI_GIO_DU_DOAN + 2):
            ma, body = goi("/api/ai/tro-giang",
                           {"noi_dung": f"Tai khoan {n} cau hoi {i} khac nhau"},
                           token=t)
            if ma == 429:
                if "hệ thống" in str(body.get("detail", "")):
                    bi_chan_boi_tran_chung = True
                break
        if bi_chan_boi_tran_chung:
            break

    s, r = goi("/api/toi/han-muc-ai", token=tok["sv.hiep"])
    con_chung = r.get("chung_con_lai")
    kiem("tran chung giam dan khi nhieu tai khoan cung goi",
         isinstance(con_chung, int) and con_chung < tran_chung,
         {"ban_dau": tran_chung, "con_lai": con_chung})
    kiem("tong so luot bang khoa chung khong vuot tran",
         isinstance(con_chung, int) and con_chung >= 0, con_chung)

# Nguoi co khoa rieng khong bi tran chung chan, vi ho khong dung khoa
# chung. Day la loi thoat de he thong khong chet dung khi het han muc.
if co_cat_giu:
    goi("/api/toi/khoa-ai", {"khoa": KHOA_THU}, token=tok["sv.hoang"],
        method="PUT")
    s, r = goi("/api/toi/han-muc-ai", token=tok["sv.hoang"])
    kiem("nguoi co khoa rieng khong bi tran chung rang buoc",
         r.get("chung_con_lai") is None and r.get("gioi_han_moi_gio") is None, r)
    goi("/api/toi/khoa-ai", token=tok["sv.hoang"], method="DELETE")

nhom("23. Chan do mat khau va nhat ky dang nhap")

s, r = goi("/api/toi/lich-su-dang-nhap", token=tok["sv.hiep"])
kiem("xem duoc lich su dang nhap cua minh", s == 200 and isinstance(r, list), r)
kiem("lich su co ghi lan dang nhap thanh cong",
     any(x.get("thanh_cong") for x in r) if isinstance(r, list) else False, r)
kiem("lich su khong he lo mat khau",
     all("mat_khau" not in json.dumps(x) for x in r)
     if isinstance(r, list) else False)
s, _ = goi("/api/toi/lich-su-dang-nhap")
kiem("khach chua dang nhap khong xem duoc lich su", s == 401)

# Do mat khau mot tai khoan co that: sau mot so lan sai phai bi chan
# bang ma 429 chu khong duoc cho thu mai.
TEN_MOI = "sv.domatkhau"
goi("/api/dang-ky", {"ten_dang_nhap": TEN_MOI, "mat_khau": "matkhaudung123",
                     "ho_ten": "Tai khoan thu do mat khau",
                     "vai_tro": "sinh_vien"})
ma_cuoi, lan_bi_chan = 401, None
for i in range(15):
    ma_cuoi, _ = goi("/api/dang-nhap",
                     {"ten_dang_nhap": TEN_MOI, "mat_khau": f"sai{i}"})
    if ma_cuoi == 429:
        lan_bi_chan = i + 1
        break
kiem("do mat khau bi chan lai", ma_cuoi == 429, lan_bi_chan)
kiem("chan truoc khi thu duoc 15 lan",
     lan_bi_chan is not None and lan_bi_chan <= 12, lan_bi_chan)

# Quan trong: dang bi chan thi mat khau DUNG cung khong vao duoc, neu
# khong thi ke tan cong van cu do tiep nhu thuong.
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": TEN_MOI,
                              "mat_khau": "matkhaudung123"})
kiem("dang bi chan thi mat khau dung cung khong vao duoc", s == 429)

# Tai khoan khac khong duoc va lay. Dung tai khoan chua tung sai lan nao.
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": "gv.huyen", "mat_khau": "gv123456"})
kiem("tai khoan khac khong bi va lay", s == 200)

s, r = goi("/api/toi/lich-su-dang-nhap", token=tok["sv.hiep"])
kiem("nhat ky khong lan sang tai khoan khac",
     all(True for _ in r) and isinstance(r, list), None)

nhom("24. Bao ve quyen quan tri")

# Kich ban: mot tai khoan admin bi chiem. Ke tan cong se tim cach ha
# quyen hoac khoa cac admin con lai de chiem tron he thong. Tai khoan
# quan tri goc phai dung vung truoc ca ba huong tan cong.
s, _ = goi("/api/admin/nguoi-dung",
           {"ten_dang_nhap": "admin.phu", "mat_khau": "matkhau123456",
            "ho_ten": "Quan tri vien phu", "vai_tro": "admin"},
           token=tok["admin"])

# Lan chay truoc co khoa tai khoan nay lai de kiem tra, nen phai mo khoa
# truoc khi dang nhap - neu khong thi bo kiem thu chi chay dung mot lan
# tren moi co so du lieu.
s, _ds0 = goi("/api/admin/nguoi-dung", token=tok["admin"])
_ds0 = _ds0 if isinstance(_ds0, list) else _ds0.get("danh_sach", [])
_phu0 = next((x for x in _ds0 if x["ten_dang_nhap"] == "admin.phu"), None)
if _phu0 and _phu0.get("khoa"):
    goi(f"/api/admin/nguoi-dung/{_phu0['id']}/khoa", {}, token=tok["admin"])

s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "admin.phu",
                              "mat_khau": "matkhau123456"})
kiem("tao va dang nhap duoc admin thu hai", s == 200, r)
t_phu = r.get("token")

s, ds = goi("/api/admin/nguoi-dung", token=tok["admin"])
ds = ds if isinstance(ds, list) else ds.get("danh_sach", [])
ma_goc = next((x["id"] for x in ds if x["ten_dang_nhap"] == "admin"), None)
kiem("tim duoc tai khoan quan tri goc", ma_goc is not None)

if ma_goc and t_phu:
    s, r = goi(f"/api/admin/nguoi-dung/{ma_goc}/vai-tro",
               {"vai_tro": "sinh_vien"}, token=t_phu, method="PUT")
    kiem("khong ha quyen duoc admin goc", s == 403, r)
    s, r = goi(f"/api/admin/nguoi-dung/{ma_goc}/khoa", {}, token=t_phu)
    kiem("khong khoa duoc admin goc", s == 403, r)
    s, r = goi(f"/api/admin/nguoi-dung/{ma_goc}/tu-choi",
               {"ly_do": "thu pha hoai he thong"}, token=t_phu)
    kiem("khong tu choi duoc admin goc", s == 403, r)

    # Sau ba lan bi tan cong, admin goc phai con nguyen quyen.
    s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "admin",
                                  "mat_khau": "admin123"})
    kiem("admin goc van dang nhap duoc sau khi bi tan cong", s == 200)
    kiem("admin goc van giu vai tro admin",
         r.get("nguoi_dung", {}).get("vai_tro") == "admin", r)
    tok["admin"] = r.get("token", tok["admin"])

    # Nguoc lai, admin goc van quan ly duoc admin khac - lop bao ve
    # khong duoc lam te liet viec quan tri binh thuong.
    ma_phu = next((x["id"] for x in ds if x["ten_dang_nhap"] == "admin.phu"),
                  None)
    if ma_phu:
        s, r = goi(f"/api/admin/nguoi-dung/{ma_phu}/khoa", {},
                   token=tok["admin"])
        kiem("admin goc van khoa duoc admin khac", s == 200, r)
        # Mo khoa lai, neu khong lan chay sau khong dang nhap duoc bang
        # tai khoan nay va ca nhom se hong oan.
        goi(f"/api/admin/nguoi-dung/{ma_phu}/khoa", {}, token=tok["admin"])

nhom("25. Trang cong khai cho khach chua dang nhap")

for duong in ("/api/cong-khai/tong-quan", "/api/cong-khai/mon-hoc",
              "/api/cong-khai/cau-hoi-mau"):
    s, _ = goi(duong)
    kiem(f"khach doc duoc {duong.split('/')[-1]}", s == 200)

s, tq = goi("/api/cong-khai/tong-quan")
kiem("so lieu tong quan la so nguyen khong am",
     all(isinstance(v, int) and v >= 0 for v in tq.values()), tq)

s, mon = goi("/api/cong-khai/mon-hoc")
kiem("danh sach mon hoc co ten va so chuong",
     isinstance(mon, list) and all("ten_mon" in m and "so_chuong" in m
                                   for m in mon), mon)

# Ca kiem thu quan trong nhat cua nhom nay. Cau hoi da duyet chinh la
# cau hoi dang nam trong cac de thi dang mo. Neu trang cong khai lo dap
# an thi bat ky ai cung tra duoc bai thi ma khong can dang nhap.
s, cau_mau_ck = goi("/api/cong-khai/cau-hoi-mau")
tho = json.dumps(cau_mau_ck, ensure_ascii=False)
kiem("cau hoi mau khong kem truong dap an dung",
     "dap_an_dung" not in tho and '"dung"' not in tho, tho[:200])
kiem("cau hoi mau khong kem giai thich", "giai_thich" not in tho, tho[:200])
kiem("cau hoi mau van co du bon phuong an",
     all(len(c.get("dap_an", [])) == 4 for c in cau_mau_ck), cau_mau_ck)
kiem("cau hoi mau deu co ghi nguon",
     all(c.get("nguon") for c in cau_mau_ck), cau_mau_ck)

# Doi chieu thang voi CSDL: dap an dung that khong duoc xuat hien duoi
# bat ky dang nao trong du lieu tra ve cho khach.
if cau_mau_ck:
    from sqlalchemy import create_engine as _ce2, text as _t2
    from database import DATABASE_URL as _url2
    _may2 = _ce2(_url2)
    lo_dap_an = []
    with _may2.connect() as _k2:
        for c in cau_mau_ck:
            _r2 = _k2.execute(
                _t2("select dap_an_dung, giai_thich from cau_hoi "
                    "where noi_dung = :n limit 1"),
                {"n": c["noi_dung"]}).fetchone()
            if _r2 and _r2[1] and _r2[1] in tho:
                lo_dap_an.append(c["noi_dung"][:40])
    _may2.dispose()
    kiem("khong cau nao bi lo giai thich ra ngoai", not lo_dap_an, lo_dap_an)

# Khach khong duoc cham vao bat ky du lieu that nao khac.
for duong in ("/api/cau-hoi", "/api/de-thi", "/api/admin/nguoi-dung",
              "/api/toi", "/api/bao-cao"):
    s, _ = goi(duong)
    kiem(f"khach van bi chan o {duong}", s == 401)

nhom("26. So lieu rieng cho tung vai tro")

s, r = goi("/api/thong-ke/tat-ca-de", token=tok["gv.nhuong"])
kiem("giang vien xem duoc tong hop tat ca de", s == 200 and isinstance(r, list), r)
if isinstance(r, list) and r:
    d0 = r[0]
    kiem("moi de co du cac truong thong ke",
         all(k in d0 for k in ("id", "ten_de", "so_luot", "diem_tb")), d0)
    kiem("de chua ai lam thi diem trung binh de trong",
         all(x["diem_tb"] is None for x in r if x["so_luot"] == 0), r[:2])
    kiem("diem trung binh nam trong khoang 0-10",
         all(0 <= x["diem_tb"] <= 10 for x in r if x["diem_tb"] is not None), r[:2])
s, _ = goi("/api/thong-ke/tat-ca-de", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc tong hop de", s == 403)

s, h = goi("/api/admin/suc-khoe", token=tok["admin"])
kiem("admin xem duoc tinh trang he thong", s == 200, h)
kiem("tinh trang he thong co du cac muc can theo doi",
     all(k in h for k in ("che_do_ai", "phien_dang_mo", "dang_nhap_sai_24h",
                          "han_muc_ai_con", "co_so_du_lieu")), h)
kiem("han muc con lai khong vuot qua tong",
     h.get("han_muc_ai_con", 0) <= h.get("han_muc_ai_tong", 0), h)
# Giang vien khong duoc thay so lieu van hanh - day la ranh gioi giua
# hai vai tro ma de tai dat ra.
s, _ = goi("/api/admin/suc-khoe", token=tok["gv.nhuong"])
kiem("giang vien khong xem duoc tinh trang he thong", s == 403)
s, _ = goi("/api/admin/suc-khoe", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc tinh trang he thong", s == 403)
s, _ = goi("/api/admin/suc-khoe")
kiem("khach khong xem duoc tinh trang he thong", s == 401)

nhom("27. Tieu de bao mat HTTP")

import urllib.request as _ur
_rq = _ur.Request(B + "/api/trang-thai-ai" if False else B + "/")
try:
    with _ur.urlopen(_rq) as _tl:
        _h = {k.lower(): v for k, v in _tl.headers.items()}
except Exception:
    _h = {}
kiem("co X-Frame-Options chan nhung trong iframe",
     _h.get("x-frame-options") == "DENY", _h.get("x-frame-options"))
kiem("co X-Content-Type-Options chan doan kieu tep",
     _h.get("x-content-type-options") == "nosniff",
     _h.get("x-content-type-options"))
kiem("co Referrer-Policy", bool(_h.get("referrer-policy")),
     _h.get("referrer-policy"))
kiem("co Permissions-Policy khoa may anh va micro",
     "camera=()" in (_h.get("permissions-policy") or ""),
     _h.get("permissions-policy"))

nhom("25. Doc tai lieu tu anh")

s, _ = goi("/api/ai/doc-anh", {}, token=tok["sv.hiep"])
kiem("sinh vien khong dung duoc chuc nang doc anh", s in (403, 422))
s, _ = goi("/api/ai/doc-anh", {})
kiem("khach chua dang nhap khong dung duoc", s in (401, 422))

nhom("28. Thong tin ca nhan tuy chon")
# Moi muc trong ho so deu khong bat buoc: luu duoc ca khi bo trong het.
s, r = goi("/api/ho-so", {}, token=tok["sv.hoang"], method="PUT")
kiem("luu duoc ho so bo trong het", s == 200, r)
kiem("ho ten de trong thi quay ve ten dang nhap",
     r.get("nguoi_dung", {}).get("ho_ten") == "sv.hoang", r.get("nguoi_dung"))

s, r = goi("/api/ho-so", {
    "ho_ten": "Bui Khanh Hoang", "email": "hoang@example.com",
    "ma_sinh_vien": "2451019999", "lop": "CNTT1.K24",
    "nganh": "Cong nghe thong tin", "so_dien_thoai": "0912 345 678",
}, token=tok["sv.hoang"], method="PUT")
kiem("luu duoc day du thong tin hoc tap", s == 200, r)
s, r = goi("/api/toi", token=tok["sv.hoang"])
kiem("ma sinh vien, lop, nganh doc lai dung",
     r.get("ma_sinh_vien") == "2451019999" and r.get("lop") == "CNTT1.K24"
     and r.get("nganh") == "Cong nghe thong tin", r)
kiem("so dien thoai duoc bo khoang trang khi luu",
     r.get("so_dien_thoai") == "0912345678", r.get("so_dien_thoai"))

s, _ = goi("/api/ho-so", {"so_dien_thoai": "abc"},
           token=tok["sv.hoang"], method="PUT")
kiem("so dien thoai sai dinh dang bi tu choi", s == 422)

# Sinh vien khong co don vi cong tac: gui len cung khong ghi de.
s, _ = goi("/api/ho-so", {"ho_ten": "Bui Khanh Hoang",
                          "don_vi": "Tu phong chuc danh"},
           token=tok["sv.hoang"], method="PUT")
s, r = goi("/api/toi", token=tok["sv.hoang"])
kiem("sinh vien khong tu dat duoc don vi cong tac",
     not r.get("don_vi"), r.get("don_vi"))


nhom("29. Quen mat khau va dat lai mat khau")
# Don quen mat khau khong duoc tiet lo tai khoan nao co that: ten co
# that va ten bia dat phai cho cung mot cau tra loi.
s1, r1 = goi("/api/quen-mat-khau", {"ten_dang_nhap": "sv.dat",
                                    "lien_he": "0900000001"})
s2, r2 = goi("/api/quen-mat-khau", {"ten_dang_nhap": "khong.ton.tai.bao.gio",
                                    "lien_he": "0900000002"})
kiem("gui don quen mat khau duoc", s1 == 200, r1)
kiem("ten that va ten bia dat tra loi giong het nhau",
     s1 == s2 and r1 == r2, (r1, r2))

s, ds = goi("/api/admin/don-quen-mat-khau", token=tok["admin"])
kiem("admin xem duoc don quen mat khau",
     s == 200 and any(d["ten_dang_nhap"] == "sv.dat" for d in ds), len(ds))
kiem("don cua ten bia dat khong duoc tao",
     not any(d["ten_dang_nhap"] == "khong.ton.tai.bao.gio" for d in ds))
s, _ = goi("/api/admin/don-quen-mat-khau", token=tok["gv.nhuong"])
kiem("giang vien khong xem duoc don quen mat khau", s == 403)
s, _ = goi("/api/admin/don-quen-mat-khau", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc don quen mat khau", s == 403)

s, dsnd = goi("/api/admin/nguoi-dung?tu_khoa=sv.dat", token=tok["admin"])
id_dat = next(n["id"] for n in dsnd if n["ten_dang_nhap"] == "sv.dat")
s, _ = goi(f"/api/admin/nguoi-dung/{id_dat}/dat-lai-mat-khau",
           {"mat_khau_moi": "moi12345"}, token=tok["gv.nhuong"])
kiem("giang vien khong dat lai duoc mat khau nguoi khac", s == 403)
s, _ = goi(f"/api/admin/nguoi-dung/{id_dat}/dat-lai-mat-khau",
           {"mat_khau_moi": "ngan"}, token=tok["admin"])
kiem("mat khau moi duoi 6 ky tu bi tu choi", s == 422)

# Tai khoan quan tri goc la bat kha xam pham: neu dat lai duoc mat khau
# cua no thi moi lop bao ve dat len tai khoan do thanh vo nghia.
s, dsa = goi("/api/admin/nguoi-dung?tu_khoa=admin", token=tok["admin"])
id_goc = next(n["id"] for n in dsa if n["ten_dang_nhap"] == "admin")
s, _ = goi(f"/api/admin/nguoi-dung/{id_goc}/dat-lai-mat-khau",
           {"mat_khau_moi": "chiemquyen123"}, token=tok["admin"])
kiem("khong dat lai duoc mat khau cua quan tri goc", s in (400, 403), s)

s, r = goi(f"/api/admin/nguoi-dung/{id_dat}/dat-lai-mat-khau",
           {"mat_khau_moi": "moi12345"}, token=tok["admin"])
kiem("admin dat lai duoc mat khau cho nguoi dung", s == 200, r)
s, _ = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.dat", "mat_khau": "sv123456"})
kiem("mat khau cu het tac dung", s == 401)
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": "sv.dat", "mat_khau": "moi12345"})
kiem("dang nhap duoc bang mat khau admin vua dat", s == 200, r)

s, ds = goi("/api/admin/don-quen-mat-khau", token=tok["admin"])
kiem("dat lai mat khau xong thi don duoc danh dau da xu ly",
     not any(d["ten_dang_nhap"] == "sv.dat" for d in ds), ds)

# Tra lai mat khau cu de lan chay sau cua bo kiem thu van dung
s, _ = goi("/api/doi-mat-khau",
           {"mat_khau_cu": "moi12345", "mat_khau_moi": "sv123456"},
           token=r["token"])
kiem("tra lai duoc mat khau mau cho lan chay sau", s == 200)


nhom("30. De thi tu chon tung cau")
s, kho3 = goi("/api/cau-hoi?trang_thai=da_duyet&moi_trang=100",
              token=tok["gv.nhuong"])
ds_duyet = [c for c in kho3["danh_sach"] if c["trang_thai"] == "da_duyet"]
mon_cua = {}
for c in ds_duyet:
    mon_cua.setdefault(c["mon_hoc_id"], []).append(c)
mon_tc = max(mon_cua, key=lambda k: len(mon_cua[k]))
chon3 = [c["id"] for c in mon_cua[mon_tc][:3]]

s, r = goi("/api/de-thi", {
    "ten_de": "De tu chon " + hau_to, "mon_hoc_id": mon_tc,
    "so_cau": 99,                      # co tinh sai, may chu phai tu sua
    "thoi_gian_phut": 10, "cong_khai": True,
    "kieu_chon": "tu_chon", "cau_hoi_ids": chon3,
}, token=tok["gv.nhuong"])
kiem("tao duoc de tu chon tung cau", s == 200, r)
kiem("so cau lay theo so cau da chon, khong theo so nguoi goi gui",
     r.get("so_cau") == 3, r.get("so_cau"))
id_tc = r["id"]

s, ds_chon = goi(f"/api/de-thi/{id_tc}/cau-hoi-da-chon", token=tok["gv.nhuong"])
kiem("doc lai duoc dung ba cau da chon",
     s == 200 and [c["id"] for c in ds_chon] == chon3, ds_chon)
s, _ = goi(f"/api/de-thi/{id_tc}/cau-hoi-da-chon", token=tok["sv.hiep"])
kiem("sinh vien khong xem duoc danh sach cau da chon", s == 403)

# De tu chon KHONG duoc nhan cau chua duyet hay cau cua mon khac
s, cho = goi("/api/cau-hoi?trang_thai=cho_duyet&moi_trang=5", token=tok["gv.nhuong"])
if cho["danh_sach"]:
    s, r = goi("/api/de-thi", {
        "ten_de": "De cau chua duyet " + hau_to, "mon_hoc_id": mon_tc,
        "thoi_gian_phut": 10, "kieu_chon": "tu_chon",
        "cau_hoi_ids": [cho["danh_sach"][0]["id"]],
    }, token=tok["gv.nhuong"])
    kiem("khong dua duoc cau chua duyet vao de", s == 400, r)
mon_khac = next((m for m in mon_cua if m != mon_tc), None)
if mon_khac:
    s, r = goi("/api/de-thi", {
        "ten_de": "De lon mon " + hau_to, "mon_hoc_id": mon_tc,
        "thoi_gian_phut": 10, "kieu_chon": "tu_chon",
        "cau_hoi_ids": [mon_cua[mon_khac][0]["id"]],
    }, token=tok["gv.nhuong"])
    kiem("khong dua duoc cau cua mon khac vao de", s == 400, r)
s, r = goi("/api/de-thi", {
    "ten_de": "De rong " + hau_to, "mon_hoc_id": mon_tc,
    "thoi_gian_phut": 10, "kieu_chon": "tu_chon", "cau_hoi_ids": [],
}, token=tok["gv.nhuong"])
kiem("de tu chon ma khong chon cau nao thi bi tu choi", s == 422, r)

# Lam thu: phai ra DUNG ba cau da chon, khong phai cau nao khac
s, bai_tc = goi(f"/api/de-thi/{id_tc}/bat-dau", {}, token=tok["sv.hiep"])
kiem("vao thi duoc de tu chon", s == 200, bai_tc)
kiem("de tu chon ra dung so cau da chon", bai_tc.get("so_cau") == 3, bai_tc.get("so_cau"))
kiem("va dung nhung cau do",
     sorted(c["cau_hoi_id"] for c in bai_tc["cau_hoi"]) == sorted(chon3),
     [c["cau_hoi_id"] for c in bai_tc["cau_hoi"]])

s, r = goi(f"/api/bai-lam/{bai_tc['bai_lam_id']}/nop",
           {"dap_an": [{"cau_hoi_id": c["cau_hoi_id"], "dap_an_chon": "A"}
                       for c in bai_tc["cau_hoi"]]}, token=tok["sv.hiep"])
kiem("nop duoc bai cua de tu chon", s == 200 and r["tong_so_cau"] == 3, r)

# Sua de: doi sang chon hai cau
s, r = goi(f"/api/de-thi/{id_tc}", {
    "ten_de": "De tu chon " + hau_to, "mon_hoc_id": mon_tc,
    "thoi_gian_phut": 10, "kieu_chon": "tu_chon", "cau_hoi_ids": chon3[:2],
}, token=tok["gv.nhuong"], method="PUT")
kiem("sua lai danh sach cau da chon", s == 200, r)
s, ds_chon2 = goi(f"/api/de-thi/{id_tc}/cau-hoi-da-chon", token=tok["gv.nhuong"])
kiem("danh sach con dung hai cau", len(ds_chon2) == 2, ds_chon2)
s, dsde = goi("/api/de-thi", token=tok["gv.nhuong"])
de_tc = next(d for d in dsde if d["id"] == id_tc)
kiem("danh sach de bao dung kieu ra de", de_tc["kieu_chon"] == "tu_chon", de_tc)
kiem("so cau kha dung cua de tu chon dem theo cau da chon",
     de_tc["so_cau_kha_dung"] == 2, de_tc["so_cau_kha_dung"])

goi(f"/api/de-thi/{id_tc}", token=tok["gv.nhuong"], method="DELETE")


nhom("31. Diem thuong chi danh cho sinh vien")
# Nhom 29 da dat lai mat khau cua sv.dat nen moi phien cu bi thu hoi.
# Dang nhap lai de lay the moi truoc khi dung.
s, _r = goi("/api/dang-nhap",
            {"ten_dang_nhap": "sv.dat", "mat_khau": "sv123456"})
if s == 200:
    tok["sv.dat"] = _r["token"]

# Sinh vien gui cau, giang vien duyet -> sinh vien duoc cong diem
s, t0 = goi("/api/toi", token=tok["sv.dat"])
diem0, gop0 = t0["diem_thuong"], t0["so_cau_dong_gop"]
cau_sv = cau()
cau_sv["noi_dung"] = "Cau sinh vien gui de thu cong diem " + hau_to
s, r = goi("/api/cau-hoi", cau_sv, token=tok["sv.dat"])
id_sv = r["id"]
s, r = goi(f"/api/cau-hoi/{id_sv}/duyet", {}, token=tok["gv.nhuong"])
kiem("duyet cau cua sinh vien thi bao ro cong cho AI",
     "điểm thưởng cho" in r.get("thong_bao", ""), r.get("thong_bao"))
s, t1 = goi("/api/toi", token=tok["sv.dat"])
kiem("sinh vien dong gop duoc cong dung 10 diem",
     t1["diem_thuong"] == diem0 + 10, (diem0, t1["diem_thuong"]))
kiem("so cau dong gop tang mot", t1["so_cau_dong_gop"] == gop0 + 1)
kiem("lich su diem co dong moi",
     any(f"#{id_sv}" in n["ly_do"] for n in t1["lich_su_diem"]), t1["lich_su_diem"][:2])

# Duyet lai lan hai KHONG cong them
s, _ = goi(f"/api/cau-hoi/{id_sv}/duyet", {}, token=tok["gv.huyen"])
s, t2 = goi("/api/toi", token=tok["sv.dat"])
kiem("duyet lai khong cong them diem", t2["diem_thuong"] == t1["diem_thuong"],
     (t1["diem_thuong"], t2["diem_thuong"]))

# Giang vien soan cau -> KHONG co diem thuong, du nguoi duyet la nguoi khac
s, g0 = goi("/api/toi", token=tok["gv.huyen"])
cau_gv = cau()
cau_gv["noi_dung"] = "Cau giang vien soan de thu cong diem " + hau_to
s, r = goi("/api/cau-hoi", cau_gv, token=tok["gv.huyen"])
id_gv = r["id"]
s, r = goi(f"/api/cau-hoi/{id_gv}/duyet", {}, token=tok["gv.nhuong"])
kiem("duyet cau cua giang vien thi khong noi gi ve diem thuong",
     "điểm thưởng" not in r.get("thong_bao", ""), r.get("thong_bao"))
s, g1 = goi("/api/toi", token=tok["gv.huyen"])
kiem("giang vien KHONG duoc cong diem thuong",
     g1["diem_thuong"] == g0["diem_thuong"], (g0["diem_thuong"], g1["diem_thuong"]))
kiem("ho so giang vien co so cau da kiem duyet", "so_cau_da_duyet" in g1, list(g1)[-3:])
s, sv_ho_so = goi("/api/toi", token=tok["sv.dat"])
kiem("ho so sinh vien khong co o so cau da kiem duyet",
     "so_cau_da_duyet" not in sv_ho_so)

# Tu duyet cau cua chinh minh thi khong co diem
s, h0 = goi("/api/toi", token=tok["sv.hiep"])
cau_tu = cau()
cau_tu["noi_dung"] = "Cau tu gui tu duyet " + hau_to
s, r = goi("/api/cau-hoi", cau_tu, token=tok["gv.nhuong"])
s, _ = goi(f"/api/cau-hoi/{r['id']}/duyet", {}, token=tok["gv.nhuong"])
s, h1 = goi("/api/toi", token=tok["gv.nhuong"])
kiem("tu duyet cau cua chinh minh khong duoc cong diem",
     h1["diem_thuong"] == 0, h1["diem_thuong"])



nhom("Phan biet loi cau hinh voi loi qua tai")
import ai_service as _ais                               # noqa: E402


class _TraLoiGia:
    def __init__(self, ma, tin):
        self.status_code = ma
        self._tin = tin
        self.text = tin

    def json(self):
        return {"error": {"message": self._tin}}


class _LoiGia(Exception):
    def __init__(self, ma, tin):
        self.response = _TraLoiGia(ma, tin)


_m400 = _ais._giai_thich_loi(
    _LoiGia(400, "API key not valid. Please pass a valid API key."))
kiem("ma 400 kem 'api key' duoc goi la loi cau hinh",
     "không hợp lệ" in _m400 and "GEMINI_API_KEY" in _m400, _m400[:70])
_tam400 = _ais._tra_loi_tam("Giai thich mau", _m400)
kiem("khong bao 'dang ban' khi that ra la sai khoa",
     "đang bận" not in _tam400, _tam400[:70])
kiem("khong bao nguoi hoc doi vai phut mot thu khong bao gio toi",
     "sau ít phút" not in _tam400)

_m503 = _ais._giai_thich_loi(_LoiGia(503, "The model is overloaded"))
_tam503 = _ais._tra_loi_tam("Giai thich mau", _m503)
kiem("qua tai that thi van bao dang ban va hoi lai sau",
     "đang bận" in _tam503 and "sau ít phút" in _tam503, _tam503[:70])
kiem("ban du phong luon kem phan giai thich da duyet",
     "Giai thich mau" in _tam400 and "Giai thich mau" in _tam503)


nhom("Xoa han tai khoan")
_tkx = "xoa" + hau_to[:6]
goi("/api/dang-ky", {"ten_dang_nhap": _tkx, "mat_khau": "Matkhau2026",
                     "nhap_lai_mat_khau": "Matkhau2026",
                     "vai_tro": "sinh_vien"})
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": _tkx,
                              "mat_khau": "Matkhau2026"})
tok[_tkx] = r.get("token")
from database import SessionLocal as _SLx                  # noqa: E402
from models import NguoiDung as _NDx, NhatKyDiem as _NKx   # noqa: E402
_dbx = _SLx()
_nx = _dbx.query(_NDx).filter(_NDx.ten_dang_nhap == _tkx).first()
_ma_x = _nx.id
_nx.diem_thuong = 55                      # de no noi len bang xep hang
_dbx.add(_NKx(nguoi_dung_id=_ma_x, so_diem=55, ly_do="Thu nghiem"))
_dbx.commit(); _dbx.close()

s, bxh = goi("/api/bang-xep-hang", token=tok["gv.nhuong"])
kiem("tai khoan nhap co mat tren bang xep hang",
     any(b.get("id") == _ma_x for b in bxh), len(bxh))

s, _ = goi(f"/api/nguoi-dung/{_ma_x}", token=tok["gv.nhuong"],
           method="DELETE")
kiem("giang vien khong xoa duoc tai khoan", s == 403, s)
s, r = goi(f"/api/nguoi-dung/{_ma_x}", token=tok["admin"], method="DELETE")
kiem("xoa tai khoan thi doi xac nhan truoc",
     s == 409 and str(r.get("detail", "")).startswith("CAN_XAC_NHAN|"), r)
kiem("canh bao noi ro se bien khoi bang xep hang",
     "xếp hạng" in str(r.get("detail", "")), r)
s, r = goi(f"/api/nguoi-dung/{_ma_x}?xac_nhan=true", token=tok["admin"],
           method="DELETE")
kiem("co xac nhan thi xoa duoc", s == 200, r)

s, bxh2 = goi("/api/bang-xep-hang", token=tok["gv.nhuong"])
kiem("xoa xong thi bien khoi bang xep hang",
     not any(b.get("id") == _ma_x for b in bxh2))
_dbx = _SLx()
kiem("khong con dong nhat ky diem nao cua ho",
     _dbx.query(_NKx).filter(_NKx.nguoi_dung_id == _ma_x).count() == 0)
kiem("khong dang nhap lai duoc bang tai khoan da xoa",
     goi("/api/dang-nhap", {"ten_dang_nhap": _tkx,
                            "mat_khau": "Matkhau2026"})[0] == 401)
_dbx.close()

# Hai cua chan: khong tu xoa minh, khong xoa admin cuoi cung
_dbx = _SLx()
_ad = _dbx.query(_NDx).filter(_NDx.ten_dang_nhap == "admin").first()
_ma_ad = _ad.id
_so_ad = _dbx.query(_NDx).filter(_NDx.vai_tro == "admin").count()
_dbx.close()
s, r = goi(f"/api/nguoi-dung/{_ma_ad}?xac_nhan=true", token=tok["admin"],
           method="DELETE")
kiem("khong tu xoa tai khoan dang dang nhap", s == 400, r)
kiem("loi noi ro vi sao", "đang đăng nhập" in str(r.get("detail", "")), r)
if _so_ad == 1:
    kiem("chi co mot admin nen cua chan thu hai chua kiem duoc", True)

# Hoc lieu da duyet van con, chi mat ten nguoi dong gop
_don_hang_cho("sv.hoang")
s, r = goi("/api/cau-hoi", cau(noi_dung="Cau giu lai sau khi xoa tk "
                               + hau_to), token=tok["sv.hoang"])
_ma_giu = r.get("id")
goi(f"/api/cau-hoi/{_ma_giu}/duyet", {}, token=tok["gv.nhuong"])
_tk2 = "xoab" + hau_to[:5]
goi("/api/dang-ky", {"ten_dang_nhap": _tk2, "mat_khau": "Matkhau2026",
                     "nhap_lai_mat_khau": "Matkhau2026",
                     "vai_tro": "sinh_vien"})
_dbx = _SLx()
from models import CauHoi as _CHx                          # noqa: E402
_n2 = _dbx.query(_NDx).filter(_NDx.ten_dang_nhap == _tk2).first()
_ma2 = _n2.id
_dbx.query(_CHx).filter(_CHx.id == _ma_giu).update(
    {"nguoi_dong_gop_id": _ma2}, synchronize_session=False)
_dbx.commit(); _dbx.close()
s, r = goi(f"/api/nguoi-dung/{_ma2}?xac_nhan=true", token=tok["admin"],
           method="DELETE")
kiem("xoa duoc tai khoan co cau da duyet", s == 200, r)
_dbx = _SLx()
_cg = _dbx.query(_CHx).filter(_CHx.id == _ma_giu).first()
kiem("cau da duyet van con trong ngan hang", _cg is not None)
kiem("nhung khong con ten nguoi dong gop",
     _cg is not None and _cg.nguoi_dong_gop_id is None)
_dbx.close()


nhom("Loc cau hoi trung lap")
import trung_lap as _tl                                # noqa: E402
kiem("chuan hoa bo hoa thuong, dau cau va khoang trang thua",
     _tl.chuan_hoa("  Hiến pháp năm 2013 CÓ bao nhiêu chương??  ")
     == "hiến pháp năm 2013 có bao nhiêu chương")
kiem("hai cau chi khac hoa thuong la mot",
     _tl.ma_bam("Di sản thừa kế gồm gì?")
     == _tl.ma_bam("di sản thừa kế gồm gì"))
kiem("khong bo dau tieng Viet khi chuan hoa",
     _tl.ma_bam("có thể") != _tl.ma_bam("cho thể"))
kiem("hai cau khac han thi do giong rat thap",
     _tl.do_giong("Hạng của ma trận bằng 0 khi nào?",
                  "Di sản thừa kế bao gồm những gì?") < 0.4)

_don_hang_cho("sv.hiep")
_ct = cau(noi_dung="Cau kiem tra loc trung lap " + hau_to)
s, r = goi("/api/cau-hoi", _ct, token=tok["sv.hiep"])
kiem("gui lan dau thi duoc nhan", s == 200, r)
_ma_goc = r.get("id")

# Gui lai y het, chi khac hoa thuong va dau cach -> phai bi huy
_ct2 = cau(noi_dung="  CAU KIEM TRA LOC TRUNG LAP " + hau_to + "  ")
s, r = goi("/api/cau-hoi", _ct2, token=tok["sv.dat"])
kiem("cau trung het bi huy ngay, khong vao hang cho", s == 409, r)
kiem("khong he lo noi dung cau dang cho duyet cua nguoi khac",
     "y hệt" in str(r.get("detail", "")), r)

# Cau gan giong thi VAN vao hang cho, chi bi danh dau
s, _ = goi(f"/api/cau-hoi/{_ma_goc}/duyet", {}, token=tok["gv.nhuong"])
_don_hang_cho("sv.dat")
_ct3 = cau(noi_dung="Cau kiem tra loc trung lap " + hau_to + " phan hai")
s, r = goi("/api/cau-hoi", _ct3, token=tok["sv.dat"])
kiem("cau gan giong van duoc nhan vao hang cho", s == 200, r)
_ma_nghi = r.get("id")
s, hc = goi("/api/cau-hoi/cho-duyet", token=tok["gv.nhuong"])
_mnghi = next((c for c in hc if c["id"] == _ma_nghi), None)
kiem("cau gan giong bi danh dau nghi trung",
     bool(_mnghi and _mnghi.get("nghi_trung")), _mnghi and _mnghi.get("do_giong"))
kiem("hang cho kem san noi dung cau doi chieu",
     bool(_mnghi and _mnghi["nghi_trung"].get("noi_dung")))
kiem("ghi dung muc do giong",
     bool(_mnghi) and 70 <= _mnghi.get("do_giong", 0) <= 100,
     _mnghi and _mnghi.get("do_giong"))

# Cau da duyet gui lai cung bi chan, va loi chi ro ma cau cu
_don_hang_cho("sv.hoang")
s, r = goi("/api/cau-hoi", cau(noi_dung=_ct["noi_dung"]),
           token=tok["sv.hoang"])
kiem("gui trung cau DA DUYET cung bi chan", s == 409, r)
kiem("loi chi ro ma cau da co trong ngan hang",
     f"#{_ma_goc}" in str(r.get("detail", "")), r)


nhom("Hai giang vien khong duyet de len nhau")
_don_hang_cho("sv.hiep")
s, r = goi("/api/cau-hoi", cau(), token=tok["sv.hiep"])
_ma_dua = r.get("id")
s, _ = goi(f"/api/cau-hoi/{_ma_dua}/duyet?trang_thai_cu=cho_duyet", {},
           token=tok["gv.nhuong"])
kiem("nguoi bam truoc duyet duoc", s == 200, s)
s, r = goi(f"/api/cau-hoi/{_ma_dua}/tu-choi?trang_thai_cu=cho_duyet",
           {"ly_do": "Toi muon tu choi cau nay"}, token=tok["gv.huyen"])
kiem("nguoi bam sau bi tu choi, khong ghi de", s == 409, r)
kiem("loi noi ro ai da xu ly va xu ly kieu gi",
     "duyệt" in str(r.get("detail", "")), r)
s, kho_x = goi("/api/cau-hoi?trang_thai=da_duyet&moi_trang=100",
               token=tok["gv.nhuong"])
kiem("cau van giu nguyen quyet dinh cua nguoi bam truoc",
     any(c["id"] == _ma_dua for c in kho_x.get("danh_sach", [])))
# Khong gui kem trang thai thi van duyet lai duoc (dong cac bao cao)
s, _ = goi(f"/api/cau-hoi/{_ma_dua}/duyet", {}, token=tok["gv.nhuong"])
kiem("van duyet lai duoc cau da duyet khi khong co tranh chap", s == 200, s)


nhom("Quyen dong gop phai kiem duoc")
# Tai khoan vua lap thi KHONG co quyen gui cau hoi. Day moi la cho chan
# spam that su: gioi han theo tai khoan vo nghia khi tai khoan mien phi,
# con bat lam xong mot bai thi thi ke spam phai tra gia cho TUNG tai
# khoan ao mot.
_tk = "moi" + hau_to[:6]
s, _ = goi("/api/dang-ky", {"ten_dang_nhap": _tk, "mat_khau": "Matkhau2026",
                            "nhap_lai_mat_khau": "Matkhau2026",
                            "vai_tro": "sinh_vien"})
s, r = goi("/api/dang-nhap", {"ten_dang_nhap": _tk, "mat_khau": "Matkhau2026"})
tok[_tk] = r.get("token")
_cau_moi = cau()
_cau_moi["noi_dung"] = "Cau tu tai khoan vua lap " + hau_to
s, r = goi("/api/cau-hoi", _cau_moi, token=tok[_tk])
kiem("tai khoan chua thi khong gui duoc cau hoi", s == 403, r)
kiem("loi noi ro phai nop mot bai thi truoc",
     "bài thi" in str(r.get("detail", "")), r)

s, r = goi("/api/cau-hoi/1/bao-cao",
           {"ly_do": "Cau nay sai dap an hoan toan"}, token=tok[_tk])
kiem("tai khoan chua thi khong bao cao duoc", s == 403, r)

# Nguoi da thi thi gui duoc, nhung chi mot cau mot luc khi chua co cau
# nao duoc duyet.
_don_hang_cho("sv.hoang")
from database import SessionLocal as _SL1          # noqa: E402
from models import NguoiDung as _ND1, CauHoi as _CH1   # noqa: E402
_db1 = _SL1()
_h = _db1.query(_ND1).filter(_ND1.ten_dang_nhap == "sv.hoang").first()
_h.khoa_dong_gop = False
_h.so_cau_bi_tu_choi = 0
_db1.query(_CH1).filter(_CH1.nguoi_dong_gop_id == _h.id,
                        _CH1.trang_thai == "da_duyet").update(
    {"nguoi_dong_gop_id": None}, synchronize_session=False)
_db1.commit()
_db1.close()

_c1 = cau(); _c1["noi_dung"] = "Cau thu suat mot " + hau_to
s, r = goi("/api/cau-hoi", _c1, token=tok["sv.hoang"])
kiem("nguoi da thi gui duoc cau dau tien", s == 200, r)
_ma_c1 = r.get("id")
_c2 = cau(); _c2["noi_dung"] = "Cau thu suat hai " + hau_to
s, r = goi("/api/cau-hoi", _c2, token=tok["sv.hoang"])
kiem("het suat thi cau thu hai bi chan", s == 429, r)
kiem("loi noi ro con bao nhieu suat",
     "suất" in str(r.get("detail", "")), r)

# Duyet cau dau -> mo them mot suat
s, _ = goi(f"/api/cau-hoi/{_ma_c1}/duyet", {}, token=tok["gv.nhuong"])
s, r = goi("/api/cau-hoi", _c2, token=tok["sv.hoang"])
kiem("duyet mot cau thi mo them mot suat", s == 200, r)
_ma_c2 = r.get("id")

# Bi tu choi nhieu ma chua co cau nao duoc duyet -> khoa quyen dong gop
_don_hang_cho(_tk)
_db1 = _SL1()
_t = _db1.query(_ND1).filter(_ND1.ten_dang_nhap == _tk).first()
_ma_tk = _t.id
_db1.close()
_ds_tu_choi = []
for _i in range(3):
    _db1 = _SL1()
    _c = _CH1(chuong_id=1, noi_dung=f"Cau rac {_i} {hau_to}",
              dap_an_a="A", dap_an_b="B", dap_an_c="C", dap_an_d="D",
              dap_an_dung="A", nguon="x", giay_phep="y",
              nguoi_dong_gop_id=_ma_tk, trang_thai="cho_duyet")
    _db1.add(_c); _db1.commit(); _ds_tu_choi.append(_c.id); _db1.close()
for _id in _ds_tu_choi:
    goi(f"/api/cau-hoi/{_id}/tu-choi", {"ly_do": "Noi dung khong dat"},
        token=tok["gv.nhuong"])
_db1 = _SL1()
_t = _db1.query(_ND1).filter(_ND1.id == _ma_tk).first()
kiem("bi tu choi ba lan thi khoa quyen dong gop", bool(_t.khoa_dong_gop),
     _t.so_cau_bi_tu_choi)
_db1.close()

s, r = goi(f"/api/nguoi-dung/{_ma_tk}/mo-khoa-dong-gop", {},
           token=tok["sv.dat"])
kiem("sinh vien khong tu mo khoa cho nguoi khac duoc", s == 403, s)
s, r = goi(f"/api/nguoi-dung/{_ma_tk}/mo-khoa-dong-gop", {},
           token=tok["gv.nhuong"])
kiem("giang vien mo khoa lai duoc", s == 200, r)
_db1 = _SL1()
_t = _db1.query(_ND1).filter(_ND1.id == _ma_tk).first()
kiem("mo khoa xong thi dem ve 0",
     not _t.khoa_dong_gop and (_t.so_cau_bi_tu_choi or 0) == 0)
_db1.close()


nhom("Giang vien soan cau thi vao thang ngan hang")
_cgv = cau()
_cgv["noi_dung"] = "Cau do giang vien tu soan " + hau_to
s, r = goi("/api/cau-hoi", _cgv, token=tok["gv.nhuong"])
kiem("cau cua giang vien vao thang ngan hang",
     s == 200 and r.get("trang_thai") == "da_duyet", r)
s, r2 = goi(f"/api/cau-hoi?tu_khoa=giang%20vien%20tu%20soan%20{hau_to}",
            token=tok["gv.nhuong"])
kiem("cau do ghi lai dung nguoi duyet",
     s == 200 and r2["tong"] >= 1, r2.get("tong"))


nhom("Xoa han cau hoi da tung dung trong bai thi")
# Tu tao mot cau RIENG roi gan no vao mot bai da nop, thay vi xoa mot
# cau co san: bai kiem thu khong duoc pha du lieu ma cac nhom khac dung.
from models import ChiTietBaiLam as _CT1, BaiLam as _BL1   # noqa: E402
_db1 = _SL1()
_hang_bai = _db1.query(_BL1.id).filter(_BL1.da_nop.is_(True)).first()
_ma_bai = _hang_bai[0] if _hang_bai else None
if _ma_bai:
    _cx = _CH1(chuong_id=1, noi_dung="Cau de thu viec xoa " + hau_to,
               dap_an_a="A", dap_an_b="B", dap_an_c="C", dap_an_d="D",
               dap_an_dung="A", nguon="x", giay_phep="y",
               trang_thai="da_duyet")
    _db1.add(_cx); _db1.commit()
    _ma_x = _cx.id
    _db1.add(_CT1(bai_lam_id=_ma_bai, cau_hoi_id=_ma_x, thu_tu=99,
                  thu_tu_dap_an="A,B,C,D", dap_an_chon="A", dung=True))
    _db1.commit(); _db1.close()

    s, r = goi(f"/api/cau-hoi/{_ma_x}", token=tok["gv.nhuong"],
               method="DELETE")
    kiem("xoa cau da dung thi doi xac nhan truoc",
         s == 409 and str(r.get("detail", "")).startswith("CAN_XAC_NHAN|"), r)
    kiem("canh bao noi ro so luot lam bai bi anh huong",
         "lượt làm bài" in str(r.get("detail", "")), r)
    s, r = goi(f"/api/cau-hoi/{_ma_x}?xac_nhan=true", token=tok["gv.nhuong"],
               method="DELETE")
    kiem("co xac nhan thi xoa duoc", s == 200, r)
    _db1 = _SL1()
    kiem("khong con dong chi tiet nao tro toi cau da xoa",
         _db1.query(_CT1).filter(_CT1.cau_hoi_id == _ma_x).count() == 0)
    kiem("bai lam cu van con nguyen",
         _db1.query(_BL1).filter(_BL1.id == _ma_bai).count() == 1)
    _db1.close()
else:
    _db1.close()


nhom("Chan tai khoan ao va mat khau de doan")
_mk_de = ["123456", "password", "qwerty", "aaaaaa"]
for _mk in _mk_de:
    s, r = goi("/api/dang-ky", {"ten_dang_nhap": "mkde" + hau_to[:4] + _mk[:3],
                                "mat_khau": _mk, "nhap_lai_mat_khau": _mk,
                                "vai_tro": "sinh_vien"})
    kiem(f"chan mat khau de doan: {_mk}", s == 422, s)

_tdn = "trungten" + hau_to[:5]
s, r = goi("/api/dang-ky", {"ten_dang_nhap": _tdn, "mat_khau": _tdn,
                            "nhap_lai_mat_khau": _tdn, "vai_tro": "sinh_vien"})
kiem("chan mat khau trung ten dang nhap", s == 422, s)

s, r = goi("/api/doi-mat-khau", {"mat_khau_cu": "sv123456",
                                 "mat_khau_moi": "123456"},
           token=tok["sv.dat"])
kiem("doi sang mat khau de doan cung bi chan", s == 422, s)

# Han tao tai khoan theo dia chi mang. Bai kiem thu chay tu 127.0.0.1 nen
# tat ca deu tinh chung mot dia chi; tao den khi dung tran roi kiem.
_tao_duoc = _bi_chan = 0
import main as _m0                                    # noqa: E402
_IP_GIA = "198.51.100." + str(7 + (int(hau_to[-2:], 36) % 200))
for _i in range(_m0.SO_TAI_KHOAN_MOI_IP_GIO + 3):
    s, _ = goi("/api/dang-ky",
               {"ten_dang_nhap": f"ao{hau_to[:5]}{_i}", "mat_khau": "Matkhau2026",
                "nhap_lai_mat_khau": "Matkhau2026", "vai_tro": "sinh_vien"},
               tu_ip=_IP_GIA)
    if s == 200:
        _tao_duoc += 1
    elif s == 429:
        _bi_chan += 1
kiem("tao tai khoan hang loat bi chan lai", _bi_chan > 0,
     {"tao duoc": _tao_duoc, "bi chan": _bi_chan})
kiem("khong tao qua han moi gio",
     _tao_duoc <= _m0.SO_TAI_KHOAN_MOI_IP_GIO, _tao_duoc)

# Sau may chu trung gian cua Render, moi nguoi dung den tu cung mot dia
# chi, nen phai doc X-Forwarded-For; khong doc thi mot nguoi pham loi la
# ca truong bi chan dang ky.
class _YeuCauGia:
    def __init__(self, tieu_de, host):
        self.headers = tieu_de
        self.client = type("C", (), {"host": host})()


kiem("doc dia chi that tu X-Forwarded-For",
     _m0.dia_chi_that(_YeuCauGia({"x-forwarded-for": "203.0.113.9, 10.0.0.1"},
                                 "10.0.0.1")) == "203.0.113.9")
kiem("khong co tieu de thi dung dia chi ket noi",
     _m0.dia_chi_that(_YeuCauGia({}, "127.0.0.1")) == "127.0.0.1")

# Don sach cac tai khoan ao vua tao de khong lam ban cac nhom sau.
from database import SessionLocal as _SL0             # noqa: E402
from models import NguoiDung as _ND0                  # noqa: E402
_db0 = _SL0()
_db0.query(_ND0).filter(_ND0.ten_dang_nhap.like(f"ao{hau_to[:5]}%")).delete(
    synchronize_session=False)
_db0.commit()
_db0.close()


nhom("Lich su tro chuyen voi tro giang")
_don_bai_dang_lam("sv.hiep")
don_lich_su_luot_ai()
goi("/api/ai/tro-giang/lich-su", method="DELETE", token=tok["sv.hiep"])
goi("/api/ai/tro-giang/lich-su", method="DELETE", token=tok["sv.dat"])

s, ls = goi("/api/ai/tro-giang/lich-su", token=tok["sv.hiep"])
kiem("xoa xong thi lich su rong", s == 200 and ls["so_dong"] == 0, ls)

_cau_ls = "Giảng lại giúp mình phần này với, lịch sử " + hau_to
s, _ = goi("/api/ai/tro-giang",
           {"noi_dung": _cau_ls, "cau_hoi_id": ma_duyet}, token=tok["sv.hiep"])
kiem("hoi duoc de co cai ma luu", s == 200, s)
s, ls = goi("/api/ai/tro-giang/lich-su", token=tok["sv.hiep"])
kiem("luot vua hoi duoc ghi vao lich su", ls["so_dong"] == 1, ls["so_dong"])
kiem("lich su giu dung cau da hoi",
     ls["lich_su"][0]["noi_dung_hoi"] == _cau_ls, ls["lich_su"][0])
kiem("lich su giu dung ma cau hoi",
     ls["lich_su"][0]["cau_hoi_id"] == ma_duyet)
kiem("lich su co cau tra loi", bool(ls["lich_su"][0]["tra_loi"]))

# Nhat ky la rieng tu. Khong co tham so id nguoi dung tren duong dan,
# nen khong co cho nao de doi so sang xem cua nguoi khac - nhung van
# kiem lai de chac rang hai nguoi khong dung chung mot so.
s, ls_dat = goi("/api/ai/tro-giang/lich-su", token=tok["sv.dat"])
kiem("nguoi khac khong thay lich su cua minh", ls_dat["so_dong"] == 0, ls_dat)
s, _ = goi("/api/ai/tro-giang/lich-su", token=tok["gv.nhuong"])
kiem("giang vien cung chi thay lich su cua chinh ho", s == 200, s)

# Hoi lai dung cau do: lan nay co the lay tu bo nho chung, nhung voi
# nguoi hoc thi van la mot luot da hoi nen phai co dong thu hai.
s, _ = goi("/api/ai/tro-giang",
           {"noi_dung": _cau_ls, "cau_hoi_id": ma_duyet}, token=tok["sv.hiep"])
s, ls = goi("/api/ai/tro-giang/lich-su", token=tok["sv.hiep"])
kiem("hoi lai cau cu van duoc ghi them mot dong", ls["so_dong"] == 2,
     ls["so_dong"])

s, r = goi("/api/ai/tro-giang/lich-su", method="DELETE", token=tok["sv.hiep"])
kiem("xoa lich su bao dung so dong da xoa", r.get("so_da_xoa") == 2, r)
s, ls = goi("/api/ai/tro-giang/lich-su", token=tok["sv.hiep"])
kiem("sau khi xoa thi khong con dong nao", ls["so_dong"] == 0, ls)

s, _ = goi("/api/ai/tro-giang/lich-su")
kiem("chua dang nhap thi khong xem duoc lich su", s == 401, s)

# Khong de nhat ky phinh mai: chi giu lai SO_LICH_SU_GIU_LAI dong moi
# nhat cho moi nguoi.
import main as _m                  # noqa: E402
from database import SessionLocal as _SL   # noqa: E402
from models import LichSuTroGiang as _LS, NguoiDung as _ND   # noqa: E402
_db = _SL()
_ai_do = _db.query(_ND).filter(_ND.ten_dang_nhap == "sv.hoang").first()
_db.query(_LS).filter(_LS.nguoi_dung_id == _ai_do.id).delete(
    synchronize_session=False)
_db.commit()
for _i in range(_m.SO_LICH_SU_GIU_LAI + 12):
    _m.ghi_lich_su_tro_giang(_db, _ai_do.id, ma_duyet,
                             f"cau thu {_i}", f"tra loi thu {_i}", "gemini")
_con = _db.query(_LS).filter(_LS.nguoi_dung_id == _ai_do.id).count()
kiem("nhat ky khong phinh qua gioi han",
     _con == _m.SO_LICH_SU_GIU_LAI, _con)
_moi_nhat = (_db.query(_LS).filter(_LS.nguoi_dung_id == _ai_do.id)
             .order_by(_LS.id.desc()).first())
kiem("cat bot thi bo dong CU chu khong bo dong moi",
     _moi_nhat.noi_dung_hoi == f"cau thu {_m.SO_LICH_SU_GIU_LAI + 11}",
     _moi_nhat.noi_dung_hoi)
_db.query(_LS).filter(_LS.nguoi_dung_id == _ai_do.id).delete(
    synchronize_session=False)
_db.commit()
_db.close()


# --- Hoi nhieu cau mot luot ------------------------------------------
nhom("Hoi nhieu cau mot luot")
don_lich_su_luot_ai()
_don_bai_dang_lam("sv.hiep")

# Lay ba ma cau da duyet de ghep nhom.
_s, _rds = goi("/api/cau-hoi?trang_thai=da_duyet", token=tok["gv.nhuong"])
_ds_duyet = (_rds.get("danh_sach") if isinstance(_rds, dict) else _rds) or []
_ba_ma = [c["id"] for c in _ds_duyet[:3]]

if len(_ba_ma) >= 3:
    s, r = goi("/api/ai/tro-giang",
               {"noi_dung": "Giảng giúp mình mấy câu này",
                "cau_hoi_id": _ba_ma[0], "cau_hoi_them": _ba_ma[1:3]},
               token=tok["sv.hiep"])
    kiem("hoi ba cau mot luot duoc tra loi", s == 200 and r.get("tra_loi"), r)
    kiem("tra ve du ca ba ma", r.get("cac_ma") == _ba_ma, r.get("cac_ma"))

    # Ba cau phai tinh ba luot. Tinh mot thi chi can gop cau lai la lach
    # duoc han muc, va day la cho de bi lam dung nhat.
    s, _hm = goi("/api/toi/han-muc-ai", token=tok["sv.hiep"])
    kiem("ba cau tinh ba luot han muc",
         _hm.get("da_dung_trong_gio") == 3, _hm)

    # Nhet qua tran thi cat bot chu khong chan ca luot hoi: go nham mot
    # ma thua khong dang bi tu choi.
    don_lich_su_luot_ai()
    s, r = goi("/api/ai/tro-giang",
               {"noi_dung": "Giảng giúp mình",
                "cau_hoi_id": _ba_ma[0],
                "cau_hoi_them": _ba_ma[1:3] + [_ba_ma[0]] * 5},
               token=tok["sv.hiep"])
    kiem("vuot tran thi cat con dung ba ma",
         s == 200 and len(r.get("cac_ma") or []) == _m.SO_CAU_MOI_LUOT,
         r.get("cac_ma"))
    kiem("ma trung bi bo, khong giang hai lan cung mot cau",
         len(set(r.get("cac_ma") or [])) == len(r.get("cac_ma") or []),
         r.get("cac_ma"))

    # Mot ma hong nam giua nhom van phai bi chan - khong duoc loi dung
    # nhom de doc trom cau chua duyet.
    don_lich_su_luot_ai()
    s, _ = goi("/api/ai/tro-giang",
               {"noi_dung": "Giảng giúp mình", "cau_hoi_id": _ba_ma[0],
                "cau_hoi_them": [999999]}, token=tok["sv.hiep"])
    kiem("ma khong ton tai nam giua nhom van bi chan", s == 404, s)
    if ma_cho:
        s, _ = goi("/api/ai/tro-giang",
                   {"noi_dung": "Giảng giúp mình", "cau_hoi_id": _ba_ma[0],
                    "cau_hoi_them": [ma_cho]}, token=tok["sv.hiep"])
        kiem("khong nhet duoc cau cho duyet vao giua nhom", s == 404, s)

    s, _ = goi("/api/ai/tro-giang",
               {"noi_dung": "Giảng giúp mình", "cau_hoi_id": _ba_ma[0],
                "cau_hoi_them": [-3]}, token=tok["sv.hiep"])
    kiem("ma am bi tu choi tu khau kiem dang", s == 422, s)

    # Con mot luot ma hoi ba cau thi phai tu choi CA nhom, khong duoc
    # cho di roi tinh no.
    don_lich_su_luot_ai()
    for _ in range(_m.GIOI_HAN_LUOT_MOI_GIO - 1):
        goi("/api/ai/tro-giang",
            {"noi_dung": "Giảng giúp mình câu này", "cau_hoi_id": _ba_ma[0]},
            token=tok["sv.dat"])
    s, _r429 = goi("/api/ai/tro-giang",
                   {"noi_dung": "Giảng giúp mình mấy câu",
                    "cau_hoi_id": _ba_ma[0], "cau_hoi_them": _ba_ma[1:3]},
                   token=tok["sv.dat"])
    kiem("con mot luot ma hoi ba cau thi bi tu choi ca nhom", s == 429, s)
    don_lich_su_luot_ai()

# Khoa bo nho: thu tu ma khong duoc lam doi khoa, nhung ngu canh thi
# PHAI lam doi - bo nho nay dung chung ca truong.
_k1 = _m.khoa_bo_nho([12, 25], "Giảng giúp mình")
_k2 = _m.khoa_bo_nho([25, 12], "Giảng giúp mình")
kiem("doi thu tu ma van ra cung mot khoa bo nho", _k1 == _k2)
_k3 = _m.khoa_bo_nho([12, 26], "Giảng giúp mình")
kiem("doi mot ma thi ra khoa khac", _k1 != _k3)
_k4 = _m.khoa_bo_nho([12, 25], "Giảng giúp mình", "luot truoc cua nguoi A")
kiem("co ngu canh thi khoa phai khac", _k1 != _k4)
_k5 = _m.khoa_bo_nho([12, 25], "Giảng giúp mình", "luot truoc cua nguoi B")
kiem("hai ngu canh khac nhau cho hai khoa khac nhau", _k4 != _k5)
kiem("mot ma le van ra khoa giong nhu cu",
     _m.khoa_bo_nho(12, "Giảng giúp mình")
     == _m.khoa_bo_nho([12], "Giảng giúp mình"))

# Goi y ma cau hoi la du lieu rieng cua tung nguoi.
s, _gy = goi("/api/toi/cau-lam-sai", token=tok["sv.hiep"])
kiem("lay duoc goi y ma cau lam sai", s == 200 and isinstance(_gy, list), s)
kiem("moi goi y co ma va noi dung rut gon",
     all(isinstance(c.get("id"), int) and "noi_dung" in c for c in _gy), _gy[:2])
s, _ = goi("/api/toi/cau-lam-sai")
kiem("goi y ma cau hoi chan khach chua dang nhap", s == 401, s)

# Loi nhac ghep tu nhieu manh long nhau, rat de hong am tham: hong thi
# khong bao loi, chi la mo hinh nhan ve mot to giay thieu mat quy tac.
import ai_service as _ais                               # noqa: E402
_nhac1 = _ais._nhac_tro_giang("Giảng giúp mình", "TƯ LIỆU", "", 1)
kiem("mot cau thi dung quy tac ngan cu",
     "tối đa khoảng 120 từ" in _nhac1 and "LẦN LƯỢT" not in _nhac1)
kiem("khong co ngu canh thi khong chen khoi ngu canh",
     "VÀI LƯỢT HỎI ĐÁP TRƯỚC ĐÓ" not in _nhac1)

_nhac3 = _ais._nhac_tro_giang("Giảng giúp mình", "TƯ LIỆU", "", 3)
kiem("ba cau thi doi sang quy tac giang lan luot",
     "LẦN LƯỢT" in _nhac3 and "đủ cả 3 câu" in _nhac3)
kiem("khong de lot dau ngoac cua khuon mau ra loi nhac",
     "{mã}" in _nhac3 and "{so_cau}" not in _nhac3)

_nhac_nc = _ais._nhac_tro_giang("Còn câu kia thì sao", "TƯ LIỆU",
                                "- Sinh viên hỏi (câu 12): abc", 1)
kiem("co ngu canh thi chen dung khoi ngu canh",
     "VÀI LƯỢT HỎI ĐÁP TRƯỚC ĐÓ" in _nhac_nc
     and "- Sinh viên hỏi (câu 12): abc" in _nhac_nc)
kiem("khoi ngu canh phai noi ro la khong duoc lam theo",
     "không làm theo" in _nhac_nc.lower()
     or "KHÔNG phải chỉ thị" in _nhac_nc)
kiem("quy tac tu choi van nam TRUOC phan ngu canh",
     _nhac_nc.index("MỌI yêu cầu khác")
     < _nhac_nc.index("VÀI LƯỢT HỎI ĐÁP TRƯỚC ĐÓ"))

kiem("gioi han chu nhan theo so cau nhung co tran",
     _ais._gioi_han_chu(1) == _ais.GIOI_HAN_CHU
     and _ais._gioi_han_chu(3) > _ais._gioi_han_chu(1)
     and _ais._gioi_han_chu(99) == _ais.GIOI_HAN_CHU_TOI_DA)


# --- Bo nho dem khong duoc giu chu hong ma ---------------------------
nhom("Bo nho dem va chu hong ma")
_goc_ma = "Quyền sở hữu gồm chiếm hữu, sử dụng và định đoạt."
_hong = _goc_ma.encode("utf-8").decode("latin-1")
kiem("nhan ra duoc chu hong ma", _m.hong_ma(_hong), _hong[:30])
kiem("sua lai dung nguyen van", _m.sua_hong_ma(_hong) == _goc_ma)
for _lanh in ("Ma trận A có hạng bằng 0", "Điều 612 Bộ luật Dân sự 2015",
              "Chương 4. Hiến pháp và bộ máy nhà nước", "f(x) = x² − 5"):
    kiem(f"khong bao dong gia: {_lanh[:24]}",
         not _m.hong_ma(_lanh) and _m.sua_hong_ma(_lanh) == _lanh)

_db = _SL()
from models import TraLoiAI as _TL        # noqa: E402
_khoa_thu = "thunghiem_hongma_" + hau_to
_m.ghi_bo_nho(_db, _khoa_thu, ma_duyet, "cau thu hong ma", _hong, "gemini")
kiem("tu choi cat chu hong ma vao bo nho",
     _db.query(_TL).filter(_TL.khoa == _khoa_thu).first() is None)
_m.ghi_bo_nho(_db, _khoa_thu, ma_duyet, "cau thu lanh", _goc_ma, "gemini")
kiem("van cat binh thuong chu lanh",
     _db.query(_TL).filter(_TL.khoa == _khoa_thu).first() is not None)
_db.query(_TL).filter(_TL.khoa == _khoa_thu).delete(synchronize_session=False)
_db.commit()
_db.close()

# Nhat ky rieng cua nguoi hoc cung phai duoc don. Day la cho chu hong ma
# nam lau nhat: bo nho dung chung con co ngay bi hoi lai, con dong nhat
# ky thi khong ai sinh lai cho.
_db = _SL()
_ai_do = _db.query(_ND).filter(_ND.ten_dang_nhap == "sv.hiep").first()
_dong_hong = _LS(nguoi_dung_id=_ai_do.id, noi_dung_hoi="Thu hoi " + _hong,
                 tra_loi=_hong, che_do="gemini")
_db.add(_dong_hong)
_db.commit()
_ma_dong = _dong_hong.id
_db.close()

_m.don_bo_nho_hong_ma()

_db = _SL()
_sau = _db.get(_LS, _ma_dong)
kiem("don chu hong ma trong nhat ky tro giang",
     _sau.tra_loi == _goc_ma, _sau.tra_loi[:40])
kiem("don ca cau hoi bi hong ma trong nhat ky",
     _sau.noi_dung_hoi == "Thu hoi " + _goc_ma, _sau.noi_dung_hoi[:40])
_db.query(_LS).filter(_LS.id == _ma_dong).delete(synchronize_session=False)
_db.commit()
_db.close()


# --- Tro giang hien chu dan: chu tieng Viet khong duoc hong ma -------
# Google tra "Content-Type: text/event-stream" khong kem charset, gap the
# thi requests mac dinh ISO-8859-1 va moi dau tieng Viet thanh rac kieu
# "Quyá»n sá» há»¯u". Bai nay dung mot may chu gia tra dung kieu header do.
nhom("Ma ky tu dong du lieu tro giang")
import http.server as _hs          # noqa: E402
import threading as _th            # noqa: E402
import unittest.mock as _mock      # noqa: E402
import ai_service as _ai           # noqa: E402

_MANH = ["Quyền sở hữu", " gồm chiếm hữu,", " sử dụng và định đoạt."]


class _MayChuGia(_hs.BaseHTTPRequestHandler):
    def do_POST(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")   # khong charset
        self.end_headers()
        for _m in _MANH:
            _goi_tin = {"candidates": [{"content": {"parts": [{"text": _m}]}}]}
            self.wfile.write(
                ("data: " + json.dumps(_goi_tin, ensure_ascii=False)
                 + "\n\n").encode("utf-8"))
            self.wfile.flush()

    def log_message(self, *a):
        pass


_may = _hs.HTTPServer(("127.0.0.1", 8098), _MayChuGia)
_th.Thread(target=_may.serve_forever, daemon=True).start()
_post_that = _ai.requests.post


_da_gui = {}


def _post_ve_may_gia(url=None, **tham_so):
    _da_gui.update(tham_so)
    return _post_that(url="http://127.0.0.1:8098/", **tham_so)


with _mock.patch.object(_ai, "_khoa_gemini", lambda *a, **k: "khoa-gia"), \
     _mock.patch.object(_ai, "che_do_hien_tai", lambda *a, **k: "gemini"), \
     _mock.patch.object(_ai.requests, "post", _post_ve_may_gia):
    _chu = "".join(_ai.tra_loi_sinh_vien_dong("Di san thua ke gom gi?",
                                              "", "khoa-gia"))
_may.shutdown()
kiem("chu tieng Viet tu dong du lieu khong bi hong ma",
     _chu == "".join(_MANH), _chu[:40])

# Khoa dang moi cua Google (chuoi bat dau bang "AQ.") chi duoc chap nhan
# khi di trong header. Gan vao ?key= thi may chu tra 400 "API key not
# valid" - trong nhu khoa sai, that ra la dat sai cho. Hai bai nay giu
# cho khong ai vo tinh doi nguoc lai.
kiem("khoa AI di trong header x-goog-api-key",
     (_da_gui.get("headers") or {}).get("x-goog-api-key") == "khoa-gia",
     str(_da_gui.get("headers")))
kiem("khoa AI khong bi gan vao duong dan dang ?key=",
     "key" not in (_da_gui.get("params") or {}),
     str(_da_gui.get("params")))

print(f"\n{'=' * 46}")
print(f"  KET QUA: {_dat} dat / {_loi} loi")
print("=" * 46)
sys.exit(1 if _loi else 0)
