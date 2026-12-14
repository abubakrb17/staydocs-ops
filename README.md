# StayDocs — Hospitality Operations Collaborative Document Editor

**Live Deployment:** https://staydocs-ops.onrender.com

StayDocs is a lightweight collaborative document workspace built for hotel operations teams (Front Office, Housekeeping, Revenue, F&B, and Concierge) to draft, import, and share shift handovers and Standard Operating Procedures (SOPs).

## Local Setup & Run Instructions
1. Clone or unzip the project directory and navigate into it:
   ```bash
   cd staydocs
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the automated integration test suite:
   ```bash
   pytest -v
   ```
5. Start the local server:
   ```bash
   uvicorn app.main:app --reload
   ```
6. Open `http://localhost:8000` in your browser.

## Supported File Uploads
- **`.txt`**: Plain text converted into structured paragraphs.
- **`.md`**: Markdown converted into semantic headings, lists, and inline styles.
- **`.docx`**: Microsoft Word documents parsed server-side to preserve `H1`–`H3` headings, bulleted/numbered lists, **bold**, *italic*, and <u>underline</u> formatting.
- **Validation Limits**: Maximum upload size is **5 MB**. Unsupported file extensions or empty files return a `400 Bad Request` with a clear UI error toast.

## Pre-Seeded Hotel Staff Accounts (Zero-Friction Testing)
Use the **Active Staff** selector in the top-right navigation bar to switch accounts immediately without passwords:
1. **Clara Laurent** (`Front Office Manager`) — Owns *Front Desk Shift Handover — PM to Night Audit* (shared `Can Edit` with Marcus, `View Only` with Sofia).
2. **Marcus Vance** (`Revenue & Reservations Director`) — Owns *Weekend Occupancy & ADR Rate Strategy Brief* (shared `Can Edit` with Clara).
3. **Sofia Benali** (`Executive Housekeeper`) — Owns *VIP Arrival & Penthouse Amenity SOP* (shared `View Only` with Clara).
4. **David Mensah** (`F&B Operations Lead`) — Initially has no shared docs, ideal for testing granting/revoking access from scratch.

*(You can also click **+ Staff** in the navbar to create a new hotel staff account.)*
