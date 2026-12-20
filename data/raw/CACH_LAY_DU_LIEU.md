# HƯỚNG DẪN LẤY DỮ LIỆU

- **Học phần:** Python cho Khoa học Dữ liệu (MTH10605).
- **Lớp:** 24KDL — **Nhóm:** 08.
- **Đề tài:** Phân tích ảnh hưởng của thời tiết đến số vụ tai nạn giao thông tại New York City (2012–2026).

## 1. Dữ liệu nằm ở đâu

Theo hướng dẫn nộp bài, dữ liệu thô được đặt trong `data/raw/` của kho Git, nên **sau khi clone không cần tải thêm gì** để chạy chương trình.

Riêng tệp tai nạn gốc `traffic_accidents.csv` nặng 597.795.676 byte, vượt giới hạn 100 MB mỗi tệp của GitHub. Vì vậy trong kho tệp này được chia thành 8 phần `traffic_accidents_part1.csv` … `traffic_accidents_part8.csv`; mỗi phần có dòng tiêu đề riêng. Khi chạy `chay.py`, chương trình tự ghép 8 phần thành `data/raw/traffic_accidents.csv` nếu tệp này chưa có (xem mục 4).

Bản dữ liệu gốc đầy đủ của nhóm vẫn có trên Google Drive để đối chiếu: [Google Drive – Dữ liệu nhóm 08](https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7). Nếu muốn dùng tệp gốc, tải `traffic_accidents.csv` từ Drive, giữ nguyên tên và đặt vào `data/raw/`; khi tệp này đã có, `chay.py` bỏ qua bước ghép. Không chỉnh sửa trực tiếp các tệp dữ liệu.

## 2. Danh sách tệp và vị trí lưu

| Tên tệp | Vị trí | Nội dung và nguồn | Vai trò |
|---|---|---|---|
| `traffic_accidents_part1.csv` … `part8.csv` | `data/raw/` (trong kho Git) | Tai nạn giao thông NYC, chia từ `traffic_accidents.csv` tải từ [Hugging Face](https://huggingface.co/datasets/pavan-data-lab/nyc-traffic-accidents) | Bắt buộc |
| `traffic_accidents.csv` | `data/raw/` (sinh ra khi chạy `chay.py`, không đưa lên Git) | Tệp ghép từ 8 phần ở trên | Bắt buộc; tự tạo |
| `thoi_tiet_nyc_utc_v2.json` | `data/raw/` (trong kho Git) | Thời tiết theo giờ của 5 quận; [Open-Meteo Historical Weather API](https://open-meteo.com/), thời gian Unix timestamp quy về UTC | Bắt buộc; phiên bản dùng để tích hợp và phân tích |
| `borough_boundaries.geojson` | `data/external/` (trong kho Git) | Ranh giới hành chính của 5 quận NYC | Bắt buộc; khôi phục thông tin quận từ tọa độ |
| `thoi_tiet_nyc_hourly.json` | Chỉ có trên Google Drive, không đưa lên Git | Phiên bản dữ liệu thời tiết ban đầu từ Open-Meteo | Đối chiếu, lưu trữ; không cần cho lần chạy chính thức |
| `open_meteo/` (mỗi năm một tệp JSON) | `data/interim/` (sinh ra khi phải tải thời tiết, không đưa lên Git) | Bộ nhớ đệm (cache) dữ liệu tải từ Open-Meteo; chỉ có khi thiếu `thoi_tiet_nyc_utc_v2.json` | Không bắt buộc; tự tạo |
| `tai_nan_thoi_tiet.csv` | `data/interim/` (sinh ra khi chạy giai đoạn `lam-sach`, không đưa lên Git) | Dữ liệu tai nạn đã làm sạch và ghép với thời tiết theo quận–giờ UTC, trước khi tổng hợp thành bảng phân tích | Dữ liệu trung gian; tự tạo |

Tệp `thoi_tiet_nyc_utc.json` (bản UTC đầu tiên, không có hậu tố `v2`) đã được gỡ khỏi kho vì chương trình không còn sử dụng; chỉ dùng bản `v2`.

Phạm vi nghiên cứu: từ 01/07/2012 đến hết 27/10/2026 theo giờ địa phương New York (`America/New_York`), gồm Manhattan, Brooklyn, Queens, Bronx và Staten Island.

Theo báo cáo, dữ liệu tai nạn có 2.301.644 dòng và 29 cột; mỗi phiên bản thời tiết chứa 627.840 bản ghi quận–giờ. Bản UTC v2 được sử dụng cho lần phân tích chính thức, không thay thế bằng bản hourly ban đầu.

## 3. Dung lượng và mã băm SHA-256

### 3.1. Các tệp trong kho Git

| Tên tệp | Dung lượng (byte) | SHA-256 |
|---|---:|---|
| `traffic_accidents_part1.csv` | 66412839 | `DA96EC0597B294634EFBD9714C95BD427A8B18EED00E731643F22422B82B6A3E` |
| `traffic_accidents_part2.csv` | 66567919 | `4976898A8C43D6131A1CFB05972125DF75EFE5B5BA5A270408CB24D6A6DE62AD` |
| `traffic_accidents_part3.csv` | 67717422 | `0680A54DB9250C83B742E1DCEF43CD1EA85E3FE994E589C07C579F27420D007A` |
| `traffic_accidents_part4.csv` | 68203627 | `BD6B036D3793FF8D70DC8F9DE92AC36FCCC05B5370B1D9C530FB4CA3B8E9478A` |
| `traffic_accidents_part5.csv` | 67829830 | `83E4893F3CAD1B7C9E3F4CA04675A78055073B95925BB2C8E645BF74A3D62E60` |
| `traffic_accidents_part6.csv` | 68480383 | `9099CC3E74249B3D14535169DD73A059CBFCC5877BE92DCC1C8637E7784683ED` |
| `traffic_accidents_part7.csv` | 67439081 | `2E590B95CC125930EDA38F84EF2FCA47F4C73755245FEDA5F79B2C5FFF516FDB` |
| `traffic_accidents_part8.csv` | 45386354 | `50B424678C93E9CB8E648F335A35C25CCACF9302F85D7BA42FB319A8AFAE4968` |
| `thoi_tiet_nyc_utc_v2.json` | 23566283 | `A4C5F19F1AB9C91AA75BFD54EA78113A6C98CBEA57A6852D73E73238A8784995` |
| `borough_boundaries.geojson` | 143529 | `97078B81A8AA677E5192545D4BFFF471C8A7358C72554B69049A0DBF836A7CC9` |

Tổng dung lượng 8 phần tai nạn: 518.037.455 byte.

### 3.2. Tệp gốc trên Google Drive (chỉ để đối chiếu)

Thông tin trích từ Bảng A.1, Phụ lục A.2 của báo cáo đồ án.

| Tên tệp | Dung lượng (byte) | SHA-256 |
|---|---:|---|
| `traffic_accidents.csv` | 597795676 | `F35CF1C763DC88C9103FE118BAB6360B55BA30E669218D2A5BF6BCA3B4AFE7C8` |
| `thoi_tiet_nyc_hourly.json` | 33622070 | `CD1055B4BE165E25E31FA8B6BFCCD09BAA75A48E54B4067B1F547D487719F9F8` |

Lưu ý: 8 phần trong kho được tạo bằng pandas (đọc từng khối 300.000 dòng rồi ghi lại), nên tệp ghép từ các phần **nhỏ hơn và có mã SHA-256 khác** tệp gốc (khoảng 494 MiB so với 570 MiB). Nguyên nhân là pandas chuẩn hóa cách ghi số thực, dấu nháy và kiểu xuống dòng; giá trị dữ liệu và số dòng không đổi. Vì vậy mã SHA-256 của tệp gốc ở mục 3.2 chỉ áp dụng khi dùng chính tệp gốc tải từ Drive. Với bản trong kho, hãy đối chiếu theo từng phần ở mục 3.1.

### 3.3. Kiểm tra bằng PowerShell

Tại thư mục gốc của dự án, chạy:

```powershell
$mong_doi = @(
    @{ Tep = "data/raw/traffic_accidents_part1.csv"; Byte = 66412839; SHA256 = "DA96EC0597B294634EFBD9714C95BD427A8B18EED00E731643F22422B82B6A3E" },
    @{ Tep = "data/raw/traffic_accidents_part2.csv"; Byte = 66567919; SHA256 = "4976898A8C43D6131A1CFB05972125DF75EFE5B5BA5A270408CB24D6A6DE62AD" },
    @{ Tep = "data/raw/traffic_accidents_part3.csv"; Byte = 67717422; SHA256 = "0680A54DB9250C83B742E1DCEF43CD1EA85E3FE994E589C07C579F27420D007A" },
    @{ Tep = "data/raw/traffic_accidents_part4.csv"; Byte = 68203627; SHA256 = "BD6B036D3793FF8D70DC8F9DE92AC36FCCC05B5370B1D9C530FB4CA3B8E9478A" },
    @{ Tep = "data/raw/traffic_accidents_part5.csv"; Byte = 67829830; SHA256 = "83E4893F3CAD1B7C9E3F4CA04675A78055073B95925BB2C8E645BF74A3D62E60" },
    @{ Tep = "data/raw/traffic_accidents_part6.csv"; Byte = 68480383; SHA256 = "9099CC3E74249B3D14535169DD73A059CBFCC5877BE92DCC1C8637E7784683ED" },
    @{ Tep = "data/raw/traffic_accidents_part7.csv"; Byte = 67439081; SHA256 = "2E590B95CC125930EDA38F84EF2FCA47F4C73755245FEDA5F79B2C5FFF516FDB" },
    @{ Tep = "data/raw/traffic_accidents_part8.csv"; Byte = 45386354; SHA256 = "50B424678C93E9CB8E648F335A35C25CCACF9302F85D7BA42FB319A8AFAE4968" },
    @{ Tep = "data/raw/thoi_tiet_nyc_utc_v2.json"; Byte = 23566283; SHA256 = "A4C5F19F1AB9C91AA75BFD54EA78113A6C98CBEA57A6852D73E73238A8784995" },
    @{ Tep = "data/external/borough_boundaries.geojson"; Byte = 143529; SHA256 = "97078B81A8AA677E5192545D4BFFF471C8A7358C72554B69049A0DBF836A7CC9" }
)
foreach ($m in $mong_doi) {
    if (-not (Test-Path $m.Tep)) { Write-Host ("THIEU {0}" -f $m.Tep); continue }
    $f = Get-Item $m.Tep
    $h = (Get-FileHash $f.FullName -Algorithm SHA256).Hash
    $dung = ($f.Length -eq $m.Byte) -and ($h -eq $m.SHA256)
    Write-Host ("{0,-5} {1}" -f $(if ($dung) { "KHOP" } else { "SAI" }), $m.Tep)
}
```

Mọi dòng in `KHOP` cho biết tệp có dung lượng và mã SHA-256 đúng với phiên bản dữ liệu đã sử dụng trong đồ án. Nếu có dòng `THIEU`, kiểm tra lại sự tồn tại và đường dẫn của tệp. Nếu có dòng `SAI`, cần kiểm tra nguyên nhân trước khi thay thế dữ liệu.

Riêng tệp `borough_boundaries.geojson`, kho sử dụng `.gitattributes` để cố định kiểu xuống dòng LF, tránh sai lệch mã SHA-256 do Git tự động chuyển đổi ký tự xuống dòng trên các hệ điều hành khác nhau.

Đối với các bản clone trước khi bổ sung `.gitattributes`, nếu mã băm không khớp, có thể kiểm tra lại sau khi chuẩn hóa CRLF thành LF trong bộ nhớ. Nếu cả dung lượng và mã SHA-256 sau khi chuẩn hóa đều khớp với bảng trên thì nội dung tệp không bị thay đổi ngoài kiểu xuống dòng.

## 4. Cấu trúc thư mục

Sau khi clone:

```text
data/
├── raw/
│   ├── CACH_LAY_DU_LIEU.md
│   ├── traffic_accidents_part1.csv
│   ├── ...
│   ├── traffic_accidents_part8.csv
│   └── thoi_tiet_nyc_utc_v2.json
├── external/
│   └── borough_boundaries.geojson
```

Sau lần chạy `chay.py` đầu tiên, có thêm:

```text
data/
├── raw/
│   └── traffic_accidents.csv      (ghép từ 8 phần, không đưa lên Git)
├── interim/
│   ├── .gitkeep                   (giữ thư mục khi clone; đưa lên Git)
│   ├── open_meteo/                (cache thời tiết, chỉ có khi phải tải từ API)
│   └── tai_nan_thoi_tiet.csv      (tai nạn đã ghép thời tiết, giai đoạn lam-sach)
└── processed/
    └── bang_quan_gio.csv          (bảng quận–giờ dùng cho phân tích)
```

Các thư mục `interim/` và `processed/` chứa dữ liệu sinh ra từ chương trình, không phải dữ liệu đầu vào. Ngoài `data/interim/.gitkeep`, mọi tệp trong hai thư mục này đều bị `.gitignore` loại nên không đưa lên Git. `data/raw/` giữ nguyên là dữ liệu gốc, chỉ đọc; riêng `traffic_accidents.csv` là bản dựng lại từ 8 phần nên không được theo dõi bởi Git.

**Cách ghép 8 phần.** Hàm `ghep_du_lieu_tai_nan` trong `chay.py` sắp xếp các phần theo số thứ tự, giữ dòng tiêu đề của phần 1 và bỏ dòng tiêu đề của các phần sau. Cần còn trống ít nhất 1 GB ổ đĩa. Nếu muốn ghép thủ công bằng Python:

```python
import glob
import pandas as pd

cac_phan = sorted(
    glob.glob("data/raw/traffic_accidents_part*.csv"),
    key=lambda p: int(p.rsplit("part", 1)[-1].split(".")[0]),
)
df = pd.concat((pd.read_csv(f) for f in cac_phan), ignore_index=True)
print(len(df))  # 2301644
```

## 5. Kiểm thử và tái lập kết quả

Từ thư mục gốc của dự án, chạy lần lượt:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Kết quả được lưu trong `ket_qua/`; dữ liệu trung gian nằm ở `data/interim/`, bảng phân tích nằm ở `data/processed/`. Đối chiếu các số liệu trong `ket_qua/tom_tat.json` với báo cáo và trình chiếu.

Chương trình sử dụng cấu hình tập trung trong `cau_hinh.yaml`, với seed bằng 42. Nếu thiếu phiên bản thời tiết UTC v2, giai đoạn `nap` tự tải từ Open-Meteo khi có kết nối mạng (lưu cache theo năm tại `data/interim/open_meteo/`, rồi ghi tệp cuối cùng vào `data/raw/`). Khi đã có `thoi_tiet_nyc_utc_v2.json` trong `data/raw/` (như sau khi clone), chương trình không gọi API và chạy được hoàn toàn offline. Tuy nhiên, để tái lập đúng kết quả đã nộp, cần ưu tiên sử dụng tệp đã có trong kho và kiểm tra mã SHA-256 ở mục 3; dữ liệu tải lại từ API có thể khác phiên bản ban đầu.

## 6. Ghi nhận nguồn và điều kiện sử dụng

- Dữ liệu tai nạn: NYC Open Data, bản phân phối trên Hugging Face tại đường dẫn nêu ở mục 2. Theo báo cáo, bộ dữ liệu không công bố giấy phép cụ thể; tuân thủ điều khoản của nguồn cung cấp.
- Dữ liệu thời tiết: Open-Meteo Historical Weather API, CC BY 4.0 theo báo cáo; ghi nhận nguồn và mô tả các thay đổi khi xử lý dữ liệu.
- Dữ liệu ranh giới quận: NYC Borough Boundaries; báo cáo không công bố giấy phép cụ thể. Tuân thủ điều khoản của nguồn cung cấp.

Dữ liệu được sử dụng phục vụ mục đích học thuật. Các tệp đầu vào được giữ nguyên; quá trình làm sạch và tích hợp thực hiện bằng mã của dự án. Việc chia `traffic_accidents.csv` thành 8 phần chỉ nhằm tuân thủ giới hạn dung lượng của GitHub.