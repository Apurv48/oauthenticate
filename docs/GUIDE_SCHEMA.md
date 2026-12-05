# Guide JSON format (one file per app: guides/<slug>.json)

```jsonc
{
  "slug": "slack", "name": "Slack", "website": "https://slack.com",
  "developer_portal": "https://…",           // where the developer goes to create the app
  "official_domains": ["slack.com", "slack.dev"], // provider-owned domains
  "official_docs": ["https://docs.slack.dev/authentication/installing-with-oauth/"], // required docs, cited below
  "investigated_at": "2026-12-04",
  "method": "web search + page fetch by research agent",
  "verdict": {
    "level": "easy | moderate | hard | gated", // gated = cannot get external users without provider saying yes first, with no self-serve path
    "headline": "one plain sentence a developer can repeat to their team",
    "who_can_connect_without_review": "...",
    "hands_on": "e.g. 30-60 min",             // developer effort
    "calendar_wait": "e.g. none to test; ~N weeks for review (estimate or documented)",
    "cost": "...",
    "confidence": "high | medium | low"
  },
  "own_app_advice": "do they need their own app, or can a managed app (e.g. Composio) carry them for now? when to switch",
  "milestones": [                              // ordered; usually 1) connect your own account 2) let real customers connect 3) listing/verification/limits
    { "title": "...", "unlocks": "who can connect after this", "hands_on": "...", "wait": "...", "optional": false,
      "steps": [ { "title": "imperative", "detail": "concrete: exact menu names, fields, values", "actor": "agent | you | provider", "claims": ["c1"] } ] }
  ],
  "requirements": [ { "item": "...", "needed_for": "...", "claims": [] } ],
  "gotchas":      [ { "title": "...", "detail": "...", "claims": [] } ],
  "blockers":     [ { "symptom": "what the developer sees", "what_to_do": "...", "email": { "to": "only if a documented address/form exists", "subject": "...", "body": "..." } } ],
  "claims": [
    { "id": "c1", "text": "the factual statement",
      "basis": "documented | observed | reported | estimate | unverified",
      "url": "source URL (required for documented/reported)",
      "quote": "verbatim substring of that page, at most 25 words (required for documented/reported)",
      "note": "caveats, conflicts between sources" }
  ],
  "unknowns": ["things a developer would want to know that could not be established"],
  "tests": [ { "what": "what was actually tried", "result": "what happened" } ]
}
```

Rules:
- Every guide must include at least one HTTPS `official_docs` URL whose host is in `official_domains`, and cite that same page in a `documented` claim. Live guides are accepted only when the claim's quote matches text fetched from that official page.
- `documented` = official provider page that you fetched. `reported` = third party / forum. `observed` = you saw it happen yourself. `estimate` = your judgement. `unverified` = believed but no source found.
- Never put words in `quote` that you did not see verbatim in the fetched page. If the fetch tool paraphrases, ask it for the exact sentence; if you cannot get it, downgrade the claim.
- Every time/cost/wait number must trace to a claim; if no official number exists say so and label any figure `estimate`.
- `actor`: "agent" = a coding/browser agent could do it with no human identity or legal commitment (draft privacy policy text, write the redirect handler, write scope justifications, record a demo script, build the authorize URL). "you" = needs a human's account, identity, payment, legal acceptance, domain control, or a recorded video of real usage. "provider" = waiting on the provider.
- Keep it tight: 3 milestones, 2-5 steps each, 10-25 claims, 3-7 gotchas, 2-4 blockers.
- Write in plain English for a developer building an AI agent whose users connect this app.

