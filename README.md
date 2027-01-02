# MediAgent

**[Live Demo](https://medi-agent-95fg.vercel.app/) · [API health](https://ishank-mediagent-api.vercel.app/health)**

The hosted React client uses a separate FastAPI service and a fresh Neon PostgreSQL database. An owner key is required. Use fictional data only. The serverless deployment does not run scheduled reminders. AI calls require a server-side Gemini key.

For a separate hosted API, run `python prepare_api.py ../new-clean-release` with an unused destination. Deploy that directory as FastAPI with `DATABASE_URL`, `MEDIAGENT_OWNER_KEY` and `FRONTEND_ORIGINS` set on the server. Build the client with `VITE_API_BASE_URL` set to the API origin plus `/api`.

## Next-stage engineering plan

[Engineering roadmap](ROADMAP.md) · Planned work and release checks

1. **Harden** — Prevent false reminder confirmations and isolate each owner’s records.
2. **Deliver** — Separate API release, storage migration and scheduling.
3. **Measure** — Track operational health and evaluate model failures using fictional cases.
4. **Expand** — Give the owner a delivery history and opt-in controls.

## Private single-owner deployment

To serve the built client and API together, run `npm ci` and `npm run build` in `frontend/` without a custom API URL, then set `SERVE_CLIENT=1` for the Python process. Check authentication, CORS and storage across two separate processes with `python test_owner.py`.

Run a dedicated instance and database per owner. Do not use a shared owner key for multiple people. The [previous address](https://ishank2301.github.io/MediAgent/) now redirects to the protected client. The preview API uses a separate database and owner key.

Use Python 3.11, install `python -m pip install -r requirements.txt` and copy `.env.example` to `.env`. Generate a unique key with `python -c "import secrets; print(secrets.token_urlsafe(48))"` in your own terminal. Store it only in the server secret manager as `MEDIAGENT_OWNER_KEY`. Never put this key in a client bundle. Supply it at unlock over HTTPS. Reloading or locking clears it.

Set `DATABASE_URL` to an empty private PostgreSQL database with TLS or a SQLite file on a mounted persistent volume. Tables initialize on first start. Do not attach the historical database. Set `FRONTEND_ORIGINS` to the exact comma-separated HTTPS client origins. Set `GEMINI_API_KEY` server-side for AI calls. Run one worker with `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-access-log`. Configure HTTPS, access restrictions and rate limits at the edge. `GET /health` checks the owner configuration and database independently of Gemini.

In `frontend/`, run `npm ci` and `npm run build`. Set the build variable `VITE_API_BASE_URL` to the HTTPS server URL ending in `/api`. For development, `npm run dev` proxies to port 8000. Use distinct keys and databases for production, preview and development. Use fictional records only. SMTP and Twilio are optional.

The codebase includes modules for chat, appointments, medication tracking, PDF exports and experimental assistance. Availability depends on the runtime and configured providers. None of these modules establish clinical validation.

> Disclaimer: MediAgent is for informational and educational use only. It does not provide medical advice, diagnosis, or treatment. Always consult a qualified healthcare professional.

## Project Structure

```text
MediAgent/
  backend/                  FastAPI app and service layer
    agents/                 Chat and medical orchestration
    api/                    REST endpoints
    services/               Gemini, search, OCR, PDF, email, Twilio, DB helpers
    triage/                 Rule-based symptom triage
    main.py                 FastAPI entrypoint
    scheduler.py            Background reminder jobs
  frontend/                 React + Vite + Tailwind app
    src/App.jsx             Main UI
    src/api/client.js       Axios API client
  mediagent.db              Generated locally on first run and ignored by Git
  requirements.txt          Python dependencies
  .env.example              Environment variable template
```

## Local checks and optional services

If upgrading an existing checkout, make a private backup of its SQLite file before changing it. Do not attach that database to a new deployment. The local API defaults to `mediagent.db` when `DATABASE_URL` is omitted. Keep server credentials in the private environment described above and use an ASCII owner key of at least 40 characters.

Run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log` at the repository root. In another terminal, run `npm ci` and `npm run dev` inside `frontend/`. Open [the local client](http://localhost:5173). Set the local origin in `FRONTEND_ORIGINS` if it differs from the default.

`GET /health` reports database access and whether a Gemini key is configured. Verify any authorized provider separately using fictional inputs. The default model ID in `backend/services/llm_service.py` is `gemini-2.5-flash`. Override `GEMINI_MODEL` only with a model available to your account.

For a long-running Render or Railway deployment, install `requirements.txt` and run `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT --no-access-log` with the same owner key, exact frontend origins and a dedicated TLS PostgreSQL connection for that environment. Use one process while scheduling is embedded in the API. Keep messaging providers disconnected during tests. The Vercel runtime skips scheduler startup.


## Appointment delivery and retention

The appointment ledger stores a status per channel and scheduled occurrence. Missing destinations and disabled providers remain unsent. A provider acceptance marks the appointment sent. Failed or uncertain attempts are withheld from automatic retries. Reconcile them against provider records before any manual recovery. Run `python test_reminder_delivery.py` with the backend dependencies to exercise the ledger without deliveries.

Deploy only the allowlisted output of `prepare_api.py` from an empty release directory. Keep historical databases offline with access restricted to the data owner. Cancelled rows and delivery evidence remain in storage until owner-approved deletion. Review older repository history with the data owner before agreeing a retention period or coordinated cleanup. Do not put historical records in a preview or test database.

## Containers and release checks

Set a fresh hexadecimal PG_TEST_PASSWORD and MEDIAGENT_OWNER_KEY (at least 40 characters). Use `docker compose up --build --wait` for PostgreSQL, the API and the Vite client. Open http://127.0.0.1:5173. Use only fictional records. Never mount the historical database.

The API no longer starts scheduled work. The dispatch profile is excluded by default. A single persistent worker runs `python -m backend.worker` only after explicit delivery review and ENABLE_DISPATCH=approved. Leave it disabled during tests and rollbacks. Never launch workers on Vercel. Deploy the API from prepare_api.py, check the assigned FRONTEND_ORIGINS, then publish clients with their environment-specific VITE_API_BASE_URL. Retain separate keys and databases. Restore the previous API and clients together after checking cancelled appointment state.

## Environment isolation

Production uses DATABASE_URL. For the API project, Vercel preview and development require a distinct ISOLATED_DATABASE_URL and a stage-specific owner key. If this binding is absent or identical to production, startup fails. Keep the original shared integration restricted to trusted builds until its connection is scoped only to production. Never expose server variables to a browser build. For rollback, keep each stage on a revision that enforces this same isolation policy.

The dedicated sandbox runs as a separate Vercel project with its own database, preview-only key and restricted frontend CORS origins. Keep scheduling disabled on web replicas.
