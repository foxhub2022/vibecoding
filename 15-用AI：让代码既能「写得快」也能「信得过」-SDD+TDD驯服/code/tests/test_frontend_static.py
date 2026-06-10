from pathlib import Path


FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def test_frontend_entrypoint_references_static_assets():
    html = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")

    assert "./styles.css" in html
    assert "./app.js" in html


def test_frontend_uses_team_scoped_todo_api():
    script = (FRONTEND_DIR / "app.js").read_text(encoding="utf-8")

    assert "/users" in script
    assert "/teams" in script
    assert "/teams/${state.selectedTeamId}/todos" in script
    assert 'request("/todos"' not in script
