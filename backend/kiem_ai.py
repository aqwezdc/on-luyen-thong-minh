"""Kiem tra khoa Gemini va cac mo hinh dung duoc.

Chay:  py -3.11 kiem_ai.py

Cong cu nay goi THANG toi Google bang chinh khoa trong tep .env, roi in
ra:
  1. Khoa co hop le khong
  2. Nhung mo hinh khoa nay goi duoc
  3. Mo hinh nao he thong se dung, va goi thu co ra chu khong

Vi sao can: khi tro giang bao "dang ban", nguyen nhan co the la khoa
sai, het han muc, ten mo hinh khong con, hay mo hinh dang qua tai that.
Bon thu do nhin tu giao dien giong het nhau. Cong cu nay tach chung ra.
"""
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_service as ai  # noqa: E402

GOC = "https://generativelanguage.googleapis.com/v1beta"


def in_dong(ky, chu):
    print(f"  {ky} {chu}")


def main():
    print("\n" + "=" * 60)
    print("  KIEM TRA TRO GIANG AI")
    print("=" * 60)

    khoa = os.environ.get("GEMINI_API_KEY", "").strip()
    if not khoa:
        print("\nKhong tim thay GEMINI_API_KEY trong tep .env.")
        print("He thong dang chay o CHE DO NGOAI TUYEN: tro giang chi doc")
        print("lai phan giai thich giang vien da duyet, khong goi AI.")
        print("Lay khoa mien phi tai https://aistudio.google.com/apikey")
        return 1
    print(f"\nKhoa doc duoc tu .env: {khoa[:6]}...{khoa[-4:]} "
          f"({len(khoa)} ky tu)")

    # --- 1. Khoa co goi duoc khong, va goi duoc nhung mo hinh nao ---
    print("\n[1] Hoi Google xem khoa nay dung duoc nhung mo hinh nao...")
    try:
        r = requests.get(f"{GOC}/models",
                         headers={"x-goog-api-key": khoa}, timeout=30)
    except Exception as loi:
        print(f"  KHONG KET NOI DUOC toi Google: {loi}")
        print("  Kiem tra mang, tuong lua, hoac proxy cua may.")
        return 1

    if r.status_code != 200:
        print(f"  Google tu choi, ma {r.status_code}")
        try:
            print("  Ly do:", r.json().get("error", {}).get("message", "")[:300])
        except Exception:
            print("  Ly do:", r.text[:300])
        if r.status_code in (401, 403):
            print("\n  => KHOA SAI hoac da bi thu hoi. Tao khoa moi tai")
            print("     https://aistudio.google.com/apikey roi dan vao .env")
        return 1

    ds_goi_duoc = []
    for m in r.json().get("models", []):
        ten = m.get("name", "").replace("models/", "")
        if "generateContent" in m.get("supportedGenerationMethods", []):
            ds_goi_duoc.append(ten)
    print(f"  Khoa hop le. Goi duoc {len(ds_goi_duoc)} mo hinh sinh van ban.")

    # --- 2. Doi chieu voi danh sach he thong dinh dung ---
    print("\n[2] Doi chieu voi danh sach he thong se thu:")
    print("    (chi la ten CO trong danh muc; goi duoc hay khong xem muc 3)")
    dinh_dung = ai.danh_sach_mo_hinh()
    co_trong_ds = []
    for ten in dinh_dung:
        co = ten in ds_goi_duoc
        in_dong("co   " if co else "KHONG", ten)
        if co:
            co_trong_ds.append(ten)
    if not co_trong_ds:
        print("\n  => KHONG MO HINH NAO trong danh sach con ton tai.")
        print("     Vai ten Google dang phuc vu ma khoa nay goi duoc:")
        for ten in [t for t in ds_goi_duoc if "flash" in t][:8]:
            print(f"       {ten}")
        print("     Dat mot trong so do vao .env:  GEMINI_MODEL=<ten>")
        return 1

    # --- 3. Goi thu that ---
    print("\n[3] Goi thu tung mo hinh (hoi mot cau ngan):")
    chay_duoc = []
    for ten in co_trong_ds:
        b = time.perf_counter()
        try:
            kq = requests.post(
                f"{GOC}/models/{ten}:generateContent",
                headers={"x-goog-api-key": khoa},
                json={"contents": [{"parts": [{"text": "Tra loi dung mot tu: OK"}]}],
                      "generationConfig": {"maxOutputTokens": 20}},
                timeout=30)
            giay = time.perf_counter() - b
            if kq.status_code == 200:
                in_dong("OK   ", f"{ten}  ({giay * 1000:.0f}ms)")
                chay_duoc.append(ten)
            else:
                ly_do = ""
                try:
                    ly_do = kq.json().get("error", {}).get("message", "")[:90]
                except Exception:
                    pass
                in_dong("LOI  ", f"{ten}  ma {kq.status_code}  {ly_do}")
        except Exception as loi:
            in_dong("LOI  ", f"{ten}  {type(loi).__name__}")

    print("\n" + "=" * 60)
    if chay_duoc:
        print(f"  KET LUAN: tro giang AI CHAY DUOC.")
        print(f"  He thong se dung: {chay_duoc[0]}")
        if chay_duoc[0] != dinh_dung[0]:
            print(f"  (mo hinh uu tien {dinh_dung[0]} dang hong nen tu nhay"
                  f" sang mo hinh nay)")
    else:
        print("  KET LUAN: khoa hop le nhung KHONG MO HINH NAO tra loi duoc.")
        print("  Thuong la het han muc mien phi trong ngay (ma 429), hoac")
        print("  Google dang qua tai that (ma 503). Thu lai sau, hoac dung")
        print("  mot khoa khac.")
    print("=" * 60 + "\n")
    return 0 if chay_duoc else 1


if __name__ == "__main__":
    sys.exit(main())
