"""One current-dependency rerun of the distinct retained pilot audit scripts."""
from pathlib import Path
from datetime import datetime, timezone
import subprocess, hashlib, json, sys, time

ROOT=Path(__file__).resolve().parents[2]
SCRIPTS=(
    "operator_review_checks.py",
    "operator_review_CSA_001_checks.py",
    "operator_review_second_round_checks.py",
    "operator_review_third_round_checks.py",
    "operator_review_USA_004_checks.py",
    "operator_review_spring_phase_checks.py",
    "operator_review_one_sp_probe.py",
)


def main():
    runs=[]
    started=datetime.now(timezone.utc).isoformat()
    for name in SCRIPTS:
        p=ROOT/"evidence/pass13"/name
        now=time.monotonic()
        result=subprocess.run([sys.executable,str(p)],cwd=ROOT,text=True,capture_output=True)
        runs.append({"script":str(p.relative_to(ROOT)),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"exit_code":result.returncode,"elapsed_seconds":round(time.monotonic()-now,4),"stdout":result.stdout.strip(),"stderr":result.stderr.strip()})
    output={"schema":1,"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),"reason":"Current-dependency freeze verification after naval source/Division integration; same unique actual plays, not new games", "runs":runs,
            "all_passed":all(r["exit_code"]==0 for r in runs),"normal_play_contracts":216,"mandatory_phase_contracts":82,"final_global_contracts":4,"separate_design_control_cases":15,
            "unique_actual_normal_plays":8,"unique_actual_mandatory_segments":6,"completed_game_turns":1,"completed_games":0,"win_rates_available":False,"one_sp_guard_adopted":False,
            "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/combat.py","src/simulation/military.py","src/simulation/division_live.py","src/simulation/division_move.py","src/simulation/battle.py","src/simulation/responses.py","src/simulation/naval.py","src/simulation/naval_actions.py","src/simulation/naval_retreat.py","src/simulation/supply.py","src/simulation/phase_actions.py","src/simulation/state_control.py","src/simulation/phases.py","src/simulation/turns.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","research/pass13_operator_review.md")}}
    (ROOT/"evidence/pass13/operator_review_verification.json").write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps({k:output[k] for k in ("all_passed","normal_play_contracts","mandatory_phase_contracts","final_global_contracts","separate_design_control_cases","completed_games")}))
    if not output["all_passed"]:
        for r in runs:
            if r["exit_code"]:print(r["script"]+"\n"+r["stderr"])
        raise SystemExit(1)


if __name__=="__main__":main()
