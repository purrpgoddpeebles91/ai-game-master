"""Static contract checks for safe cross-source exact-title lookup."""
from pathlib import Path

app = (Path(__file__).resolve().parents[2] / "app.js").read_text()
checks = {
    "normalizes case, punctuation and diacritics": "normalize('NFKD')" in app and "toLowerCase()" in app and "replace(/\\s+/g,' ')" in app,
    "requires an exact normalized title match": "identityTitle(x.title)===key" in app,
    "excludes the current record and same-source matches": "x.id!==e.id&&identityTitle(x.title)===key&&x.source!==e.source" in app,
    "requires HTTPS source links": "x.source!==e.source&&https(x.url)" in app,
    "caps related records at eight": ".slice(0,8)" in app,
    "states title match is not identity or rights proof": "A shared title does not prove the same game, edition, platform, or rights." in app,
    "supports inspecting and comparing without merging": "Inspect record" in app and 'data-compare=' in app,
    "uses a responsive cross-source list": "sourceIdentityList" in app and ".sourceIdentityList" in (Path(__file__).resolve().parents[2] / "style.css").read_text(),
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + ": " + label)
assert all(checks.values()), "cross-source lookup contract failed"
