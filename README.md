# Course "Python in Industrial Environment"

## Lab #4 — Web Programming

**Author:** Xu Xiaoxuan  
**Instructor:** Kiryl Atrokhau  
**Topic:** Notes (notebooks + notes)  
**Level:** good  
**Python:** 3.12 or newer

**Application:** <https://py4-notes.onrender.com>  
**Repository:** <https://github.com/xxx-uotc/py4-notes>  
**Hosting:** Render (free plan)

A small FastAPI service that keeps notes in notebooks, stored in
SQLite. HTML pages are built with Jinja2 templates and styled with a
plain CSS file. The same data is also available through a JSON API.

## What is implemented

- Several application modules: `models.py`, `db.py`, `crud.py`,
  `schemas.py` and `main.py`, plus `templates/` and `static/`.
- Two related SQLite entities: `notebooks` → `notes`, a one-to-many
  relation. Deleting a notebook removes its notes as well (ORM
  `delete-orphan` cascade plus `ON DELETE CASCADE`), so no orphans
  remain.
- Tables are created by the application at start-up; when the database
  is empty two notebooks with three notes are added. Data survives a
  restart.
- Notebook pages: list, create, rename and delete.
- Note create, read, update and delete, plus a search over titles and
  bodies and a filter by notebook; validation errors are shown on the
  form.
- A `/api` JSON API with GET, POST, PATCH and DELETE, Pydantic request
  validation and the documented status codes; `/docs` is interactive
  and can execute every API request.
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
  main.py        FastAPI routes, JSON API and start-up
  models.py      SQLAlchemy tables and relations
  db.py          engine, session factory, table creation
  crud.py        notebook and note queries and mutations
  schemas.py     Pydantic request and response models
  templates/     base, notes, note, note_form, notebooks, 404
  static/        style.css
requirements.txt
README.md
.gitignore
```

## JSON API

All API routes are grouped under the `api` tag in `/docs`
(<https://py4-notes.onrender.com/docs>), where they can be tried out
directly in the browser. HTML pages are excluded from the schema, so
the documentation shows only the API.

| Method | Path | Result |
| --- | --- | --- |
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
optional `"text"`. A missing field or an empty title returns 422 with
a JSON detail describing the error; an unknown id returns 404.

Example:

```powershell
curl https://py4-notes.onrender.com/api/notebooks
curl -X POST https://py4-notes.onrender.com/api/notebooks `
  -H "Content-Type: application/json" -d '{\"name\": \"Work\"}'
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
with a fresh database and the demo notebooks are inserted again.

## Git and commits

The repository is public and the default branch is `main`. Each
change is committed with a meaningful message — check the history
with `git log --oneline`.

`venv/`, `__pycache__/`, `.pytest_cache/`, `.env` and `*.db` are never
committed.
