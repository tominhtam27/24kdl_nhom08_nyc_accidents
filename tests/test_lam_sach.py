from pathlib import Path

import pandas as pd
import pytest

from nyc_tai_nan.cau_hinh import CauHinh
from nyc_tai_nan.lam_sach import GhepDuLieu, LamSachTaiNan, LamSachThoiTiet, TaoBangPhanTich
from nyc_tai_nan.nap import nap_du_lieu
from nyc_tai_nan.lop_co_so import BangRongError, ThieuCotError, CotToanThieuError, CauHinhError


# DUONG DAN DEN FILE DU LIEU MAU DUOC TAO
THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
FILE_TAI_NAN = THU_MUC_MAU / "tai_nan_mau.csv"
FILE_THOI_TIET = THU_MUC_MAU / "thoi_tiet_mau.json"


@pytest.fixture
def cau_hinh():
    return CauHinh.tu_tep_yaml()


@pytest.fixture
def du_lieu_tai_nan_mau():
    """Nap du lieu tai nan tu CSV mau."""
    return nap_du_lieu(FILE_TAI_NAN)


@pytest.fixture
def du_lieu_thoi_tiet_mau():
    """Nap du lieu thoi tiet tu JSON mau."""
    return nap_du_lieu(FILE_THOI_TIET)


@pytest.fixture
def lam_sach_tai_nan(cau_hinh):
    return LamSachTaiNan(cau_hinh)


@pytest.fixture
def lam_sach_thoi_tiet(cau_hinh):
    return LamSachThoiTiet(cau_hinh)

@pytest.fixture
def du_lieu_sach(
    cau_hinh,
    du_lieu_tai_nan_mau,
    du_lieu_thoi_tiet_mau,
    lam_sach_tai_nan,
    lam_sach_thoi_tiet,
):
    """Lam sach va ghep du lieu tai nan voi thoi tiet."""

    tai_nan = lam_sach_tai_nan.xu_ly(
        du_lieu_tai_nan_mau.copy()
    )

    thoi_tiet = lam_sach_thoi_tiet.xu_ly(
        du_lieu_thoi_tiet_mau.copy()
    )

    ghep = GhepDuLieu(cau_hinh)
    du_lieu_ghep = ghep.xu_ly(tai_nan, thoi_tiet)

    return tai_nan, thoi_tiet, du_lieu_ghep

@pytest.fixture
def du_lieu_phan_tich(cau_hinh, du_lieu_sach):
    """Tao bang phan tich tu du lieu da lam sach va ghep."""

    tai_nan, thoi_tiet, du_lieu_ghep = du_lieu_sach

    tao_bang = TaoBangPhanTich(cau_hinh)

    return tao_bang.xu_ly(du_lieu_ghep, thoi_tiet)


# KIEM THU LAM SACH TAI NAN
class TestLamSachTaiNan:
    def test_du_lieu_rong(self, lam_sach_tai_nan):
        """Kiem tra loi khi DataFrame dau vao rong."""
        with pytest.raises(BangRongError):
            lam_sach_tai_nan.xu_ly(pd.DataFrame())

    def test_thieu_cot_bat_buoc(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra loi khi thieu cot bat buoc."""

        cac_cot = [
            "CRASH DATE",
            "CRASH TIME",
            "BOROUGH",
            "NUMBER OF PERSONS INJURED",
            "NUMBER OF PERSONS KILLED",
        ]

        for cot in cac_cot:
            df = du_lieu_tai_nan_mau.drop(columns=[cot])

            with pytest.raises(ThieuCotError):
                lam_sach_tai_nan.xu_ly(df)

    def test_cot_toan_thieu(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra loi khi cot ngay hoac gio toan gia tri thieu."""

        cac_cot = ["CRASH DATE", "CRASH TIME"]

        for cot in cac_cot:
            df = du_lieu_tai_nan_mau.copy()
            df[cot] = pd.NA

            with pytest.raises(CotToanThieuError):
                lam_sach_tai_nan.xu_ly(df)

    def test_lam_sach_du_lieu_thanh_cong(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra lam sach thanh cong tren du lieu tai nan mau"""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        assert isinstance(ket_qua, pd.DataFrame)
        assert not ket_qua.empty

        cot_can_co = [
            "COLLISION_ID",
            "quan",
            "vi_do",
            "kinh_do",
            "thoi_gian_dia_phuong",
            "gio_utc",
            "thieu_toa_do",
            "quan_suy_tu_toa_do",
        ]

        for cot in cot_can_co:
            assert cot in ket_qua.columns

    def test_chuyen_thoi_gian_utc(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra chuyen thoi gian dia phuong sang UTC."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0001"]

        assert len(dong) == 1

        # 08:00 ngày 16/01/2021 tại New York = 13:00 UTC.
        gio_mong_doi = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        assert dong["gio_utc"].iloc[0] == gio_mong_doi

    def test_loai_thoi_gian_khong_hop_le(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra xu ly ngay gio khong hop le"""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        cac_ma = ["SAMPLE0013", "SAMPLE0014", "SAMPLE0015", "SAMPLE0016"]

        dong = ket_qua[ket_qua["COLLISION_ID"].isin(cac_ma)]

        assert len(dong) == 4

        # Ba dong co ngay gio sai dinh dang.
        dong_sai = dong[
            dong["COLLISION_ID"].isin(["SAMPLE0013", "SAMPLE0014", "SAMPLE0015"])
        ]

        assert dong_sai["thoi_gian_dia_phuong"].isna().all()
        assert dong_sai["gio_utc"].isna().all()

        # SAMPLE0016: gio dia phuong hop le nhung bi trung do DST.
        dong_dst = dong[dong["COLLISION_ID"] == "SAMPLE0016"]

        assert dong_dst["thoi_gian_dia_phuong"].notna().all()
        assert dong_dst["gio_utc"].isna().all()

    def test_loai_ban_ghi_trung_collision_id(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra loai bo ban ghi trung Collision_ID"""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0001"]

        assert len(dong) == 1

        assert lam_sach_tai_nan.thong_ke_xu_ly["ban_ghi_trung"] >= 1

    def test_chuan_hoa_ten_quan(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra chuan hoa ten quan. """
        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"].isin(["SAMPLE0009", "SAMPLE0010"])]

        assert len(dong) == 2
        assert (dong["quan"] == "BROOKLYN").all()

    def test_thieu_quan_va_toa_do(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra ban ghi thieu ca quan va toa do."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0003"]

        assert len(dong) == 1
        assert pd.isna(dong["quan"].iloc[0])
        assert dong["thieu_toa_do"].iloc[0]
        assert not dong["quan_suy_tu_toa_do"].iloc[0]

    def test_suy_quan_tu_toa_do(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra suy luan quan tu toa do."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0002"]

        assert len(dong) == 1
        assert dong["quan"].iloc[0] == "QUEENS"
        assert dong["quan_suy_tu_toa_do"].iloc[0]

    def test_toa_do_ngoai_pham_vi(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra toa do ngoai pham vi duoc chuyen thanh thieu."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        cac_ma = ["SAMPLE0005", "SAMPLE0006", "SAMPLE0007", "SAMPLE0008"]

        dong = ket_qua[ket_qua["COLLISION_ID"].isin(cac_ma)]

        assert len(dong) == 4
        assert dong["thieu_toa_do"].all()

        assert set(dong["COLLISION_ID"]) == set(cac_ma)

    def test_thuong_vong_am(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra so thuong vong am duoc chuyen thanh thieu."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0017"]

        assert len(dong) == 1

        assert pd.isna(dong["NUMBER OF PEDESTRIANS INJURED"].iloc[0])

    def test_thuong_vong_thap_phan(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra so thuong vong thap phan khong hop le."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0022"]

        assert len(dong) == 1

        assert pd.isna(dong["NUMBER OF CYCLIST INJURED"].iloc[0])

    def test_khoi_phuc_tong_thuong_vong(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra khoi phuc thuong vong khi thieu."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0023"]

        assert len(dong) == 1

        assert dong["NUMBER OF PERSONS INJURED"].iloc[0] == 6
        assert dong["NUMBER OF PERSONS KILLED"].iloc[0] == 2

    def test_danh_dau_tong_thuong_vong_sai_lech(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra tong thuong vong khong khop thanh phan."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong_bi_thuong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0018"]

        dong_tu_vong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0019"]

        assert dong_bi_thuong["sai_lech_so_nguoi_bi_thuong"].iloc[0]

        assert dong_tu_vong["sai_lech_so_nguoi_tu_vong"].iloc[0]

    def test_thieu_thanh_phan_khong_danh_dau_sai_lech(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra khong ket luan sai lech khi thieu thanh phan."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0024"]

        assert len(dong) == 1

        assert not dong["sai_lech_so_nguoi_tu_vong"].iloc[0]

    def test_chuan_hoa_danh_muc_phuong_tien(self, du_lieu_tai_nan_mau, lam_sach_tai_nan):
        """Kiem tra chuan hoa ten loai phuong tien."""

        ket_qua = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0025"]

        assert len(dong) == 1

        assert dong["VEHICLE TYPE CODE 1"].iloc[0] == "SEDAN"
        assert dong["VEHICLE TYPE CODE 2"].iloc[0] == "TAXI"

        dong_nguyen_nhan = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0012"]

        assert (
            dong_nguyen_nhan["CONTRIBUTING FACTOR VEHICLE 1"].iloc[0]
            == "DRIVER INATTENTION/DISTRACTION"
        )


class TestLamSachThoiTiet:
    def test_du_lieu_rong(self, lam_sach_thoi_tiet):
        """Kiem tra loi khi DataFrame thoi tiet rong."""
        with pytest.raises(BangRongError):
            lam_sach_thoi_tiet.xu_ly(pd.DataFrame())

    def test_thieu_cot_bat_buoc(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra loi khi thieu cot thoi tiet bat buoc."""

        cac_cot = [
            "time",
            "quan_chuan",
            "weather_code",
            "temperature_2m",
            "precipitation",
            "rain",
            "snowfall",
            "wind_speed_10m",
            "cloud_cover"
        ]

        for cot in cac_cot:
            df = du_lieu_thoi_tiet_mau.drop(columns=[cot])

            with pytest.raises(ThieuCotError):
                lam_sach_thoi_tiet.xu_ly(df)

    def test_cot_toan_thieu(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra loi khi cot thoi tiet toan gia tri thieu."""

        cac_cot = ["time", "rain"]

        for cot in cac_cot:
            df = du_lieu_thoi_tiet_mau.copy()
            df[cot] = pd.NA

            with pytest.raises(CotToanThieuError):
                lam_sach_thoi_tiet.xu_ly(df)

    def test_lam_sach_du_lieu_thanh_cong(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra lam sach thanh cong tren du lieu thoi tiet mau."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        assert isinstance(ket_qua, pd.DataFrame)
        assert not ket_qua.empty

        cot_can_co = [
            "gio_utc",
            "borough",
            "nhiet_do",
            "luong_mua",
            "tuyet",
            "toc_do_gio",
            "do_che_phu_may",
            "nhom_thoi_tiet",
        ]

        for cot in cot_can_co:
            assert cot in ket_qua.columns


    def test_chuyen_thoi_gian_sang_utc(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra chuyen timestamp Unix va chuoi thoi gian sang UTC."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        assert isinstance(ket_qua["gio_utc"].dtype, pd.DatetimeTZDtype)
        assert ket_qua["gio_utc"].notna().all()
        assert str(ket_qua["gio_utc"].dt.tz) == "UTC"

    def test_loai_thoi_gian_khong_hop_le(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra loai bo timestamp khong hop le."""

        df = du_lieu_thoi_tiet_mau.copy()

        # Lay ban ghi BRONX co timestamp khong dung gio tron.
        gio_sai = pd.to_datetime(1610854200, unit="s", utc=True)

        dong_sai = df[(df["quan_chuan"] == "BRONX") & (df["time"] == 1610854200)]

        assert len(dong_sai) == 1

        ket_qua = lam_sach_thoi_tiet.xu_ly(df)

        assert ket_qua["gio_utc"].notna().all()
        assert not ((ket_qua["borough"] == "BRONX") & (ket_qua["gio_utc"] == gio_sai)).any()

        assert lam_sach_thoi_tiet.thong_ke_xu_ly["kieu_sai"] >= 1
    
    def test_loai_ban_ghi_trung_quan_gio(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra loai ban ghi trung quan va gio UTC"""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        assert not ket_qua.duplicated(subset=["borough", "gio_utc"]).any()
        assert lam_sach_thoi_tiet.thong_ke_xu_ly["ban_ghi_trung"] == 1

    def test_cac_chi_so_thoi_tiet_khong_am(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra xu ly gia tri am theo cau hinh."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        cac_cot = ["precipitation", "luong_mua", "tuyet", "toc_do_gio"]

        for cot in cac_cot:
            assert (ket_qua[cot].dropna() >= 0).all()

        cac_truong_hop = [
            ("QUEENS", 1610834400, "luong_mua"),
            ("BRONX", 1610845200, "precipitation"),
            ("STATEN ISLAND", 1610838000, "toc_do_gio"),
        ]

        for quan, timestamp, cot in cac_truong_hop:
            gio = pd.to_datetime(timestamp, unit="s", utc=True)

            dong = ket_qua[(ket_qua["borough"] == quan) & (ket_qua["gio_utc"] == gio)]

            assert len(dong) == 1
            assert pd.isna(dong[cot].iloc[0])

        # Kiem tra do che phu may vuot 100%.
        gio = pd.to_datetime(1610841600, unit="s", utc=True)

        dong = ket_qua[
            (ket_qua["borough"] == "MANHATTAN") & (ket_qua["gio_utc"] == gio)
        ]

        assert len(dong) == 1
        assert pd.isna(dong["do_che_phu_may"].iloc[0])

    def test_phan_loai_mua(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra phan loai mua nhe, mua vua va mua lon."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        cau_hinh = lam_sach_thoi_tiet.cau_hinh["phan_loai_thoi_tiet"]

        mua_nhe = ket_qua[ket_qua["nhom_thoi_tiet"] == "Mua_nhe"]
        mua_vua = ket_qua[ket_qua["nhom_thoi_tiet"] == "Mua_vua"]
        mua_lon = ket_qua[ket_qua["nhom_thoi_tiet"] == "Mua_lon"]

        assert not mua_nhe.empty
        assert not mua_vua.empty
        assert not mua_lon.empty

        assert (mua_nhe["luong_mua"] > cau_hinh["mua_nhe"]["mua_lon_hon_mm"]).all()
        assert (mua_nhe["luong_mua"] <= cau_hinh["mua_vua"]["mua_lon_hon_mm"]).all()

        assert (mua_vua["luong_mua"] > cau_hinh["mua_vua"]["mua_lon_hon_mm"]).all()
        assert (mua_vua["luong_mua"] <= cau_hinh["mua_lon"]["mua_lon_hon_mm"]).all()

        assert (mua_lon["luong_mua"] > cau_hinh["mua_lon"]["mua_lon_hon_mm"]).all()

        assert (mua_nhe["tuyet"] == 0).all()
        assert (mua_vua["tuyet"] == 0).all()
        assert (mua_lon["tuyet"] == 0).all()

    def test_phan_loai_tuyet(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra dieu kien phan loai tuyet."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        cau_hinh = lam_sach_thoi_tiet.cau_hinh["phan_loai_thoi_tiet"]
        nguong = cau_hinh["tuyet_bang"]["tuyet_lon_hon_cm"]

        dong = ket_qua[ket_qua["nhom_thoi_tiet"] == "Tuyet_Bang"]

        assert not dong.empty
        assert (dong["tuyet"] > nguong).all()

    def test_phan_loai_sau_mua(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra nhan dien gio kho ngay sau gio co mua hoac tuyen."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        assert "Sau_mua" in set(ket_qua["nhom_thoi_tiet"])

    def test_giu_rieng_thoi_tiet_5_quan(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra du lieu thoi tiet duoc giu rieng theo quan."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        gio = pd.to_datetime(1610773200, unit="s", utc=True)

        dong = ket_qua[ket_qua["gio_utc"] == gio]

        assert len(dong) == 5
        assert dong["borough"].nunique() == 5

        assert set(dong["borough"]) == {
            "MANHATTAN",
            "BROOKLYN",
            "QUEENS",
            "BRONX",
            "STATEN ISLAND"
        }

    def test_thieu_du_lieu_thoi_tiet_quan_gio(self, du_lieu_thoi_tiet_mau, lam_sach_thoi_tiet):
        """Kiem tra khong tu tao du lieu cho quan bi thieu."""

        ket_qua = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        # Gio Brooklyn bi thieu do timestamp trung.
        gio = pd.to_datetime(1610798400, unit="s", utc=True)

        dong = ket_qua[ket_qua["gio_utc"] == gio]

        assert len(dong) == 4

        assert set(dong["borough"]) == {
            "MANHATTAN",
            "QUEENS",
            "BRONX",
            "STATEN ISLAND"
        }

        assert "BROOKLYN" not in dong["borough"].values


class TestGhepDuLieu:
    def test_cot_trung_khi_ghep(self, cau_hinh, du_lieu_sach):
        """Kiem tra loi khi hai bang co cot trung ten."""

        tai_nan, thoi_tiet, _ = du_lieu_sach

        tai_nan = tai_nan.copy()
        tai_nan["nhiet_do"] = 0

        ghep = GhepDuLieu(cau_hinh)

        with pytest.raises(CauHinhError):
            ghep.xu_ly(tai_nan, thoi_tiet)

    def test_ghep_dung_quan_va_gio_utc(self, cau_hinh, du_lieu_tai_nan_mau, du_lieu_thoi_tiet_mau, lam_sach_tai_nan, lam_sach_thoi_tiet):
        """Kiem tra ghep dung quan va gio UTC"""

        tai_nan = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        thoi_tiet = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        ghep = GhepDuLieu(cau_hinh)
        ket_qua = ghep.xu_ly(tai_nan, thoi_tiet)

        gio = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0001"]

        dong_thoi_tiet = thoi_tiet[(thoi_tiet["borough"] == "MANHATTAN") & (thoi_tiet["gio_utc"] == gio)]

        assert len(dong) == 1
        assert len(dong_thoi_tiet) == 1

        assert dong["quan"].iloc[0] == "MANHATTAN"
        assert dong["gio_utc"].iloc[0] == gio
        assert dong["nguon_thoi_tiet"].iloc[0] == "MANHATTAN"
        assert dong["_merge"].iloc[0] == "both"

        assert dong["nhiet_do"].iloc[0] == dong_thoi_tiet["nhiet_do"].iloc[0]

        assert (dong["nhom_thoi_tiet"].iloc[0] == dong_thoi_tiet["nhom_thoi_tiet"].iloc[0])

    def test_ghep_quan_thieu_thong_qua_trung_binh_nyc(self, cau_hinh, du_lieu_tai_nan_mau, du_lieu_thoi_tiet_mau, lam_sach_tai_nan, lam_sach_thoi_tiet):
        """Kiem tra ghep thoi tiet khi thieu quan."""

        tai_nan = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        thoi_tiet = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        ghep = GhepDuLieu(cau_hinh)
        ket_qua = ghep.xu_ly(tai_nan, thoi_tiet)

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0003"]

        assert len(dong) == 1
        assert pd.isna(dong["quan"].iloc[0])
        assert pd.isna(dong["nguon_thoi_tiet"].iloc[0])

        assert dong["_merge"].iloc[0] == "left_only"

        assert dong["nhom_thoi_tiet"].iloc[0] == "KHONG_XAC_DINH"

        assert pd.isna(dong["nhiet_do"].iloc[0])

    def test_gio_khong_co_thoi_tiet(self, cau_hinh, du_lieu_tai_nan_mau, du_lieu_thoi_tiet_mau, lam_sach_tai_nan, lam_sach_thoi_tiet):
        """Kiem tra tai nan khong co thoi tiet tuong ung."""

        tai_nan = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        thoi_tiet = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        ghep = GhepDuLieu(cau_hinh)
        ket_qua = ghep.xu_ly(tai_nan, thoi_tiet)

        dong = ket_qua[ket_qua["COLLISION_ID"] == "SAMPLE0013"]

        assert len(dong) == 1
        assert pd.isna(dong["gio_utc"].iloc[0])
        assert dong["_merge"].iloc[0] == "left_only"

        assert dong["nhom_thoi_tiet"].iloc[0] == "KHONG_XAC_DINH"

        assert pd.isna(dong["nhiet_do"].iloc[0])
        assert pd.isna(dong["luong_mua"].iloc[0])
        assert pd.isna(dong["tuyet"].iloc[0])

    def test_khong_nhan_ban_ghi(self, cau_hinh, du_lieu_tai_nan_mau, du_lieu_thoi_tiet_mau, lam_sach_tai_nan, lam_sach_thoi_tiet):
        """Kiem tra kong nhan hoac mat ban ghi."""

        tai_nan = lam_sach_tai_nan.xu_ly(du_lieu_tai_nan_mau.copy())

        thoi_tiet = lam_sach_thoi_tiet.xu_ly(du_lieu_thoi_tiet_mau.copy())

        ghep = GhepDuLieu(cau_hinh)
        ket_qua = ghep.xu_ly(tai_nan, thoi_tiet)

        assert len(ket_qua) == len(tai_nan)

        assert ket_qua["COLLISION_ID"].is_unique

        assert set(ket_qua["COLLISION_ID"]) == set(tai_nan["COLLISION_ID"])

    
class TestTaoBangPhanTich:
    def test_cau_truc_bang_phan_tich(self, du_lieu_phan_tich):
        """Kiem tra cau truc va tinh hop le cua bang phan tich."""

        ket_qua = du_lieu_phan_tich

        cac_cot = {
            "gio_utc",
            "gio_local",
            "quan",
            "nam",
            "mua",
            "loai_ngay",
            "khung_gio",
            "nhom_thoi_tiet",
            "so_vu",
            "so_nguoi_bi_thuong",
            "so_nguoi_tu_vong"
        }

        cac_quan = {
            "MANHATTAN",
            "BROOKLYN",
            "QUEENS",
            "BRONX",
            "STATEN ISLAND"
        }

        assert not ket_qua.empty
        assert cac_cot.issubset(ket_qua.columns)
        assert ket_qua["quan"].notna().all()
        assert ket_qua["gio_utc"].notna().all()
        assert ket_qua["quan"].isin(cac_quan).all()

        assert not ket_qua.duplicated(subset=["quan", "gio_utc"]).any()

    def test_dem_so_vu_theo_quan_va_gio(self, du_lieu_phan_tich):
        """Kiem tra dem so vu tai nan theo tung quan va gio."""

        ket_qua = du_lieu_phan_tich

        # SAMPLE0001: Manhattan, 08:00 ngay 16/01/2021.
        gio = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        dong = ket_qua[(ket_qua["quan"] == "MANHATTAN") & (ket_qua["gio_utc"] == gio)]

        assert len(dong) == 1
        assert dong["so_vu"].iloc[0] == 1

    def test_gio_khong_co_tai_nan_co_so_vu_bang_0(self, du_lieu_phan_tich):
        """Kiem tra gio khong co tai nan van duoc giu lai."""

        ket_qua = du_lieu_phan_tich

        # 00:00 ngay 16/01/2021 tai New York.
        gio = pd.Timestamp("2021-01-16 05:00:00", tz="UTC")

        dong = ket_qua[(ket_qua["quan"] == "BRONX") & (ket_qua["gio_utc"] == gio)]

        assert len(dong) == 1
        assert dong["so_vu"].iloc[0] == 0
        assert dong["so_nguoi_bi_thuong"].iloc[0] == 0
        assert dong["so_nguoi_tu_vong"].iloc[0] == 0

    def test_xac_dinh_nam(self, cau_hinh, du_lieu_sach):
        """Kiem tra xac dinh nam theo gio dia phuong New York."""

        _, thoi_tiet, du_lieu_ghep = du_lieu_sach

        thoi_tiet = thoi_tiet.iloc[[0]].copy()
        thoi_tiet["gio_utc"] = pd.Timestamp("2021-01-01 02:00:00", tz="UTC")

        ket_qua = TaoBangPhanTich(cau_hinh).xu_ly(du_lieu_ghep, thoi_tiet)

        assert len(ket_qua) == 1
        assert ket_qua["gio_local"].iloc[0] == pd.Timestamp("2020-12-31 21:00:00")
        assert ket_qua["nam"].iloc[0] == 2020

    def test_tinh_mua(self, cau_hinh, du_lieu_phan_tich):
        """Kiem tra phan loai mua theo thang dia phuong."""

        ket_qua = du_lieu_phan_tich

        gio = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        dong = ket_qua[(ket_qua["quan"] == "MANHATTAN") & (ket_qua["gio_utc"] == gio)]

        assert len(dong) == 1

        # Tim mua co thang 1 trong cau hinh.
        cac_mua = cau_hinh["phan_tich"]["mua"]

        mua_mong_doi = [
            ten for ten, cac_thang in cac_mua.items()
            if 1 in cac_thang
        ]

        assert len(mua_mong_doi) == 1
        assert dong["mua"].iloc[0] == mua_mong_doi[0]

    def test_tinh_loai_ngay(self, cau_hinh, du_lieu_phan_tich):
        """Kiem tra phan loai ngay thuong va cuoi tuan."""

        ket_qua = du_lieu_phan_tich

        # 16/01/2021 la thu Bay.
        gio = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        dong = ket_qua[(ket_qua["quan"] == "MANHATTAN") & (ket_qua["gio_utc"] == gio)]

        assert len(dong) == 1

        cac_ngay_cuoi_tuan = cau_hinh["phan_tich"]["cuoi_tuan"]

        assert 5 in cac_ngay_cuoi_tuan
        assert dong["loai_ngay"].iloc[0] == "cuoi_tuan"

    def test_tinh_khung_gio(self, cau_hinh, du_lieu_phan_tich):
        """Kiem tra phan loai khung gio theo gio dia phuong."""

        ket_qua = du_lieu_phan_tich

        gio = pd.Timestamp("2021-01-16 13:00:00", tz="UTC")

        dong = ket_qua[(ket_qua["quan"] == "MANHATTAN") & (ket_qua["gio_utc"] == gio)]

        assert len(dong) == 1

        # Gio dia phuong la 08:00.
        cac_khung = cau_hinh["phan_tich"]["khung_gio"]

        khung_mong_doi = []

        for ten, khoang in cac_khung.items():
            tu_gio = khoang["tu_gio"]
            den_gio = khoang["den_gio"]

            if tu_gio <= den_gio:
                if tu_gio <= 8 <= den_gio:
                    khung_mong_doi.append(ten)
            else:
                if 8 >= tu_gio or 8 <= den_gio:
                    khung_mong_doi.append(ten)

        assert len(khung_mong_doi) == 1
        assert dong["khung_gio"].iloc[0] == khung_mong_doi[0]
