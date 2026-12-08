# WaterBuddy — Droppy Edition

## Run the app
1. Install Python 3.10+.
2. Keep `app.py`, `requirements.txt`, and optional `droppy.png` / `waterbuddy_intro.mp4` in one folder.
3. In VS Code terminal, run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Features
- Login and account creation
- Local SQLite storage
- Droppy mascot support (`droppy.png`)
- Optional intro video (`waterbuddy_intro.mp4`)
- Dashboard, quick-add buttons and bottle progress
- Custom water entries, history, CSV export and delete
- Streaks and achievement badges
- Personal tracking goal, wake/bed time and in-app reminder schedule

## Important
This is a school-project/local demo. SQLite data stays on the computer running the app; it is not a shared cloud database. For multi-device or Streamlit Cloud use, move authentication and data to a hosted database. The reminder schedule is shown only while the app is open; it does not send push notifications. This is a habit tracker, not a medical tool, and it does not calculate medical fluid requirements.
