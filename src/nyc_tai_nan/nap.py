"""Nap du lieu tai nan CSV va thoi tiet Open-Meteo theo UTC."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
import hashlib
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, LoiNapDuLieuError, NguonDuLieu

logger = logging.getLogger(__name__)


# ============================================================
# CAC HAM HO TRO DOC/GHI JSON
# ============================================================


def _doc_json(tep: Path) -> object:
    """Doc JSON tu tep."""
    try:
        with tep.open(encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError) as loi:
        raise LoiNapDuLieuError(f"Khong doc duoc {tep}: {loi}") from loi


def _ghi_json(tep: Path, noi_dung: object) -> None:
    """Ghi JSON an toan thong qua tep tam."""
    tam: Path | None = None
    try:
        tep.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            dir=tep.parent,
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as f:
            tam = Path(f.name)
            json.dump(
                noi_dung,
                f,
                ensure_ascii=False,
                separators=(",", ":"),
            )
        tam.replace(tep)
    except (OSError, ValueError, TypeError) as loi:
        raise LoiNapDuLieuError(f"Khong ghi duoc {tep}: {loi}") from loi
    finally:
        if tam is not None:
            tam.unlink(missing_ok=True)


# ============================================================
# NAP DU LIEU CSV
# ============================================================


class NapTepCsv(NguonDuLieu):
    """Doc du lieu tai nan tu tep CSV, giu nguyen cac cot goc."""

    def doc(self) -> pd.DataFrame:
        self.kiem_tra_tep_ton_tai()
        try:
            bang = pd.read_csv(self.duong_dan, low_memory=False)
        except pd.errors.EmptyDataError as loi:
            raise BangRongError(f"CSV rong: {self.duong_dan}") from loi
        except (OSError, ValueError) as loi:
            raise LoiNapDuLieuError(
                f"Loi CSV {self.duong_dan}: {loi}"
            ) from loi

        if bang.empty:
            raise BangRongError(f"CSV rong: {self.duong_dan}")
        return bang


# ============================================================
# NAP DU LIEU THOI TIET OPEN-METEO
# ============================================================


class NapApiThoiTietHourlyNYC(NguonDuLieu):
    """Doc JSON thoi tiet va tai du lieu Open-Meteo theo gio.

    Quy uoc cua phien ban nay:
    - API duoc goi voi timezone=UTC va timeformat=unixtime.
    - Cot `time` trong JSON la Unix timestamp (giay) UTC.
    - `doc()` tao `gio_utc` va chuyen sang `gio_local` theo YAML.
    - `doc()` chi doc tep, khong goi API.
    - `tai_va_luu_cache()` moi thuc hien goi API.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        url_co_so: str | None = None,
        mui_gio: str | None = None,
        thoi_gian_nghi: float | None = None,
        *,
        cau_hinh: Mapping | None = None,
        thu_muc_cache: str | Path | None = None,
    ) -> None:
        super().__init__(duong_dan)
        self.url_co_so = url_co_so
        # Giu tham so mui_gio de tuong thich code cu; neu truyen vao,
        # gia tri nay phai la UTC, khong duoc doi API ve gio NYC.
        self.mui_gio = mui_gio
        self.thoi_gian_nghi = thoi_gian_nghi
        self.cau_hinh = cau_hinh
        self.thu_muc_cache = Path(thu_muc_cache) if thu_muc_cache else None

    def _cau_hinh_tai(self) -> Mapping:
        """Lay cau hinh thoi tiet tu YAML hoac tham so truyen vao."""
        if self.cau_hinh is not None:
            return self.cau_hinh
        return CauHinh.tu_tep_yaml()["thoi_tiet"]

    # --------------------------------------------------------
    # DOC JSON
    # --------------------------------------------------------

    def doc(self) -> pd.DataFrame:
        """Doc JSON Unix timestamp UTC thanh DataFrame."""
        self.kiem_tra_tep_ton_tai()
        noi_dung = _doc_json(self.duong_dan)

        try:
            if not isinstance(noi_dung, dict):
                raise ValueError("JSON goc phai la object")

            cac_khoi = noi_dung.get("data")
            if not isinstance(cac_khoi, list) or not cac_khoi:
                raise ValueError("data phai la danh sach co du lieu")

            cfg = self._cau_hinh_tai()
            mui_gio_phan_tich = str(cfg["mui_gio_phan_tich"])
            cac_bang: list[pd.DataFrame] = []

            for khoi in cac_khoi:
                if not isinstance(khoi, dict):
                    raise ValueError("Moi phan tu trong data phai la object")

                hourly = khoi["hourly"]
                quan = khoi["quan"]
                if not isinstance(quan, str) or not quan.strip():
                    raise ValueError("Thieu ten quan")
                if not isinstance(hourly, dict) or not isinstance(
                    hourly.get("time"), list
                ) or not hourly["time"]:
                    raise ValueError(f"Thieu timestamp tai {quan}")

                bang = pd.DataFrame(hourly)
                if not pd.api.types.is_numeric_dtype(bang["time"]):
                    raise ValueError(
                        f"Tep {self.duong_dan} khong chua Unix timestamp. "
                        "Hay dung JSON UTC moi co timeformat=unixtime."
                    )

                bang["gio_utc"] = pd.to_datetime(
                    bang["time"],
                    unit="s",
                    utc=True,
                    errors="coerce",
                )
                if bang["gio_utc"].isna().any():
                    raise ValueError(f"Timestamp Unix khong hop le tai {quan}")

                bang["gio_local"] = bang["gio_utc"].dt.tz_convert(
                    mui_gio_phan_tich
                )
                bang["quan_chuan"] = quan.strip().upper()

                metadata = khoi.get("metadata") or {}
                bang["timezone_nguon"] = metadata.get("timezone")
                bang["utc_offset_seconds"] = metadata.get(
                    "utc_offset_seconds"
                )
                cac_bang.append(bang)

            ket_qua = pd.concat(cac_bang, ignore_index=True)
            return ket_qua

        except (ValueError, TypeError, KeyError, AttributeError) as loi:
            raise LoiNapDuLieuError(
                f"Sai cau truc {self.duong_dan}: {loi}"
            ) from loi

    # --------------------------------------------------------
    # GOI API
    # --------------------------------------------------------

    def _goi_api(
        self,
        url: str,
        tham_so: dict,
        quy_tac: Mapping,
    ) -> object:
        """Goi API, xu ly timeout, ket noi va HTTP 429."""
        so_lan_thu = int(quy_tac["so_lan_thu"])
        if so_lan_thu < 1:
            raise LoiNapDuLieuError("so_lan_thu phai >= 1")

        for lan in range(so_lan_thu):
            try:
                ph = requests.get(
                    url,
                    params=tham_so,
                    timeout=float(quy_tac["timeout_giay"]),
                )
            except (requests.Timeout, requests.ConnectionError) as loi:
                if lan + 1 == so_lan_thu:
                    raise LoiNapDuLieuError(
                        f"Loi ket noi {url}: {loi}"
                    ) from loi
                cho = 2 ** lan
                logger.warning("Loi ket noi, thu lai sau %d giay", cho)
                time.sleep(cho)
                continue

            if ph.status_code == 429:
                cho = float(quy_tac["cho_429_giay"]) * (2 ** lan)
                hen = ph.headers.get("Retry-After", "").strip()
                if hen.isdigit():
                    cho = max(cho, int(hen))
                elif hen:
                    try:
                        cho = max(
                            cho,
                            parsedate_to_datetime(hen).timestamp() - time.time(),
                        )
                    except (TypeError, ValueError, OverflowError):
                        pass

                if (
                    lan + 1 == so_lan_thu
                    or cho > float(quy_tac["cho_toi_da_giay"])
                ):
                    raise LoiNapDuLieuError(
                        f"Open-Meteo 429: {ph.text[:250]}"
                    )
                logger.warning("Open-Meteo 429, cho %.0f giay", cho)
                time.sleep(cho)
                continue

            try:
                ph.raise_for_status()
                return ph.json()
            except (ValueError, requests.RequestException) as loi:
                raise LoiNapDuLieuError(f"Loi Open-Meteo: {loi}") from loi

        raise LoiNapDuLieuError("Het so lan thu Open-Meteo.")

    # --------------------------------------------------------
    # KIEM TRA PHAN HOI API
    # --------------------------------------------------------

    @staticmethod
    def _kiem_tra_phan_hoi(
        ds: list,
        diem: Mapping,
        bien_theo_gio: list[str],
        nam: int,
    ) -> None:
        """Kiem tra so dia diem, timestamp UTC va cac bien theo gio."""
        if len(ds) != len(diem):
            raise ValueError(
                f"So dia diem tra ve khong dung cho nam {nam}"
            )

        for (quan, _), phan_hoi in zip(diem.items(), ds):
            if not isinstance(phan_hoi, dict):
                raise ValueError(f"Phan hoi khong hop le tai {quan}, nam {nam}")

            hourly = phan_hoi.get("hourly")
            if not isinstance(hourly, dict):
                raise ValueError(f"Thieu hourly tai {quan}, nam {nam}")

            timestamps = hourly.get("time")
            if not isinstance(timestamps, list) or not timestamps:
                raise ValueError(f"Khong co timestamp tai {quan}, nam {nam}")

            if any(
                not isinstance(t, (int, float)) or isinstance(t, bool)
                for t in timestamps
            ):
                raise ValueError(
                    f"Timestamp khong phai Unix time tai {quan}"
                )

            if any(
                timestamps[i] >= timestamps[i + 1]
                for i in range(len(timestamps) - 1)
            ):
                raise ValueError(
                    f"Timestamp khong tang dan tai {quan}, nam {nam}"
                )

            so_gio = len(timestamps)
            for bien in bien_theo_gio:
                if bien not in hourly:
                    raise ValueError(f"Thieu bien {bien} tai {quan}")
                if len(hourly[bien]) != so_gio:
                    raise ValueError(
                        f"Do dai bien {bien} khong khop tai {quan}, nam {nam}"
                    )

            # Open-Meteo co the ghi timezone la GMT khi yeu cau UTC.
            timezone_phan_hoi = str(phan_hoi.get("timezone", "")).upper()
            offset = phan_hoi.get("utc_offset_seconds")
            if timezone_phan_hoi not in {"UTC", "GMT"} or offset != 0:
                raise ValueError(
                    f"API khong tra ve UTC tai {quan}: "
                    f"timezone={timezone_phan_hoi}, offset={offset}"
                )

    # --------------------------------------------------------
    # TAI API VA LUU CACHE
    # --------------------------------------------------------

    def tai_va_luu_cache(
        self,
        tu_ngay_tong: str | None = None,
        den_ngay_tong: str | None = None,
    ) -> Path:
        """Tai thoi tiet theo ngay dia phuong, goi API theo ngay UTC.

        Tep dich da ton tai thi tra ve ngay, khong goi API va khong ghi de.

        `tu_ngay_tong` va `den_ngay_tong` la ngay New York trong YAML.
        API duoc truy van theo ngay UTC bao phu hai moc gio dia phuong,
        sau do loc timestamp ve dung khoang gio nghien cuu.
        """
        if self.duong_dan.is_file():
            self.kiem_tra_tep_ton_tai()
            logger.info("Su dung JSON da ton tai: %s", self.duong_dan)
            return self.duong_dan

        try:
            cfg = self._cau_hinh_tai()
            mui_gio_api = str(cfg.get("mui_gio_api", "UTC"))
            dinh_dang = str(cfg.get("dinh_dang_thoi_gian", "unixtime"))
            mui_gio_phan_tich = str(cfg["mui_gio_phan_tich"])

            if mui_gio_api.upper() != "UTC":
                raise ValueError("mui_gio_api phai la UTC")
            if self.mui_gio is not None and self.mui_gio.upper() != "UTC":
                raise ValueError("Tham so mui_gio cu chi duoc phep la UTC")
            if dinh_dang != "unixtime":
                raise ValueError("dinh_dang_thoi_gian phai la unixtime")

            dau_local = date.fromisoformat(
                str(tu_ngay_tong or cfg["pham_vi"]["tu_ngay"])
            )
            cuoi_local = date.fromisoformat(
                str(den_ngay_tong or cfg["pham_vi"]["den_ngay"])
            )
            if dau_local > cuoi_local:
                raise ValueError("tu_ngay sau den_ngay")

            # Khoang gio can lay: 00:00 ngay dau den 23:00 ngay cuoi NYC.
            dau_utc = (
                pd.Timestamp(dau_local)
                .tz_localize(mui_gio_phan_tich)
                .tz_convert("UTC")
            )
            moc_sang_ngay_sau = (
                pd.Timestamp(cuoi_local + timedelta(days=1))
                .tz_localize(mui_gio_phan_tich)
            )
            cuoi_utc = (moc_sang_ngay_sau - pd.Timedelta(hours=1)).tz_convert(
                "UTC"
            )
            dau_epoch = int(dau_utc.timestamp())
            cuoi_epoch = int(cuoi_utc.timestamp())

            # API nhan start_date/end_date theo ngay UTC; loc epoch sau khi tai.
            dau_api = dau_utc.date()
            cuoi_api = cuoi_utc.date()

            diem = cfg["diem_do"]
            bien = list(cfg["bien_theo_gio"])
            quy_tac = cfg["goi_api"]
            if not diem or not bien:
                raise ValueError("Thieu diem do hoac bien thoi tiet")

            url = self.url_co_so or cfg["api_url"]
            chung = {
                "latitude": ",".join(str(v["vi_do"]) for v in diem.values()),
                "longitude": ",".join(str(v["kinh_do"]) for v in diem.values()),
                "hourly": ",".join(bien),
                "timezone": "UTC",
                "timeformat": "unixtime",
            }

            nghi = self.thoi_gian_nghi
            if nghi is None:
                nghi = float(quy_tac["nghi_giua_nam_giay"])

            # Gom du lieu tung nam vao mot khoi cho moi quan.
            du_lieu_theo_quan: dict[str, dict] = {
                quan: {
                    "quan": quan,
                    "metadata": None,
                    "hourly": {"time": [], **{ten: [] for ten in bien}},
                }
                for quan in diem
            }

            thu_muc_cache = self.thu_muc_cache or (self.duong_dan.parent.parent / "interim" / "open_meteo")

            for nam in range(dau_api.year, cuoi_api.year + 1):
                ngay_bat_dau_nam = max(dau_api, date(nam, 1, 1))
                ngay_ket_thuc_nam = min(cuoi_api, date(nam, 12, 31))
                tham_so = dict(
                    chung,
                    start_date=str(ngay_bat_dau_nam),
                    end_date=str(ngay_ket_thuc_nam),
                )

                khoa = json.dumps([url, tham_so], sort_keys=True).encode("utf-8")
                ma = hashlib.sha256(khoa).hexdigest()[:16]
                tep_nam = thu_muc_cache / f"{nam}-{ma}.json"

                if tep_nam.is_file():
                    du_lieu_api = _doc_json(tep_nam)
                    logger.info("Su dung cache nam %d", nam)
                else:
                    logger.info("Dang goi Open-Meteo nam %d", nam)
                    du_lieu_api = self._goi_api(url, tham_so, quy_tac)
                    _ghi_json(tep_nam, du_lieu_api)
                    if nam < cuoi_api.year and nghi > 0:
                        time.sleep(nghi)

                ds = du_lieu_api if isinstance(du_lieu_api, list) else [du_lieu_api]
                self._kiem_tra_phan_hoi(ds, diem, bien, nam)

                for (quan, _), phan_hoi in zip(diem.items(), ds):
                    khoi = du_lieu_theo_quan[quan]
                    if khoi["metadata"] is None:
                        khoi["metadata"] = {
                            "timezone": phan_hoi.get("timezone"),
                            "timezone_abbreviation": phan_hoi.get(
                                "timezone_abbreviation"
                            ),
                            "utc_offset_seconds": phan_hoi.get(
                                "utc_offset_seconds"
                            ),
                            "latitude": phan_hoi.get("latitude"),
                            "longitude": phan_hoi.get("longitude"),
                            "elevation": phan_hoi.get("elevation"),
                        }

                    hourly = phan_hoi["hourly"]
                    khoi["hourly"]["time"].extend(hourly["time"])
                    for ten in bien:
                        khoi["hourly"][ten].extend(hourly[ten])

                logger.info("Da xu ly nam %d: %d quan", nam, len(ds))

            cac_khoi = []
            for quan, khoi in du_lieu_theo_quan.items():
                hourly = khoi["hourly"]
                timestamps = hourly["time"]

                # Loc dung khoang UTC tu gio dia phuong New York da chon.
                chi_so = [
                    i for i, ts in enumerate(timestamps)
                    if dau_epoch <= int(ts) <= cuoi_epoch
                ]
                if not chi_so:
                    raise ValueError(f"Khong co du lieu trong pham vi tai {quan}")

                timestamps_loc = [int(timestamps[i]) for i in chi_so]
                if len(timestamps_loc) != len(set(timestamps_loc)):
                    raise ValueError(f"Timestamp UTC bi trung tai {quan}")

                hourly_loc = {
                    "time": timestamps_loc,
                    **{
                        ten: [hourly[ten][i] for i in chi_so]
                        for ten in bien
                    },
                }
                cac_khoi.append(
                    {
                        "quan": quan,
                        "metadata": khoi["metadata"],
                        "hourly": hourly_loc,
                    }
                )

            noi_dung = {
                "nguon": "Open-Meteo Historical Hourly API",
                "timezone_yeu_cau": "UTC",
                "timezone_phan_tich": mui_gio_phan_tich,
                "timeformat": "unixtime",
                "quy_uoc_timestamp": "Unix timestamp, UTC",
                "pham_vi_ngay_dia_phuong": {
                    "tu_ngay": str(dau_local),
                    "den_ngay": str(cuoi_local),
                },
                "pham_vi_timestamp_utc": {
                    "bat_dau": dau_utc.isoformat(),
                    "ket_thuc": cuoi_utc.isoformat(),
                },
                "bien_theo_gio": bien,
                "data": cac_khoi,
            }

            _ghi_json(self.duong_dan, noi_dung)
            logger.info(
                "Da luu %d quan vao %s",
                len(cac_khoi),
                self.duong_dan,
            )

        except (
            KeyError,
            TypeError,
            ValueError,
            AttributeError,
            OverflowError,
        ) as loi:
            raise LoiNapDuLieuError(
                f"Kiem tra cau hinh/du lieu Open-Meteo: {loi}"
            ) from loi

        return self.duong_dan


# ============================================================
# BO NAP DU LIEU
# ============================================================


class BoNapDuLieu:
    """Quan ly nhieu nguon du lieu thong qua giao dien doc()."""

    def __init__(self, cac_nguon: list[NguonDuLieu]) -> None:
        if not cac_nguon:
            raise LoiNapDuLieuError("Danh sach nguon rong.")
        self.cac_nguon = tuple(cac_nguon)

    @classmethod
    def tu_duong_dan(cls, duong_dan: str | Path) -> BoNapDuLieu:
        """Tao bo nap tu thu muc raw, tep CSV hoac tep JSON."""
        path = Path(duong_dan)

        if path.is_dir():
            nguon = CauHinh.tu_tep_yaml()["nguon_du_lieu"]
            return cls(
                [
                    NapTepCsv(path / nguon["tai_nan"]),
                    NapApiThoiTietHourlyNYC(path / nguon["thoi_tiet"]),
                ]
            )

        if path.suffix.lower() == ".csv":
            return cls([NapTepCsv(path)])

        if path.suffix.lower() == ".json":
            return cls([NapApiThoiTietHourlyNYC(path)])

        raise LoiNapDuLieuError(
            f"Can thu muc raw, tep CSV hoac tep JSON: {path}"
        )

    def doc(self) -> pd.DataFrame:
        """Doc cac nguon; nhieu nguon duoc giu nhan tren MultiIndex."""
        if len(self.cac_nguon) == 1:
            return self.cac_nguon[0].doc()

        ten = [nguon.duong_dan.name for nguon in self.cac_nguon]
        if len(set(ten)) != len(ten):
            raise LoiNapDuLieuError("Ten tep nguon bi trung.")

        return pd.concat(
            [nguon.doc() for nguon in self.cac_nguon],
            keys=ten,
            names=["nguon", "dong"],
            sort=False,
        )


# ============================================================
# HAM NAP DU LIEU DUNG CHUNG
# ============================================================


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Doc du lieu tho; khong goi API va khong ghi de tep nguon."""
    return BoNapDuLieu.tu_duong_dan(duong_dan).doc()