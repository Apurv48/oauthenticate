# What was checked, corrected, and left open

Checked 2026-12-05 by fetching the cited pages again and comparing the returned sentences with the guide; Reddit's
official access pages were additionally opened on 2026-12-06. Limits: the fetch tool returns a model-mediated
rendering of a page, not raw bytes; only the sample below was re-checked; the rest rests on a single research pass.
No provider account was created.

## Re-checked sample

| Claim | Result |
|---|---|
| Slack c7, c8: 10 active workspaces, used in past 28 days | matches |
| Slack c10, c11: 10 business days preliminary, up to 10 weeks functional | matches; page adds 6 weeks for resubmissions (added as note) |
| Slack c6: 1 request/min, 15 objects for unlisted commercial apps | matches the changelog; the general rate-limits page does not mention it |
| Slack c26: Nov 2 2026 low-usage rule (<10 workspaces and <20 MAU) | matches; wording differs from the review guide's flat 10 |
| GitHub c5, c8: 10 redirect URIs; short-lived tokens default for new apps | matches |
| GitHub c7: fragments in redirect URIs rejected from 2027-02-01 | matches |
| Gmail g3: restricted verification estimated at 6 weeks, not guaranteed | matches |
| Gmail g10, g11: 100 test users; 7-day expiry | matches, **but incomplete** (see below) |
| Zoom z3: authorization URL valid 4 weeks | matches |
| Reddit r3, r4: Data API is for approved developers; commercial use needs permission | matches official Reddit Help page, opened 2026-12-06 |
| Reddit r5: existing apps face registration transition starting 2027-01-12 | matches official Reddit Developer registration page, opened 2026-12-06 |

## Corrected

1. **Gmail, 7-day expiry.** The first draft said test-user grants expire after 7 days, full stop. The page has
   an exception for apps requesting only name, email and profile scopes. Guide fixed, claim g17 added.
2. **Zoom, beta approval time.** The first draft listed it as unknown. Zoom's authorization-URL FAQ gives 72 hours
   once requirements are met. Added (z11, z12).

## Source conflicts

- Slack's low-usage threshold is worded two ways (see c26).
- GitHub's changelog and docs describe refresh-token expiry differently ("six months" vs "six months without use").
- Slack's rate-limit change appears in the changelog but not on the general rate-limits page.

## Could not verify

- **Reddit:** current official docs are now linked. They require permission and a contract for commercial use,
  but do not establish a blanket manual approval step before every app is created or publish a commercial review
  duration. Older n8n guidance remains labeled as third-party context. Confidence: low.
- LinkedIn's "Increasing Access" page failed to load; vetted-tier timelines and call limits remain unknown.
- Google's pages give no assessment price or duration.
- No official review duration for Zoom Marketplace or GitHub publisher verification.
- LinkedIn and most Zoom claims were not independently re-fetched in a second pass.

## Setup attempts

None. The build environment has no browser control, no provider accounts, and its shell cannot reach provider
hosts (requests to Slack, Google and Linear metadata URLs were refused by the network proxy). The probe in
`agent/probe.py` is therefore tested only for its safety checks, not against a live provider.

## What has and has not run

| Piece | Status |
|---|---|
| Quote checker, guide format, server streaming, probe address guard | unit tests pass |
| Agent loop (fetch, probe, bad quote, repair) | passes with a scripted model; **never run against the real API** (no key) |
| Page: library, lookup, generation flow, HTML injection check, phone width | driven headlessly with a mocked Claude runtime |
| Page with the real Parallel Search connector and real Claude calls | **not run** |
| Parallel Search connector itself | one real `web_search` call from the build session on 2026-12-06 returned JSON with `results[].url` and `excerpts[]`; the page now also parses that if it arrives as a string. `web_fetch` was not called |

