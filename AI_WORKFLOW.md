# AI-Native Workflow Note

## Tools Used
- **Gemini**: Used as a technical collaborator for product scoping, FastAPI + SQLAlchemy endpoint scaffolding, `.docx` paragraph/run parser implementation, frontend layout, and `pytest` integration test generation.

## Where AI Materially Sped Up Work
- **Document Parsing (`python-docx` & `markdown`)**: Accelerated writing the traversal logic over Word paragraphs and runs (`bold`, `italic`, `underline`, headings, and list styles) into clean semantic HTML.
- **Automated Integration Tests**: Rapidly generated `pytest` fixtures using an isolated `StaticPool` in-memory SQLite database to test end-to-end persistence, file imports, and `403` permission boundaries.
- **Dependency Resolution on Python 3.14**: Diagnosed a C-extension build failure with legacy `psycopg2-binary` on Python 3.14 and migrated cleanly to `psycopg[binary]` (Psycopg 3) with SQLAlchemy URL normalization.

## What AI-Generated Output Was Changed or Rejected
- **Rejected Client-Side File Parsing**: Initially considered parsing `.md` and `.docx` files in browser JavaScript, but moved parsing to the FastAPI backend with `bleach` HTML sanitization so untrusted markup cannot be persisted via direct API calls.
- **Rejected Heavy Auth Flows (JWT/OAuth)**: Replaced password registration/login screens with a pre-seeded 4-persona hotel staff switcher (`X-User-Id` header) plus a lightweight `+ Staff` creator so reviewers can test sharing between owners and collaborators in seconds.
- **Added `pytest.ini` (`pythonpath = .`)**: Added explicit root path configuration after `pytest` initially failed to resolve the sibling `app` module during test collection.

## Verification of Correctness, UX & Reliability
- **Automated Verification**: Ran `pytest -v` covering document creation/persistence, `.md` and `.docx` imports, invalid file rejection (`.exe` -> `400`), and `view` vs. `edit` permission enforcement (`403` -> `200`).
- **Live & Local End-to-End Testing**: Verified rich-text formatting persistence across hard browser refreshes, tested switching between Clara (Owner) and Sofia (`View Only` collaborator), and verified live health checks and endpoints on Render (`https://staydocs-ops.onrender.com`).
