"""Diem vao duy nhat cua du an: anh huong thoi tiet den tai nan giao thong NYC.

Chay tu thu muc goc repository (PowerShell):

    .\\.venv\\Scripts\\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    .\\.venv\\Scripts\\python.exe chay.py --giai-doan nap
    .\\.venv\\Scripts\\python.exe chay.py --giai-doan lam-sach
    .\\.venv\\Scripts\\python.exe chay.py --giai-doan phan-tich
    .\\.venv\\Scripts\\python.exe chay.py --giai-doan bieu-do

Moi giai doan:
    nap        tai thoi tiet vao data/raw neu chua co, roi doc va kiem tra
               data/raw, data/external (khong ghi de tep da co)
    lam-sach   nap, lam sach, ghep, luu data/interim/tai_nan_thoi_tiet.parquet,
                tao bang quan-gio -> data/processed/bang_phan_tich.csv
    phan-tich  doc bang quan-gio -> ket_qua/bang/*.csv, ket_qua/tom_tat.json
    bieu-do    doc bang quan-gio -> ket_qua/hinh/*.png
    tat-ca     chay lan luot ca bon giai doan

Man hinh chi in mot dong "[xong] <giai doan>" cho moi giai doan hoan tat; chi tiet
(thoi diem, so dong vao/ra/bi loai, ly do) ghi vao ket_qua/nhat_ky.log.
Thoat 0 neu thanh cong, khac 0 neu co loi (kem thong bao ro tep/cot, khong in traceback).

Dau vao:
    data/raw/traffic_accidents_part1..8.csv  (chay.py tu ghep thanh traffic_accidents.csv)
    data/raw/thoi_tiet_nyc_utc_v2.json   (thieu thi giai doan nap tu tai tu Open-Meteo,
                                          can mang, chi lan dau; co roi thi khong goi API
                                          va khong ghi de)
    data/external/borough_boundaries.geojson
"""
from __future__ import annotations

import argparse
import inspect
import json
import logging
import platform
import shutil
import sys
import time
from collections.abc import Mapping
from pathlib import Path

GOC_DU_AN = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC_DU_AN / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from nyc_tai_nan.bieu_do import BoVeBieuDo  # noqa: E402
from nyc_tai_nan.cau_hinh import CauHinh  # noqa: E402
from nyc_tai_nan.lam_sach import LamSachDuLieu, tao_bang_phan_tich  # noqa: E402
from nyc_tai_nan.lop_co_so import (  # noqa: E402
    CauHinhError,
    LoiDuAnError,
    LoiNapDuLieuError,
)
from nyc_tai_nan.nap import NapApiThoiTietHourlyNYC, nap_du_lieu  # noqa: E402
from nyc_tai_nan.phan_tich import TongHopThoiTiet, tong_hop, tra_loi_cau_hoi  # noqa: E402

logger = logging.getLogger("chay")

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
TEN_BANG_QUAN_GIO = "bang_phan_tich.csv"
TEN_SO_LIEU_LAM_SACH = "so_lieu_lam_sach.json"
THU_MUC_HINH = "hinh"  # ket_qua/hinh: cac tep png
THU_MUC_BANG = "bang"  # ket_qua/bang: bang so lieu va bao cao kiem tra
KHOA_THONG_KE_LAM_SACH = (
    "gia_tri_thieu",
    "ban_ghi_trung",
    "kieu_sai",
    "danh_muc_chuan_hoa",
)

# Thong tin mo ta du an cho tom_tat.json. Uu tien doc tu khoi `thong_tin_du_an`
# trong cau_hinh.yaml; chi dung gia tri duoi day khi cau hinh chua co khoa do.
THONG_TIN_MAC_DINH: dict[str, object] = {
    "nhom": "08",
    "thanh_vien": ["24280005", "24280016", "24280021", "24280022"],
    "cau_hoi": (
        "So vu tai nan giao thong moi gio o NYC trong gio mua nhe, mua vua-lon va "
        "tuyet cao hon hay thap hon bao nhieu phan tram so voi gio kho cung nam, "
        "mua, loai ngay va khung gio?"
    ),
}
SEED_MAC_DINH = 42


# ============================================================
# TIEN ICH
# ============================================================


def _json_an_toan(gia_tri: object) -> object:
    """Chuyen kieu numpy/pandas/pathlib sang kieu JSON thuan."""
    if isinstance(gia_tri, np.bool_):
        return bool(gia_tri)
    if isinstance(gia_tri, np.integer):
        return int(gia_tri)
    if isinstance(gia_tri, np.floating):
        return None if np.isnan(gia_tri) else float(gia_tri)
    if isinstance(gia_tri, np.ndarray):
        return gia_tri.tolist()
    if isinstance(gia_tri, (set, frozenset)):
        return sorted(gia_tri, key=str)
    if isinstance(gia_tri, Path):
        return str(gia_tri)
    if gia_tri is pd.NA or gia_tri is pd.NaT:
        return None
    if isinstance(gia_tri, (pd.Timestamp, np.datetime64)):
        return str(gia_tri)
    raise TypeError(f"Khong ghi duoc kieu {type(gia_tri).__name__}")


def _ghi_json(duong_dan: Path, noi_dung: object) -> None:
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    with duong_dan.open("w", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False, indent=2, default=_json_an_toan)
    logger.info("Da ghi %s", duong_dan)


def _ghi_csv(bang: pd.DataFrame, duong_dan: Path) -> None:
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(duong_dan, index=False, encoding="utf-8-sig")
    logger.info("Da ghi %s (%d dong)", duong_dan, len(bang))


def _bao_xong(giai_doan: str) -> None:
    """In dung mot dong len man hinh khi mot giai doan hoan tat."""
    print(f"[xong] {giai_doan}", flush=True)
    logger.info("[xong] %s", giai_doan)


class _DongHo:
    """Ghi log thoi diem bat dau va do thoi gian tung buoc."""

    def __init__(self, ten: str) -> None:
        self.ten = ten

    def __enter__(self) -> "_DongHo":
        logger.info("=== %s: bat dau ===", self.ten)
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *_: object) -> None:
        logger.info("=== %s: xong sau %.1f giay ===", self.ten, time.perf_counter() - self.t0)


def _doc_cau_hinh(duong_dan: str) -> CauHinh:
    """Doc cau hinh tu `duong_dan` (tinh tu thu muc goc neu la duong dan tuong doi)."""
    tep = Path(duong_dan)
    if not tep.is_absolute():
        tep = GOC_DU_AN / tep
    if not tep.is_file():
        raise CauHinhError(f"Khong thay tep cau hinh {tep}")
    if inspect.signature(CauHinh.tu_tep_yaml).parameters:
        return CauHinh.tu_tep_yaml(tep)
    # CauHinh.tu_tep_yaml() hien chi doc tep mac dinh o thu muc goc.
    if tep.resolve() != (GOC_DU_AN / "cau_hinh.yaml").resolve():
        raise CauHinhError(
            f"CauHinh.tu_tep_yaml chua nhan duong dan, khong doc duoc {tep}"
        )
    return CauHinh.tu_tep_yaml()


def _lay_cau_hinh(cfg: CauHinh, khoa: str, mac_dinh: object) -> object:
    """Tra ve cfg[khoa]; neu cau hinh chua co khoa do thi dung `mac_dinh`."""
    try:
        return cfg[khoa]
    except (LoiDuAnError, KeyError):
        return mac_dinh


def _liet_ke(thu_muc: Path, mau: str) -> list[str]:
    """Liet ke tep theo mau, duong dan tuong doi tu goc du an, dau gach cheo xuoi."""
    return sorted(p.relative_to(GOC_DU_AN).as_posix() for p in thu_muc.glob(mau))

def ghep_du_lieu_tai_nan(thu_muc_raw: Path, ten_tep: str) -> None:
    """Ghep traffic_accidents_part*.csv thanh tep goc neu tep goc chua co.

    Tep goc (~570 MB) vuot gioi han 100 MB cua GitHub nen duoc chia thanh nhieu phan.
    """
    dich = thu_muc_raw / ten_tep
    if dich.is_file():
        return
    mau = f"{dich.stem}_part*{dich.suffix}"
    cac_phan = sorted(
        thu_muc_raw.glob(mau),
        key=lambda p: int(p.stem.rsplit("part", 1)[-1]),
    )
    if not cac_phan:
        return  # de _kiem_tra_dau_vao bao loi thieu tep nhu cu
    logger.info("Ghep %d phan thanh %s", len(cac_phan), dich)
    tam = dich.with_name(dich.name + ".tmp")
    with tam.open("wb") as out:
        for i, phan in enumerate(cac_phan):
            with phan.open("rb") as f:
                dong_tieu_de = f.readline()
                if i == 0:
                    out.write(dong_tieu_de)  # chi giu tieu de cua phan dau
                shutil.copyfileobj(f, out)
    tam.replace(dich)  # ghi tam roi doi ten, tranh de lai tep ghep do dang


def _kiem_tra_dau_vao(cfg: CauHinh, thu_muc_raw: Path) -> None:
    """Bao loi ro rang neu thieu tep dau vao (khong tu goi API)."""
    tep_tai_nan = thu_muc_raw / cfg["nguon_du_lieu.tai_nan"]
    tep_thoi_tiet = thu_muc_raw / cfg["nguon_du_lieu.thoi_tiet"]
    tep_ranh_gioi = (
        GOC_DU_AN
        / cfg["duong_dan.external"]
        / cfg["xu_ly_quan.ranh_gioi_quan"]["tep"]
    )
    if not tep_tai_nan.is_file():
        raise LoiNapDuLieuError(
            f"Thieu {tep_tai_nan}. Tai tu thu muc Google Drive cua nhom "
            "va giu nguyen ten tep."
        )
    if not tep_thoi_tiet.is_file():
        raise LoiNapDuLieuError(
            f"Thieu {tep_thoi_tiet}. Giai doan nap se tu tai tu Open-Meteo "
            "khi co mang, hoac tai tu Google Drive cua nhom."
        )
    if not tep_ranh_gioi.is_file():
        raise LoiNapDuLieuError(
            f"Thieu {tep_ranh_gioi}: can de suy quan tu toa do."
        )


def _bao_cao_ghep(cfg: CauHinh, df_ghep: pd.DataFrame) -> dict[str, int]:
    """Dem rieng cac ban ghi khong xac dinh UTC / quan / khong ghep duoc.

    Cac ban ghi nay duoc giu nguyen trong du lieu (khong loai, khong gan gio thay the).
    """
    cot_quan = cfg["xu_ly_quan.cot_quan"]
    cot_nhom = cfg["phan_loai_thoi_tiet.cot_ket_qua"]
    nhan_thieu = cfg["phan_loai_thoi_tiet.nhan_khi_thieu_can_cu"]
    nhan_quan_khong_xd = cfg["xu_ly_quan.nhan_khi_khong_xac_dinh_duoc"]

    bao_cao: dict[str, int] = {"tong_tai_nan": int(len(df_ghep))}
    if "gio_utc" in df_ghep:
        bao_cao["khong_xac_dinh_gio_utc"] = int(df_ghep["gio_utc"].isna().sum())
    if "thoi_gian_dia_phuong" in df_ghep:
        bao_cao["thieu_ngay_gio_dia_phuong"] = int(
            df_ghep["thoi_gian_dia_phuong"].isna().sum()
        )
    if cot_quan in df_ghep:
        # Quan khong xac dinh co the la NaN hoac nhan KHONG_XAC_DINH trong cau hinh.
        bao_cao["khong_xac_dinh_quan"] = int(
            (df_ghep[cot_quan].isna() | df_ghep[cot_quan].eq(nhan_quan_khong_xd)).sum()
        )
    if "quan_suy_tu_toa_do" in df_ghep:
        bao_cao["quan_suy_tu_toa_do"] = int(df_ghep["quan_suy_tu_toa_do"].sum())
    if "thieu_toa_do" in df_ghep:
        bao_cao["thieu_toa_do"] = int(df_ghep["thieu_toa_do"].sum())
    if "_merge" in df_ghep:
        bao_cao["khong_ghep_duoc_thoi_tiet"] = int(
            df_ghep["_merge"].eq("left_only").sum()
        )
    if cot_nhom in df_ghep:
        bao_cao["nhom_thoi_tiet_khong_xac_dinh"] = int(
            df_ghep[cot_nhom].eq(nhan_thieu).sum()
        )
    return bao_cao


def _ghi_cac_bang_chenh_lech(
    cfg: CauHinh, bang_phan_tich: pd.DataFrame, thu_muc_bang: Path
) -> None:
    """Ghi cac bang chenh lech so voi gio kho va thong ke theo nhom ra ket_qua/bang.

    Day la cac bang ma bieu do su dung (cung ham cua TongHopThoiTiet), nen so lieu
    trong tep CSV trung voi so lieu tren hinh. Mot bang loi chi bi canh bao, khong
    lam hong cac bang con lai.
    """
    th = TongHopThoiTiet(bang_phan_tich, cfg["phan_tich"])
    cot_nhom_bc = "nhom"  # ten cot nhom bao cao trong bang tong hop
    cac_bang = {
        "chenh_lech_chung.csv": lambda: th.tinh_chenh_lech_so_voi_gio_kho([]),
        "chenh_lech_theo_khung_gio.csv":
            lambda: th.tinh_chenh_lech_so_voi_gio_kho(["khung_gio"]),
        "chenh_lech_theo_loai_ngay.csv":
            lambda: th.tinh_chenh_lech_so_voi_gio_kho(["loai_ngay"]),
        "chenh_lech_theo_thoi_gian.csv":
            lambda: th.tinh_chenh_lech_so_voi_gio_kho(["khung_gio", "loai_ngay"]),
        "thong_ke_theo_nhom.csv": lambda: th.thong_ke_theo_nhom([cot_nhom_bc]),
    }
    for ten_tep, tao_bang in cac_bang.items():
        try:
            _ghi_csv(tao_bang(), thu_muc_bang / ten_tep)
        except LoiDuAnError as loi:
            logger.warning("Khong ghi duoc %s: %s", ten_tep, loi)


def _doc_bang_quan_gio(cfg: CauHinh, duong_dan: Path) -> pd.DataFrame:
    """Doc lai bang quan-gio da luu, khoi phuc kieu du lieu nhu luc tao."""
    if not duong_dan.is_file():
        raise LoiNapDuLieuError(
            f"Thieu {duong_dan}. Hay chay truoc: python chay.py --giai-doan lam-sach"
        )
    bang = pd.read_csv(duong_dan, encoding="utf-8-sig")
    try:
        bang["gio_utc"] = pd.to_datetime(bang["gio_utc"], utc=True)
        bang["gio_local"] = pd.to_datetime(bang["gio_local"])
        cac_cot_so = [cfg["phan_tich.cot_so_vu"], *cfg["phan_tich.cot_thuong_vong"]]
        for cot in cac_cot_so:
            bang[cot] = bang[cot].astype("Int64")
    except (KeyError, ValueError, TypeError) as loi:
        raise LoiNapDuLieuError(f"Sai cau truc {duong_dan}: {loi}") from loi
    logger.info("Da doc %s: %s", duong_dan, bang.shape)
    return bang


# ============================================================
# SO LIEU CHO tom_tat.json
# ============================================================


def _dem_dong_tai_nan(du_lieu_tho: object) -> int:
    """So dong cua bang tai nan trong du lieu vua nap."""
    if isinstance(du_lieu_tho, Mapping):
        bang = next((v for k, v in du_lieu_tho.items() if "tai" in str(k).lower()), None)
    elif isinstance(du_lieu_tho, (tuple, list)):
        bang = du_lieu_tho[0] if du_lieu_tho else None
    else:
        bang = du_lieu_tho
    if not isinstance(bang, pd.DataFrame):
        raise LoiDuAnError(
            f"Khong xac dinh duoc bang tai nan tu ket qua nap kieu "
            f"{type(du_lieu_tho).__name__}; sua _dem_dong_tai_nan trong chay.py."
        )
    return int(len(bang))


def _bon_khoa_thong_ke(thong_ke: Mapping[str, object]) -> dict[str, int]:
    """Lay dung bon khoa thong ke lam sach bat buoc o muc 5.4 cua de."""
    thieu = [khoa for khoa in KHOA_THONG_KE_LAM_SACH if khoa not in thong_ke]
    if thieu:
        raise LoiDuAnError(
            f"LamSachDuLieu.thong_ke() thieu khoa {thieu}; cac khoa hien co: "
            f"{sorted(thong_ke)}. Hay bo sung de tom_tat.json dung muc 5.4."
        )
    return {khoa: int(thong_ke[khoa]) for khoa in KHOA_THONG_KE_LAM_SACH}


def _doc_so_lieu_lam_sach(thu_muc_bang: Path) -> dict[str, object]:
    """Doc so_dong_tho, so_dong_sach, thong_ke_lam_sach do giai doan lam-sach da luu."""
    tep = thu_muc_bang / TEN_SO_LIEU_LAM_SACH
    if not tep.is_file():
        raise LoiNapDuLieuError(
            f"Thieu {tep}. Hay chay truoc: python chay.py --giai-doan lam-sach"
        )
    return json.loads(tep.read_text(encoding="utf-8"))


def _lay_seed(cfg: CauHinh) -> int:
    for khoa in ("seed", "tai_lap.seed", "chung.seed"):
        gia_tri = _lay_cau_hinh(cfg, khoa, None)
        if gia_tri is not None:
            return int(gia_tri)
    logger.warning("cau_hinh.yaml chua co khoa seed, dung mac dinh %d", SEED_MAC_DINH)
    return SEED_MAC_DINH


def _nguon_du_lieu(cfg: CauHinh) -> list[dict[str, str]]:
    thu_muc_raw = Path(cfg["duong_dan.raw"])
    thu_muc_ngoai = Path(cfg["duong_dan.external"])
    cac_nguon = [
        ("tai nan giao thong NYC", thu_muc_raw / cfg["nguon_du_lieu.tai_nan"]),
        ("thoi tiet theo gio Open-Meteo (UTC v2)",
         thu_muc_raw / cfg["nguon_du_lieu.thoi_tiet"]),
        ("ranh gioi 5 quan NYC",
         thu_muc_ngoai / cfg["xu_ly_quan.ranh_gioi_quan"]["tep"]),
    ]
    return [
        {"ten": ten, "loai": duong_dan.suffix.lstrip(".").lower(),
         "duong_dan": duong_dan.as_posix()}
        for ten, duong_dan in cac_nguon
    ]


def _xay_tom_tat(
    cfg: CauHinh,
    ket_qua: dict[str, object],
    thu_muc_ket_qua: Path,
    thoi_gian_giay: float,
) -> dict[str, object]:
    """Dung noi dung tom_tat.json voi dung cac khoa cap ngoai cung o muc 5.4."""
    so_lieu = _doc_so_lieu_lam_sach(thu_muc_ket_qua / THU_MUC_BANG)
    thong_tin = {
        khoa: _lay_cau_hinh(cfg, f"thong_tin_du_an.{khoa}", mac_dinh)
        for khoa, mac_dinh in THONG_TIN_MAC_DINH.items()
    }
    return {
        "nhom": thong_tin["nhom"],
        "thanh_vien": thong_tin["thanh_vien"],
        "cau_hoi": thong_tin["cau_hoi"],
        "nguon_du_lieu": _nguon_du_lieu(cfg),
        "so_dong_tho": so_lieu["so_dong_tho"],
        "so_dong_sach": so_lieu["so_dong_sach"],
        "thong_ke_lam_sach": so_lieu["thong_ke_lam_sach"],
        "ket_qua": ket_qua,
        "hinh": _liet_ke(thu_muc_ket_qua / THU_MUC_HINH, "*.png"),
        "bang": _liet_ke(thu_muc_ket_qua / THU_MUC_BANG, "*.csv"),
        "seed": _lay_seed(cfg),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(thoi_gian_giay, 1),
    }


def _cap_nhat_tom_tat(
    thu_muc_ket_qua: Path, t_bat_dau: float | None
) -> None:
    """Cap nhat danh sach hinh (va tong thoi gian chay neu co) sau khi ve bieu do."""
    tep = thu_muc_ket_qua / "tom_tat.json"
    if not tep.is_file():
        logger.info("Chua co %s, bo qua cap nhat danh sach hinh", tep)
        return
    tom_tat = json.loads(tep.read_text(encoding="utf-8"))
    tom_tat["hinh"] = _liet_ke(thu_muc_ket_qua / THU_MUC_HINH, "*.png")
    tom_tat["bang"] = _liet_ke(thu_muc_ket_qua / THU_MUC_BANG, "*.csv")
    if t_bat_dau is not None:
        tom_tat["thoi_gian_chay_giay"] = round(time.perf_counter() - t_bat_dau, 1)
    _ghi_json(tep, tom_tat)


# ============================================================
# CAC GIAI DOAN
# ============================================================

def dam_bao_co_du_lieu_thoi_tiet(
    cfg: CauHinh, thu_muc_raw: Path, thu_muc_interim: Path
) -> None:
    """Tai thoi tiet vao data/raw neu chua co; da co thi khong lam gi (chay offline duoc)."""
    tep = thu_muc_raw / str(cfg["nguon_du_lieu.thoi_tiet"])
    if tep.is_file():
        logger.info("Da co %s, khong tai lai", tep)
        return
    logger.info("Chua co %s, tai tu Open-Meteo", tep)
    try:
        NapApiThoiTietHourlyNYC(
            tep,
            cau_hinh=cfg["thoi_tiet"],
            thu_muc_cache=thu_muc_interim / "open_meteo",
        ).tai_va_luu_cache()
    except LoiDuAnError:
        raise
    except OSError as loi:  # loi mang (requests.RequestException ke thua OSError)
        raise LoiNapDuLieuError(
            f"Khong tai duoc du lieu thoi tiet ({loi}). Kiem tra ket noi mang "
            f"hoac chep {tep.name} tu Google Drive vao {tep.parent}."
        ) from loi

def _nap(cfg: CauHinh, thu_muc_raw: Path, thu_muc_interim: Path) -> object:
    """Tai thoi tiet neu thieu, kiem tra dau vao roi nap du lieu tai nan va thoi tiet."""
    dam_bao_co_du_lieu_thoi_tiet(cfg, thu_muc_raw, thu_muc_interim)
    ghep_du_lieu_tai_nan(thu_muc_raw, cfg["nguon_du_lieu.tai_nan"])
    _kiem_tra_dau_vao(cfg, thu_muc_raw)
    du_lieu_tho = nap_du_lieu(thu_muc_raw)
    logger.info("Da nap (tai nan + thoi tiet): %s", getattr(du_lieu_tho, "shape", "?"))
    return du_lieu_tho


def _lam_sach(
    cfg: CauHinh,
    du_lieu_tho: object,
    thu_muc_interim: Path,
    thu_muc_bang: Path,
    tep_quan_gio: Path,
) -> pd.DataFrame:
    """Lam sach, ghep, tao bang quan-gio; ghi so lieu cho tom_tat.json."""
    bo_lam_sach = LamSachDuLieu(cfg)
    df_ghep = bo_lam_sach.xu_ly(du_lieu_tho)

    # Luu file ghep tai nan + thoi tiet (truoc khi tao bang phan tich) vao interim.
    thu_muc_interim.mkdir(parents=True, exist_ok=True)
    df_luu = df_ghep
    if "_merge" in df_luu:
        df_luu = df_luu.assign(_merge=df_luu["_merge"].astype(str))  # chi doi tren ban sao
    df_luu.to_csv(thu_muc_interim / "tai_nan_thoi_tiet.csv", index=False, encoding="utf-8-sig")
    del df_luu

    thong_ke = bo_lam_sach.thong_ke(du_lieu_tho, df_ghep)
    logger.info("Thong ke lam sach: %s", thong_ke)
    _ghi_json(thu_muc_bang / "thong_ke_lam_sach.json", thong_ke)

    bao_cao = _bao_cao_ghep(cfg, df_ghep)
    logger.info("Bao cao ghep: %s", bao_cao)
    _ghi_json(thu_muc_bang / "bao_cao_ghep.json", bao_cao)

    so_dong_tho = _dem_dong_tai_nan(du_lieu_tho)
    so_dong_sach = int(len(df_ghep))
    _ghi_json(
        thu_muc_bang / TEN_SO_LIEU_LAM_SACH,
        {
            "so_dong_tho": so_dong_tho,
            "so_dong_sach": so_dong_sach,
            "thong_ke_lam_sach": _bon_khoa_thong_ke(thong_ke),
        },
    )
    logger.info(
        "Lam sach: vao %d dong, ra %d dong, bi loai %d dong "
        "(ly do: trung ma vu/khoa; ban ghi thieu quan hoac gio UTC duoc giu lai, "
        "khong loai)",
        so_dong_tho, so_dong_sach, so_dong_tho - so_dong_sach,
    )

    bang_phan_tich = tao_bang_phan_tich(df_ghep, bo_lam_sach.thoi_tiet_sach)
    cot_nhom = cfg["phan_loai_thoi_tiet.cot_ket_qua"]
    logger.info(
        "Bang quan-gio: %s. Phan bo nhom thoi tiet:\n%s",
        bang_phan_tich.shape,
        bang_phan_tich[cot_nhom].value_counts(dropna=False).to_string(),
    )
    _ghi_csv(bang_phan_tich, tep_quan_gio)
    return bang_phan_tich


def _phan_tich(
    cfg: CauHinh,
    bang_phan_tich: pd.DataFrame,
    thu_muc_ket_qua: Path,
    t_bat_dau: float,
) -> None:
    """Tong hop, tra loi cau hoi, ghi bang va tom_tat.json."""
    thu_muc_bang = thu_muc_ket_qua / THU_MUC_BANG
    cot_nhom = cfg["phan_loai_thoi_tiet.cot_ket_qua"]
    bang_nhom = tong_hop(bang_phan_tich, [cot_nhom])
    _ghi_csv(bang_nhom, thu_muc_bang / "tong_hop_theo_nhom_thoi_tiet.csv")
    _ghi_cac_bang_chenh_lech(cfg, bang_phan_tich, thu_muc_bang)

    ket_qua = tra_loi_cau_hoi(bang_phan_tich)
    tom_tat = _xay_tom_tat(
        cfg, ket_qua, thu_muc_ket_qua, time.perf_counter() - t_bat_dau
    )
    _ghi_json(thu_muc_ket_qua / "tom_tat.json", tom_tat)
    logger.info(
        "Phan tich: vao %d quan-gio, ra %d nhom thoi tiet, %d chi so trong ket_qua",
        len(bang_phan_tich), len(bang_nhom), len(ket_qua),
    )


def _ve_bieu_do(
    cfg: CauHinh, bang_phan_tich: pd.DataFrame, thu_muc_hinh: Path
) -> None:
    # Truyen cfg de bieu do dung cung cau hinh voi cac buoc truoc.
    bo_hinh = BoVeBieuDo(bang_phan_tich, thu_muc_hinh, cfg).ve_tat_ca()
    for hinh in bo_hinh.danh_sach:
        logger.info("Da ve %s", hinh)
    logger.info(
        "Bieu do: vao %d quan-gio, ra %d hinh", len(bang_phan_tich), len(bo_hinh.danh_sach)
    )


def chay(cfg: CauHinh, giai_doan: str, t_bat_dau: float) -> None:
    """Chay giai doan `giai_doan` (hoac ca bon giai doan neu la tat-ca)."""
    thu_muc_raw = GOC_DU_AN / cfg["duong_dan.raw"]
    thu_muc_interim = GOC_DU_AN / cfg["duong_dan.interim"]
    thu_muc_processed = GOC_DU_AN / cfg["duong_dan.processed"]
    thu_muc_ket_qua = GOC_DU_AN / cfg["duong_dan.ket_qua"]
    thu_muc_hinh = thu_muc_ket_qua / THU_MUC_HINH
    thu_muc_bang = thu_muc_ket_qua / THU_MUC_BANG
    tep_quan_gio = thu_muc_processed / TEN_BANG_QUAN_GIO
    # Git khong luu thu muc rong: tu tao de chay duoc tren may moi.
    for thu_muc in (thu_muc_ket_qua, thu_muc_hinh, thu_muc_bang, thu_muc_interim,
                    thu_muc_processed):
        thu_muc.mkdir(parents=True, exist_ok=True)

    tat_ca = giai_doan == "tat-ca"
    du_lieu_tho = None
    bang_phan_tich = None

    if giai_doan in ("nap", "lam-sach") or tat_ca:
        with _DongHo("Nap du lieu"):
            du_lieu_tho = _nap(cfg, thu_muc_raw, thu_muc_interim)
        if giai_doan == "nap" or tat_ca:
            _bao_xong("nap")

    if giai_doan == "lam-sach" or tat_ca:
        with _DongHo("Lam sach, ghep, tao bang quan-gio"):
            bang_phan_tich = _lam_sach(
                cfg, du_lieu_tho, thu_muc_interim, thu_muc_bang, tep_quan_gio
            )
        du_lieu_tho = None  # giai phong bo nho
        _bao_xong("lam-sach")

    if giai_doan in ("phan-tich", "bieu-do"):
        with _DongHo("Doc bang quan-gio"):
            bang_phan_tich = _doc_bang_quan_gio(cfg, tep_quan_gio)

    if giai_doan == "phan-tich" or tat_ca:
        with _DongHo("Phan tich"):
            _phan_tich(cfg, bang_phan_tich, thu_muc_ket_qua, t_bat_dau)
        _bao_xong("phan-tich")

    if giai_doan == "bieu-do" or tat_ca:
        with _DongHo("Ve bieu do"):
            _ve_bieu_do(cfg, bang_phan_tich, thu_muc_hinh)
        _cap_nhat_tom_tat(thu_muc_ket_qua, t_bat_dau if tat_ca else None)
        _bao_xong("bieu-do")


# ============================================================
# DONG LENH
# ============================================================


def _cau_hinh_log(thu_muc_ket_qua: Path) -> None:
    """Ghi nhat ky vao ket_qua/nhat_ky.log (ghi de lan chay truoc), khong in ra man hinh."""
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(
        thu_muc_ket_qua / "nhat_ky.log", mode="w", encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    )
    goc = logging.getLogger()
    goc.setLevel(logging.INFO)
    for h in list(goc.handlers):  # tranh log lap khi main() duoc goi nhieu lan
        goc.removeHandler(h)
        h.close()
    goc.addHandler(handler)


def _bao_loi(thong_bao: str) -> None:
    print(thong_bao, file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phan tich anh huong thoi tiet den tai nan giao thong NYC."
    )
    parser.add_argument(
        "--giai-doan",
        choices=CAC_GIAI_DOAN,
        default="tat-ca",
        help="Giai doan can chay (mac dinh: tat-ca).",
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Tep cau hinh (mac dinh: cau_hinh.yaml o thu muc goc).",
    )
    args = parser.parse_args(argv)  # giai doan khong hop le: argparse thoat voi ma 2

    t_bat_dau = time.perf_counter()
    try:
        cfg = _doc_cau_hinh(args.cau_hinh)
    except (LoiDuAnError, OSError) as loi:
        _bao_loi(f"Loi cau hinh: {loi}")
        return 1
    _cau_hinh_log(GOC_DU_AN / cfg["duong_dan.ket_qua"])

    try:
        chay(cfg, args.giai_doan, t_bat_dau)
    except LoiDuAnError as loi:
        logger.error("%s: %s", type(loi).__name__, loi)
        _bao_loi(f"Loi {type(loi).__name__}: {loi}")
        return 1
    except KeyboardInterrupt:
        logger.warning("Da huy boi nguoi dung")
        _bao_loi("Da huy boi nguoi dung")
        return 130
    except Exception as loi:  # noqa: BLE001 - traceback day du nam trong nhat_ky.log
        logger.exception("Loi khong du kien")
        _bao_loi(
            f"Loi khong du kien ({type(loi).__name__}): {loi}. "
            "Chi tiet trong ket_qua/nhat_ky.log"
        )
        return 1

    logger.info("Hoan tat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())