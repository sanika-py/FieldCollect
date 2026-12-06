import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = [p for d in ("backend/app", "backend/database") for p in (ROOT / d).rglob("*.py")]
FRONTEND = [p for p in (ROOT / "frontend/src").rglob("*.js*") if "components/ui" not in str(p)]


def hits(files, pattern):
    rx = re.compile(pattern)
    return [f"{p.relative_to(ROOT)}:{n}: {line.strip()[:90]}" for p in files for n, line in enumerate(p.read_text().splitlines(), 1) if rx.search(line) and "isinstance" not in line]


def test_no_float_arithmetic_on_money_in_backend():
    assert hits(BACKEND, r"\bfloat\(|:\s*float\b|->\s*float\b|Decimal\(\s*float|\bround\(") == []
    assert hits(BACKEND, r"_paise\w*\s*((?<!/)/(?!/)|\*\s*[0-9]*\.[0-9])|[0-9]\.[0-9]+\s*\*\s*\w*paise") == []


def test_no_float_arithmetic_on_money_in_frontend():
    assert hits(FRONTEND, r"parseFloat|Number\([^)]*(paise|amount)|\bpaise\w*\s*/\s*100|\.toFixed\([^)]*\)[^;]*paise|paise[^;]*\.toFixed|Math\.round\([^)]*paise") == []
