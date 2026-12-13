# Phân tích tai nạn giao thông New York City

## 1. Câu hỏi phân tích

Số vụ tai nạn mỗi giờ ở NYC (2012–2026) trong giờ mưa nhẹ, mưa vừa–lớn và tuyết cao hơn (hoặc thấp hơn) bao nhiêu phần trăm so với giờ khô cùng năm, mùa, loại ngày và khung giờ; và mức chênh này khác nhau thế nào giữa ban ngày (08:00–16:00) và chiều tối–đêm (17:00–07:00), ngày thường và cuối tuần?

## 2. Nguồn dữ liệu

Đồ án sử dụng hai nguồn dữ liệu chính độc lập là dữ liệu tai nạn giao thông và dữ liệu thời tiết lịch sử tại New York City (NYC), kết hợp với dữ liệu ranh giới hành chính để hỗ trợ khôi phục thông tin quận bị thiếu.

**Phạm vi nghiên cứu:** Từ ngày 01/07/2012 đến hết ngày 27/10/2026 theo giờ địa phương New York (`America/New_York`), bao gồm năm quận: BRONX, BROOKLYN, MANHATTAN, QUEENS và STATEN ISLAND.

| Dữ liệu | Nguồn | Tệp | Số bản ghi |
|---|---|---|---:|
| Tai nạn giao thông NYC | Hugging Face | `data/raw/traffic_accidents.csv` | 2.301.644 |
| Thời tiết theo giờ của 5 quận – bản JSON ban đầu | Open-Meteo | `data/raw/thoi_tiet_nyc_hourly.json` | 627.840 |
| Thời tiết theo giờ của 5 quận – bản gọi API theo UTC | Open-Meteo | `data/raw/thoi_tiet_nyc_utc_v2.json` | 627.840 |
| Ranh giới hành chính | NYC Department of City Planning | `data/external/borough_boundaries.geojson` | 5 quận |

**Nguồn và tài liệu tham khảo:**

- Dữ liệu tai nạn giao thông: Tệp CSV gồm 29 cột được nhóm tải từ Hugging Face. URL bộ dữ liệu và giấy phép sử dụng cần được bổ sung.
- [NYC Open Data – Motor Vehicle Collisions – Crashes](https://data.cityofnewyork.us/d/h9gi-nx95): Tài liệu tham khảo về cấu trúc và ý nghĩa các biến tai nạn giao thông.
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api): Nguồn dữ liệu thời tiết lịch sử theo giờ, gồm các thông tin về nhiệt độ, lượng mưa, lượng tuyết, tốc độ gió, độ che phủ mây và mã thời tiết.
- [NYC Borough Boundaries](https://data.cityofnewyork.us/d/wh2p-dxnf): Nguồn dữ liệu ranh giới hành chính, phục vụ việc khôi phục thông tin quận từ tọa độ địa lý.

Dữ liệu tai nạn và thời tiết được ghép theo quận và giờ UTC. Đơn vị quan sát của bảng phân tích là quận – giờ.

Bản `thoi_tiet_nyc_utc_v2.json` được tạo riêng để phục vụ phương án ghép theo UTC và không ghi đè các tệp thời tiết cũ. Khi tái lập kết quả, cần sử dụng đúng phiên bản này và kiểm tra metadata, múi giờ và phạm vi thời gian của tệp.

**Thư mục tải dữ liệu chung của nhóm:**

[Google Drive – dữ liệu dự án](https://drive.google.com/drive/folders/1TzViYZq862PsWG7_atoi7QqYf-_zFkL7?usp=sharing)

Mỗi thành viên tải dữ liệu cần thiết, giữ nguyên tên tệp và đặt đúng thư mục:

- `data/raw/`: Dữ liệu tai nạn và thời tiết.
- `data/external/`: Dữ liệu ranh giới hành chính.

Thư mục `data/` được Git bỏ qua theo quy ước của dự án. Các tệp dữ liệu đầu vào được giữ nguyên, không chỉnh sửa trực tiếp trong quá trình xử lý.

Khi đóng gói nộp bài, do dữ liệu có dung lượng lớn, nhóm chuẩn bị `data/raw/CACH_LAY_DU_LIEU.md` trong tệp ZIP, ghi đường dẫn tải, dung lượng và SHA-256 của từng tệp.

Chi tiết về cấu trúc, kiểu dữ liệu, ý nghĩa, đơn vị đo và miền giá trị của các biến được trình bày trong [Từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md).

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

Các quyết định làm sạch được xây dựng dựa trên kết quả khảo sát dữ liệu ban đầu (EDA), đặc điểm của từng nguồn dữ liệu và mục tiêu phân tích mối liên hệ giữa điều kiện thời tiết và tai nạn giao thông theo đơn vị quận – giờ.

### Bảng quyết định làm sạch

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Bản ghi trùng lặp | Kiểm tra trùng toàn bộ dòng, sau đó kiểm tra trùng `COLLISION_ID` đối với dữ liệu tai nạn và trùng khóa quận – giờ UTC đối với dữ liệu thời tiết. Giữ bản ghi xuất hiện đầu tiên. | Tránh đếm lặp vụ tai nạn và nhân bản bản ghi khi ghép hai nguồn dữ liệu. |
| Tên quận chưa chuẩn hóa hoặc không hợp lệ | Chuẩn hóa chữ in hoa, loại bỏ khoảng trắng thừa và đối chiếu với danh sách năm quận NYC. Chuyển giá trị không hợp lệ thành NA. | Thống nhất khóa địa lý giữa hai nguồn và tránh ghép sai khu vực. |
| Tọa độ bị thiếu hoặc ngoài phạm vi kiểm tra | Chuyển thành phần tọa độ không hợp lệ thành NA, tạo cờ đánh dấu và giữ thông tin quận hợp lệ đã được ghi nhận. | Tránh sử dụng tọa độ sai để xác định quận, đồng thời hạn chế mất dữ liệu không cần thiết. |
| Thiếu thông tin quận | Khôi phục quận bằng cách đối chiếu tọa độ hợp lệ với ranh giới hành chính. Chỉ bổ sung khi xác định được duy nhất một quận. | Tận dụng thông tin địa lý sẵn có để tăng khả năng ghép dữ liệu mà không suy đoán tùy ý. |
| Ngày giờ sai định dạng hoặc không đồng nhất múi giờ | Chuyển ngày giờ tai nạn sang Datetime, gắn múi giờ New York, chuyển sang UTC và làm tròn xuống đầu giờ. Chuyển Unix timestamp của thời tiết sang Datetime UTC và kiểm tra mốc đầu giờ. Các thời điểm không hợp lệ hoặc không xác định duy nhất do DST được chuyển thành NaT. | Đồng bộ khóa thời gian, tránh ghép sai do khác biệt định dạng và chuyển đổi giờ mùa hè. |
| Giá trị thương vong không hợp lệ | Chuyển các cột thương vong sang kiểu `Int64`. Giá trị âm, không nguyên, không hữu hạn hoặc không phải số được chuyển thành NA. | Bảo đảm số người thương vong là số nguyên không âm và phân biệt giá trị thiếu với giá trị 0. |
| Thiếu hoặc sai lệch tổng số người thương vong | Khôi phục tổng bị thiếu khi đầy đủ ba thành phần tương ứng hợp lệ. Nếu tổng ban đầu hợp lệ nhưng khác tổng các thành phần, giữ nguyên tổng và tạo cờ sai lệch. | Tận dụng dữ liệu sẵn có nhưng không tự ý thay đổi giá trị khi chưa đủ căn cứ xác định thành phần nào bị sai. |
| Danh mục nguyên nhân và loại phương tiện chưa thống nhất | Chuẩn hóa chữ in hoa, loại bỏ khoảng trắng thừa và chuyển chuỗi rỗng thành NA. Không tự động gộp các danh mục khác nhau về mặt ngữ nghĩa. | Giảm sự phân mảnh danh mục do khác biệt cách viết và bảo toàn ý nghĩa dữ liệu. |
| Giá trị hoặc khóa thời tiết không hợp lệ | Kiểm tra kiểu số, miền giá trị, quận, mốc đầu giờ và phạm vi thời gian. Chuyển giá trị số không hợp lệ thành NA và loại các bản ghi có khóa thời tiết không hợp lệ. Giữ nguyên các giá trị 0 hợp lệ. | Bảo đảm chất lượng dữ liệu thời tiết và tính hợp lệ của khóa ghép. Giá trị 0 của lượng mưa hoặc tuyết không phải dữ liệu thiếu. |
| Một số vụ tai nạn không ghép được thời tiết | Sử dụng phép ghép trái (`left join`) theo quận và giờ UTC với ràng buộc `many_to_one`. Giữ bản ghi không khớp trong bảng chi tiết, giữ các biến thời tiết dạng số ở trạng thái thiếu và gán nhóm `KHONG_XAC_DINH`. | Bảo toàn dữ liệu tai nạn, tránh nhân bản bản ghi và không gán điều kiện thời tiết thiếu căn cứ. |
| Thiếu khóa ghép hợp lệ khi xây dựng bảng phân tích | Không sử dụng các vụ tai nạn không có khóa tương ứng trong khung quan sát thời tiết. Không thay thế bằng thời tiết trung bình toàn thành phố. | Giữ đúng đơn vị phân tích quận – giờ và hạn chế sai lệch điều kiện thời tiết theo khu vực. |
| Thiếu các quận – giờ không có tai nạn và thiếu giá trị thương vong khi tổng hợp | Xây dựng khung quan sát từ các khóa thời tiết hợp lệ. Gán 0 cho số vụ và thương vong tại quận – giờ không có vụ tai nạn đủ điều kiện. Đối với quận – giờ có tai nạn, tổng hợp thương vong bằng `sum(min_count=1)`. | Tránh sai lệch khi chỉ phân tích những giờ có tai nạn, đồng thời không đánh đồng thương vong bị thiếu với thương vong bằng 0. |

### Phân loại điều kiện thời tiết

Dữ liệu thời tiết được phân loại dựa trên lượng mưa, lượng tuyết và lịch sử thời tiết của giờ liền trước tại cùng quận.

Các nhóm thời tiết gồm:

- `Kho_rao`: Điều kiện khô ráo.
- `Mua_nhe`: Mưa nhẹ.
- `Mua_vua`: Mưa vừa.
- `Mua_lon`: Mưa lớn.
- `Sau_mua`: Điều kiện sau mưa hoặc tuyết.
- `Tuyet_Bang`: Có tuyết rơi.
- `KHONG_XAC_DINH`: Không đủ căn cứ phân loại.

Các ngưỡng, thứ tự ưu tiên và quy tắc xử lý lịch sử thời tiết được quản lý tập trung trong `cau_hinh.yaml`.

Khi tổng hợp kết quả, nhóm `Mua_vua` và `Mua_lon` được kết hợp thành `Mua_vua_lon`. Nhóm `Kho_rao` được sử dụng làm nhóm tham chiếu.

### Kết quả làm sạch và ghép dữ liệu

| Chỉ tiêu | Kết quả |
|---|---:|
| Số bản ghi tai nạn ban đầu | 2.301.644 |
| Số bản ghi tai nạn trùng lặp bị loại | 0 |
| Số bản ghi tai nạn sau làm sạch và ghép | 2.301.644 |
| Số bản ghi được khôi phục thông tin quận từ tọa độ | 470.944 |
| Số bản ghi còn thiếu thông tin quận | 203.869 |
| Số bản ghi có khóa thời gian không hợp lệ | 312 |
| Số bản ghi thời tiết trước làm sạch | 627.840 |
| Số bản ghi thời tiết sau làm sạch | 627.840 |
| Số vụ tai nạn đóng góp vào bảng phân tích | 2.097.494 |
| Số vụ tai nạn không đóng góp vào bảng phân tích | 204.150 |
| Tỷ lệ vụ tai nạn được sử dụng trong phân tích | 91,13% |
| Tỷ lệ vụ tai nạn không đóng góp vào phân tích | 8,87% |
| Số dòng của bảng phân tích quận – giờ | 627.840 |
| Số quận – giờ có số vụ bằng 0 | 126.965 |

Các khuyết tật có thể xuất hiện đồng thời trên cùng một bản ghi, vì vậy không cộng trực tiếp số lượng của từng khuyết tật để xác định tổng số vụ không đóng góp vào bảng phân tích.

Toàn bộ 2.301.644 bản ghi tai nạn vẫn được giữ trong bảng chi tiết sau làm sạch và ghép. Việc không sử dụng 204.150 vụ trong bảng phân tích không đồng nghĩa với việc xóa các bản ghi này khỏi dữ liệu thô.

### Hạn chế của phương pháp

Việc không sử dụng các vụ tai nạn thiếu khóa ghép hợp lệ giúp bảo đảm tính nhất quán của đơn vị phân tích quận – giờ, nhưng có thể làm thay đổi phân bố dữ liệu so với dữ liệu ban đầu, đặc biệt khi tỷ lệ thiếu thông tin khác nhau giữa các năm.

Dữ liệu thời tiết được thu thập tại một điểm đại diện cho mỗi quận, không phản ánh chính xác điều kiện thời tiết tại vị trí của từng vụ tai nạn.

Các nhóm `Sau_mua` và `Tuyet_Bang` được xác định từ dữ liệu thời tiết, không trực tiếp đo độ trơn hoặc tình trạng đóng băng của mặt đường.

Kết quả nghiên cứu phản ánh mối liên hệ mô tả giữa điều kiện thời tiết và tai nạn giao thông, không khẳng định quan hệ nhân quả.

### Tài liệu liên quan

- [Notebook khảo sát dữ liệu ban đầu](notebooks/1.0-khao-sat-ban-dau.ipynb).
- [Từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md).
- [Module làm sạch và ghép dữ liệu](src/nyc_tai_nan/lam_sach.py).
- [Tệp cấu hình dự án](cau_hinh.yaml).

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
