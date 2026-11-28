# Refind

> A campus lost-and-found web app that replaces faculty WhatsApp/Telegram groups with private, verified requests. Finders and owners can both post, and the identifying details stay hidden until the other person proves a match.

<!-- TODO (Frontend 1): add a screenshot of the Browse page -->
<!-- ![Browse page](Docs/screenshots/browse.png) -->

*IS Course Final Project · Python · 3-tier · SQLite*

---

## Features

- **Found and lost posts.** Any student can post an item they found or an item they lost.
- **Two layers per post.** Every signed-in user sees the public card (category, title, blurred photo, general area, date). Only the poster and admins see the hidden details (colour, brand, contents, distinctive marks).
- **Server-side photo blurring.** The clear photo stays private and only a blurred copy is shown to other users.
- **Requests in both directions.**
  - On a found post the owner sends **"This is mine"** with the hidden details from memory.
  - On a lost post the finder sends **"I found it"** with a description or a private photo.
- **Poster review.** The poster compares each request with the hidden details side by side, then approves one or rejects with a note.
- **Handover confirmation.** The poster sets a meeting place and time. A post is resolved only when both people confirm.
- **Similar posts.** When a post is created, Refind lists up to 5 open posts of the opposite type in the same category from the last 14 days.
- **Search and filters.** Search by keyword, category, location and date.
- **Admin moderation.** Admins can remove posts and ban accounts.
- **CSV reports.** Admins can download a recovery report per category and a full post list.

### Status lifecycle

| Object  | Flow |
|---------|------|
| Post    | `open` → `matched` → `resolved` (or `expired` after 90 days, or `removed` by an admin) |
| Request | `pending` → `approved` or `rejected` (or `cancelled` by the requester) |

---

## Tech stack

| Layer         | Technology |
|---------------|------------|
| Language      | Python 3.11+ |
| Web framework | Flask |
| Pages         | Jinja2 templates (HTML) |
| Look          | CSS from the Refind UI Kit |
| Interaction   | A little plain JavaScript (no frameworks) |
| Database      | SQLite via the built-in `sqlite3` module |
| Images        | Pillow (Gaussian blur) |
| Security      | `werkzeug.security` (salted password hashing) |
| Reports       | `csv` module + Flask `send_file()` |

---

## How to run

```bash
# 1. Clone and enter the project
git clone https://github.com/Karim3tef/Refind.git
cd Refind

# 2. Create a virtual environment and install the requirements
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure the environment
cp .env.example .env               # then set SECRET_KEY in .env

# 4. Create the sample database
python -m data.seed

# 5. Start the app
flask --app app run
```

Open <http://127.0.0.1:5000> in your browser.

---

## Demo accounts

These are created by `python -m data.seed`.

| Role    | Email | Password |
|---------|-------|----------|
| Student (finder) | `student1@<faculty-domain>` | *TBD* |
| Student (owner)  | `student2@<faculty-domain>` | *TBD* |
| Admin            | `admin@<faculty-domain>`    | *TBD* |

> The faculty email domain (rule R10) is still an open question for the team.

---

## Tests

```bash
python -m tests.test_console
```

The 8 console tests run against a fresh temporary database and print PASS or FAIL for each test. Five of them feed bad input and expect a `ValidationError`.

| #  | Test case | Input | Expected result | Rule |
|----|-----------|-------|-----------------|------|
| T1 | Request on own post | User A posts a wallet, then sends a request on it | `ValidationError`: You cannot send a request on your own post | R1 |
| T2 | Duplicate request | User B sends two requests on the same post | Second request raises `ValidationError` | R2 |
| T3 | Second approval | Poster approves request B, then request C on the same post | Second approval raises; post status is `matched` | R3 |
| T4 | Too-short request *(bad input)* | Request text "black" | `ValidationError`: Describe the item in more detail | R4 |
| T5 | Fourth request in a day *(bad input)* | User B sends 4 requests on 4 posts | 4th request raises `ValidationError` | R5 |
| T6 | Future date *(bad input)* | Event date = tomorrow | `ValidationError`: Pick a date within the last 90 days | R8 |
| T7 | Hidden details leak *(bad input)* | User B searches found and lost posts | No result contains hidden details | R9 |
| T8 | Happy path, lost direction | Owner posts a lost wallet → finder sends "I found it" → owner approves → both confirm | Post is `resolved`; the report counts 1 resolved post | R3, R7 |

---

## Architecture

Refind is a 3-tier web app. Each tier lives in its own folders, and only the data tier talks to SQLite.

```
Browser ──HTML over HTTP──▶ UI tier      routes/ (Flask) · templates/ (Jinja) · static/ (CSS, JS)
                               │ calls service methods
                               ▼
                            Logic tier   logic/  models · 4 services · exceptions  (rules R1–R11)
                               │ Database methods only
                               ▼
                            Data tier    data/   database.py · schema.sql · refind.db · uploads/
```

### Project structure

```
Refind/
├── app.py                  Creates the Flask app and registers the routes
├── routes/                 auth, posts, requests, admin
├── templates/              base.html, partials/, auth/, posts/, requests/, admin/
├── static/                 css/refind-ui.css, js/app.js, uploads/ (blurred photos, public)
├── logic/                  exceptions, models, auth/post/request/report services
├── data/                   schema.sql, database.py, seed.py, uploads/ (clear photos, private)
├── tests/                  test_console.py
├── reports/                Generated CSV files (not committed)
└── Docs/                   Project guideline, UI kit, diagrams/
```

### Diagrams

The diagrams are in [`Docs/diagrams/`](Docs/diagrams/):

| Diagram | What it shows |
|---------|---------------|
| Use case | 2 actors (Student, Admin), 12 use cases |
| Activity | Request and handover across 3 swimlanes (UI, logic, data) |
| Sequence | `send_request()` with an alt frame for a broken rule |
| Data flow (level 1) | 2 external entities, 5 processes, 4 data stores |
| ERD *(bonus)* | 6 tables: users, categories, locations, posts, requests, handovers |
| 3-tier architecture *(bonus)* | UI, logic and data tiers |

The full design is in the [project guideline](Docs/Refind_Project_Guideline.pdf).

---

## Business rules

Every rule is enforced in the logic tier. A broken rule raises `ValidationError` (or `PermissionDeniedError`), and the user sees an Error toast unless the table says otherwise.

| ID  | Rule | Message shown to the user |
|-----|------|---------------------------|
| R1  | A user cannot send a request on their own post | You cannot send a request on your own post |
| R2  | One request per user per post, including after a rejection | You already sent a request for this post |
| R3  | Only one request per post can be approved. Approving one rejects the other pending requests and sets the post to `matched` | This post already has an approved request |
| R4  | Request details must be 20+ characters and include a colour and one distinctive detail | Describe the item in more detail (colour + a unique mark) |
| R5  | A user can send at most 3 requests in 24 hours | Daily request limit reached (3 per day) |
| R6  | Only the poster can approve or reject requests on their post | Only the poster can review this request |
| R7  | A post becomes `resolved` only when both poster and requester confirm the handover | Waiting for the other side to confirm *(Warning toast)* |
| R8  | The date found or lost cannot be in the future or more than 90 days ago | Pick a date within the last 90 days |
| R9  | Hidden details, clear photos and request photos are visible only to the poster and admins | — *(never shown)* |
| R10 | Registration needs a university email and a unique student ID | Use your university email / Student ID already registered |
| R11 | A user can have at most 3 open lost posts at a time | You already have 3 open lost posts |

---

## Team

| # | Name | Role | Responsibilities |
|---|------|------|------------------|
| 1 | *Karim Atef* | Backend 1 (team lead) | Exceptions; User/Post/FoundPost/LostPost models; AuthService, PostService; Flask app, auth and posts routes; rules R8–R11; tests T6–T8; repo owner |
| 2 | *Kerolos Sameh* | Backend 2 | Request/Handover models; RequestService, ReportService; requests and admin routes; rules R1–R7; tests T1–T5 |
| 3 | *Kareem Amr* | Frontend 1 | Base template, `post_card()` macro; Login/Register, Browse, Post page, My requests; `app.js`; README screenshots |
| 4 | *Kareem Yasser* | Frontend 2 | UI kit stylesheet; New post, Edit post, My posts, Review requests, Admin pages; 2-minute demo video |
| 5 | *Kerolos Ibrahim* | Database | Schema and constraints; `Database` class; similar-posts and report queries; seed data; diagrams |

See [CONTRIBUTING.md](CONTRIBUTING.md) for how the team works together, [Docs/contracts.md](Docs/contracts.md) for the agreed method names and page data, and [AGENTS.md](AGENTS.md) for the rules AI coding agents follow in this repo.
