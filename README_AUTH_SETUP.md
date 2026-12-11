# WaterBuddy — Authentication Update

## Included
- Python + SQLite account system (no Supabase or Firebase)
- Email/password signup and login
- Brevo SMTP email verification
- Forgot-password and one-time password reset links
- PBKDF2-HMAC-SHA256 password hashing with random per-user salts
- Per-user profile and hydration history storage
- Logout

## Files
- `app.py` — existing WaterBuddy app, integrated with authentication
- `auth_system.py` — authentication, Brevo email and SQLite persistence
- `requirements.txt` — Python dependencies
- `.gitignore` — excludes private secrets and local database
- `.streamlit/secrets.toml.example` — configuration template

## Brevo setup
1. Create/activate a Brevo account and configure SMTP.
2. Verify the sender email address in Brevo.
3. In Streamlit Cloud, open your app's Settings → Secrets.
4. Add the values from `.streamlit/secrets.toml.example`, replacing placeholders.
5. Set `APP_URL` to the exact deployed Streamlit app URL.

Do not commit real SMTP credentials or `secrets.toml` to GitHub.

## Local setup
```bash
pip install -r requirements.txt
streamlit run app.py
```

For local testing, create `.streamlit/secrets.toml` using the example file and your real Brevo credentials.

## Database
The app creates `database/waterbuddy.db` automatically. It contains `users`, `account_tokens`, `user_profiles`, and `hydration_logs`.

**Deployment warning:** Streamlit Community Cloud's local filesystem is not guaranteed to persist across redeployments/restarts. SQLite is suitable for local development and a single persistent server disk, but before relying on cloud accounts, configure durable persistent storage and backups. Do not assume the database file is safely retained by a standard Streamlit Cloud deployment.

## Email links
Verification and password-reset links point to the deployed app URL and are valid for 30 minutes. Password reset tokens are stored hashed, expire, and can be used once.
