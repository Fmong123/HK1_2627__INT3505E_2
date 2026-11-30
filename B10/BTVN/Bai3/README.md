# BTVN Bài 3 - Monitoring RED với Prometheus và Grafana

Triển khai `prometheus_flask_exporter` trên Flask API ([app.py](app.py)), cấu hình Prometheus scrape tại [prometheus.yml](prometheus.yml), nạp 1 alert rule `ApiP95High` trong [rules/alert.yml](rules/alert.yml) và auto-provision dashboard Grafana với 4 panel RED ([grafana/dashboards/flask-red-dashboard.json](grafana/dashboards/flask-red-dashboard.json)) thông qua [docker-compose.yml](docker-compose.yml).

## Kết quả triển khai và kiểm thử

![Build và khởi chạy 3 container app, Prometheus và Grafana](images/result1.png)

**1. Khởi chạy stack bằng Docker Compose:**

- `docker compose up -d --build` build thành công image `bai3-app` và khởi động 3 container `bai3-app-1`, `bai3-prometheus-1`, `bai3-grafana-1`.

![Gửi traffic mẫu và kiểm tra metrics từ Flask](images/result2.png)

**2. Tạo traffic mẫu và kiểm tra `/metrics`:**

- Gửi hỗn hợp 15 request `GET /api/orders` (`200`), 15 request `POST /api/orders?delay=1.2` (`201`, độ trễ > 1s) và 5 request `GET /api/error` (`500`).
- `GET /metrics` xuất đầy đủ histogram `flask_http_request_duration_seconds_bucket`, `_count`, `_sum` cho cả 3 nhóm status `200`, `201` (~`18.01s` tổng thời gian) và `500`.

![Kiểm tra alert rule ApiP95High trên Prometheus và health Grafana](images/result3.png)

**3. Kiểm tra Alert Rule trên Prometheus và trạng thái Grafana:**

- `GET http://localhost:9090/api/v1/rules`: alert rule `ApiP95High` (`p95 latency > 1s trong 5 phut`) đã được nạp và chuyển sang trạng thái `pending` với giá trị đo được `~2.32s`.
- `GET http://localhost:3000/api/health`: trả về `200 OK` với `database: "ok"`.

![Dashboard Grafana với 4 panel RED](images/grafana-red-dashboard.png)

**4. Dashboard Grafana với 4 panel RED (`grafana-red-dashboard.png`):**

- **Panel 1 — Rate:** hiển thị lưu lượng request/s (~`0.55 req/s`).
- **Panel 2 — Errors (5xx %):** hiển thị tỉ lệ lỗi 5xx (~`15%`).
- **Panel 3 — Duration (p95):** hiển thị độ trễ p95 (~`2.32s`).
- **Panel 4 — Requests by Status Code:** phân tách rõ lưu lượng theo từng mã trạng thái `HTTP 200`, `HTTP 201`, `HTTP 500`.

## Chạy nhanh

Từ thư mục `B10/BTVN/Bai3`:

```powershell
docker compose up -d --build
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000 (admin / admin) -> Dashboards -> Flask API - RED Dashboard
docker compose down
```
