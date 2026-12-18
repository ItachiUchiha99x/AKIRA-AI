"""Automated tests for AKIRA AI FastAPI backend."""
from fastapi.testclient import TestClient

from backend.main import app, repo
from backend.database import MemoryRepository
from backend.providers import is_free_openrouter_model


def _reset_temp_db(tmp_path):
    test_repo = MemoryRepository(f"sqlite:///{tmp_path / 'test_akira.db'}")
    import backend.main as main_mod
    main_mod.repo = test_repo
    return test_repo


def test_health_and_security_headers():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["creator"] == "MD Riyad Ahammed"
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"


def test_free_model_filter():
    assert is_free_openrouter_model({"pricing": {"prompt": "0", "completion": "0"}}) is True
    assert is_free_openrouter_model({"pricing": {"prompt": "0.0001", "completion": "0"}}) is False
    assert is_free_openrouter_model({}) is False


def test_memory_crud_and_usage(tmp_path):
    _reset_temp_db(tmp_path)
    client = TestClient(app)
    created = client.post(
        "/api/memory",
        json={"content": "Prefers Bangla and English explanations", "category": "language", "tags": ["bangla"], "importance": 5},
    )
    assert created.status_code == 200
    mem_id = created.json()["id"]

    listed = client.get("/api/memory?q=bangla")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    patched = client.patch(f"/api/memory/{mem_id}", json={"importance": 4})
    assert patched.status_code == 200
    assert patched.json()["importance"] == 4

    deleted = client.delete(f"/api/memory/{mem_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_safe_tools():
    client = TestClient(app)
    m = client.post("/api/tools/math", json={"expression": "sqrt(144) + 2^3"})
    assert m.status_code == 200
    assert m.json()["result"] == 20

    bad = client.post("/api/tools/math", json={"expression": "__import__('os').system('ls')"})
    assert bad.status_code == 400

    review = client.post("/api/tools/code-review", json={"code": "x = eval('1+1')\n# TODO fix", "language": "python"})
    assert review.status_code == 200
    assert len(review.json()["findings"]) >= 2

    doc = client.post("/api/tools/analyze-doc", json={"text": "AKIRA AI is an advanced assistant. আমি বাংলাও বুঝি!"})
    assert doc.status_code == 200
    assert doc.json()["words"] >= 7

    pw = client.post("/api/tools/password-audit", json={"password": "Akira!2026#SecureKey"})
    assert pw.status_code == 200
    assert pw.json()["strength"] in ("Strong", "Very Strong")
