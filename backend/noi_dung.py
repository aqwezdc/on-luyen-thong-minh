"""Mang mon hoc, chuong va ngan hang cau hoi tu may nay len may chu that.

    py -3.11 noi_dung.py xuat          # ghi ra noi_dung.json
    py -3.11 noi_dung.py nap           # doc noi_dung.json vao CSDL
    py -3.11 noi_dung.py xem           # xem truoc tep, khong doi gi

Vi sao can: CSDL tren Render bat dau RONG. Khong co buoc nay thi sau khi
trien khai, web chay dung nhung khong co mot cau hoi nao - vao thi khong
co gi de lam. Tep noi_dung.json la cau noi giua hai noi.

Tep chi chua NOI DUNG HOC LIEU: mon, chuong, cau hoi da duyet kem nguon
va giay phep. KHONG chua tai khoan, mat khau, bai lam hay diem cua ai -
nen day len GitHub cung khong lo ro ri thong tin ca nhan.

Nap nhieu lan khong sao: cau nao da co (trung noi dung trong cung mot
chuong) thi bo qua, khong tao ban sao.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, SessionLocal, engine  # noqa: E402
from models import CauHoi, Chuong, MonHoc  # noqa: E402

TEP = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "noi_dung.json")


def xuat():
    db = SessionLocal()
    try:
        goi = {"mon_hoc": []}
        so_cau = 0
        for m in db.query(MonHoc).order_by(MonHoc.id).all():
            mon = {"ma_mon": m.ma_mon, "ten_mon": m.ten_mon,
                   "mo_ta": m.mo_ta or "", "chuong": []}
            for c in (db.query(Chuong).filter(Chuong.mon_hoc_id == m.id)
                      .order_by(Chuong.thu_tu, Chuong.id).all()):
                ch = {"ten_chuong": c.ten_chuong, "thu_tu": c.thu_tu or 1,
                      "cau_hoi": []}
                for q in (db.query(CauHoi)
                          .filter(CauHoi.chuong_id == c.id,
                                  CauHoi.trang_thai == "da_duyet")
                          .order_by(CauHoi.id).all()):
                    ch["cau_hoi"].append({
                        "noi_dung": q.noi_dung,
                        "dap_an_a": q.dap_an_a, "dap_an_b": q.dap_an_b,
                        "dap_an_c": q.dap_an_c, "dap_an_d": q.dap_an_d,
                        "dap_an_dung": q.dap_an_dung,
                        "giai_thich": q.giai_thich or "",
                        "do_kho": q.do_kho, "nguon": q.nguon or "",
                        "giay_phep": q.giay_phep or "",
                        "sinh_boi_ai": bool(q.sinh_boi_ai),
                    })
                    so_cau += 1
                mon["chuong"].append(ch)
            goi["mon_hoc"].append(mon)

        with open(TEP, "w", encoding="utf-8") as f:
            json.dump(goi, f, ensure_ascii=False, indent=1)
        print(f"Da ghi {os.path.abspath(TEP)}")
        print(f"  {len(goi['mon_hoc'])} mon, "
              f"{sum(len(m['chuong']) for m in goi['mon_hoc'])} chuong, "
              f"{so_cau} cau hoi da duyet.")
        print("\nMo tep do ra xem mot luot truoc khi nap len may chu that:")
        print("  bo cac cau thu nghiem, cau go nham, cau chua ghi nguon.")
        return 0
    finally:
        db.close()


def doc_tep():
    if not os.path.exists(TEP):
        print(f"Khong thay {os.path.abspath(TEP)}.")
        print('Chay "py -3.11 noi_dung.py xuat" tren may co du lieu truoc.')
        return None
    with open(TEP, encoding="utf-8") as f:
        return json.load(f)


def xem():
    goi = doc_tep()
    if goi is None:
        return 1
    for m in goi["mon_hoc"]:
        tong = sum(len(c["cau_hoi"]) for c in m["chuong"])
        print(f"\n{m['ma_mon']} - {m['ten_mon']}  ({tong} cau)")
        for c in m["chuong"]:
            thieu = sum(1 for q in c["cau_hoi"] if not q["nguon"].strip())
            canh = f"   [{thieu} cau CHUA GHI NGUON]" if thieu else ""
            print(f"    {c['ten_chuong']:46} {len(c['cau_hoi']):3} cau{canh}")
    return 0


def nap():
    goi = doc_tep()
    if goi is None:
        return 1
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        them_mon = them_chuong = them_cau = bo_qua = 0
        for m in goi["mon_hoc"]:
            mon = db.query(MonHoc).filter(MonHoc.ma_mon == m["ma_mon"]).first()
            if not mon:
                mon = MonHoc(ma_mon=m["ma_mon"], ten_mon=m["ten_mon"],
                             mo_ta=m.get("mo_ta", ""))
                db.add(mon)
                db.commit()
                db.refresh(mon)
                them_mon += 1

            for c in m["chuong"]:
                chuong = (db.query(Chuong)
                          .filter(Chuong.mon_hoc_id == mon.id,
                                  Chuong.ten_chuong == c["ten_chuong"]).first())
                if not chuong:
                    chuong = Chuong(mon_hoc_id=mon.id,
                                    ten_chuong=c["ten_chuong"],
                                    thu_tu=c.get("thu_tu", 1))
                    db.add(chuong)
                    db.commit()
                    db.refresh(chuong)
                    them_chuong += 1

                # Doi chieu bang noi dung trong CUNG MOT chuong. Nho vay
                # nap lai lan hai khong sinh ra ban sao, va hai chuong
                # khac nhau van duoc phep co cau giong nhau.
                da_co = {q[0] for q in db.query(CauHoi.noi_dung)
                         .filter(CauHoi.chuong_id == chuong.id).all()}
                for q in c["cau_hoi"]:
                    if q["noi_dung"] in da_co:
                        bo_qua += 1
                        continue
                    db.add(CauHoi(
                        chuong_id=chuong.id, noi_dung=q["noi_dung"],
                        dap_an_a=q["dap_an_a"], dap_an_b=q["dap_an_b"],
                        dap_an_c=q["dap_an_c"], dap_an_d=q["dap_an_d"],
                        dap_an_dung=q["dap_an_dung"],
                        giai_thich=q.get("giai_thich", ""),
                        do_kho=q.get("do_kho", "trung_binh"),
                        nguon=q.get("nguon", ""),
                        giay_phep=q.get("giay_phep", ""),
                        sinh_boi_ai=bool(q.get("sinh_boi_ai")),
                        trang_thai="da_duyet"))
                    da_co.add(q["noi_dung"])
                    them_cau += 1
                db.commit()

        print(f"Da nap: {them_mon} mon, {them_chuong} chuong, "
              f"{them_cau} cau hoi moi.")
        if bo_qua:
            print(f"Bo qua {bo_qua} cau da co san (khong tao ban sao).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    lenh = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    if lenh == "xuat":
        sys.exit(xuat())
    if lenh == "nap":
        sys.exit(nap())
    if lenh == "xem":
        sys.exit(xem())
    print(__doc__)
    sys.exit(1)
