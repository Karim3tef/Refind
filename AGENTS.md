# AGENTS.md

Rules for any AI coding agent working in this repo (Claude Code, Cursor, Codex, Copilot, etc.).
Read this whole file before every task. If a rule here conflicts with a request, stop and ask.

---

## 1. The project in short

Refind is a campus lost-and-found web app for an IS course final project. Students post found or lost items. The identifying details stay hidden until the other person proves a match through a request that the poster reviews.

- **Backend:** Python 3.11+, Flask, SQLite (`sqlite3`), Pillow
- **Frontend:** Jinja2 templates, plain HTML, CSS and JS. No frameworks.
- **3 tiers, 3 folder groups:**

| Tier  | Folders | Job |
|-------|---------|-----|
| UI    | `routes/`, `templates/`, `static/`, `app.py` | Read input, call one service, render or redirect |
| Logic | `logic/` | Models, services, business rules R1–R11, exceptions |
| Data  | `data/` | The only code that talks to SQLite |

Sources of truth, in this order:
1. `Docs/Refind_Project_Guideline.pdf`: the full design (tables, rules, screens, tests)
2. `Docs/contracts.md`: method names and the data each page receives
3. `Docs/Refind UI Kit.html`: every UI component and its exact markup
4. `README.md`: the rules table R1–R11 and the tests table T1–T8

---

## 2. Architecture rules (never break these)

1. **No SQL outside `data/database.py`.** Every query is parameterised (`?` placeholders). Never build SQL with f-strings or `+`.
2. **No business rules in routes, templates or JavaScript.** All rules live in `logic/`.
3. **Routes never import `data/`.** They only call services in `logic/`.
4. **Templates never see `hidden_details`, clear photos or request photos** of a post the viewer doesn't own (R9). Pass `post.to_public_dict()`, never the raw object or row. The field must be missing from the data, not just hidden with CSS.
5. **Clear photos live in `data/uploads/`** and are served only through a route that checks the viewer is the poster or an admin. Only blurred copies go in `static/uploads/`.
6. **Every broken rule raises `ValidationError`** (or `PermissionDeniedError` for ownership) **with the exact message from the rules table** in the README. Don't reword the messages.
7. **Status values are fixed.** Post: `open`, `matched`, `resolved`, `expired`, `removed`. Request: `pending`, `approved`, `rejected`, `cancelled`. Don't add new ones.

---

## 3. Steps for every task

Follow these in order. Don't skip any.

1. **Read** `Docs/contracts.md` and the rules table (README → Business rules). Read every file you are about to change.
2. **Plan out loud.** Before writing code, list the files you will change or create and say in one line what changes in each.
3. **Change only the files the task needs.** No drive-by refactors, renames or reformatting of other code.
4. **Write or update tests** (backend tasks): every new or changed rule gets a test in `tests/test_console.py`.
5. **Run the checks** in section 7 and fix anything that fails.
6. **Summarise:** what changed, in which files, and why.
7. **Explain** the code (section 10).

If the task is unclear, or it needs something outside its files, ask before guessing.

---

## 4. How the code should look

Write code a second-year IS student could have written and can explain line by line.

- **Simplest approach that works.** Plain functions, plain classes, `if`/`for`, lists and dicts.
- **Avoid clever Python:** no metaclasses, no custom decorators, no `functools` tricks, no walrus `:=`, no nested comprehensions, no `async`, no one-liners that need a second read.
- **Short functions** that do one thing. If a function needs a comment to explain what it does, split it or rename it.
- **Clear names:** `post`, `request_count`, `hidden_details`. Never `x`, `tmp`, `data2` or `obj`.
- **Follow the style of the existing code** in the file you are editing.
- **Only the standard library plus what's in `requirements.txt`.** Ask before adding a package.

### Comments

- Short and natural, like a teammate's note. Explain *why*, not *what*.
- Use them only where the reason isn't obvious from the code.
- No banner comments, no emoji, no restating the code, no "This function is responsible for…" style essays.
- Reference rules by ID where it helps: `# R5: max 3 requests per day`.

```python
# Good
# R2 is also enforced by UNIQUE(post_id, sender_id), but we check first for a clear message
if self.db.request_exists(post_id, sender_id):
    raise ValidationError("You already sent a request for this post")

# Bad
# This block checks whether the request already exists in the database
# and raises an error if it does, ensuring data integrity.
```

---

## 5. Backend rules (Python)

- **Type hints** on every function's parameters and return value.
- **Docstrings:** one line on every public method. Add more lines only when needed.
- **Thin routes:** read the form → call **one** service method inside `try/except` → `flash()` → redirect (POST) or render (GET).
  ```python
  try:
      request_service.send_request(post_id, user_id, details)
      flash("Request sent", "info")
      return redirect(url_for("requests.mine"))
  except ValidationError as e:
      flash(str(e), "error")
      return redirect(url_for("posts.detail", post_id=post_id))
  ```
- **Flash categories:** only `info`, `warning`, `error`. They map to the UI kit toasts.
- **Every POST redirects** after success, so refreshing never resubmits the form.
- **Every page except login and register** checks the logged-in user. Admin pages also check the role.
- **Passwords:** `werkzeug.security` only (`generate_password_hash` / `check_password_hash`).
- **Uploads:** JPG and PNG only, under 5 MB, saved under a random file name.
- **Secrets:** `SECRET_KEY` and other settings come from `.env`. Never hard-code them.
- **CSRF:** every POST form carries a CSRF token and the server checks it.
- **Schema changes:** update `data/schema.sql`, `data/seed.py` and `Docs/contracts.md` in the same task.

---

## 6. Frontend rules (HTML, CSS, JS)

- **Use only UI kit classes** (`rf-*`) and CSS variables (`--blue`, `--lime`, `--coral`, `--ink`, …) from `static/css/refind-ui.css`.
  - No new colours, fonts, sizes or shadows.
  - No inline `style="…"`.
  - No page-specific `<style>` blocks.
- **Copy markup from `Docs/Refind UI Kit.html`.** Each preview there is the exact markup to use.
- **Post cards always come from the `post_card()` macro** in `templates/partials/macros.html`. Status badges always come from `status_chip()`. Never hand-write a card.
- **Every page extends `base.html`.**
- **Missing component?** Add it to `refind-ui.css` in the same style as the kit and tell the team. Never build a one-off.
- **No JS frameworks, no jQuery, no CDNs.** The only exception is the Archivo font link the kit already uses.
- **Forms work without JavaScript.** JS adds comfort only: modal, Found/Lost switch, character counter, toasts.
- **Never use `|safe`** on user text. Let Jinja escape it.
- **Found vs lost:** found uses `rf-type--found` and lost uses `rf-type--lost`. Never mix the two.
- **Status colours** (from the guideline): blue = open, amber = pending, lime = approved/matched, green = resolved, coral = rejected.
- **Use the variable names from `Docs/contracts.md`** that the route passes. If you need more data, ask the backend owner. Don't query anything yourself.
- **UI text is English**, short and friendly.

---

## 7. Testing: when a task counts as "done"

Never say "done" until **all** of these pass:

```bash
python -m tests.test_console      # every test prints PASS
flask --app app run               # starts with no errors or tracebacks
```

Then open every page the task touched in the browser and check that:
- the page loads with no errors and looks like the UI kit
- the happy path works
- one wrong input shows the right Error toast

If something fails, fix it or report it clearly. Never hide a failure or skip a test.

---

## 8. Git

- **One branch per task**, created from the latest `main`: `feature/…`, `fix/…`, `ui/…`, `db/…`, `test/…`, `docs/…`.
- **Small commits.** Start each message with the issue number, in the imperative: `#12 Add R5 daily request limit`.
- **Never push to `main`** and never force-push. Changes reach `main` only through a pull request.
- **Never commit** `.env`, `data/refind.db`, uploaded photos or `reports/*.csv`. Check `git status` before every commit.
- Only commit or push when the task owner asks you to.

---

## 9. Out of scope (don't build these)

From the guideline's scope (v1): online hosting, mobile app, in-app chat, payments, automatic smart matching with scores, notifications. If a task seems to need one of these, stop and ask.

---

## 10. Explain the code (discussion rule)

Each member must understand and defend their own code at the discussion. At the end of every task, explain what you wrote in **simple language**, in whatever language the member is using (Arabic or English):

- what each new function or class does, in 1–2 lines
- how the request flows through the tiers (route → service → database → back)
- which business rules it enforces and where
- one or two questions the instructor might ask about it, with short answers

---

## 11. Definition of done

Check every item before you hand the task back:

- [ ] Only the planned files changed
- [ ] No SQL outside `data/database.py`, and all queries are parameterised
- [ ] No business rules in routes, templates or JS
- [ ] No hidden details or clear photos reach other users' pages (R9)
- [ ] Error messages match the rules table exactly
- [ ] New or changed rules have a test, and all tests PASS
- [ ] App starts with no errors and the touched pages load
- [ ] Frontend: only `rf-*` classes, no inline styles, cards from `post_card()`, forms work without JS
- [ ] Code is simple, and comments are short and explain *why*
- [ ] `Docs/contracts.md` is updated if a method or page's data changed
- [ ] No secrets, database, uploads or reports staged
- [ ] Summary and explanation given to the member
