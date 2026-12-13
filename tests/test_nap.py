from pathlib import Path

import pandas as pd
import pytest

from nyc_tai_nan.lop_co_so import (
    BangRongError,
    LoiNapDuLieuError,
)
from nyc_tai_nan.nap import BoNapDuLieu, nap_du_lieu

# DUONG DAN DEN FILE DU LIEU MAU DUOC TAO
THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
FILE_TAI_NAN = THU_MUC_MAU / "tai_nan_mau.csv"
FILE_THOI_TIET = THU_MUC_MAU / "thoi_tiet_mau.json"


# KIEM THU NAP FILE CSV
def test_nap_csv():
    """Kiem tra doc CSV va giu duoc cac cot goc can thiet."""
    df = nap_du_lieu(FILE_TAI_NAN)

    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert not df.columns.empty

    cot_goc = [
        "CRASH DATE",
        "CRASH TIME",
        "BOROUGH",
        "ZIP CODE",
        "LATITUDE",
        "LONGITUDE",
        "LOCATION",
        "ON STREET NAME",
        "CROSS STREET NAME",
        "OFF STREET NAME",
        "NUMBER OF PERSONS INJURED",
        "NUMBER OF PERSONS KILLED",
        "NUMBER OF PEDESTRIANS INJURED",
        "NUMBER OF PEDESTRIANS KILLED",
        "NUMBER OF CYCLIST INJURED",
        "NUMBER OF CYCLIST KILLED",
        "NUMBER OF MOTORIST INJURED",
        "NUMBER OF MOTORIST KILLED",
        "CONTRIBUTING FACTOR VEHICLE 1",
        "CONTRIBUTING FACTOR VEHICLE 2",
        "CONTRIBUTING FACTOR VEHICLE 3",
        "CONTRIBUTING FACTOR VEHICLE 4",
        "CONTRIBUTING FACTOR VEHICLE 5",
        "COLLISION_ID",
        "VEHICLE TYPE CODE 1",
        "VEHICLE TYPE CODE 2",
        "VEHICLE TYPE CODE 3",
        "VEHICLE TYPE CODE 4",
        "VEHICLE TYPE CODE 5",
    ]
    for cot in cot_goc:
        assert cot in df.columns

    assert len(df) == 25

    # Kiem tra giu nguyen ban ghi trung khi nap.
    assert df["COLLISION_ID"].duplicated().any()
    assert df["COLLISION_ID"].value_counts()["SAMPLE0001"] == 2


# KIEM THU NAP FILE JSON
def test_nap_json():
    """Kiem tra nap du lieu thoi tiet tu file mau."""
    df = nap_du_lieu(FILE_THOI_TIET)

    assert isinstance(df, pd.DataFrame)
    assert not df.empty

    cot_can_co = [
        "gio_utc",
        "gio_local",
        "quan_chuan",
        "weather_code",
        "temperature_2m",
        "precipitation",
        "rain",
        "snowfall",
        "wind_speed_10m",
        "cloud_cover",
    ]
    for cot in cot_can_co:
        assert cot in df.columns

    cac_quan = {
        "MANHATTAN",
        "BROOKLYN",
        "QUEENS",
        "BRONX",
        "STATEN ISLAND",
    }

    assert set(df["quan_chuan"].unique()) == cac_quan

    assert df["quan_chuan"].notna().all()
    assert (df["quan_chuan"].str.strip() != "").all()

    assert df["gio_utc"].notna().all()
    assert df["gio_local"].notna().all()
    assert str(df["gio_utc"].dt.tz) == "UTC"
    assert str(df["gio_local"].dt.tz) == "America/New_York"

    gio_local_du_kien = df["gio_utc"].dt.tz_convert("America/New_York")
    assert (df["gio_local"] == gio_local_du_kien).all()

    assert pd.api.types.is_numeric_dtype(df["time"])

    # Kiem tra nap khong tu dong loai ban ghi trung.
    assert len(df) == 120
    assert df.duplicated(subset=["quan_chuan", "gio_utc"]).any()


# KIEM THU FILE CSV RONG, CHI CO TIEU DE, FILE KHONG TON TAI
def test_nap_csv_rong(tmp_path):
    """Kiem tra loi khi CSV rong."""
    file_csv = tmp_path / "rong.csv"
    file_csv.write_text("", encoding="utf-8")

    with pytest.raises(BangRongError):
        nap_du_lieu(file_csv)


def test_nap_csv_chi_co_tieu_de(tmp_path):
    """Kiem tra CSV chi co tieu de, khong co ban ghi."""
    file_csv = tmp_path / "chi_tieu_de.csv"
    file_csv.write_text("CRASH DATE,CRASH TIME,BOROUGH\n", encoding="utf-8")

    with pytest.raises(BangRongError):
        nap_du_lieu(file_csv)


def test_nap_csv_khong_ton_tai(tmp_path):
    """Kiem tra loi khi file khong ton tai."""
    file_csv = tmp_path / "khong_ton_tai.csv"

    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(file_csv)


# KIEM THU FILE JSON RONG VA LOI CU PHAP, CAU TRUC
def test_nap_json_rong(tmp_path):
    """Kiem tra loi khi JSON rong."""
    file_json = tmp_path / "rong.json"
    file_json.write_text("", encoding="utf-8")

    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(file_json)


def test_nap_json_sai_cau_truc(tmp_path):
    """Kiem tra loi khi JSON sai cau truc."""
    file_json = tmp_path / "sai_cau_truc.json"
    file_json.write_text('{"data": []}', encoding="utf-8")

    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(file_json)


def test_nap_json_sai_cu_phap(tmp_path):
    """Kiem tra loi khi JSON sai cu phap."""
    file_json = tmp_path / "sai_cu_phap.json"
    file_json.write_text('{"data": [', encoding="utf-8")

    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(file_json)


# KIEM TRA BO NAP DU LIEU KHONG CO NGUON DU LIEU
def test_bo_nap_khong_co_nguon():
    """Kiem tra loi khi bo nap khong co nguon du lieu."""
    with pytest.raises(LoiNapDuLieuError):
        BoNapDuLieu([])
