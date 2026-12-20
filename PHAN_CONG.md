# Phân công công việc – Nhóm 08 (MTH10605, lớp 24KDL)

Đề tài: Số vụ tai nạn mỗi giờ ở NYC (2012–2026) trong giờ mưa nhẹ, mưa vừa–lớn và tuyết cao hơn (hoặc thấp hơn) bao nhiêu phần trăm so với giờ khô cùng năm, mùa, loại ngày và khung giờ; và mức chênh này khác nhau thế nào giữa ban ngày (08:00–16:00) và chiều tối–đêm (17:00–07:00), ngày thường và cuối tuần?



| MSSV | Họ tên | Mô-đun và lớp phụ trách | Số commit |
|---|---|---|---|
| 24280005 | Tô Minh Tâm | **Chính:** `cau_hinh.py` (`CauHinh`, `@classmethod tu_tep_yaml`); `lop_co_so.py` (lớp trừu tượng `NguonDuLieu`, các lớp ngoại lệ `LoiDuAnError`, `LoiNapDuLieuError`, `CauHinhError`, `ThieuCotError`, `BangRongError`, `CotToanThieuError`); `nap.py` (các lớp con của `NguonDuLieu`, `BoNapDuLieu`, hàm `nap_du_lieu`, tải dữ liệu Open-Meteo và quản lý cache); `chay.py` (điểm vào, argparse, logging, điều phối pipeline và tự động tải thời tiết khi thiếu); `cau_hinh.yaml`.<br>**Phụ:** `README.md`, `requirements.txt`, `pytest.ini`, `PHAN_CONG.md`, đóng gói zip nộp bài, báo cáo mục 1 và 8, slide trang 5–6. | 28 |
| 24280016 | Phạm Thị Thiên Mỹ | **Chính:** `lam_sach.py` (`LamSachDuLieu`: loại bản ghi trùng, chuẩn hoá danh mục, hợp nhất nguồn, `@staticmethod` chuẩn hoá chuỗi, `@property` đếm ô thiếu/bản ghi trùng; hàm `lam_sach`, `thong_ke_lam_sach`, `tao_bang_phan_tich`); `tai_lieu/tu_dien_du_lieu.md`.<br>**Phụ:** bảng "Quyết định làm sạch dữ liệu", báo cáo mục 2 và 3, slide trang 3–4. | 24 |
| 24280022 | Phan Thị Mỹ Tâm | **Chính:** `phan_tich.py` (`TongHopThoiTiet`, hàm `tong_hop`, `tra_loi_cau_hoi`); `ket_qua/tom_tat.json`; `tests/test_nap.py`; `tests/test_lam_sach.py`; `tests/du_lieu_mau/`.<br>**Phụ:** báo cáo mục 5 (bảng số), 6 và 7, slide trang 1, 2, 10, 11. | 10 |
| 24280021 | Phạm Như Quỳnh | **Chính:** `bieu_do.py` (lớp trừu tượng `BieuDoCoSo` và các lớp con `BieuDoChenhLechThoiTiet`, `BieuDoChenhLechTheoThoiGian`, `BieuDoSoGioQuanSat`, `BieuDoBiThuongMoiVu`, `BieuDoTuVongTren1000Vu`; `BoHinhDaVe` với `__getitem__`, `__len__`, `__repr__`; `BoVeBieuDo`; hàm `ve_bieu_do`); `tests/test_phan_tich.py`; `tests/test_bieu_do.py`; sơ đồ lớp.<br>**Phụ:** báo cáo mục 4 và 5 (biểu đồ), chủ trì slide, soạn trang 7–9 và trang 5–6. | 11 |
| | **Tổng cộng** | | **56** |

**Ghi chú:** Số commit được thống kê trên nhánh `main` tại thời điểm 16/12/2026, không tính merge commit; các tên tác giả Git có cùng địa chỉ email được gộp theo từng thành viên.
