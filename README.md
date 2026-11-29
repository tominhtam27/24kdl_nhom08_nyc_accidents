# Phan tich tai nan giao thong New York City

## Cau hoi phan tich

Tại 5 quận của New York City, số vụ tai nạn trên 100 quận–giờ và tỷ lệ vụ có người bị thương hoặc tử vong thay đổi thế nào theo cường độ mưa và tuyết? Nhóm so sánh hai giai đoạn trước và từ năm 2020, đồng thời xem xét chênh lệch giữa giờ có mưa hoặc tuyết và giờ khô ráo vào ban ngày (08:00–16:00) và chiều tối đến sáng (17:00–07:00).

## Nguon du lieu

Bộ dữ liệu nhóm đã kiểm tra bao phủ từ 01/07/2012 đến 27/10/2026.

| Dữ liệu | Tệp trên máy mỗi thành viên | Số bản ghi đã đọc |
|---|---|---:|
| Tai nạn giao thông NYC, bản CSV nhóm lấy từ Hugging Face | `data/raw/traffic_accidents.csv` | 2.301.644 |
| Thời tiết theo giờ của 5 quận, Open-Meteo Historical Weather API | `data/raw/thoi_tiet_nyc_hourly.json` | 627.840 |

**Thư mục tải hai tệp của nhóm:** **[https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7?usp=sharing]**.

Mỗi thành viên tải cả hai tệp, giữ nguyên tên và đặt vào `data/raw/` của bản repo trên máy mình. Git bỏ qua `data/` theo yêu cầu của đề. Các tệp trong `raw/` là đầu vào chỉ đọc của quy trình phân tích.

Khi đóng gói nộp bài, bộ dữ liệu vượt 200 MB nên nhóm chuẩn bị `data/raw/CACH_LAY_DU_LIEU.md` trong tệp ZIP, ghi đường dẫn tải, dung lượng và SHA-256 của từng tệp.

## Cach chay

Từ thư mục gốc của repo, mở PowerShell trên Windows. Khi thiết lập lần đầu, chạy:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force data/raw | Out-Null
```

Sau khi đặt hai tệp từ thư mục chung vào `data/raw/`, kiểm tra bước nạp:

```powershell
.\.venv\Scripts\python.exe tai_du_lieu_thoi_tiet.py
```

Script đọc CSV và JSON có sẵn. Đối chiếu số bản ghi với bảng nguồn dữ liệu ở trên. Nếu chỉ có CSV, script sẽ gọi Open-Meteo để tạo JSON. Để tái lập đúng bộ dữ liệu của nhóm, ưu tiên dùng JSON đã chia sẻ.

Sau khi các mô-đun làm sạch, phân tích và vẽ biểu đồ được tích hợp, lệnh chạy toàn bộ theo thiết kế là:

```powershell
.\.venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

PR #5 đã kiểm tra bước nạp. Lệnh chạy toàn bộ đang chờ tích hợp.

## Cau truc thu muc

| Vị trí | Nội dung |
|---|---|
| `chay.py`, `cau_hinh.yaml` | Điểm vào của quy trình và cấu hình |
| `tai_du_lieu_thoi_tiet.py` | Script chuẩn bị và kiểm tra dữ liệu thời tiết |
| `data/raw/`, `data/external/` | Hai nguồn thô và các bảng tra bổ sung |
| `data/interim/`, `data/processed/` | Dữ liệu trung gian và dữ liệu sạch |
| `src/nyc_tai_nan/` | Mã cấu hình, lớp cơ sở, nạp, làm sạch, phân tích và vẽ biểu đồ |
| `tests/`, `tests/du_lieu_mau/` | Bài kiểm thử và tệp mẫu dưới 100 KB |
| `notebooks/` | Notebook khảo sát ban đầu |
| `ket_qua/` | Hình, bảng, `tom_tat.json` và `nhat_ky.log` |
| `tai_lieu/` | Báo cáo, slide và từ điển dữ liệu |

## Danh sach lop

Các lớp thuộc phần nạp dữ liệu:

| Tên lớp | Tệp trong `src/nyc_tai_nan/` | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` | `lop_co_so.py` | Quy định phương thức đọc và kiểm tra tệp cho các bộ nạp. |
| `LoiDuAnError` | `lop_co_so.py` | Làm lớp gốc cho các ngoại lệ của dự án. |
| `LoiNapDuLieuError` | `lop_co_so.py` | Báo lỗi đọc tệp hoặc tải dữ liệu từ API. |
| `ThieuCotError` | `lop_co_so.py` | Báo bảng đầu vào thiếu cột bắt buộc. |
| `NapTepCsv` | `nap.py` | Đọc CSV tai nạn thành DataFrame. |
| `NapApiThoiTietHourlyNYC` | `nap.py` | Tải thời tiết theo giờ và đọc JSON thành bảng quận–giờ. |

## Quyet dinh lam sach du lieu

Các quy tắc dưới đây là phương án từ khảo sát, chờ xác nhận khi hoàn thiện mô-đun làm sạch.

| Khuyết tật gặp phải | Cách xử lý dự kiến | Lý do |
|---|---|---|
| Thiếu tên quận | Khôi phục từ tọa độ hợp lệ khi xác định được quận, đánh dấu chưa xác định cho các dòng còn lại. | Tránh gán nhầm vụ tai nạn sang một quận khi thiếu căn cứ. |
| Một số bản ghi giống nhau ở các trường mô tả nhưng khác mã vụ | Kiểm tra các trường gốc ngoài mã vụ trước khi loại trùng và ghi lại số dòng bị loại. | Tránh đếm lặp trong thống kê tần suất. |

## Ket qua chinh

Đã xác nhận số bản ghi đầu vào ở mục nguồn dữ liệu. Các chỉ số trả lời câu hỏi phân tích sẽ được bổ sung sau khi chạy toàn bộ quy trình và đối chiếu với `ket_qua/tom_tat.json`.

## Moi truong

Bước nạp đã chạy trên Windows bằng PowerShell và môi trường ảo `.venv`. Thư viện dùng trong bước này gồm pandas và requests. Để ghi nhận đúng phiên bản Python trên máy đã chạy, dùng `.\.venv\Scripts\python.exe --version`.
