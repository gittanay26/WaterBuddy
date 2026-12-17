# auth_system.py
# WaterBuddy authentication: Python + SQLite + Brevo Transactional Email API.
# Configure BREVO_API_KEY, BREVO_SENDER_EMAIL, BREVO_SENDER_NAME and APP_URL
# in Streamlit Cloud > App settings > Secrets. Never commit real keys to GitHub.

import hashlib
import html
import json
import re
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlencode

import requests
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "waterbuddy.db"
PBKDF2_ITERATIONS = 310_000
TOKEN_EXPIRY_SECONDS = 30 * 60
BREVO_EMAIL_URL = "https://api.brevo.com/v3/smtp/email"


# ------------------------- DATABASE -------------------------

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


# ---------------------- PASSWORD SECURITY -------------------

def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(32)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return digest.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    candidate, _ = hash_password(password, bytes.fromhex(stored_salt))
    return secrets.compare_digest(candidate, stored_hash)


# ---------------------- STREAMLIT SECRETS -------------------

def get_secret(key, default=None):
    try:
        return st.secrets[key]
    except Exception:
        return default


def get_app_url():
    return str(get_secret("APP_URL", "")).strip().rstrip("/")


# ----------------------- BREVO API EMAIL --------------------

def send_email(to_email, subject, body, html_body=None):
    """Send transactional email through Brevo v3 API (not SMTP)."""
    api_key = get_secret("BREVO_API_KEY")
    sender_email = get_secret("BREVO_SENDER_EMAIL")
    sender_name = get_secret("BREVO_SENDER_NAME", "WaterBuddy")

    if not api_key or not sender_email:
        st.error(
            "Brevo API settings are incomplete. Add BREVO_API_KEY and "
            "BREVO_SENDER_EMAIL to Streamlit Cloud Secrets."
        )
        return False

    payload = {
        "sender": {"name": str(sender_name), "email": str(sender_email)},
        "to": [{"email": str(to_email)}],
        "subject": str(subject),
        "textContent": str(body),
    }
    if html_body:
        payload["htmlContent"] = html_body

    headers = {
        "accept": "application/json",
        "api-key": str(api_key),
        "content-type": "application/json",
    }

    try:
        response = requests.post(
            BREVO_EMAIL_URL, headers=headers, json=payload, timeout=20
        )
        if response.status_code in (200, 201, 202):
            return True

        try:
            detail = response.json().get("message", "Unknown Brevo API error")
        except ValueError:
            detail = "Brevo returned an unreadable response."
        st.error(f"Brevo email error (HTTP {response.status_code}): {detail}")
        return False
    except requests.RequestException:
        st.error("Could not connect to Brevo. Please try again.")
        return False


# ------------------------- TOKENS ----------------------------

def create_token(user_id, purpose):
    raw = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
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
        """, (user_id, digest, purpose, now + TOKEN_EXPIRY_SECONDS, now))
    return raw


def get_valid_token(raw, purpose):
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    now = int(time.time())
    with get_db() as conn:
        return conn.execute("""
            SELECT token_id, user_id FROM account_tokens
            WHERE token_hash = ? AND purpose = ?
              AND used_at IS NULL AND expires_at > ?
        """, (digest, purpose, now)).fetchone()


def consume_token(token_id, user_id, purpose):
    now = int(time.time())
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT token_id FROM account_tokens
            WHERE token_id = ? AND user_id = ? AND purpose = ?
              AND used_at IS NULL AND expires_at > ?
        """, (token_id, user_id, purpose, now)).fetchone()
        if not row:
            return False
        conn.execute("""
            UPDATE account_tokens SET used_at = ?
            WHERE token_id = ? AND used_at IS NULL
        """, (now, token_id))
        return True


# --------------------- EMAIL VERIFICATION --------------------

def send_verification_email(user_id, username, email):
    app_url = get_app_url()
    if not app_url:
        st.error("APP_URL is missing from Streamlit Secrets.")
        return False

    token = create_token(user_id, "verify")
    link = app_url + "/?" + urlencode({"action": "verify", "token": token})
    safe_name = html.escape(str(username))
    safe_link = html.escape(link, quote=True)

    text_body = f"""Hello {username},

Welcome to WaterBuddy!

Verify your email by opening this link:
{link}

This link expires in 30 minutes and can only be used once.

If you did not create this account, ignore this email.

WaterBuddy Team
"""

    html_body = f'''<!doctype html>
<html>
  <body style="margin:0;padding:32px 12px;background:#f2f7fb;font-family:Arial,sans-serif;color:#183047;">
    <div style="max-width:520px;margin:0 auto;padding:34px 28px;background:#ffffff;border-radius:18px;text-align:center;">
      <div style="font-size:38px;font-weight:700;color:#087eBA;">💧 WaterBuddy</div>
      <h2 style="margin:26px 0 12px;">Hello {safe_name}!</h2>
      <p style="font-size:16px;line-height:1.6;">Welcome to WaterBuddy. Please verify your email address to activate your account.</p>
      <p style="margin:28px 0;">
        <a href="{safe_link}" style="display:inline-block;padding:15px 30px;background:#087eba;color:#ffffff;text-decoration:none;border-radius:9px;font-size:15px;font-weight:700;">VERIFY MY EMAIL</a>
      </p>
      <p style="font-size:13px;line-height:1.5;color:#687987;">This button expires in 30 minutes and can only be used once.</p>
      <p style="margin-top:28px;color:#183047;">WaterBuddy Team 💧</p>
    </div>
  </body>
</html>'''

    return send_email(
        email,
        "Verify your WaterBuddy account",
        text_body,
        html_body=html_body,
    )


def verify_email(raw_token):
    token = get_valid_token(raw_token, "verify")
    if not token:
        return False, "Verification link is invalid, expired or already used."
    if not consume_token(token["token_id"], token["user_id"], "verify"):
        return False, "Verification link is invalid, expired or already used."

    with get_db() as conn:
        conn.execute(
            "UPDATE users SET email_verified = 1 WHERE user_id = ?",
            (token["user_id"],),
        )
    return True, "Email verified successfully! You can now log in."


def resend_verification(email):
    email = email.strip().lower()
    with get_db() as conn:
        user = conn.execute("""
            SELECT user_id, username, email FROM users
            WHERE email = ? AND email_verified = 0
        """, (email,)).fetchone()
    if not user:
        return False
    return send_verification_email(user["user_id"], user["username"], user["email"])


# ----------------------- SIGNUP / LOGIN ----------------------

def signup(username, email, password):
    username, email = username.strip(), email.strip().lower()
    if len(username) < 2:
        return False, "Please enter your full name."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."
    if not 10 <= len(password) <= 128:
        return False, "Password must be between 10 and 128 characters."

    password_hash, salt = hash_password(password)
    try:
        with get_db() as conn:
            cursor = conn.execute("""
                INSERT INTO users
                (username, email, password_hash, password_salt, email_verified, created_at)
                VALUES (?, ?, ?, ?, 0, ?)
            """, (username, email, password_hash, salt, int(time.time())))
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

    sent = send_verification_email(user_id, username, email)
    if sent:
        return True, "Account created! Check your inbox for the verification link."
    return False, (
        "Your account was created, but the verification email could not be sent. "
        "Check Brevo settings and use Resend Verification Email."
    )


def login(email, password):
    email = email.strip().lower()
    with get_db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

    if not user or not verify_password(
        password, user["password_hash"], user["password_salt"]
    ):
        return False, "Invalid email or password."

    if not user["email_verified"]:
        st.session_state["pending_verification_email"] = email
        return False, "Please verify your email before logging in."

    st.session_state["wb_user"] = {
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
    }
    st.session_state["wb_guest"] = False
    st.session_state.pop("pending_verification_email", None)
    return True, "Login successful!"


# ------------------- FORGOT / RESET PASSWORD -----------------

def send_password_reset(email):
    email = email.strip().lower()
    with get_db() as conn:
        user = conn.execute("""
            SELECT user_id, username, email FROM users
            WHERE email = ? AND email_verified = 1
        """, (email,)).fetchone()

    # Avoid revealing whether an email address has an account.
    if not user:
        return True

    app_url = get_app_url()
    if not app_url:
        st.error("APP_URL is missing from Streamlit Secrets.")
        return False

    token = create_token(user["user_id"], "reset")
    link = app_url + "/?" + urlencode({"action": "reset", "token": token})
    body = f"""Hello {user['username']},

We received a request to reset your WaterBuddy password.

Open this one-time link within 30 minutes:

{link}

If you did not request this reset, ignore this email.

WaterBuddy Team
"""
    return send_email(user["email"], "Reset your WaterBuddy password", body)


def reset_password(raw_token, new_password):
    if not 10 <= len(new_password) <= 128:
        return False, "Password must be between 10 and 128 characters."

    token = get_valid_token(raw_token, "reset")
    if not token:
        return False, "Reset link is invalid, expired or already used."

    password_hash, salt = hash_password(new_password)
    now = int(time.time())

    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute("""
            SELECT token_id FROM account_tokens
            WHERE token_id = ? AND user_id = ? AND purpose = 'reset'
              AND used_at IS NULL AND expires_at > ?
        """, (token["token_id"], token["user_id"], now)).fetchone()
        if not current:
            return False, "Reset link is invalid, expired or already used."

        conn.execute("""
            UPDATE users SET password_hash = ?, password_salt = ?
            WHERE user_id = ?
        """, (password_hash, salt, token["user_id"]))
        conn.execute("""
            UPDATE account_tokens SET used_at = ? WHERE token_id = ?
        """, (now, token["token_id"]))

    return True, "Password updated successfully. Please log in again."


# ------------------- PROFILE / HYDRATION DATA ----------------

def load_user_data(user_id):
    with get_db() as conn:
        profile_row = conn.execute("""
            SELECT profile_json FROM user_profiles WHERE user_id = ?
        """, (user_id,)).fetchone()
        rows = conn.execute("""
            SELECT log_id, amount, log_time, log_date
            FROM hydration_logs WHERE user_id = ? ORDER BY log_id
        """, (user_id,)).fetchall()

    profile = json.loads(profile_row["profile_json"]) if profile_row else {}
    logs = [
        {
            "id": row["log_id"],
            "amount": row["amount"],
            "time": row["log_time"],
            "date": row["log_date"],
        }
        for row in rows
    ]
    return profile, logs


def save_profile(user_id, profile):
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
        conn.execute("""
            DELETE FROM hydration_logs WHERE user_id = ? AND log_id = ?
        """, (user_id, log_id))


# ------------------------------ LOGOUT -----------------------

def logout():
    clear_keys = {
        "loaded_user_id", "loaded_guest_session", "page", "step",
        "profile", "water_logs", "goal_animation_done",
        "dial_weight", "dial_height", "pending_verification_email",
    }
    for key in list(st.session_state.keys()):
        if key.startswith("wb_") or key in clear_keys:
            st.session_state.pop(key, None)
    st.rerun()


# -------------------------- AUTH UI ---------------------------

def auth_gate():
    init_database()

    if st.session_state.get("wb_user"):
        return True
    if st.session_state.get("wb_guest"):
        return True

    st.markdown("""
        <style>
        .auth-brand {text-align:center;font-size:2.6rem;font-weight:800;color:#f0fbff;}
        .auth-brand span {color:#20c9df;}
        .auth-tagline {text-align:center;color:#a9c5d6;margin-bottom:25px;}
        </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="auth-brand">💧 Water<span>Buddy</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="auth-tagline">Every drop has a purpose. Every sip makes a difference.</div>',
        unsafe_allow_html=True,
    )

    action = st.query_params.get("action")
    token = st.query_params.get("token")

    if action == "verify" and token:
        success, message = verify_email(token)
        st.query_params.clear()
        (st.success if success else st.error)(message)

    elif action == "reset" and token:
        st.subheader("Create a new password")
        with st.form("wb_reset_form"):
            new_password = st.text_input("New password", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("RESET PASSWORD", use_container_width=True)

        if submitted:
            if new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = reset_password(token, new_password)
                if success:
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
            success, message = login(email, password)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

        pending_email = st.session_state.get("pending_verification_email")
        if pending_email:
            st.warning("Your email is not verified. Please verify it before accessing WaterBuddy.")
            st.caption(f"Verification required for: {pending_email}")
            if st.button("RESEND VERIFICATION EMAIL", use_container_width=True):
                if resend_verification(pending_email):
                    st.success("Verification email sent! Check your inbox and spam folder.")
                else:
                    st.error("Unable to resend verification email. Check Brevo API settings and sender verification.")

        with st.expander("Forgot your password? Click here"):
            with st.form("wb_forgot_form"):
                reset_email = st.text_input("Registered email address")
                reset_submitted = st.form_submit_button("SEND RESET LINK", use_container_width=True)

            if reset_submitted:
                if not reset_email.strip():
                    st.error("Please enter your email address.")
                elif send_password_reset(reset_email):
                    st.success("If a verified account exists, a password reset email has been sent.")
                else:
                    st.error("Could not send the reset email. Please try again.")

    with signup_tab:
        with st.form("wb_signup_form"):
            username = st.text_input("Full name")
            signup_email = st.text_input("Email address")
            signup_password = st.text_input("Create password", type="password")
            confirm_password = st.text_input("Confirm password", type="password")
            st.caption("Use at least 10 characters.")
            signup_submitted = st.form_submit_button("CREATE MY ACCOUNT", use_container_width=True)

        if signup_submitted:
            if signup_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = signup(username, signup_email, signup_password)
                (st.success if success else st.error)(message)

    st.divider()
    st.markdown(
        "<p style='text-align:center;color:#a9c5d6'>"
        "Want to explore before creating an account?</p>",
        unsafe_allow_html=True,
    )

    if st.button("CONTINUE AS GUEST", use_container_width=True):
        st.session_state["wb_guest"] = True
        st.session_state["wb_user"] = None
        st.rerun()

    st.caption("Guest data is temporary and is not saved to a registered account.")
    return False
