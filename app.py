
import streamlit as st
import time
import textwrap
import pandas as pd
from pathlib import Path
from datetime import datetime, date, time as dt_time, timedelta

# ============================================================
# WATERBUDDY — DARK AQUA EDITION
# ============================================================

BASE_PATH = Path(__file__).resolve().parent

st.set_page_config(
    page_title="WaterBuddy | Hydration Companion",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================
# THEME
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --bg:#061827;
    --panel:#0c2b40;
    --panel2:#10364d;
    --border:#1c5971;
    --text:#e8f7ff;
    --muted:#a9c5d6;
    --cyan:#20c9df;
    --blue:#428bff;
}

.stApp {
    background:
    radial-gradient(ellipse at 12% 0%,rgba(12,104,133,.30),transparent 42%),
    radial-gradient(ellipse at 88% 18%,rgba(34,91,157,.24),transparent 36%),
    linear-gradient(135deg,#041521,#082238 52%,#0a2b3d);
    color:var(--text);
}

.block-container {
    max-width:1180px;
    padding-top:25px;
    padding-bottom:50px;
}

html,body,[class*="css"] {
    font-family:'DM Sans',sans-serif;
}

h1,h2,h3,h4 {
    font-family:'Manrope',sans-serif;
    color:#c5f5ff!important;
}

p,label,.stMarkdown {
    color:var(--muted);
}

.brand {
    font-family:'Manrope',sans-serif;
    font-size:2.2rem;
    font-weight:800;
    color:#f0fbff;
}

.brand span {color:#20c9df;}

.tagline {
    color:#a9c5d6;
    font-size:15px;
}

div.stButton>button,
div.stFormSubmitButton>button {
    background:linear-gradient(95deg,#08aeca,#367fe9);
    color:white;
    border:1px solid rgba(126,235,255,.25);
    border-radius:13px;
    min-height:46px;
    font-weight:800;
    transition:.2s;
}

div.stButton>button:hover,
div.stFormSubmitButton>button:hover {
    color:white;
    border:1px solid #65e8fa;
    transform:translateY(-2px);
    box-shadow:0 6px 22px rgba(18,190,218,.18);
}

div[data-baseweb="input"] input,
div[data-baseweb="select"]>div,
div[data-baseweb="textarea"] textarea {
    background:#0b293d!important;
    color:#effaff!important;
    border:1px solid #24566f!important;
    border-radius:12px!important;
}

div[data-baseweb="select"] svg {
    color:#c2f4ff!important;
}

div[data-testid="stMetric"] {
    background:linear-gradient(145deg,#0f354b,#09273a);
    border:1px solid #1b5872;
    border-radius:18px;
    padding:17px;
}

div[data-testid="stMetricLabel"] {color:#a7c7d8!important;}
div[data-testid="stMetricValue"] {color:#f0fbff!important;}

.wb-card,.fact-card,.dial-wrap {
    background:linear-gradient(145deg,#0f354b,#09273a);
    border:1px solid #1b5872;
    border-radius:20px;
    padding:22px;
    margin:12px 0 18px;
    box-shadow:0 8px 25px rgba(0,0,0,.18);
}

.eyebrow {
    color:#46d9e8;
    font-weight:800;
    font-size:12px;
    letter-spacing:1.5px;
}

.muted {color:#b4cfde;line-height:1.55;}

.dial-label {
    color:#9fc3d6;
    font-size:13px;
    letter-spacing:2px;
    font-weight:800;
}

.dial-number {color:#527c96;font-size:20px;line-height:1.8;}
.dial-selected {color:#55e2f0;font-size:36px;font-weight:800;}
.dial-unit {font-size:14px;color:#a6c5d5;}

div[data-testid="stProgressBar"]>div {
    background:#163b52;
    border-radius:20px;
}
div[data-testid="stProgressBar"]>div>div {
    background:linear-gradient(90deg,#08b9d0,#367fe9);
}

div[data-testid="stAlert"] {
    background:#10364d!important;
    border:1px solid #28647c!important;
    color:#e8f7ff!important;
}
div[data-testid="stAlert"] p {color:#e8f7ff!important;}

hr {border-color:#1c4b62;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)


# ============================================================
# HTML RENDERING
# ============================================================

def render_html(content):
    st.markdown(
        textwrap.dedent(content).strip(),
        unsafe_allow_html=True
    )


# ============================================================
# SESSION STATE — NO DATABASE
# ============================================================

DEFAULTS = {
    "page": "onboarding",
    "step": 0,
    "profile": {},
    "water_logs": [],
    "goal_animation_done": False,
    "dial_weight": 30,
    "dial_height": 60,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

profile = st.session_state.profile


# ============================================================
# GOAL CALCULATION
# General beverage-intake reference estimates
# ============================================================

def calculate_goal(age, gender):
    """
    Approximate beverage-intake reference values based on
    National Academies Adequate Intake guidance.

    These are general population estimates, not individual
    medical prescriptions. Food also contributes to total water.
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
# COMMON COMPONENTS
# ============================================================

def header():
    render_html("""
    <div style="text-align:center;margin-bottom:20px">
        <div class="brand">💧 Water<span>Buddy</span></div>
        <div class="tagline">
            Every drop has a purpose. Every sip makes a difference.
        </div>
    </div>
    """)


def mascot(filename="1.png", message="Hello! I'm Droppy.", emoji="💧"):
    left, right = st.columns([1, 3], vertical_alignment="center")

    with left:
        image_path = BASE_PATH / filename

        if image_path.is_file():
            st.image(str(image_path), use_container_width=True)
        else:
            st.markdown(
                "<div style='font-size:75px;text-align:center'>💧</div>",
                unsafe_allow_html=True
            )

    with right:
        render_html(f"""
        <div class="wb-card">
            <div class="eyebrow">DROPPY SAYS</div>
            <div style="font-size:21px;font-weight:800;color:#e8f7ff">
                {emoji} {message}
            </div>
        </div>
        """)


def fact(title, message):
    render_html(f"""
    <div class="fact-card">
        <div class="eyebrow">✨ A LITTLE HYDRATION NOTE</div>
        <h3 style="margin-top:8px">{title}</h3>
        <div class="muted">{message}</div>
    </div>
    """)


def dial(label, key, options, default_index=0, unit=""):
    state_key = "dial_" + key

    if state_key not in st.session_state:
        st.session_state[state_key] = default_index

    idx = max(0, min(
        int(st.session_state[state_key]),
        len(options) - 1
    ))

    selected = options[idx]
    above = options[idx - 1] if idx > 0 else ""
    below = options[idx + 1] if idx < len(options) - 1 else ""

    render_html(f"""
    <div class="dial-wrap">
        <div class="dial-label">{label}</div>
        <div class="dial-number">{above}</div>
        <div class="dial-selected">
            {selected} <span class="dial-unit">{unit}</span>
        </div>
        <div class="dial-number">{below}</div>
    </div>
    """)

    a, b, c = st.columns([1, 1, 1])

    with a:
        prev = st.button(
            "↑",
            key=key+"_prev",
            disabled=idx == 0,
            use_container_width=True
        )

    with b:
        st.caption("SELECT VALUE")

    with c:
        nxt = st.button(
            "↓",
            key=key+"_next",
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


def today_total():
    today = date.today().isoformat()

    return sum(
        item["amount"]
        for item in st.session_state.water_logs
        if item["date"] == today
    )


def add_water(amount):
    st.session_state.water_logs.append({
        "amount": int(amount),
        "time": datetime.now().strftime("%I:%M %p"),
        "date": date.today().isoformat()
    })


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


def bottle(pct):
    pct = max(0, min(100, int(pct)))

    render_html(f"""
    <div class="wb-card" style="display:flex;align-items:center;gap:25px">
        <div style="
            width:85px;height:155px;
            border:4px solid #54cfe1;
            border-radius:18px 18px 24px 24px;
            position:relative;overflow:hidden;
            background:#092538;flex-shrink:0">

            <div style="
                position:absolute;bottom:0;left:0;
                width:100%;height:{pct}%;
                background:linear-gradient(0deg,#1689c9,#43dce7)">
            </div>

            <div style="
                position:absolute;top:44%;width:100%;
                text-align:center;color:#fff;font-weight:900">
                {pct}%
            </div>
        </div>

        <div>
            <div class="eyebrow">TODAY'S PROGRESS</div>
            <div style="font-size:42px;font-weight:900;color:#e8f7ff">
                {pct}%
            </div>
            <div class="muted">Your water tracking progress</div>
        </div>
    </div>
    """)


def navigation():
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
                type="primary" if st.session_state.page == key else "secondary"
            ):
                st.session_state.page = key
                st.rerun()


# ============================================================
# HEADER
# ============================================================

header()


# ============================================================
# ONBOARDING — SIX DISTINCT STEPS
# ============================================================

if st.session_state.page == "onboarding":

    step = st.session_state.step

    st.progress(
        (step + 1) / 6,
        text=f"Profile setup · Step {step + 1} of 6"
    )

    # STEP 1 — PERSONAL DETAILS

    if step == 0:
        st.header("Let's get to know you")

        mascot(
            "1.png",
            "Hi! I'm Droppy. Let's set up your WaterBuddy profile.",
            "👋"
        )

        age = st.number_input(
            "Your age in years",
            min_value=1,
            max_value=100,
            value=int(profile.get("age", 17)),
            key="onboard_age"
        )

        gender = st.selectbox(
            "Select gender",
            ["Male", "Female", "Prefer not to say"],
            index=(
                ["Male", "Female", "Prefer not to say"].index(
                    profile.get("gender", "Prefer not to say")
                )
            ),
            key="onboard_gender"
        )

        name = st.text_input(
            "What should we call you?",
            value=profile.get("name", ""),
            key="onboard_name"
        )

        if st.button("CONTINUE →", use_container_width=True):
            if not name.strip():
                st.error("Please enter your name.")
            else:
                profile.update(
                    age=int(age),
                    gender=gender,
                    name=name.strip()
                )
                st.session_state.profile = profile
                st.session_state.step = 1
                st.rerun()

        fact(
            "Every person is different",
            "Your profile helps personalise the app experience."
        )

    # STEP 2 — WEIGHT

    elif step == 1:
        st.header("Your current weight")
        mascot("6.png", "Thanks! Let's add the next detail.")

        weight = dial(
            "WEIGHT",
            "weight",
            list(range(20, 201)),
            30,
            "kg"
        )

        a, b = st.columns(2)

        with a:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 0
                st.rerun()

        with b:
            if st.button("CONTINUE →", use_container_width=True):
                profile["weight"] = weight
                st.session_state.profile = profile
                st.session_state.step = 2
                st.rerun()

    # STEP 3 — HEIGHT

    elif step == 2:
        st.header("Your current height")
        mascot("2.png", "You're doing great!")

        height = dial(
            "HEIGHT",
            "height",
            list(range(100, 221)),
            60,
            "cm"
        )

        a, b = st.columns(2)

        with a:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 1
                st.rerun()

        with b:
            if st.button("CONTINUE →", use_container_width=True):
                profile["height"] = height
                st.session_state.profile = profile
                st.session_state.step = 3
                st.rerun()

    # STEP 4 — DAILY ROUTINE

    elif step == 3:
        st.header("Your daily routine")
        mascot("4.png", "Let's understand your daily schedule.")

        wake = st.time_input(
            "Wake-up time",
            value=dt_time(7, 0),
            key="onboard_wake"
        )

        bedtime = st.time_input(
            "Bedtime",
            value=dt_time(22, 0),
            key="onboard_bedtime"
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

        a, b = st.columns(2)

        with a:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 2
                st.rerun()

        with b:
            if st.button("CONTINUE →", use_container_width=True):
                profile.update(
                    wake=str(wake),
                    bedtime=str(bedtime),
                    activity=activity,
                    routine=routine
                )
                st.session_state.profile = profile
                st.session_state.step = 4
                st.rerun()

    # STEP 5 — HEALTH CONSIDERATIONS

    elif step == 4:
        st.header("Health considerations")
        mascot("3.png", "Your wellbeing comes first.")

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

        a, b = st.columns(2)

        with a:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 3
                st.rerun()

        with b:
            if st.button("CONTINUE →", use_container_width=True):
                profile["health"] = health
                st.session_state.profile = profile
                st.session_state.step = 5
                st.rerun()

    # STEP 6 — HABITS AND REMINDERS

    elif step == 5:
        st.header("Your hydration habits")
        mascot("5.png", "Almost there! Let's prepare your goal.")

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
            ["30 minutes", "45 minutes", "60 minutes", "90 minutes"]
        )

        st.info(
            "Your tracking goal is calculated automatically from "
            "a general age-based hydration reference. No manual goal entry."
        )

        a, b = st.columns(2)

        with a:
            if st.button("← BACK", use_container_width=True):
                st.session_state.step = 4
                st.rerun()

        with b:
            if st.button(
                "CALCULATE MY WATER GOAL →",
                use_container_width=True
            ):
                profile.update(
                    habit=habit,
                    reminders=reminders,
                    interval=interval
                )

                profile["goal"] = calculate_goal(
                    int(profile["age"]),
                    profile["gender"]
                )

                st.session_state.profile = profile
                st.session_state.page = "goal_reveal"
                st.session_state.goal_animation_done = False
                st.rerun()


# ============================================================
# SEPARATE GOAL REVEAL PAGE — 5 SECONDS
# ============================================================

elif st.session_state.page == "goal_reveal":

    goal = int(profile.get("goal", 2000))

    render_html("""
    <div style="text-align:center;padding:25px 0 10px">
        <div style="color:#46d9e8;font-size:13px;font-weight:800;letter-spacing:3px">
            WATERBUDDY GOAL REVEAL
        </div>
        <h1 style="font-size:36px">Your daily water goal</h1>
        <p style="color:#a9c5d6">
            Your goal has been calculated automatically.
        </p>
    </div>
    """)

    mascot(
        "5.png",
        "Ready? Let's reveal your daily tracking goal!",
        "✨"
    )

    number_box = st.empty()
    progress_box = st.empty()

    def display_goal(value, final=False):
        label = "🎉 GOAL REVEALED!" if final else "CALCULATING YOUR GOAL"
        border = "2px solid #35cadd" if final else "1px solid #245e77"

        html = f"""
        <div style="
            text-align:center;
            background:linear-gradient(145deg,#10384f,#0a293d);
            border:{border};
            border-radius:26px;
            padding:36px 15px;
            box-shadow:0 12px 35px rgba(0,0,0,.25)">

            <div style="color:#9fc7d9;font-size:13px;font-weight:800;letter-spacing:2px">
                YOUR DAILY TRACKING GOAL
            </div>

            <div style="font-size:clamp(48px,8vw,78px);font-weight:900;color:#58e2ef;line-height:1.4">
                {value:,}<span style="font-size:25px;color:#b8d5e2"> ml</span>
            </div>

            <div style="color:#54dce9;font-weight:800;font-size:16px">
                {label}
            </div>
        </div>
        """

        number_box.markdown(
            textwrap.dedent(html),
            unsafe_allow_html=True
        )

    if not st.session_state.goal_animation_done:

        duration = 5.0
        start = time.perf_counter()
        last_value = -1

        while True:
            elapsed = time.perf_counter() - start
            progress = min(elapsed / duration, 1.0)
            value = max(1, int(goal * progress))

            if value != last_value or progress >= 1:
                display_goal(value)
                progress_box.progress(progress)
                last_value = value

            if progress >= 1:
                break

            time.sleep(0.04)

        display_goal(goal, True)
        progress_box.progress(1.0)
        st.session_state.goal_animation_done = True

    else:
        display_goal(goal, True)
        progress_box.progress(1.0)

    st.caption(
        "This is a general beverage-intake reference estimate, "
        "not a medical prescription. Food also contributes to total water intake."
    )

    mascot(
        "5.png",
        f"Your estimated reference is {goal:,} ml. Let's get started!",
        "🎉"
    )

    if st.button("💧 START TRACKING →", use_container_width=True):
        st.session_state.page = "dashboard"
        st.rerun()


# ============================================================
# MAIN APP
# ============================================================

else:

    navigation()

    goal = int(profile.get("goal", 2000))
    total = today_total()
    percent = round(total / goal * 100) if goal else 0

    # --------------------------------------------------------
    # HOME DASHBOARD
    # --------------------------------------------------------

    if st.session_state.page == "dashboard":

        st.title(f"Good morning, {profile.get('name', 'there')}!")

        if total >= goal:
            mascot("5.png", "You completed today's tracking target!", "🎉")
        elif total >= goal * .75:
            mascot("5.png", "You're getting close. Keep your routine comfortable!", "🌟")
        elif total >= goal * .5:
            mascot("6.png", "You're halfway through your tracking target!", "👍")
        elif total > 0:
            mascot("4.png", "Nice start! Every logged sip counts.", "😊")
        else:
            mascot("1.png", "Welcome back! Let's make today a fresh start.", "👋")

        a, b, c = st.columns(3)
        a.metric("Water logged today", f"{total:,} ml")
        b.metric("Daily tracking goal", f"{goal:,} ml")
        c.metric("Current streak", f"{current_streak()} days")

        bottle(percent)

        if total >= goal:
            st.success("🎉 Today's tracking target completed!")

        st.subheader("Quick add")

        cols = st.columns(4)

        for col, amount in zip(cols, [150, 250, 350, 500]):
            with col:
                if st.button(f"+ {amount} ml", use_container_width=True):
                    add_water(amount)
                    st.rerun()

        st.subheader("Today's entries")

        today_logs = [
            item for item in st.session_state.water_logs
            if item["date"] == date.today().isoformat()
        ]

        if today_logs:
            for item in reversed(today_logs[-8:]):
                render_html(f"""
                <div class="wb-card" style="padding:13px 18px">
                    <b>💧 {item['amount']} ml</b>
                    <span style="float:right;color:#9bb8c9">{item['time']}</span>
                </div>
                """)
        else:
            st.info("No entries yet. Add your first drink when ready.")

    # --------------------------------------------------------
    # ADD WATER
    # --------------------------------------------------------

    elif st.session_state.page == "add":

        st.title("Add water")
        mascot("6.png", "Log the water you actually drank.", "💧")

        with st.form("add_water_form"):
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

        cols = st.columns(4)

        for col, amount in zip(cols, [150, 250, 350, 500]):
            with col:
                if st.button(
                    f"+ {amount} ml",
                    key=f"add_{amount}",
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
                list(options)
            )

            if st.button("DELETE SELECTED ENTRY"):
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

        cols = st.columns(2)

        for i, (icon, title, unlocked) in enumerate(badges):
            with cols[i % 2]:
                render_html(f"""
                <div class="wb-card">
                    <div style="font-size:32px">{icon}</div>
                    <b>{title}</b>
                    <p style="color:#58dbe8;font-weight:800">
                        {"UNLOCKED" if unlocked else "LOCKED"}
                    </p>
                </div>
                """)

    # --------------------------------------------------------
    # SETTINGS
    # --------------------------------------------------------

    elif st.session_state.page == "settings":

        st.title("Settings")
        mascot("1.png", "Manage your WaterBuddy profile.")

        st.info(
            "Your displayed goal is a general reference estimate. "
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
                index=interval_options.index(current_interval)
                if current_interval in interval_options else 2
            )

            save = st.form_submit_button(
                "SAVE SETTINGS",
                use_container_width=True
            )

        if save:
            profile.update(
                name=name.strip() or profile.get("name", ""),
                wake=str(wake),
                bedtime=str(bedtime),
                reminders=reminders,
                interval=interval
            )

            st.session_state.profile = profile
            st.success("Settings saved.")
            st.rerun()

        st.divider()

        st.subheader("Restart profile")

        st.caption(
            "Restart the six onboarding screens and calculate your goal again."
        )

        if st.button("RESTART ONBOARDING", use_container_width=True):

            st.session_state.profile = {}
            st.session_state.step = 0
            st.session_state.page = "onboarding"
            st.session_state.goal_animation_done = False

            # Keep water history when restarting the profile.
            for key in ["dial_weight", "dial_height"]:
                if key in st.session_state:
                    del st.session_state[key]

            st.rerun()

    st.divider()
    st.caption("WaterBuddy · Your hydration habit companion")
