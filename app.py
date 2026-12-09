import streamlit as st
from pathlib import Path
from datetime import datetime, date, time, timedelta
import pandas as pd

# ============================================================
# WATERBUDDY — MULTI-DEVICE EDITION
# ============================================================

BASE = Path(__file__).parent

st.set_page_config(
    page_title="WaterBuddy | Your Hydration Journey",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(135deg,#f7fcff 0%,#e8f5ff 52%,#e4f7fc 100%);
    color: #183d68;
}
.block-container {max-width:1180px;padding-top:24px;padding-bottom:48px}
html,body,[class*="css"] {font-family:'DM Sans',sans-serif}
h1,h2,h3 {font-family:'Manrope',sans-serif;color:#164579!important;letter-spacing:-.025em}
p,label,.stMarkdown {color:#526f91}

div.stButton>button,div.stFormSubmitButton>button {
    background:linear-gradient(90deg,#08b9d0,#367fe9);
    color:white;border:0;border-radius:13px;
    min-height:44px;font-weight:800;transition:.2s
}
div.stButton>button:hover,div.stFormSubmitButton>button:hover {
    color:white;border:0;transform:translateY(-2px)
}
div[data-baseweb="input"] input,
div[data-baseweb="select"]>div,
div[data-baseweb="textarea"] textarea {
    background:#fff!important;color:#183d68!important;
    border:1px solid #c8e4ff!important;border-radius:12px!important
}
div[data-testid="stMetric"] {
    background:rgba(255,255,255,.88);
    border:1px solid #cce5ff;border-radius:18px;
    padding:16px;box-shadow:0 5px 20px #b9dff322
}
div[data-testid="stMetricLabel"]{color:#6482a1}
div[data-testid="stMetricValue"]{color:#164579}

.fact-card,.wb-card,.dial-wrap {
    background:rgba(255,255,255,.9);
    border:1px solid #cce5ff;border-radius:20px;
    padding:20px 22px;margin:12px 0 18px;
    box-shadow:0 5px 20px #b9dff322
}
.fact-heading,.eyebrow {
    color:#0799b7;font-weight:800;
    font-size:12px;letter-spacing:1.5px
}
.fact-title {color:#174b7d;font-size:19px;font-weight:800;margin-top:7px}
.fact-body,.muted {color:#536f8e;line-height:1.55}
.dial-label {color:#527393;font-size:13px;letter-spacing:2px;font-weight:800}
.dial-number {color:#a8bfd7;font-size:20px;line-height:1.8}
.dial-selected {color:#087fb9;font-size:36px;font-weight:800;line-height:1.5}
.dial-unit {font-size:14px;color:#6c8cae;font-weight:600}
.brand {font-family:'Manrope',sans-serif;font-size:2.1rem;font-weight:800;color:#164579}
.brand span {color:#08aeca}
div[data-testid="stProgressBar"]>div>div {
    background:linear-gradient(90deg,#08b9d0,#367fe9)
}
hr {border-color:#cce5ff}
footer {visibility:hidden}
</style>
""", unsafe_allow_html=True)


# ============================================================
# SUPABASE CLOUD CONNECTION
# ============================================================

def get_supabase():
    try:
        from supabase import create_client
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_ANON_KEY"]
        return create_client(url, key)
    except Exception:
        return None


supabase = get_supabase()


def cloud_profile(user_id):
    result = (
        supabase.table("profiles")
        .select("data")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    return (result.data[0]["data"] if result.data else {}) or {}


def save_profile(data):
    user_id = st.session_state.user_id
    payload = {
        "user_id": user_id,
        "data": data,
        "updated_at": datetime.utcnow().isoformat()
    }
    supabase.table("profiles").upsert(
        payload, on_conflict="user_id"
    ).execute()


def add_water(amount):
    supabase.table("water_logs").insert({
        "user_id": st.session_state.user_id,
        "amount_ml": int(amount),
        "logged_at": datetime.now().astimezone().isoformat(),
        "log_date": date.today().isoformat()
    }).execute()


def get_logs(day=None):
    query = (
        supabase.table("water_logs")
        .select("*")
        .eq("user_id", st.session_state.user_id)
    )

    if day:
        query = query.eq("log_date", day.isoformat())

    result = query.order("logged_at", desc=True).execute()
    return result.data or []


def remove_log(log_id):
    (
        supabase.table("water_logs")
        .delete()
        .eq("id", int(log_id))
        .eq("user_id", st.session_state.user_id)
        .execute()
    )


def set_goal_for_today(goal):
    profile_data = st.session_state.profile
    profile_data["goal"] = int(goal)
    save_profile(profile_data)
    st.session_state.profile = profile_data


def goal_for_today(default_goal):
    return int(st.session_state.profile.get("goal", default_goal))


# ============================================================
# LOGIN / SIGN UP
# ============================================================

for key, default in {
    "user_id": None,
    "auth_email": "",
    "sb_access_token": None,
    "sb_refresh_token": None,
    "page": "onboarding",
    "onboard_step": 0,
    "profile": {}
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# Restore the login session after Streamlit reruns.
if (
    supabase is not None
    and st.session_state.user_id
    and st.session_state.sb_access_token
    and st.session_state.sb_refresh_token
):
    try:
        supabase.auth.set_session(
            st.session_state.sb_access_token,
            st.session_state.sb_refresh_token
        )
    except Exception:
        st.session_state.user_id = None
        st.session_state.sb_access_token = None
        st.session_state.sb_refresh_token = None


def store_auth_session(response, email):
    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session and user:
        st.session_state.user_id = user.id
        st.session_state.auth_email = email
        st.session_state.sb_access_token = session.access_token
        st.session_state.sb_refresh_token = session.refresh_token
        st.session_state.profile = cloud_profile(user.id)
        st.session_state.page = (
            "dashboard" if st.session_state.profile else "onboarding"
        )
        st.session_state.onboard_step = 0


def auth_screen():
    st.markdown("""
    <div style='text-align:center'>
        <div class='brand'>💧 Water<span>Buddy</span></div>
        <div class='muted'>Your hydration journey, synced across your devices.</div>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1.2, 1])

    with left:
        st.markdown("## Welcome to your WaterBuddy")
        st.markdown(
            "Create an account or log in to continue. "
            "Your profile and water history will be stored in the cloud."
        )

        st.markdown("""
        <div class='wb-card'>
            <div class='eyebrow'>YOUR DATA, YOUR ACCOUNT</div>
            <b>One account · Multiple devices</b>
            <div class='muted'>
                Sign in with the same email and password on your
                phone, laptop, or another computer.
            </div>
        </div>
        """, unsafe_allow_html=True)

        mascot_path = BASE / "1.png"
        if mascot_path.exists():
            st.image(str(mascot_path), width=220)
        else:
            st.markdown("### 💧 Droppy is ready to help!")

    with right:
        mode = st.segmented_control(
            "Account",
            ["Log in", "Create account"],
            default="Log in",
            key="auth_mode"
        )

        with st.form("auth_form"):
            email = st.text_input(
                "Email address",
                placeholder="you@example.com"
            ).strip().lower()

            password = st.text_input(
                "Password",
                type="password",
                placeholder="At least 6 characters"
            )

            submitted = st.form_submit_button(
                "Continue",
                use_container_width=True
            )

        if submitted:
            if not email or not password:
                st.error("Enter both your email and password.")

            elif mode == "Create account" and len(password) < 6:
                st.error("Use a password with at least 6 characters.")

            else:
                try:
                    if mode == "Create account":
                        response = supabase.auth.sign_up({
                            "email": email,
                            "password": password
                        })

                        user = getattr(response, "user", None)

                        if user is None:
                            st.success(
                                "Account request submitted. Check your email "
                                "if confirmation is enabled, then log in."
                            )

                        elif getattr(response, "session", None) is None:
                            st.success(
                                "Account created. Confirm your email, then log in."
                            )

                        else:
                            store_auth_session(response, email)
                            st.rerun()

                    else:
                        response = supabase.auth.sign_in_with_password({
                            "email": email,
                            "password": password
                        })

                        store_auth_session(response, email)
                        st.rerun()

                except Exception as e:
                    st.error(f"Could not complete account action: {e}")


# ============================================================
# CONNECTION CHECK
# ============================================================

if supabase is None:
    st.markdown(
        "<div class='brand'>💧 Water<span>Buddy</span></div>",
        unsafe_allow_html=True
    )
    st.error("Cloud login is not configured yet.")
    st.markdown(
        "Add SUPABASE_URL and SUPABASE_ANON_KEY in Streamlit secrets, "
        "then run the setup SQL included in this project."
    )
    st.stop()


if not st.session_state.user_id:
    auth_screen()
    st.stop()


profile = st.session_state.profile

if profile and st.session_state.page == "onboarding":
    st.session_state.page = "dashboard"


# ============================================================
# HELPERS
# ============================================================

def mascot(image_name, message=None, mood_emoji="💧"):
    path = BASE / image_name if image_name else None

    left, right = st.columns([1, 3.2], vertical_alignment="center")

    with left:
        if path and path.exists():
            st.image(str(path), use_container_width=True)
        else:
            st.markdown(
                "<div style='font-size:5rem;text-align:center'>💧</div>",
                unsafe_allow_html=True
            )

    with right:
        if message:
            st.markdown(f"""
            <div class="wb-card">
                <div class="eyebrow">DROPPY SAYS</div>
                <div style="font-size:1.25rem;font-weight:800;color:#174b7d">
                    {mood_emoji} {message}
                </div>
            </div>
            """, unsafe_allow_html=True)


def show_fact(title, body):
    st.markdown(f"""
    <div class="fact-card">
        <div class="fact-heading">✨ A LITTLE HYDRATION NOTE</div>
        <div class="fact-title">{title}</div>
        <div class="fact-body">{body}</div>
    </div>
    """, unsafe_allow_html=True)


def header(subtitle="Every drop has a purpose. Every sip makes a difference."):
    st.markdown(f"""
    <div style='text-align:center'>
        <div class='brand'>💧 Water<span>Buddy</span></div>
        <div class='muted'>{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)
    st.write("")


def dial_selector(label, key, options, default_index=0, unit=""):
    state_key = "dial_" + key

    if state_key not in st.session_state:
        st.session_state[state_key] = default_index

    idx = max(0, min(int(st.session_state[state_key]), len(options) - 1))

    selected = options[idx]
    above = options[idx - 1] if idx > 0 else ""
    below = options[idx + 1] if idx < len(options) - 1 else ""

    st.markdown(f"""
    <div class="dial-wrap" style="text-align:center">
        <div class="dial-label">{label}</div>
        <div class="dial-number">{above}</div>
        <div class="dial-selected">
            {selected} <span class="dial-unit">{unit}</span>
        </div>
        <div class="dial-number">{below}</div>
    </div>
    """, unsafe_allow_html=True)

    a, b, c = st.columns([1, 1, 1])

    with a:
        prev = st.button(
            "↑", key=key + "_prev",
            disabled=idx == 0,
            use_container_width=True
        )

    with b:
        st.caption("SELECT YOUR VALUE")

    with c:
        nxt = st.button(
            "↓", key=key + "_next",
            disabled=idx == len(options) - 1,
            use_container_width=True
        )

    if prev:
        st.session_state[state_key] = idx - 1
        st.rerun()

    if nxt:
        st.session_state[state_key] = idx + 1
        st.rerun()

    return selected


def get_today_total():
    return sum(x["amount_ml"] for x in get_logs(date.today()))


def streak_count():
    days = {
        date.fromisoformat(x["log_date"])
        for x in get_logs()
    }

    check = (
        date.today()
        if date.today() in days
        else date.today() - timedelta(days=1)
    )

    count = 0

    while check in days:
        count += 1
        check -= timedelta(days=1)

    return count


def current_mascot_state(total, goal):
    if total >= goal:
        return (
            "5.png",
            "You did it! Today's tracking goal is complete. Great work!",
            "🎉"
        )

    if total >= goal * .75:
        return (
            "5.png",
            "You're getting close. Keep your routine comfortable!",
            "🌟"
        )

    if total >= goal * .5:
        return (
            "6.png",
            "Halfway there! Every logged sip counts.",
            "👍"
        )

    if total > 0:
        return (
            "4.png",
            "Nice start! Keep building your hydration habit.",
            "😊"
        )

    return (
        "1.png",
        "Welcome back! Let's make today a fresh start.",
        "👋"
    )


def progress_bottle(pct):
    pct = max(0, min(100, int(pct)))

    st.markdown(f"""
    <div class="wb-card" style="display:flex;align-items:center;gap:24px">
        <div style="
            width:82px;height:155px;
            border:4px solid #54cfe1;
            border-radius:18px 18px 24px 24px;
            position:relative;overflow:hidden;
            background:#f7fcff;flex-shrink:0">

            <div style="
                position:absolute;bottom:0;left:0;
                width:100%;height:{pct}%;
                background:linear-gradient(0deg,#1689c9,#43dce7)">
            </div>

            <div style="
                position:absolute;top:-12px;left:22px;
                width:30px;height:15px;
                border:4px solid #54cfe1;
                border-radius:7px 7px 0 0;background:#fff">
            </div>

            <div style="
                position:absolute;top:44%;width:100%;
                text-align:center;color:#164579;font-weight:900">
                {pct}%
            </div>
        </div>

        <div>
            <div class="eyebrow">TODAY'S PROGRESS</div>
            <div style="font-size:2.5rem;font-weight:900;color:#164579">
                {pct}%
            </div>
            <div class="muted">
                Progress toward your personal tracking goal.
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def nav():
    pages = [
        ("dashboard", "Home"),
        ("add", "Add Water"),
        ("history", "History"),
        ("achievements", "Achievements"),
        ("settings", "Settings")
    ]

    cols = st.columns([1, 1, 1, 1, 1, 0.8])

    for col, (key, label) in zip(cols, pages):
        with col:
            if st.button(
                label,
                use_container_width=True,
                type="primary" if st.session_state.page == key else "secondary"
            ):
                st.session_state.page = key
                st.rerun()

    with cols[-1]:
        if st.button("Log out", use_container_width=True):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass

            for key in [
                "user_id", "auth_email", "profile", "page",
                "onboard_step", "sb_access_token", "sb_refresh_token"
            ]:
                st.session_state.pop(key, None)

            st.rerun()


# ============================================================
# SIX-STEP ONBOARDING
# ============================================================

header()

if st.session_state.page == "onboarding":

    step = st.session_state.onboard_step

    st.progress(
        (step + 1) / 6,
        text=f"Your profile · Step {step + 1} of 6"
    )

    # STEP 1 — AGE, GENDER, NAME
    if step == 0:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Let's get to know you")
            st.subheader("First, how old are you?")

            ages = [
                f"{m} month" if m == 1 else f"{m} months"
                for m in range(1, 13)
            ]

            ages += [
                "1.5 years", "2 years", "2.5 years",
                "3 years", "3.5 years", "4 years",
                "4.5 years", "5 years"
            ]

            ages += [f"{y} years" for y in range(6, 101)]

            age = dial_selector(
                "AGE", "age", ages, ages.index("17 years")
            )

            st.subheader("Select your gender")

            gender = dial_selector(
                "GENDER",
                "gender",
                ["Male", "Female", "Prefer not to say"],
                2
            )

            name = st.text_input(
                "What should we call you?",
                value=profile.get("name", "")
            )

            if st.button("Continue →", use_container_width=True):
                if not name.strip():
                    st.error("Please enter your name.")
                else:
                    profile.update(
                        name=name.strip(),
                        age=age,
                        gender=gender
                    )

                    st.session_state.profile = profile
                    st.session_state.onboard_step = 1
                    st.rerun()

        with side:
            mascot(
                "1.png",
                "Hi! I'm Droppy. Let's set up your WaterBuddy profile."
            )

        show_fact(
            "Every person is different",
            "Your profile helps personalise the app experience. "
            "It does not diagnose or calculate medical needs."
        )

    # STEP 2 — WEIGHT
    elif step == 1:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Your current weight")

            weight = dial_selector(
                "WEIGHT",
                "weight",
                list(range(20, 201)),
                30,
                "kg"
            )

            a, b = st.columns(2)

            with a:
                if st.button("← Back", use_container_width=True):
                    st.session_state.onboard_step = 0
                    st.rerun()

            with b:
                if st.button("Continue →", use_container_width=True):
                    profile["weight"] = weight
                    st.session_state.profile = profile
                    st.session_state.onboard_step = 2
                    st.rerun()

        with side:
            mascot("6.png", "Thanks! Let's add the next profile detail.")

        show_fact(
            "Your body needs water",
            "Water supports normal body functions. Individual needs vary."
        )

    # STEP 3 — HEIGHT
    elif step == 2:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Your current height")

            height = dial_selector(
                "HEIGHT",
                "height",
                list(range(100, 221)),
                60,
                "cm"
            )

            a, b = st.columns(2)

            with a:
                if st.button("← Back", use_container_width=True):
                    st.session_state.onboard_step = 1
                    st.rerun()

            with b:
                if st.button("Continue →", use_container_width=True):
                    profile["height"] = height
                    st.session_state.profile = profile
                    st.session_state.onboard_step = 3
                    st.rerun()

        with side:
            mascot("2.png", "You're doing great. Just a few more details.")

        show_fact(
            "Hydration supports your body",
            "Water helps regulate body temperature and supports normal circulation."
        )

    # STEP 4 — DAILY ROUTINE
    elif step == 3:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Your daily routine")

            wake = st.time_input(
                "What time do you usually wake up?",
                value=time(7, 0)
            )

            bedtime = st.time_input(
                "What time do you usually sleep?",
                value=time(22, 0)
            )

            activity = st.selectbox(
                "Your activity level",
                [
                    "Mostly sitting",
                    "Lightly active",
                    "Moderately active",
                    "Very active",
                    "Sports training"
                ]
            )

            routine = st.selectbox(
                "What does your day mostly involve?",
                [
                    "Studying or desk work",
                    "Sitting for long hours",
                    "Standing for long hours",
                    "Walking frequently",
                    "Physical work",
                    "Mixed routine"
                ]
            )

            a, b = st.columns(2)

            with a:
                if st.button("← Back", use_container_width=True):
                    st.session_state.onboard_step = 2
                    st.rerun()

            with b:
                if st.button("Continue →", use_container_width=True):
                    profile.update(
                        wake=str(wake),
                        bedtime=str(bedtime),
                        activity=activity,
                        routine=routine
                    )

                    st.session_state.profile = profile
                    st.session_state.onboard_step = 4
                    st.rerun()

        with side:
            mascot(
                "4.png",
                "Your routine helps you organise your own reminders."
            )

        show_fact(
            "Your daily rhythm matters",
            "Your routine and activity can influence your hydration habits."
        )

    # STEP 5 — HEALTH CONSIDERATIONS
    elif step == 4:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Health considerations")

            st.caption(
                "Optional. Avoid entering sensitive medical details "
                "into a school demonstration app."
            )

            health = st.selectbox(
                "Would you like to mention a health consideration?",
                [
                    "Prefer not to say",
                    "No known considerations",
                    "A condition that may affect hydration",
                    "I have been advised to restrict fluids",
                    "I am unsure"
                ]
            )

            st.info(
                "WaterBuddy is not a medical tool. If you have been "
                "advised to limit fluids, follow your healthcare "
                "professional's instructions."
            )

            a, b = st.columns(2)

            with a:
                if st.button("← Back", use_container_width=True):
                    st.session_state.onboard_step = 3
                    st.rerun()

            with b:
                if st.button("Continue →", use_container_width=True):
                    profile["health"] = health
                    st.session_state.profile = profile
                    st.session_state.onboard_step = 5
                    st.rerun()

        with side:
            mascot("3.png", "Your wellbeing comes first.")

        show_fact(
            "Listen to your body's needs",
            "Some health circumstances require individual hydration guidance."
        )

    # STEP 6 — HYDRATION HABITS
    elif step == 5:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Your hydration habits")

            habit = st.selectbox(
                "How often do you drink water?",
                [
                    "Very rarely",
                    "Only when thirsty",
                    "A few times a day",
                    "Regularly throughout the day"
                ]
            )

            reminders = st.checkbox(
                "Enable an in-app reminder schedule",
                value=True
            )

            interval = st.selectbox(
                "Reminder interval",
                [
                    "30 minutes",
                    "45 minutes",
                    "60 minutes",
                    "90 minutes"
                ]
            )

            st.markdown("#### Set your tracking goal")

            st.caption(
                "Choose a goal recommended by your parent/guardian "
                "or healthcare professional. WaterBuddy does not "
                "calculate medical fluid requirements."
            )

            goal = st.number_input(
                "Daily tracking goal (ml)",
                min_value=250,
                max_value=6000,
                value=2000,
                step=250
            )

            a, b = st.columns(2)

            with a:
                if st.button("← Back", use_container_width=True):
                    st.session_state.onboard_step = 4
                    st.rerun()

            with b:
                if st.button("Complete Profile →", use_container_width=True):
                    profile.update(
                        habit=habit,
                        reminders=reminders,
                        interval=interval,
                        goal=int(goal)
                    )

                    save_profile(profile)
                    st.session_state.profile = profile

                    set_goal_for_today(int(goal))

                    st.session_state.page = "complete"
                    st.rerun()

        with side:
            mascot(
                "5.png",
                "Almost there! Let's get your dashboard ready."
            )

        show_fact(
            "Small habits add up",
            "A simple log can help you notice your routine over time."
        )


# ============================================================
# PROFILE COMPLETE
# ============================================================

elif st.session_state.page == "complete":

    st.progress(1.0, text="Profile complete")

    left, right = st.columns([3, 1])

    with left:
        st.title(f"You're all set, {profile.get('name', '')}! 💧")
        st.success("Your WaterBuddy profile is ready.")

        st.markdown("### Your profile summary")

        for label, key in [
            ("Age", "age"),
            ("Gender", "gender"),
            ("Weight", "weight"),
            ("Height", "height"),
            ("Wake-up", "wake"),
            ("Bedtime", "bedtime"),
            ("Activity", "activity"),
            ("Daily routine", "routine"),
            ("Hydration habit", "habit")
        ]:
            if key in profile:
                suffix = (
                    " kg" if key == "weight"
                    else " cm" if key == "height"
                    else ""
                )
                st.write(f"**{label}:** {profile[key]}{suffix}")

        if st.button("Open my dashboard →", use_container_width=True):
            st.session_state.page = "dashboard"
            st.rerun()

    with right:
        mascot(
            "5.png",
            "Welcome to WaterBuddy! Let's begin your hydration journey.",
            "🎉"
        )


# ============================================================
# MAIN APP PAGES
# ============================================================

else:

    st.caption(
        f"Signed in as {st.session_state.auth_email} · Cloud sync enabled"
    )

    nav()

    goal = goal_for_today(profile.get("goal", 2000))
    total = get_today_total()
    pct = round(total / goal * 100) if goal else 0
    streak = streak_count()

    # DASHBOARD
    if st.session_state.page == "dashboard":

        st.title(f"Good morning, {profile.get('name', 'there')}!")

        img, msg, emoji = current_mascot_state(total, goal)
        mascot(img, msg, emoji)

        a, b, c = st.columns(3)

        a.metric("Water logged today", f"{total:,} ml")
        b.metric("Your tracking goal", f"{goal:,} ml")
        c.metric("Current streak", f"{streak} days")

        progress_bottle(pct)

        if total >= goal:
            st.success(
                "🎉 Daily tracking goal completed! "
                "Droppy is celebrating your consistency."
            )

        st.markdown("### Quick add")

        cols = st.columns(4)

        for col, amount in zip(cols, [150, 250, 350, 500]):
            with col:
                if st.button(
                    f"+ {amount} ml",
                    use_container_width=True
                ):
                    add_water(amount)
                    st.rerun()

        st.caption(
            "Only log water you actually drank. "
            "This is a habit tracker, not a medical recommendation."
        )

        st.markdown("### Today's entries")

        today = get_logs(date.today())

        if today:
            for row in today[:6]:
                when = datetime.fromisoformat(
                    row["logged_at"]
                ).strftime("%I:%M %p")

                st.markdown(f"""
                <div class='wb-card' style='padding:13px 18px'>
                    <b>💧 {row['amount_ml']} ml</b>
                    <span style='float:right;color:#7895b1'>{when}</span>
                </div>
                """, unsafe_allow_html=True)

        else:
            st.info("No entries yet. Add your first drink when you're ready.")

        st.markdown("### Your day")

        st.write(
            f"Wake-up: **{profile.get('wake', 'Not set')}** · "
            f"Bedtime: **{profile.get('bedtime', 'Not set')}**"
        )

    # ADD WATER
    elif st.session_state.page == "add":

        st.title("Add water")

        mascot(
            "6.png",
            "Every entry helps you understand your daily routine.",
            "💧"
        )

        with st.form("add_water_form"):

            amount = st.number_input(
                "Amount consumed (ml)",
                min_value=1,
                max_value=3000,
                value=250,
                step=50
            )

            submitted = st.form_submit_button(
                "Add to today's progress",
                use_container_width=True
            )

        if submitted:
            add_water(int(amount))
            st.success(f"Added {int(amount)} ml.")
            st.rerun()

        st.markdown("#### Quick add")

        cols = st.columns(4)

        for col, n in zip(cols, [150, 250, 350, 500]):
            with col:
                if st.button(
                    f"+ {n} ml",
                    key=f"addpage{n}",
                    use_container_width=True
                ):
                    add_water(n)
                    st.rerun()

    # HISTORY
    elif st.session_state.page == "history":

        st.title("Your water history")

        rows = get_logs()

        if rows:
            df = pd.DataFrame(rows)

            df["Date"] = pd.to_datetime(df["log_date"]).dt.date

            df["Time"] = df["logged_at"].apply(
                lambda x: datetime.fromisoformat(x).strftime("%I:%M %p")
            )

            df = df.rename(columns={"amount_ml": "Amount (ml)"})

            st.dataframe(
                df[["Date", "Time", "Amount (ml)"]],
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download history as CSV",
                df[["Date", "Time", "Amount (ml)"]]
                .to_csv(index=False).encode("utf-8"),
                "waterbuddy_history.csv",
                "text/csv"
            )

            opts = {
                f"{r['log_date']} · "
                f"{datetime.fromisoformat(r['logged_at']).strftime('%I:%M %p')} · "
                f"{r['amount_ml']} ml · #{r['id']}": r["id"]
                for r in rows
            }

            choice = st.selectbox(
                "Select an entry to remove",
                list(opts)
            )

            if st.button("Delete selected entry"):
                remove_log(opts[choice])
                st.success("Entry deleted.")
                st.rerun()

        else:
            st.info("Your water entries will appear here.")

    # ACHIEVEMENTS
    elif st.session_state.page == "achievements":

        st.title("Your achievements")

        rows = get_logs()

        badges = [
            ("🌱", "First drop", len(rows) >= 1, "Log your first water entry"),
            ("💧", "10 entries", len(rows) >= 10, "Record 10 water entries"),
            ("🔥", "3-day streak", streak >= 3, "Log water on 3 consecutive days"),
            ("🏅", "7-day streak", streak >= 7, "Log water on 7 consecutive days"),
            ("🎯", "Goal completed", total >= goal, "Reach your tracking goal today"),
        ]

        cols = st.columns(2)

        for i, (icon, title, unlocked, desc) in enumerate(badges):
            with cols[i % 2]:

                colour = "#e7fbf5" if unlocked else "#ffffff"

                st.markdown(f"""
                <div class='wb-card' style='background:{colour}'>
                    <div style='font-size:2rem'>{icon}</div>
                    <b>{title}</b>
                    <div class='muted'>{desc}</div>
                    <p style='color:#0799a8;font-weight:800'>
                        {'UNLOCKED' if unlocked else 'LOCKED'}
                    </p>
                </div>
                """, unsafe_allow_html=True)

        st.metric("Current streak", f"{streak} days")

    # SETTINGS
    elif st.session_state.page == "settings":

        st.title("Settings")

        mascot(
            "1.png",
            "You can update your profile and tracking preferences here."
        )

        st.warning(
            "Hydration needs vary. This app does not calculate medical "
            "fluid requirements. Follow professional advice if you have "
            "a fluid restriction."
        )

        with st.form("settings_form"):

            name = st.text_input(
                "Name",
                value=profile.get("name", "")
            )

            age = st.text_input(
                "Age",
                value=str(profile.get("age", ""))
            )

            gender_options = [
                "Male",
                "Female",
                "Prefer not to say"
            ]

            saved_gender = profile.get("gender", "Prefer not to say")

            gender = st.selectbox(
                "Gender",
                gender_options,
                index=(
                    gender_options.index(saved_gender)
                    if saved_gender in gender_options else 2
                )
            )

            weight = st.number_input(
                "Weight (kg)",
                min_value=20,
                max_value=200,
                value=int(profile.get("weight", 50)),
                step=1
            )

            height = st.number_input(
                "Height (cm)",
                min_value=100,
                max_value=220,
                value=int(profile.get("height", 160)),
                step=1
            )

            new_goal = st.number_input(
                "Daily tracking goal (ml)",
                min_value=250,
                max_value=6000,
                value=int(profile.get("goal", 2000)),
                step=250
            )

            wake_default = time.fromisoformat(
                profile.get("wake", "07:00")
            )

            bed_default = time.fromisoformat(
                profile.get("bedtime", "22:00")
            )

            wake = st.time_input(
                "Wake-up time",
                value=wake_default
            )

            bed = st.time_input(
                "Bedtime",
                value=bed_default
            )

            reminders = st.checkbox(
                "Enable in-app reminder schedule",
                value=bool(profile.get("reminders", True))
            )

            intervals = [
                "30 minutes",
                "45 minutes",
                "60 minutes",
                "90 minutes"
            ]

            current = profile.get("interval", "60 minutes")

            interval = st.selectbox(
                "Reminder interval",
                intervals,
                index=(
                    intervals.index(current)
                    if current in intervals else 2
                )
            )

            saved = st.form_submit_button(
                "Save changes",
                use_container_width=True
            )

        if saved:

            profile.update(
                name=name.strip() or profile.get("name", ""),
                age=age,
                gender=gender,
                weight=int(weight),
                height=int(height),
                goal=int(new_goal),
                wake=str(wake),
                bedtime=str(bed),
                reminders=reminders,
                interval=interval
            )

            save_profile(profile)
            set_goal_for_today(int(new_goal))

            st.session_state.profile = profile

            st.success("Settings saved.")
            st.rerun()

        if reminders:

            st.markdown("### Reminder schedule")

            st.caption(
                "Displayed while the app is open. It does not send "
                "notifications when the app is closed."
            )

            mins = int(interval.split()[0])

            start = (
                datetime.combine(
                    date.today(),
                    time.fromisoformat(profile.get("wake", "07:00"))
                )
                + timedelta(minutes=mins)
            )

            end = datetime.combine(
                date.today(),
                time.fromisoformat(profile.get("bedtime", "22:00"))
            )

            if end <= start - timedelta(minutes=mins):
                end += timedelta(days=1)

            times = []

            while start < end and len(times) < 24:
                times.append(start.strftime("%I:%M %p"))
                start += timedelta(minutes=mins)

            st.write(
                " · ".join(times)
                if times else "No reminder times in this schedule."
            )

    st.divider()

    if st.button("Start a new day / refresh today's view"):
        st.info(
            "Your entries are automatically grouped by date. "
            "Today's progress starts fresh on the next calendar day."
        )
