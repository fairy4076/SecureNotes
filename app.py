"""SecureNotes: a small notes API built with security controls."""
import os
import secrets
import sqlite3
from contextlib import closing
from functools import wraps

from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE, password TEXT, token TEXT);
CREATE TABLE IF NOT EXISTS notes(
  id INTEGER PRIMARY KEY, owner INTEGER, body TEXT);
"""


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    path = db_path or os.environ.get("DB_PATH", "notes.db")

    def query(sql, args=()):
        with closing(sqlite3.connect(path)) as db, db:
            cur = db.execute(sql, args)
            return cur.fetchall(), cur.lastrowid

    with closing(sqlite3.connect(path)) as db:
        db.executescript(SCHEMA)

    def body_field(name, low, high):
        data = request.get_json(silent=True)
        value = data.get(name) if isinstance(data, dict) else None
        if isinstance(value, str) and low <= len(value) <= high:
            return value
        return None

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization", "")
            rows, _ = query("SELECT id FROM users WHERE token = ?",
                            (token.removeprefix("Bearer "),))
            if not rows:
                return jsonify(error="unauthorised"), 401
            g.user = rows[0][0]
            return view(*args, **kwargs)
        return wrapper

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/register")
    def register():
        name = body_field("name", 3, 30)
        password = body_field("password", 10, 128)
        if not name or not password:
            return jsonify(error="name 3-30, password 10-128 chars"), 400
        try:
            query("INSERT INTO users(name, password) VALUES (?, ?)",
                  (name, generate_password_hash(password)))
        except sqlite3.IntegrityError:
            return jsonify(error="name taken"), 409
        return jsonify(ok=True), 201

    @app.post("/login")
    def login():
        name = body_field("name", 3, 30)
        password = body_field("password", 10, 128)
        rows, _ = query("SELECT id, password FROM users WHERE name = ?", (name,))
        if not password or not rows or not check_password_hash(rows[0][1], password):
            return jsonify(error="invalid credentials"), 401
        token = secrets.token_urlsafe(32)
        query("UPDATE users SET token = ? WHERE id = ?", (token, rows[0][0]))
        return jsonify(token=token)

    @app.post("/notes")
    @login_required
    def add_note():
        text = body_field("body", 1, 1000)
        if not text:
            return jsonify(error="body 1-1000 chars"), 400
        _, note_id = query("INSERT INTO notes(owner, body) VALUES (?, ?)",
                           (g.user, text))
        return jsonify(id=note_id), 201

    @app.get("/notes/<int:note_id>")
    @login_required
    def get_note(note_id):
        rows, _ = query("SELECT body FROM notes WHERE id = ? AND owner = ?",
                        (note_id, g.user))
        if not rows:
            return jsonify(error="not found"), 404
        return jsonify(id=note_id, body=rows[0][0])

    return app
