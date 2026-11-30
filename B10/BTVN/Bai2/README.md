# BTVN Bài 2 - Flask API (Auth + CRUD) với 4 lớp bảo vệ

Xây dựng Flask API quản lý sách (`/api/books`) có xác thực JWT (`/auth/register`, `/auth/login`) trong [app.py](app.py) kết hợp 4 lớp bảo vệ: (1) Secrets qua biến môi trường & tắt `DEBUG`, (2) Security headers với `Flask-Talisman` + `Cache-Control: no-store` cho `/auth/*`, (3) Rate limiting với `Flask-Limiter` (key theo JWT `sub` hoặc IP), và (4) Xác thực JWT + input validation + parameterized SQL + kiểm tra ownership chống BOLA.

## Kết quả kiểm thử bằng curl (`test_curl.ps1`)

![Kiểm thử không token 401 kèm security headers, đăng nhập lấy JWT và input validation 400](images/result1.png)

**1. Kiểm thử JWT Auth (401), Security Headers, Login và Validation (400):**

- `GET /api/books` không có token trả về `401 UNAUTHORIZED` với `{"error":"missing token"}`, kèm đầy đủ headers từ `Flask-Talisman` (`Content-Security-Policy: default-src 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`) và `X-RateLimit-Limit: 30`.
- `POST /auth/login` với tài khoản `admin / admin123` trả về JWT `access_token` hợp lệ.
- `POST /api/books` với payload không hợp lệ trả về `400 BAD REQUEST` kèm headers giới hạn tốc độ (`X-RateLimit-Limit: 10`).

![Kiểm thử rate limiting POST /api/books trả về 429 khi vượt ngưỡng](images/result2.png)

**2. Kiểm thử Rate Limiting (`POST /api/books` giới hạn `10/minute`):**

- Gửi dồn 12 request tới `POST /api/books`: các request vượt giới hạn (từ request `9..12`, cộng với 2 request trước đó trong cùng phút) bị `Flask-Limiter` chặn và trả về `HTTP 429`.

## Chạy nhanh

Từ thư mục `B10/BTVN/Bai2`:

```powershell
$env:JWT_SECRET = "my-strong-secret-key-at-least-32-chars!"
$env:FORCE_HTTPS = "false"
..\..\..\.venv\Scripts\python.exe app.py
```

Mở PowerShell khác và chạy script kiểm thử [test_curl.ps1](test_curl.ps1):

```powershell
.\test_curl.ps1
```
