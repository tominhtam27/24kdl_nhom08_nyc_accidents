"""Mo-dun nap du lieu tho tu tep CSV tai nan va REST API thoi tiet Open-Meteo."""

import json
import logging
from pathlib import Path
from email.utils import parsedate_to_datetime
import hashlib
import time
import pandas as pd
import requests

from .lop_co_so import LoiNapDuLieuError, NguonDuLieu as BoNapCoSo

logger = logging.getLogger(__name__)

TOA_DO_5_QUAN_NYC: dict[str, tuple[float, float]] = {
    "MANHATTAN": (40.7831, -73.9712),
    "BROOKLYN": (40.6782, -73.9442),
    "QUEENS": (40.7282, -73.7949),
    "BRONX": (40.8448, -73.8648),
    "STATEN ISLAND": (40.5795, -74.1502),
}


class NapTepCsv(BoNapCoSo):
    """Lop nap du lieu dang bang tu tep CSV."""

    def doc(self) -> pd.DataFrame:
        """Doc tep CSV thanh DataFrame (khong ghi tep ra dia).

        Tra ve:
            Bang du lieu pandas DataFrame.

        Ngoai le:
            LoiNapDuLieuError: Khi loi cu phap CSV hoac bang khong co du lieu.
        """
        self.kiem_tra_tep_ton_tai()
        if self.duong_dan.suffix.lower() != ".csv":
            raise LoiNapDuLieuError(
                f"Dinh dang khong ho tro cho NapTepCsv: {self.duong_dan.suffix}"
            )

        try:
            df = pd.read_csv(self.duong_dan, low_memory=False)
        except Exception as loi:
            raise LoiNapDuLieuError(
                f"Loi khi doc tep CSV {self.duong_dan}: {loi}"
            ) from loi

        if df.empty:
            raise LoiNapDuLieuError(
                f"Bang du lieu CSV khong co dong nao: {self.duong_dan}"
            )
        return df


class NapApiThoiTietHourlyNYC(BoNapCoSo):
    """Lop goi Open-Meteo API theo gio cho 5 quan NYC va doc bo dem JSON.

    Tham so:
        duong_dan: Duong dan tep JSON bo dem luu trong data/raw/.
        url_co_so: Dia chi endpoint archive cua Open-Meteo.
        mui_gio: Mui gio dia phuong (mac dinh America/New_York).
        thoi_gian_nghi: So giay cho giua cac lan goi tung nam.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        url_co_so: str = "https://archive-api.open-meteo.com/v1/archive",
        mui_gio: str = "America/New_York",
        thoi_gian_nghi: float = 0.3,
    ) -> None:
        super().__init__(duong_dan)
        self.url_co_so = url_co_so
        self.mui_gio = mui_gio
        self.thoi_gian_nghi = thoi_gian_nghi

    def _goi_api_mot_nam(
        self,
        tham_so: dict[str, str],
        so_lan_thu_toi_da: int = 4,
    ) -> object:
        """Gui yeu cau GET cho mot nam va thu lai khi gap 429 hoac loi mang."""
        for lan_thu in range(1, so_lan_thu_toi_da + 1):
            try:
                phan_hoi = requests.get(
                    self.url_co_so, params=tham_so, timeout=45
                )
                if phan_hoi.status_code == 429:
                    ly_do = phan_hoi.text[:300]
                    if lan_thu == so_lan_thu_toi_da:
                        raise LoiNapDuLieuError(f"Open-Meteo 429: {ly_do}. Chay lai sau khi het gioi han.")
                    cho_giay = 60 * 2 ** (lan_thu - 1)
                    hen = phan_hoi.headers.get("Retry-After", "").strip()
                    if hen.isdigit():
                        cho_giay = max(cho_giay, int(hen))
                    elif hen:
                        try:
                            cho_giay = max(cho_giay, parsedate_to_datetime(hen).timestamp() - time.time())
                        except (ValueError, TypeError, OverflowError):
                            pass
                    if cho_giay > 900 or "daily" in ly_do.lower() or "hourly api request limit" in ly_do.lower():
                        raise LoiNapDuLieuError(f"Open-Meteo 429: {ly_do}. Retry-After: {hen}. Chay lai sau.")
                    logger.warning(
                        "Open-Meteo gioi han tan suat (429), doi %.1f giay...",
                        cho_giay,
                    )
                    time.sleep(cho_giay)
                    continue
                phan_hoi.raise_for_status()
                return phan_hoi.json()
            except requests.RequestException as loi:
                if lan_thu == so_lan_thu_toi_da:
                    raise LoiNapDuLieuError(
                        f"Loi goi Open-Meteo API ({self.url_co_so}): {loi}"
                    ) from loi
                time.sleep(1.5 * lan_thu)

        raise LoiNapDuLieuError("Het so lan thu lai khi goi Open-Meteo API.")

    def tai_va_luu_cache(
        self,
        tu_ngay_tong: str = "2012-07-01",
        den_ngay_tong: str = "2026-10-27",
    ) -> Path:
        """Tai du lieu thoi tiet theo gio cho 5 quan tung nam va luu JSON.

        Tham so:
            tu_ngay_tong: Moc ngay bat dau (YYYY-MM-DD).
            den_ngay_tong: Moc ngay ket thuc (YYYY-MM-DD).

        Tra ve:
            Duong dan tep JSON bo dem da luu trong data/raw/.

        Ngoai le:
            LoiNapDuLieuError: Khi phan hoi API thieu khoi 'hourly'.
        """
        ds_quan = list(TOA_DO_5_QUAN_NYC.keys())
        ds_lat = ",".join(str(TOA_DO_5_QUAN_NYC[q][0]) for q in ds_quan)
        ds_lon = ",".join(str(TOA_DO_5_QUAN_NYC[q][1]) for q in ds_quan)
        bien_gio = (
            "weather_code,temperature_2m,precipitation,rain,"
            "snowfall,wind_speed_10m,cloud_cover"
        )

        nam_dau = int(tu_ngay_tong[:4])
        nam_cuoi = int(den_ngay_tong[:4])
        kho_ban_ghi: list[dict[str, object]] = []

        for nam in range(nam_dau, nam_cuoi + 1):
            tu_ngay = tu_ngay_tong if nam == nam_dau else f"{nam}-01-01"
            den_ngay = den_ngay_tong if nam == nam_cuoi else f"{nam}-12-31"
            tham_so = {
                "latitude": ds_lat,
                "longitude": ds_lon,
                "start_date": tu_ngay,
                "end_date": den_ngay,
                "hourly": bien_gio,
                "timezone": self.mui_gio,
            }
            cache_dir = self.duong_dan.parent.parent / "interim" / "open_meteo"
            cache_dir.mkdir(parents=True, exist_ok=True)
            khoa = hashlib.sha256(json.dumps([self.url_co_so, ds_quan, tham_so], sort_keys=True).encode()).hexdigest()[:16]
            tep_nam = cache_dir / f"{nam}-{khoa}.json"
            if tep_nam.is_file():
                kho_ban_ghi.extend(json.loads(tep_nam.read_text(encoding="utf-8")))
                logger.info("Da co du lieu nam %d, dung lai.", nam)
                continue
            logger.info("Dang tai nam %d...", nam)
            du_lieu = self._goi_api_mot_nam(tham_so)
            ds_khoi = du_lieu if isinstance(du_lieu, list) else [du_lieu]

            if len(ds_khoi) != len(ds_quan):
                raise LoiNapDuLieuError(f"API tra ve thieu hoac thua quan cho nam {nam}.")

            for ten_quan, khoi in zip(ds_quan, ds_khoi):
                if not isinstance(khoi, dict) or "hourly" not in khoi:
                    raise LoiNapDuLieuError(
                        f"Phan hoi Open-Meteo thieu 'hourly' cho {ten_quan} nam {nam}"
                    )
                kho_ban_ghi.append(
                    {"quan": ten_quan, "hourly": khoi["hourly"]}
                )

            tep_tam = tep_nam.with_suffix(".tmp")
            tep_tam.write_text(json.dumps(kho_ban_ghi[-len(ds_quan):]), encoding="utf-8")
            tep_tam.replace(tep_nam)
            logger.info("Da tai xong thoi tiet theo gio nam %d cho 5 quan.", nam)
            if nam < nam_cuoi and self.thoi_gian_nghi > 0:
                time.sleep(self.thoi_gian_nghi)

        self.duong_dan.parent.mkdir(parents=True, exist_ok=True)
        tep_cuoi_tam = self.duong_dan.with_suffix(".json.tmp")
        with tep_cuoi_tam.open("w", encoding="utf-8") as f:
            json.dump(
                {
                    "nguon": "Open-Meteo Historical Hourly API (5 Boroughs NYC)",
                    "tu_ngay": tu_ngay_tong,
                    "den_ngay": den_ngay_tong,
                    "data": kho_ban_ghi,
                },
                f,
                ensure_ascii=False,
            )

        tep_cuoi_tam.replace(self.duong_dan)
        return self.duong_dan

    def doc(self) -> pd.DataFrame:
        """Doc tep JSON bo dem theo gio tu o cung va lam phang thanh DataFrame.

        Tra ve:
            Bang du lieu thoi tiet theo gio cua 5 quan NYC.

        Ngoai le:
            LoiNapDuLieuError: Khi tep bo dem loi hoac thieu khoa 'data'.
        """
        self.kiem_tra_tep_ton_tai()
        try:
            with self.duong_dan.open("r", encoding="utf-8") as f:
                noi_dung = json.load(f)
        except Exception as loi:
            raise LoiNapDuLieuError(
                f"Tep JSON thoi tiet theo gio khong hop le ({self.duong_dan}): {loi}"
            ) from loi

        if not isinstance(noi_dung, dict) or "data" not in noi_dung:
            raise LoiNapDuLieuError(
                f"Tep JSON thieu khoa 'data' bat buoc: {self.duong_dan}"
            )

        ds_khoi = noi_dung["data"]
        if not isinstance(ds_khoi, list) or not ds_khoi:
            raise LoiNapDuLieuError(
                f"Khoi du lieu 'data' rong trong tep: {self.duong_dan}"
            )

        cac_bang: list[pd.DataFrame] = []
        for muc in ds_khoi:
            if not isinstance(muc, dict) or "hourly" not in muc or "quan" not in muc:
                raise LoiNapDuLieuError(
                    f"Phan tu trong 'data' sai cau truc: {self.duong_dan}"
                )
            df_quan = pd.DataFrame(muc["hourly"])
            df_quan["quan_chuan"] = str(muc["quan"]).upper()
            cac_bang.append(df_quan)

        df_tong = pd.concat(cac_bang, ignore_index=True)
        if df_tong.empty:
            raise LoiNapDuLieuError(
                f"Bang thoi tiet theo gio rong: {self.duong_dan}"
            )
        return df_tong


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap du lieu tho tu tep CSV hoac tep JSON bo dem theo gio (khong ghi tep).

    Tham so:
        duong_dan: Duong dan tuong doi den tep CSV hoac JSON bo dem.

    Tra ve:
        Bang du lieu pandas DataFrame.

    Ngoai le:
        LoiNapDuLieuError: Khi tep khong ton tai, rong hoac sai dinh dang.
    """
    path_obj = Path(duong_dan)
    duoi_tep = path_obj.suffix.lower()

    if duoi_tep == ".csv":
        bo_nap: BoNapCoSo = NapTepCsv(path_obj)
    elif duoi_tep == ".json":
        bo_nap = NapApiThoiTietHourlyNYC(path_obj)
    else:
        raise LoiNapDuLieuError(
            f"Khong ho tro dinh dang tep '{duoi_tep}' tai {path_obj}"
        )

    return bo_nap.doc()