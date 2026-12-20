"""Pydantic request and response models for the JSON API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserOut(BaseModel):
    """Public information about the signed-in account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class NotebookCreate(BaseModel):
    """Body for POST /api/notebooks."""

    name: str = Field(min_length=1, max_length=100)


class NotebookUpdate(BaseModel):
    """Body for PATCH /api/notebooks/{id}."""

    name: str | None = Field(default=None, min_length=1, max_length=100)


class NotebookOut(BaseModel):
    """A notebook as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class NoteCreate(BaseModel):
    """Body for POST /api/notes."""

    title: str = Field(min_length=1, max_length=150)
    text: str = ""
    notebook_id: int
    pinned: bool = False
    favorite: bool = False


class NoteUpdate(BaseModel):
    """Body for PATCH /api/notes/{id}; all fields are optional."""

    title: str | None = Field(default=None, min_length=1, max_length=150)
    text: str | None = None
    notebook_id: int | None = None
    pinned: bool | None = None
    favorite: bool | None = None


class NoteOut(BaseModel):
    """A note as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    text: str
    notebook_id: int
    created_at: datetime
    updated_at: datetime
    pinned: bool
    favorite: bool
