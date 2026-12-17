
        if st.button(
            "RESTART ONBOARDING",
            use_container_width=True
        ):

            st.session_state.profile = {}
            st.session_state.step = 0
            st.session_state.page = "onboarding"
            st.session_state.goal_animation_done = False

            # Keep water history when restarting the profile.
            for key in ["dial_weight", "dial_height"]:
                if key in st.session_state:
                    del st.session_state[key]

            st.rerun()

import streamlit as st
import pandas as pd
import time
from datetime import datetime, date, time as dt_time, timedelta
from pathlib import Path

# ============================================================
# WATERBUDDY — FINAL DATABASE-FREE VERSION
# ============================================================

BASE_PATH = Path(__file__).resolve().parent

st.set_page_config(
    page_title="WaterBuddy",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================
# ACCOUNT SYSTEM — PYTHON + SQLITE + BREVO
# ============================================================

from auth_system import (
    init_database,
    auth_gate,
    logout,
    load_user_data,
    save_profile,
    add_water_log_db,
    delete_water_log_db,
    resend_verification,
)

init_database()

if not auth_gate():
    st.stop()

# Guest users have no database account. Their data stays in this session only.
is_guest = bool(st.session_state.get("wb_guest", False))
current_user = st.session_state.get("wb_user")

if not is_guest and not current_user:
    st.stop()


# ============================================================
# DARK NAVY + AQUA THEME
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 12% 0%, rgba(12,104,133,.30), transparent 42%),
        radial-gradient(ellipse at 88% 18%, rgba(34,91,157,.24), transparent 36%),
        linear-gradient(135deg,#041521,#082238 52%,#0a2b3d);
    color: #e8f7ff;
}

.block-container {
    max-width: 1180px;
    padding-top: 28px;
    padding-bottom: 50px;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

h1, h2, h3, h4 {
    font-family: 'Manrope', sans-serif;
    color: #c5f5ff !important;
}

p, label {
    color: #b4cfde;
}

.brand {
    font-family: 'Manrope', sans-serif;
    font-size: 2.4rem;
    font-weight: 800;
    text-align: center;
    color: #f0fbff;
}

.brand span {
    color: #20c9df;
}

.tagline {
    text-align: center;
    color: #a9c5d6;
    margin-bottom: 25px;
}

.section-label {
    color: #46d9e8;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(95deg,#08aeca,#367fe9);
    color: white;
    border: 1px solid rgba(126,235,255,.25);
    border-radius: 13px;
    min-height: 46px;
    font-weight: 800;
    transition: .2s;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    color: white;
    border: 1px solid #65e8fa;
    transform: translateY(-2px);
}

div[data-baseweb="input"] input,
div[data-baseweb="select"] > div,
div[data-baseweb="textarea"] textarea {
    background: #0b293d !important;
    color: #effaff !important;
    border: 1px solid #24566f !important;
    border-radius: 12px !important;
}

div[data-baseweb="select"] svg {
    color: #c2f4ff !important;
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg,#0f354b,#09273a);
    border: 1px solid #1b5872;
    border-radius: 18px;
    padding: 17px;
}

div[data-testid="stMetricLabel"] {
    color: #a7c7d8 !important;
}

div[data-testid="stMetricValue"] {
    color: #f0fbff !important;
}

div[data-testid="stProgressBar"] > div {
    background: #163b52;
    border-radius: 20px;
}

div[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg,#08b9d0,#367fe9);
}

div[data-testid="stAlert"] {
    background: #10364d !important;
    border: 1px solid #28647c !important;
    color: #e8f7ff !important;
}

div[data-testid="stAlert"] p {
    color: #e8f7ff !important;
}

hr {
    border-color: #1c4b62;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE — NO DATABASE / NO LOGIN
# ============================================================

DEFAULTS = {
    "page": "onboarding",
    "step": 0,
    "profile": {},
    "water_logs": [],
    "goal_animation_done": False,
    "dial_weight": 30,
    "dial_height": 60
}

# Load account data once per signed-in user. Guest data is session-only.
if not is_guest and st.session_state.get("loaded_user_id") != current_user["user_id"]:
    saved_profile, saved_logs = load_user_data(current_user["user_id"])

    # Clear only WaterBuddy app state, preserving the authenticated account.
    for key in list(st.session_state.keys()):
        if key not in {"wb_user"}:
            del st.session_state[key]

    st.session_state["loaded_user_id"] = current_user["user_id"]
    for key, value in DEFAULTS.items():
        st.session_state[key] = value

    st.session_state["profile"] = saved_profile or {}
    st.session_state["water_logs"] = saved_logs or []

    if saved_profile:
        st.session_state["page"] = "dashboard"

elif is_guest and st.session_state.get("loaded_guest_session") is not True:
    # Start a clean, temporary guest session.
    for key in list(st.session_state.keys()):
        if key not in {"wb_user", "wb_guest"}:
            del st.session_state[key]

    for key, value in DEFAULTS.items():
        st.session_state[key] = value

    st.session_state["loaded_guest_session"] = True

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

profile = st.session_state.profile


# ============================================================
# GENERAL BEVERAGE-INTAKE REFERENCE
# ============================================================

def calculate_goal(age, gender):
    """
    Approximate beverage-intake reference values based on
    National Academies Adequate Intake guidance.

    This is a general reference, not a medical prescription.
    Total water intake also includes water from food.
    """

    gender = gender.lower()

    if age < 1:
        return 700 if age < 0.5 else 800

    if age < 4:
        return 1000

    if age < 9:
        return 1200

    if age < 14:
        if gender == "male":
            return 1800
        if gender == "female":
            return 1600
        return 1700

    if age < 19:
        if gender == "male":
            return 2600
        if gender == "female":
            return 1800
        return 2200

    if gender == "male":
        return 3000
    if gender == "female":
        return 2200

    return 2600


# ============================================================
# COMMON FUNCTIONS
# ============================================================

def show_header():
    st.markdown(
        '<div class="brand">💧 Water<span style="color:#20c9df">Buddy</span></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="tagline">Every drop has a purpose. Every sip makes a difference.</div>',
        unsafe_allow_html=True
    )


def show_mascot(filename="1.png", message="Hello! I'm Droppy.", emoji="💧"):
    col1, col2 = st.columns([1, 4], vertical_alignment="center")

    with col1:
        image_path = BASE_PATH / filename

        if image_path.is_file():
            st.image(str(image_path), use_container_width=True)
        else:
            st.markdown("# 💧")

    with col2:
        with st.container(border=True):
            st.markdown(
                '<div class="section-label">DROPPY SAYS</div>',
                unsafe_allow_html=True
            )
            st.markdown(f"### {emoji} {message}")


def show_fact(title, message):
    with st.container(border=True):
        st.markdown(
            '<div class="section-label">✨ A LITTLE HYDRATION NOTE</div>',
            unsafe_allow_html=True
        )
        st.subheader(title)
        st.write(message)


def show_dial(label, key, options, default_index, unit):
    state_key = "dial_" + key

    if state_key not in st.session_state:
        st.session_state[state_key] = default_index

    idx = max(
        0,
        min(int(st.session_state[state_key]), len(options) - 1)
    )

    selected = options[idx]

    with st.container(border=True):
        st.markdown(
            f'<div class="section-label">{label}</div>',
            unsafe_allow_html=True
        )

        if idx > 0:
            st.caption(f"↑ {options[idx - 1]} {unit}")

        st.markdown(
            f"<h1 style='text-align:center;color:#55e2f0'>{selected:,} {unit}</h1>",
            unsafe_allow_html=True
        )

        if idx < len(options) - 1:
            st.caption(f"↓ {options[idx + 1]} {unit}")

    left, right = st.columns(2)

    with left:
        if st.button(
            "− DECREASE",
            key=key + "_minus",
            disabled=idx == 0,
            use_container_width=True
        ):
            st.session_state[state_key] = idx - 1
            st.rerun()

    with right:
        if st.button(
            "+ INCREASE",
            key=key + "_plus",
            disabled=idx == len(options) - 1,
            use_container_width=True
        ):
            st.session_state[state_key] = idx + 1
            st.rerun()

    return selected


def today_total():
    today = date.today().isoformat()

    return sum(
        item["amount"]
        for item in st.session_state.water_logs
        if item["date"] == today
    )


def add_water(amount):
    log_time = datetime.now().strftime("%I:%M %p")
    log_date = date.today().isoformat()

    if not is_guest:
        log = add_water_log_db(
            current_user["user_id"],
            int(amount),
            log_time,
            log_date
        )
    else:
        log = {
            "amount": int(amount),
            "time": log_time,
            "date": log_date
        }

    st.session_state.water_logs.append(log)


def current_streak():
    days = {
        date.fromisoformat(item["date"])
        for item in st.session_state.water_logs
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


def show_bottle(percent):
    percent = max(0, min(100, int(percent)))

    with st.container(border=True):
        st.subheader("Your water bottle")

        st.progress(percent / 100)

        st.markdown(
            f"<h1 style='text-align:center;color:#55e2f0'>{percent}%</h1>",
            unsafe_allow_html=True
        )

        st.caption("Today's tracking progress")


def show_navigation():
    pages = [
        ("dashboard", "🏠 Home"),
        ("add", "💧 Add Water"),
        ("history", "📊 History"),
        ("achievements", "🏆 Achievements"),
        ("settings", "⚙️ Settings")
    ]

    columns = st.columns(5)

    for column, (key, label) in zip(columns, pages):
        with column:
            if st.button(
                label,
                use_container_width=True,
                type="primary" if st.session_state.page == key else "secondary"
            ):
                st.session_state.page = key
                st.rerun()


# ============================================================
# HEADER
# ============================================================

show_header()


# ============================================================
# SIX-STEP ONBOARDING
# ============================================================

if st.session_state.page == "onboarding":

    step = st.session_state.step

    st.progress(
        (step + 1) / 6,
        text=f"Profile setup — Step {step + 1} of 6"
    )

    # --------------------------------------------------------
    # STEP 1 — PERSONAL DETAILS
    # --------------------------------------------------------

    if step == 0:

        st.header("Let's get to know you")

        show_mascot(
            "1.png",
            "Hi! I'm Droppy. Let's set up your WaterBuddy profile.",
            "👋"
        )

        age = show_dial(
    "YOUR AGE",
    "age",
    list(range(1, 101)),
    int(profile.get("age", 17)) - 1,
    "years"
        )

        genders = ["Male", "Female", "Prefer not to say"]

        previous_gender = profile.get("gender", "Prefer not to say")

        gender = st.selectbox(
            "Select gender",
            genders,
            index=genders.index(previous_gender)
        )

        name = st.text_input(
            "What should we call you?",
            value=profile.get("name", "")
        )

        if st.button("CONTINUE →", use_container_width=True):

            if not name.strip():
                st.error("Please enter your name.")
            else:
                profile.update({
                    "age": int(age),
                    "gender": gender,
                    "name": name.strip()
                })

                st.session_state.profile = profile
                st.session_state.step = 1
                st.rerun()

        show_fact(
            "Every person is different",
            "Your profile helps personalise your app experience."
        )

    # --------------------------------------------------------
    # STEP 2 — WEIGHT
    # --------------------------------------------------------

    elif step == 1:

        st.header("Your current weight")

        show_mascot(
            "6.png",
            "Thanks! Let's add the next detail."
        )

        weight = show_dial(
            "WEIGHT",
            "weight",
            list(range(20, 201)),
            30,
            "kg"
        )

        left, right = st.columns(2)

        with left:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 0
                st.rerun()

        with right:
            if st.button("CONTINUE →", use_container_width=True):
                profile["weight"] = weight
                st.session_state.profile = profile
                st.session_state.step = 2
                st.rerun()

    # --------------------------------------------------------
    # STEP 3 — HEIGHT
    # --------------------------------------------------------

    elif step == 2:

        st.header("Your current height")

        show_mascot(
            "2.png",
            "You're doing great!"
        )

        height = show_dial(
            "HEIGHT",
            "height",
            list(range(100, 221)),
            60,
            "cm"
        )

        left, right = st.columns(2)

        with left:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 1
                st.rerun()

        with right:
            if st.button("CONTINUE →", use_container_width=True):
                profile["height"] = height
                st.session_state.profile = profile
                st.session_state.step = 3
                st.rerun()

    # --------------------------------------------------------
    # STEP 4 — DAILY ROUTINE
    # --------------------------------------------------------

    elif step == 3:

        st.header("Your daily routine")

        show_mascot(
            "4.png",
            "Let's understand your daily schedule."
        )

        wake = st.time_input(
            "Wake-up time",
            value=dt_time(7, 0)
        )

        bedtime = st.time_input(
            "Bedtime",
            value=dt_time(22, 0)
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
            "Your daily routine",
            [
                "Studying or desk work",
                "Sitting for long hours",
                "Standing for long hours",
                "Walking frequently",
                "Physical work",
                "Mixed routine"
            ]
        )

        left, right = st.columns(2)

        with left:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 2
                st.rerun()

        with right:
            if st.button("CONTINUE →", use_container_width=True):

                profile.update({
                    "wake": str(wake),
                    "bedtime": str(bedtime),
                    "activity": activity,
                    "routine": routine
                })

                st.session_state.profile = profile
                st.session_state.step = 4
                st.rerun()

    # --------------------------------------------------------
    # STEP 5 — HEALTH CONSIDERATIONS
    # --------------------------------------------------------

    elif step == 4:

        st.header("Health considerations")

        show_mascot(
            "3.png",
            "Your wellbeing comes first."
        )

        health = st.selectbox(
            "Any health consideration relevant to hydration?",
            [
                "Prefer not to say",
                "No known considerations",
                "A condition that may affect hydration",
                "I have been advised to restrict fluids",
                "I am unsure"
            ]
        )

        st.info(
            "If you have a medical condition or have been advised "
            "to restrict fluids, follow your healthcare professional's guidance."
        )

        left, right = st.columns(2)

        with left:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 3
                st.rerun()

        with right:
            if st.button("CONTINUE →", use_container_width=True):

                profile["health"] = health
                st.session_state.profile = profile
                st.session_state.step = 5
                st.rerun()

    # --------------------------------------------------------
    # STEP 6 — HYDRATION HABITS
    # --------------------------------------------------------

    elif step == 5:

        st.header("Your hydration habits")

        show_mascot(
            "5.png",
            "Almost there! Let's prepare your goal."
        )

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
            "Enable in-app reminder schedule",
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

        st.info(
            "Your goal will be calculated automatically from "
            "a general age-based beverage-intake reference. "
            "You do not need to enter a goal."
        )

        left, right = st.columns(2)

        with left:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 4
                st.rerun()

        with right:
            if st.button(
                "CALCULATE MY WATER GOAL →",
                use_container_width=True
            ):

                profile.update({
                    "habit": habit,
                    "reminders": reminders,
                    "interval": interval
                })

                profile["goal"] = calculate_goal(
                    int(profile["age"]),
                    profile["gender"]
                )

                st.session_state.profile = profile
                st.session_state.page = "goal_reveal"
                st.session_state.goal_animation_done = False
                st.rerun()


# ============================================================
# GOAL REVEAL — SEPARATE PAGE
# ============================================================

elif st.session_state.page == "goal_reveal":

    goal = int(profile.get("goal", 2000))

    st.markdown(
        '<div class="section-label" style="text-align:center">WATERBUDDY GOAL REVEAL</div>',
        unsafe_allow_html=True
    )

    st.title("Your daily water goal")

    st.markdown(
        "<p style='text-align:center'>A little moment for your new tracking target.</p>",
        unsafe_allow_html=True
    )

    show_mascot(
        "5.png",
        "Ready? Let's reveal your daily tracking goal!",
        "✨"
    )

    st.divider()

    number_placeholder = st.empty()
    status_placeholder = st.empty()
    progress_placeholder = st.empty()

    def update_goal_number(value, final=False):

        number_placeholder.metric(
            "YOUR DAILY TRACKING GOAL",
            f"{value:,} ml"
        )

        if final:
            status_placeholder.success("🎉 GOAL REVEALED!")
        else:
            status_placeholder.info("✨ Calculating your goal...")

    if not st.session_state.goal_animation_done:

        duration = 5.0
        start = time.perf_counter()
        last_value = -1

        while True:

            elapsed = time.perf_counter() - start
            progress = min(elapsed / duration, 1.0)

            value = max(1, int(goal * progress))

            if value != last_value:

                update_goal_number(value)
                progress_placeholder.progress(progress)
                last_value = value

            if progress >= 1:
                break

            time.sleep(0.04)

        update_goal_number(goal, True)
        progress_placeholder.progress(1.0)

        st.session_state.goal_animation_done = True

    else:

        update_goal_number(goal, True)
        progress_placeholder.progress(1.0)

    st.caption(
        "This is a general beverage-intake reference estimate, "
        "not a medical prescription. Food also contributes to total water intake."
    )

    show_mascot(
        "5.png",
        f"Your estimated reference is {goal:,} ml. Let's get started!",
        "🎉"
    )

    if st.button(
        "💧 START TRACKING →",
        use_container_width=True
    ):

        st.session_state.page = "dashboard"
        st.rerun()


# ============================================================
# MAIN APPLICATION
# ============================================================

else:

    show_navigation()

    with st.sidebar:
        st.markdown("### Account")
        if is_guest:
            st.info("GUEST MODE · Data is temporary")
            if st.button("EXIT GUEST", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
        else:
            st.write(current_user["email"])
            if st.button("LOG OUT", use_container_width=True):
                logout()

    goal = int(profile.get("goal", 2000))
    total = today_total()

    percent = round(total / goal * 100) if goal else 0

    # --------------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------------

    if st.session_state.page == "dashboard":

        st.title(f"Good morning, {profile.get('name', 'there')}!")

        if total >= goal:
            show_mascot(
                "5.png",
                "You completed today's tracking target!",
                "🎉"
            )

        elif total >= goal * 0.75:
            show_mascot(
                "5.png",
                "You're getting close. Keep your routine comfortable!",
                "🌟"
            )

        elif total >= goal * 0.5:
            show_mascot(
                "6.png",
                "You're halfway through your tracking target!",
                "👍"
            )

        elif total > 0:
            show_mascot(
                "4.png",
                "Nice start! Every logged sip counts.",
                "😊"
            )

        else:
            show_mascot(
                "1.png",
                "Welcome back! Let's make today a fresh start.",
                "👋"
            )

        a, b, c = st.columns(3)

        a.metric("Water logged today", f"{total:,} ml")
        b.metric("Daily tracking goal", f"{goal:,} ml")
        c.metric("Current streak", f"{current_streak()} days")

        show_bottle(percent)

        if total >= goal:
            st.success("🎉 Today's tracking target completed!")

        st.subheader("Quick add")

        columns = st.columns(4)

        for column, amount in zip(columns, [150, 250, 350, 500]):

            with column:

                if st.button(
                    f"+ {amount} ml",
                    use_container_width=True
                ):

                    add_water(amount)
                    st.rerun()

        st.subheader("Today's entries")

        today_logs = [
            item for item in st.session_state.water_logs
            if item["date"] == date.today().isoformat()
        ]

        if today_logs:

            for item in reversed(today_logs[-8:]):

                with st.container(border=True):
                    left, right = st.columns(2)
                    left.markdown(f"### 💧 {item['amount']} ml")
                    right.markdown(
                        f"<div style='text-align:right;color:#9bb8c9;padding-top:12px'>{item['time']}</div>",
                        unsafe_allow_html=True
                    )

        else:
            st.info("No entries yet. Add your first drink when ready.")

    # --------------------------------------------------------
    # ADD WATER
    # --------------------------------------------------------

    elif st.session_state.page == "add":

        st.title("Add water")

        show_mascot(
            "6.png",
            "Log the water you actually drank.",
            "💧"
        )

        with st.form("water_form"):

            amount = st.number_input(
                "Amount consumed (ml)",
                min_value=1,
                max_value=3000,
                value=250,
                step=50
            )

            submit = st.form_submit_button(
                "ADD TO TODAY'S PROGRESS",
                use_container_width=True
            )

        if submit:
            add_water(amount)
            st.success(f"Added {amount} ml.")
            st.rerun()

        st.subheader("Quick add")

        columns = st.columns(4)

        for column, amount in zip(columns, [150, 250, 350, 500]):

            with column:

                if st.button(
                    f"+ {amount} ml",
                    key=f"quick_{amount}",
                    use_container_width=True
                ):

                    add_water(amount)
                    st.rerun()

    # --------------------------------------------------------
    # HISTORY
    # --------------------------------------------------------

    elif st.session_state.page == "history":

        st.title("Your water history")

        logs = st.session_state.water_logs

        if logs:

            df = pd.DataFrame(logs)

            df = df.rename(columns={
                "amount": "Amount (ml)",
                "date": "Date",
                "time": "Time"
            })

            st.dataframe(
                df[["Date", "Time", "Amount (ml)"]],
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "DOWNLOAD CSV",
                df[["Date", "Time", "Amount (ml)"]]
                .to_csv(index=False).encode("utf-8"),
                "waterbuddy_history.csv",
                "text/csv"
            )

            options = {
                f"{item['date']} · {item['time']} · {item['amount']} ml · #{i+1}": i
                for i, item in enumerate(logs)
            }

            selected = st.selectbox(
                "Select entry to delete",
                list(options.keys())
            )

            if st.button("DELETE SELECTED ENTRY"):
                selected_log = st.session_state.water_logs[options[selected]]
                if not is_guest and selected_log.get("id") is not None:
                    delete_water_log_db(
                        current_user["user_id"],
                        selected_log["id"]
                    )
                del st.session_state.water_logs[options[selected]]
                st.rerun()

        else:
            st.info("Your water history will appear here.")

    # --------------------------------------------------------
    # ACHIEVEMENTS
    # --------------------------------------------------------

    elif st.session_state.page == "achievements":

        st.title("Your achievements")

        logs = st.session_state.water_logs

        badges = [
            ("🌱", "First drop", len(logs) >= 1),
            ("💧", "10 entries", len(logs) >= 10),
            ("🔥", "3-day streak", current_streak() >= 3),
            ("🏅", "7-day streak", current_streak() >= 7),
            ("🎯", "Goal completed", total >= goal)
        ]

        columns = st.columns(2)

        for i, (icon, title, unlocked) in enumerate(badges):

            with columns[i % 2]:

                with st.container(border=True):

                    st.markdown(f"# {icon}")
                    st.subheader(title)

                    if unlocked:
                        st.success("UNLOCKED")
                    else:
                        st.caption("Not unlocked yet")

    # --------------------------------------------------------
    # SETTINGS
    # --------------------------------------------------------

    elif st.session_state.page == "settings":

        st.title("Settings")

        show_mascot(
            "1.png",
            "Manage your WaterBuddy profile."
        )

        st.info(
            "Your goal is a general beverage-intake reference estimate. "
            "Follow professional guidance for medical conditions or fluid restrictions."
        )

        with st.form("settings_form"):

            name = st.text_input(
                "Name",
                value=profile.get("name", "")
            )

            wake = st.time_input(
                "Wake-up time",
                value=dt_time.fromisoformat(
                    profile.get("wake", "07:00")
                )
            )

            bedtime = st.time_input(
                "Bedtime",
                value=dt_time.fromisoformat(
                    profile.get("bedtime", "22:00")
                )
            )

            reminders = st.checkbox(
                "Enable in-app reminder schedule",
                value=profile.get("reminders", True)
            )

            interval_options = [
                "30 minutes",
                "45 minutes",
                "60 minutes",
                "90 minutes"
            ]

            current_interval = profile.get("interval", "60 minutes")

            interval = st.selectbox(
                "Reminder interval",
                interval_options,
                index=(
                    interval_options.index(current_interval)
                    if current_interval in interval_options
                    else 2
                )
            )

            save = st.form_submit_button(
                "SAVE SETTINGS",
                use_container_width=True
            )

        if save:

            profile.update({
                "name": name.strip() or profile.get("name", ""),
                "wake": str(wake),
                "bedtime": str(bedtime),
                "reminders": reminders,
                "interval": interval
            })

            st.session_state.profile = profile

            st.success("Settings saved.")
            st.rerun()

        st.divider()

        st.subheader("Restart profile")

        st.caption(
            "Restart the six onboarding steps and calculate your goal again."
        )

    st.divider()

    st.caption("WaterBuddy · Your hydration habit companion")

# Persist profile changes only for registered, verified accounts.
# Guest profiles are intentionally temporary and never written to SQLite.
if not is_guest and st.session_state.get("profile"):
    save_profile(current_user["user_id"], st.session_state["profile"])
