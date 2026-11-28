# BẢNG BẰNG CHỨNG DỮ LIỆU

## 1. Thông tin nguồn dữ liệu

### Nguồn 1: Tai nạn giao thông New York City

| Thuộc tính | Thông tin |
|---|---|
| Tên tệp | `nyc_accident.csv` |
| Nguồn | [Hugging Face - NYC Traffic Accidents](https://huggingface.co/datasets/pavan-data-lab/nyc-traffic-accidents) |
| Nguồn gốc | NYC Open Data |
| Kích thước | Khoảng 796 MB |
| Số dòng | 2.301.644 |
| Đơn vị quan sát | Một vụ tai nạn |
| Khóa định danh | `COLLISION_ID` |
| Cột thời gian | `CRASH DATE`, `CRASH TIME` |

**Giấy phép:** 
 **Dữ liệu tai nạn giao thông:** Nhóm sử dụng tệp `nyc_accident.csv` được đăng tải trên Hugging Face. Bộ dữ liệu có nguồn gốc từ NYC Open Data. Việc sử dụng dữ liệu được đối chiếu theo chính sách dữ liệu công khai của thành phố New York.

### Nguồn 2: Thời tiết New York City

| Thuộc tính | Thông tin |
|---|---|
| Nguồn | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) |
| Phương thức | REST API |
| Số dòng | 125.568 |
| Đơn vị quan sát | Một giờ |
| Địa điểm | New York City |
| Các biến | Nhiệt độ, lượng mưa, tuyết, tốc độ gió, độ che phủ mây |

**Giấy phép:** 
 **Dữ liệu thời tiết:** Được truy xuất từ Open-Meteo Historical Weather API, sử dụng theo giấy phép Creative Commons Attribution 4.0 International (CC BY 4.0). Nhóm thực hiện ghi nguồn theo yêu cầu của giấy phép.

## 2. Kết quả hợp nhất dữ liệu

- Khóa ghép: `gio_utc`.
- Phương pháp: `left join`.
- Số dòng sau hợp nhất: 2.301.644.
- Số vụ tai nạn không tìm thấy dữ liệu thời tiết: 329.
- Số giờ thời tiết không có tai nạn: 574.

## 3. Danh sách khuyết tật dữ liệu

### 3.1. Giá trị thiếu

| Tên cột | Số lượng thiếu |
|---|---:|
| CROSS STREET NAME | 1.884.385 |
| OFF STREET NAME | 885.473 |
| ZIP CODE | 699.226 |
| BOROUGH | 674.813 |
| ON STREET NAME | 509.678 |
| LATITUDE, LONGITUDE, LOCATION | 240.734 mỗi cột |

### 3.2. Bản ghi trùng

| Tiêu chí | Số lượng |
|---|---:|
| COLLISION_ID trùng | 0 |
| Dòng trùng hoàn toàn | 0 |
| Trùng theo giờ, tọa độ và tên đường | 37.969 |

Lưu ý: 37.969 dòng chỉ là các bản ghi có dấu hiệu giống nhau, chưa thể kết luận là trùng thực sự.

### 3.3. Sai kiểu dữ liệu

- `CRASH DATE`, `CRASH TIME`: đang ở dạng chuỗi, cần chuyển sang kiểu ngày giờ.
- `LATITUDE`, `LONGITUDE`: cần chuyển sang kiểu số thực.
- Các cột số người bị thương và tử vong: cần kiểm tra và chuyển sang kiểu số.

### 3.4. Danh mục chưa chuẩn hóa

Một số tên đường có nhiều cách viết như `AVENUE` và `AVE`, `STREET` và `ST`.

| Tên cột | Số biến thể thừa ước lượng |
|---|---:|
| ON STREET NAME | 5.605 |
| OFF STREET NAME | 6.088 |
| CROSS STREET NAME | 17.978 |
| VEHICLE TYPE CODE 1 | 597 |

### 3.5. Giá trị bất hợp lý và lỗi hợp nhất

- Tọa độ (0, 0): 8.413 bản ghi.
- Tọa độ ngoài phạm vi NYC dự kiến: 8.562 bản ghi.
- 227 bản ghi có số người bị thương không nhất quán với tổng các trường thành phần.
- 329 vụ tai nạn không ghép được dữ liệu thời tiết; trong đó 303 trường hợp liên quan đến giờ chuyển đổi Daylight Saving Time.

## 4. Đối chiếu yêu cầu dữ liệu của giảng viên

| Yêu cầu | Bằng chứng |
|---|---|
| Ít nhất 2 nguồn độc lập | Tai nạn giao thông và thời tiết |
| Tệp từ 5 MB hoặc REST API có phân trang | Tệp tai nạn khoảng 796 MB; thời tiết lấy qua API |
| Ít nhất 20.000 dòng sau ghép | 2.301.644 dòng |
| Ít nhất 3 loại khuyết tật | Thiếu dữ liệu, sai kiểu dữ liệu, danh mục chưa chuẩn hóa |
| Có cột ngày/giờ | `CRASH DATE`, `CRASH TIME`, `gio_utc` |
| Giấy phép sử dụng | Cần xác minh và bổ sung |

## 5. Kết luận

Dữ liệu có quy mô lớn, được tổng hợp từ hai nguồn độc lập và đáp ứng bằng chứng sơ bộ cho ít nhất ba nhóm khuyết tật bắt buộc. Nhóm sẽ tiếp tục xác minh giấy phép và xử lý các khuyết tật trong giai đoạn làm sạch dữ liệu.

## 6. Mã kiểm tra tính toàn vẹn

Mã SHA-256 của các tệp dữ liệu gốc sẽ được bổ sung sau khi chạy chương trình kiểm tra.

| Tệp | SHA-256 |
|---|---|
| `nyc_accident.csv` | Chưa tính |
| Tệp thời tiết | Chưa tính |
