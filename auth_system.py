# auth_system.py
# WaterBuddy account management: Python + SQLite + Brevo SMTP.
# Passwords are stored as PBKDF2 hashes; raw passwords are never stored.

import hashlib
import re
import secrets
import smtplib
import sqlite3
import time
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlencode

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "waterbuddy.db"

PBKDF2_ITERATIONS = 310_000
TOKEN_LIFETIME_SECONDS = 30 * 60


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def init_database():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                email_verified INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS account_tokens (
                token_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL UNIQUE,
                purpose TEXT NOT NULL CHECK(purpose IN ('verify', 'reset')),
                expires_at INTEGER NOT NULL,
                used_at INTEGER,
                created_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id INTEGER PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
                profile_json TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS hydration_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                amount INTEGER NOT NULL,
                log_time TEXT NOT NULL,
                log_date TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_hydration_user_date
            ON hydration_logs(user_id, log_date)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tokens_user_purpose
            ON account_tokens(user_id, purpose, used_at)
        """)


def _password_hash(password, salt=None):
    salt = salt or secrets.token_bytes(32)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return digest.hex(), salt.hex()


def _check_password(password, stored_hash, stored_salt):
    candidate, _ = _password_hash(password, bytes.fromhex(stored_salt))
    return secrets.compare_digest(candidate, stored_hash)


def _secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return default


def _send_email(to_email, subject, body):
    required = [
        "BREVO_SMTP_SERVER", "BREVO_SMTP_PORT", "BREVO_SMTP_LOGIN",
        "BREVO_SMTP_KEY", "BREVO_SENDER_EMAIL", "APP_URL"
    ]
    config = {key: _secret(key) for key in required}
    missing = [key for key, value in config.items() if value in (None, "")]
    if missing:
        st.error("Email settings are incomplete. Check Streamlit Secrets.")
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = (
        f'{_secret("BREVO_SENDER_NAME", "WaterBuddy")} '
        f'<{config["BREVO_SENDER_EMAIL"]}>'
    )
    message["To"] = to_email
    message.set_content(body)

    try:
        with smtplib.SMTP(
            config["BREVO_SMTP_SERVER"], int(config["BREVO_SMTP_PORT"]), timeout=20
        ) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(config["BREVO_SMTP_LOGIN"], config["BREVO_SMTP_KEY"])
            server.send_message(message)
        return True
    except Exception:
        # Avoid exposing SMTP credentials or provider error details to users.
        st.error("We couldn't send the email. Please check Brevo settings and try again.")
        return False


def _new_token(user_id, purpose):
    raw = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    now = int(time.time())
    with get_db() as conn:
        conn.execute("""
            UPDATE account_tokens SET used_at = ?
            WHERE user_id = ? AND purpose = ? AND used_at IS NULL
        """, (now, user_id, purpose))
        conn.execute("""
            INSERT INTO account_tokens
            (user_id, token_hash, purpose, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, token_hash, purpose, now + TOKEN_LIFETIME_SECONDS, now))
    return raw


def _token_row(raw_token, purpose):
    digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = int(time.time())
    with get_db() as conn:
        return conn.execute("""
            SELECT token_id, user_id FROM account_tokens
            WHERE token_hash = ? AND purpose = ?
              AND used_at IS NULL AND expires_at > ?
        """, (digest, purpose, now)).fetchone()


def _base_url():
    return str(_secret("APP_URL", "")).rstrip("/")


def signup(username, email, password):
    username = username.strip()
    email = email.strip().lower()

    if len(username) < 2:
        return False, "Please enter your name."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."
    if len(password) < 10 or len(password) > 128:
        return False, "Password must be between 10 and 128 characters."

    password_hash, salt = _password_hash(password)
    try:
        with get_db() as conn:
            cursor = conn.execute("""
                INSERT INTO users
                (username, email, password_hash, password_salt, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (username, email, password_hash, salt, int(time.time())))
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

    token = _new_token(user_id, "verify")
    link = _base_url() + "/?" + urlencode({"action": "verify", "token": token})
    body = (
        f"Hello {username},\n\n"
        "Welcome to WaterBuddy! Verify your email using this link:\n\n"
        f"{link}\n\n"
        "This link expires in 30 minutes. If you did not create this account, "
        "you can ignore this email.\n\nWaterBuddy Team"
    )
    if _send_email(email, "Verify your WaterBuddy account", body):
        return True, "Account created! Check your inbox for the verification link."
    return False, "Your account was created, but the verification email could not be sent. Please try again later."


def verify_email(raw_token):
    row = _token_row(raw_token, "verify")
    if not row:
        return False, "This verification link is invalid, expired or already used."

    now = int(time.time())
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute("""
            SELECT token_id FROM account_tokens
            WHERE token_id = ? AND used_at IS NULL AND expires_at > ?
        """, (row["token_id"], now)).fetchone()
        if not current:
            return False, "This verification link is invalid, expired or already used."
        conn.execute("UPDATE users SET email_verified = 1 WHERE user_id = ?", (row["user_id"],))
        conn.execute("UPDATE account_tokens SET used_at = ? WHERE token_id = ?", (now, row["token_id"]))
    return True, "Email verified! You can now log in."


def login(email, password):
    email = email.strip().lower()
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    if not user or not _check_password(password, user["password_hash"], user["password_salt"]):
        return False, "Invalid email or password."
    if not user["email_verified"]:
        return False, "Please verify your email before logging in."

    st.session_state["wb_user"] = {
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
    }
    return True, "Welcome back!"


def request_password_reset(email):
    email = email.strip().lower()
    with get_db() as conn:
        user = conn.execute("""
            SELECT user_id, username, email FROM users
            WHERE email = ? AND email_verified = 1
        """, (email,)).fetchone()

    # Keep the same outward response for existing and unknown addresses.
    if not user:
        return True

    token = _new_token(user["user_id"], "reset")
    link = _base_url() + "/?" + urlencode({"action": "reset", "token": token})
    body = (
        f"Hello {user['username']},\n\n"
        "We received a request to reset your WaterBuddy password.\n"
        "Use this one-time link within 30 minutes:\n\n"
        f"{link}\n\n"
        "If you did not request this, ignore this email.\n\nWaterBuddy Team"
    )
    return _send_email(user["email"], "Reset your WaterBuddy password", body)


def reset_password(raw_token, new_password):
    if len(new_password) < 10 or len(new_password) > 128:
        return False, "Password must be between 10 and 128 characters."

    row = _token_row(raw_token, "reset")
    if not row:
        return False, "This reset link is invalid, expired or already used."

    password_hash, salt = _password_hash(new_password)
    now = int(time.time())

    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute("""
            SELECT token_id FROM account_tokens
            WHERE token_id = ? AND used_at IS NULL AND expires_at > ?
        """, (row["token_id"], now)).fetchone()
        if not current:
            return False, "This reset link is invalid, expired or already used."

        conn.execute("""
            UPDATE users SET password_hash = ?, password_salt = ?
            WHERE user_id = ?
        """, (password_hash, salt, row["user_id"]))
        conn.execute("""
            UPDATE account_tokens SET used_at = ?
            WHERE user_id = ? AND purpose = 'reset' AND used_at IS NULL
        """, (now, row["user_id"]))

    return True, "Password updated successfully. Please log in again."


def load_user_data(user_id):
    import json
    with get_db() as conn:
        profile_row = conn.execute(
            "SELECT profile_json FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        rows = conn.execute("""
            SELECT log_id, amount, log_time, log_date
            FROM hydration_logs WHERE user_id = ?
            ORDER BY log_id
        """, (user_id,)).fetchall()

    profile = json.loads(profile_row["profile_json"]) if profile_row else {}
    logs = [
        {"id": row["log_id"], "amount": row["amount"],
         "time": row["log_time"], "date": row["log_date"]}
        for row in rows
    ]
    return profile, logs


def save_profile(user_id, profile):
    import json
    with get_db() as conn:
        conn.execute("""
            INSERT INTO user_profiles (user_id, profile_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                profile_json = excluded.profile_json,
                updated_at = excluded.updated_at
        """, (user_id, json.dumps(profile), int(time.time())))


def add_water_log_db(user_id, amount, log_time, log_date):
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO hydration_logs (user_id, amount, log_time, log_date)
            VALUES (?, ?, ?, ?)
        """, (user_id, amount, log_time, log_date))
        return {
            "id": cursor.lastrowid,
            "amount": amount,
            "time": log_time,
            "date": log_date,
        }


def delete_water_log_db(user_id, log_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM hydration_logs WHERE user_id = ? AND log_id = ?",
            (user_id, log_id),
        )


def logout():
    for key in list(st.session_state.keys()):
        if key.startswith("wb_") or key in {
            "loaded_user_id", "page", "step", "profile", "water_logs",
            "goal_animation_done", "dial_weight", "dial_height"
        }:
            st.session_state.pop(key, None)
    st.rerun()


def auth_gate():
    init_database()

    if st.session_state.get("wb_user"):
        return True

    action = st.query_params.get("action")
    token = st.query_params.get("token")

    st.markdown("""
        <style>
        .stApp {
            background:
              radial-gradient(ellipse at 12% 0%, rgba(12,104,133,.30), transparent 42%),
              radial-gradient(ellipse at 88% 18%, rgba(34,91,157,.24), transparent 36%),
              linear-gradient(135deg,#041521,#082238 52%,#0a2b3d);
        }
        .auth-brand { text-align:center; font-size:2.5rem; font-weight:800; color:#f0fbff; }
        .auth-brand span { color:#20c9df; }
        .auth-tagline { text-align:center; color:#a9c5d6; margin-bottom:24px; }
        </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="auth-brand">💧 Water<span>Buddy</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="auth-tagline">Every drop has a purpose. Every sip makes a difference.</div>', unsafe_allow_html=True)

    if action == "verify" and token:
        ok, message = verify_email(token)
        st.query_params.clear()
        (st.success if ok else st.error)(message)

    elif action == "reset" and token:
        st.subheader("Create a new password")
        with st.form("wb_reset_form"):
            password = st.text_input("New password", type="password")
            confirm = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("RESET PASSWORD", use_container_width=True)
        if submitted:
            if password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, message = reset_password(token, password)
                if ok:
                    st.query_params.clear()
                    st.success(message)
                else:
                    st.error(message)
        return False

    login_tab, signup_tab = st.tabs(["LOGIN", "CREATE ACCOUNT"])

    with login_tab:
        with st.form("wb_login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("LOGIN", use_container_width=True)
        if submitted:
            ok, message = login(email, password)
            if ok:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

        with st.expander("Forgot your password? Click here"):
            with st.form("wb_forgot_form"):
                reset_email = st.text_input("Registered email address")
                reset_submitted = st.form_submit_button("SEND RESET LINK", use_container_width=True)
            if reset_submitted:
                if not reset_email.strip():
                    st.error("Enter your email address.")
                elif request_password_reset(reset_email):
                    st.success("If a verified account exists, a password reset email has been sent.")
                else:
                    st.error("We couldn't send the reset email. Please try again.")

    with signup_tab:
        with st.form("wb_signup_form"):
            username = st.text_input("Full name")
            email = st.text_input("Email address")
            password = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            st.caption("Use at least 10 characters.")
            submitted = st.form_submit_button("CREATE MY ACCOUNT", use_container_width=True)
        if submitted:
            if password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, message = signup(username, email, password)
                (st.success if ok else st.error)(message)

    return False
