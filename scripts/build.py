"""Embed guides/*.json into the page.  Writes dist/artifact.html (fragment) and docs/index.html (full page)."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
guides = [json.loads(f.read_text()) for f in sorted((R / "guides").glob("*.json"))]
spec = (R / "docs" / "GUIDE_SCHEMA.md").read_text()
data = json.dumps({"guides": guides, "schema": spec}).replace("<", "\\u003c")
page = (R / "web" / "app.html").read_text().replace("/*__DATA__*/", data)
(R / "dist").mkdir(exist_ok=True)
(R / "dist" / "artifact.html").write_text(page)
(R / "docs" / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}[hidden]{display:none!important}</style>\n' + page)
print(f"built {len(guides)} guides, {len(page)//1024} KB")
