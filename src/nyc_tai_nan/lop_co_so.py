"""Lop co so: cac ngoai le rieng cua chuong trinh."""


class LoiChuongTrinh(Exception):
    """Lop goc cua moi ngoai le do chuong trinh chu dong phat ra."""


class CauHinhError(LoiChuongTrinh):
    """Tep cau hinh thieu khoa hoac sai gia tri."""


class ThieuCotError(LoiChuongTrinh):
    """Bang du lieu thieu mot cot bat buoc."""


class BangRongError(LoiChuongTrinh):
    """Bang du lieu khong co dong nao."""


class CotToanThieuError(LoiChuongTrinh):
    """Mot cot chi chua gia tri thieu."""


class NguonLoiError(LoiChuongTrinh):
    """Khong doc duoc mot nguon du lieu."""