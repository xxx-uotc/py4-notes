"""FastAPI application: HTML pages and a JSON API for notes."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app import crud, schemas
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


app = FastAPI(
    title="Notes",
    description="A small notebook service with HTML pages and a JSON API.",
    lifespan=lifespan,
)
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


# --- JSON API -----------------------------------------------------------

@app.get(
    "/api/notebooks", response_model=list[schemas.NotebookOut],
    tags=["api"],
)
def api_notebooks(db: Session = Depends(get_db)):
    """List all notebooks."""
    return crud.list_notebooks(db)


@app.post(
    "/api/notebooks", response_model=schemas.NotebookOut,
    status_code=status.HTTP_201_CREATED, tags=["api"],
)
def api_notebook_create(
    payload: schemas.NotebookCreate,
    db: Session = Depends(get_db),
):
    """Create a notebook (201, 422 on invalid input)."""
    return crud.create_notebook(db, payload.name)


@app.get(
    "/api/notebooks/{notebook_id}",
    response_model=schemas.NotebookOut, tags=["api"],
)
def api_notebook_get(notebook_id: int, db: Session = Depends(get_db)):
    """Get one notebook (404 when missing)."""
    notebook = crud.get_notebook(db, notebook_id)
    if notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return notebook


@app.patch(
    "/api/notebooks/{notebook_id}",
    response_model=schemas.NotebookOut, tags=["api"],
)
def api_notebook_patch(
    notebook_id: int,
    payload: schemas.NotebookUpdate,
    db: Session = Depends(get_db),
):
    """Rename a notebook (404 / 422)."""
    notebook = crud.get_notebook(db, notebook_id)
    if notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    if payload.name is None:
        return notebook
    return crud.rename_notebook(db, notebook, payload.name)


@app.delete(
    "/api/notebooks/{notebook_id}",
    status_code=status.HTTP_204_NO_CONTENT, tags=["api"],
)
def api_notebook_delete(
    notebook_id: int, db: Session = Depends(get_db)
):
    """Delete a notebook and all its notes (204)."""
    notebook = crud.get_notebook(db, notebook_id)
    if notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    crud.delete_notebook(db, notebook)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/notes", response_model=list[schemas.NoteOut], tags=["api"])
def api_notes(
    q: str = "",
    notebook_id: int | None = None,
    db: Session = Depends(get_db),
):
    """List notes with optional ?q= search and ?notebook_id= filter."""
    return crud.list_notes(db, q, notebook_id)


@app.post(
    "/api/notes", response_model=schemas.NoteOut,
    status_code=status.HTTP_201_CREATED, tags=["api"],
)
def api_note_create(
    payload: schemas.NoteCreate,
    db: Session = Depends(get_db),
):
    """Create a note (201 / 404 for a missing notebook / 422)."""
    if crud.get_notebook(db, payload.notebook_id) is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return crud.create_note(
        db, payload.title, payload.text, payload.notebook_id
    )


@app.get(
    "/api/notes/{note_id}", response_model=schemas.NoteOut, tags=["api"],
)
def api_note_get(note_id: int, db: Session = Depends(get_db)):
    """Get one note (404 when missing)."""
    note = crud.get_note(db, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.patch(
    "/api/notes/{note_id}", response_model=schemas.NoteOut, tags=["api"],
)
def api_note_patch(
    note_id: int,
    payload: schemas.NoteUpdate,
    db: Session = Depends(get_db),
):
    """Partially update a note (404 / 422)."""
    note = crud.get_note(db, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    title = note.title
    if payload.title is not None:
        title = payload.title.strip()
    text = note.text
    if payload.text is not None:
        text = payload.text
    nb_id = note.notebook_id
    if payload.notebook_id is not None:
        nb_id = payload.notebook_id
    if crud.get_notebook(db, nb_id) is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return crud.update_note(db, note, title, text, nb_id)


@app.delete(
    "/api/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT, tags=["api"],
)
def api_note_delete(note_id: int, db: Session = Depends(get_db)):
    """Delete a note (204)."""
    note = crud.get_note(db, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    crud.delete_note(db, note)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
