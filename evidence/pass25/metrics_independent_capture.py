"""Capture read-only baseline before metrics-writer freeze; execute no helpers."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/pass25/metrics_independent_baseline.json"


def file_hash(p):
    return sha256(p.read_bytes()).hexdigest()


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    base = ROOT / "evidence/pass25/baseline_v19"
    terminal = ROOT / "evidence/pass25/pre_metrics_terminal"
    provenance = json.loads((terminal / "PROVENANCE.json").read_text())
    old_provenance = json.loads((base / "PROVENANCE.json").read_text())
    sources = json.loads((base / "current_verification.json").read_text())["source_hashes"]
    script_names = ("run_operator_pilot.py", "verify_pass13.py", "verify.py", "recheck_legacy84.py")
    old_four = {"scripts/" + n: file_hash(base / n) for n in script_names}
    assert all(h == old_provenance["members"][p] for p, h in old_four.items())
    files = {n: file_hash(terminal / n) for n in provenance["files"]}
    assert files == provenance["files"]
    world_hash = canonical(json.loads((terminal / "private_state.json").read_text()))
    assert world_hash == provenance["final_canonical_hash"]
    history = json.loads((terminal / "journal.json").read_text())
    rows = history["records"]
    assert len(rows) == 62 and canonical(rows) == provenance["record_list_canonical_sha256"]
    count_identity = [{"index": r["index"], "command_present": "command" in r,
                       "command_or_legacy_default": r.get("command", "play"),
                       "choice_kind": r.get("choice", {}).get("kind"),
                       "row_sha256": canonical(r)} for r in rows]
    normal = [r for r in count_identity if r["command_or_legacy_default"] == "play" and r["choice_kind"] != "initiative"]
    assert len(normal) == 28
    public = {}
    for side in ("USA", "CSA"):
        name = f"public_{side}_current.json"
        w = json.loads((terminal / name).read_text())
        assert canonical(w["view"]) == w["public_view_hash"]
        public[side] = {"file_sha256": files[name], "view_hash": w["public_view_hash"], "view_keys": sorted(w["view"])}
    partials = {}
    for index, public_path, successor in (
        (14, "evidence/pass14/operator_review_SUMMER_A_USA_public_before.json", 15),
        (38, "evidence/pass22/public_USA_before039.json", 39),
    ):
        p = ROOT / public_path
        w = json.loads(p.read_text())
        next_row = next(r for r in rows if r["index"] == successor)
        opaque_path = ROOT / f"evidence/pass13/operator_pilot/private_after_{index:03}.json"
        opaque_hash = canonical(json.loads(opaque_path.read_text()))
        assert opaque_hash == next_row["before_state"]
        assert canonical(w["view"]) == w["public_view_hash"] == next_row["choice"]["public_view_hash"]
        assert w["view"]["game_over"] is False and w["view"]["result"] is None
        partials[str(index)] = {"public_path": public_path, "public_file_sha256": file_hash(p),
                                "public_view_hash": w["public_view_hash"], "next_record": successor,
                                "opaque_private_file_sha256": file_hash(opaque_path),
                                "opaque_world_canonical_sha256": opaque_hash,
                                "normal_plays_in_accepted_prefix": sum(r.get("command", "play") == "play" and r.get("choice", {}).get("kind") != "initiative" for r in rows[:index])}
    protected_history = {str(p.relative_to(ROOT)): file_hash(p)
                         for directory in (ROOT / "evidence/pass15", ROOT / "evidence/pass23")
                         for p in sorted(directory.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    result = {"status": "pre_writer_freeze_read_only_baseline", "old_four_script_sha256": old_four,
              "v19_game_and_input_source_pins": sources,
              "terminal_files": files, "opaque_terminal_world_canonical_sha256": world_hash,
              "accepted_record_list_sha256": canonical(rows), "accepted_record_identity_and_hash": count_identity,
              "history_top_without_records_sha256": canonical({k: v for k, v in history.items() if k != "records"}),
              "history_original_top_keys": sorted(history), "public": public, "partial_prefixes": partials,
              "historical_normal_play_count": len(normal), "legacy_missing_command_indices": [r["index"] for r in count_identity if not r["command_present"]],
              "initiative_record_indices": [r["index"] for r in count_identity if r["choice_kind"] == "initiative"],
              "protected_Pass15_and_Pass23_files": protected_history,
              "private_content_access": "Whole-file/canonical opaque hashes only; accepted-row count/identity/hash fields only; no hand/deck/random values inspected",
              "metrics_helper_guard_or_game_execution": False}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"baseline": str(OUT), "old_four_scripts": len(old_four), "accepted_rows": len(rows), "normal_plays": len(normal), "opaque_world_hash": world_hash, "metrics_helper_or_guard_executed": False}, indent=2))


if __name__ == "__main__":
    main()
