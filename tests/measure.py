"""Optional benchmark of text passed back into context. This is not total usage."""
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from skills.predict.scripts import ledger

try:
    import tiktoken
except ImportError:
    sys.exit("Optional dependency missing. Run python3 -m pip install tiktoken==0.12.0")
enc = tiktoken.get_encoding("o200k_base")


def tokens(text):
    return len(enc.encode_ordinary(text))


def row(title, full, focus):
    a, b = tokens(full), tokens(focus)
    print(f"{title:22} {a:>5} -> {b:>5}  {(1 - b/a)*100:.1f}%")


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


first = ledger.read_case(BASE / "examples/museum/before.json")
later = ledger.read_case(BASE / "examples/museum/update.json")
print("o200k_base  full -> selected  reduction")
row("all claims", compact(first), ledger.brief(first))
row("one claim", compact(first), ledger.brief(first, "C1"))
row("blind review, C1", compact(first), ledger.brief(first, "C1", blind=True))
row("version comparison", compact([first, later]), ledger.diff(first, later))
print("SKILL.md", tokens((BASE / "skills/predict/SKILL.md").read_text(encoding="utf-8")))
