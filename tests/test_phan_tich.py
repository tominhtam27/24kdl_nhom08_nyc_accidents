"""Kiem thu phan_tich.py tren du lieu quan-gio mau tinh tay.

Gia dinh: dung cau_hinh.yaml (nguong 12 quan-gio rieng tung quan trong tung o;
gop Mua_vua + Mua_lon -> Mua_vua_lon, Tuyet_Bang -> Tuyet; Sau_mua la nhom bao cao rieng).

Bang mau tests/du_lieu_mau/du_lieu_phan_tich_tinh_tay.csv:
960 dong, moi dong la mot (quan, gio_utc); hai quan MANHATTAN va BROOKLYN dung chung dong gio;
nam 2021, mua dong, 4 o (loai_ngay x khung_gio); moi quan moi o co 120 gio: Kho_rao 24, Mua_nhe 24,
Mua_vua 12, Mua_lon 12, Tuyet_Bang 24, Sau_mua 24. So vu moi quan moi o (4 o giong nhau):

    nhom          MANHATTAN   ky vong   BROOKLYN   ky vong
    Kho_rao           48        -          96        -
    Mua_nhe           72        48        120        96
    Mua_vua_lon       36        48        168        96
    Tuyet             24        48         48        96
    Sau_mua           60        48         72        96

Chenh lech tung quan: Mua_nhe +50% / +25%; Mua_vua_lon -25% / +75%; Tuyet -50% / -50%;
Sau_mua +25% / -25%.
S: tong so vu thuc te.
E: tong so vu ky vong theo nen kho cung o.
Chenh lech chung (%) = (tong S / tong E - 1) * 100.
Dap so:
    Mua_nhe:     (192 / 144 - 1) * 100 = +33.33%
    Mua_vua_lon: (204 / 144 - 1) * 100 = +41.67%
    Tuyet:       (72 / 144 - 1) * 100 = -50.00%
    Sau_mua:     (132 / 144 - 1) * 100 = -8.33%
Moi nhom co 24 quan-gio x 2 quan x 4 o = 192 quan-gio du dieu kien. Tong vu cua bang: 2976.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from nyc_tai_nan.cau_hinh import CauHinh
from nyc_tai_nan.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiDuAnError,
    ThieuCotError,
)
from nyc_tai_nan.phan_tich import (
    KetQuaPhanTich,
    TongHopThoiTiet,
    tong_hop,
    tra_loi_cau_hoi,
)

TEP_MAU = Path(__file__).parent / "du_lieu_mau" / "du_lieu_phan_tich_tinh_tay.csv"
GIO_DIA_PHUONG = "America/New_York"
CAC_NHOM = ["Mua_nhe", "Mua_vua_lon", "Tuyet", "Sau_mua"]
CHENH_CHUNG = {
    "Mua_nhe": 100 / 3,
    "Mua_vua_lon": 125 / 3,
    "Tuyet": -50.0,
    "Sau_mua": -25 / 3,
}
CHENH_MANHATTAN = {
    "Mua_nhe": 50.0,
    "Mua_vua_lon": -25.0,
    "Tuyet": -50.0,
    "Sau_mua": 25.0,
}
CHENH_BROOKLYN = {
    "Mua_nhe": 25.0,
    "Mua_vua_lon": 75.0,
    "Tuyet": -50.0,
    "Sau_mua": -25.0,
}
NGUONG_GIO = 12


def doc_du_lieu_mau() -> pd.DataFrame:
    """Doc du lieu mau dung cho kiem thu; moi lan goi la mot DataFrame moi."""
    return pd.read_csv(TEP_MAU)


def ket_qua_mau() -> dict[str, object]:
    """Tu dien ket qua mau (3 khoa: chuoi, so thuc, so nguyen); moi lan goi la mot ban moi."""
    return {"nhom_cao_nhat": "Tuyet", "chenh_mua_nhe": 6.3, "so_gio_mua_nhe": 1234}


def tong_hop_thoi_tiet(df: pd.DataFrame) -> TongHopThoiTiet:
    """Tao doi tuong TongHopThoiTiet tu bang du lieu kiem thu.
    Su dung cac tham so phan tich trong cau_hinh.yaml."""
    return TongHopThoiTiet(df, CauHinh.tu_tep_yaml()["phan_tich"])


def o_cua(
    df: pd.DataFrame, quan: str | None, nhom: str, loai_ngay: str, khung_gio: str
) -> pd.Series:
    """Tao mat na du lieu theo nhom thoi tiet, loai ngay va khung gio.
    Neu quan la None, khong gioi han theo quan. Su dung cho bang mau chi co mot nam va mot mua.

    Tra ve:
        Cac gia tri True/False ung voi tung dong.
    """
    mat_na = (
        (df["nhom_thoi_tiet"] == nhom)
        & (df["loai_ngay"] == loai_ngay)
        & (df["khung_gio"] == khung_gio)
    )
    return mat_na if quan is None else mat_na & (df["quan"] == quan)


def bo_gio(
    df: pd.DataFrame,
    quan: str | None,
    nhom: str,
    loai_ngay: str,
    khung_gio: str,
    so_gio: int = 1,
) -> pd.DataFrame:
    """Bo toi da so_gio dong dau cua mot nhom trong mot (quan, o).

    Neu quan la None thi thuc hien cho tat ca cac quan trong bang.
    Tra ve DataFrame sau khi bo cac dong da chon.
    """
    for ten_quan in [quan] if quan else sorted(df["quan"].unique()):
        mat_na = o_cua(df, ten_quan, nhom, loai_ngay, khung_gio)
        df = df.drop(df[mat_na].index[:so_gio])
    return df


def chenh_cua(bang: pd.DataFrame, nhom: str, **khoa: str) -> float:
    """Lay phan tram chenh lech cua mot nhom thoi tiet.

    Tham so:
        bang: bang ket qua phan tich.
        nhom: ten nhom thoi tiet can lay.
        **khoa: cac dieu kien loc bo sung theo cot va gia tri.

    Tra ve:
        Phan tram chenh lech cua dong thoa cac dieu kien.
        Ket qua loc phai co dung mot dong.
    """
    dong = bang[bang["nhom"] == nhom]
    for cot, gia_tri in khoa.items():
        dong = dong[dong[cot] == gia_tri]
    assert len(dong) == 1, f"phai co dung 1 dong cho {nhom} {khoa}"
    return float(dong["chenh_phan_tram"].iloc[0])


def so_gio_theo_nhom(df: pd.DataFrame) -> dict[str, int]:
    """So quan-gio du dieu kien cua tung nhom bao cao, dang tu dien."""
    bang = tong_hop_thoi_tiet(df).dem_so_gio_du_dieu_kien()
    return bang.set_index("nhom")["so_gio_quan_sat"].to_dict()


def gio_trong_o(
    bat_dau: str, so_gio: int, loai_ngay: str, khung_gio: str
) -> pd.DatetimeIndex:
    """Chon cac gio phu hop voi loai ngay va khung gio.
    Tao day gio trong 90 ngay ke tu thoi diem bat_dau theo mui gio New York,
    sau do loc theo dieu kien.

    Tra ve:
        DatetimeIndex theo UTC, toi da so_gio phan tu.
    """
    gio = pd.date_range(bat_dau, periods=24 * 90, freq="h", tz=GIO_DIA_PHUONG)
    cuoi_tuan = gio.day_of_week >= 5
    ban_ngay = (gio.hour >= 8) & (gio.hour <= 16)
    chon = (cuoi_tuan == (loai_ngay == "cuoi_tuan")) & (
        ban_ngay == (khung_gio == "ban_ngay")
    )
    return gio[chon][:so_gio].tz_convert("UTC")


def them_gio(
    quan: str,
    nhom: str,
    so_vu: int | list[int],
    so_gio: int,
    loai_ngay: str = "ngay_thuong",
    khung_gio: str = "ban_ngay",
    bat_dau: str = "2021-02-22",
    nam: int = 2021,
    mua: str = "dong",
) -> pd.DataFrame:
    """Tao them cac dong quan-gio gia lap de kiem thu.
    Moi dong co quan, nhom thoi tiet, so vu va cac cot kiem soat.
    Thoi gian duoc tao theo loai ngay va khung gio da cho.

    Tham so nam, mua va bat_dau phai duoc chon phu hop, bao dam cac khoa quan-gio moi
    khong trung bang mau.

    Tra ve:
        DataFrame chua cac quan-gio moi.
    """
    gio_utc = gio_trong_o(bat_dau, so_gio, loai_ngay, khung_gio)

    return pd.DataFrame(
        {
            "quan": quan,
            "gio_utc": gio_utc.astype(str),
            "gio_local": gio_utc.tz_convert(GIO_DIA_PHUONG)
            .tz_localize(None)
            .astype(str),
            "so_vu": so_vu,
            "nhom_thoi_tiet": nhom,
            "nam": nam,
            "mua": mua,
            "loai_ngay": loai_ngay,
            "khung_gio": khung_gio,
            "so_nguoi_bi_thuong": 0,
            "so_nguoi_tu_vong": 0,
        }
    )


# --------------------------------------------------------------------------------------
# KetQuaPhanTich
# --------------------------------------------------------------------------------------
def test_ket_qua_len_repr_va_noi_dung():
    """Kiem tra so khoa, noi dung va chuoi bieu dien cua ket qua."""
    ket_qua = KetQuaPhanTich(ket_qua_mau())
    assert len(ket_qua) == 3
    assert ket_qua.thanh_tu_dien() == ket_qua_mau()
    chuoi = repr(ket_qua)
    assert "so_khoa=3" in chuoi
    assert "chenh_mua_nhe" in chuoi


def test_ket_qua_doc_lap_du_lieu():
    """Sua tu dien dau vao hoac ban sao khong lam doi ket qua."""
    dau_vao = ket_qua_mau()
    ket_qua = KetQuaPhanTich(dau_vao)
    dau_vao["chenh_mua_nhe"] = -1  # sua tu dien dau vao
    assert ket_qua.thanh_tu_dien() == ket_qua_mau()
    ban_sao = ket_qua.thanh_tu_dien()
    ban_sao["khoa_moi"] = 0  # sua ban sao ket qua
    assert ket_qua.thanh_tu_dien() == ket_qua_mau()


# --------------------------------------------------------------------------------------
# tong_hop
# --------------------------------------------------------------------------------------


# Ca thuong
def test_tong_hop_theo_quan_va_nhom():
    """Kiem tra tong so vu, muc nen kho va ti le thuong vong rieng cua tung quan."""
    df = doc_du_lieu_mau()
    bang = tong_hop(df, ["quan", "nhom"]).set_index(["quan", "nhom"])

    manhattan = bang.loc[("MANHATTAN", "Mua_nhe")]
    brooklyn = bang.loc[("BROOKLYN", "Mua_nhe")]

    assert manhattan["tong_so_vu"] == 288
    assert brooklyn["tong_so_vu"] == 480
    assert manhattan["so_nguoi_bi_thuong_moi_vu"] == pytest.approx(96 / 288)
    assert brooklyn["so_nguoi_bi_thuong_moi_vu"] == pytest.approx(192 / 480)
    assert manhattan["so_nguoi_tu_vong_tren_1000_vu"] == 0
    assert brooklyn["so_nguoi_tu_vong_tren_1000_vu"] == pytest.approx(4000 / 480)

    assert bang.loc[("MANHATTAN", "Kho_rao"), "so_vu_moi_gio"] == pytest.approx(2)
    assert bang.loc[("BROOKLYN", "Kho_rao"), "so_vu_moi_gio"] == pytest.approx(4)

    assert bang["tong_so_vu"].sum() == df["so_vu"].sum()
    assert tong_hop(df, ["quan"])["tong_so_vu"].sum() == df["so_vu"].sum()


def test_tong_hop_theo_nhom_thoi_tiet():
    """Doi chieu so vu, so quan-gio va thuong vong cua nam nhom voi dap so tinh tay."""
    df = doc_du_lieu_mau()
    bang = tong_hop(df, ["nhom"]).set_index("nhom")

    # Moi bo gom tong so vu, so nguoi bi thuong va so nguoi tu vong.
    dap_so = {
        "Kho_rao": (576, 288, 0),
        "Mua_nhe": (768, 288, 4),
        "Mua_vua_lon": (816, 624, 8),
        "Tuyet": (288, 288, 8),
        "Sau_mua": (528, 336, 0),
    }

    assert bang.index.is_unique
    assert set(bang.index) == set(dap_so)
    assert bang["tong_so_vu"].sum() == df["so_vu"].sum() == 2976

    for nhom, (so_vu, bi_thuong, tu_vong) in dap_so.items():
        dong = bang.loc[nhom]

        assert dong["tong_so_vu"] == so_vu
        assert dong["so_gio_quan_sat"] == 192
        assert dong["so_vu_moi_gio"] == pytest.approx(so_vu / 192)

        assert dong["tong_so_nguoi_bi_thuong"] == bi_thuong
        assert dong["tong_so_nguoi_tu_vong"] == tu_vong
        assert dong["so_nguoi_bi_thuong_moi_vu"] == pytest.approx(bi_thuong / so_vu)
        assert dong["so_nguoi_tu_vong_tren_1000_vu"] == pytest.approx(
            1000 * tu_vong / so_vu
        )


def test_tong_hop_khong_phan_nhom():
    """theo rong -> mot dong tong hop toan bang."""
    bang = tong_hop(doc_du_lieu_mau(), [])
    assert len(bang) == 1
    assert bang["tong_so_vu"].iloc[0] == 2976


def test_tong_hop_hai_quan_cung_gio_utc_hop_le():
    """Hai quan cung mot gio_utc la hop le: moi gio_utc o bang mau xuat hien o ca hai quan."""
    df = doc_du_lieu_mau()
    assert df.groupby("gio_utc")["quan"].nunique().eq(2).all()

    ket_qua = tong_hop(df, ["quan"])

    assert sorted(ket_qua["quan"]) == ["BROOKLYN", "MANHATTAN"]
    them = df.iloc[:1].assign(quan="QUEENS")
    assert len(tong_hop(pd.concat([df, them], ignore_index=True), ["quan"])) == 3


# Ca bien ve thuong vong
def test_tong_hop_thieu_thuong_vong():
    """Kiem tra chi tieu thuong vong khi thieu du lieu hoac co mau so 0.

    Thieu mot loai thuong vong chi lam chi tieu tuong ung la NaN,
    khong anh huong den chi tieu con lai va so lieu tai nan.
    """
    df = doc_du_lieu_mau()

    # Mua nhe thieu du lieu bi thuong.
    vi_tri_mua_nhe = df[df["nhom_thoi_tiet"] == "Mua_nhe"].index[0]
    df.loc[vi_tri_mua_nhe, "so_nguoi_bi_thuong"] = float("nan")

    # Mua vua thieu du lieu tu vong.
    vi_tri_mua_vua = df[df["nhom_thoi_tiet"] == "Mua_vua"].index[0]
    df.loc[vi_tri_mua_vua, "so_nguoi_tu_vong"] = float("nan")

    # Tuyet khong co tai nan va thuong vong.
    tuyet = df["nhom_thoi_tiet"] == "Tuyet_Bang"
    df.loc[tuyet, ["so_vu", "so_nguoi_bi_thuong", "so_nguoi_tu_vong"]] = 0

    bang = tong_hop(df, ["nhom"]).set_index("nhom")

    # Kiem tra nhom mua nhe.
    mua_nhe = bang.loc["Mua_nhe"]
    assert mua_nhe["so_quan_gio_thieu_so_nguoi_bi_thuong"] == 1
    assert pd.isna(mua_nhe["so_nguoi_bi_thuong_moi_vu"])
    assert mua_nhe["so_nguoi_tu_vong_tren_1000_vu"] == pytest.approx(4000 / 768)
    assert mua_nhe["tong_so_vu"] == 768
    assert mua_nhe["so_gio_quan_sat"] == 192

    # Kiem tra nhom mua vua-lon.
    mua_vua_lon = bang.loc["Mua_vua_lon"]
    assert mua_vua_lon["so_quan_gio_thieu_so_nguoi_tu_vong"] == 1
    assert pd.isna(mua_vua_lon["so_nguoi_tu_vong_tren_1000_vu"])
    assert mua_vua_lon["so_nguoi_bi_thuong_moi_vu"] == pytest.approx(624 / 816)

    # Kiem tra nhom tuyet co mau so bang 0.
    assert pd.isna(bang.loc["Tuyet", "so_nguoi_bi_thuong_moi_vu"])
    assert pd.isna(bang.loc["Tuyet", "so_nguoi_tu_vong_tren_1000_vu"])

    # Kiem tra nhom sau mua co tai nan nhung khong co tu vong.
    assert bang.loc["Sau_mua", "so_nguoi_tu_vong_tren_1000_vu"] == 0


def test_tong_hop_gio_0_vu_thieu_thuong_vong():
    """Quan-gio 0 vu khong co nguoi thuong vong: NaN o gio nay phai tinh la 0, khong lam mat nhom.

    Buoc bo sung quan-gio khong co vu co the de thuong vong rong. Tuyet co 48 quan-gio 0 vu.
    """
    df = doc_du_lieu_mau()
    truoc = tong_hop(df, ["nhom"]).set_index("nhom")
    df.loc[df["so_vu"] == 0, ["so_nguoi_bi_thuong", "so_nguoi_tu_vong"]] = float("nan")

    sau = tong_hop(df, ["nhom"]).set_index("nhom")

    assert sau.loc["Tuyet", "so_quan_gio_thieu_so_nguoi_bi_thuong"] == 0
    assert sau.loc["Tuyet", "so_nguoi_bi_thuong_moi_vu"] == pytest.approx(1.0)
    assert sau.loc["Tuyet", "so_nguoi_tu_vong_tren_1000_vu"] == pytest.approx(
        8000 / 288
    )
    pd.testing.assert_frame_equal(sau, truoc, check_dtype=False)


# Ca loi va ngoai le
def test_tong_hop_bang_rong():
    """Ca bien: bang rong -> BangRongError."""
    with pytest.raises(BangRongError):
        tong_hop(doc_du_lieu_mau().iloc[0:0], ["nhom"])


def test_tong_hop_cot_phan_nhom_khong_ton_tai():
    """Ca bien: cot trong `theo` khong co trong df -> ThieuCotError."""
    with pytest.raises(ThieuCotError):
        tong_hop(doc_du_lieu_mau(), ["khong_co_cot"])


def test_tong_hop_thieu_cot_thuong_vong():
    """Ca bien: thieu cot thuong vong -> ThieuCotError."""
    df = doc_du_lieu_mau().drop(columns=["so_nguoi_tu_vong"])

    with pytest.raises(ThieuCotError):
        tong_hop(df, ["nhom"])


def test_tong_hop_cot_so_vu_toan_thieu():
    """Ca bien: cot so_vu toan gia tri thieu -> CotToanThieuError."""
    df = doc_du_lieu_mau()
    df["so_vu"] = float("nan")
    with pytest.raises(CotToanThieuError):
        tong_hop(df, ["nhom"])


@pytest.mark.parametrize("gia_tri", [float("nan"), -1, 1.5, "sai"])
def test_tong_hop_so_vu_khong_hop_le(gia_tri):
    """Kiem tra so vu bi thieu, am, khong nguyen hoac sai kieu."""
    df = doc_du_lieu_mau()
    df["so_vu"] = df["so_vu"].astype(object if isinstance(gia_tri, str) else float)
    df.loc[df.index[0], "so_vu"] = gia_tri
    with pytest.raises(LoiDuAnError):
        tong_hop(df, ["nhom"])


def test_tong_hop_thuong_vong_am():
    """Ca bien: so nguoi bi thuong am la du lieu sai -> LoiDuAnError."""
    df = doc_du_lieu_mau()
    df.loc[df.index[0], "so_nguoi_bi_thuong"] = -1

    with pytest.raises(LoiDuAnError):
        tong_hop(df, ["nhom"])


def test_tong_hop_trung_quan_gio_utc():
    """Ca bien: hai dong trung ca (quan, gio_utc) -> LoiDuAnError."""
    df = pd.concat([doc_du_lieu_mau(), doc_du_lieu_mau().iloc[:1]], ignore_index=True)

    with pytest.raises(LoiDuAnError):
        tong_hop(df, ["nhom"])


@pytest.mark.parametrize("theo", ["nhom", ["nhom", "nhom"]])
def test_tong_hop_tham_so_theo_sai(theo):
    """Tham so theo khong phai list hoac bi trung -> LoiDuAnError."""
    with pytest.raises(LoiDuAnError):
        tong_hop(doc_du_lieu_mau(), theo)


# --------------------------------------------------------------------------------------
# tra_loi_cau_hoi
# --------------------------------------------------------------------------------------


# Ca thuong
def test_tra_loi_cau_hoi_du_lieu_mau():
    """Kiem tra dap so phan tich va kha nang chuyen ket qua sang JSON."""
    ket_qua = tra_loi_cau_hoi(doc_du_lieu_mau())

    assert len(ket_qua) == 40
    for nhom in CAC_NHOM:
        assert ket_qua[f"{nhom}_chenh_phan_tram"] == pytest.approx(CHENH_CHUNG[nhom])
        assert ket_qua[f"{nhom}_so_gio_quan_sat"] == 192
    assert ket_qua["Sau_mua_chieu_toi_dem_chenh_phan_tram"] == pytest.approx(-25 / 3)
    assert ket_qua["Mua_nhe_ban_ngay_cuoi_tuan_chenh_phan_tram"] == pytest.approx(
        100 / 3
    )
    assert ket_qua["Tuyet_cuoi_tuan_chenh_phan_tram"] == pytest.approx(-50.0)
    chuoi_json = json.dumps(ket_qua, ensure_ascii=False, allow_nan=False)
    assert json.loads(chuoi_json) == ket_qua


def test_tra_loi_cau_hoi_dung_khoa_theo_thoi_gian():
    """Doi mot o: khoa theo khung gio, loai ngay phai nhan dung so."""
    df = doc_du_lieu_mau()
    df.loc[o_cua(df, "MANHATTAN", "Mua_nhe", "cuoi_tuan", "ban_ngay"), "so_vu"] = 0
    ket_qua = tra_loi_cau_hoi(df)
    dap_so = {
        "ban_ngay": 25 / 3,
        "chieu_toi_dem": 100 / 3,
        "ngay_thuong": 100 / 3,
        "cuoi_tuan": 25 / 3,
        "ban_ngay_cuoi_tuan": -50 / 3,
        "ban_ngay_ngay_thuong": 100 / 3,
        "chieu_toi_dem_cuoi_tuan": 100 / 3,
        "chieu_toi_dem_ngay_thuong": 100 / 3,
    }
    for duoi, chenh in dap_so.items():
        assert ket_qua[f"Mua_nhe_{duoi}_chenh_phan_tram"] == pytest.approx(chenh)


# Ca bien ve du lieu
def test_tra_loi_cau_hoi_du_khoa_khi_thieu_nhom():
    """Nhom khong co du lieu van phai co du khoa nhu binh thuong."""
    day_du = tra_loi_cau_hoi(doc_du_lieu_mau())
    df = doc_du_lieu_mau()
    df.loc[df["nhom_thoi_tiet"] == "Tuyet_Bang", "nhom_thoi_tiet"] = "KHONG_XAC_DINH"
    ket_qua = tra_loi_cau_hoi(df)
    assert set(ket_qua) == set(day_du)
    assert ket_qua["Tuyet_ban_ngay_chenh_phan_tram"] == "Khong du du lieu"
    assert ket_qua["Tuyet_chenh_phan_tram"] == "Khong du du lieu"
    assert ket_qua["Tuyet_so_gio_quan_sat"] == 0
    assert ket_qua["Mua_nhe_chenh_phan_tram"] == pytest.approx(100 / 3)


def test_tra_loi_cau_hoi_khong_du_du_lieu():
    """Kiem tra ket qua khi khong con o nao du dieu kien.

    Bo 13 gio kho trong moi o cua tung quan -> so gio kho cac o chi con 11.
    Moi nhom bao cao phai co chenh lech la 'Khong du du lieu' va so quan-gio=0.
    Ket qua van chuyen duoc sang JSON.
    """
    df = doc_du_lieu_mau()
    for loai_ngay in ("ngay_thuong", "cuoi_tuan"):
        for khung_gio in ("ban_ngay", "chieu_toi_dem"):
            df = bo_gio(df, None, "Kho_rao", loai_ngay, khung_gio, so_gio=13)

    ket_qua = tra_loi_cau_hoi(df)

    for nhom in CAC_NHOM:
        assert ket_qua[f"{nhom}_chenh_phan_tram"] == "Khong du du lieu"
        assert ket_qua[f"{nhom}_so_gio_quan_sat"] == 0
    json.dumps(ket_qua, allow_nan=False)


# Ca loi va ngoai le
def test_tra_loi_cau_hoi_bang_rong():
    """Ca bien: bang rong -> BangRongError."""
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(doc_du_lieu_mau().iloc[0:0])


def test_tra_loi_cau_hoi_thieu_cot_quan():
    """Thieu cot quan bat buoc -> ThieuCotError."""
    df = doc_du_lieu_mau().drop(columns=["quan"])

    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(df)


# --------------------------------------------------------------------------------------
# Cac phuong thuc cua TongHopThoiTiet
# --------------------------------------------------------------------------------------


# Tinh chenh lech so voi gio kho
def test_tinh_chenh_lech_so_voi_gio_kho_gop_theo_ky_vong():
    """Kiem tra cach gop chenh lech cua nhieu o.
    Chenh lech chung = (tong S / tong E - 1) * 100, khong phai trung binh cong phan tram chenh lech.

    Mua_nhe: Manhattan +50%, Brooklyn +25%.
    Chenh lech chung la +33.33%, khong phai +37.5%.

    Sau_mua: Manhattan +25%, Brooklyn -25%.
    Chenh lech chung la -8.33%, khong phai 0%.
    """
    th = tong_hop_thoi_tiet(doc_du_lieu_mau())

    chung = th.tinh_chenh_lech_so_voi_gio_kho()
    theo_quan = th.tinh_chenh_lech_so_voi_gio_kho(["quan"])

    for nhom in CAC_NHOM:
        assert chenh_cua(chung, nhom) == pytest.approx(CHENH_CHUNG[nhom])
        assert chenh_cua(theo_quan, nhom, quan="MANHATTAN") == pytest.approx(
            CHENH_MANHATTAN[nhom]
        )
        assert chenh_cua(theo_quan, nhom, quan="BROOKLYN") == pytest.approx(
            CHENH_BROOKLYN[nhom]
        )
    dong = chung[chung["nhom"] == "Mua_nhe"].iloc[0]
    assert float(dong["tong_so_vu"]) == pytest.approx(768)
    assert float(dong["tong_so_vu_ky_vong"]) == pytest.approx(576)
    assert float(dong["so_gio_quan_sat"]) == pytest.approx(192)
    trung_binh_phan_tram = (CHENH_MANHATTAN["Sau_mua"] + CHENH_BROOKLYN["Sau_mua"]) / 2
    assert trung_binh_phan_tram == 0.0
    assert chenh_cua(chung, "Sau_mua") != pytest.approx(trung_binh_phan_tram)


def test_tinh_chenh_lech_so_voi_gio_kho_ky_vong():
    """Kiem tra so vu ky vong duoc tinh theo nen kho cung o.
    Them 24 gio Mua_nhe, moi gio 5 vu, tai Brooklyn. Muc nen kho cua Brooklyn la 4 vu/gio.

    Dap so:
        Thuc te: 768 + 120 = 888 vu.
        Ky vong: 576 + 96 = 672 vu.
        So quan-gio: 216.
        Chenh lech: +32.14%.
    """
    df = pd.concat(
        [doc_du_lieu_mau(), them_gio("BROOKLYN", "Mua_nhe", 5, 24)], ignore_index=True
    )

    chung = tong_hop_thoi_tiet(df).tinh_chenh_lech_so_voi_gio_kho()

    dong = chung[chung["nhom"] == "Mua_nhe"].iloc[0]
    assert float(dong["tong_so_vu"]) == pytest.approx(888)
    assert float(dong["tong_so_vu_ky_vong"]) == pytest.approx(672)
    assert float(dong["so_gio_quan_sat"]) == pytest.approx(216)
    assert float(dong["chenh_phan_tram"]) == pytest.approx(888 / 672 * 100 - 100)


def test_tinh_chenh_lech_so_voi_gio_kho_theo_phan_nhom():
    """Kiem tra chenh lech khi phan tach theo cac cot kiem soat.
    Dat so vu cua Mua_nhe tai Manhattan, cuoi tuan, ban ngay bang 0.
    Cac quan-gio nay van duoc tinh vao mau so. So lieu cua cac o khac giu nguyen.

    Dap so chenh lech cua Mua_nhe:
        Chung: (696 / 576 - 1) * 100 = +20.83%.
        Ban ngay: +8.33%.
        Chieu toi-dem: +33.33%.
        Ngay thuong: +33.33%.
        Cuoi tuan: +8.33%.
        Rieng Manhattan: +12.5%.
        Manhattan, cuoi tuan, ban ngay: -100%.
    """
    df = doc_du_lieu_mau()
    mat_na = o_cua(df, "MANHATTAN", "Mua_nhe", "cuoi_tuan", "ban_ngay")
    df.loc[mat_na, "so_vu"] = 0
    th = tong_hop_thoi_tiet(df)

    chung = th.tinh_chenh_lech_so_voi_gio_kho()
    theo_khung = th.tinh_chenh_lech_so_voi_gio_kho(["khung_gio"])
    theo_loai = th.tinh_chenh_lech_so_voi_gio_kho(["loai_ngay"])
    theo_o = th.tinh_chenh_lech_so_voi_gio_kho(["khung_gio", "loai_ngay"])
    theo_quan_o = th.tinh_chenh_lech_so_voi_gio_kho(["quan", "khung_gio", "loai_ngay"])
    theo_quan = th.tinh_chenh_lech_so_voi_gio_kho(["quan"])

    assert chenh_cua(chung, "Mua_nhe") == pytest.approx(696 / 576 * 100 - 100)
    assert chenh_cua(theo_khung, "Mua_nhe", khung_gio="ban_ngay") == pytest.approx(
        25 / 3
    )
    assert chenh_cua(theo_khung, "Mua_nhe", khung_gio="chieu_toi_dem") == pytest.approx(
        100 / 3
    )
    assert chenh_cua(theo_loai, "Mua_nhe", loai_ngay="cuoi_tuan") == pytest.approx(
        25 / 3
    )
    assert chenh_cua(theo_loai, "Mua_nhe", loai_ngay="ngay_thuong") == pytest.approx(
        100 / 3
    )
    assert chenh_cua(theo_quan, "Mua_nhe", quan="MANHATTAN") == pytest.approx(12.5)
    o_0_vu = theo_o[
        (theo_o["nhom"] == "Mua_nhe")
        & (theo_o["loai_ngay"] == "cuoi_tuan")
        & (theo_o["khung_gio"] == "ban_ngay")
    ].iloc[0]
    assert float(o_0_vu["tong_so_vu"]) == pytest.approx(120)
    assert float(o_0_vu["so_gio_quan_sat"]) == pytest.approx(48)
    assert float(o_0_vu["chenh_phan_tram"]) == pytest.approx(120 / 144 * 100 - 100)
    assert chenh_cua(
        theo_quan_o,
        "Mua_nhe",
        quan="MANHATTAN",
        loai_ngay="cuoi_tuan",
        khung_gio="ban_ngay",
    ) == pytest.approx(-100.0)
    # Cac nhom khac khong bi anh huong.
    assert chenh_cua(chung, "Tuyet") == pytest.approx(-50.0)


@pytest.mark.parametrize(
    "quan, bat_dau, nam, mua",
    [
        ("MANHATTAN", "2022-02-07", 2022, "dong"),
        ("MANHATTAN", "2021-05-03", 2021, "xuan"),
        ("QUEENS", "2021-02-22", 2021, "dong"),
    ],
)
def test_tinh_chenh_lech_so_voi_gio_kho_loai_gio_khac_o(quan, bat_dau, nam, mua):
    """Kiem tra viec doi chieu gio kho trong cung o.
    Them 24 gio mua nhe thuoc quan, nam hoac mua khac va khong co nen kho tuong ung.
    Cac gio nay phai bi loai khoi phep so sanh, ket qua phan tich ban dau khong thay doi.
    """
    df = doc_du_lieu_mau()
    them = them_gio(quan, "Mua_nhe", 50, 24, bat_dau=bat_dau, nam=nam, mua=mua)
    truoc = tong_hop_thoi_tiet(df).tinh_chenh_lech_so_voi_gio_kho()
    df_moi = pd.concat([df, them], ignore_index=True)
    sau = tong_hop_thoi_tiet(df_moi).tinh_chenh_lech_so_voi_gio_kho()
    pd.testing.assert_frame_equal(sau, truoc)


def test_tinh_chenh_lech_so_voi_gio_kho_nhom_khong_xac_dinh():
    """Nhom KHONG_XAC_DINH khong lam thay doi ket qua so sanh va
    van duoc giu trong thong ke mo ta."""
    df = doc_du_lieu_mau()
    them = them_gio("MANHATTAN", "KHONG_XAC_DINH", 50, 24)
    df_moi = pd.concat([df, them], ignore_index=True)
    truoc = tong_hop_thoi_tiet(df).tinh_chenh_lech_so_voi_gio_kho()
    sau = tong_hop_thoi_tiet(df_moi).tinh_chenh_lech_so_voi_gio_kho()
    pd.testing.assert_frame_equal(sau, truoc)
    assert "KHONG_XAC_DINH" in tong_hop(df_moi, ["nhom"])["nhom"].values


# Dem so gio du dieu kien
def test_dem_so_gio_du_dieu_kien_nguong_gio():
    """Kiem tra nguong 12 quan-gio cua tung nhom va gio kho trong tung o.

    Moi nhom thoi tiet va nen kho phai du nguong trong cung
    quan, nam, mua, loai ngay va khung gio.
    Nhom thoi tiet chi tiet duoc gop truoc khi xet nguong.
    Nen kho phai co tong so vu lon hon 0.
    """
    assert CauHinh.tu_tep_yaml()["phan_tich"]["so_gio_toi_thieu_moi_o"] == NGUONG_GIO

    goc = {nhom: 192 for nhom in CAC_NHOM}
    assert so_gio_theo_nhom(doc_du_lieu_mau()) == goc

    # Mua nhe con 11 gio: chi o cua Manhattan bi loai
    # -> tong so gio du dieu kien: 192 - 13 - 11 = 168
    df = bo_gio(
        doc_du_lieu_mau(), "MANHATTAN", "Mua_nhe", "cuoi_tuan", "ban_ngay", so_gio=13
    )
    assert so_gio_theo_nhom(df) == {**goc, "Mua_nhe": 168}

    # Mua nhe con dung 12 gio: o van duoc giu.
    # -> tong so gio du dieu kien: 192 - 12 = 180
    df = bo_gio(
        doc_du_lieu_mau(), "MANHATTAN", "Mua_nhe", "cuoi_tuan", "ban_ngay", so_gio=12
    )
    assert so_gio_theo_nhom(df) == {**goc, "Mua_nhe": 180}

    # Mua vua 6 gio + mua lon 6 gio = 12: nhom mua_vua_lon du nguong.
    # -> tong so gio du dieu kien: 192 - 6 - 6 = 180
    df = bo_gio(
        doc_du_lieu_mau(), "MANHATTAN", "Mua_vua", "ngay_thuong", "ban_ngay", so_gio=6
    )
    df = bo_gio(df, "MANHATTAN", "Mua_lon", "ngay_thuong", "ban_ngay", so_gio=6)
    assert so_gio_theo_nhom(df) == {**goc, "Mua_vua_lon": 180}

    # Tu truong hop tren, bo them 1 gio mua lon:
    # Mua vua 6 gio + mua lon 5 gio = 11, o bi loai.
    # -> tong so gio du dieu kien: 192 - 13 - 11 = 168
    df = bo_gio(df, "MANHATTAN", "Mua_lon", "ngay_thuong", "ban_ngay")
    assert so_gio_theo_nhom(df) == {**goc, "Mua_vua_lon": 168}

    # Gio kho con dung 12 gio: ca bon nhom van du dieu kien.
    df = bo_gio(
        doc_du_lieu_mau(), "BROOKLYN", "Kho_rao", "cuoi_tuan", "ban_ngay", so_gio=12
    )
    assert so_gio_theo_nhom(df) == goc
    # Kiem tra cach tinh ky vong sau khi bo bot gio kho
    chung = tong_hop_thoi_tiet(df).tinh_chenh_lech_so_voi_gio_kho()
    for nhom in CAC_NHOM:
        assert chenh_cua(chung, nhom) == pytest.approx(CHENH_CHUNG[nhom])

    # Gio kho con 11 gio: ca bon nhom mat 24 quan-gio.
    # -> du dieu kien con 168 quan-gio moi nhom
    df = bo_gio(df, "BROOKLYN", "Kho_rao", "cuoi_tuan", "ban_ngay")
    assert so_gio_theo_nhom(df) == {nhom: 168 for nhom in CAC_NHOM}

    # Du 24 gio kho nhung tong vu kho bang 0: o bi loai.
    df = doc_du_lieu_mau()
    df.loc[
        o_cua(df, "MANHATTAN", "Kho_rao", "ngay_thuong", "chieu_toi_dem"), "so_vu"
    ] = 0
    assert so_gio_theo_nhom(df) == {nhom: 168 for nhom in CAC_NHOM}


def test_dem_so_gio_du_dieu_kien_gio_0_vu():
    """Quan-gio khong co tai nan van duoc tinh vao so quan sat."""
    df = doc_du_lieu_mau()
    o_tuyet = df[o_cua(df, "MANHATTAN", "Tuyet_Bang", "ngay_thuong", "ban_ngay")]
    assert (o_tuyet["so_vu"] == 0).sum() == 12

    assert so_gio_theo_nhom(df)["Tuyet"] == 192
    assert chenh_cua(
        tong_hop_thoi_tiet(df).tinh_chenh_lech_so_voi_gio_kho(), "Tuyet"
    ) == pytest.approx(-50.0)


# --------------------------------------------------------------------------------------
# Tinh bat bien cua du lieu dau vao
# --------------------------------------------------------------------------------------


def test_phan_tich_khong_sua_df():
    """Kiem tra cac ham phan tich khong lam thay doi df dau vao."""
    df = doc_du_lieu_mau()
    truoc = df.copy()
    th = tong_hop_thoi_tiet(df)

    th.tinh_chenh_lech_so_voi_gio_kho(["quan", "khung_gio", "loai_ngay"])
    th.dem_so_gio_du_dieu_kien()
    th.tong_hop_ket_qua_phan_tich()
    tong_hop(df, ["quan", "nhom"])
    tra_loi_cau_hoi(df)

    pd.testing.assert_frame_equal(df, truoc)
