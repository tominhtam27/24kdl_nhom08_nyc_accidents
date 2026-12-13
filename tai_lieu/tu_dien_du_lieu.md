# TỪ ĐIỂN DỮ LIỆU

**Học phần:** MTH10605 – Python cho Khoa học Dữ liệu  
**Nhóm:** 08  
**Đề tài:** Phân tích mối liên hệ giữa điều kiện thời tiết và tai nạn giao thông tại New York City (NYC).

## 1. Thông tin chung

- Nguồn dữ liệu tai nạn: Bộ dữ liệu tai nạn giao thông NYC được tải từ Hugging Face, lưu dưới dạng tệp `traffic_accidents.csv`. Dữ liệu có nguồn gốc từ NYC Open Data và được sử dụng thông qua bản sao lưu trữ trên Hugging Face.
- Nguồn dữ liệu thời tiết: Open-Meteo Historical Weather API.
- Nguồn dữ liệu ranh giới hành chính: NYC Department of City Planning.
- Phạm vi thời gian: 2012-07-01 đến 2026-10-27 (bao gồm cả hai ngày), tính theo giờ địa phương New York (America/New_York).
- Phạm vi địa lý: năm quận của New York City.
- Khóa ghép dữ liệu: quận và giờ UTC.
- Đơn vị quan sát của bảng phân tích: quận – giờ.

### 1.1. Đơn vị quan sát

| Bảng dữ liệu | Đơn vị quan sát |
|---|---|
| Dữ liệu tai nạn | Một vụ tai nạn |
| Dữ liệu thời tiết | Một quận tại một giờ |
| Dữ liệu sau ghép | Một vụ tai nạn kèm thông tin thời tiết tương ứng |
| Dữ liệu phân tích | Một quận tại một giờ |

### 1.2. Quy ước

- `NA`, `NaN`, `None`: giá trị thiếu.
- `NaT`: giá trị thời gian thiếu hoặc không hợp lệ.
- `True`, `False`: giá trị logic.
- `KHONG_XAC_DINH`: không đủ căn cứ phân loại thời tiết.
- Dấu `—`: cột không có đơn vị đo vật lý.
- `Int64`: kiểu số nguyên của pandas cho phép lưu giá trị thiếu.
- Miền giá trị mô tả các giá trị hợp lệ hoặc kỳ vọng, không nhất thiết là khoảng giá trị thực tế quan sát được.
- Kiểu dữ liệu được mô tả theo bản chất của biến và kiểu lưu trữ tại từng giai đoạn xử lý.

Danh mục quận hợp lệ gồm:

- `BRONX`
- `BROOKLYN`
- `MANHATTAN`
- `QUEENS`
- `STATEN ISLAND`

### 1.3. Siêu dữ liệu nguồn

| Thông tin | Dữ liệu tai nạn | Dữ liệu thời tiết |
|---|---|---|
| Nguồn cung cấp | Hugging Face | Open-Meteo Historical Weather API |
| URL bộ dữ liệu hoặc API | Chưa ghi nhận | https://archive-api.open-meteo.com/v1/archive |
| Phiên bản bộ dữ liệu | Chưa ghi nhận | Chưa ghi nhận |
| Tệp dữ liệu | `traffic_accidents.csv` | `thoi_tiet_nyc_utc_v2.json` |
| Định dạng | CSV | JSON |
| Thư mục lưu trữ | `data/raw/` | `data/raw/` |
| Ngày tải dữ liệu | Chưa ghi nhận | Chưa ghi nhận |
| Ngày truy vấn API | Không áp dụng | Chưa ghi nhận |
| Thời gian tạo tệp | Chưa ghi nhận | Chưa ghi nhận |
| Mã băm SHA-256 | Chưa ghi nhận | Chưa ghi nhận |
| Số dòng trước làm sạch | 2.301.644 | 627.840 |
| Số cột sau nạp | 29 | 13 |
| Số dòng sau làm sạch | 2.301.644 | 627.840 |
| Số dòng bị loại khi làm sạch | 0 | 0 |
| Đơn vị quan sát | Vụ tai nạn | Quận – giờ |

### 1.4. Siêu dữ liệu xử lý

| Thông tin | Giá trị |
|---|---|
| Tệp cấu hình | `cau_hinh.yaml` |
| Phiên bản cấu hình hoặc mã commit Git | Chưa ghi nhận |
| Thời gian chạy chương trình | Chưa ghi nhận |
| Số vụ tai nạn sau ghép | 2.301.644 |
| Số vụ đóng góp vào bảng phân tích | 2.097.494 |
| Số vụ không đóng góp vào bảng phân tích | 204.150 |
| Tỷ lệ vụ không đóng góp vào bảng phân tích | 8,87% |
| Số dòng bảng phân tích quận – giờ | 627.840 |
| Số quận – giờ không có vụ tai nạn được ghi nhận trong bảng phân tích | 126.965 |

Dữ liệu thô được giữ nguyên trong quá trình xử lý.

Các vụ tai nạn không đóng góp vào bảng phân tích do thiếu khóa ghép hợp lệ vẫn được giữ trong bảng tai nạn chi tiết. Đây không phải là các bản ghi bị xóa khỏi dữ liệu thô.

## 2. Dữ liệu tai nạn giao thông

**Nguồn dữ liệu:** Hugging Face.

**Tệp nguồn:** `data/raw/traffic_accidents.csv`.

Dữ liệu gồm 2.301.644 dòng và 29 cột. Mỗi dòng biểu diễn một vụ tai nạn giao thông được ghi nhận tại New York City.

### 2.1. Thông tin thời gian và địa điểm

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị / Định dạng | Miền giá trị |
|---|---|---|---|---|
| `CRASH DATE` | Chuỗi | Ngày xảy ra tai nạn | MM/DD/YYYY | Ngày hợp lệ trong phạm vi nghiên cứu |
| `CRASH TIME` | Chuỗi | Giờ xảy ra tai nạn theo giờ địa phương New York | HH:MM | 00:00–23:59 |
| `BOROUGH` | Chuỗi | Quận xảy ra tai nạn | — | Năm quận NYC hoặc NA |
| `ZIP CODE` | float64 | Mã bưu chính của địa điểm tai nạn | Mã ZIP | Mã bưu chính gồm 5 chữ số hoặc NA |
| `LATITUDE` | float64 | Vĩ độ của địa điểm tai nạn | Độ thập phân | [-90, 90] hoặc NA |
| `LONGITUDE` | float64 | Kinh độ của địa điểm tai nạn | Độ thập phân | [-180, 180] hoặc NA |
| `LOCATION` | Chuỗi | Biểu diễn vị trí địa lý của vụ tai nạn | Cặp tọa độ | Tọa độ hợp lệ hoặc NA |
| `ON STREET NAME` | Chuỗi | Tên đường xảy ra tai nạn | — | Tên đường hoặc NA |
| `CROSS STREET NAME` | Chuỗi | Tên đường giao với đường xảy ra tai nạn | — | Tên đường hoặc NA |
| `OFF STREET NAME` | Chuỗi | Địa chỉ hoặc thông tin vị trí ngoài đường chính | — | Văn bản hoặc NA |

Mặc dù `ZIP CODE` được lưu dưới dạng số trong dữ liệu sau nạp, đây là biến định danh địa lý, không phải biến định lượng.

### 2.2. Thông tin thương vong

| Tên cột | Kiểu dữ liệu sau nạp | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `NUMBER OF PERSONS INJURED` | float64 | Tổng số người bị thương | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF PERSONS KILLED` | float64 | Tổng số người tử vong | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF PEDESTRIANS INJURED` | int64 | Số người đi bộ bị thương | Người | Số nguyên không âm |
| `NUMBER OF PEDESTRIANS KILLED` | int64 | Số người đi bộ tử vong | Người | Số nguyên không âm |
| `NUMBER OF CYCLIST INJURED` | int64 | Số người đi xe đạp bị thương | Người | Số nguyên không âm |
| `NUMBER OF CYCLIST KILLED` | int64 | Số người đi xe đạp tử vong | Người | Số nguyên không âm |
| `NUMBER OF MOTORIST INJURED` | int64 | Số người tham gia giao thông bằng phương tiện cơ giới bị thương | Người | Số nguyên không âm |
| `NUMBER OF MOTORIST KILLED` | int64 | Số người tham gia giao thông bằng phương tiện cơ giới tử vong | Người | Số nguyên không âm |

Các biến thương vong có bản chất là số nguyên không âm. Một số cột được pandas đọc dưới dạng `float64` do chứa giá trị thiếu.

Sau làm sạch, toàn bộ các cột thương vong được chuyển sang kiểu `Int64`, cho phép lưu giá trị thiếu.

### 2.3. Thông tin nguyên nhân tai nạn

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `CONTRIBUTING FACTOR VEHICLE 1` | Chuỗi | Yếu tố góp phần gây tai nạn của phương tiện thứ nhất | — | Danh mục nguyên nhân của nguồn hoặc NA |
| `CONTRIBUTING FACTOR VEHICLE 2` | Chuỗi | Yếu tố góp phần gây tai nạn của phương tiện thứ hai | — | Danh mục nguyên nhân của nguồn hoặc NA |
| `CONTRIBUTING FACTOR VEHICLE 3` | Chuỗi | Yếu tố góp phần gây tai nạn của phương tiện thứ ba | — | Danh mục nguyên nhân của nguồn hoặc NA |
| `CONTRIBUTING FACTOR VEHICLE 4` | Chuỗi | Yếu tố góp phần gây tai nạn của phương tiện thứ tư | — | Danh mục nguyên nhân của nguồn hoặc NA |
| `CONTRIBUTING FACTOR VEHICLE 5` | Chuỗi | Yếu tố góp phần gây tai nạn của phương tiện thứ năm | — | Danh mục nguyên nhân của nguồn hoặc NA |

Ví dụ về danh mục nguyên nhân sau chuẩn hóa: `DRIVER INATTENTION/DISTRACTION`, `FAILURE TO YIELD RIGHT-OF-WAY`, `UNSPECIFIED`.

### 2.4. Thông tin định danh và phương tiện

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `COLLISION_ID` | Chuỗi | Mã định danh của vụ tai nạn | — | Chuỗi định danh, không trùng lặp đối với các mã không thiếu sau làm sạch |
| `VEHICLE TYPE CODE 1` | Chuỗi | Loại phương tiện thứ nhất | — | Danh mục phương tiện của nguồn hoặc NA |
| `VEHICLE TYPE CODE 2` | Chuỗi | Loại phương tiện thứ hai | — | Danh mục phương tiện của nguồn hoặc NA |
| `VEHICLE TYPE CODE 3` | Chuỗi | Loại phương tiện thứ ba | — | Danh mục phương tiện của nguồn hoặc NA |
| `VEHICLE TYPE CODE 4` | Chuỗi | Loại phương tiện thứ tư | — | Danh mục phương tiện của nguồn hoặc NA |
| `VEHICLE TYPE CODE 5` | Chuỗi | Loại phương tiện thứ năm | — | Danh mục phương tiện của nguồn hoặc NA |

Ví dụ về danh mục phương tiện sau chuẩn hóa: `SEDAN`, `TAXI`, `BUS`, `BICYCLE`.

Các danh mục nguyên nhân và phương tiện được chuẩn hóa chữ hoa, loại bỏ khoảng trắng thừa và chuyển chuỗi rỗng thành giá trị thiếu. Không tự ý gộp các danh mục khác nhau về mặt ngữ nghĩa.

## 3. Dữ liệu thời tiết

**Nguồn:** Open-Meteo Historical Weather API.

Mỗi dòng biểu diễn điều kiện thời tiết tại một điểm đại diện của một quận trong một giờ.

### 3.1. Các cột dữ liệu thời tiết sau khi nạp

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị / Định dạng | Miền giá trị |
|---|---|---|---|---|
| `time` | int64 | Thời điểm của bản ghi thời tiết | Unix timestamp, giây kể từ 1970-01-01 00:00:00 UTC | Mốc đầu giờ trong phạm vi nghiên cứu |
| `weather_code` | int64 | Mã mô tả điều kiện thời tiết | Mã WMO | Các mã hợp lệ theo Open-Meteo |
| `temperature_2m` | float64 | Nhiệt độ không khí tại độ cao 2 m | °C | Số thực hữu hạn, có thể âm |
| `precipitation` | float64 | Tổng lượng giáng thủy trong khoảng một giờ | mm | Số thực không âm |
| `rain` | float64 | Lượng mưa trong khoảng một giờ | mm | Số thực không âm |
| `snowfall` | float64 | Lượng tuyết rơi trong khoảng một giờ | cm | Số thực không âm |
| `wind_speed_10m` | float64 | Tốc độ gió tại độ cao 10 m | km/h | Số thực không âm |
| `cloud_cover` | int64 | Tỷ lệ bầu trời bị mây che phủ | % | [0, 100] |
| `gio_utc` | Datetime có múi giờ | Thời điểm đầu giờ theo UTC | YYYY-MM-DD HH:MM:SS UTC | Mốc đầu giờ hợp lệ |
| `gio_local` | Datetime có múi giờ | Thời điểm tương ứng theo giờ địa phương New York | America/New_York | Mốc thời gian hợp lệ |
| `quan_chuan` | Chuỗi | Tên quận đại diện cho bản ghi thời tiết | — | Năm quận NYC |
| `timezone_nguon` | Chuỗi | Múi giờ được khai báo trong nguồn dữ liệu | — | Tên múi giờ hợp lệ |
| `utc_offset_seconds` | int64 | Độ lệch múi giờ của nguồn so với UTC | Giây | 0 đối với nguồn UTC |

Các biến lượng mưa, lượng tuyết và tổng lượng giáng thủy có thể nhận giá trị 0. Đây là giá trị hợp lệ, không phải giá trị thiếu.

Đơn vị của các biến thời tiết được xác định theo thông tin `hourly_units` của Open-Meteo.

### 3.2. Các mã `weather_code` xuất hiện trong dữ liệu sau khi nạp

| Mã | Ý nghĩa |
|---:|---|
| 0 | Trời quang |
| 1 | Chủ yếu quang đãng |
| 2 | Có mây từng phần |
| 3 | Trời nhiều mây |
| 51 | Mưa phùn nhẹ |
| 53 | Mưa phùn vừa |
| 55 | Mưa phùn mạnh |
| 61 | Mưa nhẹ |
| 63 | Mưa vừa |
| 65 | Mưa mạnh |
| 71 | Tuyết rơi nhẹ |
| 73 | Tuyết rơi vừa |
| 75 | Tuyết rơi mạnh |

Bảng trên chỉ liệt kê các mã xuất hiện trong dữ liệu khảo sát, không phải toàn bộ danh mục mã thời tiết WMO.

## 4. Dữ liệu sau làm sạch và ghép

Các cột không được đổi tên tiếp tục giữ ý nghĩa và đơn vị đã mô tả tại mục 2 và mục 3, ngoại trừ những thay đổi về kiểu dữ liệu và miền giá trị được trình bày dưới đây.

### 4.1. Các cột được chuẩn hóa hoặc đổi tên

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `quan` | Chuỗi | Quận xảy ra tai nạn sau chuẩn hóa và khôi phục, thay cho BOROUGH | — | Năm quận NYC hoặc NA |
| `vi_do` | Số thực | Vĩ độ sau kiểm tra tính hợp lệ, thay cho LATITUDE | Độ thập phân | [40.477373, 40.917662] hoặc NA |
| `kinh_do` | Số thực | Kinh độ sau kiểm tra tính hợp lệ, thay cho LONGITUDE | Độ thập phân | [-74.258748, -73.700009] hoặc NA |
| `borough` | Chuỗi | Quận đại diện trong bảng thời tiết đã làm sạch, thay cho quan_chuan | — | Năm quận NYC |
| `nhiet_do` | Số thực | Nhiệt độ không khí tại độ cao 2 m, thay cho temperature_2m | °C | Số thực hữu hạn hoặc NA |
| `luong_mua` | Số thực | Lượng mưa, thay cho rain | mm | Số thực không âm hoặc NA |
| `tuyet` | Số thực | Lượng tuyết rơi, thay cho snowfall | cm | Số thực không âm hoặc NA |
| `toc_do_gio` | Số thực | Tốc độ gió tại độ cao 10 m, thay cho wind_speed_10m | km/h | Số thực không âm hoặc NA |
| `do_che_phu_may` | Số | Tỷ lệ bầu trời bị mây che phủ, thay cho cloud_cover | % | [0, 100] hoặc NA |

Giới hạn tọa độ được xác định theo `cau_hinh.yaml` và dùng để kiểm tra sơ bộ tính hợp lệ của tọa độ.

Tọa độ nằm trong khoảng giới hạn trên không đồng nghĩa với việc chắc chắn thuộc một quận NYC. Việc khôi phục quận được thực hiện bằng cách đối chiếu tọa độ với dữ liệu ranh giới hành chính.

Cột `borough` của bảng thời tiết được đổi thành `nguon_thoi_tiet` khi ghép với bảng tai nạn.

### 4.2. Các cột thời gian và thông tin ghép

### Quy ước xử lý thời gian

- Ngày và giờ tai nạn được kết hợp thành thời gian địa phương New York.
- Thời gian địa phương được gắn múi giờ `America/New_York`, chuyển sang UTC và làm tròn xuống đầu giờ.
- Thời gian thời tiết được chuyển từ Unix timestamp sang Datetime có múi giờ UTC, sau đó kiểm tra tính hợp lệ của mốc đầu giờ.
- Không làm tròn thời gian thời tiết không đúng đầu giờ để tạo khóa ghép.
- Cột `time` được loại khỏi bảng thời tiết sau khi tạo và kiểm tra khóa `gio_utc`.

#### Xử lý chuyển đổi giờ mùa hè (DST)

Dữ liệu tai nạn ban đầu chỉ cung cấp ngày và giờ địa phương, không có thông tin độ lệch UTC để phân biệt các trường hợp chuyển đổi giờ mùa hè.

Hai trường hợp cần xử lý:

- Vào mùa thu: Một khoảng thời gian địa phương xuất hiện hai lần khi kết thúc giờ mùa hè, dẫn đến không xác định duy nhất thời điểm UTC.
- Vào mùa xuân: Một khoảng thời gian địa phương không tồn tại khi bắt đầu giờ mùa hè.

Chương trình sử dụng `ambiguous="NaT"` và `nonexistent="NaT"` khi gắn múi giờ cho dữ liệu tai nạn.

Các bản ghi thuộc hai trường hợp trên được giữ trong bảng tai nạn chi tiết nhưng có khóa `gio_utc` bằng NaT. Do không xác định được khóa ghép thời gian hợp lệ, các bản ghi này không đóng góp vào bảng phân tích.

Cột `gio_local` không được sử dụng làm khóa định danh hoặc khóa ghép vì thời gian địa phương có thể lặp lại khi chuyển đổi giờ mùa hè.

### 4.3. Các cờ kiểm tra chất lượng dữ liệu

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `thieu_toa_do` | Boolean | Bản ghi thiếu ít nhất một thành phần tọa độ sau kiểm tra | — | True, False |
| `quan_suy_tu_toa_do` | Boolean | Thông tin quận được khôi phục từ tọa độ và ranh giới hành chính | — | True, False |
| `sai_lech_so_nguoi_bi_thuong` | Boolean | Tổng số người bị thương khác tổng ba thành phần khi đủ điều kiện đối chiếu | — | True, False |
| `sai_lech_so_nguoi_tu_vong` | Boolean | Tổng số người tử vong khác tổng ba thành phần khi đủ điều kiện đối chiếu | — | True, False |

Giá trị False của cờ sai lệch thương vong biểu thị không phát hiện sai lệch theo điều kiện kiểm tra, không nhất thiết khẳng định bản ghi hoàn toàn chính xác.

### 4.4. Các biến thương vong sau làm sạch

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `NUMBER OF PERSONS INJURED` | Int64 | Tổng số người bị thương | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF PERSONS KILLED` | Int64 | Tổng số người tử vong | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF PEDESTRIANS INJURED` | Int64 | Số người đi bộ bị thương | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF PEDESTRIANS KILLED` | Int64 | Số người đi bộ tử vong | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF CYCLIST INJURED` | Int64 | Số người đi xe đạp bị thương | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF CYCLIST KILLED` | Int64 | Số người đi xe đạp tử vong | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF MOTORIST INJURED` | Int64 | Số người tham gia giao thông bằng phương tiện cơ giới bị thương | Người | Số nguyên không âm hoặc NA |
| `NUMBER OF MOTORIST KILLED` | Int64 | Số người tham gia giao thông bằng phương tiện cơ giới tử vong | Người | Số nguyên không âm hoặc NA |

Tổng số người bị thương hoặc tử vong bị thiếu chỉ được khôi phục khi đầy đủ ba thành phần tương ứng hợp lệ.

Nếu tổng ban đầu hợp lệ nhưng khác tổng các thành phần, giữ nguyên giá trị tổng ban đầu và tạo cờ đánh dấu sai lệch.

### 4.5. Các biến thời tiết giữ nguyên tên sau ghép

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| `weather_code` | Số | Mã mô tả điều kiện thời tiết | Mã WMO | Mã hợp lệ hoặc NA |
| `precipitation` | Số thực | Tổng lượng giáng thủy trong khoảng một giờ | mm | Số thực không âm hoặc NA |

Các biến thời tiết dạng số sau ghép có thể nhận giá trị NA nếu bản ghi tai nạn không tìm được dữ liệu thời tiết tương ứng.

Các cột metadata `gio_local`, `timezone_nguon` và `utc_offset_seconds`, nếu được giữ trong bảng trung gian hoặc bảng chi tiết, không được sử dụng làm khóa ghép và có thể chứa giá trị thiếu.

### 4.6. Miền giá trị trạng thái ghép

| Giá trị `_merge` | Ý nghĩa |
|---|---|
| `both` | Bản ghi tai nạn ghép được với dữ liệu thời tiết tương ứng |
| `left_only` | Bản ghi tai nạn không ghép được với dữ liệu thời tiết |

Dự án sử dụng phép ghép trái (`left join`) với quan hệ nhiều – một (`many_to_one`), giữ lại toàn bộ bản ghi tai nạn sau làm sạch.

Giá trị `right_only` không xuất hiện trong kết quả ghép trái, mặc dù có thể tồn tại trong danh mục của kiểu Category.

Đối với các bản ghi không ghép được:

- Giữ lại bản ghi tai nạn trong bảng dữ liệu chi tiết.
- Giữ các biến thời tiết dạng số ở trạng thái thiếu.
- Gán `nhom_thoi_tiet` bằng `KHONG_XAC_DINH`.
- Không sử dụng thời tiết trung bình toàn thành phố để thay thế cho quận chưa xác định.

## 5. Miền giá trị nhóm thời tiết

| Giá trị `nhom_thoi_tiet` | Ý nghĩa | Điều kiện phân loại |
|---|---|---|
| `Tuyet_Bang` | Có tuyết rơi theo dữ liệu thời tiết | Lượng tuyết rơi > 0 cm |
| `Mua_lon` | Mưa lớn | Tuyết = 0 và lượng mưa > 7,5 mm |
| `Mua_vua` | Mưa vừa | Tuyết = 0 và 2,5 < lượng mưa ≤ 7,5 mm |
| `Mua_nhe` | Mưa nhẹ | Tuyết = 0 và 0 < lượng mưa ≤ 2,5 mm |
| `Sau_mua` | Điều kiện sau mưa hoặc tuyết | Mưa và tuyết hiện tại bằng 0; giờ trước tại cùng quận có mưa hoặc tuyết |
| `Kho_rao` | Điều kiện khô ráo | Mưa và tuyết hiện tại bằng 0; thỏa quy tắc lịch sử khô trong cấu hình |
| `KHONG_XAC_DINH` | Không xác định được nhóm thời tiết | Không đủ căn cứ phân loại |

### 5.1. Thứ tự ưu tiên phân loại

1. `Tuyet_Bang`
2. `Mua_lon`
3. `Mua_vua`
4. `Mua_nhe`
5. `Sau_mua`
6. `Kho_rao`

Mỗi quận – giờ chỉ được gán một nhóm thời tiết theo thứ tự ưu tiên trên.

Thông tin lịch sử thời tiết được xét tại cùng quận và phải có khoảng cách thời gian phù hợp với số giờ nhìn lại trong cấu hình.

Việc phân loại giờ khô khi thiếu lịch sử thời tiết phụ thuộc vào tham số `yeu_cau_du_lich_su_kho` trong `cau_hinh.yaml`.

Các ngưỡng và quy tắc phân loại được xác định trong `cau_hinh.yaml`.

`Tuyet_Bang` là tên nhóm theo quy ước của dự án, được xác định dựa trên lượng tuyết rơi. Nhóm này không trực tiếp phản ánh hoặc khẳng định tình trạng đóng băng của mặt đường.

### 5.2. Nhóm thời tiết sử dụng khi tổng hợp báo cáo

| Nhóm báo cáo | Nhóm thời tiết thành phần |
|---|---|
| `Kho_rao` | Kho_rao |
| `Mua_nhe` | Mua_nhe |
| `Mua_vua_lon` | Mua_vua, Mua_lon |
| `Sau_mua` | Sau_mua |
| `Tuyet_Bang` | Tuyet_Bang |

Nhóm `Kho_rao` được sử dụng làm nhóm tham chiếu khi so sánh số vụ tai nạn trung bình giữa các điều kiện thời tiết.

### 5.3. Tham số phân loại thời tiết

| Tham số | Giá trị | Đơn vị |
|---|---|---|
| Ngưỡng xác định có tuyết | > 0 | cm |
| Ngưỡng mưa nhẹ | > 0 và ≤ 2,5 | mm |
| Ngưỡng mưa vừa | > 2,5 và ≤ 7,5 | mm |
| Ngưỡng mưa lớn | > 7,5 | mm |
| Số giờ nhìn lại để xác định sau mưa | 1 | Giờ |
| Xét cả tuyết trong lịch sử thời tiết | Có | — |
| Phạm vi xét lịch sử | Cùng quận | — |

Các ngưỡng được áp dụng trực tiếp trên giá trị lượng mưa và lượng tuyết trong dữ liệu thời tiết, không làm tròn giá trị trước khi so sánh.

Các nhóm mưa chỉ được xét khi lượng tuyết hiện tại bằng 0.

Nhóm `Sau_mua` được xác định khi:

- Lượng mưa hiện tại bằng 0.
- Lượng tuyết hiện tại bằng 0.
- Bản ghi thời tiết của giờ liền trước tại cùng quận có mưa hoặc tuyết.

Nhóm `Kho_rao` được xét khi lượng mưa và lượng tuyết hiện tại đều bằng 0, sau khi đã xét nhóm `Sau_mua`.

Các ngưỡng trên là quy ước phân loại của dự án, không phải kết luận về tình trạng thực tế của mặt đường.

## 6. Bảng dữ liệu phân tích

Mỗi dòng biểu diễn một quận tại một giờ UTC.

Khung quan sát được xây dựng từ các cặp khóa quận – giờ hợp lệ trong bảng thời tiết đã làm sạch, thuộc phạm vi nghiên cứu.

Bảng phân tích không tự tạo thêm các quận – giờ không có bản ghi thời tiết hợp lệ.

Các vụ tai nạn không xác định được quận, không xác định được giờ UTC hoặc không có khóa tương ứng trong khung quan sát thời tiết vẫn được giữ trong bảng tai nạn chi tiết nhưng không đóng góp vào bảng phân tích.

Đây là quyết định phương pháp nhằm bảo đảm các đơn vị quan sát được sử dụng để phân tích có bản ghi thời tiết tương ứng.

Việc không sử dụng các vụ tai nạn thiếu khóa ghép có thể làm thay đổi phân bố của dữ liệu phân tích so với dữ liệu tai nạn ban đầu.

### 6.1. Từ điển các cột

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị / Định dạng | Miền giá trị |
|---|---|---|---|---|
| `gio_utc` | Datetime có múi giờ UTC | Thời điểm đầu giờ của đơn vị quan sát | Giờ UTC | Mốc đầu giờ trong phạm vi nghiên cứu |
| `gio_local` | Datetime không gắn múi giờ | Thời gian địa phương New York được chuyển đổi từ UTC | YYYY-MM-DD HH:MM:SS | Mốc đầu giờ địa phương hợp lệ |
| `quan` | Chuỗi | Quận tương ứng với đơn vị quan sát | — | Năm quận NYC |
| `nam` | Số nguyên | Năm theo thời gian địa phương | Năm | 2012–2026 |
| `mua` | Chuỗi | Mùa trong năm | — | dong, xuan, he, thu |
| `loai_ngay` | Chuỗi | Phân loại ngày thường và cuối tuần | — | ngay_thuong, cuoi_tuan |
| `khung_gio` | Chuỗi | Phân loại khung giờ trong ngày | — | ban_ngay, chieu_toi_dem |
| `nhom_thoi_tiet` | Chuỗi | Nhóm điều kiện thời tiết tại quận – giờ | — | Các nhóm quy định tại mục 5 |
| `so_vu` | Int64 | Số vụ tai nạn được ghi nhận tại quận – giờ | Vụ | Số nguyên không âm |
| `so_nguoi_bi_thuong` | Int64 | Tổng số người bị thương tại quận – giờ | Người | Số nguyên không âm hoặc NA |
| `so_nguoi_tu_vong` | Int64 | Tổng số người tử vong tại quận – giờ | Người | Số nguyên không âm hoặc NA |

Cột `gio_local` trong bảng phân tích không gắn thông tin múi giờ, được sử dụng để xác định các đặc trưng thời gian và phục vụ trình bày kết quả.

Không sử dụng `gio_local` làm khóa định danh vì thời gian địa phương có thể lặp lại khi chuyển đổi giờ mùa hè (DST).

### 6.2. Miền giá trị mùa

| Giá trị `mua` | Ý nghĩa | Tháng |
|---|---|---|
| `dong` | Mùa đông | 12, 1, 2 |
| `xuan` | Mùa xuân | 3, 4, 5 |
| `he` | Mùa hè | 6, 7, 8 |
| `thu` | Mùa thu | 9, 10, 11 |

### 6.3. Miền giá trị loại ngày

| Giá trị `loai_ngay` | Ý nghĩa |
|---|---|
| `ngay_thuong` | Thứ Hai đến thứ Sáu |
| `cuoi_tuan` | Thứ Bảy và Chủ nhật |

### 6.4. Miền giá trị khung giờ

| Giá trị `khung_gio` | Khoảng thời gian địa phương |
|---|---|
| `ban_ngay` | Từ 08:00 đến trước 17:00 |
| `chieu_toi_dem` | Từ 17:00 đến trước 08:00 ngày tiếp theo |

Các đặc trưng `nam`, `mua`, `loai_ngay` và `khung_gio` được xác định theo thời gian địa phương New York, không xác định trực tiếp theo giờ UTC.

### 6.5. Quy tắc tổng hợp số vụ và thương vong

- `so_vu`: Số bản ghi tai nạn thuộc từng quận – giờ sau khi xử lý trùng lặp.
- `so_nguoi_bi_thuong`: Tổng các giá trị hợp lệ của cột `NUMBER OF PERSONS INJURED`.
- `so_nguoi_tu_vong`: Tổng các giá trị hợp lệ của cột `NUMBER OF PERSONS KILLED`.

Đối với quận – giờ có ít nhất một vụ tai nạn:

- Nếu có ít nhất một giá trị thương vong hợp lệ, kết quả là tổng các giá trị hợp lệ.
- Nếu toàn bộ giá trị của một chỉ tiêu thương vong đều thiếu, kết quả của chỉ tiêu đó là NA.
- Nếu chỉ một phần giá trị bị thiếu, tổng thu được có thể thấp hơn tổng thương vong thực tế.
- Không tự động thay thế giá trị thương vong bị thiếu bằng 0.

Các chỉ tiêu thương vong được tổng hợp bằng `sum(min_count=1)`.

### 6.6. Phân biệt giá trị 0 và giá trị thiếu

| Trường hợp | Số vụ | Tổng thương vong |
|---|---|---|
| Không có bản ghi tai nạn tại quận – giờ thuộc khung quan sát | 0 | 0 |
| Có tai nạn và các giá trị thương vong hợp lệ đều bằng 0 | > 0 | 0 |
| Có tai nạn và có ít nhất một giá trị thương vong hợp lệ | > 0 | Tổng các giá trị hợp lệ |
| Có tai nạn nhưng toàn bộ giá trị của chỉ tiêu thương vong đều thiếu | > 0 | NA |
| Quận – giờ không thuộc khung quan sát thời tiết | Không tạo dòng | Không tạo dòng |

Giá trị NA áp dụng cho chỉ tiêu thương vong không xác định được tại quận – giờ có tai nạn.

Việc bổ sung giá trị 0 cho cả ba chỉ tiêu chỉ được thực hiện đối với quận – giờ thuộc khung quan sát nhưng không có bản ghi tai nạn đủ điều kiện phân tích tương ứng.

Giá trị thương vong bằng 0 cũng có thể là kết quả tổng hợp hợp lệ của các vụ tai nạn không có thương vong.

Giá trị `so_vu = 0` không khẳng định tuyệt đối rằng không có tai nạn xảy ra trên thực tế.

## 7. Khóa định danh và ràng buộc dữ liệu

| Bảng dữ liệu | Khóa định danh | Ràng buộc |
|---|---|---|
| Dữ liệu tai nạn | `COLLISION_ID` | Không trùng lặp đối với các mã không thiếu sau làm sạch |
| Dữ liệu thời tiết sau nạp | `quan_chuan`, `time` | Mỗi quận – giờ kỳ vọng có một bản ghi |
| Dữ liệu thời tiết sau làm sạch | `borough`, `gio_utc` | Cặp khóa hợp lệ, không thiếu và duy nhất |
| Dữ liệu tai nạn sau ghép | `COLLISION_ID` | Không nhân bản vụ tai nạn do phép ghép |
| Dữ liệu phân tích | `quan`, `gio_utc` | Cặp khóa hợp lệ, không thiếu và duy nhất |

### 7.1. Ràng buộc khi ghép dữ liệu

Cặp khóa `borough`, `gio_utc` phải duy nhất trong bảng thời tiết sau khi loại bỏ bản ghi trùng lặp.

Phép ghép được thực hiện theo hai cột:

- `nguon_thoi_tiet`
- `gio_utc`

Ràng buộc `many_to_one` bảo đảm mỗi bản ghi tai nạn ghép với tối đa một bản ghi thời tiết, tránh nhân bản vụ tai nạn.

Các bản ghi tai nạn có cùng quận và cùng giờ không được xem là trùng lặp nếu có mã định danh vụ tai nạn khác nhau.

### 7.2. Ràng buộc đối với bảng phân tích

- Chỉ sử dụng các quận thuộc danh mục năm quận NYC.
- Chỉ sử dụng các mốc thời gian thuộc phạm vi nghiên cứu.
- Mỗi cặp quận – giờ xuất hiện duy nhất trong bảng phân tích.
- Các bản ghi tai nạn không xác định được quận hoặc giờ UTC vẫn được giữ trong bảng chi tiết nhưng không được sử dụng trong bảng phân tích.
- Các bản ghi tai nạn không có khóa tương ứng trong khung quan sát thời tiết không đóng góp vào các chỉ tiêu tổng hợp.
- Không sử dụng riêng giờ địa phương làm khóa do hiện tượng chuyển đổi giờ mùa hè.

## 8. Quy ước xử lý giá trị thiếu và bất thường

| Trường hợp | Quy ước xử lý |
|---|---|
| Quận không hợp lệ | Chuyển thành NA trước khi xem xét khôi phục |
| Thiếu quận nhưng có tọa độ hợp lệ | Khôi phục nếu xác định được duy nhất một quận từ ranh giới hành chính |
| Không xác định được quận | Giữ NA |
| Tọa độ ngoài phạm vi kiểm tra | Chuyển thành phần tọa độ không hợp lệ thành NA |
| Thiếu tọa độ nhưng quận hợp lệ | Giữ quận hợp lệ theo cấu hình |
| Ngày giờ tai nạn không hợp lệ | Chuyển thời gian xử lý tương ứng thành NaT |
| Giờ địa phương không xác định duy nhất hoặc không tồn tại do DST | Giữ khóa giờ UTC ở trạng thái NaT |
| Khóa thời tiết không hợp lệ | Loại khỏi bảng thời tiết dùng để ghép |
| Giá trị thương vong âm hoặc không nguyên | Chuyển thành NA |
| Thiếu tổng thương vong | Khôi phục nếu đầy đủ ba thành phần tương ứng hợp lệ |
| Tổng thương vong sai lệch với các thành phần | Giữ tổng hợp lệ ban đầu và tạo cờ đánh dấu |
| Giá trị số thời tiết không hợp lệ | Chuyển thành NA theo quy tắc kiểm tra |
| Không đủ căn cứ phân loại thời tiết | Gán KHONG_XAC_DINH |
| Không ghép được dữ liệu thời tiết | Giữ bản ghi tai nạn chi tiết, giữ biến thời tiết dạng số ở trạng thái thiếu |
| Quận – giờ thuộc khung quan sát không có tai nạn đủ điều kiện | Gán 0 cho số vụ và các chỉ tiêu thương vong |
| Thiếu thương vong tại quận – giờ có tai nạn | Không tự động thay thế bằng 0 |

## 9. Nguồn tham khảo

### 9.1. Nguồn dữ liệu và tài liệu chính thức

- NYC Open Data. [Motor Vehicle Collisions – Crashes](https://data.cityofnewyork.us/d/h9gi-nx95).

- Open-Meteo. [Historical Weather API – Documentation](https://open-meteo.com/en/docs/historical-weather-api).

- NYC Department of City Planning. [Borough Boundaries (water areas included)](https://data.cityofnewyork.us/d/wh2p-dxnf).

### 9.2. Tài liệu và mã nguồn trong dự án

- [Dữ liệu ranh giới hành chính NYC](https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents/blob/main/data/external/borough_boundaries.geojson).

- [Tệp cấu hình dự án](https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents/blob/main/cau_hinh.yaml).

- [Module nạp dữ liệu](https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents/blob/main/src/nyc_tai_nan/nap.py).

- [Module làm sạch và ghép dữ liệu](https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents/blob/main/src/nyc_tai_nan/lam_sach.py).

- [Notebook khảo sát dữ liệu ban đầu](https://github.com/tominhtam27/24kdl_nhom08_nyc_accidents/blob/main/notebooks/1.0-khao-sat-ban-dau.ipynb).

## 10. Chữ ký 6 hàm công khai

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
