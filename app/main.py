"""FastAPI application: HTML pages for notebooks and notes."""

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
from app.models import Notebook

BASE_DIR = Path(__file__).resolve().parent
DEMO_DATA = [
    (
        "Personal",
        [
            ("Welcome", "This is your first note. Edit or delete it freely."),
            ("Shopping list", "Milk, bread, coffee and notebooks."),
        ],
    ),
    (
        "Study",
        [("Ideas", "Keep every idea in one place and search it later.")],
    ),
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create tables and demo data when the service starts."""
    if os.environ.get("TESTING") != "1":
        init_db()
        db = SessionLocal()
        try:
            if not db.query(Notebook).count():
                for name, notes in DEMO_DATA:
                    nb = crud.create_notebook(db, name)
                    for title, text in notes:
                        crud.create_note(db, title, text, nb.id)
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


def with_notebooks(request: Request, db: Session, **extra):
    """Add the notebook list used by navigation, filters and forms."""
    return page_context(
        request, notebooks=crud.list_notebooks(db), **extra
    )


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


@app.get("/notebooks", include_in_schema=False)
def notebooks_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request, "notebooks.html", with_notebooks(request, db)
    )


@app.post("/notebooks", include_in_schema=False)
def notebook_create(
    request: Request,
    name: str = Form(...),
    db: Session = Depends(get_db),
):
    name = name.strip()
    if not name:
        return templates.TemplateResponse(
            request, "notebooks.html",
            with_notebooks(request, db, error="Name is required."),
            status_code=422,
        )
    crud.create_notebook(db, name)
    return RedirectResponse(url="/notebooks", status_code=303)


@app.post("/notebooks/{notebook_id}/rename", include_in_schema=False)
def notebook_rename(
    request: Request,
    notebook_id: int,
    name: str = Form(...),
    db: Session = Depends(get_db),
):
    nb = crud.get_notebook(db, notebook_id)
    if nb is None:
        return not_found(request, "That notebook does not exist.")
    name = name.strip()
    if not name:
        return templates.TemplateResponse(
            request, "notebooks.html",
            with_notebooks(request, db, error="Name is required."),
            status_code=422,
        )
    crud.rename_notebook(db, nb, name)
    return RedirectResponse(url="/notebooks", status_code=303)


@app.post("/notebooks/{notebook_id}/delete", include_in_schema=False)
def notebook_delete(
    request: Request,
    notebook_id: int,
    db: Session = Depends(get_db),
):
    nb = crud.get_notebook(db, notebook_id)
    if nb is None:
        return not_found(request, "That notebook does not exist.")
    crud.delete_notebook(db, nb)
    return RedirectResponse(url="/notebooks", status_code=303)


@app.get("/notes", include_in_schema=False)
def notes_page(
    request: Request,
    q: str = "",
    notebook_id: int | None = None,
    db: Session = Depends(get_db),
):
    return templates.TemplateResponse(
        request, "notes.html",
        with_notebooks(
            request, db,
            notes=crud.list_notes(db, q, notebook_id),
            query=q,
            notebook_id=notebook_id,
        ),
    )


@app.get("/notes/new", include_in_schema=False)
def note_new_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request, "note_form.html",
        with_notebooks(request, db, note=None),
    )


@app.post("/notes/new", include_in_schema=False)
def note_create(
    request: Request,
    title: str = Form(...),
    text: str = Form(""),
    notebook_id: int = Form(...),
    db: Session = Depends(get_db),
):
    title = title.strip()
    nb = crud.get_notebook(db, notebook_id)
    if not title or nb is None:
        return templates.TemplateResponse(
            request, "note_form.html",
            with_notebooks(
                request, db, note=None,
                error="A title and a valid notebook are required.",
                title=title, text=text, selected=notebook_id,
            ),
            status_code=422,
        )
    note = crud.create_note(db, title, text, notebook_id)
    return RedirectResponse(url=f"/notes/{note.id}", status_code=303)


@app.get("/notes/{note_id}", include_in_schema=False)
def note_detail(
    request: Request, note_id: int, db: Session = Depends(get_db)
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    return templates.TemplateResponse(
        request, "note.html", with_notebooks(request, db, note=note)
    )


@app.get("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_page(
    request: Request, note_id: int, db: Session = Depends(get_db)
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    return templates.TemplateResponse(
        request, "note_form.html",
        with_notebooks(request, db, note=note),
    )


@app.post("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_submit(
    request: Request,
    note_id: int,
    title: str = Form(...),
    text: str = Form(""),
    notebook_id: int = Form(...),
    db: Session = Depends(get_db),
):
    note = crud.get_note(db, note_id)
    if note is None:
        return not_found(request, "That note does not exist.")
    title = title.strip()
    nb = crud.get_notebook(db, notebook_id)
    if not title or nb is None:
        return templates.TemplateResponse(
            request, "note_form.html",
            with_notebooks(
                request, db, note=note,
                error="A title and a valid notebook are required.",
            ),
            status_code=422,
        )
    crud.update_note(db, note, title, text, notebook_id)
    return RedirectResponse(url=f"/notes/{note_id}", status_code=303)


@app.post("/notes/{note_id}/delete", include_in_schema=False)
def note_delete(
    note_id: int, db: Session = Depends(get_db)
) -> RedirectResponse:
    note = crud.get_note(db, note_id)
    if note is not None:
        crud.delete_note(db, note)
    return RedirectResponse(url="/notes", status_code=303)
