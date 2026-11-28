"""Nap du lieu tu cac nguon."""
from pathlib import Path

import pandas as pd


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap du lieu tho tu thu muc nguon.

    Tham so:
        duong_dan: thu muc chua cac tep du lieu tho.

    Tra ve:
        Bang du lieu tho da hop nhat cac nguon.

    Ngoai le:
        NguonLoiError: khi khong doc duoc mot nguon.
    """
    raise NotImplementedError