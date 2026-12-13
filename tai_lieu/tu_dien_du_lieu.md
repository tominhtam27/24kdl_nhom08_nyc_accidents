# Tu dien du lieu

Bang sau lam sach, moi dong la mot vu tai nan da ghep voi thoi tiet theo gio.

| Cot | Kieu | Y nghia | Don vi / mien gia tri |
|---|---|---|---|
| collision_id | int64 | Ma dinh danh vu tai nan | So nguyen duong, duy nhat |
| thoi_diem | datetime64 | Thoi diem xay ra vu tai nan | TODO: mui gio |
| gio_utc | datetime64 | Gio tron (UTC) dung de ghep voi thoi tiet | TODO |
| thu_trong_tuan | int8 | Thu trong tuan | 0 = Thu Hai ... 6 = Chu Nhat |
| gio_trong_ngay | int8 | Gio trong ngay | 0 den 23 |
| borough | category | Quan (borough) | TODO: danh sach gia tri |
| zip_code | string | Ma buu chinh | TODO |
| vi_do | float64 | Vi do | Do, TODO: mien hop le cua NYC |
| kinh_do | float64 | Kinh do | Do, TODO: mien hop le cua NYC |
| ten_duong | string | Ten duong chinh da chuan hoa | AVENUE thanh AVE, STREET thanh ST |
| so_nguoi_bi_thuong | Int64 | Tong so nguoi bi thuong | Nguoi, tu 0 tro len |
| so_nguoi_tu_vong | Int64 | Tong so nguoi tu vong | Nguoi, tu 0 tro len |
| loai_xe_1 | category | Loai phuong tien thu nhat | TODO |
| nhiet_do | float64 | Nhiet do khong khi | do C, TODO xac nhan |
| luong_mua | float64 | Luong mua trong gio | mm |
| tuyet | float64 | Luong tuyet trong gio | cm |
| toc_do_gio | float64 | Toc do gio | km/h, TODO xac nhan |
| do_che_phu_may | float64 | Do che phu may | % |

## Chữ ký 6 hàm công khai

Các mô-đun của nhóm sử dụng sáu hàm dưới đây theo mục 5.2 của đề.

```python
from pathlib import Path
import pandas as pd

# nap.py
def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame: ...

# lam_sach.py
def lam_sach(df: pd.DataFrame) -> pd.DataFrame: ...

def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]: ...

# phan_tich.py
def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame: ...

def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]: ...

# bieu_do.py
def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]: ...
```
