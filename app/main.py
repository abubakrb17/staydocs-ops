from contextlib import asynccontextmanager
import html
import os
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Literal, Optional

import bleach
import markdown as md_lib
from docx import Document as DocxDocument
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

# ---------------------------------------------------------------------------
# Database Setup (SQLite locally, Psycopg 3 Postgres via DATABASE_URL in prod)
# ---------------------------------------------------------------------------
RAW_DB_URL = os.getenv("DATABASE_URL", "sqlite:///./staydocs.db")
if RAW_DB_URL.startswith("postgres://"):
    RAW_DB_URL = "postgresql+psycopg://" + RAW_DB_URL[len("postgres://"):]
elif RAW_DB_URL.startswith("postgresql://") and "+psycopg" not in RAW_DB_URL:
    RAW_DB_URL = "postgresql+psycopg://" + RAW_DB_URL[len("postgresql://"):]

connect_args = {"check_same_thread": False} if RAW_DB_URL.startswith("sqlite") else {}
engine = create_engine(RAW_DB_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

ALLOWED_TAGS = [
    "p", "br", "strong", "b", "em", "i", "u",
    "h1", "h2", "h3", "ul", "ol", "li", "blockquote", "code", "pre",
]
ALLOWED_EXTENSIONS = {".txt", ".md", ".docx"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


def sanitize_html(raw_html: str) -> str:
    cleaned = bleach.clean(raw_html or "", tags=ALLOWED_TAGS, attributes={}, strip=True)
    return cleaned.strip() or "<p></p>"


# ---------------------------------------------------------------------------
# ORM Models
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    role_title = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    department = Column(String(80), nullable=False, default="Front Office")
    content = Column(Text, nullable=False, default="<p></p>")
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    source_filename = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    owner = relationship("User")
    shares = relationship("DocumentShare", back_populates="document", cascade="all, delete-orphan")


class DocumentShare(Base):
    __tablename__ = "document_shares"
    __table_args__ = (UniqueConstraint("document_id", "user_id", name="uq_doc_user_share"),)

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    permission = Column(String(20), nullable=False, default="edit")  # "view" or "edit"

    document = relationship("Document", back_populates="shares")
    user = relationship("User")


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    role_title: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)


class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    department: str = Field(default="Front Office", max_length=80)
    content: str = Field(default="<p></p>")


class DocumentUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    department: Optional[str] = Field(default=None, max_length=80)
    content: Optional[str] = None


class ShareRequest(BaseModel):
    user_id: int
    permission: Literal["view", "edit"] = "edit"


# ---------------------------------------------------------------------------
# Seeding Hospitality Demo Workspace
# ---------------------------------------------------------------------------
def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    clara = User(
        name="Clara Laurent",
        role_title="Front Office Manager",
        email="clara@grandazure-hotel.com",
    )
    marcus = User(
        name="Marcus Vance",
        role_title="Revenue & Reservations Director",
        email="marcus@grandazure-hotel.com",
    )
    sofia = User(
        name="Sofia Benali",
        role_title="Executive Housekeeper",
        email="sofia@grandazure-hotel.com",
    )
    david = User(
        name="David Mensah",
        role_title="F&B Operations Lead",
        email="david@grandazure-hotel.com",
    )
    db.add_all([clara, marcus, sofia, david])
    db.flush()

    doc1 = Document(
        title="Front Desk Shift Handover — PM to Night Audit",
        department="Front Office",
        owner_id=clara.id,
        content=sanitize_html(
            "<h1>Evening Shift Handover Log</h1>"
            "<p><strong>Occupancy Tonight:</strong> 94% (188 / 200 rooms occupied)</p>"
            "<h2>Pending Arrivals &amp; Late Check-Ins</h2>"
            "<ul>"
            "<li><strong>Suite 402 (Mr. K. Mensah):</strong> Flight delayed; arriving ~00:30. Pre-keyed at reception.</li>"
            "<li><strong>Room 218 (Corporate Group):</strong> Requires extra invoice split at checkout.</li>"
            "</ul>"
            "<h2>Operational Escalations</h2>"
            "<ol>"
            "<li>HVAC noise reported in Room 311 — maintenance scheduled for 09:00 tomorrow.</li>"
            "<li>Confirm airport transfer manifest with concierge before 02:00.</li>"
            "</ol>"
        ),
    )
    doc2 = Document(
        title="VIP Arrival & Penthouse Amenity SOP",
        department="Housekeeping",
        owner_id=sofia.id,
        content=sanitize_html(
            "<h1>VIP Tier-1 Room Readiness Standard</h1>"
            "<p>All Tier-1 VIP suites must pass supervisor inspection <u>at least 90 minutes prior</u> to ETA.</p>"
            "<h2>Checklist</h2>"
            "<ul>"
            "<li>Verify welcome letter signed by General Manager on desk.</li>"
            "<li>Place fresh citrus platter and chilled sparkling water on console.</li>"
            "<li>Set thermostat to <strong>21°C</strong> and dim entrance sconces to 60%.</li>"
            "</ul>"
        ),
    )
    doc3 = Document(
        title="Weekend Occupancy & ADR Rate Strategy Brief",
        department="Revenue",
        owner_id=marcus.id,
        content=sanitize_html(
            "<h1>Weekend Yield &amp; Channel Strategy</h1>"
            "<p>City conference demand has pushed Friday–Saturday pace 14% ahead of forecast.</p>"
            "<ul>"
            "<li>Close promotional OTA discounts for Deluxe King inventory.</li>"
            "<li>Hold <em>2-night minimum length of stay</em> on Saturday arrivals.</li>"
            "</ul>"
        ),
    )
    db.add_all([doc1, doc2, doc3])
    db.flush()

    db.add_all([
        DocumentShare(document_id=doc1.id, user_id=marcus.id, permission="edit"),
        DocumentShare(document_id=doc1.id, user_id=sofia.id, permission="view"),
        DocumentShare(document_id=doc2.id, user_id=clara.id, permission="view"),
        DocumentShare(document_id=doc3.id, user_id=clara.id, permission="edit"),
    ])
    db.commit()


# ---------------------------------------------------------------------------
# File Parsing Helpers (.txt, .md, .docx)
# ---------------------------------------------------------------------------
def parse_uploaded_file(filename: str, raw_bytes: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed formats: .txt, .md, .docx",
        )
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit.")

    if ext == ".txt":
        text = raw_bytes.decode("utf-8", errors="replace")
        paragraphs = [
            f"<p>{html.escape(line.strip())}</p>"
            for line in text.splitlines()
            if line.strip()
        ]
        return sanitize_html("".join(paragraphs))

    if ext == ".md":
        md_text = raw_bytes.decode("utf-8", errors="replace")
        rendered_html = md_lib.markdown(md_text, extensions=["extra"])
        return sanitize_html(rendered_html)

    try:
        docx_file = DocxDocument(BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid .docx archive: {exc}") from exc

    html_parts: list[str] = []
    list_buffer: list[str] = []
    list_tag: Optional[str] = None

    def flush_list() -> None:
        nonlocal list_buffer, list_tag
        if list_buffer and list_tag:
            items = "".join(f"<li>{item}</li>" for item in list_buffer)
            html_parts.append(f"<{list_tag}>{items}</{list_tag}>")
        list_buffer = []
        list_tag = None

    for para in docx_file.paragraphs:
        runs_html: list[str] = []
        for run in para.runs:
            txt = html.escape(run.text)
            if not txt:
                continue
            if run.bold:
                txt = f"<strong>{txt}</strong>"
            if run.italic:
                txt = f"<em>{txt}</em>"
            if run.underline:
                txt = f"<u>{txt}</u>"
            runs_html.append(txt)

        inner = "".join(runs_html).strip()
        if not inner:
            flush_list()
            continue

        style_name = (para.style.name or "").lower()
        if "heading 1" in style_name:
            flush_list()
            html_parts.append(f"<h1>{inner}</h1>")
        elif "heading 2" in style_name:
            flush_list()
            html_parts.append(f"<h2>{inner}</h2>")
        elif "heading 3" in style_name:
            flush_list()
            html_parts.append(f"<h3>{inner}</h3>")
        elif "list bullet" in style_name:
            if list_tag != "ul":
                flush_list()
                list_tag = "ul"
            list_buffer.append(inner)
        elif "list number" in style_name:
            if list_tag != "ol":
                flush_list()
                list_tag = "ol"
            list_buffer.append(inner)
        else:
            flush_list()
            html_parts.append(f"<p>{inner}</p>")

    flush_list()
    return sanitize_html("".join(html_parts))


# ---------------------------------------------------------------------------
# FastAPI Lifespan, App & Dependencies
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    yield


app = FastAPI(title="StayDocs — Hospitality Operations Collaborative Editor", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    x_user_id: Optional[int] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if x_user_id is None:
        user = db.query(User).order_by(User.id.asc()).first()
    else:
        user = db.query(User).filter(User.id == x_user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Active staff user not found.")
    return user


def resolve_access(doc: Document, user: User) -> Optional[str]:
    if doc.owner_id == user.id:
        return "owner"
    for share in doc.shares:
        if share.user_id == user.id:
            return share.permission
    return None


def serialize_document(doc: Document, current_user: User, include_content: bool = False) -> dict:
    access_role = resolve_access(doc, current_user)
    payload = {
        "id": doc.id,
        "title": doc.title,
        "department": doc.department,
        "owner_id": doc.owner_id,
        "owner_name": doc.owner.name,
        "owner_role": doc.owner.role_title,
        "access_role": access_role,
        "is_owner": doc.owner_id == current_user.id,
        "source_filename": doc.source_filename,
        "updated_at": doc.updated_at.isoformat(),
        "shares": [
            {
                "user_id": s.user.id,
                "user_name": s.user.name,
                "role_title": s.user.role_title,
                "permission": s.permission,
            }
            for s in doc.shares
        ],
    }
    if include_content:
        payload["content"] = doc.content
    return payload


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/users")
def list_users(db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {"id": u.id, "name": u.name, "role_title": u.role_title, "email": u.email}
        for u in users
    ]


@app.post("/api/users", status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="A staff account with this email already exists.")
    user = User(
        name=payload.name.strip(),
        role_title=payload.role_title.strip(),
        email=payload.email.strip().lower(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "name": user.name, "role_title": user.role_title, "email": user.email}


@app.get("/api/documents")
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.query(Document).order_by(Document.updated_at.desc()).all()
    owned = []
    shared = []
    for doc in docs:
        role = resolve_access(doc, current_user)
        if role == "owner":
            owned.append(serialize_document(doc, current_user, include_content=False))
        elif role in ("view", "edit"):
            shared.append(serialize_document(doc, current_user, include_content=False))
    return {"owned": owned, "shared": shared}


@app.post("/api/documents", status_code=201)
def create_document(
    payload: DocumentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Document title cannot be blank.")
    doc = Document(
        title=title,
        department=payload.department.strip() or "Front Office",
        content=sanitize_html(payload.content),
        owner_id=current_user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return serialize_document(doc, current_user, include_content=True)


@app.post("/api/documents/import", status_code=201)
async def import_document(
    file: UploadFile = File(...),
    department: str = Form(default="Front Office"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing uploaded filename.")
    raw_bytes = await file.read()
    parsed_html = parse_uploaded_file(file.filename, raw_bytes)
    stem_title = Path(file.filename).stem.replace("_", " ").replace("-", " ").strip() or "Imported SOP"

    doc = Document(
        title=stem_title[:200],
        department=department.strip() or "Front Office",
        content=parsed_html,
        owner_id=current_user.id,
        source_filename=file.filename,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return serialize_document(doc, current_user, include_content=True)


@app.get("/api/documents/{doc_id}")
def get_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if resolve_access(doc, current_user) is None:
        raise HTTPException(status_code=403, detail="You do not have access to this document.")
    return serialize_document(doc, current_user, include_content=True)


@app.put("/api/documents/{doc_id}")
def update_document(
    doc_id: int,
    payload: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    access = resolve_access(doc, current_user)
    if access not in ("owner", "edit"):
        raise HTTPException(status_code=403, detail="Read-only access: cannot edit this document.")

    if payload.title is not None:
        clean_title = payload.title.strip()
        if not clean_title:
            raise HTTPException(status_code=400, detail="Document title cannot be empty.")
        doc.title = clean_title
    if payload.department is not None:
        doc.department = payload.department.strip() or doc.department
    if payload.content is not None:
        doc.content = sanitize_html(payload.content)

    doc.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(doc)
    return serialize_document(doc, current_user, include_content=True)


@app.delete("/api/documents/{doc_id}", status_code=204)
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the document owner can delete this file.")
    db.delete(doc)
    db.commit()


@app.post("/api/documents/{doc_id}/shares")
def share_document(
    doc_id: int,
    payload: ShareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the document owner can manage sharing.")
    if payload.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Document owner already has full access.")

    target_user = db.query(User).filter(User.id == payload.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Target staff user not found.")

    existing = (
        db.query(DocumentShare)
        .filter(DocumentShare.document_id == doc.id, DocumentShare.user_id == target_user.id)
        .first()
    )
    if existing:
        existing.permission = payload.permission
    else:
        db.add(DocumentShare(document_id=doc.id, user_id=target_user.id, permission=payload.permission))

    db.commit()
    db.refresh(doc)
    return serialize_document(doc, current_user, include_content=False)


@app.delete("/api/documents/{doc_id}/shares/{target_user_id}")
def revoke_share(
    doc_id: int,
    target_user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the document owner can revoke access.")

    share = (
        db.query(DocumentShare)
        .filter(DocumentShare.document_id == doc.id, DocumentShare.user_id == target_user_id)
        .first()
    )
    if share:
        db.delete(share)
        db.commit()
    db.refresh(doc)
    return serialize_document(doc, current_user, include_content=False)


# ---------------------------------------------------------------------------
# Serve Frontend
# ---------------------------------------------------------------------------
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_index():
    return FileResponse(str(STATIC_DIR / "index.html"))
