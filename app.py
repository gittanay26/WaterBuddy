import streamlit as st
import sqlite3, hashlib, hmac, secrets
from pathlib import Path
from datetime import date, datetime, time, timedelta
import pandas as pd

APP = Path(__file__).parent
DB_PATH = APP / "waterbuddy.db"
MASCOT = APP / "droppy.png"
INTRO = APP / "waterbuddy_intro.mp4"

st.set_page_config(page_title="WaterBuddy", page_icon="💧", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
.stApp{background:radial-gradient(circle at 10% 0%,#14364b,#071522 48%,#06111c);color:#f2fbff}
.block-container{max-width:1180px;padding-top:1.5rem}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
h1,h2,h3{font-family:'Manrope',sans-serif;color:#f2fbff;letter-spacing:-.03em}
div[data-testid="stMetric"]{background:#102b40;border:1px solid #28516a;border-radius:18px;padding:16px}
div[data-baseweb="input"] input,div[data-baseweb="select"]>div{background:#0d2232!important;color:white!important;border:1px solid #2a536b!important;border-radius:12px!important}
.stButton>button,.stFormSubmitButton>button{background:linear-gradient(100deg,#19b9d1,#2475c7);color:white;border:0;border-radius:13px;font-weight:700;min-height:2.7rem}
.wb-card{background:linear-gradient(145deg,#14334a,#0b1f2e);border:1px solid #28516a;border-radius:20px;padding:20px;margin-bottom:14px}
.muted{color:#9bb3c4}.eyebrow{color:#7cf0d0;font-size:.72rem;font-weight:800;letter-spacing:.14em}
.brand{font-family:Manrope,sans-serif;font-size:2rem;font-weight:800}.brand span{color:#35d6e8}
</style>
""", unsafe_allow_html=True)

def connect():
    c=sqlite3.connect(DB_PATH,check_same_thread=False); c.row_factory=sqlite3.Row; return c

def init():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,salt TEXT,hash TEXT,name TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY,goal INTEGER DEFAULT 2000,wake TEXT DEFAULT '07:00',bed TEXT DEFAULT '22:00',reminders INTEGER DEFAULT 0,interval INTEGER DEFAULT 120)""")
        c.execute("""CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY,user_id INTEGER,amount INTEGER,logged_at TEXT,day TEXT)""")
        c.commit()

def digest(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),240000).hex()

def signup(username,password,name):
    username=username.strip().lower()
    if len(username)<3:return False,"Username needs at least 3 characters."
    if len(password)<8:return False,"Password needs at least 8 characters."
    salt=secrets.token_bytes(16).hex()
    try:
        with connect() as c:
            cur=c.execute("INSERT INTO users(username,salt,hash,name) VALUES(?,?,?,?)",(username,salt,digest(password,salt),name.strip() or username))
            c.execute("INSERT INTO profiles(user_id) VALUES(?)",(cur.lastrowid,)); c.commit()
        return True,"Account created. Log in now."
    except sqlite3.IntegrityError:return False,"That username is already taken."

def login(username,password):
    with connect() as c:r=c.execute("SELECT * FROM users WHERE username=?",(username.strip().lower(),)).fetchone()
    if r and hmac.compare_digest(digest(password,r["salt"]),r["hash"]):
        return {"id":r["id"],"username":r["username"],"name":r["name"]}
    return None

def profile(uid):
    with connect() as c:r=c.execute("SELECT * FROM profiles WHERE user_id=?",(uid,)).fetchone()
    return dict(r) if r else {"goal":2000,"wake":"07:00","bed":"22:00","reminders":0,"interval":120}

def save_profile(uid,goal,wake,bed,reminders,interval):
    with connect() as c:
        c.execute("UPDATE profiles SET goal=?,wake=?,bed=?,reminders=?,interval=? WHERE user_id=?",(goal,wake,bed,int(reminders),interval,uid));c.commit()

def add(uid,amount):
    now=datetime.now()
    with connect() as c:
        c.execute("INSERT INTO logs(user_id,amount,logged_at,day) VALUES(?,?,?,?)",(uid,amount,now.isoformat(timespec="seconds"),now.date().isoformat()));c.commit()

def logs(uid,day=None):
    with connect() as c:
        if day:r=c.execute("SELECT * FROM logs WHERE user_id=? AND day=? ORDER BY logged_at DESC",(uid,day.isoformat())).fetchall()
        else:r=c.execute("SELECT * FROM logs WHERE user_id=? ORDER BY logged_at DESC",(uid,)).fetchall()
    return [dict(x) for x in r]

def streak(uid):
    days={date.fromisoformat(x["day"]) for x in logs(uid)}
    d=date.today() if date.today() in days else date.today()-timedelta(days=1)
    n=0
    while d in days:n+=1;d-=timedelta(days=1)
    return n

def mascot(mood,text):
    emoji={"welcome":"💧","wave":"👋","happy":"😊","encourage":"🌊","celebrate":"🎉"}.get(mood,"💧")
    a,b=st.columns([1,4],vertical_alignment="center")
    with a:
        if MASCOT.exists():st.image(str(MASCOT),use_container_width=True)
        else:st.markdown("<div style='font-size:4rem'>💧</div>",unsafe_allow_html=True)
    with b:st.markdown(f"<div class='wb-card'><div class='eyebrow'>DROPPY SAYS</div><h3>{emoji} {text}</h3></div>",unsafe_allow_html=True)

def bottle(pct):
    pct=max(0,min(100,int(pct)))
    st.markdown(f"""<div class='wb-card' style='display:flex;align-items:center;gap:22px'>
    <div style='width:76px;height:145px;border:4px solid #67ddeb;border-radius:18px 18px 22px 22px;position:relative;overflow:hidden;background:#071522'>
    <div style='position:absolute;bottom:0;width:100%;height:{pct}%;background:linear-gradient(#42dce7,#1689c9)'></div>
    <div style='position:absolute;top:45%;width:100%;text-align:center;font-weight:800;color:white'>{pct}%</div></div>
    <div><div class='eyebrow'>TODAY'S PROGRESS</div><div style='font-size:2.4rem;font-weight:800'>{pct}%</div><div class='muted'>Progress toward the goal you set.</div></div></div>""",unsafe_allow_html=True)

init()
if "user" not in st.session_state:st.session_state.user=None
if "page" not in st.session_state:st.session_state.page="Dashboard"

x,y=st.columns([3,1])
with x:st.markdown("<div class='brand'>💧 Water<span>Buddy</span></div><div class='muted'>Small sips. Steady habits.</div>",unsafe_allow_html=True)
with y:
    if st.session_state.user:st.markdown(f"<div style='text-align:right;padding-top:14px'>Hi, <b>{st.session_state.user['name']}</b></div>",unsafe_allow_html=True)
st.divider()

if not st.session_state.user:
    if INTRO.exists():
        with st.expander("Watch WaterBuddy intro"):st.video(str(INTRO))
    mascot("wave","Hi! I'm Droppy. Let's build a simple hydration habit.")
    t1,t2=st.tabs(["Log in","Create account"])
    with t1:
        with st.form("login"):
            u=st.text_input("Username");p=st.text_input("Password",type="password")
            go=st.form_submit_button("Log in",use_container_width=True)
        if go:
            user=login(u,p)
            if user:st.session_state.user=user;st.rerun()
            else:st.error("Username or password is incorrect.")
    with t2:
        with st.form("signup"):
            name=st.text_input("Your name");u2=st.text_input("Choose username");p2=st.text_input("Password (8+ characters)",type="password");p3=st.text_input("Confirm password",type="password")
            go2=st.form_submit_button("Create account",use_container_width=True)
        if go2:
            if p2!=p3:st.error("Passwords do not match.")
            else:
                ok,msg=signup(u2,p2,name);(st.success if ok else st.error)(msg)
    st.caption("Local demo: accounts and data are stored in waterbuddy.db on this computer. Do not use a shared/public computer.")
    st.stop()

user=st.session_state.user
pages=["Dashboard","Add Water","History","Achievements","Settings"]
cols=st.columns(len(pages))
for col,page in zip(cols,pages):
    with col:
        if st.button(page,use_container_width=True,type="primary" if st.session_state.page==page else "secondary"):
            st.session_state.page=page;st.rerun()

pr=profile(user["id"]);goal=int(pr["goal"]);today=logs(user["id"],date.today());total=sum(z["amount"] for z in today);pct=round(total/goal*100) if goal else 0
if pct>=100:mood,msg="celebrate","You reached today's goal. Amazing consistency!"
elif pct>=75:mood,msg="happy","You're getting close. Keep your comfortable pace!"
elif pct>=50:mood,msg="encourage","You're halfway there. A little progress at a time!"
elif total:mood,msg="wave","Nice start! Remember to take comfortable water breaks."
else:mood,msg="welcome","Welcome back! Let's make today a fresh start."

if st.session_state.page=="Dashboard":
    st.markdown(f"## Good day, {user['name']}!")
    mascot(mood,msg)
    a,b,c=st.columns(3);a.metric("Water logged today",f"{total:,} ml");b.metric("Daily goal",f"{goal:,} ml");c.metric("Current streak",f"{streak(user['id'])} days")
    bottle(pct)
    st.markdown("### Quick add")
    q=st.columns(4)
    for col,n in zip(q,[150,250,350,500]):
        with col:
            if st.button(f"+ {n} ml",use_container_width=True):add(user["id"],n);st.rerun()
    st.caption("Log what you actually drank. Your goal is a personal tracking setting, not medical advice.")
    st.markdown("### Today's entries")
    if today:
        for z in today[:6]:
            st.markdown(f"<div class='wb-card' style='padding:12px 16px'><b>💧 {z['amount']} ml</b><span style='float:right' class='muted'>{datetime.fromisoformat(z['logged_at']).strftime('%I:%M %p')}</span></div>",unsafe_allow_html=True)
    else:st.info("No entries yet. Add your first drink when you're ready.")

elif st.session_state.page=="Add Water":
    st.markdown("## Add water");mascot("happy","Every entry helps you understand your routine.")
    with st.form("add_form"):
        amount=st.number_input("Amount consumed (ml)",min_value=1,max_value=3000,value=250,step=50)
        save=st.form_submit_button("Add to today's progress",use_container_width=True)
    if save:add(user["id"],int(amount));st.success(f"Added {int(amount)} ml.");st.rerun()

elif st.session_state.page=="History":
    st.markdown("## Your water history");rows=logs(user["id"])
    if rows:
        df=pd.DataFrame(rows);df["Date"]=pd.to_datetime(df["day"]).dt.date;df["Time"]=df["logged_at"].apply(lambda z:datetime.fromisoformat(z).strftime("%I:%M %p"));df=df.rename(columns={"amount":"Amount (ml)"})
        st.dataframe(df[["Date","Time","Amount (ml)"]],use_container_width=True,hide_index=True)
        st.download_button("Download CSV",df[["Date","Time","Amount (ml)"]].to_csv(index=False).encode(), "waterbuddy_history.csv","text/csv")
        choices={f"{z['day']} · {z['amount']} ml · {z['id']}":z["id"] for z in rows}
        selected=st.selectbox("Select an entry to delete",list(choices))
        if st.button("Delete selected entry"):
            with connect() as c:c.execute("DELETE FROM logs WHERE id=? AND user_id=?",(choices[selected],user["id"]));c.commit()
            st.rerun()
    else:st.info("Your entries will appear here.")

elif st.session_state.page=="Achievements":
    st.markdown("## Your achievements")
    badges=[("🌱","First step",len(logs(user["id"]))>=1,"Log your first drink"),("💧","10 entries",len(logs(user["id"]))>=10,"Log 10 entries"),("🔥","3-day streak",streak(user["id"])>=3,"Log on 3 consecutive days"),("🏅","7-day streak",streak(user["id"])>=7,"Log on 7 consecutive days"),("🎯","Goal reached",total>=goal,"Reach your tracking goal today")]
    for i in range(0,len(badges),2):
        cs=st.columns(2)
        for col,item in zip(cs,badges[i:i+2]):
            emoji,title,ok,desc=item
            with col:st.markdown(f"<div class='wb-card'><div style='font-size:2rem'>{emoji}</div><b>{title}</b><div class='muted'>{desc}</div><p style='color:#7cf0d0;font-weight:800'>{'UNLOCKED' if ok else 'LOCKED'}</p></div>",unsafe_allow_html=True)

elif st.session_state.page=="Settings":
    st.markdown("## Settings");mascot("welcome","Set a goal that fits your routine. You can change it anytime.")
    st.warning("Hydration needs vary with age, activity, weather and health. This app does not calculate medical fluid needs. If you have a health condition or a fluid limit, follow advice from your parent/guardian and healthcare professional.")
    with st.form("settings"):
        newgoal=st.number_input("Your personal daily tracking goal (ml)",min_value=250,max_value=6000,value=goal,step=250)
        wake=st.time_input("Wake-up time",value=time.fromisoformat(pr["wake"]))
        bed=st.time_input("Bedtime",value=time.fromisoformat(pr["bed"]))
        reminders=st.checkbox("Show an in-app reminder schedule",value=bool(pr["reminders"]))
        interval=st.selectbox("Reminder interval (minutes)",[60,90,120,180],index=[60,90,120,180].index(pr["interval"]) if pr["interval"] in [60,90,120,180] else 2)
        save=st.form_submit_button("Save settings",use_container_width=True)
    if save:save_profile(user["id"],int(newgoal),wake.strftime("%H:%M"),bed.strftime("%H:%M"),reminders,interval);st.success("Settings saved.");st.rerun()
    if reminders:
        st.caption("This is an in-app schedule only. It cannot send notifications when the app is closed.")
        start=datetime.combine(date.today(),wake)+timedelta(minutes=interval);end=datetime.combine(date.today(),bed)
        if end<=datetime.combine(date.today(),wake):end+=timedelta(days=1)
        times=[]
        while start<end and len(times)<20:times.append(start.strftime("%I:%M %p"));start+=timedelta(minutes=interval)
        st.write(" · ".join(times) if times else "No reminder times fit this schedule.")

st.divider()
l,r=st.columns([3,1])
with l:st.caption("WaterBuddy • Your entries are stored locally in waterbuddy.db.")
with r:
    if st.button("Log out",use_container_width=True):st.session_state.user=None;st.session_state.page="Dashboard";st.rerun()

