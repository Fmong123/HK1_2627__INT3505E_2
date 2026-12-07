# BTVN Bài 1 - Dockerfile và GitHub Actions CI/CD

Đóng gói Flask API ([app.py](app.py)) với multi-stage [Dockerfile](Dockerfile) (non-root `65532:65532`, chạy Gunicorn), kiểm thử tự động bằng [test_app.py](test_app.py) và cấu hình GitHub Actions workflow tại [.github/workflows/ci.yml](.github/workflows/ci.yml) để chạy `pytest` rồi build & push image lên GHCR với tag theo `git SHA`.

## Kết quả kiểm thử local và Docker

![Chạy pytest pass, build Docker image và chạy container flask-btvn1](images/result1.png)

**1. Chạy unit test và build Docker image:**

- `pytest.exe -q`: kết quả **2 passed in 0.31s**, cả `/healthz` và `/api/hello` đều đạt.
- `docker build -t flask-btvn1:test .`: build thành công multi-stage image (14/14 bước).
- `docker run -d --name flask-btvn1 -p 8000:8000 flask-btvn1:test`: khởi chạy container thành công ở cổng `8000`.

![Kiểm thử /healthz, /api/hello trên container và dọn container](images/result2.png)

**2. Kiểm thử API trong container bằng curl:**

- `GET /healthz`: trả về `200 OK` với `{"status":"ok"}`.
- `GET /api/hello`: trả về `200 OK` với `{"message":"Hello from Flask CI/CD!"}`, header `Server: gunicorn`.
- `docker rm -f flask-btvn1`: dừng và xóa container sau khi kiểm thử.

## Chạy nhanh

Từ thư mục `B10/BTVN/Bai1`:

```powershell
..\..\..\.venv\Scripts\python.exe -m pytest -q
docker build -t flask-btvn1:test .
docker run -d --name flask-btvn1 -p 8000:8000 flask-btvn1:test
curl.exe -i http://localhost:8000/healthz
curl.exe -i http://localhost:8000/api/hello
docker rm -f flask-btvn1
```
