"""Web app with live generation via Vercel AI Gateway.  python -m agent.server -> http://localhost:8000"""
import collections, hmac, json, os, pathlib, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .investigate import investigate, ROOT, gemini_api_key

# Keep the documented name canonical while honoring the existing Vercel variable.
ACCESS_CODE = os.environ.get("ACCESS_CODE") or os.environ.get("Access", "")
SERVERLESS = bool(os.environ.get("VERCEL"))

def unavailable(gateway_token=None):
    """Why live generation is off, or None."""
    if SERVERLESS:
        if not gemini_api_key():
            return "Set GEMINI_API_KEY in Production (or use Access_key only if it is a Google AI Studio key) for no-card live research"
        if not ACCESS_CODE:
            return "ACCESS_CODE is not set on the server (required on a public host, to protect API usage)"
        return None
    if not (gateway_token or os.environ.get("AI_GATEWAY_API_KEY") or os.environ.get("VERCEL_OIDC_TOKEN")):
        return "Vercel AI Gateway auth is unavailable; link the project or set a local gateway credential"
    return None
PER_HOUR = int(os.environ.get("MAX_PER_HOUR", "10"))
recent, lock, running = collections.deque(), threading.Lock(), threading.Semaphore(2)

def all_guides():
    out = {}
    for d in (ROOT / "guides", ROOT / "guides" / "generated"):
        for f in sorted(d.glob("*.json")):
            try: out.setdefault(f.stem, json.loads(f.read_text()))
            except ValueError: pass
    return list(out.values())

class H(BaseHTTPRequestHandler):
    run = staticmethod(investigate)
    def log_message(self, *a): pass
    def send(self, code, body, ctype="application/json"):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/": return self.send(200, (ROOT / "docs" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/health":
            reason = unavailable(self.headers.get("x-vercel-oidc-token"))
            return self.send(200, json.dumps({"live": reason is None, "reason": reason, "needs_code": bool(ACCESS_CODE)}).encode())
        if path == "/api/guides": return self.send(200, json.dumps(all_guides()).encode())
        self.send(404, b'{"error":"not found"}')
    def do_POST(self):
        if self.path != "/api/generate": return self.send(404, b'{"error":"not found"}')
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n < 4000: raise ValueError
            body = json.loads(self.rfile.read(n)); query = str(body["query"]).strip()
            if not query: raise ValueError
        except Exception:
            return self.send(400, b'{"error":"send {\\"query\\": \\"app name or website\\"}"}')
        gateway_token = self.headers.get("x-vercel-oidc-token")
        reason = unavailable(gateway_token)
        if reason:
            return self.send(503, json.dumps({"error": reason}).encode())
        if ACCESS_CODE and not hmac.compare_digest(str(body.get("code", "")).encode(), ACCESS_CODE.encode()):
            return self.send(403, b'{"error":"wrong access code"}')
        with lock:
            now = time.time()
            while recent and now - recent[0] > 3600: recent.popleft()
            if len(recent) >= PER_HOUR: return self.send(429, b'{"error":"hourly generation limit reached"}')
            recent.append(now)
        if not running.acquire(blocking=False): return self.send(429, b'{"error":"two investigations already running; try again shortly"}')
        try:
            self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.send_header("Cache-Control", "no-store"); self.end_headers()
            out, finished, t0 = threading.Lock(), threading.Event(), time.time()
            def line(o):
                with out: self.wfile.write((json.dumps(o) + "\n").encode()); self.wfile.flush()
            def heartbeat():                        # one model call can run for minutes with nothing to report
                while not finished.wait(15):
                    try: line({"type": "progress", "message": f"Still working ({int(time.time() - t0)} s)"})
                    except OSError: return
            beat = threading.Thread(target=heartbeat, daemon=True); beat.start()
            try:
                if self.run is investigate:
                    g = self.run(query, emit=lambda m: line({"type": "progress", "message": m}), gateway_token=gateway_token)
                else:
                    g = self.run(query, emit=lambda m: line({"type": "progress", "message": m}))
                line({"type": "guide", "guide": g})
            except (BrokenPipeError, ConnectionResetError): pass
            except Exception as e: line({"type": "error", "message": str(e)[:500]})
            finally: finished.set(); beat.join(timeout=2)
        finally: running.release()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    reason = unavailable()
    status = "on" if reason is None else f"off: {reason}"
    print(f"http://localhost:{port}  (live generation {status})")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
