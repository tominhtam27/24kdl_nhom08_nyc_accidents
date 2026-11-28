"""Lam sach du lieu."""
import pandas as pd


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu, khong sua bang dau vao.

    Tham so:
        df: bang du lieu tho.

    Tra ve:
        Bang moi da lam sach.

    Ngoai le:
        ThieuCotError: khi thieu mot cot bat buoc.
    """
    raise NotImplementedError


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o, so dong da xu ly giua hai bang.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien co dung 4 khoa: gia_tri_thieu, ban_ghi_trung, kieu_sai,
        danh_muc_chuan_hoa.
    """
    raise NotImplementedError