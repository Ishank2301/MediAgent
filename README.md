# MediAgent

**[Live demo](https://medi-agent-95fg.vercel.app/) · [API health](https://ishank-mediagent-api.vercel.app/health)**

The hosted React client uses a separate FastAPI service and a fresh Neon PostgreSQL database. An owner key is required. Use fictional data only. The serverless deployment does not run scheduled reminders. AI calls require a server-side Gemini key.

For a separate hosted API, run `python prepare_api.py ../new-clean-release` with an unused destination. Deploy that directory as FastAPI with `DATABASE_URL`, `MEDIAGENT_OWNER_KEY` and `FRONTEND_ORIGINS` set on the server. Build the client with `VITE_API_BASE_URL` set to the API origin plus `/api`.

## Private single-owner deployment

To serve the built client and API together, run `npm ci` and `npm run build` in `frontend/` without a custom API URL, then set `SERVE_CLIENT=1` for the Python process. Check authentication, CORS and storage across two separate processes with `python test_owner.py`.

Run a dedicated instance and database per owner. Do not use a shared owner key for multiple people. The [previous address](https://ishank2301.github.io/MediAgent/) now redirects to the protected client. The preview API uses a separate database and owner key.

Use Python 3.11, install `python -m pip install -r requirements.txt` and copy `.env.example` to `.env`. Generate a unique key with `python -c "import secrets; print(secrets.token_urlsafe(48))"` in your own terminal. Store it only in the server secret manager as `MEDIAGENT_OWNER_KEY`. Never put this key in a client bundle. Supply it at unlock over HTTPS. Reloading or locking clears it.

Set `DATABASE_URL` to an empty private PostgreSQL database with TLS or a SQLite file on a mounted persistent volume. Tables initialize on first start. Do not attach the historical database. Set `FRONTEND_ORIGINS` to the exact comma-separated HTTPS client origins. Set `GEMINI_API_KEY` server-side for AI calls. Run one worker with `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-access-log`. Configure HTTPS, access restrictions and rate limits at the edge. `GET /health` checks the owner configuration and database independently of Gemini.

In `frontend/`, run `npm ci` and `npm run build`. Set the build variable `VITE_API_BASE_URL` to the HTTPS server URL ending in `/api`. For development, `npm run dev` proxies to port 8000. Use distinct keys and databases for production, preview and development. Use fictional records only. SMTP and Twilio are optional.

Full-stack AI medical assistant with persistent chat, symptom triage, drug interaction checks, appointment reminders, medication adherence tracking, PDF export, and file analysis.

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

## Local Setup

If upgrading an existing checkout, make a private backup of the local SQLite file before pulling updates. Never commit the database, credentials or exported records.

```bash
pip install -r requirements.txt
copy .env.example .env
```

Add your Gemini key to `.env`:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Start the backend:

```bash
uvicorn backend.main:app --reload --port 8000
```

Start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Hosting the full application

Keep the API private until access control and separate per-user storage are configured. Use a persistent volume and restrict the allowed frontend origins.

1. Deploy `frontend/` to Vercel or Netlify.
   - Build command: `npm run build`
   - Output directory: `dist`
   - Env: `VITE_API_BASE_URL=https://your-backend-url/api`

2. Deploy the backend to Render, Railway, or Koyeb as a Python web service.
   - Root directory: repository root
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Env:
     - `GEMINI_API_KEY=...`
     - `GEMINI_MODEL=gemini-2.5-flash`
     - `FRONTEND_ORIGINS=https://your-frontend-url`

3. Database note:
   - The app uses local SQLite (`mediagent.db`). Free hosts often have ephemeral disks, so chat history can reset after redeploys or restarts.
   - For real persistent deployment, move the DB to a free managed Postgres service later.

## Gemini Notes

The app uses Google Gemini through the Gemini API. `gemini-2.5-flash` is the default because it is fast, capable, and suitable for chat-style medical guidance. For even faster but lighter answers, set:

```env
GEMINI_MODEL=gemini-2.5-flash-lite
```
