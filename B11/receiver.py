import hashlib
import hmac
from flask import Flask, jsonify, request

app = Flask(__name__)

WEBHOOK_SECRET = b"whsec_demo_secret"

fail_once_ids = set()     # Đánh dấu event_id đã giả lập lỗi 500 ở lần gọi đầu
processed_events = set()  # Lưu event_id đã xử lý thành công để chống trùng
revenue = 0


def verify_signature(raw_body: bytes, signature: str) -> bool:
    expected = hmac.new(WEBHOOK_SECRET, raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


@app.post("/webhook")
def receive_webhook():
    global revenue

    if not verify_signature(request.get_data(), request.headers.get("X-Signature", "")):
        return jsonify({"error": "invalid signature"}), 401

    event = request.get_json(silent=True) or {}
    event_id = event.get("event_id")
    amount = event.get("data", {}).get("amount", 0)

    if not event_id:
        return jsonify({"error": "missing event_id"}), 400

    # 1. Giả lập lỗi tạm thời ở lần đầu nhận event_id này (kích hoạt retry)
    if event_id not in fail_once_ids:
        fail_once_ids.add(event_id)
        print(f"[RECEIVER] {event_id} -> 500 (giả lập lỗi tạm thời ở lần đầu)")
        return jsonify({"error": "temporary server error"}), 500

    # 2. Chống xử lý trùng bằng event_id (idempotency)
    if event_id in processed_events:
        print(f"[RECEIVER] {event_id} -> 200 duplicate_ignored (revenue={revenue})")
        return jsonify({"status": "duplicate_ignored", "event_id": event_id, "revenue": revenue}), 200

    # 3. Xử lý nghiệp vụ đúng 1 lần
    processed_events.add(event_id)
    revenue += amount
    print(f"[RECEIVER] {event_id} -> 200 processed +{amount} (revenue={revenue})")
    return jsonify({"status": "processed", "event_id": event_id, "revenue": revenue}), 200


@app.get("/state")
def get_state():
    return jsonify({
        "revenue": revenue,
        "processed_events": sorted(processed_events),
    })


if __name__ == "__main__":
    app.run(port=5001)
