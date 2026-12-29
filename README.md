# 中文课堂 · Mandarin Class Receipt

A web app for running a private Mandarin class: students check in to each lesson, the app counts the sessions and issues a tuition receipt automatically, the teacher schedules online classes with a Meet link, and can give quizzes built from the lesson material.

It was built for a small tutoring practice where attendance and payments used to be tracked by hand. The goal is to replace that with one place that both the teacher and the students can open from a phone.

Live deployment: https://mandarin-class-receipt.vercel.app

## What it does

The app has two roles, chosen when registering: **teacher** and **student**. Each role gets its own dashboard.

### Attendance and billing

- A student marks attendance for a class with a chosen teacher. The teacher can also add, edit, or delete attendance manually.
- Each student has a tuition fee set by the teacher, with one of two packet types:
  - **Session packet**: billed after every 8 classes, total = number of classes x fee per class.
  - **Monthly packet**: a fixed fee, billed once a calendar month has passed since the first unbilled class, no matter how many classes were attended. This protects the teacher's income when classes get rescheduled often.
- When a billing condition is met, a receipt is generated with the teacher's bank details, the list of class dates, and a sequential receipt number. The teacher can also force a receipt early.
- Receipts can be edited, marked as paid, cancelled (the sessions go back to unbilled), or deleted.
- The teacher can open a per-student record page with their full attendance and receipt history.

### Schedule

- The teacher creates a class schedule with a title, description, time, and a class type, and chooses which students are invited.
- **Online** classes have a Meet link. Students press Join, which opens the link and marks attendance automatically.
- **Offline** (in-person) classes have a location instead. During the class the teacher opens a roll call (点名), which shows a 4-digit code that stays valid for 10 to 60 minutes. Students in the room type the code in their app to check in. The teacher sees who is present live and can tick or untick anyone by hand. Each student gets 5 wrong tries per class every 5 minutes. A check-in is recorded as attendance, counts toward billing, and counts toward the attendance streak just like an online class.
- Schedules can be edited, duplicated, cancelled, deleted, or deleted in bulk.

### Quiz

- The teacher pastes quiz JSON produced by a chatbot from the lesson material, then assigns the quiz to all students or to chosen ones.
- Supported question types: multiple choice, multiple select (checkboxes), and sentence reorder (several valid word orders are accepted).
- The teacher can edit questions and answers, set a time limit, hide pinyin, and allow or block retakes.
- Students answer one question at a time. Grading happens on the server, and correct answers are never sent to the student's browser before they answer.
- Each attempt gets an accuracy score, an XP score, a longest streak, and a title based on the result (童生 up to 状元).
- The teacher sees per-question statistics.

### Slides (presented on screen share)

- The teacher pastes the JSON a chatbot made from the lesson, same idea as Quiz. The prompt is generated on the *New slides* page.
- Slide types: title, vocabulary, material, sentence pattern, conversation, story, multiple-choice question, fill the blank, reorder the sentence and matching. In *Automatic* mode the chatbot decides which types and how many slides the lesson needs. Pinyin and Indonesian meanings are always separate fields, so P and M hide them on every slide.
- The presenter is full screen and teacher only; students just watch the shared screen, so nothing is synced. Each tap reveals one thing: in a conversation the Indonesian line comes first (students read it in Mandarin), the next tap shows the Mandarin and pinyin; a question shows its answer on the next tap.
- Keys: arrows / Space = next or back, A = show all, P = pinyin, M = Indonesian meaning, S = read aloud, B = black screen, O = all slides, T = theme, F = full screen, ? = help. The top bar hides itself so the class does not see it.
- **Sharing with students:** *Share* on the slides list gives a deck to all students or chosen ones (they get a notification). A student opens it herself at `/slides/<id>/view`, or from *Bonus Courses*. The teacher chooses what students may see: pinyin, Indonesian meanings (Arti) and answers (questions, fill the blank, reorder, matching). Answers are off by default and can be opened later; students who already have the deck are notified.
- What is switched off is **removed on the server** (`services/slides_logic.for_student`) before the slides are sent, so it cannot be read in the browser's developer tools. For reorder the words are shuffled on the server and for matching the words and the meanings are sent as two separate lists. *Preview as student* shows exactly what students get.
- Stored in one table, `slide_deck` (created automatically on start-up, no migration). Sharing uses two more small tables, `slide_share` and `slide_share_student`.

### Reporting mistakes in the material

- A 🚩 button on the word list, the all-words popup, flashcards, games, Story time, the Speaking lessons and the slides lets anyone logged in tick what is wrong (hanzi, pinyin, meaning, explanation too short, example, question, audio) and add a note.
- Teachers open *Bonus Courses → Laporan kesalahan materi* (`/reports`), download the open reports as Markdown (all, or one HSK level), and mark them fixed.
- Stored in one table, `content_report`, created automatically on start-up on Vercel. Locally run `python migrate_new_tables.py` once.

### Pictures on slides

- Pictures are optional and meant for a few slides only. *Title*, *vocab*, *material*, *pattern*, *conversation*, *story* and *multiple choice* slides can have one: `"image": {"name": "hp-di-meja", "position": "kanan", "desc": "..."}` (position: `kanan`, `bawah`, `penuh`). Tick *Sertakan tempat gambar* on *New slides* to let the chatbot add these.
- *Slides → 🖼 Gambar*: upload many files at once (matched by file name) or add one to any other slide under *Tambah gambar ke slide lain*.
- Pictures are shrunk in the browser and stored in the table `slide_image` (created like `content_report`).

### Speaking in real life · Taiwan (HSK 1 to 4)

- Each level page has a *Speaking · Taiwan* tile: `/hsk<level>/speaking` lists 5 situations, `/hsk<level>/speaking/<id>` is the lesson (dialogue, key phrases, Taiwan vs Beijing words, accent tips, culture tips, speaking task).
- Text is Traditional (繁體) with the Simplified form next to it, pinyin follows Taiwan Mandarin. Switches: 繁體 / 简体 / 繁+简, pinyin, Indonesian, slow speed, and a practice mode that hides the Mandarin until the line is tapped.
- Sound uses the Taiwan voices of edge-tts: `/tts?q=…&v=tw-f` (female), `&v=tw-m` (male), `&r=slow`. Only these values are accepted; the normal mainland voice is unchanged and is used for the Beijing side of each Taiwan vs Beijing pair. If the server voice fails, the browser's zh-TW voice is used.
- Content lives in `app/data/speaking_tw1.json` … `speaking_tw4.json`: `{level, intro, lessons:[{id, icon, title, zh, goal, intro, dialogue:[{who, who_id, voice (f/m), tw, cn, py, id}], phrases:[{tw, cn, py, id, note}], vs:[{tw, tw_py, tw_cn?, cn, cn_py, id, note}], sound:[], culture:[], practice:[]}]}`. A missing or broken file simply shows no lessons.
- Unknown new sentences are generated by edge-tts on first play and then cached; the existing limit of new sentences per minute per IP (see `routes/tts.py`) also applies here.

### Monthly recap and WhatsApp

- From the Students tab the teacher opens a recap for any of the last six months: attendance dates, receipts issued, and what is still unpaid, as a one-page PDF (generated with ReportLab).
- On a phone, the Send button opens the share sheet with the PDF already attached, so the teacher only picks WhatsApp and the chat. Where file sharing is not available, the PDF is downloaded and a WhatsApp chat opens with the message filled in. WhatsApp does not allow a website to send files on its own without the paid Business API, so the last tap is manual.

### Paying upfront, and students without an account

- A student can be added by the teacher before she has registered (Students tab, "Student without account"). Classes, roll call and payments can be recorded for her right away, and when she registers the teacher links her records to the new account.
- "Record upfront payment" creates a receipt that is already paid, the moment the money is received. It can pay for one or more calendar months (monthly packet) or a number of sessions. Classes inside the paid period, or the next classes until the sessions run out, are covered and are not billed again; their dates are listed on the prepaid receipt, which also shows how much of it is used. When the coverage ends, normal billing continues.
- Every receipt, prepaid or not, has a printable PDF (Kwitansi) with the amount, what it covers, the method, and a PAID stamp. The teacher can open it, share it (WhatsApp share sheet on a phone), and students can download their own.

### Insights (teachers only)

- An Insights tab shows how the business is doing, with all money in rupiah: received this month compared with the same days last month, what is still unpaid and for how long, billed versus received for the last 6 months, and who owes the most.
- It also shows sessions per month, scheduled classes (online and offline) and average students per class, the busiest days and hours, students who have gone quiet for 30 days, the most consistent students, quiz averages, and the questions students miss most.
- Only teachers can open it, and each teacher only sees their own students, receipts and quizzes. The numbers are calculated when the tab is opened, so nothing extra is stored, and the page is never cached.
- Receipts keep the day they were marked paid (`paid_at`), so money received is counted in the right month. Receipts paid before that existed are counted in the month they were issued.

### Streaks and flashcards

- Students earn an attendance streak badge (勤, 恒, 毅, 卓 at 3, 5, 10, 20 classes) for attending scheduled classes in a row. A class counts as attended if the student joined it, checked in to its roll call, or submitted attendance close to the class time (from an hour before to four hours after it starts). **Missing a class resets the streak to zero** (the best streak is kept as history). A class that started less than an hour ago is not counted yet, and the student sees a reminder to attend it. Cancelled classes and classes the student was not invited to do not count. The teacher sees each student's streak in the Students tab.
- After a student finishes a quiz, the questions become flashcards (question on the front, correct answer on the back) with Got it / Still learning tracking. The teacher can preview the cards of their own quizzes.

### Accounts and interface

- Register, log in, log out, change password, delete account. Teachers can reset a student's password.
- Login can remember the user for 30 days. The login form is a normal HTML form, so the browser's password manager can save the password and autofill it on the next visit.
- Passwords are hashed with PBKDF2-SHA256. Old hashes from earlier versions are upgraded automatically on the next login.
- Failed logins are rate limited per IP address. All forms use CSRF protection.
- The whole interface switches between English and 中文 instantly, without reloading the page.
- Five themes, chosen from a dropdown on the login page (centered, text only) and in Settings: Light, Dark, **Night** (a blue dusk with stars, a moon and mountains, not plain dark), **Chinese** (bright red and cream with red lanterns, a pagoda and a red frame, plus a panda on the login page) and Chinese (dark). The choice is remembered on the device.
- The quiz pages use the same sidebar and bottom navigation as the dashboards, and page changes cross-fade instead of reloading from blank (browsers with cross-document view transitions).
- Installable as an app on a phone (PWA): home-screen icon, full-screen window, and an offline page when there is no connection. Only static files are cached, never pages or user data.
- Mobile-friendly layout with a bottom navigation bar, and times shown in WIB (UTC+7).

## Tools and technologies

| Area | What is used |
|---|---|
| Language | Python 3.11+, JavaScript (no framework), HTML, CSS |
| Web framework | Flask 3 with blueprints and an app factory |
| Database access | Flask-SQLAlchemy / SQLAlchemy 2.0 |
| Database | SQLite for local development, PostgreSQL ([Neon](https://neon.tech)) in production, through `psycopg2-binary` |
| PDF | ReportLab |
| Installable app | Web app manifest and a service worker (no framework) |
| Security | Werkzeug password hashing, Flask-WTF CSRF protection, secure session cookies |
| Templating | Jinja2 |
| Hosting | [Vercel](https://vercel.com) (Python serverless function in `api/index.py`) |
| Production server option | gunicorn |

## Project structure

```
Mandarin-Class-Receipt/
├── api/
│   └── index.py             # Vercel entry point; creates tables and adds missing columns on startup
├── app/
│   ├── __init__.py          # App factory (create_app), template helpers, blueprint registration
│   ├── config.py            # DevelopmentConfig / ProductionConfig, config_map
│   ├── models.py            # User, StudentFee, Attendance, Receipt, Schedule*, Quiz*
│   ├── routes/
│   │   ├── auth.py          # Login, register, logout, language, change/delete account
│   │   ├── student.py       # Student dashboard, mark attendance, profile
│   │   ├── teacher.py       # Teacher dashboard, fees, attendance and receipt management
│   │   ├── schedule.py      # Create / edit / cancel schedules, student join, offline roll call
│   │   ├── quiz.py          # Quiz creation, assignment, play, grading, flashcards
│   │   └── pwa.py           # Web app manifest, service worker, offline page
│   ├── services/
│   │   ├── attendance.py    # Receipt generation and billing rules
│   │   ├── quiz_logic.py    # Quiz validation, shuffling, scoring, titles
│   │   ├── streaks.py       # Attendance streaks and badge tiers
│   │   ├── recap.py         # Monthly recap data, PDF, WhatsApp message
│   │   ├── insights.py      # Revenue, class, student and quiz numbers for the Insights tab
│   │   ├── prepaid.py       # Upfront payments, students without an account, linking
│   │   ├── receipt_pdf.py   # Printable PDF for any receipt
│   │   ├── security.py      # Password hashing, login rate limiting
│   │   ├── i18n.py          # English / Chinese strings, date and currency formatting
│   │   ├── i18n_live.py     # Serves the dictionary for instant language switching
│   │   ├── ui_strings.py    # Extra UI strings for live translation
│   │   └── email_otp.py     # Email OTP helper (not connected to a route yet)
│   ├── static/
│   │   ├── css/             # main.css, quiz.css
│   │   ├── js/              # i18n-live.js, quiz-*.js, flashcards.js, recap.js, offline-class.js, prepaid.js, theme-picker.js
│   │   ├── icons/           # App icons for the home screen
│   │   └── sw.js            # Service worker
│   └── templates/
│       ├── base.html        # Shared layout, theme toggle, toast, CSRF helper
│       ├── auth/            # login, register
│       ├── student/         # dashboard
│       ├── teacher/         # dashboard
│       ├── quiz/            # teacher and student quiz pages, flashcards
│       └── partials/        # flashes, quote, receipt card, schedule cards, password toggle,
│                            # quiz shell nav, streak card
├── instance/                # Local SQLite database (created automatically, not committed)
├── migrate_db.py            # One-off migration for old SQLite databases
├── migrate_packet_type.py   # One-off migration: adds packet_type to student_fee
├── migrate_offline_class.py # One-off migration: offline class and roll call columns on schedule
├── migrate_paid_at.py       # One-off migration: receipt.paid_at for the Insights tab
├── migrate_prepaid.py       # One-off migration: prepaid receipt columns and managed students
├── migrate_attendance_override.py # One-off migration: pay_first on student_fee, schedule_absent table
├── run.py                   # Local entry point
├── requirements.txt
└── vercel.json
```

## Running locally

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the app
python run.py
```

Open http://localhost:5000. With no `DATABASE_URL` set, the app uses SQLite and creates `instance/attendance.db` automatically.

## Environment variables

| Variable | Needed | Purpose |
|---|---|---|
| `SECRET_KEY` | production | Signs sessions and CSRF tokens. Use a long random value, for example `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `DATABASE_URL` | production | PostgreSQL connection string (Neon). When missing, SQLite is used. |
| `FLASK_ENV` | optional | `development` (default) or `production` for `run.py`. |
| `HTTPS` | optional | Set to `1` to mark session cookies as secure when running outside `ProductionConfig`. |

## Deploying to Vercel

1. Push the repository to GitHub and import it in Vercel.
2. In the project settings, add `SECRET_KEY` and `DATABASE_URL` (the Neon connection string).
3. Deploy. `vercel.json` sends every request to `api/index.py`, which uses `ProductionConfig`.

On every cold start, `api/index.py` creates any missing tables and adds the `packet_type`, `custom_qty` offline class columns and `paid_at` to existing tables, so the production database does not need a manual migration step.

To run on another host with gunicorn instead:

```bash
export SECRET_KEY=...
export DATABASE_URL=...
export FLASK_ENV=production
gunicorn "run:app" --workers 2 --bind 0.0.0.0:8000
```

## Database migrations

- Production (PostgreSQL): handled automatically by `api/index.py` as described above.
- Local SQLite created by an older version: run `python migrate_db.py`, `python migrate_packet_type.py` and `python migrate_offline_class.py`, `python migrate_paid_at.py`, `python migrate_prepaid.py` and `python migrate_attendance_override.py` once. Both can be run more than once safely.

## Known limitations

- The roll call code shows that a student was told the code, not that they are physically in the room, so the teacher can still correct the list by hand.
- Login rate limiting is kept in process memory. On a serverless host it is per instance and resets on a cold start, so it slows down guessing but is not a strict limit.
- Password recovery is handled by the teacher (reset a student's password). Self-service reset by email OTP is not wired up yet, although `services/email_otp.py` exists.
- There are no automated tests yet.
