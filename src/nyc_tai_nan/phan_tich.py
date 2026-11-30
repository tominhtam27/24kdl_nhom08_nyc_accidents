"""Tong hop so lieu va tra loi cau hoi phan tich."""
from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

from .cau_hinh import CauHinh


class KetQuaPhanTich:
    """Giu cac con so tra loi cau hoi phan tich, dung de ghi tom_tat.json.

    Tham so:
        ket_qua: tu dien khoa -> con so hoac chuoi tra loi (tu 3 khoa tro len).
    """

    def __init__(self, ket_qua: dict[str, object]) -> None:
        self._ket_qua = dict(ket_qua)

    def __len__(self) -> int:
        return len(self._ket_qua)

    def __repr__(self) -> str:
        return f"KetQuaPhanTich(so_khoa={len(self)}, khoa={list(self._ket_qua)})"

    def thanh_tu_dien(self) -> dict[str, object]:
        """Tra ve ban sao tu dien ket qua."""
        return dict(self._ket_qua)


class TongHopThoiTiet:
    """Tong hop so vu theo nhom thoi tiet va so voi gio kho cung nam, mua, loai ngay, khung gio.

    Tham so:
        df: bang quan-gio da lam sach.
        cau_hinh: muc `phan_tich` cua cau_hinh.yaml.
    """

    def __init__(self, df: pd.DataFrame, cau_hinh: Mapping) -> None:
        self.df = df
        self.cau_hinh = cau_hinh

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu theo cac cot duoc chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

        Ngoai le:
            ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        """
        raise NotImplementedError

    def chenh_lech_so_voi_gio_kho(self, theo: list[str] | None = None) -> pd.DataFrame:
        """Tinh phan tram chenh lech so vu moi gio cua tung nhom thoi tiet so voi gio kho.

        Tham so:
            theo: cot phan tach them, vi du ["khung_gio"] hoac ["loai_ngay"]; None la khong tach.

        Tra ve:
            Bang co cot `nhom`, cac cot trong `theo`, `chenh_phan_tram`, `so_gio_quan_sat`.

        Ngoai le:
            ThieuCotError: khi df thieu cot bat buoc.
        """
        raise NotImplementedError

    def so_gio_quan_sat(self) -> pd.DataFrame:
        """Dem so gio quan sat du dieu kien so sanh cua tung nhom thoi tiet.

        Tra ve:
            Bang co cot `nhom` va `so_gio_quan_sat`.

        Ngoai le:
            ThieuCotError: khi df thieu cot bat buoc.
        """
        raise NotImplementedError

    def tra_loi(self) -> KetQuaPhanTich:
        """Tra loi cau hoi phan tich bang cac con so.

        Tra ve:
            KetQuaPhanTich co tu 3 khoa tro len.
        """
        raise NotImplementedError


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
    """
    cau_hinh = CauHinh.tu_tep_yaml()["phan_tich"]
    return TongHopThoiTiet(df, cau_hinh).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien tu 3 khoa tro len, moi khoa la mot so hoac mot chuoi tra loi.
    """
    cau_hinh = CauHinh.tu_tep_yaml()["phan_tich"]
    return TongHopThoiTiet(df, cau_hinh).tra_loi().thanh_tu_dien()