"""Diem vao du an: phan tich anh huong thoi tiet den tai nan giao thong NYC.

Chay tu thu muc goc repository (PowerShell):

  Quy trinh chinh (nap -> lam sach/ghep -> phan tich -> ve bieu do)
    .\\.venv\\Scripts\\python.exe chay.py                    # chay het
    .\\.venv\\Scripts\\python.exe chay.py --buoc lam_sach    # dung sau buoc lam sach
    .\\.venv\\Scripts\\python.exe chay.py --buoc phan_tich   # dung sau buoc phan tich
    .\\.venv\\Scripts\\python.exe chay.py --tu-bang-quan-gio # bo qua nap/lam sach,
                                                           # doc data/processed/bang_quan_gio.csv
    .\\.venv\\Scripts\\python.exe chay.py --luu-ghep         # luu them bang tai nan da ghep
    .\\.venv\\Scripts\\python.exe chay.py -v                 # log DEBUG

  Tac vu phu (moi lan chay mot tac vu, khong chay quy trinh chinh)
    .\\.venv\\Scripts\\python.exe chay.py --kiem-thu         # pytest tests/
    .\\.venv\\Scripts\\python.exe chay.py --tao-mau          # tests/tao_du_lieu_mau.py
    .\\.venv\\Scripts\\python.exe chay.py --notebook         # chay notebooks/*.ipynb
    .\\.venv\\Scripts\\python.exe chay.py --kiem-tra-ket-qua # tu kiem tra bang_quan_gio.csv (khong can pytest)

Dau vao quy trinh chinh (khong goi API, khong ghi de data/raw):
    data/raw/traffic_accidents.csv
    data/raw/thoi_tiet_nyc_utc_v2.json   (tai bang tai_thoi_tiet_utc_v2.py)
    data/external/borough_boundaries.geojson

Dau ra (cac thu muc duoc tu tao neu chua co, nen chay duoc tren may moi):
    data/processed/bang_quan_gio.csv
    ket_qua/tom_tat.json
    ket_qua/nhat_ky.log                  (chi ghi khi chay quy trinh chinh)
    ket_qua/bang/tong_hop_theo_nhom_thoi_tiet.csv
    ket_qua/bang/chenh_lech_chung.csv, chenh_lech_theo_khung_gio.csv,
                 chenh_lech_theo_loai_ngay.csv, chenh_lech_theo_thoi_gian.csv,
                 thong_ke_theo_nhom.csv   (cac bang dung de ve bieu do)
    ket_qua/bang/thong_ke_lam_sach.json, bao_cao_ghep.json
    ket_qua/hinh/h1..h5_*.png            (ten tep lay tu bieu_do.ten_tep trong cau_hinh.yaml)
    ket_qua/notebook_da_chay/            (khi dung --notebook; khong sua notebook goc)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

GOC_DU_AN = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC_DU_AN / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from nyc_tai_nan.bieu_do import BoVeBieuDo  # noqa: E402
from nyc_tai_nan.cau_hinh import CauHinh  # noqa: E402
from nyc_tai_nan.lam_sach import LamSachDuLieu, tao_bang_phan_tich  # noqa: E402
from nyc_tai_nan.lop_co_so import LoiDuAnError, LoiNapDuLieuError  # noqa: E402
from nyc_tai_nan.nap import nap_du_lieu  # noqa: E402
from nyc_tai_nan.phan_tich import TongHopThoiTiet, tong_hop, tra_loi_cau_hoi  # noqa: E402

logger = logging.getLogger("chay")

CAC_BUOC = ("nap", "lam_sach", "phan_tich", "bieu_do")
TEN_BANG_QUAN_GIO = "bang_quan_gio.csv"
THU_MUC_HINH = "hinh"  # ket_qua/hinh: cac tep png
THU_MUC_BANG = "bang"  # ket_qua/bang: bang so lieu va bao cao kiem tra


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


class _DongHo:
    """Ghi log va do thoi gian tung buoc."""

    def __init__(self, ten: str) -> None:
        self.ten = ten

    def __enter__(self) -> "_DongHo":
        logger.info("=== %s ===", self.ten)
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *_: object) -> None:
        logger.info("%s xong sau %.1f giay", self.ten, time.perf_counter() - self.t0)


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
            f"Thieu {tep_thoi_tiet}. Tai tu Google Drive hoac tao bang "
            "tai_thoi_tiet_utc_v2.py (chay.py khong tu goi API)."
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
            f"Thieu {duong_dan}. Hay chay truoc: python chay.py --buoc lam_sach"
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
# QUY TRINH CHINH
# ============================================================


def chay(
    cfg: CauHinh,
    buoc_cuoi: str,
    luu_ghep: bool,
    tu_bang_quan_gio: bool,
) -> None:
    thu_muc_raw = GOC_DU_AN / cfg["duong_dan.raw"]
    thu_muc_processed = GOC_DU_AN / cfg["duong_dan.processed"]
    thu_muc_ket_qua = GOC_DU_AN / cfg["duong_dan.ket_qua"]
    thu_muc_hinh = thu_muc_ket_qua / THU_MUC_HINH
    thu_muc_bang = thu_muc_ket_qua / THU_MUC_BANG
    tep_quan_gio = thu_muc_processed / TEN_BANG_QUAN_GIO
    # Git khong luu thu muc rong: tu tao de chay duoc tren may moi.
    for thu_muc in (thu_muc_ket_qua, thu_muc_hinh, thu_muc_bang, thu_muc_processed):
        thu_muc.mkdir(parents=True, exist_ok=True)
    cot_nhom = cfg["phan_loai_thoi_tiet.cot_ket_qua"]
    gioi_han = CAC_BUOC.index(buoc_cuoi)

    if tu_bang_quan_gio:
        # Bo qua nap va lam sach, dung lai bang da luu.
        with _DongHo("1-2. Doc lai bang quan-gio"):
            bang_phan_tich = _doc_bang_quan_gio(cfg, tep_quan_gio)
    else:
        # ---------- 1. NAP ----------
        with _DongHo("1. Nap du lieu"):
            _kiem_tra_dau_vao(cfg, thu_muc_raw)
            df_tho = nap_du_lieu(thu_muc_raw)
            logger.info("Da nap (tai nan + thoi tiet): %s", df_tho.shape)
        if gioi_han == 0:
            return

        # ---------- 2. LAM SACH + GHEP ----------
        with _DongHo("2. Lam sach, ghep, tao bang quan-gio"):
            bo_lam_sach = LamSachDuLieu(cfg)
            df_ghep = bo_lam_sach.xu_ly(df_tho)
            thong_ke = bo_lam_sach.thong_ke(df_tho, df_ghep)
            logger.info("Thong ke lam sach: %s", thong_ke)
            _ghi_json(thu_muc_bang / "thong_ke_lam_sach.json", thong_ke)

            bao_cao = _bao_cao_ghep(cfg, df_ghep)
            logger.info("Bao cao ghep: %s", bao_cao)
            _ghi_json(thu_muc_bang / "bao_cao_ghep.json", bao_cao)

            if luu_ghep:
                _ghi_csv(
                    df_ghep.drop(columns=["_merge"], errors="ignore"),
                    thu_muc_processed / "tai_nan_da_ghep.csv",
                )

            bang_phan_tich = tao_bang_phan_tich(df_ghep, bo_lam_sach.thoi_tiet_sach)
            logger.info(
                "Bang quan-gio: %s. Phan bo nhom thoi tiet:\n%s",
                bang_phan_tich.shape,
                bang_phan_tich[cot_nhom].value_counts(dropna=False).to_string(),
            )
            _ghi_csv(bang_phan_tich, tep_quan_gio)
        del df_tho, df_ghep  # giai phong bo nho
        if gioi_han == 1:
            return

    # ---------- 3. PHAN TICH ----------
    with _DongHo("3. Phan tich"):
        bang_nhom = tong_hop(bang_phan_tich, [cot_nhom])
        _ghi_csv(bang_nhom, thu_muc_bang / "tong_hop_theo_nhom_thoi_tiet.csv")

        _ghi_cac_bang_chenh_lech(cfg, bang_phan_tich, thu_muc_bang)

        tom_tat = tra_loi_cau_hoi(bang_phan_tich)
        _ghi_json(thu_muc_ket_qua / "tom_tat.json", tom_tat)
        logger.info("tom_tat.json co %d chi so", len(tom_tat))
    if gioi_han == 2:
        return

    # ---------- 4. BIEU DO ----------
    with _DongHo("4. Ve bieu do"):
        # Truyen cfg de bieu do dung cung cau hinh voi cac buoc truoc.
        bo_hinh = BoVeBieuDo(bang_phan_tich, thu_muc_hinh, cfg).ve_tat_ca()
        for hinh in bo_hinh.danh_sach:
            logger.info("Da ve %s", hinh)


# ============================================================
# TAC VU PHU: KIEM THU, DU LIEU MAU, NOTEBOOK
# ============================================================


def _chay_lenh(lenh: list[str]) -> int:
    """Chay lenh con tai goc du an; cho phep import ca `nyc_tai_nan` va `src.nyc_tai_nan`."""
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        p for p in (str(GOC_DU_AN), str(GOC_DU_AN / "src"), env.get("PYTHONPATH")) if p
    )
    logger.info("Chay: %s", " ".join(lenh))
    return subprocess.run(lenh, cwd=GOC_DU_AN, env=env).returncode


def chay_kiem_thu() -> int:
    """Chay pytest tren thu muc tests/."""
    thu_muc = GOC_DU_AN / "tests"
    if not thu_muc.is_dir():
        logger.error("Khong thay thu muc %s", thu_muc)
        return 1
    if importlib.util.find_spec("pytest") is None:
        logger.error("Chua cai pytest: pip install -r requirements.txt")
        return 1
    return _chay_lenh([sys.executable, "-m", "pytest", "tests", "-q"])


def tao_du_lieu_mau() -> int:
    """Chay tests/tao_du_lieu_mau.py de tao lai tests/du_lieu_mau/."""
    tep = GOC_DU_AN / "tests" / "tao_du_lieu_mau.py"
    if not tep.is_file():
        logger.error("Khong thay %s", tep)
        return 1
    return _chay_lenh([sys.executable, str(tep)])


def chay_notebook(thu_muc_ket_qua: Path) -> int:
    """Chay cac notebook trong notebooks/; ban da chay luu vao ket_qua/notebook_da_chay/.

    Notebook goc khong bi sua.
    """
    cac_notebook = sorted((GOC_DU_AN / "notebooks").glob("*.ipynb"))
    if not cac_notebook:
        logger.error("Khong thay notebook nao trong notebooks/")
        return 1
    if importlib.util.find_spec("nbconvert") is None:
        logger.error(
            "Chua cai nbconvert. Cai: pip install nbconvert ipykernel "
            "(khong nam trong requirements.txt vi chi can khi chay notebook)."
        )
        return 1

    thu_muc_ra = thu_muc_ket_qua / "notebook_da_chay"
    thu_muc_ra.mkdir(parents=True, exist_ok=True)
    for nb in cac_notebook:
        ma = _chay_lenh(
            [
                sys.executable, "-m", "jupyter", "nbconvert",
                "--to", "notebook", "--execute",
                "--ExecutePreprocessor.timeout=1800",
                "--output-dir", str(thu_muc_ra),
                "--output", f"{nb.stem}.da_chay",
                str(nb),
            ]
        )
        if ma != 0:
            logger.error("Notebook %s loi (ma %d)", nb.name, ma)
            return ma
        logger.info("Da luu ban chay: %s", thu_muc_ra / f"{nb.stem}.da_chay.ipynb")
    return 0


def kiem_tra_ket_qua(cfg: CauHinh) -> int:
    """Tu kiem tra cac bat bien cua bang quan-gio da luu, khong can pytest.

    Doc data/processed/bang_quan_gio.csv (va bao_cao_ghep.json neu co), in PASS/FAIL
    tung muc. Tra ve 0 neu tat ca PASS, nguoc lai 1.
    """
    thu_muc_ket_qua = GOC_DU_AN / cfg["duong_dan.ket_qua"]
    bang = _doc_bang_quan_gio(
        cfg, GOC_DU_AN / cfg["duong_dan.processed"] / TEN_BANG_QUAN_GIO
    )
    cot_quan = cfg["xu_ly_quan.cot_quan"]
    cot_so_vu = cfg["phan_tich.cot_so_vu"]
    cot_nhom = cfg["phan_loai_thoi_tiet.cot_ket_qua"]
    mui_gio = cfg["thoi_tiet.mui_gio_phan_tich"]
    pham_vi = cfg["thoi_tiet.pham_vi"]
    so_quan = len(cfg["thoi_tiet.diem_do"])

    nhan_quan_khong_xd = cfg["xu_ly_quan.nhan_khi_khong_xac_dinh_duoc"]
    cac_quan_chuan = set(cfg["thoi_tiet.diem_do"])

    cot_can = [cot_quan, "gio_utc", "gio_local", cot_nhom, "nam", "mua",
               "loai_ngay", "khung_gio", cot_so_vu]
    cot_thieu = [c for c in cot_can if c not in bang.columns]
    if cot_thieu:
        logger.error("[FAIL] %s thieu cot: %s", TEN_BANG_QUAN_GIO, cot_thieu)
        return 1

    ket_qua: list[tuple[str, bool, str]] = []

    def them(ten: str, dat: bool, chi_tiet: str = "") -> None:
        ket_qua.append((ten, bool(dat), chi_tiet))

    # 1-2. Moi quan co dung so gio that (da tinh DST) trong pham vi nghien cuu.
    #      Nhan quan khong xac dinh (neu co) la nhom phu: duoc phep xuat hien,
    #      nhung 5 quan chuan bat buoc phai day du.
    tu = pd.Timestamp(pham_vi["tu_ngay"]).tz_localize(mui_gio)
    den = (pd.Timestamp(pham_vi["den_ngay"]) + pd.Timedelta(days=1)).tz_localize(mui_gio)
    so_gio = len(pd.date_range(tu, den, freq="h", inclusive="left"))
    theo_quan = bang.groupby(cot_quan).size()
    quan_co = set(theo_quan.index)
    quan_la = quan_co - cac_quan_chuan - {nhan_quan_khong_xd}
    quan_thieu = cac_quan_chuan - quan_co
    them("Chi co 5 quan chuan (+ nhan quan khong xac dinh)",
         not quan_la and not quan_thieu,
         f"quan la: {sorted(quan_la)}, thieu: {sorted(quan_thieu)}"
         if (quan_la or quan_thieu) else "")
    sai_gio = theo_quan[theo_quan != so_gio]
    them("Moi quan co dung so gio", sai_gio.empty,
         f"mong doi {so_gio:,} gio/quan; sai: {sai_gio.to_dict()}" if len(sai_gio)
         else f"{len(theo_quan)} quan x {so_gio:,} gio")

    # 3. Khoa (quan, gio_utc) khong trung.
    them("Khong trung khoa (quan, gio_utc)",
         not bang.duplicated([cot_quan, "gio_utc"]).any())

    # 4. Cac cot khoa/phan tich khong thieu.
    cot_khoa = [cot_quan, "gio_utc", "gio_local", cot_nhom, "nam", "mua",
                "loai_ngay", "khung_gio", cot_so_vu]
    thieu = {c: int(bang[c].isna().sum()) for c in cot_khoa if bang[c].isna().any()}
    them("Cac cot khoa khong thieu gia tri", not thieu, str(thieu) if thieu else "")

    # 5. So vu hop le.
    so_vu = bang[cot_so_vu].dropna()
    them("so_vu la so nguyen khong am", bool((so_vu >= 0).all()),
         f"tong = {int(so_vu.sum()):,}, lon nhat 1 quan-gio = {int(so_vu.max())}")

    # 6. gio_local nhat quan voi gio_utc theo mui gio phan tich.
    local_lai = bang["gio_utc"].dt.tz_convert(mui_gio).dt.tz_localize(None)
    them("gio_local khop gio_utc doi sang " + mui_gio, bool((local_lai == bang["gio_local"]).all()))

    # 7. Nhan nhom thoi tiet nam trong tap da thong nhat.
    hop_le = set(cfg["phan_loai_thoi_tiet.thu_tu"]) | {
        cfg["phan_loai_thoi_tiet.nhan_khi_thieu_can_cu"]}
    la = set(bang[cot_nhom].unique()) - hop_le
    them("Nhan nhom thoi tiet hop le", not la, f"nhan la: {sorted(la)}" if la else "")

    # 8. Khung gio phu du 24h, mua du 4 mua, loai ngay du 2 loai.
    them("Du 2 khung gio, 2 loai ngay, 4 mua",
         bang["khung_gio"].nunique() == 2 and bang["loai_ngay"].nunique() == 2
         and bang["mua"].nunique() == 4,
         f"{sorted(bang['khung_gio'].unique())}, {sorted(bang['loai_ngay'].unique())}, "
         f"{sorted(bang['mua'].unique())}")

    # 9. Doi chieu voi bao_cao_ghep.json: tong so vu = tai nan da ghep duoc thoi tiet.
    tep_bao_cao = thu_muc_ket_qua / THU_MUC_BANG / "bao_cao_ghep.json"
    if tep_bao_cao.is_file():
        bc = json.loads(tep_bao_cao.read_text(encoding="utf-8"))
        da_ghep = bc["tong_tai_nan"] - bc["khong_ghep_duoc_thoi_tiet"]
        them("Tong so_vu = tai nan da ghep duoc thoi tiet", int(so_vu.sum()) == da_ghep,
             f"tong so_vu {int(so_vu.sum()):,} vs {da_ghep:,} "
             f"({bc['tong_tai_nan']:,} - {bc['khong_ghep_duoc_thoi_tiet']:,})")
    else:
        logger.info("[BO QUA] Khong co %s, bo qua doi chieu bao cao ghep", tep_bao_cao)

    # Thong tin tham khao (khong tinh PASS/FAIL).
    logger.info("Phan bo nhom thoi tiet (so quan-gio):\n%s",
                bang[cot_nhom].value_counts(dropna=False).to_string())
    trung_binh = bang.groupby(cot_nhom)[cot_so_vu].mean().round(3)
    logger.info("So vu trung binh moi quan-gio theo nhom (chua kiem soat nam/mua/gio):\n%s",
                trung_binh.to_string())

    for ten, dat, chi_tiet in ket_qua:
        logger.info("[%s] %s%s", "PASS" if dat else "FAIL", ten,
                    f" -- {chi_tiet}" if chi_tiet else "")
    so_loi = sum(not dat for _, dat, _ in ket_qua)
    logger.info("Ket qua: %d/%d muc dat", len(ket_qua) - so_loi, len(ket_qua))
    return 0 if so_loi == 0 else 1


# ============================================================
# DONG LENH
# ============================================================


def _cau_hinh_log(thu_muc_ket_qua: Path, chi_tiet: bool, ghi_tep: bool) -> None:
    dinh_dang = logging.Formatter(
        "%(asctime)s %(levelname)-7s %(name)s: %(message)s", "%H:%M:%S"
    )
    cac_handler: list[logging.Handler] = [logging.StreamHandler()]
    if ghi_tep:  # chi quy trinh chinh moi ghi de nhat_ky.log
        thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
        cac_handler.append(
            logging.FileHandler(
                thu_muc_ket_qua / "nhat_ky.log", mode="w", encoding="utf-8"
            )
        )
    goc = logging.getLogger()
    goc.setLevel(logging.DEBUG if chi_tiet else logging.INFO)
    for h in list(goc.handlers):  # tranh log lap khi main() duoc goi nhieu lan
        goc.removeHandler(h)
        h.close()
    for h in cac_handler:
        h.setFormatter(dinh_dang)
        goc.addHandler(h)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phan tich anh huong thoi tiet den tai nan giao thong NYC."
    )
    chinh = parser.add_argument_group("quy trinh chinh")
    chinh.add_argument(
        "--buoc",
        choices=CAC_BUOC,
        default=CAC_BUOC[-1],
        help="Chay den het buoc nay (mac dinh: bieu_do = chay het).",
    )
    chinh.add_argument(
        "--tu-bang-quan-gio",
        action="store_true",
        help=f"Bo qua nap/lam sach, doc data/processed/{TEN_BANG_QUAN_GIO} "
        "(can da chay buoc lam_sach it nhat mot lan).",
    )
    chinh.add_argument(
        "--luu-ghep",
        action="store_true",
        help="Luu them bang tai nan da ghep thoi tiet (lon) vao data/processed.",
    )

    phu = parser.add_argument_group("tac vu phu (chay rieng, khong chay quy trinh chinh)")
    nhom = phu.add_mutually_exclusive_group()
    nhom.add_argument("--kiem-thu", action="store_true", help="Chay pytest tests/.")
    nhom.add_argument(
        "--tao-mau", action="store_true", help="Chay tests/tao_du_lieu_mau.py."
    )
    nhom.add_argument(
        "--notebook", action="store_true", help="Chay notebooks/*.ipynb (can nbconvert)."
    )
    nhom.add_argument(
        "--kiem-tra-ket-qua",
        action="store_true",
        help=f"Tu kiem tra {TEN_BANG_QUAN_GIO} da luu (khong can pytest).",
    )

    parser.add_argument("-v", "--verbose", action="store_true", help="Log DEBUG.")
    args = parser.parse_args(argv)

    la_tac_vu_phu = (args.kiem_thu or args.tao_mau or args.notebook
                     or args.kiem_tra_ket_qua)
    if la_tac_vu_phu and (args.tu_bang_quan_gio or args.luu_ghep or args.buoc != CAC_BUOC[-1]):
        parser.error("Tac vu phu (--kiem-thu/--tao-mau/--notebook/--kiem-tra-ket-qua) khong dung chung tuy chon quy trinh chinh.")
    if args.tu_bang_quan_gio and args.buoc in ("nap", "lam_sach"):
        parser.error("--tu-bang-quan-gio chi dung voi --buoc phan_tich hoac bieu_do.")
    if args.tu_bang_quan_gio and args.luu_ghep:
        parser.error("--luu-ghep can chay buoc lam sach, khong dung voi --tu-bang-quan-gio.")

    try:
        cfg = CauHinh.tu_tep_yaml()
    except LoiDuAnError as loi:
        print(f"Loi cau hinh: {loi}", file=sys.stderr)
        return 1
    thu_muc_ket_qua = GOC_DU_AN / cfg["duong_dan.ket_qua"]
    _cau_hinh_log(thu_muc_ket_qua, args.verbose, ghi_tep=not la_tac_vu_phu)

    if args.kiem_thu:
        return chay_kiem_thu()
    if args.tao_mau:
        return tao_du_lieu_mau()
    if args.notebook:
        return chay_notebook(thu_muc_ket_qua)
    if args.kiem_tra_ket_qua:
        try:
            return kiem_tra_ket_qua(cfg)
        except LoiDuAnError as loi:
            logger.error("%s: %s", type(loi).__name__, loi)
            return 1

    try:
        chay(cfg, args.buoc, args.luu_ghep, args.tu_bang_quan_gio)
    except LoiDuAnError as loi:
        logger.error("%s: %s", type(loi).__name__, loi)
        return 1
    except KeyboardInterrupt:
        logger.warning("Da huy boi nguoi dung")
        return 130
    except Exception:  # noqa: BLE001 - ghi day du traceback vao nhat_ky.log
        logger.exception("Loi khong du kien")
        return 1

    logger.info("Hoan tat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())