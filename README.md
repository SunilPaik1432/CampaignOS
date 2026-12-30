# CampaignOS
Plan. Approve. Launch. • Connected University • EDMO 360 assignment

[Live CampaignOS](https://campaignos-sunilpaik1432.onrender.com) · [Public repository](https://github.com/SunilPaik1432/CampaignOS) · [Verification results](docs/VERIFICATION.md)

The hosted demo uses Render Free and Neon Free PostgreSQL. Allow time for a cold start. Use the separately supplied reviewer credentials. All demo participants share fictional data, so please enter only fictional event briefs. No real campaigns are published.

The demo credentials below are for local Compose only. The assistant cannot approve or launch. Every plan approval, individual asset approval and simulated launch requires a separate confirmation.

See [research, access matrix, data model, workflow and evaluation review](docs/REVIEW.md).

### Engineering Highlights

- **Launch protection.** Four simultaneous confirmations produced one HTTP 200 and three HTTP 409 conflicts. The winning transaction recorded one launch, its snapshot and its audit entry.
- **Revision checks.** A stale update returns HTTP 409 so an older browser tab cannot overwrite newer work.
- **Server-side enforcement.** The API checks the user's role, plan ownership, channel limits, claims and email consent.
- **Approval resets.** Editing or regenerating an asset clears its approval. The new version needs review before launch.
- **Offline generation.** Templates and an optional LLM provider share one interface. The hosted demo uses templates.
- **Persistent history.** PostgreSQL retains each revision with an append-only record of who acted, what changed and when.

### Quick Reviewer Verification

| Try this | Expected result |
|---|---|
| Save a 31-character Google Search headline | Blocked at the 30-character limit |
| Save a 91-character Google Search description | Blocked at the 90-character limit |
| Save a 91-character retargeting reminder | Blocked at the 90-character limit |
| Promise guaranteed admission or employment | Blocked by the claims check |
| Submit a registration form without email consent via the API | Blocked. The UI also locks the required consent field. |
| Request `GET /api/plans` as an Admissions Advisor | HTTP 403 |
| Edit and save an approved asset | Approval resets to Review |
| Try to launch with an unapproved asset | Launch is disabled and the API rejects the request |
| Refresh after a simulated launch and reopen the event | Launched channels, timestamp and audit history persist |

### Live Demo Screenshots

![Marketing dashboard for Explore campus showing spend, registration goal and six channel forecasts](docs/screenshots/marketing-recommendations.png)

*Marketing dashboard and recommendations.* The open house plan allocates $2,499 across three channels. The comparison chart shows how that selection differs from the recommended mix.

![Meta ad editor rejecting a guaranteed admission claim](docs/screenshots/compliance-block.png)

*Compliance check.* The server rejected the headline and left the invalid edit unsaved.

![Simulated launch summary listing Meta, LinkedIn, Google Search and Retargeting](docs/screenshots/launch-summary.png)

*Launch summary.* The workshop simulation lists four channels and the launch time. No ads or messages were sent.

![Workshop activity timeline with the marketing user, timestamp and action on each revision](docs/screenshots/audit-history.png)

*Audit history.* The same workshop's timeline traces the launch back through six asset approvals, plan approval and brief creation.

### Local demo
With Docker Compose v2 running, from this repository:

```sh
docker compose up --build -d --wait
```

Visit http://127.0.0.1:3000. Local-only fictional fixtures:

| Account | Demo password | Access |
|---|---|---|
| marketing@example.edu | Marketing-Test-42 | Owner's planner |
| advisor@example.edu | Advisor-Test-42 | Denial screen |

Use New event → enter a future UTC event → adjust and save allocations → approve the plan → review and approve each asset → simulate launch. Refresh to revisit the dashboard. No delivery integrations, public forms or student records. The form is an editable preview with a required, initially unchecked consent box.

`docker compose down` preserves the named PostgreSQL volume. The first startup creates accounts from environment variables. Changing them later does not rotate stored passwords. Use separate databases for demo and hosted use. Never expose the local demo to the internet.

### Architecture

```mermaid
flowchart LR
  Browser -->|same origin| Next[Next.js + Tailwind]
  Next -->|/api/*| API[FastAPI on loopback]
  API --> Auth[Session + role + owner]
  Auth --> Commands[Plan transitions]
  Commands --> Templates[Offline templates or optional LLM]
  Templates --> Policy[Compliance]
  Commands --> Policy
  Commands -->|SQLAlchemy transaction| DB[(PostgreSQL)]
```

**Key decisions.** One web container keeps the API private, simplifies cookies and supports a single small web service. The two processes share a lifecycle. PostgreSQL runs separately. SQLite is the local test fallback. Health checks verify the proxy, API and database.

**Data model.** Startup migration 1 in main.py creates users (email PK, Argon2id hash, role, lockout), sessions (SHA-256 digest PK, user FK, expiry), plans (UUID PK, owner FK, revision, JSON) and audit (plan FK + revision PK, actor FK, UTC timestamp, action). A migrations table records versions. PostgreSQL serializes migrations with an advisory lock. Append new numbered upgrades for subsequent schema changes. The plan document holds the brief, channel allocations, status, current asset versions with approval flags, and optional immutable launch timestamp and campaign list. This groups changes that must commit together. Migration 2 adds immutable per-revision history alongside the action log, including the complete launch snapshot.

**Concurrency.** Every command checks ownership and an expected revision. A conditional update advances that revision exactly once, with the audit insert in the same transaction. Stale updates return 409. Saving allocations discards approvals and assets. Edits and regeneration clear individual approvals. A launch freezes the plan. No background publication occurs.

### HTTP contract
All POST requests require X-Campaign: 1 and JSON. No cross-origin access is enabled. Session cookies are HttpOnly, SameSite Strict, eight hours and Secure by default. Six failed logins lock the account for a minute. Only marketing may access plans. See the [access matrix](docs/REVIEW.md) for assistant and history endpoints. Interactive API docs are disabled.

| Route | Body or result |
|---|---|
| GET /api/health | Database readiness |
| POST /api/login | email, password → session and identity |
| GET /api/me, POST /api/logout | Identity or session revocation |
| GET /api/plans | Owner's plans including current assets, limits and timeline |
| POST /api/plans | event_type (Webinar, Open house, Workshop, Info session), program, title, audience, date YYYY-MM-DD, time HH:MM UTC, goal and budget (positive integers) |
| POST /api/plans/{id} | revision and action plus fields below → updated plan |

- save sends allocations keyed by all six channel names, each with selected (boolean) and budget (whole USD).
- approve_plan and launch require confirm set to true. approve_asset requires confirm and asset (channel name, Landing page or Registration form).
- edit takes asset and the complete content field map. regenerate takes asset.
- 401 sign in again, 403 forbidden, 404 inaccessible plan, 409 invalid transition or stale revision, 422 invalid content, 502 provider failure.

### Forecast and compliance
Modeled costs, not live auction data. Registrations = budget / cost. The UI sums unrounded values for selected channels, displays two decimal precision at most, and floors the remaining gap at zero. Organic and email budgets model production costs within the same cap. Selected channels require positive funding.

| Channel | USD per registration | Field limits in characters |
|---|---:|---|
| Meta |20| Headline 40, Primary text 125 |
| LinkedIn |50| Headline 70, Intro 150 |
| Google Search |25| Headline 30, Description 90 |
| Retargeting |10| Headline 40, Reminder 90 |
| Organic |5| Post 280 |
| Email |4| Subject 60, Body 500 |
| Landing page |–| Title 100, Body 800 |
| Registration form |–| Title 100, Name and Email 60 each, fixed Email consent 160 |

The brief accepts program names up to 70 characters. Offline ad templates drop optional headline wording first. If the full name exceeds a headline limit, the headline uses the event type and the accompanying copy carries the complete name.

These are assignment and internal limits. Server checks field sets, lengths, promise patterns and fixed consent during generation, edits, approval and launch. English pattern matching can reject benign phrases or miss paraphrases. Human review remains essential.

Offline templates are default. Optionally set LLM_URL to a trusted OpenAI-compatible chat completions endpoint, LLM_MODEL and LLM_KEY on the server. This sends fictional briefs to that provider and may incur costs. The registration form always uses the local template. Network and decoding failures use offline fallback. Invalid generated copy aborts approval. The assistant optionally uses the same provider for intent classification.

### Deployment
Use the Dockerfile on a Render Free web service with a separate [Neon Free](https://neon.com/pricing) PostgreSQL project. The example render.yaml lists required variables. Check free quotas and overage settings before provisioning.

1. Set DATABASE_URL privately in Render using Neon's direct PostgreSQL connection. Keep channel binding enabled. This image uses sslmode=verify-full and sslrootcert=/usr/local/lib/python3.12/site-packages/certifi/cacert.pem. Recheck the CA path if changing Python versions.
2. Supply unique random MARKETING_PASSWORD and ADVISOR_PASSWORD values of at least 12 characters before first boot. Set SECURE_COOKIE=true. Omit LLM settings for offline generation.
3. Deploy and check [API readiness](https://campaignos-sunilpaik1432.onrender.com/api/health). Startup runs migrations and seeds missing accounts. Next.js proxies same-origin requests to the loopback API, so no cross-origin access is required.

[Free Render instances](https://render.com/docs/free) are preview resources. The hosted instance uses manual deployments so documentation pushes do not restart the application.

### Verification and traceability
For local development use Node 24+, Python 3.12 and a project .venv. Activate it, install requirements.txt and pytest-cov, then run npm ci. Install Chromium via npx playwright install chromium or set BROWSER_CHANNEL=msedge with Edge installed.

```sh
ruff check *.py
python -m pytest -q --cov=main --cov=generation --cov=planning --cov-report=term-missing --cov-fail-under=90
npm run lint
npm run typecheck
npm run build
npm test
```

Playwright starts a production Next server on 3100 and an isolated SQLite API on 18763. Keep both ports available.

| Requirement | Implementation and evidence |
|---|---|
| Brief, six channels, forecast | Brief, channels, Workspace, test_brief and test_budget |
| Offline assets and approvals | generation.py, test_templates, test_invalidated, test_replan |
| Compliance | validate, test_boundary, test_claims, test_consent |
| Launch guards | change, test_draft, test_incomplete, test_launch, test_race |
| Auth and ownership | me, marketer, test_advisor, test_owner, test_logout, test_csrf |
| Persistence and audit | migrate, record, test_launch, e2e/workflow.spec.ts |
| Responsive dashboard and workflow | app/page.tsx and Playwright |

**Brief assistant.** On New event, enter “Plan a webinar for Online MBA on Jan 14 with $4,000.” It recognizes this sentence pattern, assumes the next occurrence of the date when the year is omitted, and fills editable fields. It cannot execute commands. Complete the remaining fields and use the normal approval flow.

**Plan assistant.** Ask about a channel and follow up with a different dollar amount. Check readiness or compare two channels. The assistant has no write access.

**Next improvements.** Add SSO, paginated plan summaries and broader language review.

**AI disclosure.** OpenAI Codex authored the implementation, tests and documentation and ran local verification. Runtime generation is deterministic unless a separate provider is configured.

### Verification results · 30 December 2026

- Ruff, ESLint, TypeScript and Next production build passed.
- **Earlier full suite.** 88 Pytest tests passed on SQLite. Statement coverage was 97.70% across `main.py`, `generation.py` and `planning.py` only. Starlette issued one TestClient deprecation warning about httpx.
- **Earlier production browser checks.** Five Edge scenarios passed across the initial run and targeted rerun, including advisor denial and keyboard workflows at 375, 820 and 1440 pixels.
- **Final release `e5c303f`.** 30 focused backend regression tests passed. Coverage was not recomputed after these changes.
- **Final production smoke test.** One fresh Edge session passed both role checks and the marketing workflow through launch and refresh.
- Compose built and both services reached healthy status. PostgreSQL 16.16 persisted a simulated four-channel launch and nine audit entries after app restart. Duplicate launch returned 409.
- To repeat the smoke check on a demo stack, run `python smoke.py` (creates a simulated launch), restart the app and run `python smoke.py <printed-plan-id>` to verify it.
- The hosted application was checked separately over HTTPS. See the linked verification report. No external LLM calls were made.

[Detailed verification report](docs/VERIFICATION.md)
