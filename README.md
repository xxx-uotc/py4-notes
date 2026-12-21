# Course "Python in Industrial Environment"

## Lab #4

**Author:** Xu Xiaoxuan  
**Instructor:** Kiryl Atrokhau  
**Topic:** Notes (notebooks + notes)  
**Level:** excellent  
**Python:** 3.12 or newer

**Application:** <https://py4-notes.onrender.com>  
**Repository:** <https://github.com/xxx-uotc/py4-notes>  
**Hosting:** Render (free plan)

A small FastAPI service that keeps notes in notebooks, stored in
SQLite. HTML pages are built with Jinja2 templates and styled with a
single plain CSS file (no framework). Every account has its own private
data, and the same data is also available through a JSON API.

## What is implemented

- Several application modules: `models.py`, `db.py`, `crud.py`,
  `schemas.py`, `security.py`, `auth.py`, `seed.py` and `main.py`,
  plus `templates/`, `static/` and `tests/`.
- Three related SQLite entities: `users` → `notebooks` → `notes`.
  Deleting a notebook removes its notes as well (ORM `delete-orphan`
  cascade plus `ON DELETE CASCADE`), so no orphans remain.
- Tables are created by the application at start-up; when the database
  is empty a demo account with two notebooks and three notes is added.
  Data survives a restart.
- Registration, login and logout. Passwords are stored only as salted
  PBKDF2-HMAC-SHA256 hashes (`security.py`); the plain password is
  never written to the database.
- Every HTML page requires a session; anonymous visitors are sent to
  `/login`. The JSON API answers 401 without a session.
- **Per-user isolation**: every query is filtered by `user_id`, so a
  record belonging to another account is simply not found (404).
- A responsive two-column layout: sidebar navigation, note card grids,
  stat counters, empty states and styled forms in `static/style.css`.
  Notebooks are colour-coded in the sidebar, and dates appear as
  friendly relative times with exact timestamps on the detail page.
- Notebook pages: list, create, rename and delete.
- Note create, read, update and delete, plus a search over titles and
  bodies and a filter by notebook; validation errors are shown on the
  form.
- **Pinned and favorite notes**: pinned notes stay at the top of the
  list, favorites can be shown alone from the sidebar or the toolbar,
  and both flags can be toggled on a note's page, set in the form or
  changed through the JSON API.
- A `/api` JSON API with GET, POST, PATCH and DELETE, Pydantic request
  validation and the documented status codes; `/docs` is interactive
  and can execute every API request.
- A 46-case pytest suite covering the API, accounts, per-user
  isolation, note flags, HTML pages, persistence, presentation details,
  demo credentials and the upgrade of an older database; it uses a
  temporary database and never touches the working `notes.db`.
- `.gitignore` excluding `venv/`, `.env` and `*.db`.

## Running on your computer

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000> and register, or use the demo
account **demo / demo1234**. The SQLite file `notes.db` is created in
the project folder on the first start. To use a different demo
password, set `DEMO_PASSWORD` before starting the application.

## Project structure

```
app/
  __init__.py
  main.py        FastAPI routes, accounts, JSON API and start-up
  models.py      SQLAlchemy tables and relations
  db.py          engine, session factory, table creation
  crud.py        per-user queries and mutations
  schemas.py     Pydantic request and response models
  security.py    password hashing and session key
  auth.py        session dependencies for pages and API
  seed.py        demo account on an empty database
  templates/     base, notes, note, note_form, notebooks,
                 login, register, 404
  static/        style.css
tests/         46 pytest cases (temporary database)
requirements.txt
README.md
.gitignore
```

## Accounts and authentication

The website and `/api` share one signed session cookie: log in on the
site, then calls from `/docs` or from a script carry the same cookie.
`SessionMiddleware` signs it with `SECRET_KEY` (see Configuration).

| Page | Purpose |
| --- | --- |
| `/register` | Create an account (name 1–50 chars, password ≥ 6 chars) |
| `/login` | Open a session |
| `/logout` | Close the session (POST) |

Validation errors are displayed on the form; a wrong password or a
name that is already taken does not create an account.

## Pinned and favorite notes

Every note has two boolean flags, `pinned` and `favorite`, both `false`
by default. Pinned notes are always listed first; the Favorites link in
the sidebar (or the button in the toolbar) shows only favorites. On a
note's page, the Pin and Favorite buttons toggle them, and the new/edit
form has checkboxes for both.

The same flags are available in the API: send them in `POST /api/notes`
or `PATCH /api/notes/{id}`, and use `GET /api/notes?favorite=true` to
list only favorites. An existing SQLite database created by an earlier
version gets the two columns added automatically at start-up.

## JSON API

All API routes are grouped under the `api` tag in `/docs`
(<https://py4-notes.onrender.com/docs>), where they can be tried out
directly in the browser. HTML pages are excluded from the schema, so
the documentation shows only the API. **Every API route returns 401
when there is no session.**

| Method | Path | Result |
| --- | --- | --- |
| GET | `/api/me` | 200 — the signed-in account |
| GET | `/api/notebooks` | 200 — list of notebooks |
| POST | `/api/notebooks` | 201 — created notebook |
| GET | `/api/notebooks/{id}` | 200 / 404 |
| PATCH | `/api/notebooks/{id}` | 200 / 404 / 422 |
| DELETE | `/api/notebooks/{id}` | 204 / 404 (cascades to notes) |
| GET | `/api/notes` | 200 — list, `?q=` and `?notebook_id=` filters |
| POST | `/api/notes` | 201 / 404 (unknown notebook) / 422 |
| GET | `/api/notes/{id}` | 200 / 404 |
| PATCH | `/api/notes/{id}` | 200 / 404 / 422 |
| DELETE | `/api/notes/{id}` | 204 / 404 |

Request bodies are validated by `schemas.py`: for example
`POST /api/notes` needs `{"title": "...", "notebook_id": 1}` and an
optional `"text"`, `"pinned"` and `"favorite"`. A missing field or
an empty title returns 422 with
a JSON detail describing the error; an unknown id — or somebody
else's id — returns 404.

Example (log in first, then the cookie is reused):

```powershell
curl -c cookies.txt -X POST https://py4-notes.onrender.com/login `
  -d "username=demo&password=demo1234"
curl -b cookies.txt https://py4-notes.onrender.com/api/notebooks
```

## Testing

`tests/` contains 46 pytest cases grouped by topic: `test_api.py`
(status codes, validation, cascade delete), `test_auth.py`
(registration, password hashing, login and logout),
`test_isolation.py` (one account cannot read another's records),
`test_pages.py` (HTML pages, search and filters),
`test_persistence.py` (data survives a restart), `test_flags.py`
(pinned/favorite flags, page toggles, form checkboxes, filters and
the automatic upgrade of an older database) and `test_presentation.py`
(relative timestamps, colour-coded notebooks, confirmation prompts)
and `test_seed.py` (demo data and credentials set through the
environment).

`conftest.py` overrides the `get_db` dependency with a temporary
SQLite file and sets `TESTING=1` so start-up seeding is skipped.
`helpers.py` creates accounts and test data. The working `notes.db`
is never opened by the suite.

```powershell
venv\Scripts\activate
python -m pytest -q
```

The `curl` example above uses the demo account from "Running on your
computer"; use the password shown there when trying the commands.

## Configuration

| Variable | Meaning | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy URL for the database. | `sqlite:///./notes.db` |
| `SECRET_KEY` | Key used to sign the session cookie. | random key per start |
| `DEMO_USERNAME` | Name of the public demo account. | `demo` |
| `DEMO_PASSWORD` | Password of the public demo account. | `demo1234` |
| `TESTING` | Set to `1` to skip start-up seeding. | unset |

Secret values are set through environment variables: `SECRET_KEY`
signs the session and `DEMO_PASSWORD` chooses the demo password. The
published `demo1234` is only the public default for the demonstration
account — never use a real password on the deployed service.

Set `SECRET_KEY` to a fixed random value in production, otherwise
sessions are invalidated whenever the process restarts.

## Deployment

The service is hosted on Render (free plan) with these commands:

| Field | Value |
| --- | --- |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Environment | `SECRET_KEY` = a random secret |

The free instance sleeps when idle, so the first request may take
about 50 seconds. Its disk is not persistent: each new deploy starts
with a fresh database and the demo account is inserted again.

## Git and commits

The repository is public and the default branch is `main`. Each
change is committed with a meaningful message — check the history
with `git log --oneline`.

The app was built up step by step in nine commits from 12/13 to
12/21: the initial CRUD app, notebooks and cascade delete, the JSON
API, accounts and isolation, the pytest suite, the UI redesign,
pinned and favorite notes, the final polish, and the alignment of the
README and demo credentials with the assignment. Every commit is a
real change with the tests run before it was pushed, and Render
deploys each push automatically.

`venv/`, `__pycache__/`, `.pytest_cache/`, `.env` and `*.db` are never
committed.

## Final check

- `python -m pytest -q` — 46 passed.
- Application, Repository and Hosting links are at the top of this
  file; `/docs` documents every API route.
- Demo account: see "Running on your computer".
- `git log --oneline` shows the nine commits on `main`.
