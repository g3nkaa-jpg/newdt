#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local Auth + Progress API for Dot Game (no design/gameplay changes).
- Serves existing static files from the current folder.
- Registration + "email" verification via code (echoed in response/logs for local testing).
- Login with verified accounts.
- Resend verification code with cooldown.
- Save/Load player progress per user.
- No external services needed (SQLite DB).

Run:
    pip install flask
    python auth_server_local.py
Then open:
    http://localhost:5000/auth-game-complete.html   (arba jūsų HTML failą su registracija)

Jei jūsų HTML naudoja šiek tiek kitokius API kelius, šiame serveryje yra keli alias'ai,
kad "iš dėžutės" veiktų dažniausiai sutinkami pavadinimai.
"""
from __future__ import annotations

import os
import re
import time
import json
import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple

from flask import Flask, request, jsonify, send_from_directory, make_response

APP_PORT = int(os.environ.get("PORT", 5000))
DB_PATH  = os.environ.get("DOTGAME_DB", "dotgame.db")

# ===== Helpers =====

def now_ts() -> int:
    return int(time.time())

def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str,str]:
    if salt is None:
        salt = secrets.token_hex(16)
    h = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return h, salt

def valid_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email))

def new_code() -> str:
    return f"{secrets.randbelow(1000000):06d}"  # 6-digit

def new_token() -> str:
    return secrets.token_urlsafe(32)

# ===== Database =====

def get_db():
    # Ensure DB folder exists if DOTGAME_DB points to a subdir
    db_dir = os.path.dirname(DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            pw_hash TEXT NOT NULL,
            pw_salt TEXT NOT NULL,
            is_verified INTEGER NOT NULL DEFAULT 0,
            verify_code TEXT,
            verify_expires INTEGER,
            last_resend_at INTEGER,
            created_at INTEGER NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER PRIMARY KEY,
            data TEXT,
            updated_at INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()

# ===== Flask app (serves static from current dir) =====

app = Flask(__name__, static_folder='.', static_url_path='')

@app.after_request
def add_no_cache(resp):
    # Helpful in dev to avoid aggressive caching
    resp.headers['Cache-Control'] = 'no-store'
    return resp

@app.route('/')
def root():
    # Open the main index if present
    if os.path.exists('auth-game-complete.html'):
        return send_from_directory('.', 'auth-game-complete.html')
    if os.path.exists('index.html'):
        return send_from_directory('.', 'index.html')
    return "Dot Game server is running", 200

# Serve any existing static files in the folder (HTML/CSS/JS/images...)
@app.route('/<path:path>')
def static_proxy(path):
    if os.path.exists(path):
        return send_from_directory('.', path)
    return "Not found", 404

# ===== Auth & Progress API =====

VERIF_CODE_TTL = 15 * 60   # 15 min
RESEND_COOLDOWN = 60       # 60 s
SESSION_TTL = 7 * 24 * 3600 # 7 d

def find_user_by_email(cur, email: str):
    return cur.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()

def get_user_by_token(cur, token: str):
    s = cur.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
    if not s:
        return None, None
    if s['expires_at'] < now_ts():
        return None, None
    u = cur.execute("SELECT * FROM users WHERE id = ?", (s['user_id'],)).fetchone()
    return u, s

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify(ok=True, ts=now_ts())

@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    if not valid_email(email):
        return jsonify(ok=False, error="Neteisingas el. paštas"), 400
    if len(password) < 6:
        return jsonify(ok=False, error="Slaptažodis per trumpas"), 400

    conn = get_db()
    cur = conn.cursor()
    u = find_user_by_email(cur, email)
    code = new_code()
    exp  = now_ts() + VERIF_CODE_TTL
    if u:
        # Update existing (e.g., re-register or resend path)
        cur.execute("""UPDATE users SET verify_code=?, verify_expires=?, last_resend_at=? WHERE email=?""",
                    (code, exp, now_ts(), email))
    else:
        pw_hash, salt = hash_password(password)
        cur.execute("""INSERT INTO users (email, pw_hash, pw_salt, is_verified, verify_code, verify_expires, last_resend_at, created_at)
                       VALUES (?, ?, ?, 0, ?, ?, ?, ?)""",
                    (email, pw_hash, salt, code, exp, now_ts(), now_ts()))
    conn.commit()
    conn.close()

    # LOCAL: echo code so you can test without email service
    print(f"[REGISTER] {email} verification code = {code} (valid 15min)")
    return jsonify(ok=True, message="Patvirtinimo kodas išsiųstas (lokalus režimas)",
                   echo_code=code, valid_seconds=VERIF_CODE_TTL)

@app.route('/api/verify-email', methods=['POST'])
def api_verify_email():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    code = (data.get('code') or '').strip()

    conn = get_db()
    cur = conn.cursor()
    u = find_user_by_email(cur, email)
    if not u:
        conn.close()
        return jsonify(ok=False, error="Vartotojas nerastas"), 404
    if u['is_verified']:
        conn.close()
        return jsonify(ok=True, message="Jau patvirtinta")

    if not code or u['verify_code'] != code:
        conn.close()
        return jsonify(ok=False, error="Neteisingas kodas"), 400
    if u['verify_expires'] < now_ts():
        conn.close()
        return jsonify(ok=False, error="Kodas nebegalioja"), 400

    cur.execute("UPDATE users SET is_verified=1 WHERE id=?", (u['id'],))
    conn.commit()
    conn.close()
    return jsonify(ok=True, message="El. paštas patvirtintas")

# Alias in case your frontend posts here:
@app.route('/api/verify', methods=['POST'])
def api_verify_alias():
    return api_verify_email()

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    conn = get_db()
    cur = conn.cursor()
    u = find_user_by_email(cur, email)
    if not u:
        conn.close()
        return jsonify(ok=False, error="Vartotojas nerastas"), 404
    if not u['is_verified']:
        conn.close()
        return jsonify(ok=False, error="El. paštas dar nepatvirtintas"), 403

    calc_hash, _ = hash_password(password, u['pw_salt'])
    if calc_hash != u['pw_hash']:
        conn.close()
        return jsonify(ok=False, error="Neteisingas slaptažodis"), 401

    token = new_token()
    cur.execute("""INSERT INTO sessions (token, user_id, created_at, expires_at)
                   VALUES (?, ?, ?, ?)""",
                (token, u['id'], now_ts(), now_ts()+SESSION_TTL))
    conn.commit()
    conn.close()
    return jsonify(ok=True, token=token, expires_in=SESSION_TTL)

@app.route('/api/resend-verification', methods=['POST'])
@app.route('/api/resend', methods=['POST'])   # alias
def api_resend():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get('email') or '').strip().lower()

    conn = get_db()
    cur = conn.cursor()
    u = find_user_by_email(cur, email)
    if not u:
        conn.close()
        return jsonify(ok=False, error="Vartotojas nerastas"), 404
    if u['is_verified']:
        conn.close()
        return jsonify(ok=True, message="Jau patvirtinta")

    last = u['last_resend_at'] or 0
    if now_ts() - last < RESEND_COOLDOWN:
        conn.close()
        return jsonify(ok=False, error=f"Bandykite po {RESEND_COOLDOWN - (now_ts()-last)} s"), 429

    code = new_code()
    exp  = now_ts() + VERIF_CODE_TTL
    cur.execute("""UPDATE users SET verify_code=?, verify_expires=?, last_resend_at=? WHERE id=?""",
                (code, exp, now_ts(), u['id']))
    conn.commit()
    conn.close()

    print(f"[RESEND] {email} verification code = {code} (valid 15min)")
    return jsonify(ok=True, message="Kodas persiųstas (lokalus režimas)",
                   echo_code=code, valid_seconds=VERIF_CODE_TTL)

def _require_user_from_token(data) -> Tuple[Optional[sqlite3.Row], Optional[str]]:
    token = (data.get('token') or data.get('authToken') or '').strip()
    if not token and 'Authorization' in request.headers:
        # Support "Bearer <token>"
        auth = request.headers.get('Authorization','')
        if auth.lower().startswith('bearer '):
            token = auth.split(' ',1)[1].strip()
    if not token:
        return None, "Trūksta token"
    conn = get_db()
    cur = conn.cursor()
    u, s = get_user_by_token(cur, token)
    conn.close()
    if not u:
        return None, "Neteisingas arba pasenęs token"
    return u, None

@app.route('/api/save', methods=['POST'])
@app.route('/api/save-progress', methods=['POST'])  # alias
def api_save():
    data = request.get_json(force=True, silent=True) or {}
    u, err = _require_user_from_token(data)
    if err:
        return jsonify(ok=False, error=err), 401

    # We store arbitrary JSON payload as the "progress data"
    progress = data.get('progress') or data.get('data') or {}
    try:
        payload = json.dumps(progress)
    except TypeError:
        return jsonify(ok=False, error="Netinkami duomenys"), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""INSERT INTO progress (user_id, data, updated_at)
                   VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at
                """, (u['id'], payload, now_ts()))
    conn.commit()
    conn.close()
    return jsonify(ok=True)

@app.route('/api/load', methods=['GET','POST'])
@app.route('/api/load-progress', methods=['GET','POST'])  # alias
def api_load():
    if request.method == 'POST':
        data = request.get_json(force=True, silent=True) or {}
    else:
        # For GET allow token in query param for convenience
        token = request.args.get('token','')
        data = {'token': token}
    u, err = _require_user_from_token(data)
    if err:
        return jsonify(ok=False, error=err), 401

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT data FROM progress WHERE user_id=?", (u['id'],)).fetchone()
    conn.close()
    progress = json.loads(row['data']) if row and row['data'] else {}
    return jsonify(ok=True, progress=progress)

# Optional: URL-based verification like /verify?token=CODE&email=...
@app.route('/verify')
def verify_url():
    email = (request.args.get('email') or '').strip().lower()
    code  = (request.args.get('token') or '').strip()
    if not email or not code:
        return make_response("Trūksta email arba token", 400)

    conn = get_db()
    cur = conn.cursor()
    u = find_user_by_email(cur, email)
    if not u:
        conn.close()
        return make_response("Vartotojas nerastas", 404)
    if u['is_verified']:
        conn.close()
        return "Jau patvirtinta. Galite uždaryti šį langą."
    if u['verify_code'] != code or u['verify_expires'] < now_ts():
        conn.close()
        return make_response("Kodas neteisingas arba pasenęs", 400)

    cur.execute("UPDATE users SET is_verified=1 WHERE id=?", (u['id'],))
    conn.commit()
    conn.close()
    return "El. paštas patvirtintas! Grįžkite į žaidimą ir prisijunkite."

def main():
    init_db()
    print(f"Dot Game local server on http://localhost:{APP_PORT}")
    print("Static files served from current folder.")
    print("API endpoints: /api/register, /api/verify-email, /api/login, /api/resend-verification, /api/save, /api/load")
    app.run(host="0.0.0.0", port=APP_PORT, debug=True)

if __name__ == "__main__":
    main()
