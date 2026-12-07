# OAuth Launch Guides

Look up an app, get a shareable guide to taking **your own** provider OAuth app from "works for me" to
"works for my users": difficulty, hands-on effort, calendar wait, blockers, and which steps an agent can do.

- Hosted page: https://claude.ai/artifact/GT1Lq7LEKdNFzimuo3uN1f (private: the owner's current plan does not allow sharing it more widely, so use the repository to review)
- Library: GitHub, Slack, Gmail, Zoom, LinkedIn, Reddit (`guides/*.json`)
- Evidence log: [docs/VERIFICATION.md](docs/VERIFICATION.md)

## The problem

A provider OAuth app is the developer's registration with the provider (client ID, secret, redirect URL,
scopes). Each end user grants that one app access to their own account; the integration stores a token per user.
So review status, rate limits and policy violations attach to the app and hit every user at once. A managed app
(for example Composio's) removes setup but shares that identity and quota with others.

The developer's real question is not "which buttons do I click" but "**can my users connect, when, and what could
stop that?**"

## Decisions

- **Guides are organised by who can connect**, not by documentation section: yourself, pilot users, anyone.
  The waits and blockers differ at each stage.
- **Every step has an actor**: agent, you, or provider. "Copy agent handoff" turns this into a prompt for a coding
  agent that stops at identity, money, legal acceptance and submission.
- **Every claim has a basis** (provider docs, third party, estimate, not verified). For live guides a program, not
  the model, checks that each quote is in text that was actually retrieved, and downgrades it otherwise.
- **Contrasting apps** over volume: self-serve (GitHub), terms and usage gates (Slack), tiered verification plus
  assessment (Gmail), review before outsiders (Zoom), product vetting (LinkedIn), poorly verifiable gate (Reddit).
- **Difficulty** means: easy = outside users with no review; moderate = a short or optional process;
  hard = review or major constraint before a real launch; gated = needs the provider's yes with no self-serve route
  for the main use. These are judgement calls (LinkedIn's self-serve sign-in and posting are open).
- No dependencies beyond Python 3.10+.

## Run it

```bash
python -m unittest discover -s tests -t .      # no network, no key
python scripts/build.py                        # guides -> docs/index.html and dist/artifact.html

export OPENAI_API_KEY=...                      # your key; the built-in web search tool must be available to it
python -m agent.server                         # http://localhost:8000, submit any app
python -m agent.investigate "Figma"            # or from the terminal
python -m agent.batch --limit 5                # work through apps/backlog.txt toward 100
```

Each live run costs API tokens plus web searches. Before exposing the server, set `ACCESS_CODE` and
`MAX_PER_HOUR`. The `Dockerfile` runs it on any container host. `docs/index.html` is a static copy of the library
that GitHub Pages can serve (no live generation there).

## Deploy on Vercel

Import the repository with **Root Directory** left at the repository root, then add two environment variables
and redeploy: `OPENAI_API_KEY` (an OpenAI API key with billing enabled) and `ACCESS_CODE` (any
password; visitors type it before generating). `https://<your-app>.vercel.app/api/health` should say `"live": true`.
Functions stop at 300 s on the Hobby plan, so runs there read fewer pages. Generated guides are not kept on the
server: use Copy or Download to share them.

## How live generation works

Server: Claude searches and fetches official docs, probes public OAuth/MCP metadata, submits a structured guide;
the quote check runs; failures go back to the agent for one repair; the result is saved to `guides/generated/`.

Hosted page: the same idea using the viewer's Claude account plus the **Parallel Search** connector
(Settings → Connectors). Without the connector it offers a draft from model memory, labelled unverified.

## Limitations

- The server agent has **not** been run against the real API, and the hosted page's live path has **not** been run
  with the real connector. See the status table in the evidence log.
- Hosted live generation needs a signed-in Claude viewer. Connector-using pages may not be publicly shareable;
  for anonymous reviewers, deploy the server.
- A matched quote proves the words exist, not that they support the claim. A human should check anything costly.
- No provider setup was attempted. Effort figures are estimates.
- Guides go stale (several rules cited changed in the last six months). There is no scheduled re-check yet.
- 6 of 100 guides. `apps/backlog.txt` is a list of names only.

## Next

Re-verify quotes on a schedule and flag drift; add a browser agent that walks app creation up to the first
human-only step; collect real approval durations from developers to replace estimates.
