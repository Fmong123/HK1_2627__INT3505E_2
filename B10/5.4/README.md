# Thực hành 5.4 - 4 lớp bảo vệ cho Flask API

Nâng cấp từ [app_v0.py](app_v0.py) sang [app_secure.py](app_secure.py) với 4 lớp bảo vệ: (1) Secrets từ biến môi trường & tắt `DEBUG`, (2) Security headers bằng `Flask-Talisman`, (3) Rate limiting bằng `Flask-Limiter` (key theo JWT `sub` hoặc IP), và (4) Xác thực JWT + input validation + lưu SQLite bằng parameterized query.

## Kết quả kiểm thử bằng curl

![Sinh JWT hợp lệ và JWT hết hạn bằng gen_token.py](images/result1.png)

**1. Sinh token kiểm thử:**

- Dùng [gen_token.py](gen_token.py) để tạo `$TOKEN` (còn hạn) và `$EXPIRED` (đã hết hạn) phục vụ kiểm thử xác thực JWT.

![Kiểm thử 401 khi thiếu token và token hết hạn kèm security headers](images/result2.png)

**2. Kiểm thử lớp JWT (401) và Security Headers:**

- `POST /items` không kèm `Authorization` trả về `401 UNAUTHORIZED` với `{"err":"missing token"}`.
- `POST /items` kèm `$EXPIRED` trả về `401 UNAUTHORIZED` (token hết hạn bị từ chối).
- Response có đầy đủ security headers từ `Flask-Talisman` (`Content-Security-Policy: default-src 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`) và headers giới hạn tốc độ (`X-RateLimit-Limit: 10`, `X-RateLimit-Remaining`).

![Tạo item thành công 201 và kiểm thử rate limiting trả 429](images/result3.png)

**3. Tạo item hợp lệ (201) và kiểm thử Rate Limiting (429):**

- `POST /items` với `$TOKEN` hợp lệ và JSON `{"name":"book"}` trả về `201 CREATED` cùng `{"id":1,"name":"book"}` (lưu vào SQLite).
- Gửi liên tiếp 12 request trong 1 phút: các request `1..9` trả về `201`, từ request `10..12` vượt ngưỡng `10/minute` bị chặn và trả về `429`.

## Chạy nhanh

Từ thư mục `B10/5.4`:

```powershell
$env:JWT_SECRET = "super-secret-demo-key-at-least-32-chars!"
$env:DATABASE_URL = "items.db"
$env:FORCE_HTTPS = "false"
$env:REDIS_URI = "memory://"
..\..\.venv\Scripts\python.exe app_secure.py
```
