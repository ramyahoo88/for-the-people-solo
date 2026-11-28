"""Final targeted receipt after both root rebuilds; preserves baseline and first postfix."""
from pathlib import Path
import hashlib
import json
import re
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
# This human-rendered review belongs to its frozen pass09 artifacts. A later
# source edit needs its own visual review; do not overwrite that history with
# fresh hashes while retaining an old page-comparison claim.
basis=json.loads((ROOT/'evidence/pass09/layout_final_audit.json').read_text())
for relative,digest in basis['source_sha256'].items():
    if relative.startswith('output/') and relative.endswith('.pdf'):
        if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()!=digest:
            raise RuntimeError('Historical pass09 layout review: PDF changed; use the current pass-specific review. Receipt preserved.')
checks = []
def check(name, ok, detail=None):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})
def text(doc, page):
    return " ".join(doc[page - 1].get_text().split())

book = fitz.open(OUT / "For_the_People_Bot_Rules.pdf")
guide = fitz.open(OUT / "For_the_People_Event_Guide.pdf")
quick = fitz.open(OUT / "For_the_People_Quick_Reference.pdf")
packet = fitz.open(OUT / "For_the_People_Print_and_Play.pdf")
check("page_counts_unchanged", (len(book), len(guide), len(quick), len(packet)) == (19, 14, 1, 44))
check("main_fallback_eligible_event_before_discard", "or play a useful eligible event." in text(book, 2) and text(book, 2).index("or play a useful eligible event.") < text(book, 2).index("legally discard an eligible ordinary card."))
check("quick_fallback_eligible_event_before_discard", "including an eligible event, before legally discarding an eligible ordinary card." in text(quick, 1))
row_text = text(guide, 1).split("004 | Costly Mistake", 1)[1].split("005 | Dysentery", 1)[0]
ordered = ["at least two subordinate generals", "highest vulnerable subordinate offense+defense", "then cavalry subordinate present", "then more vulnerable subordinates", "then proximity to the active objective"]
check("row4_canonical_ranking_order", all(x in row_text for x in ordered) and [row_text.index(x) for x in ordered] == sorted(row_text.index(x) for x in ordered), row_text)
routine17 = text(guide, 12).split("17. Enemy Army Roster", 1)[1]
check("routine17_unchanged_ranking", "highest-rated vulnerable subordinate (offense+defense), then cavalry subordinate present, then more vulnerable subordinates, then nearest current plan" in routine17, routine17)
helper_path = OUT / "For_the_People_Dispatch_Helper.html"
html = helper_path.read_text()
check("helper_reference_explicit_fallback", "include eligible events among the useful fallbacks before discarding" in html)
helper_data = json.loads(re.search(r"const DATA=(.*);", html).group(1))
policy = json.loads((ROOT / "data/event_policy.json").read_text())
canonical = next(x for x in policy["cards"] if x["number"] == 4)
def find_card4(x):
    if isinstance(x, dict):
        if x.get("number") == 4 and "guidance" in x:
            return x
        for value in x.values():
            hit = find_card4(value)
            if hit is not None:
                return hit
    if isinstance(x, list):
        for value in x:
            hit = find_card4(value)
            if hit is not None:
                return hit
    return None
check("helper_card4_matches_canonical_guidance", find_card4(helper_data)["guidance"] == canonical["guidance"])
check("guide_intro_explicit_full_fallback", "return to the main legal fallback: check useful OC plays and other eligible held events before a permitted discard." in text(guide, 1))
helper_cards = helper_data["events"]
check("helper_all130_full_fallback_references", len(helper_cards) == 130 and all("main legal fallback, including other useful eligible held events before a permitted discard" in row["fallback"] for row in helper_cards))
check("source_all130_full_fallback_references", len(policy["cards"]) == 130 and all("main legal fallback, including other useful eligible held events before a permitted discard" in row["fallback"] for row in policy["cards"]))
check("helper_all130_fallbacks_match_canonical", {row["number"]: row["fallback"] for row in helper_cards} == {row["number"]: row["fallback"] for row in policy["cards"]})


reviewed = [(book, [2, 3, 4], "book"), (guide, [1], "guide"), (quick, [1], "quick")]
for doc, pages, label in reviewed:
    for page in pages:
        offenders = []
        for block in doc[page - 1].get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    x0, y0, x1, y1 = span["bbox"]
                    if x0 < 0 or y0 < 0 or x1 > 612 or y1 > 792 or (y0 < 750 and y1 >= 750):
                        offenders.append(span["text"])
        check(f"{label}_{page}: body/page geometry", not offenders, offenders)
for doc, component, combined in [(book, 2, 3), (book, 3, 4), (book, 4, 5), (guide, 1, 31), (quick, 1, 27)]:
    a, b = doc[component - 1], packet[combined - 1]
    check(f"packet_{combined}: changed component text", a.get_text() == b.get_text())
    check(f"packet_{combined}: changed component pixels", a.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).samples == b.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).samples)
expected_toc = [[1, "Start here", 1], [1, "Bot rules", 2], [1, "Union Dispatches", 21], [1, "Confederate Dispatches", 24], [1, "Quick reference", 27], [1, "Battle prospect aid", 28], [1, "Event guide", 31]]
check("packet_bookmarks_unchanged", packet.get_toc() == expected_toc)
hash_paths = [*sorted(OUT.glob("*.pdf")), helper_path, ROOT / "docs/DESIGN_SPECIFICATION.md", ROOT / "docs/QUICK_REFERENCE.md", ROOT / "data/event_policy.json", ROOT / "scripts/build_helper.py"]
receipt = {"scope": "Final second postfix only; preserves the earlier frozen 33-page review and first postfix receipts.",
           "visually_reviewed_current_pages": {"For_the_People_Bot_Rules.pdf": [2, 3, 4], "For_the_People_Event_Guide.pdf": [1], "For_the_People_Quick_Reference.pdf": [1]},
           "current_book_guide_pages_pixel_identical_to_frozen": 29,
           "pixel_comparison_receipt": "evidence/pass09/layout_final_comparison.json",
           "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in hash_paths},
           "checks": checks, "passed": all(x["pass"] for x in checks), "new_confirmed_defects": []}
(ROOT / "evidence/pass09/layout_final_audit.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"checks": len(checks), "passed": receipt["passed"], "failed": [x for x in checks if not x["pass"]]}, indent=2))
assert receipt["passed"]
