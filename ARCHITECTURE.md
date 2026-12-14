# Architecture & Prioritization Note — StayDocs

## 1. System Overview
- **Backend (`app/main.py`)**: FastAPI REST API with SQLAlchemy ORM and Pydantic request validation.
- **Frontend (`static/index.html`)**: Self-contained HTML/CSS/JS collaborative workspace with rich-text formatting (`Bold`, `Italic`, `Underline`, `H1`–`H3`, `Body`, bulleted and numbered lists), inline document renaming, department tagging, role-based share modal, and `.md` export.
- **Persistence**: Uses SQLite locally (`staydocs.db`) and automatically switches to PostgreSQL (via Psycopg 3) whenever `DATABASE_URL` is configured. On the free-tier Render deployment without an attached external Postgres volume, SQLite persists across browser refreshes and multi-user sessions while the container is warm and automatically re-seeds demo data on cold restarts.

## 2. What Was Prioritized and Why
1. **Opinionated Domain Workflow**: Framing the editor around hotel shift handovers and departmental SOPs makes ownership, read-only vs. edit permissions, and document import immediately testable in a realistic operational context.
2. **Backend-Enforced Access Control (`owner` / `edit` / `view`)**: Rather than relying solely on disabling buttons in the browser, every `GET`, `PUT`, `DELETE`, and `/shares` route verifies the active staff user (`X-User-Id`) and returns `403 Forbidden` on unauthorized reads or writes.
3. **Server-Side File Parsing & XSS Sanitization**: Parsing `.txt`, `.md`, and `.docx` files on the backend and passing all stored HTML through `bleach` allowlist sanitization prevents Cross-Site Scripting (XSS) and guarantees consistent formatting across reloads.

## 3. Working vs. Incomplete / Intentionally Deprioritized
- **Working End-to-End**: Creating documents, inline renaming, rich-text formatting, save & reload persistence, `.txt`/`.md`/`.docx` file import, Markdown export, staff persona switching, and role-based document sharing (`Can Edit` vs. `View Only`) with access revocation.
- **Intentionally Deprioritized**:
  - **Real-time multi-cursor CRDT / Operational Transforms**: Omitted in favor of reliable request-response persistence and explicit `view`/`edit` permissions within the 4-hour timebox.
  - **Threaded inline comments & nested folder trees**: Replaced by flat hotel department badges (`Front Office`, `Housekeeping`, `Revenue`, `F&B`, `Concierge`) and separate **Owned by Me** / **Shared with Me** sections.

## 4. What I Would Build Next (With Another 2–4 Hours)
1. **Optimistic Concurrency Control**: Add a `version` integer column on `documents` so concurrent saves by two managers detect conflicts and prompt a merge/refresh instead of silently overwriting.
2. **Document Version History**: Store immutable snapshots in a `document_revisions` table on each save so operations managers can audit or restore previous SOP versions.
3. **Managed Postgres Attachment & WebSocket Presence**: Attach a managed Neon/Supabase Postgres instance in production and add lightweight WebSocket viewer badges showing which staff members currently have a handover open.
