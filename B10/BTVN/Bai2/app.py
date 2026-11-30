import datetime
import os
import sqlite3
from contextlib import closing
from functools import wraps

import jwt
from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# --- LỚP 1: Secrets từ biến môi trường & tắt DEBUG ---
JWT_SECRET = os.environ["JWT_SECRET"]
DB_URL = os.environ.get("DATABASE_URL", "books.db")
app.config["DEBUG"] = False

# --- LỚP 2: Security Headers với Flask-Talisman ---
# Đặt FORCE_HTTPS=false khi test HTTP trên localhost; production đặt true
FORCE_HTTPS = os.environ.get("FORCE_HTTPS", "false").lower() == "true"
Talisman(
    app,
    force_https=FORCE_HTTPS,
    strict_transport_security=True,
    content_security_policy={"default-src": "'none'"},
)


@app.after_request
def no_store_auth(resp):
    if request.path.startswith("/auth/"):
        resp.cache_control.no_store = True
    return resp


# --- LỚP 3: Rate Limiting với Flask-Limiter ---
def client_key():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        try:
            payload = jwt.decode(
                auth[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            return f"u:{payload['sub']}"
        except (jwt.PyJWTError, KeyError):
            pass
    return f"ip:{get_remote_address()}"


limiter = Limiter(
    client_key,
    app=app,
    storage_uri=os.environ.get("REDIS_URI", "memory://"),
    default_limits=["100/hour", "30/minute"],
    headers_enabled=True,
)


@app.errorhandler(429)
def too_many(e):
    return jsonify(error="too many requests"), 429


# --- Database SQLite (Parameterized Query chống SQLi) ---
def init_db():
    with closing(sqlite3.connect(DB_URL)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                price REAL NOT NULL,
                owner TEXT NOT NULL
            )
            """
        )
        # Tạo sẵn 1 user mẫu (admin / admin123) để tiện test
        cur = conn.execute("SELECT 1 FROM users WHERE username = ?", ("admin",))
        if cur.fetchone() is None:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                ("admin", generate_password_hash("admin123")),
            )
        conn.commit()


init_db()


# --- LỚP 4: Xác thực JWT + Input Validation ---
def jwt_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify(error="missing token"), 401
        try:
            g.user = jwt.decode(
                auth[7:],
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
        except jwt.PyJWTError:
            return jsonify(error="invalid or expired token"), 401
        return f(*args, **kwargs)

    return wrapper


def validate_book_payload(body):
    if not isinstance(body, dict):
        return None, "JSON body required"
    title = body.get("title")
    author = body.get("author")
    price = body.get("price")

    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
        return None, "title must be a string (1-100 chars)"
    if not isinstance(author, str) or not 1 <= len(author.strip()) <= 80:
        return None, "author must be a string (1-80 chars)"
    if not isinstance(price, (int, float)) or isinstance(price, bool) or price < 0 or price > 10000:
        return None, "price must be a number between 0 and 10000"

    return {"title": title.strip(), "author": author.strip(), "price": float(price)}, None


# --- Auth Endpoints ---
@app.post("/auth/register")
@limiter.limit("5/minute", key_func=get_remote_address)
def register():
    body = request.get_json(silent=True) or {}
    username = body.get("username")
    password = body.get("password")
    if not isinstance(username, str) or not 3 <= len(username.strip()) <= 32:
        return jsonify(error="username must be 3-32 chars"), 400
    if not isinstance(password, str) or len(password) < 6:
        return jsonify(error="password must be at least 6 chars"), 400

    try:
        with closing(sqlite3.connect(DB_URL)) as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username.strip(), generate_password_hash(password)),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return jsonify(error="username already exists"), 409

    return jsonify(message="registered", username=username.strip()), 201


@app.post("/auth/login")
@limiter.limit("5/minute", key_func=get_remote_address)
def login():
    body = request.get_json(silent=True) or {}
    username = body.get("username", "")
    password = body.get("password", "")
    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify(error="invalid credentials"), 400

    with closing(sqlite3.connect(DB_URL)) as conn:
        row = conn.execute(
            "SELECT username, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if row is None or not check_password_hash(row[1], password):
        return jsonify(error="invalid username or password"), 401

    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode(
        {"sub": row[0], "exp": now + datetime.timedelta(hours=1)},
        JWT_SECRET,
        algorithm="HS256",
    )
    return jsonify(access_token=token), 200


# --- CRUD Endpoints (/api/books) ---
@app.get("/api/books")
@jwt_required
def list_books():
    with closing(sqlite3.connect(DB_URL)) as conn:
        rows = conn.execute(
            "SELECT id, title, author, price FROM books WHERE owner = ?",
            (g.user["sub"],),
        ).fetchall()
    return jsonify(
        [{"id": r[0], "title": r[1], "author": r[2], "price": r[3]} for r in rows]
    ), 200


@app.post("/api/books")
@limiter.limit("10/minute")
@jwt_required
def create_book():
    data, err = validate_book_payload(request.get_json(silent=True))
    if err:
        return jsonify(error=err), 400

    with closing(sqlite3.connect(DB_URL)) as conn:
        cur = conn.execute(
            "INSERT INTO books (title, author, price, owner) VALUES (?, ?, ?, ?)",
            (data["title"], data["author"], data["price"], g.user["sub"]),
        )
        conn.commit()
        book_id = cur.lastrowid

    return jsonify(id=book_id, **data), 201


@app.get("/api/books/<int:book_id>")
@jwt_required
def get_book(book_id):
    with closing(sqlite3.connect(DB_URL)) as conn:
        row = conn.execute(
            "SELECT id, title, author, price FROM books WHERE id = ? AND owner = ?",
            (book_id, g.user["sub"]),
        ).fetchone()
    if row is None:
        return jsonify(error="book not found"), 404
    return jsonify(id=row[0], title=row[1], author=row[2], price=row[3]), 200


@app.put("/api/books/<int:book_id>")
@jwt_required
def update_book(book_id):
    data, err = validate_book_payload(request.get_json(silent=True))
    if err:
        return jsonify(error=err), 400

    with closing(sqlite3.connect(DB_URL)) as conn:
        cur = conn.execute(
            "UPDATE books SET title = ?, author = ?, price = ? WHERE id = ? AND owner = ?",
            (data["title"], data["author"], data["price"], book_id, g.user["sub"]),
        )
        conn.commit()
    if cur.rowcount == 0:
        return jsonify(error="book not found"), 404
    return jsonify(id=book_id, **data), 200


@app.delete("/api/books/<int:book_id>")
@jwt_required
def delete_book(book_id):
    with closing(sqlite3.connect(DB_URL)) as conn:
        cur = conn.execute(
            "DELETE FROM books WHERE id = ? AND owner = ?",
            (book_id, g.user["sub"]),
        )
        conn.commit()
    if cur.rowcount == 0:
        return jsonify(error="book not found"), 404
    return "", 204


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
