"""Script tai bo dem thoi tiet theo gio 5 quan NYC tu Open-Meteo API."""

import logging
from pathlib import Path
import sys
import pandas as pd

THU_MUC_GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC_GOC / "src"))

from nyc_tai_nan.lop_co_so import LoiNapDuLieuError, ThieuCotError  # noqa: E402
from nyc_tai_nan.nap import NapApiThoiTietHourlyNYC, NapTepCsv, nap_du_lieu  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def main() -> None:
    """Xac dinh khoang ngay tu CSV tai nan va tai thoi tiet hourly 5 quan."""
    tep_csv_tn = THU_MUC_GOC / "data/raw/traffic_accidents.csv"
    tep_cache_tt = THU_MUC_GOC / "data/raw/thoi_tiet_nyc_hourly.json"

    bo_nap_tn = NapTepCsv(tep_csv_tn)
    print(f"Dang doc tep CSV tai nan: {bo_nap_tn}")
    df_tn = nap_du_lieu(tep_csv_tn)
    print(f"Da nap {len(df_tn):,} dong tai nan.")

    cot_ngay = next(
        (c for c in df_tn.columns if c.strip().upper() in {"CRASH DATE", "CRASH_DATE"}),
        None,
    )
    if cot_ngay is None:
        raise ThieuCotError("Khong tim thay cot CRASH DATE trong tep CSV tai nan.")

    ngay_hop_le = pd.to_datetime(
        df_tn[cot_ngay], format="%m/%d/%Y", errors="coerce"
    ).fillna(pd.to_datetime(df_tn[cot_ngay], format="mixed", errors="coerce"))
    ngay_hop_le = ngay_hop_le.dropna()
    ngay_hop_le = ngay_hop_le[
        (ngay_hop_le >= "2012-01-01") & (ngay_hop_le <= "2026-11-20")
    ]

    if ngay_hop_le.empty:
        raise LoiNapDuLieuError("CSV khong co ngay tai nan hop le trong khoang da chon.")

    tu_ngay = ngay_hop_le.min().strftime("%Y-%m-%d")
    den_ngay = ngay_hop_le.max().strftime("%Y-%m-%d")
    print(f"Khoang ngay tai nan hop le: {tu_ngay} -> {den_ngay}")

    bo_api_tt = NapApiThoiTietHourlyNYC(duong_dan=tep_cache_tt, thoi_gian_nghi=0.3)
    if not tep_cache_tt.exists():
        print("Dang goi Open-Meteo Hourly API cho 5 quan (chia theo tung nam)...")
        bo_api_tt.tai_va_luu_cache(tu_ngay_tong=tu_ngay, den_ngay_tong=den_ngay)

    df_tt = nap_du_lieu(tep_cache_tt)
    print(
        f"Da nap {len(df_tt):,} ban ghi quan-gio "
        f"({bo_api_tt.kich_thuoc_mb} MB)."
    )


if __name__ == "__main__":
    main()