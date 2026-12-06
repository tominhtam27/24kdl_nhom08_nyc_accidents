"""Lam sach rieng tai nan, thoi tiet, sau do ghep theo quan va gio UTC."""
import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, CauHinhError, CotToanThieuError, ThieuCotError


class LamSachCoSo:
    """Dung chung cau hinh va bo dem cac thao tac lam sach."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khoi tao bo lam sach.

        Tham so:
            cau_hinh: cau hinh chung.
        Tra ve:
            None.
        """
        self.cau_hinh = cau_hinh
        self._dat_lai_thong_ke()

    def _dat_lai_thong_ke(self) -> None:
        self.thong_ke_xu_ly = {
            "gia_tri_thieu": 0,
            "ban_ghi_trung": 0,
            "kieu_sai": 0,
            "danh_muc_chuan_hoa": 0,
        }

    def _kiem_tra(self, df: pd.DataFrame, ten_cot: list[str]) -> None:
        if df.empty:
            raise BangRongError("Bang dau vao rong")
        for ten in ten_cot:
            if ten not in df:
                raise ThieuCotError(f"Thieu cot {ten}")
            if df[ten].isna().all():
                raise CotToanThieuError(f"Cot {ten} toan thieu")

    def _bo_trung(self, df: pd.DataFrame, ten_cot: list[str] | None = None) -> pd.DataFrame:
        sau = df.drop_duplicates(subset=ten_cot).copy()
        self.thong_ke_xu_ly["ban_ghi_trung"] += len(df) - len(sau)
        return sau

    def _so(self, cot: pd.Series, khong_am: bool = False) -> pd.Series:
        """Dem moi o chuoi can chuyen kieu hoac gia tri so khong hop le mot lan."""
        gia_tri_so = pd.to_numeric(cot, errors="coerce")
        gia_tri_so = gia_tri_so.replace([np.inf, -np.inf], np.nan)
        if khong_am:
            gia_tri_so = gia_tri_so.mask(gia_tri_so < 0)
        sai = cot.notna() & gia_tri_so.isna()
        if not pd.api.types.is_numeric_dtype(cot):
            la_chuoi = cot.map(lambda gia_tri: isinstance(gia_tri, str))
            sai = sai | la_chuoi
        self.thong_ke_xu_ly["kieu_sai"] += int(sai.sum())
        return gia_tri_so

    def _danh_muc(self, cot: pd.Series) -> pd.Series:
        """Chuan hoa chuoi va dem moi o thay doi mot lan."""
        danh_muc = self._chuan_chuoi(cot)
        thay_doi = cot.notna() & (danh_muc.isna() | cot.ne(danh_muc))
        self.thong_ke_xu_ly["danh_muc_chuan_hoa"] += int(thay_doi.sum())
        return danh_muc

    def _chuan_chuoi(self, cot: pd.Series) -> pd.Series:
        danh_muc = cot.astype("string").str.strip().str.upper()
        danh_muc = danh_muc.str.replace(r"\s+", " ", regex=True)
        return danh_muc.replace("", pd.NA)

    def _dem_sai_mien(self, cot: pd.Series, sai: pd.Series) -> None:
        # Chuoi da duoc dem trong _so, khong dem lai khi sai mien.
        if not pd.api.types.is_numeric_dtype(cot):
            sai = sai & ~cot.map(lambda gia_tri: isinstance(gia_tri, str))
        self.thong_ke_xu_ly["kieu_sai"] += int(sai.sum())

    def _utc(self, gio: pd.Series) -> pd.Series:
        """Chuyen gio dia phuong cua tai nan sang gio UTC."""
        gio = gio.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
        return gio.dt.tz_convert("UTC").dt.floor("h")


class LamSachTaiNan(LamSachCoSo):
    """Chuan hoa ban ghi tai nan, giu lai cac vu khong du khoa ghep."""

    def _thoi_gian(self, df: pd.DataFrame) -> None:
        """Giu thoi gian dia phuong va tao khoa gio UTC de ghep."""
        cot_ngay = self.cau_hinh["nap.cot_ngay"]
        cot_gio = self.cau_hinh["nap.cot_gio"]
        ngay = df[cot_ngay].astype("string")
        gio = df[cot_gio].astype("string")
        thoi_gian = pd.to_datetime(ngay + " " + gio, format="%m/%d/%Y %H:%M", errors="coerce")
        df["thoi_gian_dia_phuong"] = thoi_gian
        df["gio_utc"] = self._utc(thoi_gian)
        sai = ngay.notna() & gio.notna() & df["gio_utc"].isna()
        self.thong_ke_xu_ly["kieu_sai"] += int(sai.sum())
        logging.info("Tai nan: %d cap ngay gio khong hop le", int(sai.sum()))
        thieu_ngay_gio = ngay.isna() | gio.isna()
        logging.info("Tai nan: %d dong thieu ngay hoac gio", int(thieu_ngay_gio.sum()))

    def _quan(self, df: pd.DataFrame) -> None:
        """Chuan hoa quan va dem moi o thay doi mot lan."""
        cot = self.cau_hinh["xu_ly_quan.cot_quan"]
        quan = self._chuan_chuoi(df[cot])
        hop_le = quan.isin(self.cau_hinh["thoi_tiet.diem_do"])
        quan = quan.where(hop_le)
        thay_doi = df[cot].notna() & (quan.isna() | df[cot].ne(quan))
        self.thong_ke_xu_ly["danh_muc_chuan_hoa"] += int(thay_doi.sum())
        df[cot] = quan

    def _toa_do(self, df: pd.DataFrame) -> None:
        """Kiem tra toa do, khong xoa ban ghi tai nan."""
        pham_vi = self.cau_hinh["xu_ly_quan.pham_vi_toa_do"]
        cot_vi_do, cot_kinh_do = self.cau_hinh["xu_ly_quan.cot_toa_do"]
        gioi_han = [
            (cot_vi_do, pham_vi["vi_do_min"], pham_vi["vi_do_max"]),
            (cot_kinh_do, pham_vi["kinh_do_min"], pham_vi["kinh_do_max"])
        ]
        for cot, gia_tri_min, gia_tri_max in gioi_han:
            if cot not in df:
                df[cot] = np.nan
                continue
            gia_tri_so = self._so(df[cot])
            trong_pham_vi = gia_tri_so.between(gia_tri_min, gia_tri_max)
            sai = gia_tri_so.notna() & ~trong_pham_vi
            self._dem_sai_mien(df[cot], sai)
            df[cot] = gia_tri_so.mask(sai)
            logging.info("Tai nan: %s ngoai pham vi=%d", cot, int(sai.sum()))
        df["thieu_toa_do"] = df[[cot_vi_do, cot_kinh_do]].isna().any(axis=1)
        if "LOCATION" in df:
            df.loc[df["thieu_toa_do"], "LOCATION"] = pd.NA
        if not self.cau_hinh["xu_ly_quan.giu_quan_hop_le_khi_thieu_toa_do"]:
            df.loc[df["thieu_toa_do"], self.cau_hinh["xu_ly_quan.cot_quan"]] = pd.NA

    def _doc_ranh_gioi_quan(self) -> gpd.GeoDataFrame:
        """Doc va chuan hoa ranh gioi hanh chinh NYC."""
        goc_du_an = Path(__file__).resolve().parents[2]
        cau_hinh = self.cau_hinh["xu_ly_quan.ranh_gioi_quan"]
        duong_dan = goc_du_an / self.cau_hinh["duong_dan.external"] / cau_hinh["tep"]
        if not duong_dan.is_file():
            raise CauHinhError(f"Khong tim thay tep ranh gioi: {duong_dan}")
        ranh_gioi = gpd.read_file(duong_dan)
        cot_quan = cau_hinh["cot_ten_quan"]
        if cot_quan not in ranh_gioi or ranh_gioi.crs is None:
            raise CauHinhError("Ranh gioi thieu cot ten quan hoac he toa do")
        ranh_gioi = ranh_gioi[[cot_quan, "geometry"]].copy()
        ranh_gioi[cot_quan] = ranh_gioi[cot_quan].astype("string").str.strip().str.upper()
        if set(ranh_gioi[cot_quan]) != set(self.cau_hinh["thoi_tiet.diem_do"]):
            raise CauHinhError("Ranh gioi khong du ten cac quan NYC")
        if not ranh_gioi.is_valid.all() or ranh_gioi.is_empty.any():
            raise CauHinhError("Hinh hoc ranh gioi khong hop le")
        return ranh_gioi.rename(columns={cot_quan: "quan_suy"}).to_crs("EPSG:4326")

    def _xac_dinh_quan(self, toa_do: pd.DataFrame) -> np.ndarray:
        """Tim quan chua diem; bo qua diem khong co ket qua duy nhat."""
        ranh_gioi = self._doc_ranh_gioi_quan()
        cot_vi_do, cot_kinh_do = self.cau_hinh["xu_ly_quan.cot_toa_do"]
        toa_do = toa_do.reset_index(drop=True)
        cac_diem = gpd.GeoDataFrame(
            toa_do, geometry=gpd.points_from_xy(toa_do[cot_kinh_do], toa_do[cot_vi_do]),
            crs="EPSG:4326")
        ket_qua = gpd.sjoin(cac_diem, ranh_gioi, how="left", predicate="within")
        trung = ket_qua.index.duplicated(keep=False)
        quan = ket_qua.loc[~trung, "quan_suy"]
        return quan.reindex(cac_diem.index).to_numpy()

    def _suy_quan(self, df: pd.DataFrame) -> None:
        """Khoi phuc quan thieu dua tren ranh gioi hanh chinh."""
        cau_hinh = self.cau_hinh["xu_ly_quan"]
        cot_quan = cau_hinh["cot_quan"]
        df["quan_suy_tu_toa_do"] = False
        if not cau_hinh["suy_quan_tu_toa_do_khi_thieu_quan"]:
            return
        can_suy = df[cot_quan].isna() & ~df["thieu_toa_do"]
        if can_suy.any():
            toa_do = df.loc[can_suy, cau_hinh["cot_toa_do"]]
            df.loc[can_suy, cot_quan] = self._xac_dinh_quan(toa_do)
        da_suy = can_suy & df[cot_quan].notna()
        df["quan_suy_tu_toa_do"] = da_suy
        so_suy = int(da_suy.sum())
        self.thong_ke_xu_ly["gia_tri_thieu"] += so_suy
        logging.info("Tai nan: suy quan=%d, con thieu=%d", so_suy, df[cot_quan].isna().sum())

    def _thuong_vong(self, df: pd.DataFrame) -> None:
        for ten_cot in df.columns:
            if ten_cot.startswith("NUMBER OF "):
                gia_tri_so = self._so(df[ten_cot], khong_am=True)
                khong_hop_le = gia_tri_so.notna() & gia_tri_so.mod(1).ne(0)
                self._dem_sai_mien(df[ten_cot], khong_hop_le)
                df[ten_cot] = gia_tri_so.mask(khong_hop_le).astype("Int64")

    def _kiem_tra_tong(self, df: pd.DataFrame) -> None:
        """Khoi phuc tong thieu khi du thanh phan; danh dau tong sai lech."""
        for loai, ten in [("INJURED", "bi_thuong"), ("KILLED", "tu_vong")]:
            cot_tong = f"NUMBER OF PERSONS {loai}"
            cac_cot = [f"NUMBER OF {nhom} {loai}"
                       for nhom in ("PEDESTRIANS", "CYCLIST", "MOTORIST")]
            if not all(cot in df for cot in [cot_tong] + cac_cot):
                continue
            tong = df[cac_cot].sum(axis=1, min_count=3)
            thieu = df[cot_tong].isna() & tong.notna()
            sai = df[cot_tong].notna() & tong.notna() & df[cot_tong].ne(tong)
            df[cot_tong] = df[cot_tong].fillna(tong)
            df[f"sai_lech_so_nguoi_{ten}"] = sai.fillna(False)
            self.thong_ke_xu_ly["gia_tri_thieu"] += int(thieu.sum())
            logging.info("%s: khoi phuc=%d, sai lech=%d", ten, thieu.sum(), sai.sum())

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach tai nan.

        Tham so:
            df: bang tai nan goc.
        Tra ve:
            Bang moi co quan da chuan hoa va gio_utc.
        Ngoai le:
            ThieuCotError, BangRongError, CotToanThieuError.
        """
        self._dat_lai_thong_ke()
        logging.info("Tai nan: bat dau, vao=%d", len(df))
        bang_sach = self._chuan_bi(df)
        self._thoi_gian(bang_sach)
        self._quan(bang_sach)
        self._toa_do(bang_sach)
        self._suy_quan(bang_sach)
        self._thuong_vong(bang_sach)
        self._kiem_tra_tong(bang_sach)
        self._danh_muc_tai_nan(bang_sach)
        logging.info("Tai nan: ra=%d, loai trung=%d", len(bang_sach), len(df)-len(bang_sach))
        return bang_sach

    def _danh_muc_tai_nan(self, bang_sach: pd.DataFrame) -> None:
        for ten_cot in bang_sach.columns:
            if ten_cot.startswith(("VEHICLE TYPE CODE", "CONTRIBUTING FACTOR VEHICLE")):
                bang_sach[ten_cot] = self._danh_muc(bang_sach[ten_cot])

    def _chuan_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        self._kiem_tra(df, [self.cau_hinh["nap.cot_ngay"], self.cau_hinh["nap.cot_gio"]])
        if self.cau_hinh["nap.cot_quan"] not in df:
            raise ThieuCotError("Thieu cot quan")
        for cot in ["NUMBER OF PERSONS INJURED", "NUMBER OF PERSONS KILLED"]:
            if cot not in df:
                raise ThieuCotError(f"Thieu cot {cot}")
        # Dem dong trung hoan toan, sau do dem ma trung tren bang con lai.
        bang_sach = self._bo_trung(df).reset_index(drop=True)
        if "COLLISION_ID" in bang_sach:
            bi_trung = bang_sach["COLLISION_ID"].notna() & bang_sach["COLLISION_ID"].duplicated()
            self.thong_ke_xu_ly["ban_ghi_trung"] += int(bi_trung.sum())
            bang_sach = bang_sach.loc[~bi_trung].copy()
        return self._doi_ten_cot(bang_sach)

    def _doi_ten_cot(self, df: pd.DataFrame) -> pd.DataFrame:
        """Doi ten ba cot theo cau hinh, khong sua bang dau vao."""
        nap = self.cau_hinh["nap"]
        quan = self.cau_hinh["xu_ly_quan"]
        vi_do, kinh_do = quan["cot_toa_do"]
        anh_xa = {nap["cot_quan"]: quan["cot_quan"],
                  nap["cot_vi_do"]: vi_do, nap["cot_kinh_do"]: kinh_do}
        for goc, dich in anh_xa.items():
            if goc != dich and dich in df:
                raise CauHinhError(f"Cot dich {dich} da ton tai")
        return df.rename(columns=anh_xa)


class LamSachThoiTiet(LamSachCoSo):
    """Lam sach lich thoi tiet day du truoc khi phan loai va ghep."""

    def _doi_ten(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.rename(columns={"quan_chuan": "borough", "temperature_2m": "nhiet_do",
                                  "rain": "luong_mua", "snowfall": "tuyet",
                                  "wind_speed_10m": "toc_do_gio",
                                  "cloud_cover": "do_che_phu_may"})

    def _trung_binh(self, df: pd.DataFrame) -> pd.DataFrame:
        cau_hinh = self.cau_hinh["xu_ly_quan.thoi_tiet_cho_quan_khong_xac_dinh"]
        ten_cot = cau_hinh["cot_lay_trung_binh"]
        toi_thieu = cau_hinh["so_quan_hop_le_toi_thieu_moi_bien"]
        if type(toi_thieu) is not int or not 1 <= toi_thieu <= len(self.cau_hinh["thoi_tiet.diem_do"]):
            raise CauHinhError("So quan hop le toi thieu khong hop le")
        nhom = df.groupby("gio_utc")[ten_cot]
        trung_binh = nhom.mean()
        du_quan = nhom.count() >= toi_thieu
        trung_binh = trung_binh.where(du_quan)
        trung_binh = trung_binh.reset_index()
        trung_binh["borough"] = cau_hinh["nhan_nguon"]
        return pd.concat([df, trung_binh], ignore_index=True)

    def _lich_su(self, df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
        cau_hinh = self.cau_hinh["phan_loai_thoi_tiet"]
        mua = df[cau_hinh["cot_mua_mm_trong_gio"]]
        tuyet = df[cau_hinh["cot_tuyet_cm_trong_gio"]]
        co_mua = mua.gt(0)
        if cau_hinh["sau_mua"]["tinh_ca_tuyet"]:
            co_mua = co_mua | tuyet.gt(0)
        co_mua = co_mua.fillna(False)
        troi_kho = (mua.eq(0) & tuyet.eq(0)).fillna(False)
        truoc_do_co_mua = pd.Series(False, index=df.index)
        lich_su_kho = pd.Series(True, index=df.index)
        nhom = df.groupby("borough")
        so_gio_nhin_lai = cau_hinh["sau_mua"]["so_gio_nhin_lai"]
        for so_gio in range(1, so_gio_nhin_lai + 1):
            gio_truoc = nhom["gio_utc"].shift(so_gio)
            lien_tuc = df["gio_utc"] - gio_truoc == pd.Timedelta(hours=so_gio)
            mua_truoc = co_mua.groupby(df["borough"]).shift(so_gio, fill_value=False)
            kho_truoc = troi_kho.groupby(df["borough"]).shift(so_gio, fill_value=False)
            truoc_do_co_mua = truoc_do_co_mua | (mua_truoc & lien_tuc)
            lich_su_kho = lich_su_kho & kho_truoc & lien_tuc
        return truoc_do_co_mua, lich_su_kho

    def _phan_loai(self, df: pd.DataFrame) -> pd.DataFrame:
        cau_hinh = self.cau_hinh["phan_loai_thoi_tiet"]
        df = df.sort_values(["borough", "gio_utc"]).reset_index(drop=True)
        mua = df[cau_hinh["cot_mua_mm_trong_gio"]]
        tuyet = df[cau_hinh["cot_tuyet_cm_trong_gio"]]
        truoc_do_co_mua, lich_su_kho = self._lich_su(df)
        troi_kho = mua.eq(0) & tuyet.eq(0)
        dieu_kien = {"Tuyet_Bang": tuyet.gt(cau_hinh["tuyet_bang"]["tuyet_lon_hon_cm"])}
        for nhan, ten in [("Mua_lon", "mua_lon"), ("Mua_vua", "mua_vua"),
                         ("Mua_nhe", "mua_nhe")]:
            nguong = cau_hinh[ten]["mua_lon_hon_mm"]
            dieu_kien[nhan] = tuyet.eq(0) & mua.gt(nguong)
        dieu_kien["Sau_mua"] = troi_kho & truoc_do_co_mua
        if not cau_hinh["kho_rao"]["yeu_cau_du_lich_su_kho"]:
            lich_su_kho = True
        dieu_kien["Kho_rao"] = troi_kho & lich_su_kho
        cac_nhan = cau_hinh["thu_tu"]
        cac_dieu_kien = [dieu_kien[nhan].fillna(False).to_numpy(dtype=bool) for nhan in cac_nhan]
        df[cau_hinh["cot_ket_qua"]] = np.select(
            cac_dieu_kien, cac_nhan, default=cau_hinh["nhan_khi_thieu_can_cu"]
        )
        return df

    def _kiem_tra_so(self, bang_sach: pd.DataFrame) -> None:
        """Chuan hoa cac bien so thoi tiet."""
        cac_cot_so = [
            "weather_code", "nhiet_do", "precipitation", "luong_mua",
            "tuyet", "toc_do_gio", "do_che_phu_may",
        ]
        may_goc = bang_sach.get("do_che_phu_may")
        for ten_cot in cac_cot_so:
            if ten_cot not in bang_sach:
                continue
            khong_am = (ten_cot != "nhiet_do"
                        and self.cau_hinh["phan_loai_thoi_tiet.gia_tri_am_la_thieu"])
            bang_sach[ten_cot] = self._so(bang_sach[ten_cot], khong_am=khong_am)
        if "do_che_phu_may" in bang_sach:
            may = bang_sach["do_che_phu_may"]
            sai = may.notna() & ~may.between(0, 100)
            self._dem_sai_mien(may_goc, sai)
            bang_sach.loc[sai, "do_che_phu_may"] = np.nan

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach va phan loai lich thoi tiet.

        Tham so:
            df: bang Open-Meteo theo gio.
        Tra ve:
            Bang sach gom cac quan va trung binh NYC.
        Ngoai le:
            ThieuCotError, BangRongError, CotToanThieuError.
        """
        self._dat_lai_thong_ke()
        logging.info("Thoi tiet: bat dau, vao=%d", len(df))
        ten_cot = ["time", "quan_chuan", *self.cau_hinh["thoi_tiet.bien_theo_gio"]]
        self._kiem_tra(df, ten_cot)
        bang_sach = self._doi_ten(self._bo_trung(df))
        bang_sach["borough"] = self._danh_muc(bang_sach["borough"])
        self._gio_thoi_tiet(bang_sach)
        self._kiem_tra_so(bang_sach)
        bang_sach = self._loc_thoi_tiet(bang_sach)
        so_dong_sach = len(bang_sach)
        bang_sach = self._trung_binh(bang_sach)
        logging.info("Thoi tiet: loai=%d, bo sung=%d, ra=%d",
                     len(df) - so_dong_sach, len(bang_sach) - so_dong_sach, len(bang_sach))
        return self._phan_loai(bang_sach)

    def _gio_thoi_tiet(self, bang_sach: pd.DataFrame) -> None:
        thoi_gian = bang_sach["time"]
        gia_tri_so = pd.to_numeric(thoi_gian, errors="coerce")
        la_so = gia_tri_so.notna()
        tu, den = self._pham_vi_utc()
        gia_tri_so = gia_tri_so.where(gia_tri_so.ge(tu.timestamp())
                                      & gia_tri_so.lt(den.timestamp()))
        gio_utc = pd.to_datetime(gia_tri_so, unit="s", errors="coerce", utc=True)
        if (~la_so & thoi_gian.notna()).any():
            gio_chuoi = pd.to_datetime(thoi_gian[~la_so], errors="coerce", utc=True)
            gio_utc.loc[~la_so] = gio_chuoi
        dung_gio = gio_utc.eq(gio_utc.dt.floor("h"))
        trong_pham_vi = gio_utc.ge(tu) & gio_utc.lt(den)
        bang_sach["gio_utc"] = gio_utc.where(dung_gio & trong_pham_vi)
        sai = thoi_gian.notna() & bang_sach["gio_utc"].isna()
        self.thong_ke_xu_ly["kieu_sai"] += int(sai.sum())

    def _pham_vi_utc(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        """Doi khoang ngay dia phuong sang khoang UTC nua mo."""
        pham_vi = self.cau_hinh["thoi_tiet.pham_vi"]
        mui_gio = self.cau_hinh["thoi_tiet.mui_gio_phan_tich"]
        tu = pd.Timestamp(pham_vi["tu_ngay"])
        den = pd.Timestamp(pham_vi["den_ngay"]) + pd.Timedelta(days=1)
        return tu.tz_localize(mui_gio).tz_convert("UTC"), den.tz_localize(mui_gio).tz_convert("UTC")

    def _loc_thoi_tiet(self, bang_sach: pd.DataFrame) -> pd.DataFrame:
        dung_gio = bang_sach["gio_utc"].notna()
        dung_quan = bang_sach["borough"].isin(self.cau_hinh["thoi_tiet.diem_do"])
        hop_le = dung_gio & dung_quan
        logging.info("Thoi tiet: loai khoa khong hop le=%d", int((~hop_le).sum()))
        bang_sach = bang_sach.loc[hop_le]
        bang_sach = self._bo_trung(bang_sach, ["borough", "gio_utc"])
        if bang_sach.empty:
            raise BangRongError("Khong con ban ghi thoi tiet hop le")
        return bang_sach.drop(columns="time")


class GhepDuLieu:
    """Ghep trai tai nan voi lich thoi tiet da lam sach."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Nhan cau hinh ghep."""
        self.cau_hinh = cau_hinh

    def _nguon_thoi_tiet(self, df: pd.DataFrame) -> pd.Series:
        """Dung quan da lam sach, neu thieu thi lay trung binh NYC."""
        cau_hinh = self.cau_hinh["xu_ly_quan"]
        quan = df[cau_hinh["cot_quan"]]
        trung_binh = cau_hinh["thoi_tiet_cho_quan_khong_xac_dinh"]["nhan_nguon"]
        return quan.where(quan.isin(self.cau_hinh["thoi_tiet.diem_do"]), trung_binh)

    def xu_ly(self, tai_nan: pd.DataFrame, thoi_tiet: pd.DataFrame) -> pd.DataFrame:
        """Ghep theo quan va gio UTC, khong loai tai nan.

        Tham so:
            tai_nan: bang tai nan sach.
            thoi_tiet: lich thoi tiet sach.
        Tra ve:
            Bang tai nan kem thoi tiet va trang thai ghep.
        """
        bang_tai_nan = tai_nan.assign(nguon_thoi_tiet=self._nguon_thoi_tiet(tai_nan))
        bang_thoi_tiet = thoi_tiet.rename(columns={"borough": "nguon_thoi_tiet"})
        self._kiem_tra_ghep(bang_tai_nan, bang_thoi_tiet)
        bang_sach = bang_tai_nan.merge(
            bang_thoi_tiet, on=["nguon_thoi_tiet", "gio_utc"], how="left",
            validate="many_to_one", indicator=True)
        ten_cot = self.cau_hinh["phan_loai_thoi_tiet.cot_ket_qua"]
        bang_sach[ten_cot] = bang_sach[ten_cot].fillna(
            self.cau_hinh["phan_loai_thoi_tiet.nhan_khi_thieu_can_cu"])
        logging.info("Ghep: %d dong khong khop", int(bang_sach["_merge"].eq("left_only").sum()))
        return bang_sach


    def _kiem_tra_ghep(self, tai_nan: pd.DataFrame, thoi_tiet: pd.DataFrame) -> None:
        khoa = ["nguon_thoi_tiet", "gio_utc"]
        trung = tai_nan.columns.intersection(thoi_tiet.columns).difference(khoa)
        if not trung.empty:
            raise CauHinhError(f"Trung ten cot khi ghep: {trung.tolist()}")
        if "_merge" in tai_nan or "_merge" in thoi_tiet:
            raise CauHinhError("Cot _merge da ton tai truoc khi ghep")


class TaoBangPhanTich:
    """Tao bang tong hop theo quan va gio UTC."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Nhan cau hinh phan tich."""
        self.cau_hinh = cau_hinh["phan_tich"]
        self.cac_quan = cau_hinh["thoi_tiet.diem_do"]
        self.mui_gio = cau_hinh["thoi_tiet.mui_gio_phan_tich"]
        self.cot_quan = cau_hinh["xu_ly_quan.cot_quan"]
        self.pham_vi = cau_hinh["thoi_tiet.pham_vi"]

    def _mua(self, thang: pd.Series) -> pd.Series:
        """Xac dinh mua theo thang dia phuong."""
        ket_qua = pd.Series(pd.NA, index=thang.index, dtype="string")
        for ten, cac_thang in self.cau_hinh["mua"].items():
            ket_qua.loc[thang.isin(cac_thang)] = ten
        return ket_qua

    def _loai_ngay(self, thu: pd.Series) -> pd.Series:
        """Phan loai ngay thuong va cuoi tuan."""
        cuoi_tuan = thu.isin(self.cau_hinh["cuoi_tuan"])
        return pd.Series(
            np.where(cuoi_tuan, "cuoi_tuan", "ngay_thuong"),
            index=thu.index
        )

    def _khung_gio(self, gio: pd.Series) -> pd.Series:
        """Phan loai khung gio theo cau hinh."""
        ket_qua = pd.Series(pd.NA, index=gio.index, dtype="string")

        for ten, khoang in self.cau_hinh["khung_gio"].items():
            tu_gio = khoang["tu_gio"]
            den_gio = khoang["den_gio"]

            if tu_gio <= den_gio:
                dieu_kien = gio.ge(tu_gio) & gio.le(den_gio)
            else:
                dieu_kien = gio.ge(tu_gio) | gio.le(den_gio)

            ket_qua.loc[dieu_kien] = ten

        return ket_qua

    def _dac_trung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tao dac trung tu thoi gian dia phuong."""
        df["gio_local"] = df["gio_utc"].dt.tz_convert(self.mui_gio).dt.tz_localize(None)
        thoi_gian = df["gio_local"]

        df["nam"] = thoi_gian.dt.year
        df["mua"] = self._mua(thoi_gian.dt.month)
        df["loai_ngay"] = self._loai_ngay(thoi_gian.dt.day_of_week)
        df["khung_gio"] = self._khung_gio(thoi_gian.dt.hour)

        return df

    def _tong_hop(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tong hop so vu va thuong vong theo quan va gio."""
        return df.groupby([self.cot_quan, "gio_utc"]).agg(
            so_vu=("COLLISION_ID", "size"),
            so_nguoi_bi_thuong=("NUMBER OF PERSONS INJURED", lambda cot: cot.sum(min_count=1)),
            so_nguoi_tu_vong=("NUMBER OF PERSONS KILLED", lambda cot: cot.sum(min_count=1))
        ).reset_index()

    def _khung_quan_sat(self, thoi_tiet: pd.DataFrame) -> pd.DataFrame:
        """Giu cac quan thuc trong pham vi ngay dia phuong da cau hinh."""
        gio = thoi_tiet["gio_utc"].dt.tz_convert(self.mui_gio).dt.tz_localize(None)
        tu_ngay = pd.Timestamp(self.pham_vi["tu_ngay"])
        den_ngay = pd.Timestamp(self.pham_vi["den_ngay"]) + pd.Timedelta(days=1)
        hop_le = thoi_tiet["borough"].isin(self.cac_quan) & gio.ge(tu_ngay) & gio.lt(den_ngay)
        bang = thoi_tiet.loc[hop_le, ["borough", "gio_utc", "nhom_thoi_tiet"]].copy()
        if bang.empty:
            raise BangRongError("Khong co gio thoi tiet trong pham vi phan tich")
        if bang.duplicated(["borough", "gio_utc"]).any():
            raise CauHinhError("Trung khoa quan - gio trong bang thoi tiet")
        return bang.rename(columns={"borough": self.cot_quan})

    def _ghep_thoi_tiet(self, tong_hop: pd.DataFrame, thoi_tiet: pd.DataFrame) -> pd.DataFrame:
        """Bo sung 0 chi cho quan - gio khong co ban ghi tai nan khop."""
        bang = thoi_tiet.merge(tong_hop, on=[self.cot_quan, "gio_utc"], how="left",
                               validate="one_to_one", indicator=True)
        khong_vu = bang["_merge"].eq("left_only")
        cac_cot = ["so_vu", "so_nguoi_bi_thuong", "so_nguoi_tu_vong"]
        bang.loc[khong_vu, cac_cot] = 0
        bang[cac_cot] = bang[cac_cot].astype("Int64")
        logging.info("Phan tich: bo sung %d quan-gio khong co vu ghi nhan", khong_vu.sum())
        return bang.drop(columns="_merge")

    def _kiem_tra_cot(self, df: pd.DataFrame, cac_cot: list[str]) -> None:
        for ten in cac_cot:
            if ten not in df:
                raise ThieuCotError(f"Thieu cot {ten}")

    def xu_ly(self, df: pd.DataFrame, thoi_tiet: pd.DataFrame) -> pd.DataFrame:
        """Tao bang quan - gio trong pham vi quan sat da xac nhan.

        Tham so:
            df: bang tai nan da ghep voi thoi tiet.
            thoi_tiet: lich thoi tiet sach day du.
        Tra ve:
            Bang tong hop 10 cot, gom ca quan - gio khong co vu ghi nhan.
        Ngoai le:
            BangRongError, ThieuCotError, CauHinhError.
        """
        self._kiem_tra_cot(df, [self.cot_quan, "gio_utc", "COLLISION_ID", "_merge",
                                "NUMBER OF PERSONS INJURED", "NUMBER OF PERSONS KILLED"])
        self._kiem_tra_cot(thoi_tiet, ["borough", "gio_utc", "nhom_thoi_tiet"])
        khung = self._khung_quan_sat(thoi_tiet)
        hop_le = df[self.cot_quan].isin(self.cac_quan) & df["gio_utc"].notna()
        tong_hop = self._tong_hop(df.loc[hop_le])
        bang = self._ghep_thoi_tiet(tong_hop, khung)
        ket_qua = self._dac_trung(bang)
        cac_cot = ["gio_utc", "gio_local", self.cot_quan, "nam", "mua", "loai_ngay",
                   "khung_gio", "nhom_thoi_tiet", "so_vu", "so_nguoi_bi_thuong",
                   "so_nguoi_tu_vong"]
        logging.info("Phan tich: vao=%d, loai=%d, ra=%d", len(df),
                     len(df) - int(bang["so_vu"].sum()), len(bang))
        return (ket_qua[cac_cot].sort_values(["gio_utc", self.cot_quan])
                .drop(columns=self.cot_quan).reset_index(drop=True))


class LamSachDuLieu:
    """Dieu phoi hai bo lam sach va bo ghep."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khoi tao cac thanh phan tu cau hinh chung."""
        self.cau_hinh = cau_hinh
        self.tai_nan = LamSachTaiNan(cau_hinh)
        self.thoi_tiet = LamSachThoiTiet(cau_hinh)
        self.ghep = GhepDuLieu(cau_hinh)
        self._thoi_tiet_sach: pd.DataFrame | None = None

    @property
    def thoi_tiet_sach(self) -> pd.DataFrame:
        """Tra ve lich thoi tiet sach cua lan xu ly gan nhat.

        Tra ve:
            Bang thoi tiet sach.
        Ngoai le:
            BangRongError: khi chua xu ly thoi tiet.
        """
        if self._thoi_tiet_sach is None:
            raise BangRongError("Chua co bang thoi tiet sach")
        return self._thoi_tiet_sach.copy()

    def _tach(self, df: pd.DataFrame, ten: str) -> pd.DataFrame:
        ten_tep = self.cau_hinh[f"nguon_du_lieu.{ten}"]
        if ten_tep not in df.index.get_level_values("nguon"):
            raise ThieuCotError(f"Thieu nguon {ten_tep}")
        bang = df.xs(ten_tep, level="nguon")
        ten_cot = ["time", "quan_chuan", *self.cau_hinh["thoi_tiet.bien_theo_gio"]]
        if ten == "thoi_tiet":
            return bang.loc[:, bang.columns.isin(ten_cot)]
        return bang.loc[:, ~bang.columns.isin(ten_cot)]

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach tung nguon, sau do ghep neu co ca hai.

        Tham so:
            df: bang do nap_du_lieu tra ve.
        Tra ve:
            Bang sach moi.
        Ngoai le:
            BangRongError, ThieuCotError, CotToanThieuError.
        """
        self._thoi_tiet_sach = None
        if df.empty:
            raise BangRongError("Bang dau vao rong")
        self.tai_nan._dat_lai_thong_ke()
        self.thoi_tiet._dat_lai_thong_ke()
        if "nguon" in df.index.names:
            bang_tai_nan = self.tai_nan.xu_ly(self._tach(df, "tai_nan"))
            bang_thoi_tiet = self.thoi_tiet.xu_ly(self._tach(df, "thoi_tiet"))
            bang_sach = self.ghep.xu_ly(bang_tai_nan, bang_thoi_tiet)
            self._thoi_tiet_sach = bang_thoi_tiet
        elif "quan_chuan" in df:
            bang_sach = self.thoi_tiet.xu_ly(df)
            self._thoi_tiet_sach = bang_sach
        else:
            bang_sach = self.tai_nan.xu_ly(df)
        bang_sach.attrs["thong_ke_lam_sach"] = self._tong_thong_ke()
        logging.info("Lam sach: %s", bang_sach.attrs["thong_ke_lam_sach"])
        return bang_sach

    def _tong_thong_ke(self) -> dict[str, int]:
        tai_nan = self.tai_nan.thong_ke_xu_ly
        thoi_tiet = self.thoi_tiet.thong_ke_xu_ly
        return {khoa: int(tai_nan[khoa] + thoi_tiet[khoa]) for khoa in tai_nan}

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Tra ve so thao tac thuc te, tinh lai neu mat metadata.

        Tham so:
            truoc: bang tho.
            sau: bang sach.
        Tra ve:
            Tu dien bon khoa thong ke.
        """
        thong_ke_xu_ly = sau.attrs.get("thong_ke_lam_sach")
        if thong_ke_xu_ly is None:
            thong_ke_xu_ly = self.xu_ly(truoc).attrs["thong_ke_lam_sach"]
        return dict(thong_ke_xu_ly)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang tho ma khong sua dau vao.

    Tham so:
        df: bang do nap_du_lieu tra ve.
    Tra ve:
        Bang sach moi.
    Ngoai le:
        BangRongError, ThieuCotError, CotToanThieuError.
    """
    return LamSachDuLieu(CauHinh.tu_tep_yaml()).xu_ly(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem cac o va dong da xu ly.

    Tham so:
        truoc: bang tho.
        sau: bang sach.
    Tra ve:
        Tu dien dung bon khoa theo de bai.
    """
    return LamSachDuLieu(CauHinh.tu_tep_yaml()).thong_ke(truoc, sau)


def tao_bang_phan_tich(df: pd.DataFrame, thoi_tiet: pd.DataFrame) -> pd.DataFrame:
    """Tao bang tong hop phuc vu phan tich.

    Tham so:
        df: bang tai nan da ghep voi thoi tiet.
        thoi_tiet: lich thoi tiet sach day du.
    Tra ve:
        Bang tong hop theo quan va gio UTC.
    Ngoai le:
        BangRongError, ThieuCotError.
    """
    return TaoBangPhanTich(CauHinh.tu_tep_yaml()).xu_ly(df, thoi_tiet)