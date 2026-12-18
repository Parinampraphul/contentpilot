# ContentPilot

A private editorial desk for finding stories, capturing ideas and writing LinkedIn posts. React and FastAPI share one origin. PostgreSQL stores preferences, source evidence, draft revisions and publication records.

## First sign-in
Open the deployed web URL. In the Render dashboard open **contentpilot-web-tcft → Environment → OWNER_PASSWORD**, reveal it privately, then sign in. Render generates both the owner password and cookie-signing key. Rotate both to revoke active sessions. The web service is publicly reachable and protects editorial data with owner authentication. Application credentials do not belong in Git.

Start in Settings. Add an HTTPS publisher RSS endpoint or an explicitly permitted article page. JSON APIs must return an array (or an items/results array) with title, URL/link and optional content/description. Refresh in Today and save an interesting story. Original ideas work immediately without a source. Choose a writing preset, save a personal observation, edit the draft and approve the saved version. Copy it and publish manually on LinkedIn. Confirm the publication in Studio. Library includes earlier versions and a searchable history.

## Windows local setup
Install Python 3.12, Node 24 and PostgreSQL 16 or later. Create an empty database named contentpilot and a database owner using pgAdmin. In PowerShell, from the extracted project root:

```powershell
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
```

Set DATABASE_URL to the local PostgreSQL connection URI in .env. Generate two independent secrets with Python's secrets.token_urlsafe(32) for OWNER_PASSWORD and SESSION_KEY. Keep them private. Then run:

```powershell
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. For optional AI suggestions, configure HF_TOKEN and a compatible HF_MODEL server-side. Suggestions are displayed separately until explicitly accepted. AI inference may incur provider charges.

## Maintaining the application
See docs/operations.md for cloud deployment, backup and recovery. Run python -m pytest against a disposable migrated PostgreSQL database after installing pytest. Tests insert clearly named fixture rows. Use frontend's npm run build for type checking and the production bundle.

## Source migration
The original ZIP provided SQL Server schema and development seeds, with no production rows. Its content extraction and editorial requirements informed the new implementation. The original settings and editor screens were placeholders, and the recommendation procedure referenced columns missing from its view. Alembic now owns a PostgreSQL-native schema. The source API retains its /api/v1/sources routes and snake_case contract. Versioned drafts and source-independent ideas replace the old content-wide publishing state.

## Approval walkthrough
In frontend/src/studio.tsx the approval button submits the last acknowledged revision. The FastAPI route in backend/main.py calls editorial.approve. The repository locks the draft row, compares revisions, checks the saved body and records the approval time in one transaction. An edit creates a new immutable version and clears approval. Final publication references the approved version, with one record per draft.

## Ranking
The top five are drawn from up to 500 recent unhandled items from active sources. Topic relevance scores title matches at 100 and evidence-only matches at 65. Fit uses the highest matching owner interest weight × 20. Recency decreases by five points per day from 100; a missing date scores 30. Publisher quality uses its priority × 20. Novelty deducts 25 per same-topic publication in the last 20, with 50 for unknown topic. Discussion counts distinct question or trade-off cues at 25 each. Each factor is capped at 100 and weighted 30/25/15/10/10/10. These are editable-code heuristics, not predicted engagement.
