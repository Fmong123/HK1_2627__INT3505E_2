# (1) Secrets từ environment
import os
import sqlite3
from contextlib import closing
from functools import wraps

import jwt
from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

app = Flask(__name__)
JWT_SECRET = os.environ["JWT_SECRET"]
DB_URL = os.environ["DATABASE_URL"]  # Ví dụ: items.db

# (2) HTTPS / security headers
# Mặc định force_https=True như slide; đặt FORCE_HTTPS=false khi test HTTP trên localhost
force_https = os.environ.get("FORCE_HTTPS", "true").lower() == "true"
Talisman(
    app,
    force_https=force_https,
    strict_transport_security=True,
    content_security_policy={"default-src": "'none'"},
)
app.config["DEBUG"] = False


# Khởi tạo bảng SQLite đơn giản (thay id giả lập bằng DB thật)
def init_db():
    with closing(sqlite3.connect(DB_URL)) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL)"
        )
        conn.commit()


init_db()


# (3) Rate-limit: user đã verify hoặc IP
def client_key():
    a = request.headers.get("Authorization", "")
    if a.startswith("Bearer "):
        try:
            c = jwt.decode(
                a[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            return "u:" + str(c["sub"])
        except (jwt.PyJWTError, KeyError):
            pass
    return "ip:" + get_remote_address()


# Mặc định redis://redis:6379 như slide; đặt REDIS_URI=memory:// khi test nhanh không cần Redis
limiter = Limiter(
    client_key,
    app=app,
    storage_uri=os.environ.get("REDIS_URI", "redis://redis:6379"),
    headers_enabled=True,
)


@app.errorhandler(429)
def too_many(e):
    return jsonify(err="too many requests"), 429


# (4) Decorator: reject invalid JWT
def jwt_required(f):
    @wraps(f)
    def w(*a, **k):
        a_hdr = request.headers.get("Authorization", "")
        if not a_hdr.startswith("Bearer "):
            return jsonify(err="missing token"), 401
        try:
            g.user = jwt.decode(
                a_hdr[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
        except jwt.PyJWTError:
            return jsonify(err="invalid token"), 401
        return f(*a, **k)

    return w


# Endpoint: thứ tự decorator @limiter.limit -> @jwt_required -> handler
@app.post("/items")
@limiter.limit("10/minute")
@jwt_required
def create_item():
    body = request.get_json(silent=True)
    name = body.get("name") if isinstance(body, dict) else None
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64:
        return {"err": "invalid name"}, 400

    clean_name = name.strip()
    with closing(sqlite3.connect(DB_URL)) as conn:
        cur = conn.execute("INSERT INTO items (name) VALUES (?)", (clean_name,))
        conn.commit()
        item_id = cur.lastrowid

    return {"id": item_id, "name": clean_name}, 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
