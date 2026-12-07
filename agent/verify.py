"""Evidence check: a claim stays 'documented'/'reported' only if its quote is really in the fetched page."""
import re, unicodedata
from urllib.parse import urlsplit

def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"}))
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)      # markdown links -> text
    s = re.sub(r"[*_`#>|]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()

def url_key(u: str) -> str:
    p = urlsplit(u or "")
    return (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).removesuffix(".md")

def is_official(url: str, domains) -> bool:
    host = urlsplit(url).netloc.lower()
    return any(host == d or host.endswith("." + d) for d in (x.lower().strip() for x in domains if x))

def verify_guide(guide: dict, pages: dict) -> dict:
    """Mutates guide. pages = {url: text actually retrieved}. Returns a report."""
    corpus = {}
    for url, text in pages.items():
        corpus[url_key(url)] = corpus.get(url_key(url), "") + " " + normalize(text)
    official = guide.get("official_domains") or []
    report = {"checked": 0, "passed": 0, "failed": [], "dangling_refs": []}
    for c in guide.get("claims", []):
        basis = c.get("basis")
        if basis == "observed":                       # only the program may record observations
            c["basis"] = "unverified"; c["note"] = "Model labelled this observed; observations are listed under tests. " + c.get("note", "")
            continue
        if basis not in ("documented", "reported"):
            continue
        report["checked"] += 1
        q, page = normalize(c.get("quote", "")), corpus.get(url_key(c.get("url", "")))
        why = None
        if len(q) < 6: why = "no usable quote"
        elif page is None: why = "cited page was never retrieved"
        elif q not in page: why = "quote not found in the retrieved page"
        if why:
            c["basis"] = "unverified"; c["checked"] = {"result": "failed: " + why}
            report["failed"].append({"id": c.get("id"), "why": why})
        else:
            report["passed"] += 1; c["checked"] = {"result": "quote matched retrieved text"}
            if basis == "documented" and official and not is_official(c["url"], official):
                c["basis"] = "reported"; c["checked"]["result"] += "; page is not on a provider domain"
    ids = {c.get("id") for c in guide.get("claims", [])}
    for node in _referrers(guide):
        bad = [r for r in node.get("claims", []) if r not in ids]
        if bad:
            report["dangling_refs"] += bad
            node["claims"] = [r for r in node["claims"] if r in ids]
    v = guide.setdefault("verdict", {})
    if report["checked"] == 0 or report["passed"] / report["checked"] < 0.5:
        v["confidence"] = "low"
    elif report["failed"] and v.get("confidence") == "high":
        v["confidence"] = "medium"
    guide["verification"] = {"quotes_checked": report["checked"], "quotes_matched": report["passed"]}
    return report

def official_doc_errors(guide: dict) -> list[str]:
    """Require a fetched, quote-checked provider source linked from the guide."""
    docs = {url_key(u) for u in guide.get("official_docs", []) if isinstance(u, str)}
    ok = any(
        c.get("basis") == "documented"
        and url_key(c.get("url", "")) in docs
        and is_official(c.get("url", ""), guide.get("official_domains") or [])
        and "quote matched" in c.get("checked", {}).get("result", "")
        for c in guide.get("claims", [])
    )
    return [] if ok else ["at least one official_docs URL must be a documented claim with a quote matched in fetched provider text"]

def _referrers(g):
    for m in g.get("milestones", []):
        yield from m.get("steps", [])
    yield from g.get("requirements", [])
    yield from g.get("gotchas", [])

REQUIRED = ["slug", "name", "verdict", "milestones", "claims", "unknowns", "official_domains", "official_docs"]

def shape_errors(g: dict) -> list:
    e = [f"missing '{k}'" for k in REQUIRED if k not in g]
    domains = g.get("official_domains") if isinstance(g.get("official_domains"), list) else []
    docs = g.get("official_docs") if isinstance(g.get("official_docs"), list) else []
    provider_docs = {url_key(u) for u in docs if isinstance(u, str) and urlsplit(u).scheme == "https" and is_official(u, domains)}
    if not provider_docs:
        e.append("official_docs must contain an HTTPS URL on an official_domains host")
    if not any(c.get("basis") == "documented" and url_key(c.get("url", "")) in provider_docs for c in g.get("claims", [])):
        e.append("cite an official_docs URL as a documented claim")
    if g.get("verdict", {}).get("level") not in ("easy", "moderate", "hard", "gated"):
        e.append("verdict.level must be easy|moderate|hard|gated")
    if not re.fullmatch(r"[a-z0-9-]{1,60}", str(g.get("slug", ""))):
        e.append("slug must be lowercase letters, digits, hyphens")
    for m in g.get("milestones", []):
        for s in m.get("steps", []):
            if s.get("actor") not in ("agent", "you", "provider"):
                e.append(f"step '{s.get('title')}' actor must be agent|you|provider")
    return e


def completeness_errors(g: dict) -> list:
    """A searched app's guide must carry what a library guide carries: portal link, own-app advice, verdict, depth."""
    e = []
    if not str(g.get("developer_portal", "")).startswith("https://"):
        e.append("developer_portal must be the https link where the developer creates the app")
    if not g.get("own_app_advice"):
        e.append("own_app_advice is required")
    verdict = g.get("verdict") if isinstance(g.get("verdict"), dict) else {}
    for k in ("who_can_connect_without_review", "hands_on", "calendar_wait", "cost"):
        if not verdict.get(k):
            e.append(f"verdict.{k} is required")
    for key, least in (("claims", 8), ("milestones", 2), ("gotchas", 2), ("blockers", 2)):
        if len(g.get(key) or []) < least:
            e.append(f"write at least {least} {key}")
    if not g.get("requirements"):
        e.append("list at least one requirement")
    return e
