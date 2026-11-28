"""Ve bieu do ket qua."""
from pathlib import Path

import pandas as pd


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do va luu thanh tep png.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc ghi cac tep png.

    Tra ve:
        Danh sach duong dan cac tep hinh da ghi.
    """
    raise NotImplementedError