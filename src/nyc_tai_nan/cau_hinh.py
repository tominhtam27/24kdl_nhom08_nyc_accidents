"""Đọc cấu hình tại gốc dự án và kiểm tra các tham số của phần A."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from math import isfinite
from pathlib import Path, PureWindowsPath

import yaml

from .lop_co_so import CauHinhError


class CauHinh:
    """Giữ các tham số đã được kiểm tra và cho phép đọc theo khóa."""

    def __init__(self, du_lieu: dict) -> None:
        self._du_lieu = du_lieu
        self._kiem_tra()

    @classmethod
    def tu_tep_yaml(cls, duong_dan: str | Path | None = None) -> CauHinh:
        """Đọc YAML UTF-8; mặc định dùng cau_hinh.yaml tại thư mục gốc dự án."""
        tep = Path(duong_dan) if duong_dan else Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
        try:
            with tep.open(encoding="utf-8-sig") as f:
                return cls(yaml.safe_load(f))
        except (OSError, UnicodeError, yaml.YAMLError, CauHinhError) as loi:
            raise CauHinhError(f"{tep}: {loi}") from loi

    def __getitem__(self, khoa: str) -> object:
        return self._lay(khoa)

    def _lay(self, khoa: str) -> object:
        gia_tri = self._du_lieu
        for ten in khoa.split("."):
            if not isinstance(gia_tri, Mapping) or ten not in gia_tri:
                raise CauHinhError(f"Thieu khoa {khoa}")
            gia_tri = gia_tri[ten]
        return gia_tri

    def _so(self, khoa: str, kieu: type = float) -> float:
        v = self._lay(khoa)
        cac_kieu = (int,) if kieu is int else (float, int)
        if type(v) not in cac_kieu or not isfinite(v):
            raise CauHinhError(f"{khoa}: can so huu han ({kieu.__name__})")
        return v

    def _chuoi(self, khoa: str) -> str:
        v = self._lay(khoa)
        if not isinstance(v, str) or not v.strip():
            raise CauHinhError(f"{khoa}: can chuoi khac rong")
        return v

    def _kiem_tra(self) -> None:
        self._so("seed", int)
        for ten in ("raw", "interim", "external", "processed", "ket_qua"):
            khoa = f"duong_dan.{ten}"
            rel = PureWindowsPath(self._chuoi(khoa))
            if rel.drive or rel.root or ".." in rel.parts:
                raise CauHinhError(f"{khoa}: can duong dan tuong doi trong du an")
        for ten, duoi in (("tai_nan", ".csv"), ("thoi_tiet", ".json")):
            khoa = f"nguon_du_lieu.{ten}"
            tep = self._chuoi(khoa)
            if PureWindowsPath(tep).name != tep or Path(tep).suffix.lower() != duoi:
                raise CauHinhError(f"{khoa}: can ten tep {duoi}")
        for cot in ("cot_quan", "cot_ngay", "cot_gio"):
            self._chuoi(f"nap.{cot}")
        self._chuoi("thoi_tiet.mui_gio")
        if not self._chuoi("thoi_tiet.api_url").startswith(("https://", "http://")):
            raise CauHinhError("thoi_tiet.api_url: can URL HTTP hoac HTTPS")
        bien = self._lay("thoi_tiet.bien_theo_gio")
        if not isinstance(bien, list) or not bien or not all(isinstance(v, str) and v for v in bien):
            raise CauHinhError("thoi_tiet.bien_theo_gio: can danh sach ten bien")
        diem = self._lay("thoi_tiet.diem_do")
        if not isinstance(diem, dict) or not diem:
            raise CauHinhError("thoi_tiet.diem_do: can bang toa do")
        for quan in diem:
            for ten, gioi_han in (("vi_do", 90), ("kinh_do", 180)):
                khoa = f"thoi_tiet.diem_do.{quan}.{ten}"
                if abs(self._so(khoa)) > gioi_han:
                    raise CauHinhError(f"{khoa}: ngoai mien toa do")
        for ten in ("so_lan_thu", "timeout_giay", "cho_429_giay", "cho_toi_da_giay"):
            khoa = f"thoi_tiet.goi_api.{ten}"
            if self._so(khoa, int if ten == "so_lan_thu" else float) <= 0:
                raise CauHinhError(f"{khoa}: phai duong")
        if self._so("thoi_tiet.goi_api.nghi_giua_nam_giay") < 0:
            raise CauHinhError("thoi_tiet.goi_api.nghi_giua_nam_giay: phai >= 0")
        try:
            dau, cuoi = (date.fromisoformat(str(self._lay(f"thoi_tiet.pham_vi.{k}")))
                         for k in ("tu_ngay", "den_ngay"))
        except ValueError as loi:
            raise CauHinhError("thoi_tiet.pham_vi: ngay phai co dang YYYY-MM-DD") from loi
        if dau > cuoi:
            raise CauHinhError("thoi_tiet.pham_vi: tu_ngay sau den_ngay")
        p = "phan_loai_thoi_tiet"
        nhan = ["Tuyet_Bang", "Mua_lon", "Mua_vua", "Mua_nhe", "Sau_mua", "Kho_rao"]
        if self._lay(f"{p}.thu_tu") != nhan:
            raise CauHinhError(f"{p}.thu_tu: sai thu tu nhan da thong nhat")
        nhe, vua, lon = (self._so(f"{p}.{n}.mua_lon_hon_mm")
                         for n in ("mua_nhe", "mua_vua", "mua_lon"))
        if not 0 == nhe < vua < lon or self._so(f"{p}.tuyet_bang.tuyet_lon_hon_cm") != 0:
            raise CauHinhError(f"{p}: kiem tra nguong mua va tuyet")
        if self._so(f"{p}.sau_mua.so_gio_nhin_lai", int) < 1:
            raise CauHinhError(f"{p}.sau_mua.so_gio_nhin_lai: phai >= 1")
        for khoa in (f"{p}.gia_tri_am_la_thieu", f"{p}.sau_mua.tinh_ca_tuyet",
                     f"{p}.sau_mua.cung_nguon_thoi_tiet", f"{p}.kho_rao.yeu_cau_du_lich_su_kho",
                     "xu_ly_quan.giu_quan_hop_le_khi_thieu_toa_do",
                     "xu_ly_quan.suy_quan_tu_toa_do_khi_thieu_quan"):
            if type(self._lay(khoa)) is not bool:
                raise CauHinhError(f"{khoa}: can true/false")
        tb = "xu_ly_quan.thoi_tiet_cho_quan_khong_xac_dinh"
        quan = self._lay(f"{tb}.cac_quan")
        if not isinstance(quan, list) or sorted(quan, key=str) != sorted(diem, key=str):
            raise CauHinhError(f"{tb}.cac_quan: phai khop voi thoi_tiet.diem_do")
        if not 1 <= self._so(f"{tb}.so_quan_hop_le_toi_thieu_moi_bien", int) <= len(quan):
            raise CauHinhError(f"{tb}: so quan toi thieu khong hop le")
