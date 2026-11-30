import time
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


@app.get("/api/orders")
def list_orders():
    return jsonify(orders=[{"id": 1, "item": "book"}, {"id": 2, "item": "pen"}]), 200


@app.post("/api/orders")
def create_order():
    delay = request.args.get("delay", type=float, default=0.0)
    if 0 < delay <= 5.0:
        time.sleep(delay)
    return jsonify(id=42, status="created"), 201


@app.get("/api/error")
def trigger_error():
    return jsonify(error="simulated internal server error"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
