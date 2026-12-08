# **WaterBuddy — Droppy Edition 💧**

## **About the Project**

WaterBuddy is a hydration-tracking application designed to help users build a simple and consistent water-drinking habit. It includes a personalised dashboard, water intake tracking, progress monitoring, achievements and settings.

## **to Run the App**
CLICK HERE-
https://watterbuddy-tanayjaiswal.streamlit.app/

## **Features**

- **Login and Account Creation:** Users can create an account and log in.
- **Droppy Mascot:** Supports the WaterBuddy mascot through `droppy.png`.
- **Introduction Video:** Supports an intro video through `waterbuddy_intro.mp4`.
- **Dashboard:** Displays daily water intake and goal progress.
- **Quick Add:** Allows users to add 150 ml, 250 ml, 350 ml or 500 ml with one click.
- **Custom Water Entries:** Users can enter their own water consumption.
- **Bottle Progress:** Displays progress towards the daily tracking goal.
- **Water History:** Shows previously recorded water entries.
- **CSV Export:** Allows users to download their water history.
- **Streak Tracking:** Tracks consecutive days of recorded water intake.
- **Achievements:** Includes badges for completing milestones.
- **Settings:** Allows users to customise their daily tracking goal, wake-up time and bedtime.
- **Reminder Schedule:** Displays an in-app reminder schedule based on user settings.

## **Technologies Used**

- Python
- Streamlit
- SQLite
- Pandas
- HTML and CSS

## **Important Notes**

- This version uses a local SQLite database named `waterbuddy.db`.
- Account information, settings and water entries are stored on the computer running the application.
- The local SQLite database is intended for a single-computer demonstration. It is not a shared cloud database for multiple devices.
- The reminder schedule is displayed inside the application. It does not send push notifications when the application is closed.
- WaterBuddy is a hydration habit tracker, not a medical tool. It does not calculate medical fluid requirements.

## **Project Files**

| File                   | Purpose                               |
| ---------------------- | ------------------------------------- |
| `app.py`               | Main application code                 |
| `requirements.txt`     | Required Python libraries             |
| `waterbuddy.db`        | Local database, created automatically |
| `droppy.png`           | Optional Droppy mascot image          |
| `waterbuddy_intro.mp4` | Optional introduction video           |
| `README.md`            | Project documentation                 |

**WaterBuddy — Small sips, steady habits. 💧
