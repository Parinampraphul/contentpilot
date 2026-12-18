# ContentPilot verification

The local PostgreSQL migration succeeded twice. Two pytest cases passed, covering the editorial API and RSS parser. Feed responses were fixtures. Checks included duplicate URLs, repeated ingestion, ranking with missing dates, version conflicts, approval invalidation, optional AI unavailable and idempotent publication confirmation.

Two frontend editor tests passed. TypeScript and the Vite production build passed. Chromium at 1366 px and 390 px completed owner sign-in, original idea capture, autosave, approval, server restart, direct Studio navigation, manual publication confirmation and Library search against local PostgreSQL.

The initial Render deployment reached live status and its public HTTPS readiness endpoint returned HTTP 200 with database ready. Live HTTPS checks returned 200 for health and database readiness and 401 for the unsigned Today request. Owner login succeeded. QA draft 1 was created and approved without AI. After redeploying the web service, a fresh owner login retrieved its exact saved body and approved revision 2, and the direct Studio URL returned the frontend. No LinkedIn post was sent. A successful paid inference and a real social post were outside these tests.

For a local rerun, use a disposable database with the README setup, install pytest, httpx and playwright in the Python environment, apply migrations, then run python -m pytest and npm --prefix frontend test. Build the frontend before running python tests/browser_smoke.py. Set CHROMIUM_PATH to an installed Chromium executable.
