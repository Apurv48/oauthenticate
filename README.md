# OAuth Launch Guides

Look up an app, get a shareable guide to taking **your own** provider OAuth app from "works for me" to
"works for my users": difficulty, hands-on effort, calendar wait, blockers, and which steps an agent can do.

- [Open OAuth Launch Guides](https://oauthenticate.vercel.app/)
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
- **Official provider docs are required for a live guide.** The agent must link an official OAuth/setup page, cite
  it as a documented claim, and pass a quote check against fetched text. Otherwise it can only return an unverified
  draft, clearly labeled.
- **Contrasting apps** over volume: self-serve (GitHub), terms and usage gates (Slack), tiered verification plus
  assessment (Gmail), review before outsiders (Zoom), product vetting (LinkedIn), poorly verifiable gate (Reddit).
- **Difficulty** means: easy = outside users with no review; moderate = a short or optional process;
  hard = review or major constraint before a real launch; gated = needs the provider's yes with no self-serve route
  for the main use. These are judgement calls (LinkedIn's self-serve sign-in and posting are open).
- No dependencies beyond Python 3.10+.

Render serves public documentation research from the `render-free` branch. The optional OpenAI investigator is a separate command-line tool. [Open the Render app](https://oauthenticate.onrender.com/).

## Run it

```bash
python -m unittest discover -s tests -t .      # no network, no key
python scripts/build.py                        # guides -> docs/index.html and dist/artifact.html

python -m agent.server                         # http://localhost:8000
```

## Live documentation checklists

The website runs on Python’s standard library. The public form requires no model key, search account, billing setup or access code. Existing library entries open their curated guides. For a fresh lookup, enter a provider name, website or full OAuth documentation URL.

The server starts from known provider URLs or a unique matching Wikidata entry with an official website. It looks for documentation links, `llms.txt` and XML sitemaps on that site, then extracts passages for registration, redirects and scopes, who can install, and approval wait. Each match links to the fetched page. Missing details stay marked for follow-up. This is text extraction with keyword rules. A match does not establish that the passage applies to every app type.

To enable optional Tavily discovery, set `TAVILY_API_KEY` in the server environment. On Vercel, add the key to the Production environment and redeploy. Keep pay-as-you-go disabled in your Tavily account for free-tier use. When direct lookup leaves questions open, the server makes at most one basic search per investigation, restricted to the provider domain. It fetches candidate pages and checks passages before citing them. The checklist still works if the key is missing or Tavily is unavailable.

Import the repo into Vercel from its root or run the Python server locally. The hosted request is bounded by a 60-second function limit. JavaScript-only docs, large indexes, ambiguous names and docs hosted on another domain can require a direct provider documentation URL. Use Copy share link or Download .md to keep the result. `MAX_PER_HOUR` limits requests per running process.

The older standalone model-based investigator is separate from the website. Running that CLI uses its own provider credentials and terms.

Hosted page: https://claude.ai/artifact/GT1Lq7LEKdNFzimuo3uN1f (private: the owner's current plan does not allow sharing it more widely, so use the repository to review)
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
- **Official provider docs are required for a live guide.** The agent must link an official OAuth/setup page, cite
  it as a documented claim, and pass a quote check against fetched text. Otherwise it can only return an unverified
  draft, clearly labeled.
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

cp .env.example .env                           # local Vercel OIDC or AI Gateway credential
vercel link                                    # link this checkout to the Vercel project
vercel env pull .env                           # local OIDC token; refresh periodically
python -m agent.server                         # http://localhost:8000, submit any app
python -m agent.investigate "Figma"            # optional CLI, requires OPENAI_API_KEY
python -m agent.batch --limit 5                # work through apps/backlog.txt toward 100
```

The backend loads a local `.env` without replacing environment variables supplied by the shell or Vercel. On Vercel, live research uses a Google AI Studio key in `GEMINI_API_KEY` so it does not depend on Vercel AI Gateway credit verification. Google's free tier includes limited models and token usage; Google states that free-tier content may be used to improve its products. Use a free-tier Google project with billing disabled. For local runs, link the checkout and pull Vercel env vars, or set `AI_GATEWAY_API_KEY`. Before exposing the server, set `ACCESS_CODE` and `MAX_PER_HOUR`. The `Dockerfile` runs it on any
container host. `docs/index.html` is a static copy of the library that GitHub Pages can serve (no live generation there).

## Deploy on Vercel

Import the repository with **Root Directory** left at the repository root, set `ACCESS_CODE` (a password visitors
type before generating) and `GEMINI_API_KEY` (a Google AI Studio key), then redeploy. The server uses Gemini 3.5 Flash-Lite through the Interactions API with text-only requests. It fetches the source pages directly. `https://<your-app>.vercel.app/api/health` should say `"live": true`.
Vercel Hobby functions stop at 60 s. The serverless investigator is budgeted for about 48 s, with at most three searches and three fetched pages so it can return before the platform timeout. Longer research may need retrying or a host with a longer function limit. Generated guides are not kept on the
server: use Copy or Download to share them.

## How live generation works

HubSpot starts from known official documentation. Other provider names use Gemini to suggest up to three documentation URLs. You can also paste a provider’s full OAuth documentation URL. The server retrieves the pages, supplies their text to Gemini, and accepts a guide only when a quote matches a fetched official source. The hosted flow uses no search API or paid grounding tool. The API key’s Google project determines billing.

Hosted page: the same idea using the viewer's Claude account plus the **Parallel Search** connector
(Settings → Connectors). Without the connector it offers a draft from model memory, labelled unverified.

Every guide has a **Copy share link** action. It gzip-compresses the guide into the URL fragment, so a generated
guide can be reopened even when the serverless function has no persistent storage. The fragment is not sent in
the HTTP request, but anyone who receives the link can read the guide; use Markdown download if the browser does
not support compression or the URL would be too large.
Every library and researched guide exposes **Official OAuth docs** links that open in a new tab; the separate
developer portal link takes you to app registration. Live-generated guides are not accepted until a linked
official page has a quote checked against fetched text. A memory-only draft is clearly marked incomplete.

## Limitations

- The live server extracts evidence from accessible public pages. It does not estimate provider wait times from unrelated numbers.
- Hosted live generation needs a signed-in Claude viewer. Connector-using pages may not be publicly shareable;
  for anonymous reviewers, deploy the server.
- A matched quote proves the words exist, not that they support the claim. A human should check anything costly.
- No provider setup was attempted. Effort figures are estimates.
- Guides go stale (several rules cited changed in the last six months). There is no scheduled re-check yet.
- 6 of 100 guides. `apps/backlog.txt` is a list of names only.

## Next

Re-verify quotes on a schedule and flag drift; add a browser agent that walks app creation up to the first
human-only step; collect real approval durations from developers to replace estimates.
