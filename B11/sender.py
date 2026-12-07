import hashlib
import hmac
import json
import random
import time
import uuid
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

WEBHOOK_SECRET = b"whsec_demo_secret"
RECEIVER_URL = "http://127.0.0.1:5001/webhook"
RETRYABLE_STATUSES = {408, 429, 500, 502, 503, 504}

events_store = {}


def sign_payload(raw_body: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET, raw_body, hashlib.sha256).hexdigest()


def deliver_with_retry(event: dict, max_attempts: int = 4):
    raw_body = json.dumps(event, separators=(",", ":")).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "X-Signature": sign_payload(raw_body),
    }

    history = []
    for attempt in range(1, max_attempts + 1):
        retry_after = None
        try:
            resp = requests.post(RECEIVER_URL, data=raw_body, headers=headers, timeout=3)
            body = resp.json() if resp.headers.get("Content-Type", "").startswith("application/json") else resp.text
            history.append({"attempt": attempt, "status": resp.status_code, "body": body})
            print(f"[SENDER] attempt={attempt} event={event['event_id']} -> HTTP {resp.status_code}")

            if 200 <= resp.status_code < 300:
                return history
            if resp.status_code not in RETRYABLE_STATUSES:
                return history  # Không retry lỗi 4xx cố định (400/401/403/404)
            retry_after = resp.headers.get("Retry-After")
        except requests.RequestException as exc:
            history.append({"attempt": attempt, "error": str(exc)})
            print(f"[SENDER] attempt={attempt} event={event['event_id']} -> error: {exc}")

        if attempt < max_attempts:
            delay = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** (attempt - 1)) + random.uniform(0, 0.3)
            print(f"[SENDER] chờ {delay:.2f}s trước khi retry...")
            time.sleep(delay)

    return history


@app.post("/payments")
def create_payment():
    data = request.get_json(silent=True) or {}
    event_id = f"evt_{uuid.uuid4().hex[:8]}"
    event = {
        "event_id": event_id,
        "type": "payment.paid",
        "created_at": int(time.time()),
        "data": {
            "order_id": data.get("order_id", "ord_101"),
            "amount": data.get("amount", 150000),
            "currency": data.get("currency", "VND"),
        },
    }
    events_store[event_id] = event
    history = deliver_with_retry(event)
    return jsonify({"event": event, "delivery_history": history}), 201


@app.post("/payments/<event_id>/redeliver")
def redeliver_event(event_id: str):
    event = events_store.get(event_id)
    if not event:
        return jsonify({"error": "event not found"}), 404
    history = deliver_with_retry(event)
    return jsonify({"event": event, "delivery_history": history}), 200


if __name__ == "__main__":
    app.run(port=5000)
