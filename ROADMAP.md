# MediAgent engineering roadmap

[Setup and current behavior](README.md) · [Live application](https://medi-agent-95fg.vercel.app/) · [API health](https://ishank-mediagent-api.vercel.app/health)

The React client talks to a single-owner FastAPI service. Hosted records use PostgreSQL. `backend/main.py` skips scheduler startup on Vercel. Keep the service restricted to fictional records while privacy, clinical scope and delivery reliability are under review.

The tasks below are proposed work. Complete each phase’s checks before expanding the release.

## Phase 1 · Immediate hardening and technical debt

Prevent false reminder confirmations and isolate each owner’s records.

- [x] In `backend/scheduler.py`, check delivery results before marking a reminder sent. Record separate channel outcomes for missing destinations, disabled providers and delivery failures. Replace appointment titles and raw exception messages in logs with safe error categories.
- [x] Require a unique reminder identity per appointment, channel and scheduled occurrence. Recheck cancellation immediately before dispatch. Quarantine uncertain delivery outcomes for reconciliation before retry.
- [ ] Review historical repository exposure with the data owner. Preserve private backups, document retention and verify `prepare_api.py` exports only the intended source files. Never copy old databases or test records into a release.

**Acceptance check** — With provider calls isolated, cancelled appointments generate no send attempts. Missing credentials produce a disabled status, a failed delivery remains unsent and a successful event cannot be delivered twice in a replay.

**Verified in Phase 1** — Offline delivery replay, cancellation, unavailable providers, ambiguous failures, release allowlist and owner isolation passed. The remaining history review requires the data owner.

## Phase 2 · Production infrastructure and CI/CD

Separate API release, storage migration and scheduling.

- [x] Add multi-stage builds for Vite assets and Python wheels. Run the API as a non-root user. Add Docker Compose services for PostgreSQL, API, frontend and a disabled-by-default scheduler worker. Move scheduled work out of web startup before enabling replicas.
- [x] Add GitHub Actions for Ruff, `python test_owner.py`, frontend lint and production builds, plus isolated PostgreSQL tests. Check the root and `frontend/` build paths, CORS preflight and rejection of incorrect owner keys.
- [ ] Keep Vercel clients on their assigned API origins. Give each environment an isolated database and owner key. Use a persistent Railway worker only after delivery review. Pause dispatch before rolling back API and worker revisions.

**Acceptance check** — Fresh clients can read a cancelled fictional appointment after a restart. A preview key cannot access production. A rollback drill preserves cancellation and delivery state without contacting recipients.

**Phase 2 implementation** — CI covers owner isolation, CORS and cancellation across fresh SQLite and PostgreSQL processes. The worker stays off until delivery review. Storage isolation across all hosting targets requires a separate environment audit.

## Phase 3 · Observability and benchmarking

Track operational health and evaluate model failures using fictional cases.

- [ ] Emit structured JSON logs with operation, request ID, duration, status class, provider capability and scheduler lag. Never log names, contact details, uploaded files, prompts or model output.
- [ ] Capture Gemini model ID, reported input and output tokens, timeout count and p95 latency in `backend/services/llm_service.py`. Differentiate configuration presence from an actual provider response.
- [ ] Automate nonclinical cases for malformed uploads, disabled generation, inaccessible storage, uncertain answers and cancellation races. Submit any proposed medical evaluation criteria to qualified reviewers separately.

**Acceptance check** — The evaluation report distinguishes unavailable services from successful calls. A controlled run includes no message content in the logs and no duplicate deliveries.

## Phase 4 · Advanced features

Give the owner a delivery history and opt-in controls.

- [ ] Add an owner-only reminder timeline with timezone, pending status, confirmed delivery, cancellation and retry eligibility. Require explicit destination verification and per-channel consent.
- [ ] Add pause, export and deletion controls. Enforce them in storage and in the worker before attempting a delivery. Keep any clinical decision support gated behind separate validation and privacy review.

**Acceptance check** — Revoking a channel prevents queued work from using it. The history displays the true result of a partial channel failure without exposing credentials.
