# CampaignOS verification · 30 December 2026

Local Windows checkout on D:, Python 3.12, Node 26, Edge via Playwright, Linux Docker Compose. Application commit 9f35211. No hosted test is represented here.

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
- Hosted prototype pending Render workspace confirmation. No live LLM or external application hosting verification.
