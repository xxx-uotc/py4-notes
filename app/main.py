"""FastAPI application: HTML pages for the Notes service."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import crud
from app.db import SessionLocal, get_db, init_db
from app.models import Note

BASE_DIR = Path(__file__).resolve().parent
DEMO_NOTES = [
    ("Welcome", "This is your first note. Edit or delete it freely."),
    ("Shopping list", "Milk, bread, coffee and notebooks."),
    ("Ideas", "Keep every idea in one place and search it later."),
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create tables and demo notes when the service starts."""
    if os.environ.get("TESTING") != "1":
        init_db()
        db = SessionLocal()
        try:
            if not db.query(Note).count():
                db.add_all(
                    Note(title=title, text=text)
                    for title, text in DEMO_NOTES
                )
                db.commit()
        finally:
            db.close()
    yield


app = FastAPI(title="Notes", lifespan=lifespan)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount(
    "/static", StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


def page_context(request: Request, **extra):
    """Context shared by every template."""
    return {"request": request, **extra}


def not_found(request: Request, message: str = "Not found"):
    """Render the 404 page with a specific message."""
    return templates.TemplateResponse(
        request, "404.html",
        page_context(request, message=message),
        status_code=404,
    )


@app.get("/", include_in_schema=False)
def home() -> RedirectResponse:
    return RedirectResponse(url="/notes", status_code=303)


@app.get("/notes", include_in_schema=False)
def notes_page(
    request: Request, q: str = "", db: Session = Depends(get_db)
):
    return templates.TemplateResponse(
        request, "notes.html",
        page_context(request, notes=crud.list_notes(db, q), query=q),
    )


@app.get("/notes/new", include_in_schema=False)
def note_new_page(request: Request):
    return templates.TemplateResponse(
        request, "note_form.html", page_context(request, note=None)
    )


@app.post("/notes/new", include_in_schema=False)
def note_create(
    request: Request,
    title: str = Form(...),
    text: str = Form(""),
    db: Session = Depends(get_db),
):
    title = title.strip()
    if not title:
        return templates.TemplateResponse(
            request, "note_form.html",
            page_context(
                request, note=None, error="Title is required.",
                title=title, text=text,
            ),
            status_code=422,
        )
    note = crud.create_note(db, title, text)
    return RedirectResponse(url=f"/notes/{note.id}", status_code=303)


@app.get("/notes/{note_id}", include_in_schema=False)
def note_detail(
    request: Request, note_id: int, db: Session = Depends(get_db)
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    return templates.TemplateResponse(
        request, "note.html", page_context(request, note=note)
    )


@app.get("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_page(
    request: Request, note_id: int, db: Session = Depends(get_db)
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    return templates.TemplateResponse(
        request, "note_form.html", page_context(request, note=note)
    )


@app.post("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_submit(
    request: Request,
    note_id: int,
    title: str = Form(...),
    text: str = Form(""),
    db: Session = Depends(get_db),
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    title = title.strip()
    if not title:
        return templates.TemplateResponse(
            request, "note_form.html",
            page_context(request, note=note, error="Title is required."),
            status_code=422,
        )
    crud.update_note(db, note, title, text)
    return RedirectResponse(url=f"/notes/{note_id}", status_code=303)


@app.post("/notes/{note_id}/delete", include_in_schema=False)
def note_delete(
    note_id: int, db: Session = Depends(get_db)
) -> RedirectResponse:
    note = crud.get_note(db, note_id)
    if note is not None:
        crud.delete_note(db, note)
    return RedirectResponse(url="/notes", status_code=303)
