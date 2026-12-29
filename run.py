"""Command line version.

  python run.py                       process every PDF in invoices/ from a clean start
  python run.py invoices/05*.pdf      process specific files, showing each step
  add --offline to skip the AI call, --keep to keep earlier results
"""
import sys
from pathlib import Path

from dotenv import load_dotenv

from apdesk.pipeline import run
from apdesk.store import ROOT, Store

load_dotenv(ROOT / ".env")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
flags = {a for a in sys.argv[1:] if a.startswith("--")}
files = [f for a in sys.argv[1:] if not a.startswith("--") for f in (sorted(Path().glob(a)) if "*" in a else [Path(a)])]
detail = bool(files)
store = Store()
if "--keep" not in flags:
    store.reset()
for f in files or sorted((ROOT / "invoices").glob("*.pdf")):
    print(f"\n{f.name}")
    gen = run(f, store, use_ai="--offline" not in flags)
    while True:
        try:
            s = next(gen)
            if detail:
                print(f"  {({'ok': '+', 'note': '!', 'problem': 'x'})[s.level]} {s.name:<24} {s.summary}  ({s.ms} ms)")
        except StopIteration as e:
            r = e.value
            break
    if detail:
        for c in r.checks:
            print(f"      {c.status:<5} {c.name:<24} {c.detail}")
    print(f"  => {r.decision}  [{r.owner}]\n     {r.headline}\n     Next: {r.next_action}")
