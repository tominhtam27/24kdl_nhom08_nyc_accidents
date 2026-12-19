# HƯỚNG DẪN LẤY DỮ LIỆU

- **Học phần:** Python cho Khoa học Dữ liệu (MTH10605).
- **Lớp:** 24KDL — **Nhóm:** 08.
- **Đề tài:** Phân tích ảnh hưởng của thời tiết đến số vụ tai nạn giao thông tại New York City (2012–2026).

## 1. Đường dẫn tải dữ liệu

Do tổng dung lượng bộ dữ liệu vượt quá 200 MB, nhóm cung cấp dữ liệu qua Google Drive thay vì đính kèm toàn bộ trong tệp ZIP nộp bài, theo mục 7 của đề đồ án.

**Thư mục tải dữ liệu của nhóm:** [Google Drive – Dữ liệu nhóm 08](https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7)

Tải các tệp theo bảng dưới đây, giữ nguyên tên và nội dung, sau đó đặt đúng thư mục. Không chỉnh sửa trực tiếp các tệp dữ liệu gốc.

## 2. Danh sách tệp và vị trí lưu

| Tên tệp | Vị trí lưu | Nội dung và nguồn | Vai trò |
|---|---|---|---|
| `traffic_accidents.csv` | `data/raw/` | Tai nạn giao thông NYC; bản CSV tải từ [Hugging Face](https://huggingface.co/datasets/pavan-data-lab/nyc-traffic-accidents) | Bắt buộc |
| `thoi_tiet_nyc_utc_v2.json` | `data/raw/` | Thời tiết theo giờ của 5 quận; [Open-Meteo Historical Weather API](https://open-meteo.com/), thời gian Unix timestamp quy về UTC | Bắt buộc; phiên bản dùng để tích hợp và phân tích |
| `borough_boundaries.geojson` | `data/external/` | Ranh giới hành chính của 5 quận NYC | Bắt buộc; khôi phục thông tin quận từ tọa độ |
| `thoi_tiet_nyc_hourly.json` | `data/raw/` | Phiên bản dữ liệu thời tiết ban đầu từ Open-Meteo | Đối chiếu, lưu trữ; không cần cho lần chạy chính thức |

Phạm vi nghiên cứu: từ 01/07/2012 đến hết 27/10/2026 theo giờ địa phương New York (`America/New_York`), gồm Manhattan, Brooklyn, Queens, Bronx và Staten Island.

Theo báo cáo, dữ liệu tai nạn có 2.301.644 dòng và 29 cột; mỗi phiên bản thời tiết chứa 627.840 bản ghi quận–giờ. Bản UTC v2 được sử dụng cho lần phân tích chính thức, không thay thế bằng bản hourly ban đầu.

## 3. Dung lượng và mã băm SHA-256

Thông tin được trích từ Bảng A.1, Phụ lục A.2 của báo cáo đồ án. Dùng để đối chiếu đúng phiên bản dữ liệu đã sử dụng.

| Tên tệp | Dung lượng (byte) | SHA-256 |
|---|---:|---|
| `traffic_accidents.csv` | 597795676 | `F35CF1C763DC88C9103FE118BAB6360B55BA30E669218D2A5BF6BCA3B4AFE7C8` |
| `thoi_tiet_nyc_hourly.json` | 33622070 | `CD1055B4BE165E25E31FA8B6BFCCD09BAA75A48E54B4067B1F547D487719F9F8` |
| `thoi_tiet_nyc_utc_v2.json` | 23566283 | `A4C5F19F1AB9C91AA75BFD54EA78113A6C98CBEA57A6852D73E73238A8784995` |
| `borough_boundaries.geojson` | 143529 | `97078B81A8AA677E5192545D4BFFF471C8A7358C72554B69049A0DBF836A7CC9` |

Tổng dung lượng của bốn tệp: 655.127.558 byte.

Tại thư mục gốc của dự án, kiểm tra kích thước và SHA-256 bằng PowerShell:

```powershell
Get-ChildItem data/raw,data/external -File -Recurse |
Where-Object {
    $_.Name -in @(
        "traffic_accidents.csv",
        "thoi_tiet_nyc_hourly.json",
        "thoi_tiet_nyc_utc_v2.json",
        "borough_boundaries.geojson"
    )
} | ForEach-Object {
    [PSCustomObject]@{
        Tep = $_.Name
        DungLuong = $_.Length
        SHA256 = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
    }
} | Format-List
```

Nếu kích thước hoặc mã băm không khớp, cần tải lại phiên bản đúng từ thư mục dữ liệu của nhóm trước khi chạy.

## 4. Cấu trúc thư mục sau khi tải

```text
data/
├── raw/
│   ├── CACH_LAY_DU_LIEU.md
│   ├── traffic_accidents.csv
│   ├── thoi_tiet_nyc_utc_v2.json
│   └── thoi_tiet_nyc_hourly.json  (không bắt buộc)
├── external/
│   └── borough_boundaries.geojson
├── interim/
└── processed/
```

Các thư mục `interim/` và `processed/` chứa dữ liệu sinh ra từ chương trình, không phải dữ liệu đầu vào cần tải.

## 5. Kiểm thử và tái lập kết quả

Từ thư mục gốc của dự án, chạy lần lượt:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Kết quả được lưu trong `ket_qua/`. Đối chiếu các số liệu trong `ket_qua/tom_tat.json` với báo cáo và trình chiếu.

Chương trình sử dụng cấu hình tập trung trong `cau_hinh.yaml`, với seed bằng 42. Nếu thiếu phiên bản thời tiết UTC v2, chương trình hỗ trợ tải từ Open-Meteo khi có kết nối mạng. Tuy nhiên, để tái lập đúng kết quả đã nộp, cần ưu tiên sử dụng tệp đã chia sẻ của nhóm và kiểm tra mã SHA-256; dữ liệu tải lại từ API có thể khác phiên bản ban đầu.

## 6. Ghi nhận nguồn và điều kiện sử dụng

- Dữ liệu tai nạn: NYC Open Data, bản phân phối trên Hugging Face tại đường dẫn nêu ở mục 2. Theo báo cáo, bộ dữ liệu không công bố giấy phép cụ thể; tuân thủ điều khoản của nguồn cung cấp.
- Dữ liệu thời tiết: Open-Meteo Historical Weather API, CC BY 4.0 theo báo cáo; ghi nhận nguồn và mô tả các thay đổi khi xử lý dữ liệu.
- Dữ liệu ranh giới quận: NYC Borough Boundaries; báo cáo không công bố giấy phép cụ thể. Tuân thủ điều khoản của nguồn cung cấp.

Dữ liệu được sử dụng phục vụ mục đích học thuật. Các tệp đầu vào được giữ nguyên; quá trình làm sạch và tích hợp thực hiện bằng mã của dự án.
