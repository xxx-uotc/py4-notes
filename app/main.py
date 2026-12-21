"""FastAPI application: HTML pages, account handling and the JSON API.

The site and /api share one signed session cookie, so a request made
from /docs works right after logging in on the website.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app import auth, crud, schemas
from app.db import get_db, init_db
from app.models import User
from app.seed import seed_demo
from app.security import session_secret

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def timeago(value: datetime) -> str:
    """Format a datetime as a friendly relative time for the pages."""
    seconds = max(0, int((datetime.now() - value).total_seconds()))
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    days = hours // 24
    if days < 30:
        return f"{days} day{'s' if days != 1 else ''} ago"
    return value.strftime("%b %d, %Y")


templates.env.filters["timeago"] = timeago


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create the tables and demo data once when the service starts."""
    if os.environ.get("TESTING") != "1":
        init_db()
        seed_demo()
    yield


app = FastAPI(
    title="Notes",
    description="Notebooks and notes with per-user accounts. "
               "Log in on the site, then try the API from /docs.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret(),
    session_cookie="notes_session",
    same_site="lax",
    https_only=False,
)
app.mount(
    "/static", StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


@app.exception_handler(auth.LoginRequired)
async def _redirect_to_login(
    _request: Request, _exc: auth.LoginRequired
) -> RedirectResponse:
    """Send browsers to the login page instead of returning a 401."""
    return RedirectResponse(
        url="/login", status_code=status.HTTP_303_SEE_OTHER
    )


def page_context(request: Request, user: User, **extra):
    """Build the common template context."""
    return {"request": request, "user": user, **extra}


def not_found(request: Request, user: User, message: str):
    """Render a friendly 404 page for a record that is not accessible."""
    return templates.TemplateResponse(
        request,
        "404.html",
        page_context(request, user, message=message),
        status_code=status.HTTP_404_NOT_FOUND,
    )


# --- accounts -----------------------------------------------------------

@app.get("/", include_in_schema=False)
def home(_user: User = Depends(auth.page_user)) -> RedirectResponse:
    """Send signed-in users to their notes."""
    return RedirectResponse(
        url="/notes", status_code=status.HTTP_303_SEE_OTHER
    )


@app.get("/login", include_in_schema=False)
def login_page(request: Request, db: Session = Depends(get_db)):
    """Show the login form."""
    if auth.session_user(request, db) is not None:
        return RedirectResponse(
            url="/notes", status_code=status.HTTP_303_SEE_OTHER
        )
    return templates.TemplateResponse(
        request, "login.html", {"error": None, "username": ""}
    )


@app.post("/login", include_in_schema=False)
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Check the credentials and open a session."""
    user = auth.check_login(db, username, password)
    if user is None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Wrong name or password", "username": username},
        )
    auth.log_in(request, user)
    return RedirectResponse(
        url="/notes", status_code=status.HTTP_303_SEE_OTHER
    )


@app.get("/register", include_in_schema=False)
def register_page(
    request: Request, db: Session = Depends(get_db)
):
    """Show the registration form."""
    if auth.session_user(request, db) is not None:
        return RedirectResponse(
            url="/notes", status_code=status.HTTP_303_SEE_OTHER
        )
    return templates.TemplateResponse(
        request, "register.html", {"error": None, "username": ""}
    )


@app.post("/register", include_in_schema=False)
def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Create an account and sign in, or show the validation error."""
    user, error = auth.register_user(db, username, password)
    if error is not None:
        return templates.TemplateResponse(
            request,
            "register.html",
            {"error": error, "username": username},
        )
    auth.log_in(request, user)
    return RedirectResponse(
        url="/notes", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/logout", include_in_schema=False)
def logout(request: Request) -> RedirectResponse:
    """Close the session."""
    auth.log_out(request)
    return RedirectResponse(
        url="/login", status_code=status.HTTP_303_SEE_OTHER
    )


# --- notebooks (HTML) ---------------------------------------------------

@app.get("/notebooks", include_in_schema=False)
def notebooks_page(
    request: Request,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """List the user's notebooks and offer a create form."""
    return templates.TemplateResponse(
        request,
        "notebooks.html",
        page_context(
            request, user,
            notebooks=crud.list_notebooks(db, user.id),
            error=None,
        ),
    )


@app.post("/notebooks", include_in_schema=False)
def notebook_create(
    request: Request,
    name: str = Form(...),
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Create a notebook from the HTML form."""
    name = name.strip()
    if not name or len(name) > 100:
        return templates.TemplateResponse(
            request,
            "notebooks.html",
            page_context(
                request, user,
                notebooks=crud.list_notebooks(db, user.id),
                error="Name must be 1 to 100 characters.",
            ),
        )
    crud.create_notebook(db, user.id, name)
    return RedirectResponse(
        url="/notebooks", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/notebooks/{notebook_id}/rename", include_in_schema=False)
def notebook_rename(
    request: Request,
    notebook_id: int,
    name: str = Form(...),
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Rename a notebook."""
    notebook = crud.get_notebook(db, user.id, notebook_id)
    if notebook is None:
        return not_found(request, user, "Notebook not found.")
    name = name.strip()
    if name and len(name) <= 100:
        crud.rename_notebook(db, notebook, name)
    return RedirectResponse(
        url="/notebooks", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/notebooks/{notebook_id}/delete", include_in_schema=False)
def notebook_delete(
    request: Request,
    notebook_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Delete a notebook together with all of its notes."""
    notebook = crud.get_notebook(db, user.id, notebook_id)
    if notebook is None:
        return not_found(request, user, "Notebook not found.")
    crud.delete_notebook(db, notebook)
    return RedirectResponse(
        url="/notebooks", status_code=status.HTTP_303_SEE_OTHER
    )


# --- notes (HTML) -------------------------------------------------------

@app.get("/notes", include_in_schema=False)
def notes_page(
    request: Request,
    q: str = "",
    notebook_id: int | None = None,
    favorites: str = "",
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """List notes, with search, notebook and favorites filters."""
    favorite = True if favorites else None
    return templates.TemplateResponse(
        request,
        "notes.html",
        page_context(
            request, user,
            notes=crud.list_notes(db, user.id, q, notebook_id, favorite),
            notebooks=crud.list_notebooks(db, user.id),
            q=q,
            notebook_id=notebook_id,
            favorites=bool(favorites),
        ),
    )


@app.get("/notes/new", include_in_schema=False)
def note_new_page(
    request: Request,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Show the form for a new note."""
    return templates.TemplateResponse(
        request,
        "note_form.html",
        page_context(
            request, user,
            note=None,
            notebooks=crud.list_notebooks(db, user.id),
            error=None,
        ),
    )


@app.post("/notes/new", include_in_schema=False)
def note_create(
    request: Request,
    title: str = Form(...),
    text: str = Form(""),
    notebook_id: int = Form(...),
    pinned: str = Form(""),
    favorite: str = Form(""),
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Create a note from the HTML form."""
    notebooks = crud.list_notebooks(db, user.id)
    title = title.strip()
    if not title or len(title) > 150:
        return templates.TemplateResponse(
            request,
            "note_form.html",
            page_context(
                request, user, note=None, notebooks=notebooks,
                error="Title must be 1 to 150 characters.",
            ),
        )
    try:
        payload = schemas.NoteCreate(
            title=title, text=text, notebook_id=notebook_id,
            pinned=bool(pinned), favorite=bool(favorite),
        )
    except ValueError:
        return templates.TemplateResponse(
            request,
            "note_form.html",
            page_context(
                request, user, note=None, notebooks=notebooks,
                error="Choose one of your notebooks.",
            ),
        )
    note = crud.create_note(db, user.id, payload)
    if note is None:
        return not_found(request, user, "Notebook not found.")
    return RedirectResponse(
        url=f"/notes/{note.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@app.get("/notes/{note_id}", include_in_schema=False)
def note_detail(
    request: Request,
    note_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Show one note."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    return templates.TemplateResponse(
        request,
        "note.html",
        page_context(
            request, user,
            note=note,
            notebooks=crud.list_notebooks(db, user.id),
        ),
    )


@app.get("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_page(
    request: Request,
    note_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Show the edit form."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    return templates.TemplateResponse(
        request,
        "note_form.html",
        page_context(
            request, user,
            note=note,
            notebooks=crud.list_notebooks(db, user.id),
            error=None,
        ),
    )


@app.post("/notes/{note_id}/edit", include_in_schema=False)
def note_edit_submit(
    request: Request,
    note_id: int,
    title: str = Form(...),
    text: str = Form(""),
    notebook_id: int = Form(...),
    pinned: str = Form(""),
    favorite: str = Form(""),
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Apply the edit form."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    title = title.strip()
    if not title or len(title) > 150:
        return templates.TemplateResponse(
            request,
            "note_form.html",
            page_context(
                request, user, note=note,
                notebooks=crud.list_notebooks(db, user.id),
                error="Title must be 1 to 150 characters.",
            ),
        )
    updated = crud.update_note(
        db,
        note,
        schemas.NoteUpdate(
            title=title, text=text, notebook_id=notebook_id,
            pinned=bool(pinned), favorite=bool(favorite),
        ),
    )
    if updated is None:
        return not_found(request, user, "Notebook not found.")
    return RedirectResponse(
        url=f"/notes/{note_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/notes/{note_id}/delete", include_in_schema=False)
def note_delete(
    request: Request,
    note_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Delete a note."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    crud.delete_note(db, note)
    return RedirectResponse(
        url="/notes", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/notes/{note_id}/pin", include_in_schema=False)
def note_toggle_pin(
    request: Request,
    note_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Pin or unpin a note from its detail page."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    crud.toggle_note_flag(db, note, "pinned")
    return RedirectResponse(
        url=f"/notes/{note_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@app.post("/notes/{note_id}/favorite", include_in_schema=False)
def note_toggle_favorite(
    request: Request,
    note_id: int,
    user: User = Depends(auth.page_user),
    db: Session = Depends(get_db),
):
    """Add or remove a note from the favorites."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        return not_found(request, user, "Note not found.")
    crud.toggle_note_flag(db, note, "favorite")
    return RedirectResponse(
        url=f"/notes/{note_id}", status_code=status.HTTP_303_SEE_OTHER
    )


# --- JSON API -----------------------------------------------------------

@app.get("/api/me", response_model=schemas.UserOut, tags=["api"])
def api_me(user: User = Depends(auth.api_user)):
    """Return the signed-in account."""
    return user


@app.get(
    "/api/notebooks", response_model=list[schemas.NotebookOut],
    tags=["api"],
)
def api_notebooks(
    user: User = Depends(auth.api_user), db: Session = Depends(get_db)
):
    """List the user's notebooks."""
    return crud.list_notebooks(db, user.id)


@app.post(
    "/api/notebooks", response_model=schemas.NotebookOut,
    status_code=status.HTTP_201_CREATED, tags=["api"],
)
def api_notebook_create(
    payload: schemas.NotebookCreate,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Create a notebook (201)."""
    return crud.create_notebook(db, user.id, payload.name)


@app.get(
    "/api/notebooks/{notebook_id}",
    response_model=schemas.NotebookOut, tags=["api"],
)
def api_notebook_get(
    notebook_id: int,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Get one notebook (404 when it is missing or not yours)."""
    notebook = crud.get_notebook(db, user.id, notebook_id)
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
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Rename a notebook (404 when it is missing or not yours)."""
    notebook = crud.get_notebook(db, user.id, notebook_id)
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
    notebook_id: int,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Delete a notebook and its notes (204)."""
    notebook = crud.get_notebook(db, user.id, notebook_id)
    if notebook is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    crud.delete_notebook(db, notebook)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get(
    "/api/notes", response_model=list[schemas.NoteOut], tags=["api"],
)
def api_notes(
    q: str = "",
    notebook_id: int | None = None,
    favorite: bool | None = None,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """List notes, with ?q=, ?notebook_id= and ?favorite= filters."""
    return crud.list_notes(db, user.id, q, notebook_id, favorite)


@app.post(
    "/api/notes", response_model=schemas.NoteOut,
    status_code=status.HTTP_201_CREATED, tags=["api"],
)
def api_note_create(
    payload: schemas.NoteCreate,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Create a note (201, 422 on bad input, 404 for a foreign notebook)."""
    note = crud.create_note(db, user.id, payload)
    if note is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return note


@app.get(
    "/api/notes/{note_id}", response_model=schemas.NoteOut, tags=["api"],
)
def api_note_get(
    note_id: int,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Get one note (404 when it is missing or not yours)."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.patch(
    "/api/notes/{note_id}", response_model=schemas.NoteOut, tags=["api"],
)
def api_note_patch(
    note_id: int,
    payload: schemas.NoteUpdate,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Partially update a note (404 / 422)."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    updated = crud.update_note(db, note, payload)
    if updated is None:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return updated


@app.delete(
    "/api/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT, tags=["api"],
)
def api_note_delete(
    note_id: int,
    user: User = Depends(auth.api_user),
    db: Session = Depends(get_db),
):
    """Delete a note (204)."""
    note = crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    crud.delete_note(db, note)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
