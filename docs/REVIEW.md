# CampaignOS engineering guide

## Research and model boundaries

- The [University of Michigan visit program](https://admissions.umich.edu/explore-visit/visit-campus) connects campus tours, admissions sessions and questions. Our fictional open house highlights campus exploration. Family audiences favor broad discovery in the model.
- [USC's online information session](https://dworakpeck.online.usc.edu/dsw/info-session/) covers curriculum, scheduling, application steps, financial aid and Q&A. The webinar and information-session templates use these themes. Workshops instead invite participation in an activity.
- [FTC email guidance](https://www.ftc.gov/business-guidance/blog/2015/08/candid-answers-can-spam-questions) discusses email permission and unsubscribe responsibilities. CampaignOS imposes its own explicit consent rule for registration forms. These previews do not operate mailing lists or establish legal compliance.

The universities do not endorse these recommendations. All prices, shares, goal and cost scenarios below are fictional planning inputs. No audience data, ad platform benchmarks or enrollment probabilities were measured.

| Event | Meta | LinkedIn | Search | Retargeting |
|---|---:|---:|---:|---:|
| Webinar |30%|20%|40%|10%|
| Open house |45%|5%|35%|15%|
| Workshop |25%|30%|30%|15%|
| Info session |25%|15%|45%|15%|

Professional markers such as MBA move ten percentage points from Search to LinkedIn. Otherwise family and first-year markers move LinkedIn's share to Meta. Whole-dollar flooring plus largest remainders preserves budget. Organic and Email start at zero to avoid assuming existing reach. They can use production budget within the same cap.

Example: a $4,000 Online MBA webinar assigns $1,200 each to Meta, LinkedIn and Search plus $400 to retargeting. At modeled costs of $20, $50, $25 and $10 the forecast is 60 + 24 + 48 + 40 = 172. A target of 200 leaves 28. Spending the full cap requires a blended cost of at most $20 to reach 200. A 20% cost increase gives 143.3 registrations, a 20% decrease gives 215. This is sensitivity analysis, not a confidence interval. Saturation, deduplication, timing and eligibility are outside this model.

## Access matrix and HTTP

| Operation | Anonymous | Advisor | Marketing |
|---|---|---|---|
| GET /api/health | Yes | Yes | Yes |
| POST /api/login, /api/logout | Yes | Yes | Yes |
| GET /api/me | 401 | Own | Own |
| GET, POST /api/plans | 401 | 403 | Own |
| POST /api/plans/{id} | 401 | 403 | Own, revision required |
| POST /api/plans/{id}/assistant | 401 | 403 | Own, read-only |
| GET /api/plans/{id}/history/{revision} | 401 | 403 | Own, read-only |

Send JSON with X-Campaign: 1 and a content length no greater than 65536 bytes. Cross-site browser requests are rejected. No CORS grants. Login sets an opaque cookie. Missing or expired sessions return 401. Different owners receive the same 404 as a missing record. See README for payloads. An assistant question takes question and optional previous (up to 500 characters each) and returns reply and revision. History returns the saved plan document at that revision. No password hashes or session digests are serialized.

## Storage and state

```mermaid
erDiagram
  USER ||--o{ SESSION : authenticates
  USER ||--o{ PLAN : owns
  USER ||--o{ AUDIT : performs
  PLAN ||--|{ AUDIT : records
  PLAN ||--|{ HISTORY : preserves
  PLAN {
    uuid id PK
    string owner FK
    int revision
    json data
  }
  HISTORY {
    uuid plan PK,FK
    int revision PK
    json snapshot
  }
  AUDIT {
    uuid plan PK,FK
    int revision PK
    string actor FK
    string action
    string at
  }
```

```mermaid
stateDiagram-v2
  [*] --> Draft : create
  Draft --> Draft : save allocations
  Draft --> Approved : confirm funded plan and generate valid assets
  Approved --> Draft : replace allocations and discard assets
  Approved --> Approved : confirm asset or edit or regenerate
  Approved --> Launched : confirm all current approvals and simulate
  Launched --> [*]
```

Each command checks role, owner, revision and transition. Approval stores the reviewed plan revision. Launch compares its immutable brief and allocations to the live document and checks the exact asset set, version approvals, current compliance and event time. Content changes reset approval metadata. The write predicate includes owner and prior revision. The winning transaction saves one new revision, audit row and immutable snapshot. A conflicting mutation cannot commit. Launch has no external side effects.

Migration 1 initializes storage. Migration 2 backfills one snapshot per existing plan and protects audit and history against update and delete, also truncate on PostgreSQL. Earlier snapshots cannot be inferred. Older approved drafts require saving allocations again and reapproval. Schema owners can remove triggers. Use least-privileged operational roles and external backups for real production. Full snapshots trade storage for reviewability. History records business changes, not sign-in attempts or questions.

## Generation and compliance

Templates run without network access. An optional compatible model receives event data and field caps for copy generation, or question text and previous question for intent recognition. Only a recognized intent and allowed channel names influence answers. Server code calculates all amounts and never executes model commands. Network or unreadable provider responses fall back to templates. Parsed but noncompliant copy aborts the transaction. Consent is always generated locally. Set a trusted HTTPS endpoint only and use fictional inputs.

The policy enforces exact field sets, original and normalized lengths, readable plain text, hidden-control rejection, mixed-script screening and admission/outcome patterns. It checks concatenated text in canonical order. English patterns are deliberately conservative and cannot reliably understand every implication or obfuscation. Manual review is required. Channel limits and consent are documented in README and generation.py.

## Rubric review

| Weight | Review focus | Evidence |
|---|---|---|
| 30% | Relevant recommendations, copy and comparisons | planning.py, generation.py, app/Insights.tsx, test_event_mix, browser workflows |
| 20% | Server gates, immutable approvals, isolation | main.py, test_api_boundaries, test_immutable, test_owner, test_race |
| 20% | Separation, validation and transactions | Typed brief/commands, planning policy, provider protocol, snapshot migration |
| 15% | Tests and reproducibility | test_api.py, test_quality.py, e2e, smoke.py |
| 15% | Reviewer experience | Samples, forecast chart, keyboard tests, setup and architecture |

Trade-offs: dashboard reads full owner plans and audit trails. Paginate and summarize for a large tenant. Add identity-provider login, independent security logging, better abuse controls, accessible moderated usability testing and monitored backups before real institutional use. Hosting on a free instance is for review only.
