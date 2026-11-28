"""Independent bounded PDF geometry/navigation receipt; no build or source changes."""
from pathlib import Path
import hashlib
import json
import re
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
EVIDENCE = ROOT / "evidence/pass09"
parts = [
    ("Bot rules", "For_the_People_Bot_Rules.pdf", 19),
    ("Union Dispatches", "For_the_People_Union_Dispatches.pdf", 3),
    ("Confederate Dispatches", "For_the_People_Confederate_Dispatches.pdf", 3),
    ("Quick reference", "For_the_People_Quick_Reference.pdf", 1),
    ("Battle prospect aid", "For_the_People_Battle_Aid.pdf", 3),
    ("Event guide", "For_the_People_Event_Guide.pdf", 14),
]
sources = [
    "docs/DESIGN_SPECIFICATION.md", "docs/FORCE_PROCEDURE.md",
    "docs/REACTIONS.md", "docs/QUICK_REFERENCE.md", "docs/BATTLE_AID.md",
    "data/event_policy.json", "data/dispatch_decks.json",
    "scripts/build_printables.py", "scripts/build_packet.py",
]
checks = []
def check(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})

packet = fitz.open(OUT / "For_the_People_Print_and_Play.pdf")
check("packet_page_count", len(packet) == 44, len(packet))
expected_toc = [[1, "Start here", 1]]
offset = 1
ranges = []
for label, filename, count in parts:
    doc = fitz.open(OUT / filename)
    check(f"{label}: page count", len(doc) == count, len(doc))
    expected_toc.append([1, label, offset + 1])
    check(f"{label}: bookmark destination text", packet[offset].get_text() == doc[0].get_text(),
          {"packet_page": offset + 1, "component_page": 1})
    end = offset + count
    page_range = str(offset + 1) if count == 1 else f"{offset + 1}-{end}"
    check(f"{label}: printed index", label in packet[0].get_text() and page_range in packet[0].get_text(), page_range)
    ranges.append({"section": label, "packet_pages": [offset + 1, end]})
    offset += count
check("exact_bookmarks", packet.get_toc() == expected_toc, packet.get_toc())
check("packet_index_exhaustive", offset == len(packet), ranges)

geometry = {}
for stem in ("For_the_People_Bot_Rules.pdf", "For_the_People_Event_Guide.pdf"):
    doc = fitz.open(OUT / stem)
    spans = []
    offenders = []
    body_bottom = []
    for page_no, page in enumerate(doc, 1):
        body = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    bbox = span["bbox"]
                    spans.append(span)
                    if bbox[0] < 0 or bbox[1] < 0 or bbox[2] > page.rect.width or bbox[3] > page.rect.height:
                        offenders.append({"page": page_no, "text": span["text"], "bbox": bbox})
                    if bbox[1] < 750:
                        body.append(bbox[3])
        body_bottom.append({"page": page_no, "max_body_bbox_bottom_pt": max(body)})
    check(f"{stem}: no offpage text", not offenders, offenders)
    check(f"{stem}: body clears footer rule at754pt", all(x["max_body_bbox_bottom_pt"] < 750 for x in body_bottom), body_bottom)
    geometry[stem] = {"page_size_pt": [doc[0].rect.width, doc[0].rect.height],
                      "min_font_pt": min(x["size"] for x in spans), "body_bottoms": body_bottom}

guide = fitz.open(OUT / "For_the_People_Event_Guide.pdf")
guide_text = "\n".join(p.get_text() for p in guide)
ids = [int(x) for x in re.findall(r"(?m)^(\d{3}) \|", guide_text)]
check("guide_all130_ids_once", sorted(ids) == list(range(1, 131)), {"count": len(ids), "ids": ids})
routines = [int(x) for x in re.findall(r"(?m)^(\d{1,2})\. [A-Z]", "\n".join(guide[i].get_text() for i in [11, 12, 13]))]
check("guide_all42_routines_once", sorted(routines) == list(range(1, 43)), {"count": len(routines), "ids": routines})

all_paths = [*sources, *["output/" + name for _, name, _ in parts], "output/For_the_People_Print_and_Play.pdf"]
hashes = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in all_paths}
receipt = {
    "scope": "Independent visual layout review plus bounded PDF geometry/navigation checks; no campaign, timing, physical print, browser or commercial source re-audit.",
    "renderer": {"library": "PyMuPDF/fitz", "version": fitz.VersionBind, "scale": 1.5, "dpi": 108},
    "visually_reviewed": {"For_the_People_Bot_Rules.pdf": list(range(1, 20)), "For_the_People_Event_Guide.pdf": list(range(1, 15)), "For_the_People_Print_and_Play.pdf": [1]},
    "reviewed_images": "tmp/pass09_layout only; transient images excluded from package evidence",
    "new_confirmed_player_impact_defects": [],
    "geometry": geometry, "checks": checks, "source_sha256": hashes,
    "passed": all(x["pass"] for x in checks),
}
EVIDENCE.mkdir(exist_ok=True)
(EVIDENCE / "layout_audit.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(json.dumps({"passed": receipt["passed"], "checks": len(checks), "failed": [x for x in checks if not x["pass"]]}, indent=2))
assert receipt["passed"]
