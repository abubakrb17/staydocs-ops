from io import BytesIO
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, app, get_db, seed_database

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        seed_database(db)


client = TestClient(app)


def test_create_edit_and_persist_document():
    create_res = client.post(
        "/api/documents",
        headers={"X-User-Id": "1"},
        json={
            "title": "Poolside Safety SOP",
            "department": "Concierge",
            "content": "<h1>Pool Hours</h1><p>Open <strong>07:00–22:00</strong>.</p>",
        },
    )
    assert create_res.status_code == 201
    doc_id = create_res.json()["id"]

    update_res = client.put(
        f"/api/documents/{doc_id}",
        headers={"X-User-Id": "1"},
        json={"title": "Poolside & Spa Safety SOP"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Poolside & Spa Safety SOP"

    fetch_res = client.get(f"/api/documents/{doc_id}", headers={"X-User-Id": "1"})
    assert fetch_res.status_code == 200
    assert "<strong>07:00–22:00</strong>" in fetch_res.json()["content"]


def test_import_markdown_docx_and_reject_invalid_extension():
    md_bytes = b"# Breakfast Buffet Prep\n- Check allergen labels\n- Refill espresso beans"
    md_res = client.post(
        "/api/documents/import",
        headers={"X-User-Id": "4"},
        data={"department": "F&B"},
        files={"file": ("breakfast_prep.md", md_bytes, "text/markdown")},
    )
    assert md_res.status_code == 201
    assert "<h1>Breakfast Buffet Prep</h1>" in md_res.json()["content"]
    assert "<li>Check allergen labels</li>" in md_res.json()["content"]

    docx_obj = DocxDocument()
    docx_obj.add_heading("Linen Inventory Protocol", level=1)
    p = docx_obj.add_paragraph()
    run = p.add_run("Count bathrobes before 14:00.")
    run.bold = True
    buf = BytesIO()
    docx_obj.save(buf)

    docx_res = client.post(
        "/api/documents/import",
        headers={"X-User-Id": "3"},
        data={"department": "Housekeeping"},
        files={
            "file": (
                "linen_protocol.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_res.status_code == 201
    assert "<h1>Linen Inventory Protocol</h1>" in docx_res.json()["content"]
    assert "<strong>Count bathrobes before 14:00.</strong>" in docx_res.json()["content"]

    bad_res = client.post(
        "/api/documents/import",
        headers={"X-User-Id": "1"},
        data={"department": "Front Office"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_res.status_code == 400


def test_sharing_and_permission_enforcement():
    res = client.post(
        "/api/documents",
        headers={"X-User-Id": "1"},
        json={"title": "Executive Rate Sheet", "department": "Revenue", "content": "<p>Confidential</p>"},
    )
    doc_id = res.json()["id"]

    # Unshared user receives 403
    assert client.get(f"/api/documents/{doc_id}", headers={"X-User-Id": "4"}).status_code == 403

    # Share as view-only
    share_res = client.post(
        f"/api/documents/{doc_id}/shares",
        headers={"X-User-Id": "1"},
        json={"user_id": 4, "permission": "view"},
    )
    assert share_res.status_code == 200

    # Read succeeds, write fails with 403
    assert client.get(f"/api/documents/{doc_id}", headers={"X-User-Id": "4"}).status_code == 200
    assert (
        client.put(
            f"/api/documents/{doc_id}",
            headers={"X-User-Id": "4"},
            json={"content": "<p>Unauthorized edit</p>"},
        ).status_code
        == 403
    )

    # Upgrade to edit -> write succeeds
    client.post(
        f"/api/documents/{doc_id}/shares",
        headers={"X-User-Id": "1"},
        json={"user_id": 4, "permission": "edit"},
    )
    assert (
        client.put(
            f"/api/documents/{doc_id}",
            headers={"X-User-Id": "4"},
            json={"content": "<p>Approved Revenue update</p>"},
        ).status_code
        == 200
    )
