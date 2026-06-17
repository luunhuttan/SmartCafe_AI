# SmartCafe AI

Hệ thống quản lý kho hàng thông minh dành cho quán cà phê, ứng dụng Thị giác máy tính (Computer Vision) và Dự báo chuỗi thời gian (Time Series Forecasting).

## Yêu cầu hệ thống
- **Python 3.9+**
- **Docker Desktop**: Cần thiết để chạy hệ thống quản lý log (ELK Stack). Tải và cài đặt tại [Docker Desktop](https://www.docker.com/products/docker-desktop).

## Hướng dẫn cài đặt và chạy ứng dụng chính
1. Cài đặt các thư viện Python cần thiết:
   ```bash
   pip install -r requirements.txt
   ```
2. Khởi chạy giao diện ứng dụng (Streamlit):
   ```bash
   streamlit run app.py
   ```
   Sau khi chạy lệnh trên, ứng dụng sẽ tự động mở trên trình duyệt tại địa chỉ `http://localhost:8501`.

## Hướng dẫn sử dụng hệ thống Quản lý Log (ELK Stack)
Hệ thống sử dụng Docker để chạy Elasticsearch, Logstash và Kibana nhằm thu thập và phân tích log.

1. Đảm bảo **Docker Desktop** đã được bật và đang chạy ngầm trên máy bạn.
2. Mở Terminal/Command Prompt tại thư mục gốc của project (chứa file `docker-compose.yml`), chạy lệnh sau để khởi động hệ thống log:
   ```bash
   docker-compose up -d
   ```
3. Mở trình duyệt và truy cập vào giao diện quản lý log (Kibana) tại đường link:
   👉 **http://localhost:5601**

   *(**Lưu ý quan trọng**: Lần đầu tiên khởi động hoặc khởi động lại, Kibana sẽ cần khoảng 1 đến 2 phút để kết nối với Elasticsearch. Nếu vào link bị báo lỗi `ERR_EMPTY_RESPONSE` hoặc trang trắng, bạn chỉ cần chờ thêm một chút rồi bấm F5 tải lại trang).*

4. Để tắt hệ thống log khi không sử dụng nữa (tiết kiệm tài nguyên máy), chạy lệnh:
   ```bash
   docker-compose down
   ```
