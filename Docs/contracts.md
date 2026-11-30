# Contracts

What each tier offers the one above it. Agree on a change here **before** coding it, and update this file in the same pull request.

> **Status: FINAL.** Reviewed in BE2-01 (issue #3). Class and method names come from the guideline (sections 7 and 9). Any change needs a pull request that updates this file and is approved by the tiers it touches.
---

## 1. Data tier → Logic tier: `data/database.py`

One `Database` class. Every method uses parameterised SQL and returns plain dicts or lists of dicts (or an id or bool as noted). Owner: **Database**.

| Method (proposed) | Returns | Used by |
|-------------------|---------|---------|
| `create_user(full_name, email, student_id, phone, password_hash)` | new user id | AuthService |
| `get_user_by_email(email)` | user or `None` | AuthService |
| `get_user(user_id)` | user or `None` | all services |
| `list_users()` | list of users | Admin |
| `set_banned(user_id, is_banned)` | — | Admin |
| `list_categories()` / `list_locations()` | lists | PostService |
| `create_post(...)` | new post id | PostService |
| `get_post(post_id)` | post or `None` (full row) | services only |
| `update_post(post_id, ...)` / `delete_post(post_id)` | — | PostService |
| `set_post_status(post_id, status)` | — | PostService, RequestService |
| `search_posts(type, keyword, category_id, location_id, date_from, date_to)` | list of posts | PostService |
| `similar_posts(post_id)` | up to 5 posts (guideline 6.2) | PostService |
| `count_open_lost_posts(user_id)` | int | PostService (R11) |
| `list_posts_by_user(user_id)` | list of posts | PostService |
| `expire_posts_older_than(days)` | number expired | PostService |
| `create_request(post_id, sender_id, details, photo_path)` | new request id | RequestService |
| `get_request(request_id)` | request or `None` | RequestService |
| `request_exists(post_id, sender_id)` | bool | RequestService (R2) |
| `count_requests_since(sender_id, since)` | int | RequestService (R5) |
| `list_requests_for_post(post_id)` | list | RequestService |
| `list_requests_by_sender(sender_id)` | list | RequestService |
| `set_request_status(request_id, status, owner_note)` | — | RequestService |
| `reject_other_pending(post_id, approved_request_id)` | — | RequestService (R3) |
| `create_handover(request_id, place, meet_time)` | new handover id | RequestService |
| `get_handover(handover_id)` | handover or `None` | RequestService |
| `set_handover_ok(handover_id, side)` | — | RequestService (R7) |
| `recovery_stats()` | rows for `recovery_report.csv` | ReportService |
| `all_posts_for_export()` | rows for `posts_export.csv` (no hidden details) | ReportService |

---

## 2. Logic tier → UI tier: `logic/`

Routes call **only** these methods. Every method raises `ValidationError` (or `PermissionDeniedError`) when a rule breaks.

### Models (`logic/models.py`)

| Class | Key methods |
|-------|-------------|
| `User` | `validate()`, `is_admin()` |
| `Post` *(abstract)* | `validate()`, `to_public_dict()` *(abstract)*, `to_owner_dict()`, `days_open()` |
| `FoundPost(Post)` | `to_public_dict()` (blurred photo + label), `request_label()` → `"This is mine"` |
| `LostPost(Post)` | `to_public_dict()` (label, area, date), `request_label()` → `"I found it"` |
| `Request` | `validate()`, `approve()`, `reject(note)` |
| `Handover` | `confirm(user_id)`, `is_complete()` |

`to_public_dict()` **never** contains `hidden_details` or `photo_path` (R9).

### Services


| Service | Method | Returns | Rules | Owner |
|---------|--------|---------|-------|-------|
| `AuthService` | `register(full_name, email, student_id, phone, password)` | new `User` | R10 | Backend 1 |
| | `login(email, password)` | `User` | | |
| | `get_current_user(user_id)` | `User`, or `None` if deleted or banned | | |
| `PostService` | `create_post(user_id, type, form, photo_file)` | `(post, similar_posts)` | R8, R11 | Backend 1 |
| | `search(viewer_id, type, filters)` | list of public dicts | R9 | |
| | `get_post_for_viewer(post_id, viewer_id)` | public or owner dict | R9 | |
| | `similar_posts(post_id)` | list of public dicts (max 5) | | |
| | `update_post(post_id, user_id, form)` | updated owner dict | R8, ownership | |
| | `delete_post(post_id, user_id)` | nothing | ownership | |
| | `expire_old()` | number of posts expired | 90 days | |
| `RequestService` | `send_request(post_id, sender_id, details, photo_file)` | new request id | R1, R2, R4, R5 | Backend 2 |
| | `review_request(request_id, poster_id, approve, note, place, meet_time)` | updated request (and handover id if approved) | R3, R6 | |
| | `confirm_handover(handover_id, user_id)` | `True` if both sides confirmed, else `False` | R7 | |
| | `cancel_request(request_id, sender_id)` | nothing | ownership | |
| `ReportService` | `recovery_summary()` | list of rows | | Backend 2 |
| | `export_csv(report_name)` | file path | R9 | |

### Check order in `send_request()` (guideline 7.4)

1. Post exists and is `open`: *"This post is no longer open"*
2. R1: *"You cannot send a request on your own post"*
3. R2: *"You already sent a request for this post"*
4. R5: *"Daily request limit reached (3 per day)"*
5. R4: *"Describe the item in more detail (colour + a unique mark)"*

---

## 3. UI tier: routes → templates

Every template also receives `current_user` (or `None`) and the flashed messages from `base.html`.

| Route | Template | Variables passed (proposed) | Route owner / Template owner |
|-------|----------|-----------------------------|------------------------------|
| `GET/POST /login` | `auth/login.html` | `form` (kept values) | Backend 1 / Frontend 1 |
| `GET/POST /register` | `auth/register.html` | `form`, `errors` | Backend 1 / Frontend 1 |
| `GET /browse?type=found\|lost` | `posts/browse.html` | `posts` (public dicts), `type`, `filters`, `categories`, `locations` | Backend 1 / Frontend 1 |
| `GET /posts/<id>` | `posts/detail.html` | `post` (public dict), `request_label`, `already_requested` | Backend 1 / Frontend 1 |
| `POST /posts/<id>/request` | → redirect | — | Backend 2 |
| `GET/POST /posts/new` | `posts/new.html` | `form`, `categories`, `locations`, `similar_posts` (after save) | Backend 1 / Frontend 2 |
| `GET/POST /posts/<id>/edit` | `posts/edit.html` | `post` (owner dict), `categories`, `locations` | Backend 1 / Frontend 2 |
| `POST /posts/<id>/delete` | → redirect | — | Backend 1 |
| `GET /my/posts` | `posts/mine.html` | `posts` (owner dicts with `pending_count`) | Backend 1 / Frontend 2 |
| `GET /my/posts/<id>/requests` | `requests/review.html` | `post` (owner dict), `requests` | Backend 2 / Frontend 2 |
| `GET /my/requests` | `requests/mine.html` | `requests` (each with its `post` public dict and `handover`) | Backend 2 / Frontend 1 |
| `POST /handovers/<id>/confirm` | → redirect | — | Backend 2 |
| `GET /admin` | `admin/dashboard.html` | `stats`, `users`, `posts` | Backend 2 / Frontend 2 |
| `GET /admin/reports/recovery.csv` | CSV download | — | Backend 2 |
| `GET /admin/reports/posts.csv` | CSV download | — | Backend 2 |

### Shared macros

**`templates/partials/macros.html`** (Frontend 1)

| Macro | Input | Owner |
|-------|-------|-------|
| `post_card(post)` | a public dict | Frontend 1 |
| `status_chip(status)` | a post or request status string | Frontend 1 |

**`templates/partials/forms.html`** (Frontend 2)

| Macro | Input | Owner |
|-------|-------|-------|
| `field(name, label, value, error)` | input name, label text, kept value, error text shown under the field | Frontend 2 |
| `select(name, label, options, selected, error)` | list of options (categories or locations), selected id, error text | Frontend 2 |
| `secret_box(name, label, value, error)` | the hidden-details box, with the privacy hint | Frontend 2 |
### Flash categories

`info` → Info toast · `warning` → Warning toast · `error` → Error toast
