# 💧 WaterBuddy — Droppy Edition

### Every drop has a purpose. Every sip makes a difference.

**WaterBuddy** is a Python-based hydration tracking web application developed using Streamlit. It is designed to help users build a consistent water-drinking habit through personalised onboarding, daily water tracking, progress monitoring and an interactive user interface.

The application features **Droppy**, a friendly water-drop mascot that guides users throughout their WaterBuddy journey.

<p align="center">

  **💧 WATERBUDDY — STAY HYDRATED, STAY CONSISTENT**

</p>

---

## 🚀 Open WaterBuddy

<p align="center">

### [💧 LAUNCH WATERBUDDY](https://watterbuddy-tanayjaiswal.streamlit.app/)

</p>

---

## 📌 About the Project

WaterBuddy focuses on making hydration tracking simple, interactive and easy to understand.

Instead of using a complicated interface, the application provides a guided setup process followed by a personalised dashboard where users can record their water intake and monitor their daily progress.

The main idea behind WaterBuddy is to make users more aware of their daily hydration habits through a simple digital tracking experience.

### Project Information

| Detail | Information |
|---|---|
| Project Name | WaterBuddy — Droppy Edition |
| Student | Tanay Jaiswal |
| Registration Number | 1000701 |
| Subject | Artificial Intelligence (AI) |
| Project | Course 2 FA2 |
| Programming Language | Python |
| Framework | Streamlit |

---

## ✨ Key Features

### 1. Six-Step Personalised Onboarding

When users open WaterBuddy, they are guided through six separate onboarding steps before entering the main application.

- **Step 1 — Personal Details:** Collects the user's name, age and gender selection.
- **Step 2 — Weight:** Allows users to select their current weight.
- **Step 3 — Height:** Collects the user's height.
- **Step 4 — Daily Routine:** Collects wake-up time, bedtime, activity level and routine information.
- **Step 5 — Health Considerations:** Provides options to indicate relevant health considerations.
- **Step 6 — Hydration Habits:** Collects information about drinking habits and reminder preferences.

Each step includes navigation controls and a progress indicator to make onboarding easier to follow.

### 2. Automatic Daily Goal Calculation

WaterBuddy calculates a general daily beverage-intake reference using the user's age group and selected gender option.

The user does not need to manually enter a daily tracking target.

The calculated value is passed to a separate goal-reveal screen.

### 3. Animated Goal Reveal

After completing onboarding, users are taken to a dedicated goal-reveal page.

- The calculated target is displayed separately from the onboarding screens.
- The number gradually increases from 1 ml to the final target.
- The animation takes approximately five seconds.
- Once the target is revealed, users can select **Start Tracking** to enter the main dashboard.

### 4. Personalised Dashboard

The dashboard acts as the main control centre of WaterBuddy.

It displays:

- Personalised welcome message.
- Daily water intake.
- Daily tracking target.
- Progress percentage.
- Visual progress indicator.
- Current tracking streak.
- Motivational messages from Droppy.

### 5. Add Water

Users can record their water consumption in millilitres.

The application provides:

- Quick-add water buttons.
- Custom water entry.
- Automatic daily total updates.
- Updated progress after adding water.

### 6. Water Intake History

The History section helps users review their recorded water entries.

It includes:

- Recorded water amounts.
- Date and time information.
- Daily entry history.
- CSV export functionality.
- Option to remove an entry.

### 7. Achievements

WaterBuddy includes achievement milestones to make tracking more engaging.

Examples include:

- First Drop.
- 10 Entries.
- 3-Day Streak.
- 7-Day Streak.
- Goal Completed.

### 8. Settings

The Settings section allows users to manage selected profile and application preferences.

It includes profile updates, routine-related settings, reminder preferences and the option to restart onboarding.

---

## 💧 Meet Droppy — The WaterBuddy Mascot

Droppy is the friendly mascot of WaterBuddy.

It is designed to make the application feel more welcoming and interactive.

Droppy communicates with users during onboarding and provides motivational messages throughout their tracking journey.

Its expressions and messages support different stages of the user experience, including:

- Welcome and onboarding.
- Progress encouragement.
- Positive feedback.
- Goal completion.

Droppy represents the central visual identity of the WaterBuddy project.

---

## 🎨 User Interface and Design

WaterBuddy uses a dark navy and aqua-blue colour scheme.

The design focuses on readability, consistency and a modern appearance.

### Design Elements

- Dark navy background.
- Cyan and aqua highlights.
- Blue gradient buttons.
- Rounded interface cards.
- Clear typography.
- Progress indicators.
- Interactive mascot elements.

The interface is designed to maintain a consistent appearance across onboarding and the main dashboard.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Web application framework |
| Pandas | Organising and exporting tracking data |
| HTML and CSS | Interface styling and visual design |
| GitHub | Source code hosting |
| Streamlit Community Cloud | Application deployment |

---

## ⚙️ How to Run the Project Locally

Follow these steps to run WaterBuddy on your computer.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/gittanay26/WaterBuddy.git
```

### Step 2 — Open the Project Folder

```bash
cd WaterBuddy
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Run the Application

```bash
streamlit run app.py
```

The application will open in your default browser.

---

## 📁 Project Structure

```text
WaterBuddy/
│
├── app.py
│
├── requirements.txt
│
└── README.md
```

---

## 🔒 Data and Application Notes

- This version does not require user login or account creation.
- The application does not use a database.
- Profile and water-tracking information are maintained using Streamlit session state.
- Data may not remain available after the application session ends or restarts.
- Reminder preferences do not represent push notifications.

---

## ⚠️ Important Health Disclaimer

WaterBuddy is a hydration habit-tracking application and is not a medical tool.

Its displayed daily target is a general beverage-intake reference estimate, not an individual medical prescription. Total water intake also includes water obtained from food.

Users with medical conditions or prescribed fluid restrictions should follow advice from a qualified healthcare professional.

---

## 🎯 Project Objectives

The main objectives of developing WaterBuddy were:

1. Apply Python programming concepts to a practical application.
2. Develop an interactive web application using Streamlit.
3. Create a structured multi-step onboarding process.
4. Implement automatic goal calculation and visual presentation.
5. Develop daily water-intake tracking functionality.
6. Create an attractive and consistent user interface.
7. Improve understanding of application development, testing and deployment.

---

## 🔮 Future Improvements

Possible future developments include:

- Persistent data storage.
- User-specific accounts, if required in a future version.
- Actual notification functionality.
- More detailed tracking analytics.
- Additional dashboard visualisations.
- Improved mobile responsiveness.

---

## 👨‍💻 Developed By

**Tanay Jaiswal**

Registration Number: **1000701**

Subject: **Artificial Intelligence (AI)**

Project: **Course 2 FA2**

### Project Links

- 💧 **Live Application:** [Open WaterBuddy](https://watterbuddy-tanayjaiswal.streamlit.app/)
- 📖 **Project README:** [View Documentation](https://github.com/gittanay26/WaterBuddy#readme)

---

<p align="center">

### 💧 WaterBuddy — Every Drop Counts!

*Built with Python, Streamlit and a little help from Droppy.*

</p>
