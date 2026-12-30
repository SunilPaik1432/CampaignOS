# CampaignOS verification · 30 December 2026

## Final submission audit

On 30 December 2026, Render reported release [e5c303f](https://github.com/SunilPaik1432/CampaignOS/commit/e5c303f) live on the Free service. The review used both pages of the EDMO 360 SDE Intern assignment. The 90-character retargeting reminder is an additional project rule. The PDF explicitly specifies Google's 30/90 limits.

After the final changes, 30 focused backend regressions passed, including exact-limit acceptance and over-limit rejection for Google headlines, Google descriptions and retargeting reminders. TypeScript, ESLint and Ruff passed. The earlier full-suite coverage below was not recomputed.

One fresh Edge session against public HTTPS passed in 26 seconds. It checked both hosted accounts, six recommendation rows and their budget controls, audiences, rationale, estimates and selected forecast against the goal. It checked the full program name in Search copy and the reminder counter. Server requests rejected excessive lengths, admission and job guarantees, missing consent and missing confirmation.

The reviewer approved six assets, edited and regenerated a Meta ad, the landing page and the registration form, and reapproved after each change. The simulation listed Meta, LinkedIn, Google Search and Retargeting. The list survived refresh. The API returned 21 timestamped actions with actors and rejected a duplicate launch. The advisor saw the denial screen and received HTTP 403 for planner reads and writes.

The optional assistant handles brief prefilling and read-only advice. The full conversational workflow stretch is not implemented. Approvals and launch use the planner's explicit confirmations.

## Earlier public deployment

[CampaignOS on Render](https://campaignos-sunilpaik1432.onrender.com) was first verified at public release d66f31d on the Free plan, with Neon Free PostgreSQL 16. The initial deployment rejected the default CA store. The corrected service uses the certifi CA bundle with full hostname verification. A separate Neon client check confirmed active TLS with verify-full. Both migrations and the Marketing and Advisor roles were present.

- HTTPS root and readiness returned 200. Verified Secure, HttpOnly, SameSite=Strict cookies, cross-site rejection, missing CSRF header rejection, no cross-origin grant and logout revocation.
- Marketing generated six recommendations. The selected allocations totaled $1,000 and each forecast matched budget divided by its channel cost. Invalid Google lengths, guaranteed admission and blank consent were rejected.
- Missing confirmations, incomplete approvals and stale revisions were blocked. Four concurrent confirmations yielded one 200 and three 409 responses. A separate authenticated session recovered the launch. Neon showed nine snapshots and one launch audit entry.
- Advisor UI denied entry. The API returned 403 for history, launch and assistant access. Anonymous plan access returned 401.
- Five Edge scenarios passed across the initial run and targeted rerun against public HTTPS. They covered both roles, brief entry, assistant follow-up, editing, regeneration, approval, simulated launch, refresh and layout checks at 375, 820 and 1440 px. Keyboard tests now wait until the dashboard button is enabled.
- Offline generation only. No actual advertisements, student data or paid model calls.

## Local verification environment

Windows checkout on D:, Python 3.12, Node 26, Edge via Playwright, Linux Docker Compose. Local application commit 9f35211.

## Backend
```text
Name            Stmts   Miss  Cover   Missing
---------------------------------------------
generation.py      84      1    99%   160
main.py           286      9    97%   84, 88-91, 106, 125, 207-208, 408
planning.py        64      0   100%
---------------------------------------------
TOTAL             434     10    98%
Required test coverage of 90% reached. Total coverage: 97.70%
88 passed, 1 warning in 22.36s
```

SQLite unit and API suite. The warning is Starlette's deprecation of httpx TestClient support. Coverage measures statements in the three named modules only. The compatible LLM service was mocked at the HTTP boundary for success, rejection, intent routing and connection failure. No paid API calls.

## Production browser tests
| Edge workflow | Result |
|---|---|
| Advisor denied on mobile | Passed |
| Brief assistant to approval, invalidation, launch and refresh | Passed |
| Sample, comparison, follow-up, keyboard budget change, cancelled approval and compliance correction at 375 px | Passed |
| Same at 820 px | Passed |
| Same at 1440 px | Passed |

5 passed in 49.3s. Layout assertions cover horizontal overflow at multiple workflow stages, not a full accessibility audit. Production Next build, TypeScript, ESLint and Ruff passed.

## Deployment and security checks
- Cloned the local repository without local Git optimizations into .cache/reviewer. Used CAMPAIGN_PORT=3176 to avoid the original instance on 3000. Ran the README Compose command with a separate database volume. Both services became healthy.
- smoke.py recovered the same launch and nine audit records after an app restart. The original demo upgrade applied migrations 1 and 2, backfilled its existing snapshot and retained its earlier launch.
- verify_stack.py against the disposable PostgreSQL stack required one HTTP 200 and three 409 responses to parallel launch confirmations, one launch audit entry, matching history, 401 after logout and 403 for advisor history, launch and assistant. All assertions passed. Re-run only on a disposable stack, since this creates a simulated launch. The script uses port 3176 by default.
- npm audit reported zero known vulnerabilities. pip-audit against requirements.txt reported no known vulnerabilities. These are point-in-time advisory checks, not an assessment of all container OS packages.
- detect-secrets scan --no-verify flagged demo credentials in playwright.config.ts and test_api.py. They are intentionally public local fixtures. Never reuse them for hosted credentials.
- Public source snapshot 947fcbb contains the same Git tree as the verified local release cd2d3b1. Signed-out GitHub repository and README requests both returned HTTP 200. Local author email addresses were excluded from public history.
- Pre-publication checks passed seven focused tests for confirmation, read-only assistance, advisor restrictions and launch. A scan of the exported Git tree flagged only the four local demo fixture assignments listed above.
