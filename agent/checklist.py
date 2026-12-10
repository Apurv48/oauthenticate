"""Extract a cited checklist from provider docs, optionally discovering URLs with Tavily."""
import datetime
import html
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import time
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit

from .verify import verify_guide, official_doc_errors

TEXT_TYPES = {"text/plain", "text/html", "application/xhtml+xml", "text/markdown", "text/xml",
              "application/xml", "application/json", "application/rss+xml"}
SITES = {
    "hubspot": ("hubspot.com", [
        "https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/oauth/working-with-oauth.md",
        "https://developers.hubspot.com/changelog/new-confirmation-step-for-unverified-third-party-app-installs"]),
    "figma": ("figma.com", ["https://developers.figma.com/docs/rest-api/authentication/"]),
    "linear": ("linear.app", ["https://linear.app/developers/oauth-2-0-authentication"]),
    "notion": ("notion.com", ["https://developers.notion.com/docs/authorization"]),
}
def fetch_public(url, deadline):
    # Connect to a checked public IP, and use the original host for TLS and SNI.
    for _ in range(3):
        if time.monotonic() >= deadline:
            raise TimeoutError("Lookup deadline reached")
        parsed = urlsplit(url)
        host = parsed.hostname
        if (parsed.scheme != "https" or not host or parsed.port not in (443, None)
                or not re.fullmatch(r"[a-zA-Z0-9.\-]+", host) or parsed.username is not None or parsed.password is not None):
            raise ValueError("Expected a public HTTPS documentation URL")
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        ips = [ipaddress.ip_address(a[4][0]) for a in addresses]
        if not ips or not all(ip.is_global and not ip.is_multicast for ip in ips):
            raise ValueError("Expected a public documentation host")
        conn = http.client.HTTPSConnection(host, timeout=min(3, max(.1, deadline - time.monotonic())))
        try:
            with socket.create_connection((str(ips[0]), 443), timeout=conn.timeout) as sock:
                conn.sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
                target = parsed.path or "/"
                if parsed.query:
                    target += "?" + parsed.query
                conn.request("GET", target, headers={"Accept": "text/markdown,text/html,application/xml,text/plain,application/json",
                                                    "User-Agent": "OAuthLaunchGuides/1.0"})
                response = conn.getresponse()
                if response.status in (301, 302, 303, 307, 308) and response.getheader("Location"):
                    url = urljoin(url, response.getheader("Location"))
                    continue
                if response.status != 200 or response.headers.get_content_type() not in TEXT_TYPES:
                    raise ValueError("Documentation unavailable")
                data = bytearray()
                while len(data) < 750000:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Lookup deadline reached")
                    block = response.read1(min(65536, 750000 - len(data)))
                    if not block:
                        break
                    data.extend(block)
                return url, data.decode("utf-8", errors="replace")
        finally:
            conn.close()
    raise ValueError("Too many redirects")


TOPICS = [
    ("Register the app", r"(?=.*\b(app|application|client|integration)\b)(?=.*\b(create|register|registration|configure|client id)\b)",
     "Find the provider’s OAuth app registration instructions."),
    ("Configure redirects and scopes", r"\b(redirect[ _]?(uri|url)|callback url|requested scopes?|required scopes?|permissions you need)\b",
     "Confirm the redirect URL and the permissions your integration needs."),
    ("Who can install", r"(?=.*\b(install\w*|authoriz(?:e|ing))\b)(?=.*\b(admin\w*|owners?|super admins?|only users|any user|users? (?:can|must)|installation permissions?)\b)",
     "Confirm which users can install your app before it is reviewed."),
    ("Approval wait", r"(?=.*\b(review|approval|verification|certification)\b)(?=.*\b(takes?|typically takes?|completed within|allow up to|processed within|up to)\b)(?!.*\b(to submit|to apply|to respond|to provide|expires?)\b)(?=.*\b(days?|weeks?|months?|hours?|business days?)\b)",
     "No approval timeline found in the pages checked."),
]
DOC_WORDS = re.compile(r"\boauth(?:\s?2)?\b|authorization code", re.I)
RANK = re.compile(r"oauth|authentication|authorization|app.review|approval|verification|distribution|marketplace", re.I)
ERRORS = (ValueError, OSError, LookupError, http.client.HTTPException)


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.parts = [], []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "nav", "footer", "noscript", "header", "svg"}:
            self.hidden += 1
        if tag == "a" and (href := dict(attrs).get("href")):
            self.links.append(href)
        if not self.hidden and tag in {"p","li","br","div","h1","h2","h3","h4","tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "nav", "footer", "noscript", "header", "svg"}:
            self.hidden = max(0, self.hidden - 1)
        if not self.hidden and tag in {"p","li","div","h1","h2","h3","h4","tr"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def unpack(url, raw):
    if re.search(r"<(?:!doctype html|html|body)\b", raw[:3000], re.I):
        article = Article()
        article.feed(raw)
        return "".join(article.parts), article.links
    # Markdown indices and XML sitemaps only provide links for discovery.
    links = re.findall(r"\[[^\]\n]*\]\(([^)\s]+)", raw)
    links.extend(html.unescape(x.strip()) for x in re.findall(r"<loc>\s*([^<]+)</loc>", raw, re.I))
    plain = html.unescape(re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", raw))
    return re.sub(r"[*\x60]", "", plain), links


def provider(query, deadline):
    query = query.strip()
    alias = query.lower().removeprefix("https://").removeprefix("www.").strip("/")
    for name, (domain, docs) in SITES.items():
        if alias in {name, domain}:
            return {"hubspot": "HubSpot"}.get(name, name.title()), domain, docs
    url = query if "://" in query else "https://" + query
    if "." not in (urlsplit(url).hostname or "") and "://" not in query:
        # Require a unique exact label with an official website in Wikidata.
        base = "https://www.wikidata.org/w/api.php?"
        params = {"action":"wbsearchentities","search":query,"language":"en","limit":5,"format":"json"}
        hits = json.loads(fetch_public(base + urlencode(params), deadline)[1]).get("search", [])
        ids = [h["id"] for h in hits if h.get("label","").casefold() == query.casefold()]
        if len(ids) != 1:
            raise ValueError("Enter the official provider website or a direct OAuth documentation URL.")
        params = {"action":"wbgetclaims","entity":ids[0],"property":"P856","format":"json"}
        claims = json.loads(fetch_public(base + urlencode(params), deadline)[1]).get("claims", {}).get("P856", [])
        sites = [c["mainsnak"].get("datavalue", {}).get("value") for c in claims if c.get("rank") != "deprecated"]
        if not sites or not isinstance(sites[0], str):
            raise ValueError("Enter the provider’s official website or OAuth docs URL.")
        url = sites[0]
    parsed = urlsplit(url)
    domain = (parsed.hostname or "").removeprefix("www.")
    if parsed.scheme != "https" or "." not in domain or not re.fullmatch(r"[a-z0-9.-]+", domain):
        raise ValueError("Enter a public HTTPS provider website or OAuth documentation URL.")
    for name, (official, _) in SITES.items():
        if domain == official or domain.endswith('.' + official):
            return {'hubspot': 'HubSpot'}.get(name, name.title()), official, [url]
    return domain, domain, [url]


def tavily_urls(domain, missing, key, deadline):
    payload = {"query": f"{domain} OAuth developer documentation: " + ", ".join(missing),
               "include_domains": [domain], "search_depth": "basic", "max_results": 4,
               "include_answer": False, "include_raw_content": False}
    conn = http.client.HTTPSConnection("api.tavily.com", timeout=min(5, max(.1, deadline - time.monotonic())))
    try:
        conn.request("POST", "/search", body=json.dumps(payload), headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Search unavailable")
        data = json.loads(response.read(128000))
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            raise ValueError("Invalid search response")
        return [item["url"] for item in results[:4]
                if isinstance(item, dict) and isinstance(item.get("url"), str)]
    finally:
        conn.close()


def discover(query, emit, fetch):
    deadline = time.monotonic() + 43
    key = os.environ.get("TAVILY_API_KEY", "").strip()
    crawl_deadline = deadline - 14 if key else deadline
    try:
        name, domain, start = provider(query, deadline)
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise ValueError("Name lookup is unavailable. Enter the official provider website or OAuth documentation URL.") from exc
    def owned(url):
        host = urlsplit(url).hostname or ""
        return urlsplit(url).scheme == "https" and (host == domain or host.endswith("." + domain))

    queue, seen, pages = [], set(), {}
    def add(priority, url):
        url = url.split("#")[0]
        if len(queue) < 120 and url not in seen and owned(url) and (priority, url) not in queue:
            queue.append((priority, url))

    for url in start:
        add(0, url)
    root = "https://" + urlsplit(start[0]).netloc
    for path in ("/llms.txt","/docs/llms.txt","/sitemap.xml"):
        add(2, root + path)
    while queue and len(seen) < 14 and len(pages) < 3 and time.monotonic() < crawl_deadline - 2:
        queue.sort(key=lambda item: item[0])
        _, url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            final, raw = fetch(url, crawl_deadline)
            if not owned(final):
                continue
            content, links = unpack(final, raw)
        except ERRORS:
            continue
        index = urlsplit(final).path.lower().endswith((".xml","llms.txt","llms-full.txt"))
        if not index and (DOC_WORDS.search(content) or (RANK.search(final) and (pages or re.search(r"access token", content, re.I)))) and any(excerpt(content, pat) for _,pat,_ in TOPICS):
            pages[final] = content
            emit("Read provider documentation: " + final)
        ranked = []
        for href in links:
            dest = urljoin(final, href)
            if RANK.search(href):
                ranked.append((1, dest))
            elif re.search(r"llms\.txt|sitemap.*\.xml|developer|/docs(?:/|$)|/api/?$", href, re.I):
                ranked.append((3, dest))
        for priority, dest in sorted(ranked, key=lambda item:(item[0], "oauth" not in item[1].lower()))[:50]:
            add(priority, dest)
            if priority == 3 and "developer" in dest:
                add(2, urljoin(dest, "/llms.txt"))
    missing = {title: pattern for title, pattern, _ in TOPICS
               if not any(excerpt(body, pattern) for body in pages.values())}
    if key and missing and time.monotonic() < deadline - 2:
        emit("Searching official provider pages with Tavily for: " + ", ".join(missing))
        try:
            urls = tavily_urls(domain, missing, key, deadline)
        except ERRORS:
            emit("Tavily unavailable. Continuing with direct provider documentation.")
            urls = []
        for url in urls:
            if not missing or time.monotonic() >= deadline - 1:
                break
            try:
                if url in seen or not owned(url):
                    continue
                seen.add(url)
                final, raw = fetch(url, deadline)
                if not owned(final) or final in pages:
                    continue
                content, _ = unpack(final, raw)
                if not (DOC_WORDS.search(content) or (pages and RANK.search(final))):
                    continue
                found = [title for title, pattern in missing.items() if excerpt(content, pattern)]
                if found:
                    pages[final] = content
                    emit("Read provider documentation: " + final)
                    for title in found:
                        del missing[title]
            except ERRORS:
                continue
    if not any(DOC_WORDS.search(body) for body in pages.values()):
        raise ValueError("No readable OAuth setup page found. Paste a direct link to the provider’s OAuth documentation.")
    return name, domain, pages


def excerpt(content, pattern):
    candidates = []
    for line in content.splitlines():
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            words = sentence.strip(" \t>#*-").split()
            if len(words) < 5 or len(words) > 75:
                continue
            text = " ".join(words)
            if re.search(pattern, text, re.I) and not re.search(r"https?://|[{}<>]", text):
                candidates.append(text)
    if candidates:
        short = [s for s in candidates if len(s.split()) <= 25]
        return (short or candidates)[0]
    return ""


def investigate(query, emit=print):
    emit("Looking up official OAuth documentation")
    name, domain, pages = discover(query, emit, fetch_public)
    rows, claims, unknowns = [], [], []
    for title, pattern, missing in TOPICS:
        row = {"title": title, "detail": missing, "actor":"you", "claims":[]}
        for url, content in pages.items():
            sentence = excerpt(content, pattern)
            if sentence:
                citation = "c" + str(len(claims) + 1)
                quote = " ".join(sentence.split()[:25])
                claims.append({"id":citation,"basis":"documented","text":sentence,"quote":quote,"url":url})
                row.update(detail=sentence, claims=[citation])
                break
        if not row["claims"]:
            unknowns.append(missing)
        rows.append(row)
    slug = re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")[:48] + "-docs"
    guide = {"name":name, "slug":slug, "kind":"docs-checklist", "website":"https://"+domain,
             "official_domains":[domain], "official_docs":list(pages),
             "investigated_at":datetime.date.today().isoformat(), "method":"Passages extracted from public provider documentation",
             "milestones":[{"title":"OAuth setup checklist","steps":rows}],
             "verdict":{"level":"unassessed","who_can_connect_without_review":rows[2]["detail"],
                        "calendar_wait":rows[3]["detail"]},
             "unknowns":unknowns, "claims":claims,
             "tests":[{"what":"Read public documentation","result":f"Retrieved {len(pages)} relevant page(s). No provider app was registered."}]}
    verify_guide(guide, pages)
    if official_doc_errors(guide):
        raise ValueError("Could not verify a provider passage. Try a direct OAuth setup page.")
    return guide
