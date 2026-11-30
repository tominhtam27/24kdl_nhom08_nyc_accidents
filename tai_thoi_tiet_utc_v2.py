"""Tai bo du lieu thoi tiet NYC theo UTC vao mot tep JSON rieng.

Dat file nay tai thu muc goc du an va chay:
    python tai_thoi_tiet_utc_v2.py

File dau ra:
    data/raw/thoi_tiet_nyc_utc_v2.json

Khong ghi de cac tep thoi tiet cu.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Thu muc goc du an: noi chua README.md, cau_hinh.yaml va thu muc src/
THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"

if not THU_MUC_SRC.is_dir():
    raise FileNotFoundError(
        f"Khong tim thay thu muc src: {THU_MUC_SRC}. "
        "Hay dat file nay tai thu muc goc du an."
    )

sys.path.insert(0, str(THU_MUC_SRC))

from nyc_tai_nan.nap import NapApiThoiTietHourlyNYC  # noqa: E402


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def main() -> None:
    """Goi Open-Meteo theo UTC va luu thanh JSON moi."""
    thu_muc_raw = THU_MUC_GOC / "data" / "raw"
    tep_dau_ra = thu_muc_raw / "thoi_tiet_nyc_utc_v2.json"

    # Tao thu muc raw neu chua co.
    thu_muc_raw.mkdir(parents=True, exist_ok=True)

    # Bao ve cac tep cu: khong cho phep ghi de tep v2 da ton tai.
    if tep_dau_ra.exists():
        raise FileExistsError(
            f"Tep dau ra da ton tai: {tep_dau_ra}\n"
            "Khong ghi de du lieu. Neu muon tao ban moi, hay doi ten "
            "tep cu hoac chon ten tep dau ra khac."
        )

    bo_api = NapApiThoiTietHourlyNYC(
        duong_dan=tep_dau_ra,
    )

    logging.info("Bat dau tai du lieu thoi tiet NYC theo UTC.")
    logging.info("Pham vi ngay dia phuong va 5 quan doc tu cau_hinh.yaml.")
    logging.info("Dinh dang timestamp: Unix time (UTC).")
    logging.info("Tep dau ra: %s", tep_dau_ra)

    # force_refresh=True de goi API lai, khong tai su dung cache nam cu.
    bo_api.tai_va_luu_cache(force_refresh=True)

    logging.info("Da tai va luu du lieu thoi tiet UTC thanh cong.")
    logging.info("Tep: %s", tep_dau_ra)
    logging.info("Dung luong: %.2f MB", tep_dau_ra.stat().st_size / (1024 ** 2))


if __name__ == "__main__":
    main()
