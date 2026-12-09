
import streamlit as st
import sqlite3
import time
import json
from pathlib import Path
from datetime import datetime, date, time as dt_time, timedelta
import pandas as pd

# ============================================================
# WATERBUDDY — COMPLETE APP
# No login | No Supabase | Local SQLite storage
# ============================================================

BASE = Path(__file__).parent
DB_FILE = BASE / "waterbuddy.db"

st.set_page_config(
    page_title="WaterBuddy | Your Hydration Journey",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ============================================================
# DESIGN
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(135deg,#f7fcff 0%,#e8f5ff 52%,#e4f7fc 100%);
    color:#183d68;
}
.block-container {
    max-width:1180px;
    padding-top:24px;
    padding-bottom:48px;
}
html,body,[class*="css"] {
    font-family:'DM Sans',sans-serif;
}
h1,h2,h3 {
    font-family:'Manrope',sans-serif;
    color:#164579!important;
    letter-spacing:-.025em;
}
p,label,.stMarkdown {
    color:#526f91;
}
div.stButton>button,div.stFormSubmitButton>button {
    background:linear-gradient(90deg,#08b9d0,#367fe9);
    color:white;
    border:0;
    border-radius:13px;
    min-height:44px;
    font-weight:800;
    transition:.2s;
}
div.stButton>button:hover,div.stFormSubmitButton>button:hover {
    color:white;
    border:0;
    transform:translateY(-2px);
}
div[data-baseweb="input"] input,
div[data-baseweb="select"]>div,
div[data-baseweb="textarea"] textarea {
    background:#fff!important;
    color:#183d68!important;
    border:1px solid #c8e4ff!important;
    border-radius:12px!important;
}
div[data-testid="stMetric"] {
    background:rgba(255,255,255,.88);
    border:1px solid #cce5ff;
    border-radius:18px;
    padding:16px;
    box-shadow:0 5px 20px #b9dff322;
}
div[data-testid="stMetricLabel"] {
    color:#6482a1;
}
div[data-testid="stMetricValue"] {
    color:#164579;
}
.fact-card,.wb-card,.dial-wrap {
    background:rgba(255,255,255,.9);
    border:1px solid #cce5ff;
    border-radius:20px;
    padding:20px 22px;
    margin:12px 0 18px;
    box-shadow:0 5px 20px #b9dff322;
}
.fact-heading,.eyebrow {
    color:#0799b7;
    font-weight:800;
    font-size:12px;
    letter-spacing:1.5px;
}
.fact-title {
    color:#174b7d;
    font-size:19px;
    font-weight:800;
    margin-top:7px;
}
.fact-body,.muted {
    color:#536f8e;
    line-height:1.55;
}
.dial-label {
    color:#527393;
    font-size:13px;
    letter-spacing:2px;
    font-weight:800;
}
.dial-number {
    color:#a8bfd7;
    font-size:20px;
    line-height:1.8;
}
.dial-selected {
    color:#087fb9;
    font-size:36px;
    font-weight:800;
    line-height:1.5;
}
.dial-unit {
    font-size:14px;
    color:#6c8cae;
    font-weight:600;
}
.brand {
    font-family:'Manrope',sans-serif;
    font-size:2.1rem;
    font-weight:800;
    color:#164579;
}
.brand span {
    color:#08aeca;
}
div[data-testid="stProgressBar"]>div>div {
    background:linear-gradient(90deg,#08b9d0,#367fe9);
}
hr {
    border-color:#cce5ff;
}
footer {
    visibility:hidden;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# DATABASE
# ============================================================

def db():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK(id=1),
                data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS water_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount_ml INTEGER NOT NULL,
                logged_at TEXT NOT NULL,
                log_date TEXT NOT NULL
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS daily_goals (
                log_date TEXT PRIMARY KEY,
                goal_ml INTEGER NOT NULL
            )
        """)
        c.commit()


def save_profile(data):
    now = datetime.now().isoformat(timespec="seconds")
    payload = json.dumps(data, ensure_ascii=False)

    with db() as c:
        c.execute("""
            INSERT INTO profile(id,data,created_at,updated_at)
            VALUES(1,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
            data=excluded.data,
            updated_at=excluded.updated_at
        """, (payload, now, now))
        c.commit()


def load_profile():
    with db() as c:
        row = c.execute(
            "SELECT data FROM profile WHERE id=1"
        ).fetchone()

    return json.loads(row["data"]) if row else {}


def add_water(amount):
    now = datetime.now()

    with db() as c:
        c.execute("""
            INSERT INTO water_logs(amount_ml,logged_at,log_date)
            VALUES(?,?,?)
        """, (
            int(amount),
            now.isoformat(timespec="seconds"),
            now.date().isoformat()
        ))
        c.commit()


def get_logs(day=None):
    with db() as c:
        if day:
            rows = c.execute("""
                SELECT * FROM water_logs
                WHERE log_date=?
                ORDER BY logged_at DESC
            """, (day.isoformat(),)).fetchall()
        else:
            rows = c.execute("""
                SELECT * FROM water_logs
                ORDER BY logged_at DESC
            """).fetchall()

    return [dict(r) for r in rows]


def remove_log(log_id):
    with db() as c:
        c.execute(
            "DELETE FROM water_logs WHERE id=?",
            (int(log_id),)
        )
        c.commit()


def set_goal_for_today(goal):
    with db() as c:
        c.execute("""
            INSERT INTO daily_goals(log_date,goal_ml)
            VALUES(?,?)
            ON CONFLICT(log_date)
            DO UPDATE SET goal_ml=excluded.goal_ml
        """, (date.today().isoformat(), int(goal)))
        c.commit()


def goal_for_today(default_goal):
    with db() as c:
        row = c.execute("""
            SELECT goal_ml FROM daily_goals
            WHERE log_date=?
        """, (date.today().isoformat(),)).fetchone()

    return int(row["goal_ml"]) if row else int(default_goal)


init_db()


# ============================================================
# SESSION STATE
# ============================================================

defaults = {
    "page": "onboarding",
    "onboard_step": 0,
    "profile": load_profile(),
    "goal_animation_done": False,
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

profile = st.session_state.profile

# If a profile already exists, open the dashboard.
if profile and st.session_state.page == "onboarding":
    st.session_state.page = "dashboard"


# ============================================================
# HELPERS
# ============================================================

def mascot(image_name, message=None, mood_emoji="💧"):
    path = BASE / image_name
    left, right = st.columns(
        [1, 3.2],
        vertical_alignment="center"
    )

    with left:
        if path.exists():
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
    <div style="text-align:center">
        <div class="brand">💧 Water<span>Buddy</span></div>
        <div class="muted">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)
    st.write("")


def dial_selector(label, key, options, default_index=0, unit=""):
    state_key = "dial_" + key

    if state_key not in st.session_state:
        st.session_state[state_key] = default_index

    idx = max(
        0,
        min(int(st.session_state[state_key]), len(options)-1)
    )

    selected = options[idx]
    above = options[idx-1] if idx > 0 else ""
    below = options[idx+1] if idx < len(options)-1 else ""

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
            "↑",
            key=key+"_prev",
            disabled=idx == 0,
            use_container_width=True
        )

    with b:
        st.caption("SELECT YOUR VALUE")

    with c:
        nxt = st.button(
            "↓",
            key=key+"_next",
            disabled=idx == len(options)-1,
            use_container_width=True
        )

    if prev:
        st.session_state[state_key] = idx-1
        st.rerun()

    if nxt:
        st.session_state[state_key] = idx+1
        st.rerun()

    return selected


def get_today_total():
    return sum(
        x["amount_ml"] for x in get_logs(date.today())
    )


def streak_count():
    days = {
        date.fromisoformat(x["log_date"])
        for x in get_logs()
    }

    check = (
        date.today()
        if date.today() in days
        else date.today()-timedelta(days=1)
    )

    n = 0

    while check in days:
        n += 1
        check -= timedelta(days=1)

    return n


def current_mascot_state(total, goal):
    if total >= goal:
        return (
            "5.png",
            "You did it! Today's tracking goal is complete!",
            "🎉"
        )

    if total >= goal*.75:
        return (
            "5.png",
            "You're getting close. Keep your routine comfortable!",
            "🌟"
        )

    if total >= goal*.5:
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

    cols = st.columns(5)

    for col, (key, label) in zip(cols, pages):
        with col:
            if st.button(
                label,
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.page == key
                    else "secondary"
                )
            ):
                st.session_state.page = key
                st.rerun()


# ============================================================
# HEADER
# ============================================================

header()


# ============================================================
# SIX-STEP ONBOARDING
# ============================================================

if st.session_state.page == "onboarding":

    step = st.session_state.onboard_step

    st.progress(
        (step+1)/6,
        text=f"Your profile · Step {step+1} of 6"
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
                "AGE",
                "age",
                ages,
                ages.index("17 years")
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
            "Your profile helps personalise the app experience."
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
                value=dt_time(7, 0)
            )

            bedtime = st.time_input(
                "What time do you usually sleep?",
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

    # STEP 5 — HEALTH
    elif step == 4:

        main, side = st.columns([3.2, 1])

        with main:
            st.header("Health considerations")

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

            st.markdown("#### Your daily tracking target")

            st.caption(
                "WaterBuddy can show a general tracking target, "
                "but it cannot calculate medical fluid requirements. "
                "For a personal target, follow guidance from a "
                "parent/guardian or healthcare professional."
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
                if st.button("SHOW MY DAILY WATER GOAL →", use_container_width=True):
                    profile.update(
                        habit=habit,
                        reminders=reminders,
                        interval=interval,
                        goal=int(goal)
                    )

                    save_profile(profile)
                    st.session_state.profile = profile

                    set_goal_for_today(int(goal))

                    st.session_state.goal_animation_done = False
                    st.session_state.page = "goal_reveal"
                    st.rerun()

        with side:
            mascot(
                "5.png",
                "Almost there! Let's reveal your daily tracking goal."
            )

        show_fact(
            "Small habits add up",
            "A simple log can help you notice your routine over time."
        )


# ============================================================
# GOAL REVEAL PAGE — 5 SECOND ANIMATION
# ============================================================

elif st.session_state.page == "goal_reveal":

    goal = int(profile.get("goal", 2000))

    st.markdown("""
    <div style="text-align:center;padding:25px 0 10px">
        <div style="
            color:#0799b7;
            font-size:14px;
            font-weight:800;
            letter-spacing:3px">
            WATERBUDDY GOAL REVEAL
        </div>
        <h1 style="font-size:36px">Your daily water goal 💧</h1>
        <p style="color:#6482a1">
            Let's reveal your tracking target!
        </p>
    </div>
    """, unsafe_allow_html=True)

    mascot(
        "5.png",
        "Are you ready? Let's discover your goal!",
        "✨"
    )

    st.write("")

    number_placeholder = st.empty()
    progress_placeholder = st.empty()

    duration = 5.0
    start_time = time.monotonic()

    while True:
        elapsed = time.monotonic() - start_time
        progress = min(elapsed / duration, 1.0)

        current_value = max(1, int(goal * progress))

        number_placeholder.markdown(f"""
        <div style="
            text-align:center;
            background:rgba(255,255,255,.92);
            border:1px solid #cce5ff;
            border-radius:24px;
            padding:35px 15px;
            box-shadow:0 5px 25px #b9dff322">

            <div style="
                color:#6482a1;
                font-size:14px;
                font-weight:800;
                letter-spacing:2px">
                YOUR DAILY GOAL
            </div>

            <div style="
                font-size:clamp(48px,8vw,76px);
                font-weight:900;
                color:#087fb9;
                line-height:1.4">
                {current_value:,}
                <span style="font-size:25px">ml</span>
            </div>

            <div style="color:#6482a1">
                Calculating your tracking target...
            </div>
        </div>
        """, unsafe_allow_html=True)

        progress_placeholder.progress(progress)

        if progress >= 1.0:
            break

        time.sleep(0.04)

    # FINAL REVEAL

    number_placeholder.markdown(f"""
    <div style="
        text-align:center;
        background:linear-gradient(135deg,#ffffff,#e3f8ff);
        border:2px solid #69d6e8;
        border-radius:24px;
        padding:35px 15px;
        box-shadow:0 8px 30px #9bddec55">

        <div style="
            color:#0799b7;
            font-size:14px;
            font-weight:800;
            letter-spacing:2px">
            YOUR DAILY WATER GOAL
        </div>

        <div style="
            font-size:clamp(48px,8vw,76px);
            font-weight:900;
            color:#087fb9">
            {goal:,}
            <span style="font-size:25px">ml</span>
        </div>

        <div style="
            color:#159b76;
            font-weight:800;
            font-size:17px">
            🎉 GOAL REVEALED!
        </div>
    </div>
    """, unsafe_allow_html=True)

    progress_placeholder.progress(1.0)

    mascot(
        "5.png",
        f"Your tracking target is {goal:,} ml! Let's get started!",
        "🎉"
    )

    st.write("")

    if st.button(
        "💧 START TRACKING →",
        use_container_width=True
    ):
        st.session_state.page = "dashboard"
        st.rerun()


# ============================================================
# MAIN APP PAGES
# ============================================================

else:

    nav()

    goal = goal_for_today(profile.get("goal", 2000))
    total = get_today_total()
    pct = round(total/goal*100) if goal else 0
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
                <div class="wb-card" style="padding:13px 18px">
                    <b>💧 {row['amount_ml']} ml</b>
                    <span style="float:right;color:#7895b1">
                        {when}
                    </span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No entries yet. Add your first drink when you're ready.")

        st.markdown("### Your day")

        st.write(
            f"Wake-up: **{profile.get('wake','Not set')}** · "
            f"Bedtime: **{profile.get('bedtime','Not set')}**"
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

            df["Date"] = pd.to_datetime(
                df["log_date"]
            ).dt.date

            df["Time"] = df["logged_at"].apply(
                lambda x: datetime.fromisoformat(x).strftime("%I:%M %p")
            )

            df = df.rename(
                columns={"amount_ml": "Amount (ml)"}
            )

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
                f"{datetime.fromisoformat(r['logged_at']).strftime('%I:%M %p')} "
                f"· {r['amount_ml']} ml · #{r['id']}": r["id"]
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
            ("🌱", "First drop", len(rows)>=1, "Log your first water entry"),
            ("💧", "10 entries", len(rows)>=10, "Record 10 water entries"),
            ("🔥", "3-day streak", streak>=3, "Log water on 3 consecutive days"),
            ("🏅", "7-day streak", streak>=7, "Log water on 7 consecutive days"),
            ("🎯", "Goal completed", total>=goal, "Reach your tracking goal today"),
        ]

        cols = st.columns(2)

        for i, (icon, title, unlocked, desc) in enumerate(badges):
            with cols[i%2]:
                colour = "#e7fbf5" if unlocked else "#ffffff"

                st.markdown(f"""
                <div class="wb-card" style="background:{colour}">
                    <div style="font-size:2rem">{icon}</div>
                    <b>{title}</b>
                    <div class="muted">{desc}</div>
                    <p style="color:#0799a8;font-weight:800">
                        {"UNLOCKED" if unlocked else "LOCKED"}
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

            new_goal = st.number_input(
                "Daily tracking goal (ml)",
                min_value=250,
                max_value=6000,
                value=int(profile.get("goal", 2000)),
                step=250
            )

            wake_default = dt_time.fromisoformat(
                profile.get("wake", "07:00")
            )

            bed_default = dt_time.fromisoformat(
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
                "Displayed while the app is open. "
                "It does not send notifications when the app is closed."
            )

            mins = int(interval.split()[0])

            start = (
                datetime.combine(
                    date.today(),
                    dt_time.fromisoformat(profile.get("wake", "07:00"))
                )
                + timedelta(minutes=mins)
            )

            end = datetime.combine(
                date.today(),
                dt_time.fromisoformat(profile.get("bedtime", "22:00"))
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
