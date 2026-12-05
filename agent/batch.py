"""Work through the 100-app backlog.  python -m agent.batch --limit 5"""
import argparse
from .investigate import investigate, slugify, ROOT

def main():
    a = argparse.ArgumentParser(); a.add_argument("--limit", type=int, default=3); n = a.parse_args().limit
    have = {f.stem for f in ROOT.glob("guides/**/*.json")}
    todo = [x.strip() for x in (ROOT / "apps" / "backlog.txt").read_text().splitlines() if x.strip() and not x.startswith("#")]
    todo = [x for x in todo if slugify(x) not in have][:n]
    for app in todo:
        try: investigate(app)
        except Exception as e: print(f"{app}: {e}")

if __name__ == "__main__":
    main()

