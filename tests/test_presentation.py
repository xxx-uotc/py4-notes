"""Tests for the final presentation details of the pages."""

from datetime import datetime, timedelta

from app.main import timeago
from tests.helpers import new_notebook, register


def test_timeago_scales_with_age():
    now = datetime.now()
    assert timeago(now) == "just now"
    assert timeago(now - timedelta(seconds=30)) == "just now"
    assert timeago(now - timedelta(minutes=1)) == "1 minute ago"
    assert timeago(now - timedelta(minutes=7)) == "7 minutes ago"
    assert timeago(now - timedelta(hours=2)) == "2 hours ago"
    assert timeago(now - timedelta(days=3)) == "3 days ago"
    old = now - timedelta(days=60)
    assert timeago(old) == old.strftime("%b %d, %Y")


def test_note_cards_show_relative_time(client):
    register(client)
    notebook = new_notebook(client)
    client.post(
        "/api/notes",
        json={"title": "Fresh", "notebook_id": notebook["id"]},
    )
    page = client.get("/notes")
    assert page.status_code == 200
    assert "just now" in page.text


def test_detail_page_shows_both_times(client):
    register(client)
    notebook = new_notebook(client)
    note = client.post(
        "/api/notes",
        json={"title": "Fresh", "notebook_id": notebook["id"]},
    ).json()
    page = client.get(f"/notes/{note['id']}")
    assert "Updated just now" in page.text
    assert note["updated_at"][:10] in page.text


def test_notebooks_are_colour_coded(client):
    register(client)
    new_notebook(client, "Work")
    new_notebook(client, "Ideas")
    page = client.get("/notes")
    assert 'style="background: #4f46e5"' in page.text
    assert 'style="background: #0ea5e9"' in page.text


def test_destructive_actions_ask_for_confirmation(client):
    register(client)
    new_notebook(client)
    assert "confirm(" in client.get("/notebooks").text
