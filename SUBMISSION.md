# StayDocs — Assignment Submission Manifest

- **Live Product URL:** https://staydocs-ops.onrender.com
- **Walkthrough Video URL (3–5 min):** https://youtu.be/reAI-vXeYt0
- **Google Drive Submission Folder:** https://drive.google.com/drive/folders/1_Hgkn461KibLAanGIQI5nQM4N8eh1Cf_?usp=sharing
- **GitHub Repository:** https://github.com/abubakrb17/staydocs-ops

## Included Deliverables in Google Drive Folder
1. **Source Code**:
   - `app/main.py` — FastAPI backend, SQLAlchemy models, seeding, `.txt`/`.md`/`.docx` parser, `bleach` sanitizer, and RBAC sharing endpoints.
   - `static/index.html` — Single-page collaborative rich-text editor workspace.
   - `tests/test_app.py` & `pytest.ini` — Automated integration test suite.
   - `requirements.txt` & `.gitignore` — Python 3.14-compatible dependency manifest.
2. **Documentation**:
   - `README.md` — Local setup/run instructions, supported file formats, and seeded demo accounts.
   - `ARCHITECTURE.md` — Architectural priorities, working vs. incomplete scope, tradeoffs, and 2–4 hour next-step roadmap.
   - `AI_WORKFLOW.md` — AI tools used, acceleration areas, rejected/modified outputs, and verification methodology.
   - `SUBMISSION.md` — This submission manifest.
3. **Reference Link Files**:
   - `live-url.txt` — Direct URL to the live Render deployment.
   - `walkthrough-video.txt` — Direct URL to the 3–5 minute walkthrough video.

## Quick Reviewer Guide (Testing Sharing & Permissions)
1. Open **https://staydocs-ops.onrender.com**.
2. As **Clara Laurent (Front Office Manager)**, edit *Front Desk Shift Handover*, format text with Bold/H2/Lists, click **Save**, and refresh the page to confirm persistence.
3. Click **Share** on Clara's document to grant **David Mensah** `View Only` or `Can Edit` access.
4. Switch the **Active Staff** dropdown in the top-right bar to **David Mensah** (or **Sofia Benali**) to verify **Shared with Me** visibility and read-only enforcement.
5. Click **Import File (.txt, .md, .docx)** to convert a local document into an editable StayDocs record.
