# Phân tích ảnh hưởng của thời tiết đến số vụ tai nạn giao thông tại New York City (2012–2026)

Đồ án cuối kỳ môn Python cho Khoa học Dữ liệu (MTH10605) · Lớp 24KDL · **Nhóm 08** · Giảng viên: Hà Minh Tuấn

| MSSV | Họ tên |
|---|---|
| 24280005 | Tô Minh Tâm |
| 24280016 | Phạm Thị Thiên Mỹ |
| 24280021 | Phạm Như Quỳnh |
| 24280022 | Phan Thị Mỹ Tâm |

Kho mã: <https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents>

## Cau hoi phan tich

Số vụ tai nạn giao thông trên mỗi quận–giờ ở NYC (2012–2026) thuộc các nhóm mưa nhẹ, mưa vừa–lớn, tuyết và sau mưa cao hơn hay thấp hơn bao nhiêu phần trăm so với nhóm khô ráo trong cùng quận, năm, mùa, loại ngày và khung giờ? Mức chênh lệch này khác nhau thế nào giữa ban ngày và chiều tối–đêm, giữa ngày thường và cuối tuần?

**Phương pháp trả lời.** Đơn vị quan sát là quận–giờ. Các ô kiểm soát được xác định theo quận, năm, mùa, loại ngày và khung giờ; hai nhóm mưa vừa và mưa lớn được gộp trước khi xét ngưỡng. Khung giờ tính theo giờ địa phương: ban ngày là 08:00–16:00, chiều tối–đêm là 17:00–07:00, trong đó mốc giờ là giờ bắt đầu của quận–giờ (dạng hh:00) và mỗi quận–giờ bao trùm cả giờ đó. Cụ thể, ban ngày gồm các quận–giờ từ 08:00 đến 16:00 (tức 08:00:00–16:59:59) và chiều tối–đêm gồm các quận–giờ từ 17:00 đến 07:00 (tức 17:00:00–07:59:59); vụ tai nạn lúc 16:59 được làm tròn xuống đầu giờ 16:00 nên thuộc ban ngày. Hai khung phủ kín 24 giờ (9 + 15 quận–giờ mỗi ngày), không bỏ sót giờ nào. Một ô đủ điều kiện so sánh khi nhóm thời tiết đang xét và nhóm khô ráo đều có ít nhất 12 quận–giờ, đồng thời tổng số vụ trong giờ khô lớn hơn 0.

```text
R(K, c) = S(K, c) / n(K, c)                      # tần suất tai nạn trong giờ khô
E(g, c) = n(g, c) × R(K, c)                      # số vụ kỳ vọng
Δ(g)    = ( Σc S(g, c) / Σc E(g, c) − 1 ) × 100% # mức chênh so với giờ khô
```

Trong đó `c` là ô kiểm soát, `g` là nhóm thời tiết đang xét, `K` là nhóm khô ráo, `S` là tổng số vụ và `n` là số quận–giờ. Kết quả tổng hợp theo tổng số vụ thực tế và tổng số vụ kỳ vọng, không lấy trung bình cộng mức chênh của từng ô.

## Nguon du lieu

Phạm vi: năm quận Manhattan, Brooklyn, Queens, Bronx và Staten Island, từ 01/07/2012 đến hết 27/10/2026 theo giờ địa phương New York (`America/New_York`).

| Dữ liệu | Tệp | Số dòng | Nguồn | Giấy phép |
|---|---|---:|---|---|
| Tai nạn giao thông NYC (29 cột) | `data/raw/traffic_accidents_part1.csv` … `part8.csv` (chia từ `traffic_accidents.csv` vì GitHub giới hạn 100 MB mỗi tệp; `chay.py` tự ghép lại thành `traffic_accidents.csv`) | 2.301.644 (tổng 8 phần) | [Hugging Face](https://huggingface.co/datasets/pavan-data-lab/nyc-traffic-accidents) (bản sao của [NYC Open Data – Motor Vehicle Collisions – Crashes](https://data.cityofnewyork.us/d/h9gi-nx95)) | Dữ liệu mở của thành phố New York, dùng theo [Điều khoản sử dụng NYC Open Data](https://opendata.cityofnewyork.us/overview/#termsofuse); bản sao Hugging Face không nêu giấy phép riêng |
| Thời tiết theo giờ – bản UTC | `data/raw/thoi_tiet_nyc_utc_v2.json` | 627.840 | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | CC BY 4.0 |
| Ranh giới 5 quận | `data/external/borough_boundaries.geojson` | 5 | [NYC Borough Boundaries](https://data.cityofnewyork.us/d/wh2p-dxnf) | Dữ liệu mở của thành phố New York, dùng theo [Điều khoản sử dụng NYC Open Data](https://opendata.cityofnewyork.us/overview/#termsofuse) |

- Thời tiết lấy tại một điểm đại diện cho mỗi quận (125.568 giờ mỗi quận, 13 cột sau khi nạp).
- GeoJSON dùng để khôi phục tên quận từ tọa độ.
- Dữ liệu thô giữ nguyên, không sửa. Ý nghĩa, đơn vị và miền giá trị từng cột: [tai_lieu/tu_dien_du_lieu.md](tai_lieu/tu_dien_du_lieu.md).
- Dữ liệu dùng cho mục đích học tập, ghi nhận nguồn và mô tả các bước biến đổi. Với Open-Meteo (CC BY 4.0), nhóm ghi nhận nguồn và nêu rõ các thay đổi dữ liệu.

**Quy ước thời gian và khóa ghép.** Giờ tai nạn (giờ địa phương New York) được chuyển sang UTC rồi làm tròn xuống đầu giờ; thời điểm nhập nhằng hoặc không tồn tại do DST nhận `NaT` và vẫn giữ ngày giờ gốc. Unix timestamp của thời tiết được chuyển sang UTC. Khóa ghép là `(nguon_thoi_tiet, gio_utc)`; giờ địa phương dùng để xác định năm, mùa, loại ngày và khung giờ.

**Tích hợp.** Left join quan hệ N : 1 giữa tai nạn và thời tiết để giữ toàn bộ bản ghi tai nạn; bản ghi không khớp được đánh dấu `left_only`, nhóm thời tiết `KHONG_XAC_DINH`. Sau đó bảng thời tiết được dùng làm khung quan sát, ghép trái 1 : 1 với bảng tai nạn đã tổng hợp theo quận–giờ (627.840 dòng × 11 cột; quận–giờ không có tai nạn nhận số vụ và thương vong bằng 0).

Bảng tai nạn đã làm sạch và ghép thời tiết (trước khi tổng hợp theo quận–giờ) được lưu tại `data/interim/tai_nan_thoi_tiet.csv` để kiểm tra và dùng lại; bảng quận–giờ dùng cho phân tích nằm ở `data/processed/`.

## Cach chay

**1. Dữ liệu đã có sẵn trong kho, không cần tải thêm.** Sau khi clone, các tệp đầu vào nằm ở:

- `data/raw/traffic_accidents_part1.csv` … `traffic_accidents_part8.csv`: dữ liệu tai nạn giao thông, đã chia thành 8 phần vì GitHub giới hạn 100 MB mỗi tệp (xem mục *Dữ liệu tai nạn chia nhiều phần* bên dưới).
- `data/raw/thoi_tiet_nyc_utc_v2.json`: dữ liệu thời tiết theo giờ (UTC) dùng cho phân tích.
- `data/external/borough_boundaries.geojson`: ranh giới các quận.

Dung lượng và SHA-256 của tệp gốc ghi trong `data/raw/CACH_LAY_DU_LIEU.md`. Bản dữ liệu gốc đầy đủ vẫn có trên [Google Drive của nhóm](https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7?usp=sharing) để đối chiếu.

**2. Kiểm tra phiên bản Python, tạo môi trường ảo, cài thư viện, chạy toàn bộ và kiểm thử** (Windows PowerShell, chạy tại thư mục gốc kho).

Trước tiên kiểm tra phiên bản Python trong máy bằng `python --version`. Dự án được chạy thử với Python 3.14.7 (xem mục *Môi trường*); nếu máy đang dùng phiên bản cũ hơn (ví dụ 3.12), hãy cập nhật Python lên phiên bản này. Nên tạo môi trường ảo bằng `python -m venv .venv`, không dùng `py -m venv .venv`: lệnh `py` có thể trỏ tới một phiên bản Python khác với `python` và gây lỗi khi tạo môi trường.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
.\.venv\Scripts\python.exe -m pytest -q
```

Lần chạy đầu tiên, giai đoạn `nap` tự ghép 8 phần thành `data/raw/traffic_accidents.csv` (khoảng 500 MB, mất vài chục giây). Giai đoạn `lam-sach` ghi thêm `data/interim/tai_nan_thoi_tiet.csv` (tệp lớn, dung lượng cỡ tệp tai nạn gốc), vì vậy nên còn trống ít nhất 2 GB ổ đĩa). Từ lần sau, tệp đã có nên bước ghép được bỏ qua.

Chạy từng giai đoạn (mỗi giai đoạn in một dòng dạng `[xong] nap` và ghi chi tiết vào `ket_qua/nhat_ky.log`):

```powershell
.\.venv\Scripts\python.exe chay.py --giai-doan nap
.\.venv\Scripts\python.exe chay.py --giai-doan lam-sach
.\.venv\Scripts\python.exe chay.py --giai-doan phan-tich
.\.venv\Scripts\python.exe chay.py --giai-doan bieu-do
```

**3. Chạy notebook** (`notebooks/`): chạy `chay.py --giai-doan nap` một lần trước để có `data/raw/traffic_accidents.csv`, sau đó mở notebook bằng môi trường `.venv` và chọn *Run All*.

- Mọi đường dẫn, ngưỡng thời tiết, ngưỡng 12 quận–giờ, DPI và seed (`42`) nằm trong `cau_hinh.yaml`; đổi tham số không cần mở tệp `.py`.
- Chương trình chạy offline khi đã có đủ dữ liệu trong `data/raw/` và `data/external/`; các tệp trong `data/interim/`, `data/processed/` và `ket_qua/` đều sinh ra từ mã. Sau khi clone, thư mục `data/interim/` đã có sẵn (nhờ `.gitkeep`) và chương trình tự tạo mọi thư mục còn thiếu.
- `data/interim/` chứa: `open_meteo/` (cache API, chỉ có khi phải tải thời tiết) và `tai_nan_thoi_tiet.csv` (tai nạn đã làm sạch, ghép thời tiết; sinh ở giai đoạn `lam-sach`).
- Kiểm thử không cần mạng và không cần tệp trong `data/`: 110/110 ca kiểm thử thành công.
- Nếu thiếu tệp thời tiết, giai đoạn `nap` tự tải từ Open-Meteo (cần mạng, chỉ lần đầu). Dữ liệu được tải theo từng năm và lưu cache tại `data/interim/open_meteo/`; `data/raw/` chỉ chứa tệp thời tiết cuối cùng, không ghi đè tệp đã có.

## Du lieu tai nan chia nhieu phan

Tệp gốc `traffic_accidents.csv` nặng hơn 500 MB, vượt giới hạn 100 MB mỗi tệp của GitHub, nên được chia bằng pandas thành `traffic_accidents_part1.csv` … `traffic_accidents_part8.csv` (mỗi phần có dòng tiêu đề riêng, khoảng 300.000 dòng, dung lượng khoảng 45–69 MB).

- Khi chạy `chay.py`, hàm `ghep_du_lieu_tai_nan` tự ghép các phần theo thứ tự thành `data/raw/traffic_accidents.csv` nếu tệp này chưa có (chỉ giữ một dòng tiêu đề).
- Tệp ghép được `.gitignore` loại, không đưa lên Git; các phần `part*` mới là bản lưu trong kho.
- Nội dung tương đương tệp gốc; chỉ khác cách pandas viết số thực và dấu nháy nên dung lượng nhỏ hơn.

## Cau truc thu muc

```text
24kdl_nhom08_nyc_accidents/
|-- README.md
|-- PHAN_CONG.md              # bảng phân công và số commit từng thành viên
|-- requirements.txt          # phụ thuộc, ghim phiên bản chính xác
|-- cau_hinh.yaml             # mọi đường dẫn và tham số
|-- pytest.ini                # cấu hình pytest (pythonpath = src, testpaths = tests)
|-- chay.py                   # điểm vào duy nhất của chương trình
|-- .gitignore
|-- data/
|   |-- raw/                  # dữ liệu gốc, chỉ đọc (kèm CACH_LAY_DU_LIEU.md: đường dẫn tải, dung lượng, SHA-256)
|   |   |-- traffic_accidents_part1.csv ... part8.csv   # tai nạn, chia 8 phần
|   |   |-- thoi_tiet_nyc_utc_v2.json                   # thời tiết theo giờ (UTC), dùng trong phân tích
|   |   `-- CACH_LAY_DU_LIEU.md
|   |-- external/             # ranh giới quận (borough_boundaries.geojson)
|   |-- interim/              # dữ liệu trung gian, sinh từ mã (chỉ .gitkeep được đưa lên Git)
|   |   |-- .gitkeep          # giữ thư mục khi clone
|   |   |-- open_meteo/       # cache thời tiết tải từ Open-Meteo, mỗi năm một tệp (chỉ có khi phải tải)
|   |   `-- tai_nan_thoi_tiet.csv   # tai nạn đã làm sạch, ghép thời tiết (trước khi tạo bảng quận–giờ)
|   `-- processed/            # dữ liệu sạch cho khâu phân tích (không đưa lên Git)
|       `-- bang_quan_gio.csv # bảng quận–giờ
|-- src/
|   `-- nyc_tai_nan/
|       |-- __init__.py       # xuất 6 hàm công khai
|       |-- cau_hinh.py       # đọc và kiểm tra cau_hinh.yaml
|       |-- lop_co_so.py      # lớp trừu tượng và ngoại lệ dùng chung
|       |-- nap.py            # nạp dữ liệu
|       |-- lam_sach.py       # làm sạch, ghép, tạo bảng quận–giờ
|       |-- phan_tich.py      # tổng hợp, trả lời câu hỏi
|       `-- bieu_do.py        # vẽ biểu đồ
|-- tests/
|   |-- du_lieu_mau/          # tệp nhỏ dùng cho kiểm thử
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 5 biểu đồ PNG
|   |-- bang/                 # bảng kết quả CSV
|   |-- tom_tat.json          # các số liệu chính
|   `-- nhat_ky.log           # nhật ký lần chạy gần nhất
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md    # ý nghĩa, đơn vị, miền giá trị từng cột
```

`data/raw/` và `data/external/` được đưa lên Git. `data/processed/`, nội dung của `data/interim/` (trừ `.gitkeep`), `.venv/`, `__pycache__/`, `ket_qua/` và tệp ghép `data/raw/traffic_accidents.csv` được loại bởi `.gitignore`.

## Danh sach lop

Chương trình gồm 28 lớp. Sáu hàm công khai (`nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`) là lớp vỏ mỏng, chỉ tạo đối tượng của các lớp dưới đây rồi gọi phương thức.

| Tên lớp | Tệp | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` (trừu tượng) | `lop_co_so.py` | Quy định phương thức `doc()` chung cho mọi nguồn dữ liệu. |
| `NapTepCsv` | `nap.py` | Đọc tệp CSV tai nạn thành DataFrame. |
| `NapApiThoiTietHourlyNYC` | `nap.py` | Đọc (hoặc tải) JSON thời tiết theo giờ và chuyển thành bảng quận–giờ. |
| `BoNapDuLieu` | `nap.py` | Nhận nhiều `NguonDuLieu` và gọi `doc()` trên từng nguồn mà không phân nhánh theo định dạng. |
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml`, kiểm tra giá trị và cấp tham số cho các khâu. |
| `LamSachCoSo` | `lam_sach.py` | Cung cấp các hàm kiểm tra và loại bản ghi trùng dùng chung cho hai lớp làm sạch. |
| `LamSachTaiNan` | `lam_sach.py` | Làm sạch dữ liệu tai nạn: thời gian, quận, tọa độ, thương vong, danh mục. |
| `LamSachThoiTiet` | `lam_sach.py` | Làm sạch dữ liệu thời tiết và phân loại nhóm thời tiết. |
| `GhepDuLieu` | `lam_sach.py` | Ghép tai nạn với thời tiết theo khóa quận–giờ UTC và thống kê kết quả ghép. |
| `LamSachDuLieu` | `lam_sach.py` | Tạo và điều phối `LamSachTaiNan`, `LamSachThoiTiet`, `GhepDuLieu` dùng chung một cấu hình. |
| `TaoBangPhanTich` | `lam_sach.py` | Xây dựng bảng phân tích quận–giờ, bổ sung các quận–giờ không có vụ ghi nhận và tạo các đặc trưng thời gian. |
| `TongHopThoiTiet` | `phan_tich.py` | Tính thống kê, số vụ kỳ vọng và mức chênh so với giờ khô để bảng và biểu đồ dùng chung một công thức. |
| `KetQuaPhanTich` | `phan_tich.py` | Lưu kết quả phân tích, truy xuất theo khóa và chuyển thành từ điển. |
| `BieuDoCoSo` (trừu tượng) | `bieu_do.py` | Định nghĩa `luu()` dùng chung, gọi `ve()` để lớp con tự vẽ. |
| `BieuDoChenhLechThoiTiet` | `bieu_do.py` | Vẽ mức chênh số vụ theo nhóm thời tiết. |
| `BieuDoChenhLechTheoThoiGian` | `bieu_do.py` | Vẽ bản đồ nhiệt mức chênh theo khung giờ và loại ngày. |
| `BieuDoSoGioQuanSat` | `bieu_do.py` | Vẽ cơ cấu quận–giờ đủ điều kiện so sánh. |
| `BieuDoThuongVong` (trừu tượng) | `bieu_do.py` | Cung cấp cách vẽ điểm chung cho hai biểu đồ thương vong. |
| `BieuDoBiThuongMoiVu` | `bieu_do.py` | Vẽ số người bị thương trung bình mỗi vụ theo nhóm thời tiết. |
| `BieuDoTuVongTren1000Vu` | `bieu_do.py` | Vẽ số người tử vong trên 1.000 vụ theo nhóm thời tiết. |
| `BoVeBieuDo` | `bieu_do.py` | Tạo một `TongHopThoiTiet`, truyền cho cả năm biểu đồ và vẽ tất cả. |
| `BoHinhDaVe` | `bieu_do.py` | Lưu danh sách hình đã vẽ và cho truy xuất theo tên hoặc chỉ số. |
| `LoiDuAnError` | `lop_co_so.py` | Lớp gốc (kế thừa `Exception`) của mọi ngoại lệ do nhóm định nghĩa. |
| `LoiNapDuLieuError` | `lop_co_so.py` | Báo lỗi khi tệp không đọc được hoặc dữ liệu tải về sai cấu trúc. |
| `ThieuCotError` | `lop_co_so.py` | Báo bảng đầu vào thiếu cột bắt buộc. |
| `CotToanThieuError` | `lop_co_so.py` | Báo cột thiết yếu có toàn bộ giá trị thiếu. |
| `CauHinhError` | `lop_co_so.py` | Báo cấu hình hoặc tham số không hợp lệ (ví dụ hai bảng trùng tên cột ngoài khóa ghép). |
| `BangRongError` | `lop_co_so.py` | Báo bảng dữ liệu rỗng. |

**Kế thừa.** `NapTepCsv` và `NapApiThoiTietHourlyNYC` kế thừa `NguonDuLieu` và ghi đè `doc()`; các lớp biểu đồ kế thừa `BieuDoCoSo` (hai biểu đồ thương vong qua `BieuDoThuongVong`); `LamSachTaiNan` và `LamSachThoiTiet` kế thừa `LamSachCoSo`; mọi ngoại lệ kế thừa `LoiDuAnError`.

**Quan hệ chứa.** `BoNapDuLieu` nhận các `NguonDuLieu` (kết tập) nên thay nguồn khi kiểm thử không cần sửa bộ nạp; `LamSachDuLieu` tự tạo `LamSachTaiNan`, `LamSachThoiTiet`, `GhepDuLieu` (hợp thành); `BoVeBieuDo` tạo và quản lý `TongHopThoiTiet` dùng chung cho cả năm biểu đồ.

## Quyet dinh lam sach du lieu

Nguyên tắc: ưu tiên bảo toàn bản ghi, chỉ khôi phục khi có căn cứ, không thay dữ liệu thiếu bằng giả định tùy ý.

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Bản ghi trùng (toàn dòng, `COLLISION_ID`, khóa quận–giờ UTC của thời tiết) | Kiểm tra trùng, giữ bản ghi đầu tiên. | Tránh đếm lặp vụ tai nạn và nhân bản bản ghi khi ghép. |
| Nghi trùng theo thời gian và vị trí | Giữ nguyên. | Chưa đủ căn cứ xác định cùng một vụ; loại sẽ làm mất vụ thật. |
| Thiếu thông tin quận | Khôi phục từ tọa độ hợp lệ và ranh giới GeoJSON (470.944 giá trị, 69,79% số vụ thiếu quận). | Tận dụng thông tin địa lý sẵn có để tăng khả năng ghép mà không suy đoán. |
| Tên quận chưa thống nhất | Chuẩn hóa chuỗi, đối chiếu danh sách năm quận hợp lệ. | Thống nhất khóa địa lý giữa hai nguồn, tránh ghép sai khu vực. |
| Tọa độ ngoài phạm vi NYC (8.563 bản ghi) | Chuyển thành giá trị thiếu, giữ quận hợp lệ. | Tránh dùng tọa độ sai để xác định quận; không mất bản ghi. |
| Thiếu tọa độ | Giữ giá trị thiếu và đánh dấu. | Không có căn cứ để khôi phục tọa độ. |
| Ngày giờ dạng chuỗi và Unix timestamp | Chuyển sang datetime UTC; kiểm tra mốc đầu giờ và phạm vi thời gian. | Đồng bộ khóa thời gian giữa hai nguồn. |
| Thời điểm nhập nhằng hoặc không tồn tại do DST (312 khóa) | Gán `NaT` cho `gio_utc`, giữ ngày giờ gốc, báo riêng số lượng. | Không suy đoán lần xuất hiện của giờ lặp; không tự ý loại hay gán giờ thay thế. |
| Thương vong kiểu số thực | Chuyển sang `Int64`. | Số người là số nguyên không âm và phân biệt được thiếu với 0. |
| Thương vong âm hoặc không nguyên | Chuyển thành giá trị thiếu. | Giá trị không hợp lệ không nên đi vào thống kê. |
| Thiếu tổng bị thương (18) / tử vong (31) | Khôi phục khi cả ba thành phần hợp lệ. | Tổng suy ra chắc chắn từ các thành phần. |
| Tổng thương vong không khớp thành phần (14.974 lượt bị thương, 145 lượt tử vong) | Giữ tổng hợp lệ và đánh dấu sai lệch. | Chưa đủ căn cứ biết thành phần hay tổng bị sai. |
| Thiếu địa chỉ, phương tiện, yếu tố góp phần | Giữ nguyên. | Không đủ căn cứ khôi phục. |
| Loại phương tiện và yếu tố góp phần chưa nhất quán | Chuẩn hóa chữ hoa, khoảng trắng, chuỗi rỗng; không gộp nhãn khác nghĩa. | Giảm phân mảnh danh mục mà không đổi ý nghĩa. |
| Giá trị thời tiết ngoài miền hợp lệ; timestamp không tròn giờ | Giá trị sai thành thiếu; loại bản ghi không tròn giờ hoặc trùng khóa; giữ nguyên giá trị 0 hợp lệ. | Bảo đảm khóa ghép hợp lệ; mưa/tuyết bằng 0 không phải dữ liệu thiếu. |
| Thiếu bản ghi thời tiết tại một quận–giờ | Không tự tạo bản ghi thay thế. | Không gán điều kiện thời tiết thiếu căn cứ. |
| Tai nạn không ghép được thời tiết | Left join `many_to_one`, giữ bản ghi, nhóm `KHONG_XAC_DINH`, biến thời tiết để thiếu. | Bảo toàn dữ liệu tai nạn, không nhân bản bản ghi. |
| Vụ không có khóa hợp lệ khi xây bảng phân tích (204.150 vụ, 8,87%) | Không đưa vào bảng quận–giờ nhưng vẫn giữ trong bảng chi tiết; không thay bằng thời tiết trung bình toàn thành phố. | Giữ đúng đơn vị quận–giờ, không làm mờ khác biệt thời tiết giữa các quận. |
| Quận–giờ không có tai nạn | Gán số vụ và thương vong bằng 0; thương vong tổng hợp bằng `sum(min_count=1)`. | Tránh đánh giá cao số vụ trung bình khi chỉ xét giờ có tai nạn. |

**Thống kê làm sạch** (`thong_ke_lam_sach`, trùng `ket_qua/tom_tat.json`): `gia_tri_thieu` = 470993, `ban_ghi_trung` = 0, `kieu_sai` = 17294, `danh_muc_chuan_hoa` = 7210876.

**Kết quả kiểm soát chất lượng (trước → sau):**

| Chỉ tiêu | Trước | Sau |
|---|---:|---:|
| Bản ghi thiếu quận | 674.813 | 203.869 |
| Thiếu tổng số người bị thương | 18 | 0 |
| Thiếu tổng số người tử vong | 31 | 0 |
| Bản ghi có tọa độ ngoài phạm vi | 8.563 | 0 |
| Bản ghi trùng (tai nạn / thời tiết) | 0 / 0 | 0 / 0 |
| Số nhãn loại phương tiện 1 | 1.985 | 1.389 |
| Số nhãn loại phương tiện 2 | 2.222 | 1.553 |
| Số nhãn yếu tố 1 và 2 (mỗi cột) | 70 | 68 |
| Số bản ghi tai nạn | 2.301.644 | 2.301.644 |
| Số bản ghi thời tiết | 627.840 | 627.840 |

Các khuyết tật có thể chồng lấp trên cùng bản ghi nên không cộng trực tiếp. Số vụ đủ điều kiện phân tích: 2.097.494 (91,13%).

**Nhóm thời tiết** (ngưỡng và thứ tự ưu tiên trong `cau_hinh.yaml`): `Kho_rao` (nhóm tham chiếu), `Mua_nhe`, `Mua_vua`, `Mua_lon` (gộp thành mưa vừa–lớn khi tổng hợp), `Tuyet_Bang`, `Sau_mua` (giờ hiện tại không có mưa hoặc tuyết nhưng giờ liền trước tại cùng quận có mưa hoặc tuyết), `KHONG_XAC_DINH` (chỉ dùng trong thống kê mô tả, không đưa vào phép so sánh).

## Ket qua chinh

**Trả lời câu hỏi phân tích.** So với giờ khô cùng quận, năm, mùa, loại ngày và khung giờ, số vụ tai nạn mỗi quận–giờ trong các ô đủ điều kiện cao hơn **5,44% khi mưa nhẹ**, **15,88% khi mưa vừa–lớn**, **9,21% khi có tuyết** và **4,70% sau mưa**. Ở cả bốn nhóm, mức chênh lệch đều cao hơn vào chiều tối–đêm so với ban ngày. Khi gộp hai khung giờ, mức chênh cao hơn vào ngày thường với mưa vừa–lớn, cao hơn vào cuối tuần với tuyết và ít thay đổi theo loại ngày với mưa nhẹ và sau mưa.

**Mức chênh lệch số vụ mỗi quận–giờ so với giờ khô:**

| Nhóm thời tiết | Số quận–giờ đủ điều kiện | Chung (%) | Ban ngày (%) | Chiều tối–đêm (%) | Ngày thường (%) | Cuối tuần (%) |
|---|---:|---:|---:|---:|---:|---:|
| Mưa nhẹ | 76.255 | +5,44 | −1,00 | +13,83 | +5,43 | +5,47 |
| Mưa vừa–lớn | 3.491 | +15,88 | +7,60 | +21,38 | +16,80 | +5,84 |
| Tuyết | 9.651 | +9,21 | +7,91 | +10,74 | +4,05 | +28,19 |
| Sau mưa | 16.523 | +4,70 | −0,99 | +11,02 | +4,58 | +5,48 |

**Diễn giải chính:**

- Mưa vừa–lớn có mức chênh cao nhất, hơn mưa nhẹ 10,44 điểm phần trăm; nhưng mưa nhẹ chiếm khoảng 72% trong 105.920 quận–giờ đủ điều kiện (mưa vừa–lớn 3,30%) nên tổng số vụ vượt kỳ vọng ở mưa nhẹ gấp khoảng 7,47 lần.
- Với mưa nhẹ, số vụ thấp hơn kỳ vọng theo giờ khô 1,00% vào ban ngày nhưng cao hơn 13,83% vào chiều tối–đêm. Nhóm sau mưa có xu hướng tương tự: giảm 0,99% vào ban ngày nhưng tăng 11,02% vào chiều tối–đêm. Mức chênh tổng hợp của cả hai nhóm đều dương.
- Tuyết thấp nhất vào ngày thường (+4,05%), cao nhất vào cuối tuần (+28,19%); mưa vừa–lớn giảm từ +16,80% (ngày thường) xuống +5,84% (cuối tuần); mưa nhẹ gần như không đổi.
- Chỉ 3.491 trong 7.377 quận–giờ mưa vừa–lớn (47,3%) được giữ lại sau các điều kiện so sánh, nên chưa suy rộng +15,88% cho mọi giờ mưa vừa–lớn.
- Mưa vừa–lớn ban ngày: +8,32% vào cuối tuần (112 quận–giờ) và +7,57% vào ngày thường (637 quận–giờ). Chỉ lệch hai vụ là kết quả đảo chiều, nên chưa kết luận được xu hướng.

**Thương vong theo nhóm thời tiết** (tính trên các vụ ghép được thời tiết, chưa điều chỉnh theo quận và thời gian):

| Nhóm thời tiết | Số vụ | Người bị thương trung bình mỗi vụ | Người tử vong trên 1.000 vụ |
|---|---:|---:|---:|
| Giờ khô | 1.684.405 | 0,34 | 1,68 |
| Mưa nhẹ | 275.308 | 0,35 | 1,28 |
| Mưa vừa–lớn | 26.356 | 0,37 | 1,52 |
| Tuyết | 42.722 | 0,25 | 1,15 |
| Sau mưa | 68.703 | 0,35 | 1,41 |

**Năm biểu đồ** (`ket_qua/hinh/`): mức chênh theo nhóm thời tiết; mức chênh theo khung giờ và loại ngày; cơ cấu quận–giờ đủ điều kiện; số người bị thương trung bình mỗi vụ; số người tử vong trên 1.000 vụ.

**Giới hạn của kết quả:**

- Chỉ phản ánh mối liên hệ, chưa chứng minh nhân quả do thiếu dữ liệu lưu lượng giao thông, tốc độ, hành vi người lái và hạ tầng; số vụ giảm không đồng nghĩa rủi ro mỗi chuyến đi giảm.
- Ngưỡng 12 quận–giờ loại ô quá ít quan sát nhưng thu hẹp phạm vi; kết quả có thể đổi theo ngưỡng.
- Thời tiết cấp quận (một điểm đại diện) chưa phản ánh điều kiện tại từng địa điểm; bản ghi thiếu quận hoặc giờ UTC không ghép được và có thể gây sai lệch lựa chọn (8,87% số vụ).
- Chỉ tiêu thương vong chưa điều chỉnh theo biến kiểm soát.
- Chỉ dùng thống kê mô tả, chưa kiểm định giả thuyết hay ước lượng khoảng tin cậy nên chưa khẳng định ý nghĩa thống kê.
- Dữ liệu 2026 chỉ đến 27/10/2026; kết quả tại NYC không suy rộng trực tiếp cho thành phố khác.

## Moi truong

- Hệ điều hành đã chạy thử: Windows 11.
- Phiên bản Python: 3.14.7
- Thư viện chính: pandas 3.1.1, numpy 2.5.5, geopandas 1.2.1 (cùng shapely, pyogrio, pyproj) để khôi phục quận từ tọa độ, matplotlib 3.11.2 để vẽ biểu đồ, PyYAML 6.0.4 để đọc cấu hình, requests 2.34.2 để gọi API thời tiết, pytest 9.2.0 để kiểm thử, ipykernel để chạy notebook.
- Seed: 42.