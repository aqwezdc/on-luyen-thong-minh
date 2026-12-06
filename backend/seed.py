"""Nhap du lieu mau. Chay:  py -3.11 seed.py

Nguon noi dung:
  - Mon Phap luat dai cuong: Bo luat Dan su 2015 va Hien phap 2013.
    Van ban quy pham phap luat, dung lam nguon tham chieu cong khai.
  - Mon Dai so tuyen tinh: cau hoi do nhom tac gia do an tu bien soan
    theo chuong trinh Toan cao cap, khong sao chep giao trinh.
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Base, SessionLocal, engine
from models import (
    DIEM_HOAN_THANH_BAI_THI, DIEM_THUONG_DIEM_CAO,
    BaiLam, CauHoi, ChiTietBaiLam, Chuong, DeThi, MonHoc, NguoiDung, NhatKyDiem,
)
from security import bam_mat_khau, tao_muoi

NGUON_BLDS = "Bộ luật Dân sự 2015 (Luật số 91/2015/QH13)"
NGUON_HP = "Hiến pháp nước CHXHCN Việt Nam 2013"
GP_VBQPPL = "Văn bản quy phạm pháp luật - trích dẫn công khai"
NGUON_TU_BIEN = "Nhóm tác giả đồ án tự biên soạn"
GP_TU_BIEN = "Tự biên soạn - CC BY 4.0"


def tao_nguoi_dung(db, ten, mk, ho_ten, vai_tro, email="",
                   don_vi="", ma_can_bo="", cho_kich_hoat=False,
                   so_dien_thoai="", ma_sinh_vien="", lop="", nganh=""):
    muoi = tao_muoi()
    nd = NguoiDung(
        ten_dang_nhap=ten, mat_khau_hash=bam_mat_khau(mk, muoi), muoi=muoi,
        ho_ten=ho_ten, vai_tro=vai_tro, email=email,
        don_vi=don_vi, ma_can_bo=ma_can_bo, cho_kich_hoat=cho_kich_hoat,
        so_dien_thoai=so_dien_thoai, ma_sinh_vien=ma_sinh_vien,
        lop=lop, nganh=nganh,
    )
    db.add(nd)
    return nd


def them_cau(db, chuong, noi_dung, a, b, c, d, dung, giai_thich,
             do_kho, nguon, giay_phep, trang_thai="da_duyet",
             nguoi_duyet=None, nguoi_dong_gop=None, sinh_boi_ai=False):
    ch = CauHoi(
        chuong_id=chuong.id, noi_dung=noi_dung,
        dap_an_a=a, dap_an_b=b, dap_an_c=c, dap_an_d=d,
        dap_an_dung=dung, giai_thich=giai_thich, do_kho=do_kho,
        nguon=nguon, giay_phep=giay_phep, trang_thai=trang_thai,
        sinh_boi_ai=sinh_boi_ai,
        nguoi_dong_gop_id=nguoi_dong_gop.id if nguoi_dong_gop else None,
        nguoi_duyet_id=nguoi_duyet.id if (nguoi_duyet and trang_thai == "da_duyet") else None,
        ngay_duyet=datetime.utcnow() if trang_thai == "da_duyet" else None,
    )
    db.add(ch)
    return ch


# ----------------------------------------------------- noi dung cau hoi
PHAP_LUAT = {
    "Chương 1. Những quy định chung": [
        ("Bộ luật Dân sự 2015 của Việt Nam có số hiệu nào?",
         "Luật số 33/2005/QH11", "Luật số 91/2015/QH13",
         "Luật số 45/2019/QH14", "Luật số 100/2015/QH13", "B",
         "Bộ luật Dân sự 2015 là Luật số 91/2015/QH13, có hiệu lực từ 01/01/2017.", "de"),
        ("Năng lực pháp luật dân sự của cá nhân có từ thời điểm nào?",
         "Từ khi đủ 6 tuổi", "Từ khi đủ 18 tuổi",
         "Từ khi người đó sinh ra", "Từ khi đăng ký khai sinh", "C",
         "Năng lực pháp luật dân sự của cá nhân có từ khi người đó sinh ra và chấm dứt khi người đó chết.", "de"),
        ("Người thành niên theo Bộ luật Dân sự 2015 là người từ đủ bao nhiêu tuổi?",
         "Đủ 15 tuổi", "Đủ 16 tuổi", "Đủ 18 tuổi", "Đủ 20 tuổi", "C",
         "Người thành niên là người từ đủ mười tám tuổi trở lên.", "de"),
        ("Người chưa thành niên là người ở độ tuổi nào?",
         "Chưa đủ 16 tuổi", "Chưa đủ 18 tuổi",
         "Chưa đủ 20 tuổi", "Chưa đủ 15 tuổi", "B",
         "Người chưa thành niên là người chưa đủ mười tám tuổi.", "de"),
        ("Pháp nhân phải đáp ứng điều kiện nào sau đây?",
         "Có tài sản độc lập với cá nhân, pháp nhân khác và tự chịu trách nhiệm bằng tài sản của mình",
         "Có ít nhất 10 thành viên", "Có vốn điều lệ tối thiểu 1 tỷ đồng",
         "Phải là doanh nghiệp nhà nước", "A",
         "Một trong các điều kiện của pháp nhân là có tài sản độc lập và tự chịu trách nhiệm bằng tài sản đó.", "trung_binh"),
    ],
    "Chương 2. Giao dịch dân sự và đại diện": [
        ("Giao dịch dân sự là gì?",
         "Chỉ là hợp đồng giữa hai bên",
         "Hợp đồng hoặc hành vi pháp lý đơn phương làm phát sinh, thay đổi, chấm dứt quyền và nghĩa vụ dân sự",
         "Mọi thỏa thuận bằng lời nói", "Chỉ là di chúc", "B",
         "Giao dịch dân sự bao gồm hợp đồng và hành vi pháp lý đơn phương.", "trung_binh"),
        ("Giao dịch dân sự vô hiệu khi nào?",
         "Khi một bên không hài lòng", "Khi không lập thành văn bản",
         "Khi không đáp ứng một trong các điều kiện có hiệu lực theo luật định",
         "Khi giá trị giao dịch quá lớn", "C",
         "Giao dịch dân sự không có một trong các điều kiện có hiệu lực thì vô hiệu.", "trung_binh"),
        ("Hình thức của giao dịch dân sự có thể là:",
         "Chỉ bằng văn bản", "Chỉ bằng lời nói",
         "Lời nói, văn bản hoặc hành vi cụ thể", "Chỉ bằng hành vi", "C",
         "Giao dịch dân sự được thể hiện bằng lời nói, bằng văn bản hoặc bằng hành vi cụ thể.", "de"),
        ("Thời hiệu yêu cầu Tòa án tuyên bố giao dịch dân sự vô hiệu do bị lừa dối là bao lâu?",
         "1 năm", "2 năm", "3 năm", "5 năm", "B",
         "Thời hiệu là 02 năm kể từ ngày người bị lừa dối biết hoặc phải biết về việc bị lừa dối.", "kho"),
        ("Đại diện theo pháp luật của người chưa thành niên thường là ai?",
         "Cha, mẹ hoặc người giám hộ", "Hiệu trưởng nhà trường",
         "Chủ tịch Ủy ban nhân dân xã", "Người thân bất kỳ", "A",
         "Cha, mẹ đối với con chưa thành niên là người đại diện theo pháp luật.", "de"),
    ],
    "Chương 3. Quyền sở hữu và thừa kế": [
        ("Quyền sở hữu bao gồm những quyền nào?",
         "Quyền chiếm hữu, quyền sử dụng, quyền định đoạt",
         "Quyền mua, quyền bán, quyền cho thuê",
         "Quyền chiếm hữu và quyền sử dụng",
         "Quyền sử dụng và quyền thế chấp", "A",
         "Quyền sở hữu gồm quyền chiếm hữu, quyền sử dụng và quyền định đoạt tài sản.", "de"),
        ("Thừa kế theo pháp luật được áp dụng trong trường hợp nào?",
         "Luôn luôn được ưu tiên hơn di chúc",
         "Khi không có di chúc hoặc di chúc không hợp pháp",
         "Khi người chết có nhiều tài sản",
         "Khi những người thừa kế yêu cầu", "B",
         "Thừa kế theo pháp luật áp dụng khi không có di chúc, di chúc không hợp pháp hoặc các trường hợp luật định khác.", "trung_binh"),
        ("Hàng thừa kế thứ nhất gồm những ai?",
         "Ông bà, anh chị em ruột",
         "Vợ, chồng, cha đẻ, mẹ đẻ, cha nuôi, mẹ nuôi, con đẻ, con nuôi của người chết",
         "Cô, dì, chú, bác ruột",
         "Chỉ gồm vợ, chồng và các con", "B",
         "Hàng thừa kế thứ nhất gồm vợ, chồng, cha mẹ đẻ, cha mẹ nuôi, con đẻ, con nuôi của người chết.", "trung_binh"),
        ("Người thừa kế không phụ thuộc vào nội dung di chúc được hưởng ít nhất bao nhiêu?",
         "Một nửa suất thừa kế theo pháp luật",
         "Hai phần ba suất của một người thừa kế theo pháp luật",
         "Toàn bộ suất thừa kế theo pháp luật",
         "Một phần ba suất thừa kế theo pháp luật", "B",
         "Theo Điều 644, nhóm được bảo vệ hưởng ít nhất hai phần ba suất của một người thừa kế theo pháp luật.", "kho"),
        ("Thời hiệu để người thừa kế yêu cầu chia di sản là bất động sản là bao lâu?",
         "10 năm", "20 năm", "30 năm", "Không có thời hiệu", "C",
         "Thời hiệu yêu cầu chia di sản là 30 năm đối với bất động sản, 10 năm đối với động sản.", "kho"),
        ("Thừa kế thế vị xảy ra trong trường hợp nào?",
         "Con của người để lại di sản chết trước hoặc cùng thời điểm với người để lại di sản thì cháu được hưởng phần di sản đó",
         "Người thừa kế từ chối nhận di sản",
         "Người thừa kế bị truất quyền trong di chúc",
         "Di sản không có người nhận", "A",
         "Thừa kế thế vị: cháu (hoặc chắt) được hưởng phần di sản mà cha hoặc mẹ của cháu được hưởng nếu còn sống.", "kho"),
    ],
    "Chương 4. Hiến pháp và bộ máy nhà nước": [
        ("Hiến pháp hiện hành của Việt Nam được ban hành năm nào?",
         "1992", "2001", "2013", "2015", "C",
         "Hiến pháp năm 2013 được Quốc hội thông qua ngày 28/11/2013, hiệu lực từ 01/01/2014.", "de"),
        ("Cơ quan nào là cơ quan quyền lực nhà nước cao nhất của Việt Nam?",
         "Chính phủ", "Quốc hội", "Chủ tịch nước", "Tòa án nhân dân tối cao", "B",
         "Quốc hội là cơ quan đại biểu cao nhất của Nhân dân, cơ quan quyền lực nhà nước cao nhất.", "de"),
        ("Cơ quan nào thực hiện quyền hành pháp ở Việt Nam?",
         "Quốc hội", "Chính phủ", "Viện kiểm sát nhân dân", "Tòa án nhân dân", "B",
         "Chính phủ là cơ quan hành chính nhà nước cao nhất, thực hiện quyền hành pháp.", "de"),
        ("Nhiệm kỳ của Quốc hội Việt Nam là bao nhiêu năm?",
         "4 năm", "5 năm", "6 năm", "7 năm", "B",
         "Nhiệm kỳ của mỗi khóa Quốc hội là 05 năm.", "de"),
        ("Cơ quan nào thực hiện quyền tư pháp ở Việt Nam?",
         "Tòa án nhân dân", "Viện kiểm sát nhân dân", "Bộ Tư pháp", "Chính phủ", "A",
         "Tòa án nhân dân là cơ quan xét xử, thực hiện quyền tư pháp.", "trung_binh"),
    ],
}

DAI_SO = {
    "Chương 1. Ma trận và định thức": [
        ("Ma trận vuông cấp n khả nghịch khi và chỉ khi:",
         "Định thức bằng 0", "Định thức khác 0",
         "Hạng nhỏ hơn n", "Có ít nhất một hàng bằng 0", "B",
         "Ma trận A khả nghịch khi và chỉ khi det(A) khác 0, tương đương hạng bằng n.", "de"),
        ("Định thức của ma trận đơn vị cấp n bằng bao nhiêu?",
         "0", "1", "n", "n bình phương", "B",
         "Ma trận đơn vị là ma trận tam giác với các phần tử đường chéo đều bằng 1, nên định thức bằng 1.", "de"),
        ("Nếu đổi chỗ hai hàng của một định thức thì định thức sẽ:",
         "Không đổi", "Đổi dấu", "Nhân đôi", "Bằng 0", "B",
         "Đổi chỗ hai hàng (hoặc hai cột) làm định thức đổi dấu.", "de"),
        ("Công thức tính ma trận nghịch đảo bằng phương pháp phần phụ đại số là:",
         "A mũ trừ một bằng ma trận phụ hợp chia cho định thức của A",
         "A mũ trừ một bằng định thức của A nhân ma trận phụ hợp",
         "A mũ trừ một bằng ma trận chuyển vị của A",
         "A mũ trừ một bằng ma trận phụ hợp nhân với A", "A",
         "Nghịch đảo bằng ma trận phụ hợp (chuyển vị của ma trận phần phụ đại số) chia cho định thức.", "trung_binh"),
        ("Định thức của tích hai ma trận vuông cùng cấp bằng:",
         "Tổng hai định thức", "Hiệu hai định thức",
         "Tích hai định thức", "Luôn bằng 0", "C",
         "det(AB) = det(A) nhân det(B).", "trung_binh"),
        ("Nếu nhân một hàng của định thức cấp n với số k thì định thức:",
         "Không đổi", "Nhân với k", "Nhân với k mũ n", "Chia cho k", "B",
         "Nhân một hàng với k thì định thức được nhân với k. Nhân cả ma trận với k mới cho k mũ n.", "trung_binh"),
    ],
    "Chương 2. Hệ phương trình tuyến tính": [
        ("Hệ phương trình tuyến tính có nghiệm duy nhất khi nào theo định lý Kronecker-Capelli?",
         "Hạng ma trận hệ số bằng hạng ma trận mở rộng và bằng số ẩn",
         "Hạng ma trận hệ số nhỏ hơn hạng ma trận mở rộng",
         "Hạng ma trận hệ số bằng 0",
         "Số phương trình bằng số ẩn", "A",
         "Nghiệm duy nhất khi r(A) = r(A ngang) = n (số ẩn).", "trung_binh"),
        ("Hệ phương trình tuyến tính vô nghiệm khi nào?",
         "Hạng ma trận hệ số bằng hạng ma trận mở rộng",
         "Hạng ma trận hệ số nhỏ hơn hạng ma trận mở rộng",
         "Số ẩn lớn hơn số phương trình",
         "Định thức bằng 0", "B",
         "Hệ vô nghiệm khi r(A) < r(A ngang).", "trung_binh"),
        ("Quy tắc Cramer áp dụng được khi nào?",
         "Khi hệ có số phương trình bằng số ẩn và định thức ma trận hệ số khác 0",
         "Khi hệ có nhiều phương trình hơn ẩn",
         "Khi định thức bằng 0",
         "Khi hệ thuần nhất", "A",
         "Cramer yêu cầu hệ vuông và định thức khác 0, nghiệm xi = Di/D.", "trung_binh"),
        ("Hệ phương trình tuyến tính thuần nhất luôn có:",
         "Vô nghiệm", "Nghiệm tầm thường (nghiệm không)",
         "Vô số nghiệm", "Đúng hai nghiệm", "B",
         "Hệ thuần nhất luôn có ít nhất nghiệm tầm thường x = 0.", "de"),
        ("Hệ thuần nhất có nghiệm không tầm thường khi nào?",
         "Khi định thức ma trận hệ số khác 0",
         "Khi hạng ma trận hệ số nhỏ hơn số ẩn",
         "Khi số phương trình bằng số ẩn",
         "Không bao giờ", "B",
         "Có nghiệm không tầm thường khi r(A) < n, tức hệ có vô số nghiệm.", "kho"),
    ],
    "Chương 3. Không gian vectơ": [
        ("Một hệ vectơ được gọi là độc lập tuyến tính khi nào?",
         "Khi tổ hợp tuyến tính bằng vectơ không chỉ xảy ra với mọi hệ số bằng 0",
         "Khi có ít nhất một vectơ bằng vectơ không",
         "Khi số vectơ bằng số chiều",
         "Khi các vectơ vuông góc nhau", "A",
         "Độc lập tuyến tính: tổ hợp bằng 0 kéo theo tất cả hệ số bằng 0.", "trung_binh"),
        ("Số chiều của không gian vectơ là:",
         "Số vectơ trong không gian", "Số vectơ trong một cơ sở của nó",
         "Số vectơ độc lập bất kỳ", "Luôn bằng 3", "B",
         "Số chiều là số phần tử của một cơ sở, và mọi cơ sở đều có cùng số phần tử.", "trung_binh"),
        ("Hệ n vectơ trong không gian n chiều lập thành cơ sở khi nào?",
         "Khi định thức lập từ các vectơ đó khác 0",
         "Khi các vectơ đều khác vectơ không",
         "Khi tổng các vectơ bằng 0",
         "Luôn luôn lập thành cơ sở", "A",
         "Định thức khác 0 tương đương hệ độc lập tuyến tính, với đủ n vectơ thì đó là cơ sở.", "kho"),
        ("Hạng của một hệ vectơ là gì?",
         "Số vectơ trong hệ",
         "Số vectơ độc lập tuyến tính tối đa của hệ",
         "Số vectơ phụ thuộc tuyến tính",
         "Tổng các tọa độ", "B",
         "Hạng của hệ vectơ là số vectơ độc lập tuyến tính tối đa rút ra được.", "trung_binh"),
        ("Nếu một hệ vectơ chứa vectơ không thì hệ đó:",
         "Độc lập tuyến tính", "Phụ thuộc tuyến tính",
         "Là cơ sở", "Có hạng bằng số vectơ", "B",
         "Hệ chứa vectơ không luôn phụ thuộc tuyến tính.", "de"),
    ],
}

# Cau hoi de o trang thai cho duyet, de demo man hinh kiem duyet
CHO_DUYET = [
    ("Chương 3. Quyền sở hữu và thừa kế",
     "Di chúc miệng chỉ có hiệu lực khi được lập trong trường hợp nào?",
     "Khi người lập di chúc đang đi công tác xa",
     "Khi tính mạng một người bị cái chết đe dọa và không thể lập di chúc bằng văn bản",
     "Khi người lập di chúc không biết chữ",
     "Khi có mặt đủ các con", "B",
     "Di chúc miệng chỉ được lập khi tính mạng bị cái chết đe dọa, và phải có người làm chứng theo luật định.",
     "kho", NGUON_BLDS, GP_VBQPPL, False),
    ("Chương 1. Ma trận và định thức",
     "Hạng của ma trận bằng 0 khi và chỉ khi:",
     "Ma trận là ma trận vuông", "Ma trận là ma trận không",
     "Ma trận có định thức bằng 1", "Ma trận là ma trận đơn vị", "B",
     "Chỉ ma trận không mới có hạng bằng 0.",
     "trung_binh", NGUON_TU_BIEN, GP_TU_BIEN, False),
    ("Chương 2. Hệ phương trình tuyến tính",
     "Điền từ còn thiếu: Phương pháp ______ biến đổi ma trận mở rộng về dạng bậc thang để giải hệ phương trình tuyến tính.",
     "Gauss", "Cramer", "Laplace", "Newton", "A",
     "Trích từ tài liệu nguồn: Phương pháp Gauss biến đổi ma trận mở rộng về dạng bậc thang.",
     "de", NGUON_TU_BIEN, GP_TU_BIEN, True),
]


def tao_bai_lam_mau(db, de_thi, danh_sach):
    """Tao vai bai thi da nop de trang thong ke co du lieu ngay tu dau.

    danh_sach: [(nguoi_dung, ty_le_dung), ...]
    """
    import random
    from datetime import timedelta

    kho = db.query(CauHoi).join(Chuong).filter(
        Chuong.mon_hoc_id == de_thi.mon_hoc_id,
        CauHoi.trang_thai == "da_duyet",
    ).all()
    if len(kho) < de_thi.so_cau:
        return

    for thu_tu_sv, (sv, ty_le) in enumerate(danh_sach):
        chon = random.sample(kho, de_thi.so_cau)
        bat_dau = datetime.utcnow() - timedelta(days=2, hours=thu_tu_sv)
        nop = bat_dau + timedelta(minutes=random.randint(5, de_thi.thoi_gian_phut))
        so_dung = round(de_thi.so_cau * ty_le)

        bai = BaiLam(
            de_thi_id=de_thi.id, sinh_vien_id=sv.id,
            tong_so_cau=de_thi.so_cau, so_cau_dung=so_dung,
            diem=round(so_dung / de_thi.so_cau * 10, 2),
            thoi_gian_bat_dau=bat_dau, thoi_gian_nop=nop,
            han_nop=bat_dau + timedelta(minutes=de_thi.thoi_gian_phut),
            da_nop=True, nop_tre=False,
        )
        db.add(bai)
        db.flush()

        for i, ch in enumerate(chon, start=1):
            nhan = ["A", "B", "C", "D"]
            random.shuffle(nhan)
            dung = i <= so_dung
            if dung:
                vi_tri = "ABCD"[nhan.index(ch.dap_an_dung)]
                goc = ch.dap_an_dung
            else:
                goc = next(x for x in "ABCD" if x != ch.dap_an_dung)
                vi_tri = "ABCD"[nhan.index(goc)]
            db.add(ChiTietBaiLam(
                bai_lam_id=bai.id, cau_hoi_id=ch.id, thu_tu=i,
                thu_tu_dap_an=",".join(nhan), dap_an_chon=goc, dung=dung,
            ))
            ch.so_lan_xuat_hien = (ch.so_lan_xuat_hien or 0) + 1
            if dung:
                ch.so_lan_tra_loi_dung = (ch.so_lan_tra_loi_dung or 0) + 1

        diem_thuong = DIEM_HOAN_THANH_BAI_THI
        db.add(NhatKyDiem(nguoi_dung_id=sv.id, so_diem=DIEM_HOAN_THANH_BAI_THI,
                          ly_do=f"Hoàn thành bài thi #{bai.id}"))
        if bai.diem >= 8:
            diem_thuong += DIEM_THUONG_DIEM_CAO
            db.add(NhatKyDiem(nguoi_dung_id=sv.id, so_diem=DIEM_THUONG_DIEM_CAO,
                              ly_do=f"Đạt {bai.diem} điểm bài #{bai.id}"))
        sv.diem_thuong = (sv.diem_thuong or 0) + diem_thuong
    db.commit()


def khoi_tao_that(db):
    """Khoi tao cho ban chay that: chi mot tai khoan quan tri, khong gi them.

    Du lieu mau ben duoi dung mat khau de doan (admin123, gv123456, sv123456) va
    nhung mat khau do nam cong khai trong ma nguon. Dua nguyen bo do len
    mot trang web that nghia la bat ky ai doc ma nguon cung vao duoc quyen
    quan tri. Vi vay o che do that, ham nay chi tao duy nhat mot tai khoan
    quan tri voi mat khau do nguoi trien khai tu dat, va khong tao bat ky
    tai khoan hay cau hoi mau nao.
    """
    mat_khau = os.environ.get("ADMIN_MAT_KHAU", "")
    ten = os.environ.get("ADMIN_TEN_DANG_NHAP", "admin").strip() or "admin"

    if len(mat_khau) < 10:
        print("LOI: che do that doi bien ADMIN_MAT_KHAU dai tu 10 ky tu.")
        print("     Vi du (PowerShell):")
        print('       $env:ADMIN_MAT_KHAU = "mat-khau-that-dai-va-kho-doan"')
        print("     Khong tu dat mat khau mac dinh, vi mat khau mac dinh tren")
        print("     mot trang web cong khai la mo san cua cho nguoi khac vao.")
        return False

    if mat_khau in ("admin123", "123456", "password", "matkhau"):
        print("LOI: mat khau nay qua de doan, hay chon mat khau khac.")
        return False

    tao_nguoi_dung(db, ten, mat_khau, "Quản trị hệ thống", "admin")
    db.commit()
    print("Da khoi tao he thong o che do THAT.")
    print(f"  - Tai khoan quan tri: {ten}")
    print("  - Khong tao du lieu mau. Dang nhap roi tu tao mon hoc va chuong.")
    return True


def main():
    # Kiem tra xem DA CO DU LIEU hay chua, thay vi kiem tra su ton tai cua
    # tep onthi.db. Tep chi ton tai khi dung SQLite; khi chay tren
    # PostgreSQL thi khong co tep nao de ma kiem tra.
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(NguoiDung).first():
        print("Co so du lieu da co du lieu. Xoa di roi chay lai neu muon "
              "tao lai tu dau (SQLite: xoa tep onthi.db).")
        db.close()
        return

    # CHE_DO=that khi trien khai cho nguoi dung that; mac dinh la ban
    # phat trien tren may ca nhan, co day du du lieu mau de chay thu.
    if os.environ.get("CHE_DO", "").strip().lower() == "that":
        khoi_tao_that(db)
        db.close()
        return

    admin = tao_nguoi_dung(db, "admin", "admin123", "Quản trị hệ thống", "admin")
    gv1 = tao_nguoi_dung(db, "gv.nhuong", "gv123456", "Lê Đắc Nhường",
                         "giang_vien", don_vi="Khoa Công nghệ thông tin",
                         so_dien_thoai="0912345001")
    gv2 = tao_nguoi_dung(db, "gv.huyen", "gv123456", "Thái Thu Huyền",
                         "giang_vien", don_vi="Khoa Toán và Khoa học tự nhiên",
                         so_dien_thoai="0912345002")
    # Mot don xin quyen giang vien dang cho phe chuan, de trang phe chuan
    # cua quan tri co du lieu that ngay lan chay dau tien.
    tao_nguoi_dung(db, "gv.minh", "gv123456", "Nguyễn Quang Minh", "giang_vien",
                   email="minh.nq@dhhp.edu.vn", don_vi="Khoa Ngoại ngữ",
                   so_dien_thoai="0912345003", cho_kich_hoat=True)
    sv1 = tao_nguoi_dung(db, "sv.hiep", "sv123456", "Phạm Huy Hiệp", "sinh_vien",
                         ma_sinh_vien="2451010101", lop="CNTT2.K24",
                         nganh="Công nghệ thông tin")
    sv2 = tao_nguoi_dung(db, "sv.dat", "sv123456", "Phạm Tuấn Đạt", "sinh_vien",
                         ma_sinh_vien="2451010102", lop="CNTT2.K24",
                         nganh="Công nghệ thông tin")
    # Tai khoan nay co tinh de trong ho so, de thu xem trang Thong tin
    # ca nhan hien dung chua khi nguoi dung chua dien gi.
    sv3 = tao_nguoi_dung(db, "sv.hoang", "sv123456", "sv.hoang", "sinh_vien")
    db.commit()
    for n in (admin, gv1, gv2, sv1, sv2, sv3):
        db.refresh(n)

    mon_pl = MonHoc(ma_mon="PLDC", ten_mon="Pháp luật đại cương",
                    mo_ta="Kiến thức pháp luật cơ bản, Bộ luật Dân sự 2015 và Hiến pháp 2013")
    mon_ds = MonHoc(ma_mon="DSTT", ten_mon="Đại số tuyến tính",
                    mo_ta="Ma trận, định thức, hệ phương trình tuyến tính, không gian vectơ")
    db.add_all([mon_pl, mon_ds])
    db.commit()
    db.refresh(mon_pl)
    db.refresh(mon_ds)

    chuong_map = {}
    for mon, bo_cau, nguon, gp in (
        (mon_pl, PHAP_LUAT, NGUON_BLDS, GP_VBQPPL),
        (mon_ds, DAI_SO, NGUON_TU_BIEN, GP_TU_BIEN),
    ):
        for i, (ten_chuong, danh_sach) in enumerate(bo_cau.items(), start=1):
            c = Chuong(mon_hoc_id=mon.id, ten_chuong=ten_chuong, thu_tu=i)
            db.add(c)
            db.commit()
            db.refresh(c)
            chuong_map[ten_chuong] = c
            for (nd, a, b, cc, d, dung, gt, dk) in danh_sach:
                ng = NGUON_HP if "Hiến pháp" in ten_chuong else nguon
                them_cau(db, c, nd, a, b, cc, d, dung, gt, dk, ng, gp,
                         trang_thai="da_duyet", nguoi_duyet=gv1)
            db.commit()

    for (ten_chuong, nd, a, b, cc, d, dung, gt, dk, ng, gp, ai) in CHO_DUYET:
        them_cau(db, chuong_map[ten_chuong], nd, a, b, cc, d, dung, gt, dk,
                 ng, gp, trang_thai="cho_duyet",
                 nguoi_dong_gop=sv1, sinh_boi_ai=ai)
    sv1.so_cau_dong_gop = 3
    db.commit()

    # --- Lich su kiem duyet cua cac cau hoi do AI de xuat ---------------
    # Du lieu nay de minh hoa dung nguyen tac cua de tai: AI chi de xuat,
    # giang vien moi la nguoi quyet dinh. Vi vay can co ca cau duoc duyet
    # lan cau bi tu choi, khong chi co cau dang cho.
    AI_DA_XU_LY = [
        ("Chương 1. Những quy định chung",
         "Theo Bộ luật Dân sự 2015, năng lực pháp luật dân sự của cá nhân có từ thời điểm nào?",
         "Khi người đó được sinh ra", "Khi người đó đủ sáu tuổi",
         "Khi người đó đủ mười tám tuổi", "Khi người đó có tài sản riêng", "A",
         "Năng lực pháp luật dân sự của cá nhân có từ khi người đó sinh ra và chấm dứt khi người đó chết.",
         "de", "da_duyet", ""),
        ("Chương 1. Những quy định chung",
         "Chủ thể nào sau đây không phải là chủ thể của quan hệ pháp luật dân sự?",
         "Cá nhân", "Pháp nhân", "Hộ gia đình", "Tài sản", "D",
         "Tài sản là khách thể của quan hệ pháp luật dân sự, không phải chủ thể.",
         "trung_binh", "da_duyet", ""),
        ("Chương 3. Quyền sở hữu và thừa kế",
         "Di sản thừa kế bao gồm những gì?",
         "Chỉ tài sản riêng của người chết",
         "Tài sản riêng của người chết và phần tài sản của người chết trong tài sản chung với người khác",
         "Chỉ phần tài sản chung", "Toàn bộ tài sản của gia đình", "B",
         "Di sản gồm tài sản riêng của người chết và phần tài sản của người chết trong tài sản chung với người khác.",
         "trung_binh", "da_duyet", ""),
        ("Chương 3. Quyền sở hữu và thừa kế",
         "Thời hiệu để người thừa kế yêu cầu chia di sản là bất động sản là bao nhiêu năm?",
         "10 năm", "20 năm", "30 năm", "Không có thời hiệu", "C",
         "Thời hiệu yêu cầu chia di sản là 30 năm đối với bất động sản, kể từ thời điểm mở thừa kế.",
         "kho", "da_duyet", ""),
        ("Chương 4. Hiến pháp và bộ máy nhà nước",
         "Hiến pháp năm 2013 của nước ta gồm bao nhiêu chương?",
         "9 chương", "10 chương", "11 chương", "12 chương", "C",
         "Hiến pháp năm 2013 gồm 11 chương và 120 điều.",
         "de", "da_duyet", ""),
        ("Chương 1. Những quy định chung",
         "Pháp luật là gì?",
         "Là ý chí của giai cấp thống trị", "Là quy tắc xử sự chung do Nhà nước ban hành và bảo đảm thực hiện",
         "Là đạo đức xã hội", "Là tập quán lâu đời", "B", "",
         "de", "tu_choi",
         "Câu hỏi quá rộng, phương án A và B đều có thể chấp nhận tùy cách hiểu; phần giải thích để trống."),
        ("Chương 3. Quyền sở hữu và thừa kế",
         "Ai là người được hưởng thừa kế nhiều nhất trong hàng thừa kế thứ nhất?",
         "Vợ hoặc chồng", "Con đẻ", "Cha mẹ đẻ", "Những người thừa kế cùng hàng được hưởng phần bằng nhau", "D",
         "", "trung_binh", "tu_choi",
         "Cách đặt câu hỏi sai bản chất: hàng thừa kế thứ nhất hưởng phần bằng nhau nên không có ai 'nhiều nhất'."),
    ]
    for (tc, nd, a, b, cc, d, dung, gt, dk, tt, ly_do) in AI_DA_XU_LY:
        ch = them_cau(db, chuong_map[tc], nd, a, b, cc, d, dung, gt, dk,
                      NGUON_HP if "Hiến pháp" in tc else NGUON_BLDS, GP_VBQPPL,
                      trang_thai=tt, nguoi_duyet=gv1, sinh_boi_ai=True)
        if tt == "tu_choi":
            ch.ly_do_tu_choi = ly_do
            ch.nguoi_duyet_id = gv1.id
    db.commit()

    de_giua_ky = DeThi(
        ten_de="Kiểm tra giữa kỳ - Pháp luật đại cương",
        mon_hoc_id=mon_pl.id, so_cau=10, thoi_gian_phut=15,
        nguoi_tao_id=gv1.id)
    db.add_all([
        de_giua_ky,
        DeThi(ten_de="Ôn tập chương Thừa kế",
              mon_hoc_id=mon_pl.id, chuong_id=chuong_map["Chương 3. Quyền sở hữu và thừa kế"].id,
              so_cau=5, thoi_gian_phut=10, nguoi_tao_id=gv1.id),
        DeThi(ten_de="Kiểm tra Đại số tuyến tính - Ma trận và định thức",
              mon_hoc_id=mon_ds.id, chuong_id=chuong_map["Chương 1. Ma trận và định thức"].id,
              so_cau=5, thoi_gian_phut=10, nguoi_tao_id=gv2.id),
        DeThi(ten_de="Tổng hợp Đại số tuyến tính",
              mon_hoc_id=mon_ds.id, so_cau=10, thoi_gian_phut=20,
              nguoi_tao_id=gv2.id),
    ])
    db.commit()
    db.refresh(de_giua_ky)

    tao_bai_lam_mau(db, de_giua_ky, [(sv1, 0.8), (sv2, 0.5), (sv3, 1.0)])

    tong = db.query(CauHoi).count()
    print("Da tao du lieu mau.")
    print(f"  - 2 mon hoc, {db.query(Chuong).count()} chuong, {tong} cau hoi")
    print(f"  - {db.query(DeThi).count()} de thi, "
          f"{db.query(BaiLam).count()} bai lam mau")
    print("Tai khoan: admin/admin123 | gv.nhuong/gv123456 | sv.hiep/sv123456")
    db.close()


if __name__ == "__main__":
    main()
