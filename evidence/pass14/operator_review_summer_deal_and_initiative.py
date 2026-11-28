"""Actual normal Summer deal and first-side choice without publishing hands."""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    states={n:WorldState.from_dict(json.loads((folder/f"private_after_{n:03}.json").read_text())) for n in (21,22,23)}
    history=json.loads((folder/"journal.json").read_text())
    rows={r["index"]:r for r in history["records"] if r["index"] in (22,23)}
    b,a=states[21],states[22];row=rows[22]
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("actual Summerdeal preposthashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact ownedpublic beforedealhash",digest(policy_view(b,"CSA"))==row["choice"]["public_view_hash"])
    check("realdealaftercompletedReinforcementtoinitiative",b.phase==row["choice"]["phase"]=="deal" and a.phase=="initiative" and b.turn==a.turn==2)
    check("noheldcarryoverorunresolvedcard",b.hands=={"USA":[],"CSA":[]} and b.deck.resolving==a.deck.resolving==[])
    check("exactofficial fiveeach actualnormalhands",len(a.hands["USA"])==len(a.hands["CSA"])==5 and row["receipt"]["details"]["hand_size"]=={"USA":5,"CSA":5})
    #Only these ten ALREADY dealt cards are compared, with no identities in
    #the review output. The remaining future order is checked only for equality.
    consumed=list(reversed(b.deck.draw_pile[-10:]))
    check("actual tenconsumedcards followdocumented alternatingconvention",a.hands["USA"]==consumed[0::2] and a.hands["CSA"]==consumed[1::2])
    check("drawpile122to112 existingfutureorderunchanged",len(b.deck.draw_pile)==122 and len(a.deck.draw_pile)==112 and a.deck.draw_pile==b.deck.draw_pile[:-10])
    check("exacttennewdraws noStrategyreshuffle",a.deck.draws==b.deck.draws+10 and a.deck.shuffle_count==b.deck.shuffle_count and a.deck.rng_state==b.deck.rng_state and b.deck.reshuffle_before_next_turn is a.deck.reshuffle_before_next_turn is False)
    check("previous8discardsandallremovedzonesunchanged",a.deck.discard==b.deck.discard==[58,17,66,61,64,16,35,98] and a.deck.removed==b.deck.removed==[])
    check("ten distinctrealcards nohandduplication",len(set(a.hands["USA"]+a.hands["CSA"]))==10)
    check("Summerperturnnormalcountsreset onlyatdeal",b.normal_round=={"USA":4,"CSA":4} and a.normal_round=={"USA":0,"CSA":0} and b.strategy_round==8 and a.strategy_round==0)
    check("initiativependingnoactingfirstsideorCampaigncommitment",a.current_side is None and a.initiative_campaign is None)
    check("noDispatchrevealedbydeal",b.dispatch_state==a.dispatch_state)
    check("battleandgeneralRNG unchanged",b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state)
    check("no physicalboardgeneralsCavalryArmyorSPchange",all(asdict(v)==asdict(a.spaces[n]) for n,v in b.spaces.items()) and b.generals==a.generals and b.armies==a.armies and b.cavalry==a.cavalry and a.total_infantry("USA")==35 and a.total_infantry("CSA")==27)
    check("noSWPCfortcapitalresourcechange",b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and b.state_control==a.state_control and b.available_forts==a.available_forts and b.destroyed_resources==a.destroyed_resources and b.capitals==a.capitals and b.event_flags==a.event_flags)
    for side in ("USA","CSA"):
        public=policy_view(a,side)
        check(side+"ownhandonlyopponentcountnotidentities",public["own_hand"]==a.hands[side] and public["opponent_card_count"]==5 and not any(k in public for k in ("hands","opponent_hand","deck","seed","dice_rng_state","general_rng_state")))
    check("actualreceiptpublisheshandsizesonly",set(row["receipt"]["details"])=={"turn","hand_size","private_identities"})
    a.validate();check("all130cardsandphysicalstate invariants",True)
    dealout={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":22,"phase":"deal","checks_passed":len(checks),"checks":checks,"public_view_hash":row["choice"]["public_view_hash"],"actual_before_state":b.canonical_hash(),"actual_after_state":a.canonical_hash(),"hand_sizes":{"USA":5,"CSA":5},"Strategy_draw_count":112,"hand_identities_written":False,"new_normal_plays":0,"completed_games":0}

    b,a=states[22],states[23];row=rows[23];choice=row["choice"]
    checks=[]
    check("actualinitiative prepost hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exactCSA ownpublic firstsideinputhash",digest(policy_view(b,"CSA"))==choice["public_view_hash"])
    check("actualUnionfirst permittedunder3.31",choice["kind"]=="initiative" and choice["first_side"]=="USA" and b.phase=="initiative" and a.phase=="strategy" and a.current_side=="USA")
    check("noCampaigncommitment orfreeEC",row["receipt"]=={"initiative":"USA","campaign_card":None} and a.initiative_campaign is None and a.deck.resolving==[])
    check("bothrealhands andalldeckzonesunchanged",asdict(b.deck)==asdict(a.deck) and b.hands==a.hands and all(len(a.hands[side])==5 for side in ("USA","CSA")))
    check("zeroactualSummernormalplaysafterinitiative",a.normal_round==b.normal_round=={"USA":0,"CSA":0} and b.strategy_round==a.strategy_round==0)
    check("actualinitiativedidnotdrawDispatch",b.dispatch_state==a.dispatch_state)
    check("nobattle/general/card randomstep",b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state and b.deck.rng_state==a.deck.rng_state)
    check("nophysicalboard orpublicresourcechange",all(asdict(v)==asdict(a.spaces[n]) for n,v in b.spaces.items()) and b.generals==a.generals and b.armies==a.armies and b.cavalry==a.cavalry and b.sw==a.sw and b.available_forts==a.available_forts and b.capitals==a.capitals and b.state_control==a.state_control)
    check("historicaleightSpringnormalplaysnotlostbycounterreset",len([r for r in history["records"] if r["index"]<=23 and "card_number" in r["choice"]])==8)
    for index in (22,23):
        check("actualsourceinputbindingindex"+str(index),all(rows[index]["source_hashes"].get(p)==hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("scripts/run_operator_pilot.py","docs/DESIGN_SPECIFICATION.md","docs/FORCE_PROCEDURE.md")))
    a.validate();check("actualstatecardcomponentinvariants",True)
    check("noSummerturn scenarioorCampaigncompletion",a.turn==2 and not a.game_over and a.result is None)
    sourcepins={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/turns.py","src/simulation/state.py","src/simulation/controller.py","scripts/run_operator_pilot.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","evidence/pass13/operator_pilot/private_after_021.json","evidence/pass13/operator_pilot/private_after_022.json","evidence/pass13/operator_pilot/private_after_023.json")}
    dealout["source_hashes"]=sourcepins
    (ROOT/"evidence/pass14/operator_review_SUMMER_deal.json").write_text(json.dumps(dealout,indent=2)+"\n")
    initout={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":23,"phase":"initiative","checks_passed":len(checks),"checks":checks,"public_view_hash":choice["public_view_hash"],"actual_before_state":b.canonical_hash(),"actual_after_state":a.canonical_hash(),"public_first_side":"USA","Campaign_commitment":None,"hand_identities_written":False,"Summer_normal_plays":0,"historical_actual_normal_plays":8,"completed_games":0,"source_hashes":sourcepins,
             "limits":["UnionfirstislegalwhetherornotCSAheldaCampaign; no privatehandpropertyispublishedhere","TheactualpendingnormalDispatchpreparationisaseparatecontrollerstep,notaninitiativebonus","Only10alreadydealtcardscomparedprivately; nofuturecardqueriedforpolicy","OnecompletedSpringturnremainsapartial1861pilotwithrecordedpolicydeviations"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_initiative.json").write_text(json.dumps(initout,indent=2)+"\n")
    print(json.dumps({"deal_checks":dealout["checks_passed"],"initiative_checks":len(checks),"hand_sizes":{"USA":5,"CSA":5},"first_side":"USA","Summer_normal_plays":0,"historical_normal_plays":8,"completed_games":0}))


if __name__=="__main__":main()
