# OAuth Launch Guides

[Open the Vercel app](https://oauthenticate.vercel.app/)

Search seven curated guides for GitHub, Gmail, Slack, Notion, Zoom, LinkedIn and Reddit. Enter another provider's name, website or OAuth documentation URL to investigate it live. Each guide starts with a next action and separates developer effort from provider waiting time.

## Run locally

Use Python 3.10 or later from the repository root.

```sh
python scripts/build.py
python -m unittest discover -s tests
python -m agent.server
```

Open http://localhost:8000. The public server reads official provider documentation without an API key. Optionally set `TAVILY_API_KEY` for one basic, domain-restricted search when direct discovery leaves unanswered questions. Keep pay-as-you-go disabled for free-tier use. The OpenAI investigator is a separate optional CLI.

## Product decisions and evidence

Curated guides cover different launch decisions, including a GitHub pilot, a Slack commercial rollout, Gmail restricted scopes and Notion page access. Follow the first unfinished checklist step. Progress on library guides is local to the browser. Live investigations extract cited passages, log actual research activity and label missing evidence. The agent researches public pages. The developer signs in, registers credentials, tests consent and submits any review.

Copy share link creates a compressed snapshot inside the URL fragment. A recipient can open the snapshot without access to the original browser. Download Markdown for an offline copy. No shared database is required.

## Verification and limitations

[Research evidence](docs/VERIFICATION.md). For Notion, the authorization guide documents the fixed installation scope and distinguishes direct authorization from Marketplace listing. The public developer portal returned a JavaScript requirement to the text reader. No authenticated setup was performed. The 1–3 hour setup figure is a planning estimate.

An extracted quote establishes what a page says. Its applicability to a particular app still needs human review. The live research path can miss JavaScript-only pages, ambiguous provider names and documentation on other domains. Paste an official documentation URL to narrow the search. Unknown effort and approval duration stay visible. Vercel functions use a 60-second ceiling.

Deploy the repository root as a Vercel project. The build artifacts in `docs/` are generated from `web/app.html` and `guides/` with `scripts/build.py`.
