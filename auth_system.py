
import hashlib
import re
import secrets
import smtplib
import sqlite3
import time
import json

from pathlib import Path
from email.message import EmailMessage
from urllib.parse import urlencode

import streamlit as st


# ============================================================
# WATERBUDDY AUTHENTICATION SYSTEM
# Python + SQLite + Brevo
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "waterbuddy.db"

PBKDF2_ITERATIONS = 310000
TOKEN_EXPIRY = 30 * 60


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_db():

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def init_database():

    with get_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (

                user_id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL,

                email TEXT NOT NULL UNIQUE COLLATE NOCASE,

                password_hash TEXT NOT NULL,

                password_salt TEXT NOT NULL,

                email_verified INTEGER DEFAULT 0,

                created_at INTEGER NOT NULL

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS account_tokens (

                token_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                token_hash TEXT NOT NULL UNIQUE,

                purpose TEXT NOT NULL,

                expires_at INTEGER NOT NULL,

                used_at INTEGER,

                created_at INTEGER NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (

                user_id INTEGER PRIMARY KEY,

                profile_json TEXT NOT NULL,

                updated_at INTEGER NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS hydration_logs (

                log_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                amount INTEGER NOT NULL,

                log_time TEXT NOT NULL,

                log_date TEXT NOT NULL,

                FOREIGN KEY(user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE

            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_hydration_user_date
            ON hydration_logs(user_id, log_date)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_account_tokens
            ON account_tokens(user_id, purpose, used_at)
        """)


# ============================================================
# PASSWORD SECURITY
# ============================================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_bytes(32)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS
    )

    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):

    salt = bytes.fromhex(stored_salt)

    calculated_hash, _ = hash_password(
        password,
        salt
    )

    return secrets.compare_digest(
        calculated_hash,
        stored_hash
    )


# ============================================================
# STREAMLIT SECRETS
# ============================================================

def get_secret(key, default=None):

    try:
        return st.secrets[key]
    except Exception:
        return default


def get_app_url():

    url = get_secret("APP_URL", "")

    return str(url).rstrip("/")


# ============================================================
# BREVO EMAIL SYSTEM
# ============================================================

def send_email(to_email, subject, body):

    smtp_server = get_secret("BREVO_SMTP_SERVER")
    smtp_port = get_secret("BREVO_SMTP_PORT")
    smtp_login = get_secret("BREVO_SMTP_LOGIN")
    smtp_key = get_secret("BREVO_SMTP_KEY")

    sender_email = get_secret("BREVO_SENDER_EMAIL")

    sender_name = get_secret(
        "BREVO_SENDER_NAME",
        "WaterBuddy"
    )

    required = [
        smtp_server,
        smtp_port,
        smtp_login,
        smtp_key,
        sender_email
    ]

    if any(value in (None, "") for value in required):

        st.error(
            "Email settings are incomplete. "
            "Please check Streamlit Secrets."
        )

        return False

    message = EmailMessage()

    message["Subject"] = subject

    message["From"] = (
        f"{sender_name} <{sender_email}>"
    )

    message["To"] = to_email

    message.set_content(body)

    try:

        with smtplib.SMTP(
            smtp_server,
            int(smtp_port),
            timeout=20
        ) as server:

            server.ehlo()
            server.starttls()
            server.ehlo()

            server.login(
                smtp_login,
                smtp_key
            )

            server.send_message(message)

        return True

    except Exception:

        st.error(
            "Unable to send email. "
            "Please check your Brevo SMTP settings."
        )

        return False


# ============================================================
# TOKEN MANAGEMENT
# ============================================================

def create_token(user_id, purpose):

    raw_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = int(time.time())

    with get_db() as conn:

        # Invalidate older unused tokens.

        conn.execute("""
            UPDATE account_tokens

            SET used_at = ?

            WHERE user_id = ?

            AND purpose = ?

            AND used_at IS NULL
        """, (
            now,
            user_id,
            purpose
        ))

        conn.execute("""
            INSERT INTO account_tokens (

                user_id,
                token_hash,
                purpose,
                expires_at,
                created_at

            )

            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            token_hash,
            purpose,
            now + TOKEN_EXPIRY,
            now
        ))

    return raw_token


def get_valid_token(raw_token, purpose):

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = int(time.time())

    with get_db() as conn:

        token = conn.execute("""
            SELECT *

            FROM account_tokens

            WHERE token_hash = ?

            AND purpose = ?

            AND used_at IS NULL

            AND expires_at > ?
        """, (
            token_hash,
            purpose,
            now
        )).fetchone()

    return token


# ============================================================
# EMAIL VERIFICATION
# ============================================================

def send_verification_email(user_id, username, email):

    token = create_token(
        user_id,
        "verify"
    )

    link = get_app_url() + "/?" + urlencode({

        "action": "verify",

        "token": token

    })

    body = f"""
Hello {username},

Welcome to WaterBuddy!

Please verify your email address using the link below:

{link}

This verification link expires in 30 minutes.

If you did not create this account,
you can ignore this email.

WaterBuddy Team
"""

    return send_email(
        email,
        "Verify your WaterBuddy account",
        body
    )


def verify_email(raw_token):

    token = get_valid_token(
        raw_token,
        "verify"
    )

    if not token:

        return (
            False,
            "Verification link is invalid, expired or already used."
        )

    now = int(time.time())

    with get_db() as conn:

        conn.execute("BEGIN IMMEDIATE")

        current = conn.execute("""
            SELECT token_id

            FROM account_tokens

            WHERE token_id = ?

            AND used_at IS NULL

            AND expires_at > ?
        """, (
            token["token_id"],
            now
        )).fetchone()

        if not current:

            return (
                False,
                "Verification link is invalid or expired."
            )

        conn.execute("""
            UPDATE users

            SET email_verified = 1

            WHERE user_id = ?
        """, (
            token["user_id"],
        ))

        conn.execute("""
            UPDATE account_tokens

            SET used_at = ?

            WHERE token_id = ?
        """, (
            now,
            token["token_id"]
        ))

    return (
        True,
        "Email verified successfully! You can now log in."
    )


# ============================================================
# RESEND VERIFICATION EMAIL
# ============================================================

def resend_verification(email):

    email = email.strip().lower()

    with get_db() as conn:

        user = conn.execute("""
            SELECT user_id, username, email

            FROM users

            WHERE email = ?

            AND email_verified = 0
        """, (
            email,
        )).fetchone()

    if not user:
        return False

    return send_verification_email(
        user["user_id"],
        user["username"],
        user["email"]
    )


# ============================================================
# SIGNUP
# ============================================================

def signup(username, email, password):

    username = username.strip()
    email = email.strip().lower()

    if len(username) < 2:

        return False, "Please enter your full name."

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        return False, "Please enter a valid email address."

    if len(password) < 10:

        return False, "Password must contain at least 10 characters."

    if len(password) > 128:

        return False, "Password is too long."

    password_hash, salt = hash_password(password)

    try:

        with get_db() as conn:

            cursor = conn.execute("""
                INSERT INTO users (

                    username,
                    email,
                    password_hash,
                    password_salt,
                    email_verified,
                    created_at

                )

                VALUES (?, ?, ?, ?, 0, ?)
            """, (
                username,
                email,
                password_hash,
                salt,
                int(time.time())
            ))

            user_id = cursor.lastrowid

    except sqlite3.IntegrityError:

        return (
            False,
            "An account with this email already exists."
        )

    email_sent = send_verification_email(
        user_id,
        username,
        email
    )

    if email_sent:

        return (
            True,
            "Account created! Check your email for verification."
        )

    return (
        False,
        "Account created, but verification email could not be sent. You can resend it from the login page."
    )


# ============================================================
# LOGIN
# ============================================================

def login(email, password):

    email = email.strip().lower()

    with get_db() as conn:

        user = conn.execute("""
            SELECT *

            FROM users

            WHERE email = ?
        """, (
            email,
        )).fetchone()

    if not user:

        return False, "Invalid email or password."

    if not verify_password(
        password,
        user["password_hash"],
        user["password_salt"]
    ):

        return False, "Invalid email or password."

    if not user["email_verified"]:

        st.session_state["pending_verification_email"] = email

        return (
            False,
            "Please verify your email before logging in."
        )

    st.session_state["wb_user"] = {

        "user_id": user["user_id"],

        "username": user["username"],

        "email": user["email"]

    }

    st.session_state["wb_guest"] = False

    st.session_state.pop(
        "pending_verification_email",
        None
    )

    return True, "Login successful!"


# ============================================================
# FORGOT PASSWORD
# ============================================================

def send_password_reset(email):

    email = email.strip().lower()

    with get_db() as conn:

        user = conn.execute("""
            SELECT user_id, username, email

            FROM users

            WHERE email = ?

            AND email_verified = 1
        """, (
            email,
        )).fetchone()

    # Do not reveal whether an account exists.

    if not user:
        return True

    token = create_token(
        user["user_id"],
        "reset"
    )

    link = get_app_url() + "/?" + urlencode({

        "action": "reset",

        "token": token

    })

    body = f"""
Hello {user['username']},

We received a request to reset your WaterBuddy password.

Use the secure link below:

{link}

This link expires in 30 minutes and can only be used once.

If you did not request this reset,
you can ignore this email.

WaterBuddy Team
"""

    return send_email(
        email,
        "Reset your WaterBuddy password",
        body
    )


def reset_password(raw_token, new_password):

    if len(new_password) < 10:

        return (
            False,
            "Password must contain at least 10 characters."
        )

    if len(new_password) > 128:

        return False, "Password is too long."

    token = get_valid_token(
        raw_token,
        "reset"
    )

    if not token:

        return (
            False,
            "Reset link is invalid, expired or already used."
        )

    password_hash, salt = hash_password(
        new_password
    )

    now = int(time.time())

    with get_db() as conn:

        conn.execute("BEGIN IMMEDIATE")

        current = conn.execute("""
            SELECT token_id

            FROM account_tokens

            WHERE token_id = ?

            AND used_at IS NULL

            AND expires_at > ?
        """, (
            token["token_id"],
            now
        )).fetchone()

        if not current:

            return (
                False,
                "Reset link is invalid or expired."
            )

        conn.execute("""
            UPDATE users

            SET password_hash = ?,

                password_salt = ?

            WHERE user_id = ?
        """, (
            password_hash,
            salt,
            token["user_id"]
        ))

        conn.execute("""
            UPDATE account_tokens

            SET used_at = ?

            WHERE user_id = ?

            AND purpose = 'reset'

            AND used_at IS NULL
        """, (
            now,
            token["user_id"]
        ))

    return (
        True,
        "Password updated successfully. Please log in again."
    )


# ============================================================
# USER PROFILE STORAGE
# ============================================================

def load_user_data(user_id):

    with get_db() as conn:

        profile_row = conn.execute("""
            SELECT profile_json

            FROM user_profiles

            WHERE user_id = ?
        """, (
            user_id,
        )).fetchone()

        rows = conn.execute("""
            SELECT log_id, amount, log_time, log_date

            FROM hydration_logs

            WHERE user_id = ?

            ORDER BY log_id
        """, (
            user_id,
        )).fetchall()

    profile = {}

    if profile_row:

        profile = json.loads(
            profile_row["profile_json"]
        )

    logs = [

        {
            "id": row["log_id"],

            "amount": row["amount"],

            "time": row["log_time"],

            "date": row["log_date"]
        }

        for row in rows

    ]

    return profile, logs


def save_profile(user_id, profile):

    with get_db() as conn:

        conn.execute("""
            INSERT INTO user_profiles (

                user_id,
                profile_json,
                updated_at

            )

            VALUES (?, ?, ?)

            ON CONFLICT(user_id)

            DO UPDATE SET

                profile_json = excluded.profile_json,

                updated_at = excluded.updated_at
        """, (
            user_id,
            json.dumps(profile),
            int(time.time())
        ))


# ============================================================
# WATER TRACKING DATABASE
# ============================================================

def add_water_log_db(
    user_id,
    amount,
    log_time,
    log_date
):

    with get_db() as conn:

        cursor = conn.execute("""
            INSERT INTO hydration_logs (

                user_id,
                amount,
                log_time,
                log_date

            )

            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            amount,
            log_time,
            log_date
        ))

        return {

            "id": cursor.lastrowid,

            "amount": amount,

            "time": log_time,

            "date": log_date

        }


def delete_water_log_db(user_id, log_id):

    with get_db() as conn:

        conn.execute("""
            DELETE FROM hydration_logs

            WHERE user_id = ?

            AND log_id = ?
        """, (
            user_id,
            log_id
        ))


# ============================================================
# LOGOUT
# ============================================================

def logout():

    for key in list(st.session_state.keys()):

        if (
            key.startswith("wb_")
            or key in [
                "loaded_user_id",
                "loaded_guest_session",
                "page",
                "step",
                "profile",
                "water_logs",
                "goal_animation_done",
                "dial_weight",
                "dial_height",
                "pending_verification_email"
            ]
        ):

            st.session_state.pop(key, None)

    st.rerun()


# ============================================================
# AUTHENTICATION UI
# ============================================================

def auth_gate():

    init_database()

    # Existing logged-in account.

    if st.session_state.get("wb_user"):

        return True

    # Guest account.

    if st.session_state.get("wb_guest"):

        return True

    st.markdown("""
        <style>

        .auth-brand {

            text-align: center;

            font-size: 2.6rem;

            font-weight: 800;

            color: #f0fbff;

        }

        .auth-brand span {

            color: #20c9df;

        }

        .auth-tagline {

            text-align: center;

            color: #a9c5d6;

            margin-bottom: 25px;

        }

        </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="auth-brand">💧 Water<span>Buddy</span></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="auth-tagline">Every drop has a purpose. Every sip makes a difference.</div>',
        unsafe_allow_html=True
    )

    # --------------------------------------------------------
    # EMAIL VERIFICATION LINK
    # --------------------------------------------------------

    action = st.query_params.get("action")

    token = st.query_params.get("token")

    if action == "verify" and token:

        success, message = verify_email(token)

        st.query_params.clear()

        if success:

            st.success(message)

        else:

            st.error(message)

    # --------------------------------------------------------
    # PASSWORD RESET LINK
    # --------------------------------------------------------

    elif action == "reset" and token:

        st.subheader("Create a new password")

        with st.form("wb_reset_form"):

            new_password = st.text_input(
                "New password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm new password",
                type="password"
            )

            submitted = st.form_submit_button(
                "RESET PASSWORD",
                use_container_width=True
            )

        if submitted:

            if new_password != confirm_password:

                st.error("Passwords do not match.")

            else:

                success, message = reset_password(
                    token,
                    new_password
                )

                if success:

                    st.query_params.clear()

                    st.success(message)

                else:

                    st.error(message)

        return False

    # --------------------------------------------------------
    # LOGIN AND SIGNUP TABS
    # --------------------------------------------------------

    login_tab, signup_tab = st.tabs([
        "LOGIN",
        "CREATE ACCOUNT"
    ])

    # --------------------------------------------------------
    # LOGIN
    # --------------------------------------------------------

    with login_tab:

        with st.form("wb_login_form"):

            email = st.text_input(
                "Email address"
            )

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "LOGIN",
                use_container_width=True
            )

        if submitted:

            success, message = login(
                email,
                password
            )

            if success:

                st.success(message)

                st.rerun()

            else:

                st.error(message)

        # Resend verification if login credentials are correct
        # but the email has not yet been verified.

        pending_email = st.session_state.get(
            "pending_verification_email"
        )

        if pending_email:

            st.warning(
                "Your email is not verified. "
                "Please verify it before accessing WaterBuddy."
            )

            st.caption(
                f"Verification required for: {pending_email}"
            )

            if st.button(
                "RESEND VERIFICATION EMAIL",
                use_container_width=True
            ):

                if resend_verification(pending_email):

                    st.success(
                        "Verification email sent! "
                        "Please check your inbox and spam folder."
                    )

                else:

                    st.error(
                        "Unable to resend verification email."
                    )

        # Forgot password.

        with st.expander(
            "Forgot your password? Click here"
        ):

            with st.form("wb_forgot_form"):

                reset_email = st.text_input(
                    "Registered email address"
                )

                reset_submitted = st.form_submit_button(
                    "SEND RESET LINK",
                    use_container_width=True
                )

            if reset_submitted:

                if not reset_email.strip():

                    st.error("Please enter your email.")

                else:

                    sent = send_password_reset(
                        reset_email
                    )

                    if sent:

                        st.success(
                            "If a verified account exists, "
                            "a password reset email has been sent."
                        )

                    else:

                        st.error(
                            "Could not send the reset email. "
                            "Please try again."
                        )

    # --------------------------------------------------------
    # SIGNUP
    # --------------------------------------------------------

    with signup_tab:

        with st.form("wb_signup_form"):

            username = st.text_input(
                "Full name"
            )

            signup_email = st.text_input(
                "Email address"
            )

            signup_password = st.text_input(
                "Create password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

            st.caption(
                "Use at least 10 characters."
            )

            signup_submitted = st.form_submit_button(
                "CREATE MY ACCOUNT",
                use_container_width=True
            )

        if signup_submitted:

            if signup_password != confirm_password:

                st.error("Passwords do not match.")

            else:

                success, message = signup(
                    username,
                    signup_email,
                    signup_password
                )

                if success:

                    st.success(message)

                else:

                    st.error(message)

    # --------------------------------------------------------
    # GUEST ACCOUNT
    # --------------------------------------------------------

    st.divider()

    st.markdown(
        "<p style='text-align:center;color:#a9c5d6'>"
        "Want to explore before creating an account?"
        "</p>",
        unsafe_allow_html=True
    )

    if st.button(
        "CONTINUE AS GUEST",
        use_container_width=True
    ):

        st.session_state["wb_guest"] = True

        st.session_state["wb_user"] = None

        st.rerun()

    st.caption(
        "Guest data is temporary and will not be saved to an account."
    )

    return False
