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

The console tests check the models and the rules without a browser. They need no database and no `.env`: every check builds a small fake database inside `tests/test_console.py`, so the suite runs before the real `Database` class is merged. The photo checks write into a temporary folder, so nothing is added to the repository.

```bash
pip install -r requirements.txt     # once
python -m tests.test_console
```

You get one line per check, then a total:

```
PASS  T1 Request on your own post is rejected (R1)
PASS  T2 Duplicate request is rejected (R2)
...
28 of 28 tests passed
```

A broken check prints `FAIL` with the reason, and the command exits with code 1, so a red suite blocks the merge.

### The 8 test cases from the guideline

| #  | Test case | Input | Expected result | Rule | Status |
|----|-----------|-------|-----------------|------|--------|
| T1 | Request on own post | User A posts a wallet, then sends a request on it | `ValidationError`: You cannot send a request on your own post | R1 | In the suite |
| T2 | Duplicate request | User B sends two requests on the same post | Second request raises `ValidationError` | R2 | In the suite |
| T3 | Second approval | Poster approves request B, then request C on the same post | Second approval raises; post status is `matched` | R3 | In the suite |
| T4 | Too-short request *(bad input)* | Request text "black" | `ValidationError`: Describe the item in more detail | R4 | In the suite |
| T5 | Fourth request in a day *(bad input)* | User B sends 4 requests on 4 posts | 4th request raises `ValidationError` | R5 | In the suite |
| T6 | Future date *(bad input)* | Event date = tomorrow | `ValidationError`: Pick a date within the last 90 days | R8 | In the suite |
| T7 | Hidden details leak *(bad input)* | User B searches found and lost posts | No result contains hidden details | R9 | Public data is checked; the search check comes with BE1-08 |
| T8 | Happy path, lost direction | Owner posts a lost wallet → finder sends "I found it" → owner approves → both confirm | Post is `resolved`; the report counts 1 resolved post | R3, R7 | Not written yet (BE1-08) |

### What each of the 28 checks does

The first column is exactly the line the suite prints.

**Accounts and login** (5)

| Check | What it checks | Rule |
|-------|----------------|------|
| Only university emails can register (R10) | Seven wrong emails (another domain, a look-alike domain, a double @, a space, empty) are rejected and no user is saved | R10 |
| Student ID and email are unique (R10) | A student ID that only differs by spaces, and an email that only differs by upper case, are both rejected | R10 |
| Wrong register fields are rejected | Blank name, blank student ID, a 3-digit phone, Arabic-Indic digits and a short password are rejected; the phone stays optional | R10 |
| Password is hashed and login works | The saved password is a hash, the right password logs in, a wrong one is refused | |
| Banned users are logged out | A banned account cannot log in and is not kept logged in | |

**Models** (7)

| Check | What it checks | Rule |
|-------|----------------|------|
| Only university emails are valid (R10) | `User.validate()` rejects the same wrong email forms | R10 |
| Wrong user fields are rejected | Missing name or student ID, and a phone that is not 11 digits | |
| Post is abstract | `Post` cannot be created on its own, only `FoundPost` or `LostPost` | |
| Wrong post fields are rejected | Empty title, and hidden details shorter than 10 characters | R9 |
| T6 Wrong event dates are rejected (R8) | Tomorrow, more than 90 days ago, and dates not written as `YYYY-MM-DD` | R8 |
| days_open() counts from the creation day | The age of a post is counted in UTC days | |
| Public data has no private fields (R9) | `to_public_dict()` has no hidden details and no clear photo | R9 |

**Requests and handovers** (10)

| Check | What it checks | Rule |
|-------|----------------|------|
| T4 Too-short request is rejected (R4) | "black" and a missing text are rejected; a full description passes | R4 |
| T1 Request on your own post is rejected (R1) | The poster cannot send a request on their own post | R1 |
| T2 Duplicate request is rejected (R2) | A second request on the same post is refused | R2 |
| T5 4th request in a day is rejected (R5) | The fourth request in 24 hours is refused | R5 |
| Nothing is saved when a send_request rule fails | A broken rule leaves no request row and no photo file behind | R1, R2, R4, R5 |
| T3 Second approval is rejected (R3) | Approving B rejects C and sets the post to `matched`; a second approval raises and creates no second handover | R3 |
| Only the poster can review a request (R6) | The sender and a third user are both refused | R6 |
| Reject stores the note | The note is saved and the post stays `open` | |
| Approve needs a place and a time | A blank place or a blank time is refused and nothing is written | |
| Handover needs both sides to confirm (R7) | One confirmation is not enough, both together complete it, a third user is refused | R7 |

**Posts and photos** (6)

| Check | What it checks | Rule |
|-------|----------------|------|
| Wrong New post forms are rejected (R8) | Missing category, location, title or date | R8 |
| 4th open lost post is rejected (R11) | A user cannot hold more than 3 open lost posts | R11 |
| Public photo is blurred and has no metadata (R9) | The public copy is blurred and the photo's metadata is removed | R9 |
| JPG, PNG and no photo are accepted | Both allowed formats, and a found post with no photo at all | |
| Wrong photos are rejected and not saved | A wrong file type or a photo over 5 MB is refused and no file is left on disk | |
| Similar posts have no hidden details (R9) | The similar-posts list is built from public data only | R9 |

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

Every rule is enforced in the logic tier. A broken rule raises `ValidationError` (or `PermissionDeniedError`, its subclass), and the user sees an Error toast unless the table says otherwise. The messages below are the exact strings the code raises, so each one can be found with a search in `logic/`. The note in brackets on R7 is the toast colour, not part of the message.

| ID  | Rule | Message shown to the user | Enforced in |
|-----|------|---------------------------|-------------|
| R1  | A user cannot send a request on their own post | You cannot send a request on your own post | `RequestService.send_request()` |
| R2  | One request per user per post, including after a rejection | You already sent a request for this post | `RequestService.send_request()`, plus `UNIQUE(post_id, sender_id)` in `data/schema.sql` |
| R3  | Only one request per post can be approved. Approving one rejects the other pending requests and sets the post to `matched` | This post already has an approved request | `RequestService.review_request()` |
| R4  | Request details must be 20+ characters and include a colour and one distinctive detail | Describe the item in more detail (colour + a unique mark) | `Request.validate()` |
| R5  | A user can send at most 3 requests in 24 hours | Daily request limit reached (3 per day) | `RequestService.send_request()` |
| R6  | Only the poster can approve or reject requests on their post | Only the poster can review this request | `RequestService.review_request()` and `RequestService.requests_for_review()` |
| R7  | A post becomes `resolved` only when both poster and requester confirm the handover | Waiting for the other side to confirm *(Warning toast)* | `RequestService.confirm_handover()` and `Handover.confirm()` |
| R8  | The date found or lost cannot be in the future or more than 90 days ago | Pick a date within the last 90 days | `Post.validate()` |
| R9  | Hidden details, clear photos and request photos are visible only to the poster and admins | — *(never shown)* | `Post.to_public_dict()` and the photo blurring in `PostService` |
| R10 | Registration needs a university email and a unique student ID | Use your university email / Student ID already registered / Email already registered | `User.validate()` and `AuthService.register()` |
| R11 | A user can have at most 3 open lost posts at a time | You already have 3 open lost posts | `PostService.create_post()` |

### Other messages a user can see

These are not numbered rules, but they are the rest of what the app says when something goes wrong:

- Sending a request: `This post is no longer open`
- Reviewing: `This request does not exist`, `This request was already reviewed`, `Enter a meeting place and time`
- Cancelling: `This request does not exist`, `Only the sender can cancel this request`, `Only a pending request can be cancelled`
- Handover: `This handover does not exist`, `Only the poster or the sender can confirm this handover`
- Forms and photos: `Enter your full name`, `Enter your student ID`, `Phone number must be 11 digits`, `Enter a title`, `Hidden details must be at least 10 characters`, `Choose found or lost`, `Choose a category`, `Choose a location`, `Upload a JPG or PNG photo under 5 MB`
- Accounts and access: `Password must be at least 8 characters`, `Passwords do not match`, `Wrong email or password`, `This account is banned`, `This form has expired. Please try again`, `Please log in first`, `Only admins can open this page`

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
