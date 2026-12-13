# Course "Python in Industrial Environment"

## Lab #4 — Web Programming

**Author:** Xu Xiaoxuan  
**Instructor:** Kiryl Atrokhau  
**Topic:** Notes  
**Level:** satisfactory  
**Python:** 3.12 or newer

**Application:** <https://py4-notes.onrender.com>  
**Repository:** <https://github.com/xxx-uotc/py4-notes>  
**Hosting:** Render (free plan)

A small FastAPI service that keeps notes in SQLite. HTML pages are
built with Jinja2 templates and styled with a plain CSS file.

## What is implemented

- Several application modules: `models.py`, `db.py`, `crud.py` and
  `main.py`, plus `templates/` and `static/`.
- Jinja2 pages: note list with search, note detail, create/edit forms
  and a 404 page.
- A single SQLite table (`notes`). The application creates the table
  at start-up; when the database is empty three demo notes are added.
  Data survives a restart.
- Create, read, update and delete for notes, plus a search over titles
  and bodies; validation errors are shown on the form.
- `.gitignore` excluding `venv/`, `.env` and `*.db`.

## How to run locally

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000>. The SQLite file `notes.db` is
created in the project folder on the first start.

## Project structure

```
app/
  __init__.py
  main.py        FastAPI routes and start-up
  models.py      SQLAlchemy table
  db.py          engine, session factory, table creation
  crud.py        note queries and mutations
  templates/     Jinja2 pages
  static/        style.css
requirements.txt
README.md
.gitignore
```

## Configuration

| Variable | Meaning | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy URL for the database. | `sqlite:///./notes.db` |
| `TESTING` | Set to `1` to skip start-up database creation. | unset |

## Deployment

The service is hosted on Render (free plan) with these commands:

| Field | Value |
| --- | --- |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

The free instance sleeps when idle, so the first request may take
about 50 seconds. Its disk is not persistent: each new deploy starts
with a fresh database and the demo notes are inserted again.

## Git and commits

The repository is public and the default branch is `main`. Each
change is committed with a meaningful message — check the history
with `git log --oneline`.

`venv/`, `__pycache__/`, `.pytest_cache/`, `.env` and `*.db` are never
committed.
