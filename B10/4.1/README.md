# Thực hành 4.1 - CI/CD cho Flask API

Đóng gói Flask API với multi-stage [Dockerfile](Dockerfile) (non-root, chạy bằng Gunicorn), unit test trong [test_app.py](test_app.py) và pipeline CI/CD tự động trong [.github/workflows/ci.yml](.github/workflows/ci.yml) (test → build/push image tag theo git SHA → deploy qua [deploy.sh](deploy.sh)).

## Kết quả build Docker và kiểm thử bằng curl

![Build image multi-stage và khởi chạy container flask-41](images/result1.png)

**1. Build và khởi chạy container Docker:**

- `docker build -t flask-41:test .` build thành công multi-stage image trên nền `python:3.12-slim` (14/14 bước hoàn tất).
- `docker run -d --name flask-41 -p 8000:8000 flask-41:test` khởi chạy container thành công ở cổng `8000`.

![Kiểm tra /healthz, trang chủ và dọn container](images/result2.png)

**2. Kiểm tra endpoint và dọn container:**

- `GET /healthz`: trả về `200 OK` với `{"status":"ok"}` và header `Server: gunicorn`.
- `GET /`: trả về `200 OK` với `{"message":"Flask CI/CD Demo API"}`.
- `docker rm -f flask-41`: dừng và xóa container sau khi kiểm thử.

## Chạy nhanh

Từ thư mục `B10/4.1`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest -q
docker build -t flask-41:test .
docker run -d --name flask-41 -p 8000:8000 flask-41:test
curl.exe -i http://localhost:8000/healthz
docker rm -f flask-41
```
