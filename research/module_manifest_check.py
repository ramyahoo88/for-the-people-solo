#!/usr/bin/env python3
"""Compare module card OPS/alignment metadata to GMT's linked card manifest.

Usage: python3 research/module_manifest_check.py /path/2006FtPcards.pdf
The manifest is a supplied input, not downloaded or redistributed by this script.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("manifest", type=Path)
parser.add_argument("--cards", type=Path, default=Path("data/module_cards.json"))
parser.add_argument("--result", type=Path, default=Path("data/module_manifest_comparison.json"))
args = parser.parse_args()
text = subprocess.check_output(["pdftotext", "-layout", str(args.manifest), "-"], text=True)
rows = {}
for m in re.finditer(r"^\s*(\d{1,3})\s+([UCB])\s+([123])\s+([^\n]+)", text, re.M):
    number = int(m[1])
    if number in rows:
        raise ValueError(f"Duplicate manifest row {number}")
    rows[number] = {"event_side": {"U": "USA", "C": "CSA", "B": "BOTH"}[m[2]], "ops": int(m[3])}
cards = json.loads(args.cards.read_text())
assert set(rows) == set(range(1, 131))
assert {c["number"] for c in cards} == set(rows)
differences = [{"number": c["number"], "module": {k: c[k] for k in ["ops", "event_side"]},
                "manifest": rows[c["number"]]} for c in cards
               if any(c[k] != rows[c["number"]][k] for k in ["ops", "event_side"])]
result = {
    "manifest_url": "https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf",
    "publisher_page": "https://www.gmtgames.com/p-1161-for-the-people-25th-anniversary-edition-2nd-printing.aspx",
    "manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
    "module_cards_sha256": hashlib.sha256(args.cards.read_bytes()).hexdigest(),
    "manifest_edition_label": "2006 Edition Card List (as linked by current GMT product page)",
    "rows_checked": len(rows), "fields_checked_per_row": ["ops", "event_side"],
    "matching_rows": len(rows)-len(differences), "differences": differences,
    "not_checked": ["Exact event text", "Current printing errata", "Artwork", "Removal conditions", "Timing"],
}
args.result.parent.mkdir(parents=True, exist_ok=True)
args.result.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
if differences:
    raise SystemExit(1)
