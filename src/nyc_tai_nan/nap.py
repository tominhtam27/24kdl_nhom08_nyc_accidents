"""Nạp bảng thô từ CSV và bộ đệm Open-Meteo. nap_du_lieu chỉ đọc."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date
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


def _doc_json(tep: Path) -> object:
    try:
        with tep.open(encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError) as loi:
        raise LoiNapDuLieuError(f"Khong doc duoc {tep}: {loi}") from loi


def _ghi_json(tep: Path, noi_dung: object) -> None:
    tam = None
    try:
        tep.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=tep.parent, mode="w", encoding="utf-8", delete=False) as f:
            tam = Path(f.name)
            json.dump(noi_dung, f, ensure_ascii=False)
        tam.replace(tep)
    except (OSError, ValueError, TypeError) as loi:
        raise LoiNapDuLieuError(f"Khong ghi duoc {tep}: {loi}") from loi
    finally:
        if tam is not None:
            tam.unlink(missing_ok=True)


class NapTepCsv(NguonDuLieu):
    """Đọc nguyên các cột gốc để B kiểm tra thiếu và trùng dữ liệu."""

    def doc(self) -> pd.DataFrame:
        self.kiem_tra_tep_ton_tai()
        try:
            bang = pd.read_csv(self.duong_dan, low_memory=False)
        except pd.errors.EmptyDataError as loi:
            raise BangRongError(f"CSV rong: {self.duong_dan}") from loi
        except (OSError, ValueError) as loi:
            raise LoiNapDuLieuError(f"Loi CSV {self.duong_dan}: {loi}") from loi
        if bang.empty:
            raise BangRongError(f"CSV rong: {self.duong_dan}")
        return bang


class NapApiThoiTietHourlyNYC(NguonDuLieu):
    """Đọc thời tiết theo giờ. Chỉ tải khi gọi riêng tai_va_luu_cache()."""

    def __init__(
        self, duong_dan: str | Path, url_co_so: str | None = None,
        mui_gio: str | None = None, thoi_gian_nghi: float | None = None,
        *, cau_hinh: Mapping | None = None,
    ) -> None:
        super().__init__(duong_dan)
        self.url_co_so = url_co_so
        self.mui_gio = mui_gio
        self.thoi_gian_nghi = thoi_gian_nghi
        self.cau_hinh = cau_hinh

    def doc(self) -> pd.DataFrame:
        self.kiem_tra_tep_ton_tai()
        noi_dung = _doc_json(self.duong_dan)
        try:
            cac_khoi = noi_dung["data"]
            if not isinstance(cac_khoi, list) or not cac_khoi:
                raise ValueError("data phai la danh sach co du lieu")
            cac_bang = []
            for khoi in cac_khoi:
                gio = khoi["hourly"]
                quan = khoi["quan"]
                if not isinstance(quan, str) or not quan.strip():
                    raise ValueError("thieu ten quan")
                if not isinstance(gio["time"], list) or not gio["time"]:
                    raise ValueError(f"thieu gio tai {quan}")
                bang = pd.DataFrame(gio)
                bang["quan_chuan"] = quan.strip().upper()
                cac_bang.append(bang)
            return pd.concat(cac_bang, ignore_index=True)
        except (ValueError, TypeError, KeyError) as loi:
            raise LoiNapDuLieuError(f"Sai cau truc {self.duong_dan}: {loi}") from loi

    def _cau_hinh_tai(self) -> Mapping:
        if self.cau_hinh is not None:
            return self.cau_hinh
        return CauHinh.tu_tep_yaml()["thoi_tiet"]

    def _goi_api(self, url: str, tham_so: dict, quy_tac: Mapping) -> object:
        lan_cuoi = int(quy_tac["so_lan_thu"])
        if lan_cuoi < 1:
            raise LoiNapDuLieuError("so_lan_thu phai >= 1")
        for lan in range(lan_cuoi):
            try:
                ph = requests.get(url, params=tham_so, timeout=float(quy_tac["timeout_giay"]))
            except (requests.Timeout, requests.ConnectionError) as loi:
                if lan + 1 == lan_cuoi:
                    raise LoiNapDuLieuError(f"Loi ket noi {url}: {loi}") from loi
                time.sleep(2 ** lan)
                continue
            if ph.status_code != 429:
                try:
                    ph.raise_for_status()
                    return ph.json()
                except (ValueError, requests.RequestException) as loi:
                    raise LoiNapDuLieuError(f"Loi Open-Meteo: {loi}") from loi
            cho = float(quy_tac["cho_429_giay"]) * 2 ** lan
            hen = ph.headers.get("Retry-After", "").strip()
            if hen.isdigit():
                cho = max(cho, int(hen))
            elif hen:
                try:
                    cho = max(cho, parsedate_to_datetime(hen).timestamp() - time.time())
                except (TypeError, ValueError, OverflowError):
                    pass
            if lan + 1 == lan_cuoi or cho > float(quy_tac["cho_toi_da_giay"]):
                raise LoiNapDuLieuError(f"Open-Meteo 429: {ph.text[:250]}. Chay lai sau.")
            logger.warning("Open-Meteo 429, cho %.0f giay", cho)
            time.sleep(cho)
        raise LoiNapDuLieuError("Het so lan thu Open-Meteo.")

    def tai_va_luu_cache(
        self, tu_ngay_tong: str | None = None, den_ngay_tong: str | None = None,
    ) -> Path:
        """Giữ bộ đệm hiện có. Khi thiếu, đọc cấu hình và tải từng năm."""
        if self.duong_dan.is_file():
            self.kiem_tra_tep_ton_tai()
            return self.duong_dan
        try:
            cfg = self._cau_hinh_tai()
            dau = date.fromisoformat(str(tu_ngay_tong or cfg["pham_vi"]["tu_ngay"]))
            cuoi = date.fromisoformat(str(den_ngay_tong or cfg["pham_vi"]["den_ngay"]))
            if dau > cuoi:
                raise ValueError("tu_ngay sau den_ngay")
            diem = cfg["diem_do"]
            quy_tac = cfg["goi_api"]
            url = self.url_co_so or cfg["api_url"]
            chung = {
                "latitude": ",".join(str(v["vi_do"]) for v in diem.values()),
                "longitude": ",".join(str(v["kinh_do"]) for v in diem.values()),
                "hourly": ",".join(cfg["bien_theo_gio"]),
                "timezone": self.mui_gio or cfg["mui_gio"],
            }
            nghi = self.thoi_gian_nghi
            if nghi is None:
                nghi = float(quy_tac["nghi_giua_nam_giay"])
            cac_khoi = []
            for nam in range(dau.year, cuoi.year + 1):
                tham_so = dict(chung, start_date=str(max(dau, date(nam, 1, 1))),
                               end_date=str(min(cuoi, date(nam, 12, 31))))
                khoa = json.dumps([url, list(diem), tham_so], sort_keys=True).encode()
                ma = hashlib.sha256(khoa).hexdigest()[:16]
                thu_muc = self.duong_dan.parent.parent / "interim" / "open_meteo"
                tep_nam = thu_muc / f"{nam}-{ma}.json"
                if tep_nam.is_file():
                    khoi = _doc_json(tep_nam)
                else:
                    tra_ve = self._goi_api(url, tham_so, quy_tac)
                    ds = tra_ve if isinstance(tra_ve, list) else [tra_ve]
                    if len(ds) != len(diem):
                        raise ValueError(f"so dia diem tra ve khong dung cho nam {nam}")
                    khoi = [{"quan": q, "hourly": k["hourly"]} for q, k in zip(diem, ds)]
                if [k["quan"] for k in khoi] != list(diem):
                    raise ValueError(f"sai danh sach quan trong {tep_nam}")
                for k in khoi:
                    gio = k["hourly"]
                    so_gio = len(gio["time"])
                    if not so_gio or any(len(gio[v]) != so_gio for v in cfg["bien_theo_gio"]):
                        raise ValueError(f"sai so gio trong nam {nam}, quan {k['quan']}")
                if not tep_nam.is_file():
                    _ghi_json(tep_nam, khoi)
                    if nam < cuoi.year and nghi > 0:
                        time.sleep(nghi)
                cac_khoi.extend(khoi)
                logger.info("Da nap nam %d.", nam)
            _ghi_json(self.duong_dan, {
                "nguon": "Open-Meteo Historical Hourly API", "tu_ngay": str(dau),
                "den_ngay": str(cuoi), "data": cac_khoi,
            })
        except (KeyError, TypeError, ValueError, AttributeError) as loi:
            raise LoiNapDuLieuError(f"Kiem tra cau hinh/du lieu Open-Meteo: {loi}") from loi
        return self.duong_dan


class BoNapDuLieu:
    """Nhận các đối tượng nguồn qua __init__ và đọc qua giao diện doc()."""

    def __init__(self, cac_nguon: list[NguonDuLieu]) -> None:
        if not cac_nguon:
            raise LoiNapDuLieuError("Danh sach nguon rong.")
        self.cac_nguon = tuple(cac_nguon)

    @classmethod
    def tu_duong_dan(cls, duong_dan: str | Path) -> BoNapDuLieu:
        """Thư mục raw của dự án có đúng một CSV tai nạn và một JSON thời tiết."""
        path = Path(duong_dan)
        if path.is_dir():
            nguon = CauHinh.tu_tep_yaml()["nguon_du_lieu"]
            return cls([
                NapTepCsv(path / nguon["tai_nan"]),
                NapApiThoiTietHourlyNYC(path / nguon["thoi_tiet"]),
            ])
        if path.suffix.lower() == ".csv":
            return cls([NapTepCsv(path)])
        if path.suffix.lower() == ".json":
            return cls([NapApiThoiTietHourlyNYC(path)])
        raise LoiNapDuLieuError(f"Can thu muc raw, tep CSV hoac tep JSON: {path}")

    def doc(self) -> pd.DataFrame:
        """Một tệp giữ nguyên bảng. Nhiều nguồn giữ tên tệp ở cấp chỉ mục 'nguon'."""
        if len(self.cac_nguon) == 1:
            return self.cac_nguon[0].doc()
        ten = [nguon.duong_dan.name for nguon in self.cac_nguon]
        if len(set(ten)) != len(ten):
            raise LoiNapDuLieuError("Ten tep nguon bi trung.")
        return pd.concat([nguon.doc() for nguon in self.cac_nguon],
                         keys=ten, names=["nguon", "dong"], sort=False)


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc dữ liệu thô từ tệp hoặc thư mục. Không gọi mạng hoặc ghi tệp."""
    return BoNapDuLieu.tu_duong_dan(duong_dan).doc()
