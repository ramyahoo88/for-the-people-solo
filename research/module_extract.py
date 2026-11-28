#!/usr/bin/env python3
"""Extract factual metadata from the user-supplied For the People 3.5 module.

No artwork or embedded rulebook is copied into the output. Internal card text
is written separately under research/ and should be omitted from public packets.
Run: python3 research/module_extract.py /path/to/module.zip --output .
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_decorators(s: str) -> list[str]:
    """VASSAL decorators nest tab separators one escape level at a time.

    A replacement trait can contain its own encoded piece and encoded tabs.
    Only consume the next expected top-level separator depth, skipping those
    inside a nested serialized piece. A simple split on every tab is wrong.
    """
    result, start, expected = [], 0, 0
    for match in re.finditer(r"(\\*)\t", s):
        if len(match.group(1)) == expected:
            result.append(s[start:match.start()])
            start, expected = match.end(), expected + 1
    result.append(s[start:])
    return result


def unescape(s: str) -> str:
    # Here only readable values are consumed; no strings are evaluated as code.
    return re.sub(r"\\+([/,;])", r"\1", s)


def traits(raw: str) -> list[tuple[str, str]]:
    # Nested piece traits have escaped semicolons. The final plain piece trait
    # is the outer piece. Its trailing slash separates the type and state.
    start = raw.rfind("piece;;;")
    if start < 0:
        raise ValueError("No outer basic piece trait")
    end = next((m.start() for m in re.finditer(r"(?<!\\)/", raw[start:]) ), None)
    if end is None:
        raise ValueError("No outer type/state separator")
    end += start
    ty, st = split_decorators(raw[7:end]), split_decorators(raw[end+1:])
    if len(ty) != len(st):
        raise ValueError(f"Trait/state mismatch: {len(ty)} != {len(st)}")
    return list(zip(ty, st))


def marked(pairs: list[tuple[str, str]]) -> dict[str, str]:
    return {t.split(";", 2)[1]: unescape(s)
            for t, s in pairs if t.startswith("mark;")}


# Offensive/defensive ratings transcribed from a rendered contact sheet of the
# source sprites. These are factual counter values, not OCR guesses. The source
# PNG hashes below tie every transcription to the inspected face.
SPRITE_RATINGS = {
    "Banks": (0, 0), "Buell": (1, 1), "Burnside": (0, 1),
    "Butler": (0, 0), "Curtis": (0, 1), "Fremont": (0, 0),
    "Grant": (3, 3), "Halleck": (1, 1), "Hancock": (1, 1),
    "Hooker": (0, 1), "McClellan": (0, 2), "McDowell": (1, 1),
    "McPherson": (2, 1), "Meade": (1, 2), "Pope": (1, 0),
    "Reynolds": (1, 1), "Rosecrans": (1, 1), "Scofield": (1, 1),
    "Sherman": (3, 3), "Thomas": (2, 3), "Sheridan (infantry)": (3, 2),
    "Sheridan": (3, 2), "Pleasonton": (1, 2), "Stoneman": (1, 1),
    "Kilpatrick": (1, 1), "Mitchell": (1, 1),
    "A. Johnston": (1, 1), "A. P. Hill": (1, 1), "Beauregard": (1, 1),
    "Bragg": (1, 0), "Early": (1, 1), "Ewell": (1, 1),
    "Hardee": (1, 1), "Hood": (1, 0), "Jackson": (3, 3),
    "J. Johnston": (1, 2), "Lee": (3, 3), "Longstreet": (2, 3),
    "Pemberton": (0, 1), "Polk": (0, 0), "Price": (0, 1),
    "Smith": (1, 1), "Van Dorn": (1, 0), "Forrest": (3, 3),
    "Morgan": (2, 1), "Stuart": (2, 2), "Wheeler": (1, 1),
    "Pegram": (1, 1), "Armstrong": (1, 1), "F. Lee": (1, 1),
    "Wharton": (1, 1),
}
CAVALRY_STRATEGY = {
    "Sheridan": 1, "Pleasonton": 2, "Stoneman": 2, "Kilpatrick": 1,
    "Mitchell": 2, "Forrest": 1, "Morgan": 1, "Stuart": 1,
    "Wheeler": 1, "Pegram": 2, "Armstrong": 2, "F. Lee": 1,
    "Wharton": 2,
}
STATES = ["Alabama", "Arkansas", "Florida", "Georgia", "Louisiana",
          "Mississippi", "North Carolina", "South Carolina", "Tennessee",
          "Texas", "Virginia", "Kentucky", "Missouri", "West Virginia",
          "DC", "Delaware", "Illinois", "Indiana", "Maryland", "New Jersey",
          "Ohio", "Pennsylvania"]
CONFEDERATE = set(STATES[:11])
BORDER = {"Kentucky", "Missouri", "West Virginia"}


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def extract(module: Path, out: Path) -> dict:
    original = module.read_bytes()
    with zipfile.ZipFile(io.BytesIO(original)) as archive:
        xml = archive.read("buildFile.xml")
        root = ET.fromstring(xml)
        cards, texts = [], []
        for slot in root.iter("VASSAL.build.widget.CardSlot"):
            entry = slot.get("entryName", "")
            if not re.match(r"^\d+ - ", entry):
                continue  # fourteen fort-pool CardSlots are not strategy cards
            pairs = traits(slot.text or "")
            marks = marked(pairs)
            card_number = int(entry.split(" - ", 1)[0])
            side = marks.get("Side", marks.get("cardside"))
            if side not in {"USA", "CSA", "BOTH"}:
                raise ValueError((entry, side))
            image_name = next(t.split(";")[3] for t, _ in pairs if t.startswith("piece;"))
            image_path = "images/" + image_name
            prototypes = [t.split(";", 1)[1] for t, _ in pairs if t.startswith("prototype;")]
            text = next((unescape(s) for t, s in pairs if t.startswith("PROP;cardtext;")), "")
            cards.append({
                "number": card_number, "title": marks["cardname"],
                "ops": int(marks["OPS"]), "event_side": side,
                "image_member": image_path,
                "image_sha256": sha256(archive.read(image_path)),
                "module_entry": entry, "module_gpid": slot.get("gpid"),
                "event_disposition_prototype": next((p for p in prototypes if p in {"Card Removed", "Card Discarded"}), None),
                "module_prototypes": prototypes,
                "authority": "Provided VASSAL 3.5 XML; not independent current-edition verification",
            })
            texts.append({"number": card_number, "title": marks["cardname"],
                          "event_text_from_provided_module": text})
        cards.sort(key=lambda c: c["number"])
        texts.sort(key=lambda c: c["number"])
        assert [c["number"] for c in cards] == list(range(1, 131))

        globals_ = {p.get("name"): dict(p.attrib)
                    for p in root.iter("VASSAL.build.module.properties.GlobalProperty")}
        main = next(m for m in root.iter("VASSAL.build.module.Map") if m.get("mapName") == "Map")
        slots_by_location = {}
        for stack in main.iter("VASSAL.build.module.map.SetupStack"):
            if stack.get("location"):
                slots_by_location.setdefault(stack.get("location"), []).extend(
                    list(stack.iter("VASSAL.build.widget.PieceSlot")))
        spaces, control_boxes = [], []
        for zone in main.iter("VASSAL.build.module.map.boardPicker.board.mapgrid.Zone"):
            state = zone.get("name")
            if state not in STATES:
                continue
            for region in zone.iter("VASSAL.build.module.map.boardPicker.board.Region"):
                name = region.get("name")
                record = {"name": name, "state": state,
                          "x": int(region.get("originx")), "y": int(region.get("originy")),
                          "source": "Main Map RegionGrid"}
                if name == state:
                    record["kind"] = "state_control_box"
                    control_boxes.append(record)
                    continue
                record["kind"] = "coastal_fort" if name.startswith(("Fort ", "Forts ")) else "space"
                record["initial_home_side"] = "CSA" if state in CONFEDERATE else (None if state in BORDER else "USA")
                metadata = []
                for slot in slots_by_location.get(name, []):
                    raw = slot.text or ""
                    if "prototype;Empty Space" in raw:
                        metadata.append({"entry": slot.get("entryName"),
                                         "prototype": re.search(r"prototype;([^\t]+)", raw).group(1)})
                record["module_empty_space_markers"] = metadata
                resource = globals_.get("Site " + name)
                if resource:
                    record["confederate_resource_value_module"] = int(resource["initialValue"])
                record["edges"] = None
                spaces.append(record)
        assert len(spaces) == 244

        generals = []
        for proto in root.iter("VASSAL.build.module.PrototypeDefinition"):
            name, raw = proto.get("name"), proto.text or ""
            if name not in SPRITE_RATINGS:
                continue
            pairs = traits(raw)
            marks = marked(pairs)
            side_proto = next(t.split(";", 1)[1] for t, _ in pairs
                              if t in {"prototype;USA General", "prototype;CSA General",
                                       "prototype;USA General Cav", "prototype;CSA General Cav"})
            imgs = re.findall(r";([^;\t]+\.png);", raw)
            sprite = "images/" + imgs[-1]
            cav = name in CAVALRY_STRATEGY
            strategy = CAVALRY_STRATEGY[name] if cav else int(marks["Strategy"])
            off, defense = SPRITE_RATINGS[name]
            generals.append({
                "name": name, "side": "USA" if side_proto.startswith("USA") else "CSA",
                "cavalry": cav, "strategy": strategy,
                "political": None if cav else int(marks["Rank"]),
                "offense": off, "defense": defense,
                "sprite_member": sprite, "sprite_sha256": sha256(archive.read(sprite)),
                "strategy_political_source": "Rendered source sprite" if cav else "Static XML marks Strategy/Rank",
                "battle_rating_source": "Manual visual transcription of rendered source sprite",
                "module_conditional_commands": any(t.startswith("hideCmd;") for t, _ in pairs),
                "current_edition_verified": False,
            })
        assert len(generals) == 51

        inventory = {
            "module_filename": module.name, "module_sha256": sha256(original),
            "buildFile_sha256": sha256(xml), "module_attributes": dict(root.attrib),
            "archive_members": len(archive.namelist()),
            "embedded_rulebook": {"member": "help/FTP-rules-2014.pdf",
                                   "sha256": sha256(archive.read("help/FTP-rules-2014.pdf"))},
            "main_map": {"member": "images/FTP map-2014C BR.png",
                         "sha256": sha256(archive.read("images/FTP map-2014C BR.png"))},
            "counts": {"strategy_cards": len(cards), "other_card_slots": 14,
                       "geographical_region_points": len(spaces)+len(control_boxes),
                       "playable_spaces_including_coastal_forts": len(spaces),
                       "state_control_boxes": len(control_boxes),
                       "named_general_faces_including_replacement_and_optional_variants": len(generals)},
            "limitations": [
                "No explicit adjacency/rail/river edge graph encoded in buildFile.xml. All edges remain null, not empty.",
                "Coordinates and state names are module metadata, not a verified 2024 map graph.",
                "Original card images and embedded rules are not included in generated metadata.",
                "Card text is held in a separate internal research file; use the player's physical card text as authority.",
                "Named general list includes replacement/optional variant faces, not a claim that all start in play.",
                "No current-edition card/general equivalence is implied by this extraction.",
            ],
        }
        write_json(out/"data/module_cards.json", cards)
        write_json(out/"research/module_card_text_internal.json", texts)
        write_json(out/"data/module_spaces.json", {"spaces": spaces, "state_control_boxes": control_boxes,
                                                 "graph_complete": False, "edge_count": None})
        write_json(out/"data/module_generals.json", generals)
        write_json(out/"data/module_properties.json", globals_)
        write_json(out/"data/module_inventory.json", inventory)
        return inventory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path)
    parser.add_argument("--output", type=Path, default=Path("."))
    args = parser.parse_args()
    print(json.dumps(extract(args.module, args.output), indent=2))
