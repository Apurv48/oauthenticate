import json, pathlib, tempfile, unittest, threading, urllib.request
from http.server import ThreadingHTTPServer
from agent.verify import verify_guide, shape_errors, completeness_errors
from agent.investigate import investigate
from agent.probe import assert_public
from agent import server

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = "https://docs.example.com/oauth"
def guide(quote="Apps must be reviewed before public use."):
    """A complete guide: every section a library guide has, with the one sourced claim the tests check."""
    estimates = [{"id": f"e{i}", "text": "Rough estimate.", "basis": "estimate", "note": "rough"} for i in range(7)]
    return {"slug": "example", "name": "Example", "official_domains": ["example.com"], "official_docs": [URL],
            "developer_portal": "https://docs.example.com/apps", "own_app_advice": "Create your own app for testing.",
            "verdict": {"level": "hard", "confidence": "high", "who_can_connect_without_review": "Test users only",
                        "hands_on": "About 20 minutes", "calendar_wait": "None", "cost": "Free"},
            "milestones": [{"title": "m", "steps": [{"title": "s", "actor": "you", "claims": ["c1", "zz"]}]},
                           {"title": "m2", "steps": []}],
            "requirements": [{"item": "An account", "needed_for": "registration", "claims": ["c1"]}],
            "gotchas": [{"title": "g1", "detail": "d", "claims": ["c1"]}, {"title": "g2", "detail": "d", "claims": ["c1"]}],
            "blockers": [{"symptom": "s1", "what_to_do": "w1"}, {"symptom": "s2", "what_to_do": "w2"}],
            "claims": [{"id": "c1", "text": "t", "basis": "documented", "url": URL, "quote": quote}] + estimates,
            "unknowns": []}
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

class Completeness(unittest.TestCase):
    def test_complete_guide_passes(self):
        self.assertEqual(completeness_errors(guide()), [])
    def test_thin_guide_is_sent_back(self):
        g = guide(); g.pop("own_app_advice"); g["claims"] = g["claims"][:2]; g["blockers"] = []
        errs = completeness_errors(g)
        self.assertIn("own_app_advice is required", errs)
        self.assertIn("write at least 8 claims", errs)
        self.assertIn("write at least 2 blockers", errs)

class Agent(unittest.TestCase):
    def test_loop_repairs_bad_quote(self):
        """Scripted model in the Responses API shape: fetch, bad quote, then fix. No network."""
        def fc(name, args, i): return {"type": "function_call", "name": name, "arguments": json.dumps(args), "call_id": i}
        replies = iter([
            {"output": [fc("fetch_page", {"url": URL}, "f1")]},
            {"output": [fc("probe_oauth", {"domain": "example.com"}, "p1")]},
            {"output": [fc("submit_guide", {"guide": guide("made up quote here")}, "s1")]},
            {"output": [fc("submit_guide", {"guide": guide()}, "s2")]},
        ])
        sent = []
        def api(payload):
            sent.append(payload); return next(replies)
        log = []
        with tempfile.TemporaryDirectory() as d:
            g = investigate("Example", emit=log.append, api=api, prober=lambda d_: [{"url": "u", "status": 404}],
                            fetcher=lambda url: PAGE, out_dir=d)
            self.assertTrue((pathlib.Path(d) / "example.json").exists())
        self.assertEqual(g["claims"][0]["basis"], "documented")
        self.assertIn("Evidence check: 0/1 quotes found in retrieved pages", log)
        # the repair message reached the model as a function_call_output for the rejected call
        outs = [i for i in sent[-1]["input"] if i.get("type") == "function_call_output" and i["call_id"] == "s1"]
        self.assertTrue(outs and "failed the quote check" in outs[0]["output"])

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
    def test_function_serves_free_research(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("fn", ROOT / "api" / "generate.py")
        fn = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fn)
        s = ThreadingHTTPServer(("127.0.0.1", 0), fn.handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            base = f"http://127.0.0.1:{s.server_port}"
            health = json.load(opener.open(base + "/api/health"))
            self.assertTrue(health["live"])
            self.assertFalse(health["needs_code"])
            self.assertGreaterEqual(len(json.load(opener.open(base + "/api/guides"))), 6)
        finally:
            s.shutdown()
            s.server_close()

class Safety(unittest.TestCase):
    def test_probe_refuses_private(self):
        for u in ("https://127.0.0.1/x", "http://example.com/x", "https://169.254.169.254/"):
            with self.assertRaises(ValueError): assert_public(u)
    def test_server_streams_and_guards(self):
        class T(server.H): run = staticmethod(lambda q, emit: (emit("working"), {"slug": "x", "name": q})[1])
        s = ThreadingHTTPServer(("127.0.0.1", 0), T); threading.Thread(target=s.serve_forever, daemon=True).start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        base = f"http://127.0.0.1:{s.server_port}"
        out = opener.open(urllib.request.Request(base + "/api/generate", data=b'{"query":"Figma"}')).read().decode().splitlines()
        self.assertEqual([json.loads(l)["type"] for l in out], ["progress", "guide"])
        with self.assertRaises(urllib.error.HTTPError): opener.open(urllib.request.Request(base + "/api/generate", data=b"{}"))
        s.shutdown(); s.server_close()

if __name__ == "__main__":
    unittest.main()
