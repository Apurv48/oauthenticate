"""Embed guides/*.json into the page.  Writes dist/artifact.html (fragment) and docs/index.html (full page)."""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from agent.verify import shape_errors
guides = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((R / "guides").glob("*.json"))]
for g in guides:
    errors = shape_errors(g)
    if errors:
        raise SystemExit(f"{g.get('slug', 'guide')}: " + "; ".join(errors))
spec = (R / "docs" / "GUIDE_SCHEMA.md").read_text(encoding="utf-8")
data = json.dumps({"guides": guides, "schema": spec}).replace("<", "\\u003c")
page = (R / "web" / "app.html").read_text(encoding="utf-8").replace("/*__DATA__*/", data)
(R / "dist").mkdir(exist_ok=True)
(R / "dist" / "artifact.html").write_text(page, encoding="utf-8")
(R / "docs" / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}[hidden]{display:none!important}</style>\n' + page, encoding="utf-8")
print(f"built {len(guides)} guides, {len(page)//1024} KB")

