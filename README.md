# Hệ Thống Giám Sát và Dự Báo Tiêu Thụ Điện

## Mô Tả Dự Án

Đây là một hệ thống giám sát tiêu thụ điện năng real-time chạy trên Raspberry Pi, có khả năng:
- Đo lường điện áp, dòng điện và công suất tiêu thụ thông qua cảm biến PZEM
- Lưu trữ dữ liệu vào file CSV để phân tích
- Dự báo công suất tiêu thụ bằng mô hình Prophet
- Phát hiện và cảnh báo khi có bất thường công suất
- Gửi email thông báo tới người dùng
- Điều khiển relay để bật/tắt thiết bị
- Hiển thị dữ liệu lên màn hình OLED
- Tích hợp với nền tảng IoT Blynk

## Yêu Cầu Hệ Thống

### Hardware
- Raspberry Pi 4 (hoặc phiên bản tương đương)
- PZEM-004T v3 (cảm biến đo điện)
- Màn hình OLED SH1106 (1.3 inch, I2C)
- 2 Relay module (điều khiển thiết bị)
- 2 Button (nút nhấn điều khiển)
- Dây nối USB-to-TTL (cho kết nối PZEM)

### Software
- Python 3.7+
- pip (package manager)

## Cài Đặt Thư Viện

```bash
pip install -r requirements.txt
```

Hoặc cài đặt từng package:

```bash
pip install modbus-tk
pip install luma.oled
pip install pillow
pip install pandas
pip install prophet
pip install blynklib
pip install RPi.GPIO
```

## Cấu Hình

### 1. Cấu Hình Email
Sửa thông tin email trong `main.py`:
```python
EMAIL_FROM = "your_email@gmail.com"
EMAIL_PASS = "your_app_password"  # App-specific password cho Gmail
EMAIL_TO = "recipient@gmail.com"
```

### 2. Cấu Hình Blynk
Thay thế AUTH token trong `main.py`:
```python
BLYNK_AUTH = "your_blynk_auth_token"
```

### 3. Cấu Hình GPIO Pins
Chỉnh sửa các pin GPIO trong `main.py`:
```python
RELAY_PIN_DRYER = 20      # pin 38 (Relay điều khiển máy sấy)
BUTTON_PIN_DRYER = 21     # pin 40 (Nút nhấn máy sấy)
RELAY_PIN_LED = 7         # pin 26 (Relay điều khiển LED)
BUTTON_PIN_LED = 16       # pin 36 (Nút nhấn LED)
```

### 4. Kết Nối PZEM
PZEM được kết nối thông qua USB-to-TTL tại `/dev/ttyUSB0` (Linux/Raspberry Pi)

## Chạy Chương Trình

### Kiểm Tra Kết Nối PZEM
```bash
python test_pzem.py
```

### Kiểm Tra Màn Hình OLED
```bash
python test_oled.py
```

### Chạy Hệ Thống Chính
```bash
python main.py
```

### Chạy Dự Báo Công Suất
```bash
python du_doan.py
```

## Cấu Trúc Tệp

- `main.py` - Chương trình chính quản lý toàn bộ hệ thống
- `du_doan.py` - Module dự báo công suất bằng Prophet
- `do_dien.csv` - File lưu trữ dữ liệu đo điện (Date, Time, Voltage, Current, Power)
- `test_pzem.py` - Script kiểm tra kết nối và đọc dữ liệu PZEM
- `test_oled.py` - Script kiểm tra màn hình OLED
- `alert_state.csv` - Lưu trạng thái cảnh báo để chống lặp
- `alert_log.csv` - Lịch sử các cảnh báo đã gửi

## Chức Năng Chính

### Đo Lường Điện Năng
- Đọc dữ liệu từ PZEM qua Modbus RTU
- Lưu trữ: Điện áp (V), Dòng điện (A), Công suất (W)
- Chu kỳ đọc: cứ 5 giây lưu một bản ghi

### Dự Báo và Phát Hiện Bất Thường
- Sử dụng Prophet để dự báo xu hướng công suất tiêu thụ
- So sánh dữ liệu thực tế với dự báo
- Cảnh báo nếu công suất vượt ngưỡng hoặc thấp hơn dự kiến

### Điều Khiển Relay
- Bật/tắt máy sấy thông qua nút nhấn hoặc ứng dụng Blynk
- Bật/tắt đèn LED qua nút nhấn hoặc ứng dụng Blynk

### Hiển Thị OLED
- Hiển thị dữ liệu điện áp, dòng điện, công suất thực tế
- Hiển thị dự báo công suất
- Hiển thị trạng thái relay

### Gửi Cảnh Báo Email
- Cảnh báo tự động khi phát hiện bất thường
- Chứa thông tin chi tiết: thời gian, công suất, ngưỡng

## Định Dạng Dữ Liệu CSV

```
Date,Time,Voltage,Current,Power
2024-01-15,10:30:45,220.5,2.5,551.25
2024-01-15,10:30:50,220.3,2.48,546.34
```

## Troubleshooting

### Không kết nối được PZEM
- Kiểm tra kết nối USB
- Chạy `python test_pzem.py` để debug
- Kiểm tra baudrate (9600) và port (`/dev/ttyUSB0`)

### Màn hình OLED không hiển thị
- Kiểm tra kết nối I2C (SDA, SCL pins)
- Chạy `python test_oled.py` để debug
- Kiểm tra địa chỉ I2C của device: `i2cdetect -y 1`

### Email không được gửi
- Kiểm tra App Password Gmail (không phải mật khẩu thường)
- Kiểm tra connection internet
- Bật "Less secure app access" (nếu sử dụng tài khoản Gmail cũ)

### Relay không hoạt động
- Kiểm tra GPIO pins trong code
- Kiểm tra kết nối GPIO
- Chạy `gpio readall` để xem trạng thái pin

Cập nhật lần cuối: 30/5/2025