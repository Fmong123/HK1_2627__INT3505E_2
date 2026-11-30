# Thực hành 6.2 - RED Metrics với Prometheus và Grafana

Lộ RED metrics từ [app.py](app.py) bằng `prometheus_flask_exporter`, cấu hình Prometheus scrape tại [prometheus.yml](prometheus.yml), nạp alert rule `ApiP95High` trong [rules/alert.yml](rules/alert.yml) và trực quan hóa trên Grafana thông qua [docker-compose.yml](docker-compose.yml).

## Kết quả triển khai và kiểm thử

![Build và khởi chạy stack Flask, Prometheus và Grafana bằng Docker Compose](images/result1.png)

**1. Khởi chạy stack bằng Docker Compose:**

- `docker compose up -d --build` build thành công image `62-app` và khởi động cả 3 container: `62-app-1`, `62-prometheus-1`, `62-grafana-1`.

![Kiểm thử endpoint /health và /orders bằng curl](images/result2.png)

**2. Kiểm thử các endpoint API:**

- `GET /health` trả về `200 OK` với nội dung `ok`.
- `POST /orders` trả về `201 CREATED` với `{"id":42}`, header `Server: gunicorn`.

![Kiểm tra RED metrics tại /metrics](images/result3.png)

**3. Kiểm tra metrics xuất ra từ Flask (`/metrics`):**

- Endpoint `http://localhost:8000/metrics` xuất đầy đủ histogram `flask_http_request_duration_seconds_bucket`, `_count`, `_sum` và counter `flask_http_request_total` kèm nhãn `method`, `path`, `status`.

![Truy vấn p95 request latency trên Grafana Explore](images/result4.png)

**4. Trực quan hóa p95 latency trên Grafana:**

- Chạy truy vấn PromQL `histogram_quantile(0.95, sum by (le) (rate(flask_http_request_duration_seconds_bucket[5m])))` trên Grafana Explore.
- Biểu đồ hiển thị đường độ trễ p95 với giá trị thực tế khoảng `0.0049s` (~`4.9ms`).

![Trạng thái target flask-api UP trên Prometheus](images/result5.png)

**5. Kiểm tra Prometheus Targets:**

- Trang `http://localhost:9090/targets` hiển thị endpoint `http://app:8000/metrics` (`job="flask-api"`, `env="prod"`) ở trạng thái `UP` (`1 / 1 up`).

## Chạy nhanh

Từ thư mục `B10/6.2`:

```powershell
docker compose up -d --build
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000 (admin / admin)
docker compose down
```
