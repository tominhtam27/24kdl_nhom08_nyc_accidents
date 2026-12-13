"""Giao diện nguồn dữ liệu và các ngoại lệ dùng chung."""
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cua chuong trinh, moi ngoai le tu dinh nghia deu ke thua tu day."""


class LoiNapDuLieuError(LoiDuAnError):
    """Loi nap tep, loi goi API hoac sai cau truc du lieu."""


class ThieuCotError(LoiDuAnError):
    """Bang du lieu thieu mot hoac nhieu cot bat buoc."""


class BangRongError(LoiNapDuLieuError):
    """Nguồn tồn tại nhưng không chứa bản ghi."""


class CotToanThieuError(LoiDuAnError):
    """Một cột trong bảng chỉ chứa giá trị thiếu."""


class CauHinhError(LoiDuAnError):
    """Tệp cấu hình thiếu khóa hoặc có giá trị không hợp lệ."""


class NguonDuLieu(ABC):
    """Lop truu tuong dinh nghia giao dien chung cho cac bo nap du lieu.

    Tham so:
        duong_dan: Duong dan tuong doi den tep du lieu tho hoac tep bo dem.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        self.duong_dan = Path(duong_dan)

    @property
    def kich_thuoc_mb(self) -> float:
        """Tra ve dung luong tep tinh bang Megabyte (MB)."""
        if not self.duong_dan.is_file():
            return 0.0
        return round(self.duong_dan.stat().st_size / (1024 * 1024), 2)

    def kiem_tra_tep_ton_tai(self) -> None:
        """Kiem tra tep co ton tai va khong bi rong (0 byte).

        Ngoai le:
            LoiNapDuLieuError: Khi tep khong ton tai hoac dung luong bang 0.
        """
        if not self.duong_dan.is_file():
            raise LoiNapDuLieuError(
                f"Khong tim thay tep du lieu: {self.duong_dan}"
            )
        if self.duong_dan.stat().st_size == 0:
            raise BangRongError(
                f"Tep du lieu bi rong (0 byte): {self.duong_dan}"
            )

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc du lieu tu nguon va tra ve bang pandas DataFrame."""

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"duong_dan='{self.duong_dan.as_posix()}', "
            f"kich_thuoc_mb={self.kich_thuoc_mb})"
        )
