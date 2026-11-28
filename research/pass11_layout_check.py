"""Version-pinned pass11 geometry/navigation checks, with no cached-image dependency.

The visual receipt applies only to EXPECTED hashes. A changed PDF fails before any
receipt is written, so later versions cannot silently inherit historical review.
"""
from pathlib import Path
import hashlib
import json
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
EXPECTED = {
    "For_the_People_Battle_Aid.pdf": "3a7faf62a970bcc7a36d21437a35afc67ecdfc79b26478895bdcd7d527c2045f",
    "For_the_People_Bot_Rules.pdf": "b8e8e384dac0b9e511c181e59c0aded26f853029176c18d6240419222af650ba",
    "For_the_People_Confederate_Dispatches.pdf": "f58288494da8d7d0acb6be94c6093301f5bf01853c503727baa2ad65cb5c12bf",
    "For_the_People_Event_Guide.pdf": "1d03e4fcc4e9a5b44a4b14a4b75bbf741600fe372c62e97d0069d13fd5f1a80f",
    "For_the_People_Print_and_Play.pdf": "5292f3e1f4d51dd7a4ecf003bba79fce6f652e13ab1a12b20fe0f8d17cf56498",
    "For_the_People_Quick_Reference.pdf": "921001d342a8da809251dae23d003c44f8f2d61139d396de28bb13067bddd1bc",
    "For_the_People_Union_Dispatches.pdf": "58a356802b6bf6b636f04823c6a02e9633778e65fffa293d0e3c3c3e7ada8589",
}
actual = {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in EXPECTED}
assert actual == EXPECTED, "Pass11 visual receipt is version-specific: PDF hash changed; do not relabel a later snapshot."

CHECKS = []
def check(name, ok, detail=None):
    CHECKS.append({"name": name, "pass": bool(ok), "detail": detail})
def text(doc, page):
    return " ".join(doc[page - 1].get_text().split())

book = fitz.open(OUT / "For_the_People_Bot_Rules.pdf")
packet = fitz.open(OUT / "For_the_People_Print_and_Play.pdf")
PAGES = [11, 12, 13, 14, 15, 16]
check("exact_frozen_pdf_hashes", actual == EXPECTED, actual)
check("book_packet_page_counts", (len(book), len(packet)) == (19, 44), [len(book), len(packet)])
check("land_entry_vs_amphibious_real_crt_losses_printed", all(x in text(book, 11) for x in [
    "For a legal land overrun or ungarrisoned-fort land entry, apply 5.72/6.81",
    "without a fictional CRT battle.",
    "An ungarrisoned fort attacked by Amphibious Assault still resolves its real 6.81 CRT and casualties",
    "an automatic victory does not waive those losses.",
]))

geometry = {}
for doc, page_nums, label in [(book, PAGES, "book"), (packet, [1], "packet")]:
    for page_no in page_nums:
        page = doc[page_no - 1]
        spans = [s for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]]
        offenders = []
        for s in spans:
            x0, y0, x1, y1 = s["bbox"]
            if x0 < 0 or y0 < 0 or x1 > page.rect.width or y1 > page.rect.height or (y0 < 750 and y1 >= 750):
                offenders.append({"text": s["text"], "bbox": s["bbox"]})
        geometry[f"{label}_{page_no}"] = {
            "size_pt": [page.rect.width, page.rect.height],
            "max_body_bottom_pt": max(s["bbox"][3] for s in spans if s["bbox"][1] < 750),
            "min_font_pt": min(s["size"] for s in spans),
        }
        check(f"{label}_{page_no}: inside_page_and_footer_clearance", not offenders, offenders)

for page_no in PAGES:
    a, b = book[page_no - 1], packet[page_no]
    check(f"book_{page_no}: copied_packet_page_{page_no + 1}",
          a.get_text() == b.get_text() and a.rect == b.rect and
          a.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).samples == b.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).samples)
parts = [
    ("Bot rules", "For_the_People_Bot_Rules.pdf", 2, 20),
    ("Union Dispatches", "For_the_People_Union_Dispatches.pdf", 21, 23),
    ("Confederate Dispatches", "For_the_People_Confederate_Dispatches.pdf", 24, 26),
    ("Quick reference", "For_the_People_Quick_Reference.pdf", 27, 27),
    ("Battle prospect aid", "For_the_People_Battle_Aid.pdf", 28, 30),
    ("Event guide", "For_the_People_Event_Guide.pdf", 31, 44),
]
expected_toc = [[1, "Start here", 1]] + [[1, label, start] for label, _, start, _ in parts]
check("packet_exact_bookmarks", packet.get_toc() == expected_toc, packet.get_toc())
cover = text(packet, 1)
check("packet_printed_index_ranges", all(label in cover and (str(start) if start == end else f"{start}-{end}") in cover for label, _, start, end in parts))
destinations = []
for label, filename, start, end in parts:
    doc = fitz.open(OUT / filename)
    destinations.append({"label": label, "packet_start": start, "count": len(doc),
                         "pass": len(doc) == end - start + 1 and packet[start - 1].get_text() == doc[0].get_text()})
check("packet_destination_text_and_component_lengths", all(x["pass"] for x in destinations), destinations)

sources = ["docs/DESIGN_SPECIFICATION.md", "docs/FORCE_PROCEDURE.md", "scripts/build_printables.py", "scripts/build_packet.py"]
receipt = {
    "scope": "Pass11 targeted visual review of six changed current book pages and packet cover, plus version-specific self-contained geometry/navigation checks.",
    "renderer": {"library": "PyMuPDF/fitz", "version": fitz.VersionBind, "matrix": 1.5, "dpi": 108},
    "visually_reviewed_pages": {"For_the_People_Bot_Rules.pdf": PAGES, "For_the_People_Print_and_Play.pdf": [1]},
    "changed_page_identification": "Independent all19-page comparison against prior PDF 7c972c959adc4ad772ce49e2631c23bf0456ca11892dbffb3b5a846cff561480; evidence/pass11/layout_comparison.json. This check script does not need that previous PDF or cached page images.",
    "no_claims": ["No new full-book visual review", "No commercial-source equivalence audit", "No browser", "No physical print trial", "No measured decision time", "No campaign/balance result"],
    "pdf_sha256": actual,
    "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources},
    "geometry": geometry, "checks": CHECKS, "passed": all(x["pass"] for x in CHECKS),
    "new_confirmed_layout_defects": [],
}
assert receipt["passed"], json.dumps([x for x in CHECKS if not x["pass"]], indent=2)
destination = ROOT / "evidence/pass11/layout_audit.json"
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"passed": True, "checks": len(CHECKS), "book_pages_visually_reviewed": PAGES, "packet_cover_visually_reviewed": True}, indent=2))
