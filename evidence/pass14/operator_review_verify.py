"""Current dependency freeze of nine actual Summer transitions; no new plays."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,hashlib,json,sys,time

ROOT=Path(__file__).resolve().parents[2]
SCRIPTS=("operator_review_summer_USA_A.py","operator_review_summer_CSA_A.py","operator_review_summer_USA_B.py","operator_review_summer_CSA_B.py","operator_review_summer_USA_C.py","operator_review_summer_CSA_C_and_reveal.py","operator_review_summer_deal_and_initiative.py")
OUTPUTS=("SUMMER_A_USA","SUMMER_A_CSA","SUMMER_B_USA","SUMMER_B_CSA","SUMMER_C_USA","SUMMER_C_CSA","SUMMER_general_reveal","SUMMER_deal","SUMMER_initiative")


def main():
    runs=[];started=datetime.now(timezone.utc).isoformat()
    for name in SCRIPTS:
        path=ROOT/"evidence/pass14"/name;now=time.monotonic()
        r=subprocess.run([sys.executable,str(path)],cwd=ROOT,text=True,capture_output=True)
        runs.append({"script":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"exit_code":r.returncode,"elapsed_seconds":round(time.monotonic()-now,4),"stdout":r.stdout.strip(),"stderr":r.stderr.strip()})
    all_passed=all(r["exit_code"]==0 for r in runs)
    rows=[]
    if all_passed:
        for name in OUTPUTS:
            p=ROOT/"evidence/pass14"/("operator_review_"+name+".json");v=json.loads(p.read_text())
            rows.append({"transition":name,"actual_index":v["accepted_actual_index"],"contracts_passed":v["checks_passed"],"evidence_sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
        assert sum(v["contracts_passed"] for v in rows)==308
        assert [v["actual_index"] for v in rows]==list(range(15,24))
    out={"schema":1,"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),"reason":"Freeze check on current operator JSON/source-binding boundary and corrected independent privacy-token assertion; same nine actual transitions, not new samples","all_passed":all_passed,"runs":runs,"transitions":rows,"reinforcement_contracts":274,"deal_initiative_contracts":34,"total_contracts":sum(r["contracts_passed"] for r in rows),"unique_actual_reinforcement_steps":7,"unique_actual_deal_and_initiative_steps":2,"recorded_operator_policy_deviations":1,"resolved_IO_halts":1,"cumulative_historical_normal_plays_through23":8,"Summer_normal_plays_through23":0,"completed_game_turns":1,"completed_games":0,"win_rates_available":False,"one_sp_guard_adopted":False,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("scripts/run_operator_pilot.py","src/simulation/reinforcements.py","src/simulation/state.py","src/simulation/turns.py","src/simulation/controller.py","src/simulation/supply.py","src/simulation/naval.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","research/pass14_operator_review.md","evidence/pass13/operator_pilot/private_after_023.json")},
         "limits":["No change or rerun of frozenPass13reviewfiles","Operatorpilotremainsimperfectpaper-policyexecution; legaldoesnotmeanallbotchoicesconformant","Currentactualstatehasprivate5cardhands; thisverificationpublishesnoidentities","AnyactualSummernormalplaysafterindex23areoutside thisfrozencheckpoint"]}
    (ROOT/"evidence/pass14/operator_review_verification.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:out[k] for k in ("all_passed","total_contracts","recorded_operator_policy_deviations","resolved_IO_halts","completed_games")}))
    if not all_passed:
        for r in runs:
            if r["exit_code"]:print(r["script"]+"\n"+r["stderr"])
        raise SystemExit(1)


if __name__=="__main__":main()
