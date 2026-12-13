# Phân tích tai nạn giao thông New York City

## 1. Câu hỏi phân tích

Số vụ tai nạn mỗi giờ ở NYC (2012–2026) trong giờ mưa nhẹ, mưa vừa–lớn và tuyết cao hơn (hoặc thấp hơn) bao nhiêu phần trăm so với giờ khô cùng năm, mùa, loại ngày và khung giờ; và mức chênh này khác nhau thế nào giữa ban ngày (08:00–16:00) và chiều tối–đêm (17:00–07:00), ngày thường và cuối tuần?

## 2. Nguồn dữ liệu

Bộ dữ liệu nghiên cứu bao phủ thời gian địa phương từ **00:00 ngày 01/07/2012 đến 23:00 ngày 27/10/2026 tại New York**.

| Dữ liệu | Tệp | Số bản ghi |
|---|---|---:|
| Tai nạn giao thông NYC (CSV nhóm lấy từ Hugging Face) | `data/raw/traffic_accidents.csv` | 2.301.644 |
| Thời tiết theo giờ của 5 quận NYC – bản JSON ban đầu | `data/raw/thoi_tiet_nyc_hourly.json` | 627.840 |
| Thời tiết theo giờ của 5 quận NYC – bản gọi API theo UTC | `data/raw/thoi_tiet_nyc_utc_v2.json` | 627.840 |

**Thư mục tải dữ liệu chung của nhóm:**  
[Google Drive – dữ liệu dự án](https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7?usp=sharing)

Mỗi thành viên tải dữ liệu cần thiết, giữ nguyên tên tệp và đặt trong `data/raw/`. Thư mục `data/` được Git bỏ qua theo quy ước của dự án; các tệp trong `data/raw/` là dữ liệu đầu vào, không chỉnh sửa trực tiếp.

Bản `thoi_tiet_nyc_utc_v2.json` được tạo riêng để phục vụ phương án ghép theo UTC. Tệp này **không ghi đè** hai tệp thời tiết cũ. Khi tái lập kết quả đang sử dụng UTC, cần dùng đúng bản `thoi_tiet_nyc_utc_v2.json` và kiểm tra metadata/phạm vi thời gian của tệp.

Khi đóng gói nộp bài, do dữ liệu có dung lượng lớn, nhóm chuẩn bị `data/raw/CACH_LAY_DU_LIEU.md` trong tệp ZIP, ghi đường dẫn tải, dung lượng và SHA-256 của từng tệp.

## 3. Quy ước thời gian và khóa ghép

Dự án sử dụng hai hệ quy chiếu thời gian với mục đích khác nhau:

- **UTC**: hệ quy chiếu thời gian chuẩn, được dùng làm khóa kỹ thuật để ghép dữ liệu tai nạn và thời tiết khi xác định được thời điểm UTC chính xác.
- **`America/New_York`**: múi giờ địa phương dùng để diễn giải thời điểm tai nạn và thực hiện phân tích theo giờ trong ngày, ban ngày/ban đêm, ngày và mùa tại NYC.

### 3.1. Dữ liệu thời tiết

Bản JSON UTC v2 được gọi từ Open-Meteo với cấu hình:

- `mui_gio_api: UTC`
- `dinh_dang_thoi_gian: unixtime`
- `mui_gio_phan_tich: America/New_York`

Trong JSON, trường `time` là Unix timestamp. Khi nạp dữ liệu, chương trình chuyển đổi thành:

| Cột | Ý nghĩa | Mục đích |
|---|---|---|
| `time` | Unix timestamp UTC | Giá trị thời gian gốc từ API |
| `gio_utc` | Datetime có múi giờ UTC | Khóa thời gian để ghép |
| `gio_local` | Datetime theo `America/New_York` | Phân tích theo giờ địa phương |
| `quan_chuan` | Tên quận đã chuẩn hóa | Khóa quận để ghép |

Kiểm tra trên bản UTC v2 đã cho kết quả:

- 5 quận: Manhattan, Brooklyn, Queens, Bronx và Staten Island.
- 125.568 bản ghi mỗi quận; tổng cộng 627.840 bản ghi.
- Phạm vi UTC: `2012-07-01 04:00:00+00:00` đến `2026-10-28 03:00:00+00:00`.
- Phạm vi quy đổi sang New York: `2012-07-01 00:00:00-04:00` đến `2026-10-27 23:00:00-04:00`.
- Không có Unix timestamp trùng trong từng quận.
- Kiểm tra DST tại New York: ngày 12/03/2023 có 23 giờ địa phương; ngày 05/11/2023 có 25 giờ địa phương.
- Hàm nạp đã đọc bản UTC v2 thành DataFrame kích thước `(627840, 13)`; số `NaT` trong `gio_utc` là 0.

### 3.2. Dữ liệu tai nạn và lưu ý DST

Dữ liệu tai nạn gốc ghi ngày, giờ theo giờ địa phương New York. Không được mặc định rằng chỉ cần gắn một độ lệch UTC cố định (UTC-5 hoặc UTC-4) cho toàn bộ dữ liệu.

Vào ngày kết thúc DST, giờ địa phương 01:00–01:59 xuất hiện hai lần; vào ngày bắt đầu DST, một khoảng giờ địa phương không tồn tại. Với bản ghi tai nạn không đủ thông tin để xác định lần xuất hiện hoặc UTC offset, cần đánh dấu riêng/để thiếu khóa UTC thay vì tự suy đoán.

Vì vậy:

1. Giữ nguyên ngày giờ gốc của tai nạn.
2. Tạo `gio_local` để phục vụ phân tích theo giờ NYC.
3. Chỉ tạo `gio_utc` cho bản ghi có thể xác định thời điểm UTC một cách đáng tin cậy.
4. Khi ghép, sử dụng `quan_chuan` và `gio_utc` theo quy ước chung sau khi hai nguồn đã được làm sạch riêng.
5. Báo cáo riêng số bản ghi không xác định được UTC và số bản ghi không ghép được; không tự động loại bỏ hoặc gán giờ thay thế.

## 4. Cài đặt môi trường

Từ thư mục gốc của repository, mở PowerShell trên Windows. Khi thiết lập lần đầu:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force data/raw | Out-Null
```

## 5. Nạp dữ liệu

### 5.1. Tải lại dữ liệu thời tiết theo UTC

Đặt script `tai_thoi_tiet_utc_v2.py` tại thư mục gốc repository. Script gọi lớp `NapApiThoiTietHourlyNYC` trong `src/nyc_tai_nan/nap.py` và lưu tệp mới:

`data/raw/thoi_tiet_nyc_utc_v2.json`

Chạy:

```powershell
.\.venv\Scripts\python.exe -m py_compile src/nyc_tai_nan/nap.py
.\.venv\Scripts\python.exe tai_thoi_tiet_utc_v2.py
```

Script được thiết kế để không ghi đè tệp UTC v2 nếu tệp đích đã tồn tại. Muốn tạo một bản mới, cần chủ động đổi tên hoặc sao lưu tệp hiện có và điều chỉnh tên đầu ra trong script.

### 5.2. Đọc và kiểm tra dữ liệu thời tiết UTC v2

Từ thư mục gốc repository, mở Python:

```powershell
.\.venv\Scripts\python.exe
```

Sau đó:

```python
from src.nyc_tai_nan.nap import nap_du_lieu

df_tt_utc = nap_du_lieu(
    "data/raw/thoi_tiet_nyc_utc_v2.json"
)

print(df_tt_utc.shape)
print(
    df_tt_utc[
        ["time", "gio_utc", "gio_local", "quan_chuan"]
    ].head()
)
print("NaT trong gio_utc:", df_tt_utc["gio_utc"].isna().sum())
print(df_tt_utc["quan_chuan"].value_counts())
```

Kết quả đã kiểm tra trên bản dữ liệu hiện tại:

```text
Kích thước: (627840, 13)
NaT trong gio_utc: 0
```

### 5.3. Dữ liệu tai nạn

Đặt `traffic_accidents.csv` tại `data/raw/traffic_accidents.csv`. Có thể kiểm tra bước nạp CSV bằng:

```python
from src.nyc_tai_nan.nap import nap_du_lieu

df_tai_nan = nap_du_lieu(
    "data/raw/traffic_accidents.csv"
)

print(df_tai_nan.shape)
print(df_tai_nan.head())
```

Các bước làm sạch, ghép, phân tích và vẽ biểu đồ cần được chạy theo phiên bản pipeline đã được nhóm tích hợp và kiểm thử. Không xem lệnh chạy toàn bộ là sẵn sàng nếu các mô-đun hoặc điểm vào tương ứng chưa được merge.

## 6. Cấu trúc thư mục

| Vị trí | Nội dung |
|---|---|
| `chay.py`, `cau_hinh.yaml` | Điểm vào quy trình (nếu đã tích hợp) và cấu hình dùng chung |
| `tai_thoi_tiet_utc_v2.py` | Script tải riêng dữ liệu thời tiết theo UTC |
| `data/raw/` | CSV tai nạn và JSON thời tiết; không commit lên Git |
| `data/external/` | Bảng tra hoặc dữ liệu bổ sung từ bên ngoài |
| `data/interim/` | Dữ liệu trung gian |
| `data/processed/` | Dữ liệu đã làm sạch |
| `src/nyc_tai_nan/` | Mã cấu hình, lớp cơ sở, nạp, làm sạch, phân tích và vẽ biểu đồ |
| `tests/` | Bài kiểm thử và dữ liệu mẫu |
| `notebooks/` | Notebook khảo sát ban đầu |
| `ket_qua/` | Hình, bảng, `tom_tat.json` và `nhat_ky.log` |
| `tai_lieu/` | Báo cáo, slide và từ điển dữ liệu |

## 7. Các lớp và mô-đun nạp dữ liệu

| Tên | Tệp | Trách nhiệm |
|---|---|---|
| `NguonDuLieu` | `src/nyc_tai_nan/lop_co_so.py` | Quy định phương thức đọc và kiểm tra tệp cho các bộ nạp |
| `LoiDuAnError` | `src/nyc_tai_nan/lop_co_so.py` | Lớp gốc cho ngoại lệ của dự án |
| `LoiNapDuLieuError` | `src/nyc_tai_nan/lop_co_so.py` | Báo lỗi đọc tệp hoặc tải dữ liệu từ API |
| `ThieuCotError` | `src/nyc_tai_nan/lop_co_so.py` | Báo bảng đầu vào thiếu cột bắt buộc |
| `NapTepCsv` | `src/nyc_tai_nan/nap.py` | Đọc CSV tai nạn thành DataFrame |
| `NapApiThoiTietHourlyNYC` | `src/nyc_tai_nan/nap.py` | Tải thời tiết theo giờ và đọc JSON thành bảng quận–giờ |
| `nap_du_lieu` | `src/nyc_tai_nan/nap.py` | Hàm tiện ích nạp dữ liệu theo đường dẫn |

## 8. Quyết định làm sạch dữ liệu

Các quy tắc dưới đây là định hướng xử lý; cần đối chiếu với phiên bản `lam_sach.py` và kết quả kiểm thử thực tế trước khi xem là quy tắc đã triển khai hoàn chỉnh.

| Vấn đề | Hướng xử lý | Lưu ý |
|---|---|---|
| Thiếu tên quận ở dữ liệu tai nạn | Khôi phục từ tọa độ hợp lệ khi xác định được quận; đánh dấu chưa xác định nếu không đủ căn cứ | Không tự gán quận |
| Bản ghi có dấu hiệu trùng | Đối chiếu các trường gốc, mã vụ, loại phương tiện và thông tin liên quan trước khi loại | Ghi lại số dòng bị loại và tiêu chí |
| Giờ tai nạn nhập nhằng do DST | Giữ giờ địa phương; chỉ tạo UTC khi xác định được offset/thời điểm | Không tự suy đoán lần 01:00 |
| Quận hoặc thời gian không xác định | Giữ nhãn trạng thái riêng và báo cáo số lượng | Không âm thầm loại khỏi dữ liệu |
| Dữ liệu thời tiết thiếu | Kiểm tra theo từng biến, quận và thời điểm | Phân biệt giá trị thiếu với giá trị bằng 0 |

## 9. Kiểm thử

Kiểm tra cú pháp mô-đun nạp:

```powershell
.\.venv\Scripts\python.exe -m py_compile src/nyc_tai_nan/nap.py
```

Chạy các bài kiểm thử hiện có:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Khi cập nhật quy ước thời gian hoặc cấu trúc dữ liệu, cần kiểm thử tối thiểu:

- Đọc CSV tai nạn và JSON thời tiết.
- Unix timestamp được diễn giải là UTC.
- `gio_local` được chuyển đổi bằng `America/New_York`.
- Ngày chuyển DST có 23 giờ và 25 giờ địa phương tương ứng.
- Không có timestamp UTC trùng trong cùng quận.
- Xử lý riêng các bản ghi tai nạn không xác định được UTC.
- Khóa quận và khóa thời gian có cùng kiểu dữ liệu trước khi ghép.

## 10. Kết quả hiện có

Đã kiểm tra bước nạp dữ liệu thời tiết UTC v2 với 5 quận, tổng cộng 627.840 bản ghi. DataFrame đọc được có kích thước `(627840, 13)` và không có giá trị `NaT` trong `gio_utc`. Kiểm tra chuyển đổi giờ địa phương tại hai ngày DST năm 2023 cho kết quả 23 giờ vào ngày 12/03/2023 và 25 giờ vào ngày 05/11/2023 ở cả 5 quận.

Các chỉ số trả lời câu hỏi nghiên cứu và kết quả ghép cuối cùng sẽ được cập nhật sau khi tích hợp, kiểm thử `lam_sach.py`, `phan_tich.py`, `bieu_do.py` và đối chiếu với `ket_qua/tom_tat.json`.

## 11. Môi trường

Bước nạp dữ liệu đã được chạy trên Windows bằng PowerShell trong môi trường ảo `.venv`. Các thư viện sử dụng trong bước nạp gồm pandas, requests và PyYAML (được cài theo `requirements.txt`).

Kiểm tra phiên bản Python:

```powershell
.\.venv\Scripts\python.exe --version
```
