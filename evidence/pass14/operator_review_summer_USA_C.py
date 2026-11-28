"""Actual Union blind general placements: capacity, provenance and redaction.

No hidden identity is written to this review. Only already consumed identity
RNG steps are reconstructed after the accepted, precommitted destination list.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,random,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    b=WorldState.from_dict(json.loads((folder/"private_after_018.json").read_text()))
    a=WorldState.from_dict(json.loads((folder/"private_after_019.json").read_text()))
    row=next(r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"]==19)
    choice=row["choice"];details=row["receipt"]["details"];view=policy_view(b,"USA")
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exactactual beforeafter journal hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exactown public snapshot hash",digest(view)==choice["public_view_hash"])
    check("nootherhand orfutureRNG inactorinput",not any(k in view for k in ("opponent_hand","seed","deck","dice_rng_state","general_rng_state")))
    check("actual Summer Unionblindphase toCSAblindphase",b.turn==a.turn==2 and b.phase==choice["phase"]=="reinforcement_C_USA" and a.phase=="reinforcement_C_CSA")
    check("noStrategydeal/cardpayment/normalaction",b.hands==a.hands=={"USA":[],"CSA":[]} and asdict(b.deck)==asdict(a.deck) and b.strategy_round==a.strategy_round==8 and b.normal_round==a.normal_round=={"USA":4,"CSA":4})
    check("no battleorblockade dice",b.dice_rng_state==a.dice_rng_state)
    check("explicit7regular announceddestinations beforedraw",choice["phase_choices"]["generals"]["placements"]==[["regular","Washington, DC"] for _ in range(7)] and details["cohort_counts"]=={"regular":7,"cavalry":0})
    #Printed turn2 cohort is public; the auditor uses its eligible identities
    #only to reconstruct the seven ALREADY consumed selections after decision.
    scheduled=["McClellan","Rosecrans","Pope","Halleck","Buell","Banks","Burnside"]
    check("actual printed7future regularcohort no cavalry",all(b.generals[n]["side"]=="USA" and b.generals[n]["status"]=="future" and not b.generals[n]["cavalry"] for n in scheduled))
    check("noactualdue returningUniongenerals",not any(g["side"]=="USA" and g.get("status") in ("return","returning") and g.get("return_turn",g.get("arrival_turn",999))<=2 for g in b.generals.values()))
    check("firstregularneed isactualArmy missing subordinate",len(b.armies)==1 and b.spaces["Washington, DC"].army is not None and b.armies[b.spaces["Washington, DC"].army]["commander"]=="McDowell" and not b.armies[b.spaces["Washington, DC"].army].get("subordinates") and b.objectives["USA"]=={"target":None,"plays_remaining":0})
    check("subsequent largestpublicsuppliedforce remainsDC15",b.spaces["Washington, DC"].infantry["USA"]==15 and all(s.infantry["USA"]<15 for n,s in b.spaces.items() if n!="Washington, DC"))
    graph=MapGraph.load()
    positive=SupplyResolver(b,graph,NavalResolver(b,graph)).loc("USA","Washington, DC")
    check("actual arrival destination supplycontrolSPproof",positive.status=="supplied" and b.spaces["Washington, DC"].control=="USA" and not b.spaces["Washington, DC"].infantry["CSA"])
    check("exactall7capacitychecks existing1newtotals2through8",len(b.spaces["Washington, DC"].generals)==1 and all(1+i<=15 for i in range(1,8)) and len(a.spaces["Washington, DC"].generals)==8)
    check("eightgenerals validArmydensity GlessequalSPplus3",len(a.spaces["Washington, DC"].generals)<=a.spaces["Washington, DC"].infantry["USA"]+3)
    public_tokens=[{"side":"USA","pool":"regular","space":"Washington, DC","slot":i,"first_for_leaderless_army":False} for i in range(1,8)]
    check("publicreceipt tokens noidentity andno leaderlesscommandshortcut",details["public_placements"]==public_tokens and all("general" not in t for t in details["public_placements"]))
    check("actual7hiddenarrivals allregularDC unrevealed",len(a.blind_arrivals)==7 and [{k:v for k,v in r.items() if k!="general"} for r in a.blind_arrivals]==public_tokens and all(a.generals[r["general"]]["status"]=="face_down" and a.generals[r["general"]]["revealed"] is False and a.generals[r["general"]]["space"]=="Washington, DC" for r in a.blind_arrivals))
    check("no hidden identity inprecommittedchoice",all(n not in json.dumps(choice) for n in scheduled))
    for side in ("USA","CSA"):
        public=policy_view(a,side)
        check(side+"view excludesall7arrivingidentitynames",all(n not in json.dumps(public) for n in scheduled))
        check(side+"view retainsknowncommander onlyDCspace",public["spaces"]["Washington, DC"]["generals"]==["McDowell"])
        check(side+"publicplacements allanonymous tokens",len(public["blind_arrivals"])==7 and all("general" not in r for r in public["blind_arrivals"]))
    rng=random.Random();rng.setstate(b.general_rng_state);pool=scheduled[:];drawn=[]
    for _ in range(7):drawn.append(pool.pop(rng.randrange(len(pool))))
    check("exactseven alreadyconsumed randomidentityselections",drawn==[r["general"] for r in a.blind_arrivals] and rng.getstate()==a.general_rng_state)
    check("normalUSAcohort exhausted CSAcohortnotconfiguredyet",a.general_pools["USA"]=={"regular":[],"cavalry":[]} and b.general_pools["CSA"]==a.general_pools["CSA"])
    check("actualcohortidentities unique andnoothergeneralschanged",len(set(drawn))==7 and all(b.generals[n]==a.generals[n] for n in b.generals if n not in drawn))
    board=True
    for n,s in b.spaces.items():
        target=asdict(s)
        if n=="Washington, DC":target["generals"]+=drawn
        board &= target==asdict(a.spaces[n])
    check("onlyprivateblindroster changes physicalinfantryunchanged",board and b.total_infantry("USA")==a.total_infantry("USA")==35 and b.total_infantry("CSA")==a.total_infantry("CSA")==28)
    check("no freecommandchange promotion ornewsubordinatesbeforereveal",b.armies==a.armies and a.armies[a.spaces["Washington, DC"].army]["commander"]=="McDowell")
    check("noCavalrySP conversionbeforereveal",b.cavalry==a.cavalry and a.spaces["Washington, DC"].infantry["USA"]==15)
    check("noSWPCfortresourcecapital/strategicbudgetchange",b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and b.available_forts==a.available_forts and b.destroyed_resources==a.destroyed_resources and b.capitals==a.capitals and b.state_control==a.state_control and b.used_strategic_infantry==a.used_strategic_infantry and b.event_flags==a.event_flags)
    a.validate()
    check("actualboarddeckcomponentinvariants",True)
    check("simultaneousreveal genuinelystillpending no gamecomplete",a.phase=="reinforcement_C_CSA" and len(a.blind_arrivals)==7 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":19,"choice":"SUMMER_C_USA","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"positive_LOC":positive.to_dict(),"public_placements":public_tokens,"physical_result":{"USA_infantry":35,"CSA_infantry":28,"DC_infantry":15,"DC_existing_visible_regular":1,"DC_unrevealed_regular":7,"commander_unchanged":"McDowell"},"hidden_identity_names_written":False,"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/state.py","src/simulation/controller.py","docs/FORCE_PROCEDURE.md","evidence/pass13/operator_pilot/private_after_018.json","evidence/pass13/operator_pilot/private_after_019.json")},
         "limits":["Sevenarrivalsareoneactualmandatoryphase,notsevenactionsorgames","Concentratingallarrivalsfollowscurrentoriginalpolicy,notproofoptimalcommanddistribution","Identityprivacyacceptedonlyuntilactualsimultaneousreveal; privateauditneverfeedsactor","Exactdrawreconstructionoccurredafteracceptedfullyprecommitteddestinationsequence"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_C_USA.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass14/operator_review_SUMMER_C_USA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    print(json.dumps({"choice":"SUMMER_C_USA","checks_passed":len(checks),"unrevealed_regular":7,"identities_private":True,"completed_games":0}))


if __name__=="__main__":main()
