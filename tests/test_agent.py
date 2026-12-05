import json, pathlib, tempfile, unittest, threading, urllib.request
from http.server import ThreadingHTTPServer
from agent.verify import verify_guide, shape_errors
from agent.investigate import investigate
from agent.probe import assert_public
from agent import server

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://docs.example.com/oauth"
def guide(quote="Apps must be reviewed before public use."):
    return {"slug": "example", "name": "Example", "official_domains": ["example.com"], "official_docs": [URL], "verdict": {"level": "hard", "confidence": "high"},
            "milestones": [{"title": "m", "steps": [{"title": "s", "actor": "you", "claims": ["c1", "zz"]}]}],
            "claims": [{"id": "c1", "text": "t", "basis": "documented", "url": URL, "quote": quote}], "unknowns": []}
PAGE = "Intro. **Apps must be [reviewed](https://x) before** public use. End."

class Verify(unittest.TestCase):
    def test_match_through_markdown(self):
        g = guide(); r = verify_guide(g, {URL: PAGE})
        self.assertEqual(r["passed"], 1); self.assertEqual(r["dangling_refs"], ["zz"])
    def test_invented_quote_downgraded(self):
        g = guide("Review takes exactly three days."); verify_guide(g, {URL: PAGE})
        self.assertEqual(g["claims"][0]["basis"], "unverified"); self.assertEqual(g["verdict"]["confidence"], "low")
    def test_unfetched_page_downgraded(self):
        g = guide(); verify_guide(g, {})
        self.assertEqual(g["claims"][0]["basis"], "unverified")
    def test_third_party_is_not_documented(self):
        g = guide(); g["official_domains"] = ["other.com"]; verify_guide(g, {URL: PAGE})
        self.assertEqual(g["claims"][0]["basis"], "reported")

class Agent(unittest.TestCase):
    def test_loop_repairs_bad_quote(self):
        """Scripted model: fetch, bad quote, then fix. No network."""
        fetched = [{"type": "server_tool_use", "name": "web_fetch", "input": {"url": URL}},
                   {"type": "web_fetch_tool_result", "content": {"type": "web_fetch_result", "url": URL, "content": {"source": {"type": "text", "data": PAGE}}}}]
        sub = lambda g, i: {"type": "tool_use", "id": i, "name": "submit_guide", "input": {"guide": g}}
        replies = iter([{"stop_reason": "pause_turn", "content": fetched},
                        {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "p", "name": "probe_oauth", "input": {"domain": "example.com"}}]},
                        {"stop_reason": "tool_use", "content": [sub(guide("made up quote here"), "a")]},
                        {"stop_reason": "tool_use", "content": [sub(guide(), "b")]}])
        log = []
        with tempfile.TemporaryDirectory() as d:
            g = investigate("Example", emit=log.append, api=lambda p: next(replies), prober=lambda d_: [{"url": "u", "status": 404}], out_dir=d)
            self.assertTrue((pathlib.Path(d) / "example.json").exists())
        self.assertEqual(g["claims"][0]["basis"], "documented")
        self.assertIn("Evidence check: 0/1 quotes found in retrieved pages", log)

class Library(unittest.TestCase):
    def test_every_guide_is_well_formed(self):
        files = list((ROOT / "guides").glob("*.json")); self.assertGreaterEqual(len(files), 6)
        for f in files:
            g = json.loads(f.read_text()); ids = {c["id"] for c in g["claims"]}
            self.assertEqual(shape_errors(g), [], f.name)
            for m in g["milestones"]:
                for s in m["steps"]: self.assertLessEqual(set(s["claims"]), ids, f"{f.name}: {s['title']}")
            for x in g["requirements"] + g["gotchas"]: self.assertLessEqual(set(x["claims"]), ids, f.name)
            for c in g["claims"]:
                if c["basis"] in ("documented", "reported"): self.assertTrue(c["url"].startswith("https://") and c["quote"], f"{f.name} {c['id']}")

class Vercel(unittest.TestCase):
    def test_function_files_serve_and_require_code(self):
        import importlib.util, urllib.error
        from unittest import mock
        spec = importlib.util.spec_from_file_location("fn", ROOT / "api" / "generate.py"); fn = importlib.util.module_from_spec(spec); spec.loader.exec_module(fn)
        s = ThreadingHTTPServer(("127.0.0.1", 0), fn.handler); threading.Thread(target=s.serve_forever, daemon=True).start()
        o = urllib.request.build_opener(urllib.request.ProxyHandler({})); base = f"http://127.0.0.1:{s.server_port}"
        with mock.patch.object(server, "SERVERLESS", True), mock.patch.object(server, "ACCESS_CODE", ""), mock.patch.dict("os.environ", {"VERCEL_OIDC_TOKEN": "placeholder"}):
            self.assertFalse(json.load(o.open(base + "/api/health"))["live"])
            with self.assertRaises(urllib.error.HTTPError) as e: o.open(urllib.request.Request(base + "/api/generate", data=b'{"query":"Figma"}'))
            self.assertEqual(e.exception.code, 503); e.exception.close()
        self.assertGreaterEqual(len(json.load(o.open(base + "/api/guides"))), 6)
        s.shutdown(); s.server_close()

class Safety(unittest.TestCase):
    def test_probe_refuses_private(self):
        for u in ("https://127.0.0.1/x", "http://example.com/x", "https://169.254.169.254/"):
            with self.assertRaises(ValueError): assert_public(u)
    def test_server_streams_and_guards(self):
        from unittest import mock
        class T(server.H): run = staticmethod(lambda q, emit: (emit("working"), {"slug": "x", "name": q})[1])
        s = ThreadingHTTPServer(("127.0.0.1", 0), T); threading.Thread(target=s.serve_forever, daemon=True).start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        base = f"http://127.0.0.1:{s.server_port}"
        with mock.patch.dict("os.environ", {"AI_GATEWAY_API_KEY": "placeholder"}):
            out = opener.open(urllib.request.Request(base + "/api/generate", data=b'{"query":"Figma"}')).read().decode().splitlines()
        self.assertEqual([json.loads(l)["type"] for l in out], ["progress", "guide"])
        with self.assertRaises(urllib.error.HTTPError): opener.open(urllib.request.Request(base + "/api/generate", data=b"{}"))
        s.shutdown(); s.server_close()

if __name__ == "__main__":
    unittest.main()

