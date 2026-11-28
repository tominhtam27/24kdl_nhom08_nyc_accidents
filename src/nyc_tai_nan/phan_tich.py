"""Tong hop so lieu va tra loi cau hoi phan tich."""
import pandas as pd


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
    """
    raise NotImplementedError


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien tu 3 khoa tro len, moi khoa la mot so hoac mot chuoi tra loi.
    """
    raise NotImplementedError