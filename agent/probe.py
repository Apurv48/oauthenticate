"""Safe, unauthenticated look at a provider's public OAuth/MCP metadata. Registers nothing."""
import ipaddress, json, socket, urllib.request, urllib.error
from urllib.parse import urlsplit

PATHS = ["/.well-known/oauth-authorization-server", "/.well-known/openid-configuration",
         "/.well-known/oauth-protected-resource"]
KEYS = ["issuer", "authorization_endpoint", "token_endpoint", "registration_endpoint",
        "code_challenge_methods_supported", "grant_types_supported", "authorization_servers",
        "client_id_metadata_document_supported"]

def assert_public(url: str):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname:
        raise ValueError("only https URLs are probed")
    for info in socket.getaddrinfo(p.hostname, 443):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise ValueError("refusing non-public address")

class _Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def _get(url):
    assert_public(url)
    req = urllib.request.Request(url, headers={"User-Agent": "oauth-launch-guides-probe/1.0", "Accept": "application/json"})
    with urllib.request.build_opener(_Safe).open(req, timeout=8) as r:
        return r.status, r.read(200_000)

def probe(domain: str) -> list:
    domain = urlsplit(domain if "://" in domain else "https://" + domain).hostname or ""
    domain = domain.removeprefix("www.")
    hosts = [domain] + [f"{s}.{domain}" for s in ("mcp", "auth", "accounts", "api")]
    out = []
    for h in hosts:
        for path in PATHS:
            url = f"https://{h}{path}"
            try:
                status, body = _get(url)
                data = json.loads(body)
                found = {k: data[k] for k in KEYS if k in data}
                if found:
                    out.append({"url": url, "status": status, "metadata": found})
            except urllib.error.HTTPError as e:
                if h == domain: out.append({"url": url, "status": e.code})
            except Exception as e:                      # DNS failures on guessed subdomains are expected
                if h == domain: out.append({"url": url, "error": type(e).__name__})
    return out

def as_tests(results: list) -> list:
    hits = [r for r in results if r.get("metadata")]
    if not hits:
        return [{"what": f"Requested public OAuth metadata at {len(results)} well-known URLs", "result": "No metadata found. This does not show the app lacks OAuth."}]
    t = []
    for r in hits:
        m = r["metadata"]
        extra = "advertises dynamic client registration (an agent may be able to register a client; not attempted)" if m.get("registration_endpoint") else "no dynamic client registration advertised"
        t.append({"what": f"GET {r['url']}", "result": f"{r['status']}: metadata returned; {extra}."})
    return t

if __name__ == "__main__":
    import sys
    print(json.dumps(probe(sys.argv[1]), indent=2))

