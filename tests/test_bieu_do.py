"""Kiem thu chuc nang ve bieu do tren du lieu quan-gio mau.

Su dung TongHopThoiTiet va cau hinh cua du an.
Cac dap so mong doi duoc tinh tay tu bang du lieu mau.

Pham vi kiem thu:
    - Ca thuong: kiem tra so lieu, nhan, chu giai va tep PNG.
    - Ca bien hop le: kiem tra nguong gio, gia tri 0 va du lieu thieu.
    - Ca loi: kiem tra ngoai le khi du lieu hoac cau hinh khong hop le.
    - Kiem tra cac phuong thuc tra cuu va dinh dang so.

Dap so tinh tay:
    Mua_nhe: +33,33%.
    Mua_vua_lon: +41,67%.
    Tuyet: -50,00%.
    Sau_mua: -8,33%.
    Moi nhom bao cao co 192 quan-gio du dieu kien.

Moi ca kiem thu su dung du lieu doc lai tu tep mau
de tranh anh huong den cac ca kiem thu khac.

Mau sac, bo cuc va kha nang doc nhan duoc kiem tra
thu cong bang cach mo cac tep PNG da xuat.
"""

from pathlib import Path

import pandas as pd
import pytest

from nyc_tai_nan.bieu_do import (
    BieuDoBiThuongMoiVu,
    BieuDoChenhLechTheoThoiGian,
    BieuDoChenhLechThoiTiet,
    BieuDoCoSo,
    BieuDoSoGioQuanSat,
    BieuDoTuVongTren1000Vu,
    BoVeBieuDo,
    ve_bieu_do,
)
from nyc_tai_nan.cau_hinh import CauHinh
from nyc_tai_nan.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiDuAnError,
    ThieuCotError,
)
from nyc_tai_nan.phan_tich import TongHopThoiTiet

TEP_MAU = Path(__file__).parent / "du_lieu_mau" / "du_lieu_phan_tich_tinh_tay.csv"

# Dap so tinh tay ve phan tram chenh lech so voi gio kho
CHENH_MAU = {"Mua_nhe": 100 / 3, "Mua_vua_lon": 125 / 3, "Tuyet": -50.0, "Sau_mua": -25 / 3}

NAN = float("nan")

def doc_du_lieu_mau() -> pd.DataFrame:
    """Doc du lieu mau dung cho kiem thu; moi lan goi la mot DataFrame moi."""
    return pd.read_csv(TEP_MAU)


def giu_so_gio(
    df: pd.DataFrame,
    nhom: str,
    loai_ngay: str | None = None,
    khung_gio: str | None = None,
    quan: str | None = None,
    so_gio_giu: int | None = None,
) -> pd.DataFrame:
    """Giu lai so quan-gio chi dinh trong moi o duoc chon.

    Cac tham so quan, loai_ngay va khung_gio dung de gioi han
    pham vi chon o. None nghia la chon tat ca.

    Mac dinh giu 11 quan-gio de o khong dat nguong 12.
    Bang mau chi co mot nam va mot mua.

    Tra ve:
        DataFrame sau khi bo cac dong du thua.
    """
    cau_hinh = CauHinh.tu_tep_yaml()["phan_tich"]
    if so_gio_giu is None:
        so_gio_giu = cau_hinh["so_gio_toi_thieu_moi_o"] - 1
    nhom_bao_cao = cau_hinh["nhom_bao_cao"]
    cac_nhom_goc = nhom_bao_cao.get(nhom, [nhom])
    chon = df["nhom_thoi_tiet"].isin(cac_nhom_goc)
    if quan is not None:
        chon &= df["quan"] == quan
    if loai_ngay is not None:
        chon &= df["loai_ngay"] == loai_ngay
    if khung_gio is not None:
        chon &= df["khung_gio"] == khung_gio
    cac_o = df[chon].groupby(["quan", "loai_ngay", "khung_gio"])
    for _, o in cac_o:
        df = df.drop(o.index[so_gio_giu:])
    return df


def ve_hinh(lop_bieu_do: type, df: pd.DataFrame):
    """Ve mot bieu do tu df bang bo phan tich that; tra ve truc chinh cua hinh."""
    cau_hinh = CauHinh.tu_tep_yaml()
    tong_hop = TongHopThoiTiet(df, cau_hinh["phan_tich"])
    hinh = lop_bieu_do(tong_hop, cau_hinh["bieu_do"]).ve()
    return hinh.axes[0]


def do_rong_cot(truc) -> list[float]:
    """Lay do rong cua cac cot ngang."""
    return [float(cot.get_width()) for cot in truc.patches]


def toa_do_diem(truc) -> list[float]:
    """Lay toa do X cua tung diem, diem thieu la NaN."""
    return [float(diem.get_offsets().filled(NAN)[0, 0]) for diem in truc.collections]


def du_lieu_nhiet(truc) -> list[list[float]]:
    """Lay ma tran gia tri cua heatmap, giu cac o NaN."""
    return truc.images[0].get_array().filled(NAN).tolist()


def chu_tren_hinh(truc) -> list[str]:
    """Lay noi dung cac doi tuong chu nam trong vung ve cua truc."""
    return [chu.get_text() for chu in truc.texts]


def chu_chu_giai(truc) -> list[str]:
    """Lay noi dung cac muc trong chu giai cua bieu do."""
    chu_giai = truc.get_legend()
    if chu_giai is None:
        return []
    return [chu.get_text() for chu in chu_giai.get_texts()]


def theo_thu_tu_nhom(dap_so: dict) -> list[float]:
    """Tra ve danh sach dap so theo thu tu nhom thoi tiet trong cau hinh."""
    thu_tu = CauHinh.tu_tep_yaml()["bieu_do"]["thu_tu_nhom"]
    return [dap_so[nhom] for nhom in thu_tu]


# --------------------------------------------------------------------------------------
# Ca thuong cua ham cong khai ve_bieu_do()
# --------------------------------------------------------------------------------------
def test_ve_bieu_do_du_lieu_mau(tmp_path):
    """Tra ve list[Path] gom cac tep png dung ten, chi ghi vao thu muc ra, khong sua df."""
    cau_hinh_hinh = CauHinh.tu_tep_yaml()["bieu_do"]
    df = doc_du_lieu_mau()
    truoc = df.copy()
    cac_tep = ve_bieu_do(df, tmp_path)
    cac_ma = [
        "chenh_lech_thoi_tiet",
        "chenh_lech_theo_thoi_gian",
        "so_gio_quan_sat",
        "bi_thuong_moi_vu",
        "tu_vong_tren_1000_vu",
    ]
    ten_mong_doi = [cau_hinh_hinh["ten_tep"][ma] for ma in cac_ma]
    assert len(cac_tep) == 5
    assert isinstance(cac_tep, list)
    assert [tep.name for tep in cac_tep] == ten_mong_doi

    for tep in cac_tep:
        assert isinstance(tep, Path)
        assert tep.parent == tmp_path
        assert tep.suffix == ".png"
        assert tep.stat().st_size > 0
    assert sorted(tep.name for tep in tmp_path.iterdir()) == sorted(ten_mong_doi)
    assert int(cau_hinh_hinh["dpi"]) >= 150
    pd.testing.assert_frame_equal(df, truoc)


# --------------------------------------------------------------------------------------
# Ca thuong cua tung bieu do va cach trinh bay
# --------------------------------------------------------------------------------------
def test_bieu_do_so_lieu_mau():
    """Kiem tra so lieu cua cot ngang, heatmap va donut."""
    df = doc_du_lieu_mau()

    # Hinh 1: Chieu rong cot ngang
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    assert do_rong_cot(truc) == pytest.approx(theo_thu_tu_nhom(CHENH_MAU))
    assert len(truc.patches) == 4
    assert "n/a" not in chu_tren_hinh(truc)
    for nhan in ["+33,33%", "+41,67%", "-50,00%", "-8,33%"]:
        assert nhan in chu_tren_hinh(truc)

    # Hinh 2: Ma tran chenh lech
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    ma_tran = du_lieu_nhiet(truc)
    assert len(ma_tran) == 4
    assert all(len(hang) == 4 for hang in ma_tran)
    assert "n/a" not in chu_tren_hinh(truc)
    for nhan in ["+33,33%", "+41,67%", "-50,00%", "-8,33%"]:
        assert nhan in chu_tren_hinh(truc)
    assert chu_tren_hinh(truc).count("n = 96") == 16

    # Hai cot loai ngay theo dap so cua bang mau
    for hang, chenh in zip(ma_tran, theo_thu_tu_nhom(CHENH_MAU)):
        assert hang[2:] == pytest.approx([chenh, chenh])

    # Hinh 3: Bon nhom co cung so quan-gio
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert "768" in chu_tren_hinh(truc)
    assert len(truc.patches) == 4
    for mieng in truc.patches:
        assert mieng.theta2 - mieng.theta1 == pytest.approx(90)
    cac_nhan = chu_chu_giai(truc)
    assert len(cac_nhan) == 4
    for nhan in cac_nhan:
        assert "192 (25,00%)" in nhan
    assert chu_tren_hinh(truc).count("25,00%") == 4


def test_bieu_do_phan_biet_0_va_nan():
    """Kiem tra chenh lech bang 0 khong bi xem la thieu du lieu.

    Dat so vu moi quan-gio cua Mua_vua_lon bang muc nen kho:
        Manhattan: 2 vu/quan-gio.
        Brooklyn: 4 vu/quan-gio.
    -> Bieu do phai hien thi +0,00% thay vi n/a.
    """
    df = doc_du_lieu_mau()
    vua_lon = df["nhom_thoi_tiet"].isin(["Mua_vua", "Mua_lon"])
    df.loc[vua_lon & (df["quan"] == "MANHATTAN"), "so_vu"] = 2
    df.loc[vua_lon & (df["quan"] == "BROOKLYN"), "so_vu"] = 4
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    assert do_rong_cot(truc) == pytest.approx(theo_thu_tu_nhom({**CHENH_MAU, "Mua_vua_lon": 0.0}))
    assert "+0,00%" in chu_tren_hinh(truc)
    assert "n/a" not in chu_tren_hinh(truc)


def test_bieu_do_trinh_bay():
    """Kiem tra tieu de, nhan truc, don vi va chu giai."""
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    nhan_truc = bd["nhan_truc"]
    df = doc_du_lieu_mau()

    cac_bieu_do = [
        (BieuDoChenhLechThoiTiet, "chenh_phan_tram", "nhom_thoi_tiet"),
        (BieuDoChenhLechTheoThoiGian, "dac_diem_thoi_gian", "nhom_thoi_tiet"),
        (BieuDoBiThuongMoiVu, "so_nguoi_bi_thuong_moi_vu", "nhom_thoi_tiet"),
        (BieuDoTuVongTren1000Vu, "so_nguoi_tu_vong_tren_1000_vu", "nhom_thoi_tiet"),
    ]

    for lop, khoa_x, khoa_y in cac_bieu_do:
        truc = ve_hinh(lop, df)
        assert truc.get_title() == bd["tieu_de"][lop.ma]
        assert truc.get_xlabel() == nhan_truc[khoa_x]
        assert truc.get_ylabel() == nhan_truc[khoa_y]

        # Kiem tra chu giai n/a
        if lop in (BieuDoBiThuongMoiVu, BieuDoTuVongTren1000Vu):
            khoa_na = "khong_du_thuong_vong"
        else:
            khoa_na = "khong_du_dieu_kien"
        assert f"n/a - {nhan_truc[khoa_na]}" not in chu_chu_giai(truc)

        # Heatmap co thanh mau rieng, khong co chu giai rong
        if lop is BieuDoChenhLechTheoThoiGian:
            assert truc.get_legend() is None

            thanh_mau = truc.figure.axes[1]
            assert thanh_mau.get_xlabel() == nhan_truc["chenh_phan_tram"]
            dinh_dang = thanh_mau.xaxis.get_major_formatter()
            assert dinh_dang(2.5, 0) == "2,5"

        else:
            # Kiem tra chi co chu giai duong tham chieu
            if lop is BieuDoChenhLechThoiTiet:
                khoa_moc = "moc_gio_kho"
                cac_gia_tri = do_rong_cot(truc)
            else:
                khoa_moc = "muc_gio_kho"
                cac_gia_tri = toa_do_diem(truc)
            assert chu_chu_giai(truc) == [nhan_truc[khoa_moc]]
            assert truc.get_legend().get_title().get_text() == ""

            # Kiem tra gioi han truc
            trai, phai = truc.get_xlim()
            assert trai <= 0 <= phai
            for gia_tri in cac_gia_tri:
                if pd.notna(gia_tri):
                    assert trai <= gia_tri <= phai

            dinh_dang = truc.xaxis.get_major_formatter()
            assert dinh_dang(0.25, 0) == "0,25"

    # Donut khong can nhan truc X, Y
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert truc.get_title() == bd["tieu_de"]["so_gio_quan_sat"]
    assert truc.get_legend() is not None
    assert nhan_truc["don_vi_quan_sat"] in chu_tren_hinh(truc)


def test_bo_hinh_tra_cuu(tmp_path):
    """BoHinhDaVe tra cuu duoc theo so thu tu va theo ten tep; ten khong co thi LoiDuAnError."""
    ten_tep = CauHinh.tu_tep_yaml()["bieu_do"]["ten_tep"]
    ten_hinh_dau = ten_tep["chenh_lech_thoi_tiet"]
    bo_hinh = BoVeBieuDo(doc_du_lieu_mau(), tmp_path).ve_tat_ca()

    assert len(bo_hinh) == 5
    assert bo_hinh[3].name == ten_tep["bi_thuong_moi_vu"]
    assert bo_hinh[4].name == ten_tep["tu_vong_tren_1000_vu"]
    assert bo_hinh[0].name == ten_hinh_dau
    assert bo_hinh[Path(ten_hinh_dau).stem] == bo_hinh[0]

    with pytest.raises(LoiDuAnError):
        bo_hinh["khong_co_hinh_nay"]
    with pytest.raises(IndexError):
        bo_hinh[5]


# --------------------------------------------------------------------------------------
# Dinh dang nhan
# --------------------------------------------------------------------------------------
def test_dinh_dang_so():
    """Kiem tra dinh dang so nguyen va so thap phan."""
    # So nguyen
    assert BieuDoCoSo.dinh_dang_so(0) == "0"
    assert BieuDoCoSo.dinh_dang_so(999) == "999"
    assert BieuDoCoSo.dinh_dang_so(1234567) == "1.234.567"
    assert BieuDoCoSo.dinh_dang_so(1234.6) == "1.235"

    # So thap phan
    assert BieuDoCoSo.dinh_dang_so_thap_phan(0) == "0,00"
    assert BieuDoCoSo.dinh_dang_so_thap_phan(1.234) == "1,23"
    assert BieuDoCoSo.dinh_dang_so_thap_phan(1234.56) == "1.234,56"
    assert BieuDoCoSo.dinh_dang_so_thap_phan(0.35, 3) == "0,350"

    # Nhan vach chia truc so
    assert BieuDoCoSo._dinh_dang_vach_chia(0, 0) == "0"
    assert BieuDoCoSo._dinh_dang_vach_chia(2.5, 1) == "2,5"
    assert BieuDoCoSo._dinh_dang_vach_chia(1000.5, 2) == "1.000,5"


def test_dinh_dang_phan_tram():
    """Phan tram co dau va hai chu so thap phan va dau phay;
    gia tri thieu thanh chuoi rong."""
    assert BieuDoCoSo.dinh_dang_phan_tram(25) == "+25,00%"
    assert BieuDoCoSo.dinh_dang_phan_tram(-5) == "-5,00%"
    assert BieuDoCoSo.dinh_dang_phan_tram(0) == "+0,00%"
    assert BieuDoCoSo.dinh_dang_phan_tram(12.546) == "+12,55%"
    assert BieuDoCoSo.dinh_dang_phan_tram(NAN) == ""


# --------------------------------------------------------------------------------------
# Thieu du lieu
# --------------------------------------------------------------------------------------
def test_bieu_do_nhom_thieu_du_lieu():
    """Kiem tra khi nhom tuyet khong con o hop le."""
    df = giu_so_gio(doc_du_lieu_mau(), "Tuyet_Bang")
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    vi_tri = bd["thu_tu_nhom"].index("Tuyet")
    ten_tuyet = bd["nhan"]["Tuyet"]
    don_vi = bd["nhan_truc"]["don_vi_quan_sat"]
    ghi_chu = bd["nhan_truc"]["khong_du_dieu_kien"]

    # Hinh 1: Tuyet hien n/a va n = 0
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    assert do_rong_cot(truc) == pytest.approx(
        theo_thu_tu_nhom({**CHENH_MAU, "Tuyet": NAN}), nan_ok=True
    )
    assert chu_tren_hinh(truc).count("n/a") == 1
    assert truc.get_yticklabels()[vi_tri].get_text() == (f"{ten_tuyet}\n(n = 0 {don_vi})")
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)

    # Hinh 2: Ca hang tuyet deu thieu
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    assert all(pd.isna(v) for v in du_lieu_nhiet(truc)[vi_tri])
    assert chu_tren_hinh(truc).count("n/a") == 4
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)
    assert chu_tren_hinh(truc).count("n = 0") == 4

    # Hinh 3: Tuyet co 0 quan-gio, ty trong 0%
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert f"{ten_tuyet}: 0 (0,00%)" in chu_chu_giai(truc)
    assert "576" in chu_tren_hinh(truc)  # khi tuyet bi loai, ba nhom van con 192 quan sát
    # -> so quan-gio du dieu kien la 576
    assert f"n/a - {ghi_chu}" not in chu_chu_giai(truc)


@pytest.mark.parametrize(
    "quan, chenh_cuoi_tuan, so_nhan_na",
    [("MANHATTAN", 25.0, 0), (None, NAN, 1)],
    ids=["thieu-o-manhattan", "thieu-o-ca-hai-quan"],
)
def test_bieu_do_mua_nhe_cuoi_tuan_thieu_gio(quan, chenh_cuoi_tuan, so_nhan_na):
    """Kiem tra o mua nhe cuoi tuan khi thieu gio."""
    df = giu_so_gio(doc_du_lieu_mau(), "Mua_nhe", loai_ngay="cuoi_tuan", quan=quan)
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    ma_tran = du_lieu_nhiet(truc)
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    vi_tri = bd["thu_tu_nhom"].index("Mua_nhe")

    # Hai cot cuoi la ngay thuong va cuoi tuan
    assert ma_tran[vi_tri][2:] == pytest.approx(
        [CHENH_MAU["Mua_nhe"], chenh_cuoi_tuan], nan_ok=True
    )
    assert chu_tren_hinh(truc).count("n/a") == so_nhan_na


def test_bieu_do_khong_o_hop_le():
    """Kiem tra khi khong co o nao du nen kho."""
    df = giu_so_gio(doc_du_lieu_mau(), "Kho_rao")
    nhan_truc = CauHinh.tu_tep_yaml()["bieu_do"]["nhan_truc"]
    ghi_chu = nhan_truc["khong_du_dieu_kien"]

    # Hinh 1: Tat ca cac nhom deu n/a
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    assert all(pd.isna(v) for v in do_rong_cot(truc))
    assert chu_tren_hinh(truc).count("n/a") == 4

    # Hinh 2: Toan bo ma tran deu n/a
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    assert all(pd.isna(v) for hang in du_lieu_nhiet(truc) for v in hang)
    assert chu_tren_hinh(truc).count("n/a") == 16
    assert chu_tren_hinh(truc).count("n = 0") == 16

    # Hinh 3: Khong ve vanh khuyen neu tong bang 0
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert len(truc.patches) == 0
    assert "0" in chu_tren_hinh(truc)
    assert ghi_chu in chu_tren_hinh(truc)
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)


def test_bieu_do_khop_so_gio():
    """Kiem tra so quan-gio nhat quan giua cac bieu do.

    Mot o mua nhe cua Manhattan chi con 11 quan-gio
    nen bi loai khoi phep so sanh.

    Mua_nhe con 168 quan-gio, cac nhom con lai co 192.
    Nhan truc cua bieu do chenh lech va chu giai donut
    phai cung khop voi dap so tinh tay.
    """
    df = giu_so_gio(
        doc_du_lieu_mau(), "Mua_nhe", loai_ngay="cuoi_tuan", khung_gio="ban_ngay", quan="MANHATTAN"
    )

    truc_chenh = ve_hinh(BieuDoChenhLechThoiTiet, df)
    truc_so_gio = ve_hinh(BieuDoSoGioQuanSat, df)

    cau_hinh_hinh = CauHinh.tu_tep_yaml()["bieu_do"]
    thu_tu = cau_hinh_hinh["thu_tu_nhom"]
    nhan_nhom = cau_hinh_hinh["nhan"]
    don_vi = cau_hinh_hinh["nhan_truc"]["don_vi_quan_sat"]

    dap_so = {"Mua_nhe": 168, "Mua_vua_lon": 192, "Tuyet": 192, "Sau_mua": 192}
    nhan_mong_doi = []
    for nhom in thu_tu:
        n = dap_so[nhom]
        ten = nhan_nhom[nhom]
        nhan_mong_doi.append(f"{ten}\n(n = {n} {don_vi})")
    nhan_thuc_te = [nhan.get_text() for nhan in truc_chenh.get_yticklabels()]
    assert nhan_thuc_te == nhan_mong_doi
    tong = sum(dap_so.values())

    for nhom in thu_tu:
        n = dap_so[nhom]
        ten = nhan_nhom[nhom]
        ty_trong = f"{n / tong * 100:.2f}".replace(".", ",")
        nhan = f"{ten}: {n} ({ty_trong}%)"
        assert nhan in chu_chu_giai(truc_so_gio)


# --------------------------------------------------------------------------------------
# Thuong vong tren so vu tai nan
# --------------------------------------------------------------------------------------
def test_bieu_do_thuong_vong():
    """Hai bieu do co ca gio kho, dung chi tieu va nhan n theo so vu."""
    df = doc_du_lieu_mau()
    cau_hinh = CauHinh.tu_tep_yaml()
    bd = cau_hinh["bieu_do"]
    cac_nhom = [cau_hinh["phan_tich"]["nhom_goc"]] + bd["thu_tu_nhom"]

    # Dap so tinh tay: (tong vu, bi thuong/vu, tu vong/1000 vu).
    dap_so = {
        "Kho_rao": (576, 288 / 576, 0),
        "Mua_nhe": (768, 288 / 768, 4000 / 768),
        "Mua_vua_lon": (816, 624 / 816, 8000 / 816),
        "Tuyet": (288, 288 / 288, 8000 / 288),
        "Sau_mua": (528, 336 / 528, 0),
    }
    truc_bi_thuong = ve_hinh(BieuDoBiThuongMoiVu, df)
    truc_tu_vong = ve_hinh(BieuDoTuVongTren1000Vu, df)
    assert toa_do_diem(truc_bi_thuong) == pytest.approx([dap_so[n][1] for n in cac_nhom])
    assert toa_do_diem(truc_tu_vong) == pytest.approx([dap_so[n][2] for n in cac_nhom])

    nhan_mong_doi = []
    for nhom in cac_nhom:
        ten = bd["nhan"][nhom]
        n = dap_so[nhom][0]
        nhan_mong_doi.append(f"{ten}\n(n = {n} {bd['nhan_truc']['don_vi_so_vu']})")
    for truc in (truc_bi_thuong, truc_tu_vong):
        assert [nhan.get_text() for nhan in truc.get_yticklabels()] == nhan_mong_doi
        assert "n/a" not in chu_tren_hinh(truc)
    assert "0,00" in chu_tren_hinh(truc_tu_vong)
    assert "0,50" in chu_tren_hinh(truc_bi_thuong)


def test_bieu_do_thuong_vong_thieu_du_lieu():
    """Gia tri thieu va nhom co 0 vu la n/a; 0 tu vong that van hien thi 0."""
    df = doc_du_lieu_mau()
    vi_tri = df[df["nhom_thoi_tiet"] == "Mua_nhe"].index[0]
    df.loc[vi_tri, "so_nguoi_bi_thuong"] = NAN
    tuyet = df["nhom_thoi_tiet"] == "Tuyet_Bang"
    df.loc[tuyet, ["so_vu", "so_nguoi_bi_thuong", "so_nguoi_tu_vong"]] = 0

    cau_hinh = CauHinh.tu_tep_yaml()
    cac_nhom = [cau_hinh["phan_tich"]["nhom_goc"]] + cau_hinh["bieu_do"]["thu_tu_nhom"]
    truc_bi_thuong = ve_hinh(BieuDoBiThuongMoiVu, df)
    truc_tu_vong = ve_hinh(BieuDoTuVongTren1000Vu, df)
    dap_so_bi_thuong = {
        "Kho_rao": 0.5,
        "Mua_nhe": NAN,
        "Mua_vua_lon": 624 / 816,
        "Tuyet": NAN,
        "Sau_mua": 336 / 528,
    }
    dap_so_tu_vong = {
        "Kho_rao": 0,
        "Mua_nhe": 4000 / 768,
        "Mua_vua_lon": 8000 / 816,
        "Tuyet": NAN,
        "Sau_mua": 0,
    }
    assert toa_do_diem(truc_bi_thuong) == pytest.approx(
        [dap_so_bi_thuong[n] for n in cac_nhom], nan_ok=True
    )
    assert toa_do_diem(truc_tu_vong) == pytest.approx(
        [dap_so_tu_vong[n] for n in cac_nhom], nan_ok=True
    )
    assert chu_tren_hinh(truc_bi_thuong).count("n/a") == 2
    assert chu_tren_hinh(truc_tu_vong).count("n/a") == 1
    assert "0,00" in chu_tren_hinh(truc_tu_vong)

    ghi_chu = cau_hinh["bieu_do"]["nhan_truc"]["khong_du_thuong_vong"]
    for truc in (truc_bi_thuong, truc_tu_vong):
        assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)


def test_thuong_vong_khong_can_du_nguong():
    """Mot quan-gio co tai nan van tinh duoc thuong vong, du khong du nguong 12 gio."""
    df = doc_du_lieu_mau()
    mua_nhe = df[(df["quan"] == "BROOKLYN") & (df["nhom_thoi_tiet"] == "Mua_nhe")]
    df = pd.concat([df[df["nhom_thoi_tiet"] == "Kho_rao"], mua_nhe.iloc[:1]], ignore_index=True)

    truc = ve_hinh(BieuDoBiThuongMoiVu, df)
    cac_nhom = ["Kho_rao"] + CauHinh.tu_tep_yaml()["bieu_do"]["thu_tu_nhom"]
    dap_so = {"Kho_rao": 0.5, "Mua_nhe": 2 / 5, "Mua_vua_lon": NAN, "Tuyet": NAN, "Sau_mua": NAN}
    assert toa_do_diem(truc) == pytest.approx([dap_so[n] for n in cac_nhom], nan_ok=True)


def test_bieu_do_thuong_vong_gio_0_vu_co_thuong_vong_thieu():
    """Quan-gio 0 vu co thuong vong NaN (do buoc bo sung gio): khong lam nhom thanh n/a."""
    df = doc_du_lieu_mau()
    df.loc[df["so_vu"] == 0, ["so_nguoi_bi_thuong", "so_nguoi_tu_vong"]] = NAN

    truc_bi_thuong = ve_hinh(BieuDoBiThuongMoiVu, df)
    truc_tu_vong = ve_hinh(BieuDoTuVongTren1000Vu, df)

    assert toa_do_diem(truc_bi_thuong) == pytest.approx([0.5, 288 / 768, 624 / 816, 1.0, 336 / 528])
    assert toa_do_diem(truc_tu_vong) == pytest.approx([0, 4000 / 768, 8000 / 816, 8000 / 288, 0])
    assert "n/a" not in chu_tren_hinh(truc_bi_thuong)


@pytest.mark.parametrize(
    "cot, lop_thieu, lop_con_lai",
    [
        ("so_nguoi_bi_thuong", BieuDoBiThuongMoiVu, BieuDoTuVongTren1000Vu),
        ("so_nguoi_tu_vong", BieuDoTuVongTren1000Vu, BieuDoBiThuongMoiVu),
    ],
)
def test_bieu_do_cot_thuong_vong_toan_thieu(tmp_path, cot, lop_thieu, lop_con_lai):
    """Ca nam hinh van duoc xuat khi mot cot thuong vong toan NaN."""
    df = doc_du_lieu_mau()
    df[cot] = NAN
    cac_tep = ve_bieu_do(df, tmp_path)
    assert len(cac_tep) == 5
    assert all(tep.is_file() for tep in cac_tep)

    # Chi tieu bi thieu: ca nam nhom hien n/a
    truc = ve_hinh(lop_thieu, df)

    assert len(toa_do_diem(truc)) == 5
    assert all(pd.isna(v) for v in toa_do_diem(truc))
    assert chu_tren_hinh(truc).count("n/a") == 5

    ghi_chu = CauHinh.tu_tep_yaml()["bieu_do"]["nhan_truc"]["khong_du_thuong_vong"]
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)

    # Khong ve duong tham chieu khi gio kho cung thieu
    assert len(truc.lines) == 0

    # Chi tieu con lai van duoc ve binh thuong
    truc_con_lai = ve_hinh(lop_con_lai, df)
    assert "n/a" not in chu_tren_hinh(truc_con_lai)
    assert all(pd.notna(v) for v in toa_do_diem(truc_con_lai))


# --------------------------------------------------------------------------------------
# Ca bien cua ve_bieu_do
# --------------------------------------------------------------------------------------
def test_ve_bieu_do_bang_rong(tmp_path):
    """Bang co du cot nhung khong co dong -> BangRongError, khong tao thu muc ra."""
    df_rong = doc_du_lieu_mau().iloc[0:0]
    thu_muc_ra = tmp_path / "hinh"

    with pytest.raises(BangRongError):
        ve_bieu_do(df_rong, thu_muc_ra)
    assert not thu_muc_ra.exists()


def test_ve_bieu_do_cot_so_vu_toan_thieu(tmp_path):
    """Cot so_vu toan gia tri thieu -> CotToanThieuError."""
    df = doc_du_lieu_mau()
    df["so_vu"] = NAN

    with pytest.raises(CotToanThieuError):
        ve_bieu_do(df, tmp_path)


@pytest.mark.parametrize("cot", ["quan", "so_nguoi_bi_thuong", "so_nguoi_tu_vong"])
def test_ve_bieu_do_thieu_cot_bat_buoc(tmp_path, cot):
    """Kiem tra ve_bieu_do khi bang dau vao thieu mot cot bat buoc.

    Moi lan chay, xoa mot cot khoi bang mau. Ham phai bao ThieuCotError
    truoc khi tao thu muc chua hinh.
    """
    df = doc_du_lieu_mau().drop(columns=[cot])
    thu_muc_ra = tmp_path / "hinh"

    with pytest.raises(ThieuCotError):
        ve_bieu_do(df, thu_muc_ra)
    assert not thu_muc_ra.exists()


@pytest.mark.parametrize("so_gio, tong", [(12, 96), (11, 0)])
def test_ve_bieu_do_nguong_gio(so_gio, tong):
    """O co 12 quan-gio duoc giu, o co 11 quan-gio bi loai."""
    df = giu_so_gio(doc_du_lieu_mau(), "Tuyet_Bang", so_gio_giu=so_gio)
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    nhan = [t.get_text() for t in ve_hinh(BieuDoChenhLechThoiTiet, df).get_yticklabels()]
    don_vi = bd["nhan_truc"]["don_vi_quan_sat"]
    assert f"{bd['nhan']['Tuyet']}\n(n = {tong} {don_vi})" in nhan


def test_bieu_do_phan_biet_khung_gio():
    """Doi so vu tuyet ban ngay chi lam doi cot ban ngay."""
    df = doc_du_lieu_mau()
    vi_tri = CauHinh.tu_tep_yaml()["bieu_do"]["thu_tu_nhom"].index("Tuyet")
    goc = du_lieu_nhiet(ve_hinh(BieuDoChenhLechTheoThoiGian, df))[vi_tri]
    chon = (df["nhom_thoi_tiet"] == "Tuyet_Bang") & (df["khung_gio"] == "ban_ngay")
    df.loc[chon & (df["quan"] == "MANHATTAN"), "so_vu"] = 2
    df.loc[chon & (df["quan"] == "BROOKLYN"), "so_vu"] = 4
    hang = du_lieu_nhiet(ve_hinh(BieuDoChenhLechTheoThoiGian, df))[vi_tri]
    assert hang[:2] == pytest.approx([0.0, goc[1]])
