"""Kiem thu chuc nang ve bieu do tren du lieu quan-gio mau.

Su dung TongHopThoiTiet va cau hinh cua du an.
Cac dap so mong doi duoc tinh tay tu bang du lieu mau.

Pham vi kiem thu:
    - Ca thuong: kiem tra so lieu, nhan, chu giai va tep PNG.
    - Ca bien hop le: kiem tra nguong gio, gia tri 0 va du lieu thieu.
    - Ca loi: kiem tra ngoai le khi du lieu dau vao khong hop le.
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
    BoHinhDaVe,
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

# Dap so tinh tay phan tram chenh lech so voi gio kho
CHENH_MAU = {
    "Mua_nhe": 100 / 3,
    "Mua_vua_lon": 125 / 3,
    "Tuyet": -50.0,
    "Sau_mua": -25 / 3,
}

NAN = float("nan")

# Dap so tinh tay tong so vu tai nan cua tung nhom
SO_VU_MAU = {
    "Kho_rao": 576,
    "Mua_nhe": 768,
    "Mua_vua_lon": 816,
    "Tuyet": 288,
    "Sau_mua": 528,
}

# Dap so tinh tay so nguoi bi thuong trung binh moi vu
BI_THUONG_MAU = {
    "Kho_rao": 288 / 576,
    "Mua_nhe": 288 / 768,
    "Mua_vua_lon": 624 / 816,
    "Tuyet": 288 / 288,
    "Sau_mua": 336 / 528,
}

# Dap so tinh tay so nguoi tu vong tren 1000 vu
TU_VONG_MAU = {
    "Kho_rao": 0,
    "Mua_nhe": 4 * 1000 / 768,
    "Mua_vua_lon": 8 * 1000 / 816,
    "Tuyet": 8 * 1000 / 288,
    "Sau_mua": 0,
}


# -----------------------------------------------------------------------------
# Ham ho tro kiem thu
# -----------------------------------------------------------------------------


def doc_du_lieu_mau() -> pd.DataFrame:
    """Doc du lieu mau dung cho kiem thu, moi lan goi la mot DataFrame moi."""
    return pd.read_csv(TEP_MAU)


def giu_so_gio(
    df: pd.DataFrame,
    nhom: str,
    loai_ngay: str | None = None,
    khung_gio: str | None = None,
    quan: str | None = None,
) -> pd.DataFrame:
    """Tao du lieu mau co mot hoac nhieu o khong du gio quan sat.

    Cac tham so quan, loai_ngay va khung_gio dung de gioi han
    pham vi chon o. None nghia la chon tat ca.

    Moi o duoc chon chi giu lai so quan-gio it hon nguong
    toi thieu trong cau hinh mot gio.

    Tra ve:
        DataFrame sau khi loai bo cac dong du thua.
    """
    cau_hinh = CauHinh.tu_tep_yaml()["phan_tich"]
    # Giu so gio it hon nguong toi thieu mot gio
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
    assert chon.any()
    cac_o = df[chon].groupby(["quan", "nam", "mua", "loai_ngay", "khung_gio"])
    for _, o in cac_o:
        df = df.drop(o.index[so_gio_giu:])
    return df


def ve_hinh(lop_bieu_do: type, df: pd.DataFrame):
    """Ve mot bieu do va tra ve truc chinh de kiem tra so lieu."""
    cau_hinh = CauHinh.tu_tep_yaml()
    tong_hop = TongHopThoiTiet(df, cau_hinh["phan_tich"])
    hinh = lop_bieu_do(tong_hop, cau_hinh["bieu_do"]).ve()
    return hinh.axes[0]


def do_rong_cot(truc) -> list[float]:
    """Lay do rong cua cac cot ngang."""
    return [float(cot.get_width()) for cot in truc.patches]


def toa_do_diem(truc) -> list[float]:
    """Lay toa do X cua tung diem, diem thieu la NaN."""
    ket_qua = []
    for diem in truc.collections:
        # Moi nhom thoi tiet duoc bieu dien bang 1 diem
        toa_do = diem.get_offsets().filled(NAN)
        x = toa_do[0, 0]
        ket_qua.append(float(x))
    return ket_qua


def du_lieu_nhiet(truc) -> list[list[float]]:
    """Lay ma tran gia tri cua heatmap, giu cac o NaN."""
    return truc.images[0].get_array().filled(NAN).tolist()


def chu_tren_hinh(truc) -> list[str]:
    """Lay noi dung chu trong vung ve, khong bao gom nhan truc va chu giai."""
    return [chu.get_text() for chu in truc.texts]


def chu_chu_giai(truc) -> list[str]:
    """Lay cac muc chu giai, tra ve danh sach rong neu khong co."""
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
    """Kiem tra ve_bieu_do voi du lieu mau hop le.

    Ham phai tao thu muc ra, ghi du tep png dung ten, dung thu tu
    va giu nguyen du lieu dau vao.
    """
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    df = doc_du_lieu_mau()
    truoc = df.copy()

    # Kiem tra viec tao thu muc
    thu_muc_ra = tmp_path / "hinh"
    cac_tep = ve_bieu_do(df, thu_muc_ra)
    cac_ma = [
        "chenh_lech_thoi_tiet",
        "chenh_lech_theo_thoi_gian",
        "so_gio_quan_sat",
        "bi_thuong_moi_vu",
        "tu_vong_tren_1000_vu",
    ]

    assert isinstance(cac_tep, list)
    assert len(cac_tep) == 5

    # Kiem tra tung tep hinh va thu tu tra ve
    for tep in cac_tep:
        assert isinstance(tep, Path)
        assert tep.parent == thu_muc_ra
        assert tep.suffix == ".png"
        assert tep.is_file()
        assert tep.stat().st_size > 0

    ten_mong_doi = [bd["ten_tep"][ma] for ma in cac_ma]
    assert [tep.name for tep in cac_tep] == ten_mong_doi

    # Kiem tra thu muc khong chua tep du thua
    assert len(list(thu_muc_ra.iterdir())) == 5

    # Kiem tra DPI trong cau hinh
    assert int(bd["dpi"]) >= 150

    # Dam bao ham khong lam thay doi DataFrame ban dau
    pd.testing.assert_frame_equal(df, truoc)


# --------------------------------------------------------------------------------------
# Ca thuong cua tung bieu do va cach trinh bay
# --------------------------------------------------------------------------------------


def test_bieu_do_cot_ngang_du_lieu_mau() -> None:
    """Kiem tra do rong cot va nhan phan tram."""
    df = doc_du_lieu_mau()
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    dap_so = theo_thu_tu_nhom(CHENH_MAU)

    # do rong am la giam, do rong duong la tang so voi gio kho
    assert do_rong_cot(truc) == pytest.approx(dap_so)

    # Kiem tra nhan
    nhan = chu_tren_hinh(truc)
    assert "n/a" not in nhan
    for gia_tri in ["+33,33%", "+41,67%", "-50,00%", "-8,33%"]:
        assert gia_tri in nhan


def test_bieu_do_nhiet_du_lieu_mau() -> None:
    """Kiem tra ma tran chenh lech va so quan-gio cua bieu do nhiet."""
    df = doc_du_lieu_mau()
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    ma_tran = du_lieu_nhiet(truc)
    dap_so = theo_thu_tu_nhom(CHENH_MAU)

    # Bon nhom thoi tiet va bon dac diem thoi gian
    assert len(ma_tran) == 4
    for i in range(4):
        assert len(ma_tran[i]) == 4
        # Du lieu mau can bang -> bon cot tren cung hang co cung gia tri chenh lech
        assert ma_tran[i] == pytest.approx([dap_so[i]] * 4)

    nhan = chu_tren_hinh(truc)
    assert "n/a" not in nhan
    assert nhan.count("n = 96") == 16
    for gia_tri in ["+33,33%", "+41,67%", "-50,00%", "-8,33%"]:
        assert gia_tri in nhan


def test_bieu_do_phan_biet_khung_gio() -> None:
    """Kiem tra khi thay doi so vu tuyet ban ngay.

    Chenh lech ban ngay ve 0%, buoi toi van la -50%.
    Hai cot loai ngay deu thay doi thanh -25% tren du lieu mau.
    """
    df = doc_du_lieu_mau()
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    vi_tri = bd["thu_tu_nhom"].index("Tuyet")

    chon = (df["nhom_thoi_tiet"] == "Tuyet_Bang") & (df["khung_gio"] == "ban_ngay")

    # Dat so vu tuyet ban ngay bang muc gio kho cua tung quan
    df.loc[chon & (df["quan"] == "MANHATTAN"), "so_vu"] = 2
    df.loc[chon & (df["quan"] == "BROOKLYN"), "so_vu"] = 4

    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    hang = du_lieu_nhiet(truc)[vi_tri]
    thu_tu = bd["thu_tu_gia_tri"]
    cac_cot = thu_tu["khung_gio"] + thu_tu["loai_ngay"]

    # Kiem tra hai khung gio
    assert hang[cac_cot.index("ban_ngay")] == pytest.approx(0)
    assert hang[cac_cot.index("chieu_toi_dem")] == pytest.approx(-50)

    # Hai khung gio co cung so vu ky vong trong mau
    assert hang[cac_cot.index("ngay_thuong")] == pytest.approx(-25)
    assert hang[cac_cot.index("cuoi_tuan")] == pytest.approx(-25)


def test_bieu_do_vanh_khuyen_du_lieu_mau() -> None:
    """Kiem tra tong so quan-gio va ty trong cua tung nhom."""
    df = doc_du_lieu_mau()
    truc = ve_hinh(BieuDoSoGioQuanSat, df)

    # Bon nhom, moi nhom co 192 quan-gio
    assert "768" in chu_tren_hinh(truc)
    assert len(truc.patches) == 4

    # Moi nhom chiem 25% vong tron, tuong ung 90 do
    for mieng in truc.patches:
        goc = mieng.theta2 - mieng.theta1
        assert goc == pytest.approx(90)

    cac_nhan = chu_chu_giai(truc)
    assert len(cac_nhan) == 4
    for nhan in cac_nhan:
        assert "192 (25,00%)" in nhan
    assert chu_tren_hinh(truc).count("25,00%") == 4


def test_bieu_do_thuong_vong():
    """Kiem tra so lieu cua 2 bieu do thuong vong.

    Ca hai hinh co them nhom gio kho.
    Nhan n bieu dien tong so vu tai nan cua tung nhom."""
    df = doc_du_lieu_mau()
    cau_hinh = CauHinh.tu_tep_yaml()
    bd = cau_hinh["bieu_do"]

    # Hai bieu do thuong vong co them nhom gio kho
    cac_nhom = [cau_hinh["phan_tich"]["nhom_goc"]] + bd["thu_tu_nhom"]

    truc_bi_thuong = ve_hinh(BieuDoBiThuongMoiVu, df)
    truc_tu_vong = ve_hinh(BieuDoTuVongTren1000Vu, df)
    bi_thuong = toa_do_diem(truc_bi_thuong)
    tu_vong = toa_do_diem(truc_tu_vong)

    # Cung 1 nhom phai co cung so vu tren 2 hinh
    nhan_mong_doi = []
    don_vi = bd["nhan_truc"]["don_vi_so_vu"]
    for i, nhom in enumerate(cac_nhom):
        assert bi_thuong[i] == pytest.approx(BI_THUONG_MAU[nhom])
        assert tu_vong[i] == pytest.approx(TU_VONG_MAU[nhom])
        ten = bd["nhan"][nhom]
        n = SO_VU_MAU[nhom]
        nhan_mong_doi.append(f"{ten}\n(n = {n} {don_vi})")

    for truc in (truc_bi_thuong, truc_tu_vong):
        assert [nhan.get_text() for nhan in truc.get_yticklabels()] == nhan_mong_doi
        assert "n/a" not in chu_tren_hinh(truc)
    assert "0,00" in chu_tren_hinh(truc_tu_vong)
    assert "0,50" in chu_tren_hinh(truc_bi_thuong)


def test_bieu_do_trinh_bay():
    """Kiem tra tieu de, nhan truc, don vi va chu giai."""
    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    nhan_truc = bd["nhan_truc"]
    df = doc_du_lieu_mau()

    cac_bieu_do = [
        (BieuDoChenhLechThoiTiet, "chenh_phan_tram"),
        (BieuDoChenhLechTheoThoiGian, "dac_diem_thoi_gian"),
        (BieuDoBiThuongMoiVu, "so_nguoi_bi_thuong_moi_vu"),
        (BieuDoTuVongTren1000Vu, "so_nguoi_tu_vong_tren_1000_vu"),
    ]

    # Ca thuong: kiem tra tieu de va nhan truc
    for lop, khoa_x in cac_bieu_do:
        truc = ve_hinh(lop, df)

        assert truc.get_title() == bd["tieu_de"][lop.ma]
        assert truc.get_xlabel() == nhan_truc[khoa_x]
        assert truc.get_ylabel() == nhan_truc["nhom_thoi_tiet"]

        # Bieu do nhiet co thanh mau rieng
        if lop is BieuDoChenhLechTheoThoiGian:
            thanh_mau = truc.figure.axes[1]
            assert thanh_mau.get_xlabel() == nhan_truc["chenh_phan_tram"]

        elif lop is BieuDoChenhLechThoiTiet:
            assert nhan_truc["moc_gio_kho"] in chu_chu_giai(truc)

        else:
            assert nhan_truc["muc_gio_kho"] in chu_chu_giai(truc)

    # Bieu do vanh khuyen khong co truc X, Y
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert truc.get_title() == bd["tieu_de"]["so_gio_quan_sat"]
    assert truc.get_legend() is not None
    assert nhan_truc["don_vi_quan_sat"] in chu_tren_hinh(truc)


# -----------------------------------------------------------------------------
# Ca bien hop le
# -----------------------------------------------------------------------------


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
    assert do_rong_cot(truc) == pytest.approx(
        theo_thu_tu_nhom({**CHENH_MAU, "Mua_vua_lon": 0.0})
    )
    assert "+0,00%" in chu_tren_hinh(truc)
    assert "n/a" not in chu_tren_hinh(truc)


def test_bieu_do_nhom_thieu_du_lieu():
    """Kiem tra khi nhom Tuyet khong con o du dieu kien."""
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
    assert truc.get_yticklabels()[vi_tri].get_text() == (
        f"{ten_tuyet}\n(n = 0 {don_vi})"
    )
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)

    # Hinh 2: Co 4 o n/a tren hang Tuyet
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    assert all(pd.isna(v) for v in du_lieu_nhiet(truc)[vi_tri])
    assert chu_tren_hinh(truc).count("n/a") == 4
    assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)
    assert chu_tren_hinh(truc).count("n = 0") == 4

    # Hinh 3: Tuyet co 0 quan-gio, ty trong 0%
    truc = ve_hinh(BieuDoSoGioQuanSat, df)
    assert f"{ten_tuyet}: 0 (0,00%)" in chu_chu_giai(truc)
    # Khi nhom Tuyet bi loai, moi nhom con lai co 192 quan-gio
    # Tong so quan-gio du dieu kien la 3 * 192 = 576
    assert "576" in chu_tren_hinh(truc)
    assert f"n/a - {ghi_chu}" not in chu_chu_giai(truc)


@pytest.mark.parametrize(
    "quan, chenh_cuoi_tuan, so_nhan_na",
    [("MANHATTAN", 25.0, 0), (None, NAN, 1)],
    ids=["thieu-o-manhattan", "thieu-o-ca-hai-quan"],
)
def test_bieu_do_mua_nhe_cuoi_tuan_thieu_gio(quan, chenh_cuoi_tuan, so_nhan_na):
    """Kiem tra o Mua_nhe cuoi tuan khi thieu gio quan sat.

    Neu chi Manhattan thieu gio, Brooklyn van du dieu kien.
    Neu ca 2 quan deu thieu gio, o cuoi tuan hien thi n/a.
    Cot ngay thuong van giu nguyen dap so ban dau.
    """
    df = giu_so_gio(doc_du_lieu_mau(), "Mua_nhe", loai_ngay="cuoi_tuan", quan=quan)
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    ma_tran = du_lieu_nhiet(truc)
    bd = CauHinh.tu_tep_yaml()["bieu_do"]

    vi_tri = bd["thu_tu_nhom"].index("Mua_nhe")
    thu_tu = bd["thu_tu_gia_tri"]
    cac_cot = thu_tu["khung_gio"] + thu_tu["loai_ngay"]
    hang = ma_tran[vi_tri]

    ngay_thuong = cac_cot.index("ngay_thuong")
    cuoi_tuan = cac_cot.index("cuoi_tuan")

    assert hang[ngay_thuong] == pytest.approx(CHENH_MAU["Mua_nhe"])
    assert hang[cuoi_tuan] == pytest.approx(
        chenh_cuoi_tuan,
        nan_ok=True,
    )
    assert chu_tren_hinh(truc).count("n/a") == so_nhan_na


def test_bieu_do_khong_o_hop_le():
    """Kiem tra khi khong co o nao du dieu kien so sanh.

    Bang dau vao van co du lieu nhung tat ca cac o deu khong du
    so gio kho toi thieu.

    Ba bieu do van phai duoc tao.
    """
    df = giu_so_gio(doc_du_lieu_mau(), "Kho_rao")
    nhan_truc = CauHinh.tu_tep_yaml()["bieu_do"]["nhan_truc"]
    ghi_chu = nhan_truc["khong_du_dieu_kien"]

    # Hinh 1: Tat ca cac nhom deu n/a
    truc = ve_hinh(BieuDoChenhLechThoiTiet, df)
    assert all(pd.isna(v) for v in do_rong_cot(truc))
    assert chu_tren_hinh(truc).count("n/a") == 4

    # Hinh 2: Toan bo ma tran deu n/a
    truc = ve_hinh(BieuDoChenhLechTheoThoiGian, df)
    assert chu_tren_hinh(truc).count("n/a") == 16
    assert chu_tren_hinh(truc).count("n = 0") == 16

    ma_tran = du_lieu_nhiet(truc)
    assert len(ma_tran) == 4
    for hang in ma_tran:
        assert len(hang) == 4
        for gia_tri in hang:
            assert pd.isna(gia_tri)

    # Khi tat ca gia tri deu NaN, thang mau mac dinh la [-1, 1]
    assert truc.images[0].get_clim() == (-1, 1)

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
        doc_du_lieu_mau(),
        "Mua_nhe",
        loai_ngay="cuoi_tuan",
        khung_gio="ban_ngay",
        quan="MANHATTAN",
    )

    truc_chenh = ve_hinh(BieuDoChenhLechThoiTiet, df)
    truc_so_gio = ve_hinh(BieuDoSoGioQuanSat, df)

    bd = CauHinh.tu_tep_yaml()["bieu_do"]
    thu_tu = bd["thu_tu_nhom"]
    nhan_nhom = bd["nhan"]
    don_vi = bd["nhan_truc"]["don_vi_quan_sat"]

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


def test_bieu_do_thuong_vong_thieu_du_lieu():
    """Kiem tra khi thieu du lieu thuong vong hoac nhom co 0 vu.

    Mua_nhe thieu so nguoi bi thuong tai mot gio co tai nan.
    Tuyet co tong so vu bang 0.

    Chi tieu khong tinh duoc phai hien thi n/a.
    Gia tri 0 tu vong hop le van phai hien thi 0.
    """
    df = doc_du_lieu_mau()

    # Chon mot gio mua nhe co tai nan
    co_vu = (df["nhom_thoi_tiet"] == "Mua_nhe") & (df["so_vu"] > 0)
    assert co_vu.any()
    vi_tri = df[co_vu].index[0]
    df.loc[vi_tri, "so_nguoi_bi_thuong"] = NAN

    # Nhom Tuyet khong co vu tai nan
    tuyet = df["nhom_thoi_tiet"] == "Tuyet_Bang"
    df.loc[tuyet, ["so_vu", "so_nguoi_bi_thuong", "so_nguoi_tu_vong"]] = 0

    cau_hinh = CauHinh.tu_tep_yaml()

    truc_bi_thuong = ve_hinh(BieuDoBiThuongMoiVu, df)
    truc_tu_vong = ve_hinh(BieuDoTuVongTren1000Vu, df)

    assert chu_tren_hinh(truc_bi_thuong).count("n/a") == 2
    assert chu_tren_hinh(truc_tu_vong).count("n/a") == 1
    assert "0,00" in chu_tren_hinh(truc_tu_vong)

    ghi_chu = cau_hinh["bieu_do"]["nhan_truc"]["khong_du_thuong_vong"]
    for truc in (truc_bi_thuong, truc_tu_vong):
        assert f"n/a - {ghi_chu}" in chu_chu_giai(truc)


@pytest.mark.parametrize(
    "cot, lop_thieu, lop_con_lai",
    [
        ("so_nguoi_bi_thuong", BieuDoBiThuongMoiVu, BieuDoTuVongTren1000Vu),
        ("so_nguoi_tu_vong", BieuDoTuVongTren1000Vu, BieuDoBiThuongMoiVu),
    ],
)
def test_bieu_do_cot_thuong_vong_toan_thieu(tmp_path, cot, lop_thieu, lop_con_lai):
    """Kiem tra khi mot cot thuong vong ton tai nhung toan NaN."""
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


# -----------------------------------------------------------------------------
# Ca loi
# -----------------------------------------------------------------------------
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
    thu_muc_ra = tmp_path / "hinh"

    with pytest.raises(CotToanThieuError):
        ve_bieu_do(df, thu_muc_ra)

    assert not thu_muc_ra.exists()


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


# -----------------------------------------------------------------------------
# Tra cuu hinh va dinh dang so
# -----------------------------------------------------------------------------


def test_bo_hinh_tra_cuu_va_sao_chep() -> None:
    """Kiem tra tra cuu hinh va bao ve danh sach noi bo."""
    dau = Path("h1.png")
    cuoi = Path("h2.png")
    bo_hinh = BoHinhDaVe([dau])
    bo_hinh.them(cuoi)

    # Ca thuong: kiem tra __len__ va __getitem__
    assert len(bo_hinh) == 2
    assert bo_hinh[0] == dau
    assert bo_hinh["h1.png"] == dau
    assert bo_hinh["h1"] == dau

    # Ca bien: chi so am tra ve hinh cuoi cung
    assert bo_hinh[-1] == cuoi

    # Kiem tra __repr__
    assert "h1.png" in repr(bo_hinh)
    assert "h2.png" in repr(bo_hinh)

    # Sua ban sao khong duoc lam thay doi danh sach noi bo
    ban_sao = bo_hinh.danh_sach
    ban_sao.clear()
    assert len(bo_hinh) == 2
    assert bo_hinh.danh_sach == [dau, cuoi]


def test_bo_hinh_tra_cuu_khong_hop_le() -> None:
    """Kiem tra ngoai le khi tra cuu hinh khong ton tai."""
    bo_hinh = BoHinhDaVe([Path("h1.png")])

    # Ca loi: ten tep khong ton tai.
    with pytest.raises(LoiDuAnError):
        _ = bo_hinh["khong_co_hinh_nay"]

    # Ca loi: danh sach chi co mot phan tu o vi tri 0.
    with pytest.raises(IndexError):
        _ = bo_hinh[1]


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
