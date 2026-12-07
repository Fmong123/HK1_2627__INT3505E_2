# Buổi 11–12: API Design Patterns & Webhook Demo

Thư mục này gồm:
1. **Demo chạy thử Webhook (Slide 34)**: `receiver.py` và `sender.py`.
2. **Bài tập về nhà (Slide 40)**: Phân tích một API công khai (Stripe API), liệt kê các pattern sử dụng và chỉ ra anti-pattern.

---

## Phần 1: Demo chạy thử Webhook (Slide 34)

**Mục tiêu quan sát:**
- Lần đầu receiver trả `500` (giả lập lỗi tạm thời).
- Sender tự **retry** (exponential backoff + jitter) với **cùng `event_id`**.
- Receiver nhận lại cùng `event_id` (kể cả khi gửi trùng nhiều lần) nhưng chỉ xử lý nghiệp vụ **đúng 1 lần** (idempotency) và kiểm tra chữ ký `X-Signature` (HMAC-SHA256).

### Cách chạy

Mở **2 terminal** tại thư mục `B11` (dùng `venv` của project):

```powershell
# Terminal 1 — Merchant (Webhook Receiver, cổng 5001)
..\venv\Scripts\python.exe receiver.py
```

```powershell
# Terminal 2 — Payment Gateway (Webhook Sender, cổng 5000)
..\venv\Scripts\python.exe sender.py
```

### Kịch bản test (Postman hoặc PowerShell)

**Bước 1 — Kích hoạt thanh toán (lần 1 lỗi `500`, lần 2 retry thành công `200`):**
```powershell
$res = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/payments `
  -ContentType "application/json" `
  -Body '{"order_id": "ord_101", "amount": 150000}'
$res | ConvertTo-Json -Depth 5
```
- Trong `delivery_history`: `attempt 1` nhận `500`, sender chờ ~`1s` rồi gửi lại `attempt 2` với cùng `event_id` → nhận `200` (`status: "processed"`, `revenue: 150000`).

![Bước 1: POST /payments — lỗi 500 lần đầu và retry thành công 200](images/result1.png)

**Bước 2 — Giả lập gửi trùng cùng `event_id`:**
```powershell
$eventId = $res.event.event_id
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5000/payments/$eventId/redeliver" | ConvertTo-Json -Depth 5
```
- Receiver trả `200` với `status: "duplicate_ignored"` và **không cộng tiền lần 2**.

![Bước 2: POST /payments/{event_id}/redeliver — nhận trùng và bỏ qua](images/result2.png)

**Bước 3 — Kiểm tra trạng thái cuối của Receiver:**
```powershell
Invoke-RestMethod -Method Get -Uri http://127.0.0.1:5001/state | ConvertTo-Json
```
- Kết quả: `revenue` vẫn là `150000` và `processed_events` chỉ chứa đúng 1 `event_id`.

![Bước 3: GET /state — doanh thu chỉ cộng đúng 1 lần](images/result3.png)

---

## Phần 2: BTVN — Phân tích một API công khai (Slide 40)

> **Đề bài:** Phân tích một API công khai, liệt kê các pattern nó dùng và chỉ ra ít nhất một anti-pattern.

### API được chọn: **Stripe API** (`https://api.stripe.com/v1`)

#### 1. Các API Design Patterns mà Stripe sử dụng

| Nhóm pattern | Pattern cụ thể | Ví dụ trong Stripe API |
| :--- | :--- | :--- |
| **CRUD lõi** | Standard Methods | `GET /v1/customers/{id}`, `POST /v1/customers`, `DELETE /v1/customers/{id}` — hành vi nhất quán trên các tài nguyên. |
| **CRUD lõi** | Custom Methods | `POST /v1/payment_intents/{id}/confirm`, `POST /v1/payment_intents/{id}/cancel` — biểu diễn hành động nghiệp vụ không thuần CRUD. |
| **Truy vấn** | Cursor Pagination | `GET /v1/charges?limit=10&starting_after=ch_xxx` — dùng cursor theo ID thay cho offset để tránh lệch trang khi dữ liệu thay đổi liên tục. |
| **Truy vấn** | Filtering | `GET /v1/charges?customer=cus_123&created[gte]=1700000000` — lọc tập kết quả bằng query params. |
| **Quan hệ** | Cross References & Selective Embedding (`expand`) | Mặc định chỉ trả ID tham chiếu (vd `"customer": "cus_123"`), khi cần chi tiết client thêm `?expand[]=customer` để nhúng có chọn lọc. |
| **Bất đồng bộ** | Webhook Push | Gửi sự kiện (`payment_intent.succeeded`, `charge.refunded`...) tới endpoint đã đăng ký, kèm `event.id` duy nhất và header `Stripe-Signature` (HMAC + timestamp). |
| **Bền vững (Resilience)** | Request Deduplication (`Idempotency-Key`) | Client gửi header `Idempotency-Key` với các request `POST`; retry cùng key sẽ trả lại kết quả cũ, tránh trừ tiền trùng. |
| **Bền vững (Resilience)** | Retry + Exponential Backoff | Hỗ trợ retry an toàn cho `429` / `5xx`, tôn trọng `Retry-After` khi bị rate limit. |

#### 2. Anti-pattern trong Stripe API

1. **Dùng `POST` để cập nhật một phần (Partial Update) thay vì `PATCH`:**
   - Để sửa một vài trường của khách hàng, Stripe dùng `POST /v1/customers/{id}` (ví dụ chỉ gửi `email=new@example.com`) thay vì `PATCH /v1/customers/{id}`.
   - **Vấn đề:** Đi ngược quy ước HTTP chuẩn (Slide 6 & 10), nơi `POST` mang nghĩa tạo mới trên collection và không mặc định idempotent, còn `PATCH` mới là cập nhật một phần. Điều này làm giảm tính dự đoán nếu client chỉ dựa vào ngữ nghĩa chuẩn của HTTP method.
2. **Dùng `application/x-www-form-urlencoded` cho request body trong khi response là JSON:**
   - Request gửi lên phải mã hóa dạng form (vd `metadata[order_id]=101&expand[]=customer`), không đồng nhất kiểu dữ liệu với response JSON và kém trực quan với object lồng nhau hoặc kiểu số/boolean.
