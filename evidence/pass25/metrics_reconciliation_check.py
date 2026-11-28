"""Validate reporting against the actual14/38/62 trace; no game actions."""
import ast
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.run_operator_pilot import operator_metrics
from src.simulation.state import WorldState


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


before = read("evidence/pass25/metrics_before.json")
pilot = "evidence/pass13/operator_pilot/"
history = read(pilot + "journal.json")
assert len(history["records"]) == before["accepted_records"] == 62
assert digest(history["records"]) == before["accepted_records_canonical_sha256"]
source = (ROOT / "scripts/run_operator_pilot.py").read_text()
apply = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "apply_choice")
assert sha256(ast.get_source_segment(source, apply).encode()).hexdigest() == before["apply_choice_source_sha256"]
watched = [pilot + "private_state.json", pilot + "public_USA_current.json", pilot + "public_CSA_current.json",
           pilot + "private_after_014.json", pilot + "private_after_038.json",
           "evidence/pass25/pre_metrics_terminal/private_state.json", "evidence/pass25/pre_metrics_terminal/journal.json"]
watched_before = {p: file_hash(p) for p in watched}
assert all(file_hash(p) == h for p, h in before["file_sha256"].items() if p.startswith(pilot))
cases = []
for index, path, total, completion in (
        (14, pilot + "private_after_014.json", 8, 0),
        (38, pilot + "private_after_038.json", 17, 0),
        (62, pilot + "private_state.json", 28, 1)):
    world = WorldState.from_dict(read(path))
    opaque_before = world.canonical_hash()
    prefix = {**history, "records": [r for r in history["records"] if r["index"] <= index]}
    first = operator_metrics(world, prefix)
    assert first == operator_metrics(world, prefix)
    assert world.canonical_hash() == opaque_before
    assert first["complete_games"] == first["completed_operator_scenarios"] == completion
    assert first["normal_plays_total"] == total
    assert first["normal_plays_current_turn"] == (11 if index == 62 else 0)
    assert first["automated_games"] == first["full_campaigns"] == first["new_games_from_replay"] == 0
    cases.append({"accepted_prefix": index, "state_turn": world.turn, "state_phase": world.phase,
                  "metrics": first, "opaque_state_hash_unchanged": opaque_before, "idempotent": True})
terminal_metrics = cases[-1]["metrics"]
terminal_state_hash = cases[-1]["opaque_state_hash_unchanged"]
assert terminal_state_hash == "d06592bfd707e058d740a2429ae8d43f4805ea1212b6d70836550f7d6f411a19"
exports = []
for number in (1, 2):
    run = subprocess.run([sys.executable, "scripts/run_operator_pilot.py", "show"], cwd=ROOT,
                         text=True, capture_output=True, timeout=60)
    (ROOT / f"evidence/pass25/metrics_show_{number:02}.txt").write_text(run.stdout + run.stderr)
    assert run.returncode == 0
    exported = json.loads(run.stdout)
    assert all(exported[k] == v for k, v in terminal_metrics.items())
    assert exported["accepted_operator_choices"] == 62 and exported["game_over_flag"] is True
    assert exported["normal_plays"] == exported["normal_plays_current_turn"] == 11
    assert {p: file_hash(p) for p in watched} == watched_before
    updated = read(pilot + "journal.json")
    assert len(updated["records"]) == 62 and digest(updated["records"]) == before["accepted_records_canonical_sha256"]
    assert all(updated[k] == v for k, v in terminal_metrics.items())
    for key, old_hash in before["original_top_metadata_field_sha256"].items():
        if key not in terminal_metrics:
            assert digest(updated[key]) == old_hash
    assert set(updated) - set(before["original_top_metadata_field_sha256"]) - {"records"} <= set(terminal_metrics)
    exports.append({"export": number, "metrics": terminal_metrics,
                    "journal_sha256": file_hash(pilot + "journal.json"),
                    "accepted_records_canonical_sha256": digest(updated["records"]),
                    "private_and_public_files_unchanged": True})
assert exports[0]["journal_sha256"] == exports[1]["journal_sha256"]
current = read(pilot + "journal.json")
changed_metadata = [k for k in set(current) - {"records"}
                    if k not in before["original_top_metadata_field_sha256"]
                    or digest(current[k]) != before["original_top_metadata_field_sha256"][k]]
assert set(changed_metadata) <= set(terminal_metrics)
out = {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(), "passed": True,
       "status": "actual_partial_prefixes_and_terminal_metadata_reconciled_without_game_changes",
       "actual_prefix_cases": cases, "terminal_show_exports": exports,
       "changed_history_top_metadata_keys": sorted(changed_metadata),
       "protected_file_sha256": watched_before, "protected_files_unchanged": True,
       "accepted_records": 62, "accepted_record_receipt_hashes_unchanged": True,
       "apply_choice_source_sha256_unchanged": before["apply_choice_source_sha256"],
       "terminal_state_hash_unchanged": terminal_state_hash,
       "terminal_public_outcome": {"winner": "DRAW", "rule": "13.2", "checkpoint": "turn_end"},
       "source_hashes": {p: file_hash(p) for p in before["file_sha256"] if p.startswith("scripts/")},
       "unit_methods_added": 0, "new_games_from_validation": 0,
       "scope": "Actual accepted prefixes14/38 remain incomplete; the same recorded terminal62 scenario counts once. Two reporting exports add no action, state change, policy-view field or game sample."}
(ROOT / "evidence/pass25/metrics_reconciliation.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps({"passed": True, "prefix_normal_totals": [8, 17, 28],
                  "prefix_completed_operator_scenarios": [0, 0, 1],
                  "current_turn_normal_plays": 11, "terminal_exports_idempotent": True,
                  "world_accepted_records_public_views_unchanged": True, "unit_methods_added": 0}))
