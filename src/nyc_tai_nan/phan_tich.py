"""Tong hop so lieu va tra loi cau hoi phan tich."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    CotToanThieuError,
    LoiDuAnError,
    ThieuCotError,
)


class KetQuaPhanTich:
    """Giu cac con so tra loi cau hoi phan tich, dung de ghi tom_tat.json.

    Tham so:
        ket_qua: tu dien khoa -> con so hoac chuoi tra loi.
    """

    def __init__(self, ket_qua: dict[str, object]) -> None:
        """Khoi tao doi tuong luu ket qua phan tich."""
        self._ket_qua = dict(ket_qua)

    def __len__(self) -> int:
        """Tra ve so chi so dang duoc luu trong ket qua."""
        return len(self._ket_qua)

    def __repr__(self) -> str:
        """Tra ve so luong va ten cac khoa."""
        return f"KetQuaPhanTich(so_khoa={len(self)}, khoa={list(self._ket_qua)})"

    def thanh_tu_dien(self) -> dict[str, object]:
        """Tra ve ban sao tu dien ket qua."""
        return dict(self._ket_qua)


class TongHopThoiTiet:
    """Tong hop so vu theo nhom thoi tiet va so voi gio kho cung nam, mua, loai ngay, khung gio.

    Tham so:
        df: bang du lieu theo quan-gio cua NYC da lam sach.
        cau_hinh: muc 'phan_tich' cua cau_hinh.yaml.
    """

    def __init__(self, df: pd.DataFrame, cau_hinh: Mapping) -> None:
        """Khoi tao doi tuong voi du lieu va cau hinh phan tich."""
        self.df = df.copy()
        self.cau_hinh = cau_hinh
        self.cot_so_vu = cau_hinh["cot_so_vu"]
        self.cot_thuong_vong = cau_hinh["cot_thuong_vong"]
        self.nhom_goc = cau_hinh["nhom_goc"]
        self.nhom_bao_cao = dict(cau_hinh["nhom_bao_cao"])
        self.nguong = cau_hinh["so_gio_toi_thieu_moi_o"]
        self.cot_kiem_soat = ["quan", "nam", "mua", "loai_ngay", "khung_gio"]

    def _kiem_tra_cot_bat_buoc(self, df: pd.DataFrame, cac_cot: list[str]) -> None:
        """Kiem tra cac cot bat buoc trong DataFrame."""
        cot_thieu = []
        for cot in cac_cot:
            if cot not in df.columns:
                cot_thieu.append(cot)

        if cot_thieu:
            raise ThieuCotError(f"Bang du lieu thieu cot: {cot_thieu}")

    def _kiem_tra_du_lieu_dau_vao(self, cac_cot: list[str]) -> None:
        """Kiem tra cac dieu kien hop le cua du lieu truoc khi phan tich."""
        if self.df.empty:
            raise BangRongError("DataFrame khong co du lieu")

        cac_cot_bat_buoc = cac_cot + ["quan", "gio_utc", self.cot_so_vu]
        self._kiem_tra_cot_bat_buoc(self.df, cac_cot_bat_buoc)

        for cot in cac_cot_bat_buoc:
            if self.df[cot].isna().all():
                raise CotToanThieuError(f"Cot {cot} chi chua gia tri thieu")

        if self.df.duplicated(subset=["quan", "gio_utc"]).any():
            raise LoiDuAnError("Trung khoa quan-gio UTC")

        if self.df[cac_cot_bat_buoc].isna().any().any():
            raise LoiDuAnError("Du lieu dau vao con gia tri thieu")

        if not pd.api.types.is_numeric_dtype(self.df[self.cot_so_vu]):
            raise LoiDuAnError(f"Cot {self.cot_so_vu} phai co kieu so")

        if (self.df[self.cot_so_vu] < 0).any():
            raise LoiDuAnError("So vu tai nan khong duoc am")

        if (self.df[self.cot_so_vu] % 1 != 0).any():
            raise LoiDuAnError("So vu tai nan phai la so nguyen")

    def _gan_nhom_bao_cao(self) -> pd.DataFrame:
        """Chuyen cac nhom thoi tiet chi tiet thanh cac nhom phuc vu bao cao."""
        self._kiem_tra_du_lieu_dau_vao(
            self.cot_kiem_soat + ["gio_utc", "nhom_thoi_tiet", self.cot_so_vu]
        )

        df = self.df.copy()

        bang_gom_nhom = {self.nhom_goc: self.nhom_goc}
        for nhom_bao_cao, danh_sach_nhom_goc in self.nhom_bao_cao.items():
            for nhom_goc in danh_sach_nhom_goc:
                bang_gom_nhom[nhom_goc] = nhom_bao_cao

        # Giu lai nhom ngoai cau hinh de thong ke mo ta.
        df["nhom"] = (
            df["nhom_thoi_tiet"].map(bang_gom_nhom).fillna(df["nhom_thoi_tiet"])
        )

        return df

    def _tinh_thong_ke_nhom(
        self, df: pd.DataFrame, theo: list[str], thuong_vong: bool = False
    ) -> pd.DataFrame:
        """Tong hop so vu, so gio va thuong vong theo nhom."""
        cac_phep_tong_hop = {
            "tong_so_vu": (self.cot_so_vu, "sum"),
            "so_gio_quan_sat": ("gio_utc", "size"),
        }

        if thuong_vong:
            self._kiem_tra_cot_bat_buoc(df, self.cot_thuong_vong)
            df = df.copy()
            # Xac dinh cac quan-gio khong co tai nan.
            khong_co_vu = df[self.cot_so_vu] == 0

            for cot in self.cot_thuong_vong:
                if not pd.api.types.is_numeric_dtype(df[cot]):
                    raise LoiDuAnError(f"Cot {cot} phai co kieu so")
                if (df[cot] < 0).any():
                    raise LoiDuAnError(f"Cot {cot} khong duoc am")
                # Dien 0 cho gia tri thuong vong bi thieu khi khong co tai nan.
                df.loc[khong_co_vu & df[cot].isna(), cot] = 0
                cac_phep_tong_hop["tong_" + cot] = (
                    cot,
                    lambda du_lieu: du_lieu.sum(min_count=1),
                )
                cac_phep_tong_hop["so_quan_gio_thieu_" + cot] = (
                    cot,
                    lambda du_lieu: du_lieu.isna().sum(),
                )
        if theo:
            ket_qua = (
                df.groupby(theo, observed=True, dropna=False)
                .agg(**cac_phep_tong_hop)
                .reset_index()
            )
        else:
            ket_qua = (
                df.assign(_toan_bo=0)
                .groupby("_toan_bo")
                .agg(**cac_phep_tong_hop)
                .reset_index(drop=True)
            )

        # Tinh so vu trung binh moi quan-gio.
        ket_qua["so_vu_moi_gio"] = ket_qua["tong_so_vu"] / ket_qua["so_gio_quan_sat"]
        if thuong_vong:
            ket_qua = self._tinh_chi_tieu_thuong_vong(ket_qua)
        return ket_qua

    @staticmethod
    def _tinh_chi_tieu_thuong_vong(ket_qua: pd.DataFrame) -> pd.DataFrame:
        """Tinh cac chi tieu thuong vong tren so vu tai nan."""
        mau_so = ket_qua["tong_so_vu"].where(ket_qua["tong_so_vu"] > 0)
        for cot, ten, he_so in [
            ("so_nguoi_bi_thuong", "so_nguoi_bi_thuong_moi_vu", 1),
            ("so_nguoi_tu_vong", "so_nguoi_tu_vong_tren_1000_vu", 1000),
        ]:
            du = ket_qua["so_quan_gio_thieu_" + cot].eq(0)
            ket_qua[ten] = (ket_qua["tong_" + cot] / mau_so * he_so).where(du)
        return ket_qua

    def thong_ke_theo_nhom(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so vu, so gio va so vu trung binh moi gio theo cac cot tuy chon."""
        if not isinstance(theo, list):
            raise LoiDuAnError("theo phai la danh sach ten cot")

        if len(theo) != len(set(theo)):
            raise LoiDuAnError("Danh sach cot phan nhom bi trung")

        df = self._gan_nhom_bao_cao()

        self._kiem_tra_cot_bat_buoc(df, theo)

        return self._tinh_thong_ke_nhom(df, theo, thuong_vong=True)

    def _thong_ke_o_kiem_soat(self) -> pd.DataFrame:
        """Tong hop so vu, so gio, so vu trung binh moi gio theo tung o kiem soat va nhom."""
        df = self._gan_nhom_bao_cao()

        cac_nhom = [self.nhom_goc] + list(self.nhom_bao_cao.keys())

        df = df[df["nhom"].isin(cac_nhom)]

        cac_cot = self.cot_kiem_soat + ["nhom"]

        self._kiem_tra_cot_bat_buoc(df, cac_cot)

        ket_qua = self._tinh_thong_ke_nhom(df, cac_cot)

        return ket_qua

    def doi_chieu_theo_o(self, nguong: int | None = None) -> pd.DataFrame:
        """So sanh tung nhom thoi tiet voi nhom kho trong tung o kiem soat."""
        if nguong is None:
            nguong = self.nguong

        if type(nguong) is not int or nguong < 1:
            raise LoiDuAnError("Nguong phai la so nguyen duong")

        df = self._thong_ke_o_kiem_soat()

        # Tach nhom gio kho.
        df_kho = df[df["nhom"] == self.nhom_goc][
            self.cot_kiem_soat + ["tong_so_vu", "so_gio_quan_sat"]
        ].rename(
            columns={"tong_so_vu": "tong_so_vu_kho", "so_gio_quan_sat": "so_gio_kho"}
        )

        # Lay cac nhom thoi tiet can so sanh.
        df_so_sanh = df[df["nhom"] != self.nhom_goc].copy()

        # Ghep voi nhom kho trong cung o kiem soat.
        ket_qua = df_so_sanh.merge(
            df_kho, on=self.cot_kiem_soat, how="inner", validate="many_to_one"
        )

        # Loc cac o du dieu kien.
        ket_qua = ket_qua[
            (ket_qua["so_gio_quan_sat"] >= nguong)
            & (ket_qua["so_gio_kho"] >= nguong)
            & (ket_qua["tong_so_vu_kho"] > 0)
        ].copy()

        # Tinh so vu ky vong.
        ket_qua["so_vu_ky_vong"] = (
            ket_qua["so_gio_quan_sat"]
            * ket_qua["tong_so_vu_kho"]
            / ket_qua["so_gio_kho"]
        )

        return ket_qua

    def _tong_hop_cac_o(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so vu thuc te, so vu ky vong va so gio quan sat."""

        cac_cot = ["nhom"] + theo

        ket_qua = (
            df.groupby(cac_cot, observed=True)
            .agg(
                tong_so_vu=("tong_so_vu", "sum"),
                tong_so_vu_ky_vong=("so_vu_ky_vong", "sum"),
                so_o=("nhom", "size"),
                so_gio_quan_sat=("so_gio_quan_sat", "sum"),
                so_gio_kho=("so_gio_kho", "sum"),
            )
            .reset_index()
        )

        return ket_qua

    def _tinh_chenh_phan_tram(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tinh phan tram chenh lech so vu thuc te so voi ky vong."""

        mau_so = df["tong_so_vu_ky_vong"].where(df["tong_so_vu_ky_vong"] > 0)

        df["chenh_phan_tram"] = (df["tong_so_vu"] / mau_so - 1) * 100

        return df

    def gop_cac_o(
        self, df: pd.DataFrame, theo: list[str] | None = None
    ) -> pd.DataFrame:
        """Tong hop cac o du dieu kien va tinh phan tram chenh lech."""
        if theo is None:
            theo = []

        if not isinstance(theo, list):
            raise LoiDuAnError("theo phai la danh sach ten cot")

        if len(theo) != len(set(theo)):
            raise LoiDuAnError("Danh sach cot phan nhom bi trung")

        for cot in theo:
            if cot not in self.cot_kiem_soat:
                raise LoiDuAnError(f"Cot {cot} khong hop le")

        ket_qua = self._tong_hop_cac_o(df, theo)
        ket_qua = self._tinh_chenh_phan_tram(ket_qua)

        # Bo sung nhom khong du du lieu khi khong phan tach them.
        if not theo:
            for nhom in self.nhom_bao_cao:
                if nhom not in ket_qua["nhom"].values:
                    dong_moi = pd.DataFrame(
                        [
                            {
                                "nhom": nhom,
                                "tong_so_vu": 0,
                                "tong_so_vu_ky_vong": 0,
                                "so_o": 0,
                                "so_gio_quan_sat": 0,
                                "so_gio_kho": 0,
                                "chenh_phan_tram": float("nan"),
                            }
                        ]
                    )

                    ket_qua = pd.concat([ket_qua, dong_moi], ignore_index=True)

        return ket_qua

    def tinh_chenh_lech_so_voi_gio_kho(
        self, theo: list[str] | None = None
    ) -> pd.DataFrame:
        """Tinh phan tram chenh lech so vu moi gio cua tung nhom thoi tiet so voi gio kho."""

        if theo is None:
            theo = []

        if not isinstance(theo, list):
            raise LoiDuAnError("theo phai la danh sach ten cot")

        if len(theo) != len(set(theo)):
            raise LoiDuAnError("Danh sach cot phan nhom bi trung")

        for cot in theo:
            if cot not in self.cot_kiem_soat:
                raise LoiDuAnError(f"Cot {cot} khong hop le")

        df = self.doi_chieu_theo_o()

        return self.gop_cac_o(df, theo)

    def dem_so_gio_du_dieu_kien(self) -> pd.DataFrame:
        """Dem so gio quan sat du dieu kien so sanh cua tung nhom thoi tiet."""

        df = self.doi_chieu_theo_o()

        ket_qua = self.gop_cac_o(df)

        return ket_qua[["nhom", "so_gio_quan_sat"]]

    def _luu_chenh_lech_vao_ket_qua(
        self, ket_qua: dict[str, object], df: pd.DataFrame, cac_cot: list[str]
    ) -> None:
        """Luu ket qua chenh lech tu DataFrame vao tu dien."""
        for i in range(len(df)):
            nhom = df["nhom"].iloc[i]
            khoa = nhom

            for cot in cac_cot:
                khoa += "_" + str(df[cot].iloc[i])

            khoa += "_chenh_phan_tram"

            chenh_lech = df["chenh_phan_tram"].iloc[i]
            ket_qua[khoa] = float(chenh_lech)

    def tong_hop_ket_qua_phan_tich(self) -> KetQuaPhanTich:
        """Tra loi cau hoi phan tich bang cac con so."""
        ket_qua = {}
        df_cac_o = self.doi_chieu_theo_o()

        # Chenh lech chung so voi gio kho.
        df_chung = self.gop_cac_o(df_cac_o)
        self._luu_chenh_lech_vao_ket_qua(ket_qua, df_chung, [])

        # Chenh lech theo khung gio.
        df_khung_gio = self.gop_cac_o(df_cac_o, ["khung_gio"])
        self._luu_chenh_lech_vao_ket_qua(ket_qua, df_khung_gio, ["khung_gio"])

        # Chenh lech theo loai ngay.
        df_loai_ngay = self.gop_cac_o(df_cac_o, ["loai_ngay"])
        self._luu_chenh_lech_vao_ket_qua(ket_qua, df_loai_ngay, ["loai_ngay"])

        # Chenh lech theo khung gio va loai ngay.
        df_ket_hop = self.gop_cac_o(df_cac_o, ["khung_gio", "loai_ngay"])
        self._luu_chenh_lech_vao_ket_qua(
            ket_qua, df_ket_hop, ["khung_gio", "loai_ngay"]
        )

        # So gio quan sat du dieu kien.
        df_so_gio = df_chung[["nhom", "so_gio_quan_sat"]]

        for i in range(len(df_so_gio)):
            nhom = df_so_gio["nhom"].iloc[i]
            so_gio = df_so_gio["so_gio_quan_sat"].iloc[i]

            ket_qua[nhom + "_so_gio_quan_sat"] = int(so_gio)

        # Giu du khoa ke ca khi mot nhom khong co o hop le.
        khung = list(self.cau_hinh["khung_gio"])
        loai = ["ngay_thuong", "cuoi_tuan"]
        cac_duoi = khung + loai + [f"{k}_{n}" for k in khung for n in loai]

        for nhom in self.nhom_bao_cao:
            for duoi in cac_duoi:
                ket_qua.setdefault(
                    f"{nhom}_{duoi}_chenh_phan_tram",
                    float("nan"),
                )

        # Xu ly gia tri NaN.
        for khoa, gia_tri in ket_qua.items():
            if pd.isna(gia_tri):
                ket_qua[khoa] = "Khong du du lieu"

        return KetQuaPhanTich(ket_qua)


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
    return TongHopThoiTiet(df, cau_hinh).thong_ke_theo_nhom(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien chua cac chi so tra loi cau hoi phan tich.
    """
    cau_hinh = CauHinh.tu_tep_yaml()["phan_tich"]
    ket_qua = TongHopThoiTiet(df, cau_hinh).tong_hop_ket_qua_phan_tich()

    return ket_qua.thanh_tu_dien()
