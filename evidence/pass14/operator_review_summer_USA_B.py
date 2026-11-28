"""Actual Summer Union strategic transfer; retained I/O halt is not a play."""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,sys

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
    b=WorldState.from_dict(json.loads((folder/"private_after_016.json").read_text()))
    a=WorldState.from_dict(json.loads((folder/"private_after_017.json").read_text()))
    row=next(r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"]==17)
    halt=json.loads((folder/"halt_017.json").read_text())
    choice=row["choice"];details=row["receipt"]["details"];view=policy_view(b,"USA")
    graph=MapGraph.load();supply=SupplyResolver(b,graph,NavalResolver(b,graph))
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("actual beforeafter journal hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact own public input matches unchanged choice",digest(view)==choice["public_view_hash"] and halt["choice"]==choice)
    check("retained earlier halt had same unmutated actualbefore",halt["before_state"]==row["before_state"]==b.canonical_hash() and halt["completed"] is False and halt["winner"] is None and halt["error"]["class"]=="ValueError")
    check("halt documents only typedIOboundary error",halt["error"]["message"]=="Every strategic transfer must name an actual typed infantry move")
    check("actual Summer UnionStepB to CSAStepB",b.phase==choice["phase"]=="reinforcement_B_USA" and a.phase=="reinforcement_B_CSA" and b.turn==a.turn==2)
    check("no own or opposing hand identity available",view["own_hand"]==[] and view["opponent_card_count"]==0 and not any(k in view for k in ("opponent_hand","seed","deck","dice_rng_state","general_rng_state")))
    check("no card or normal action",asdict(b.deck)==asdict(a.deck) and b.hands==a.hands=={"USA":[],"CSA":[]} and b.strategy_round==a.strategy_round==8 and b.normal_round==a.normal_round=={"USA":4,"CSA":4} and b.current_side is a.current_side is None)
    check("no battle or blind general RNG",b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state)
    transfer={"origin":"Zanesville","destination":"Washington, DC","infantry":3,"mode":"ordinary"}
    check("actual exactly one threeinfantry transfer",choice["phase_choices"]["strategic"]==[transfer] and len(details["transfers"])==1 and all(details["transfers"][0][k]==v for k,v in transfer.items()))
    check("existingArmy twelve plus3 reaches15SPcap",b.spaces["Washington, DC"].army is not None and b.spaces["Washington, DC"].infantry["USA"]==12 and a.spaces["Washington, DC"].infantry["USA"]==15 and not a.spaces["Washington, DC"].cavalry)
    check("originalsource6drops3no identity stranded",b.spaces["Zanesville"].infantry["USA"]==6 and a.spaces["Zanesville"].infantry["USA"]==3 and not b.spaces["Zanesville"].generals and b.spaces["Zanesville"].army is None)
    check("source not capital or activeessentialobjective guard",b.capitals["USA"]!="Zanesville" and b.objectives["USA"]=={"target":None,"plays_remaining":0})
    check("greatest independent eligible surplus donor6",max((s.infantry["USA"],n) for n,s in b.spaces.items() if n!="Washington, DC")== (6,"Zanesville"))
    route=("Zanesville","Coshocton","Pittsburgh","Johnstown","Lewistown","Harrisburg","York","Baltimore","Washington, DC")
    ids=("center:0032","center:0036","east:0001","east:0002","east:0003","east:0005","east:0008","east:0018")
    check("actual exact declared route receipt",details["transfers"][0]["route"]["path"]==list(route) and details["transfers"][0]["route"]["edge_ids"]==list(ids) and details["transfers"][0]["route"]["status"]=="allowed")
    check("allactualroutefriendly no enemySPfort",all(b.spaces[n].control=="USA" and not b.spaces[n].infantry["CSA"] and b.spaces[n].fort!="CSA" for n in route))
    check("allactualroute sourcequalifiedrail availableturn2",all(any(other==destination and e["source_record_id"]==ident and "rail" in e["modes"] and supply._land_allowed("USA",origin,destination,e)[0] is True for other,e in graph.structural_neighbors(origin,mode="rail",turn=2,ordinary_strategy_round=False)) for origin,destination,ident in zip(route,route[1:],ids)))
    positive={n:supply.loc("USA",n).to_dict() for n in ("Zanesville","Washington, DC")}
    check("positive actual donor and recipient LOC",all(p["status"]=="supplied" for p in positive.values()))
    check("ordinaryfriendlyroute needs no neutralArmyorNavalexception",transfer["mode"]=="ordinary" and all(b.spaces[n].state!="West Virginia" for n in route) and not any(eid.endswith("bo") for eid in ids))
    exact=True
    for n,s in b.spaces.items():
        expected=asdict(s)
        if n=="Zanesville":expected["infantry"]["USA"]-=3
        if n=="Washington, DC":expected["infantry"]["USA"]+=3
        exact &= expected==asdict(a.spaces[n])
    check("exacttwofields change no arrivalorPC",exact)
    check("both actualinfantry totalsconserved",b.total_infantry("USA")==a.total_infantry("USA")==35 and b.total_infantry("CSA")==a.total_infantry("CSA")==28)
    check("real3of15 strategic budget only",details["used"]==3 and details["limit"]==15 and min(15-12,6,15)==3)
    tokens=details["transfers"][0]["infantry_tokens"]
    check("threeactualuniqueinfantry tokens markedonce",len(tokens)==len(set(tokens))==3 and not b.used_strategic_infantry["USA"] and a.used_strategic_infantry["USA"]==tokens and b.used_strategic_infantry["CSA"]==a.used_strategic_infantry["CSA"])
    check("no generalsArmycavalryblindarrival movement",b.generals==a.generals and b.armies==a.armies and b.cavalry==a.cavalry and b.blind_arrivals==a.blind_arrivals and b.general_pools==a.general_pools)
    check("noSWresourcefortcapitalstate change",b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and b.available_forts==a.available_forts and b.destroyed_resources==a.destroyed_resources and b.capitals==a.capitals and b.state_control==a.state_control and b.event_flags==a.event_flags)
    check("realArmyneed fulfilled stopsdespite12unusedcapacity",a.spaces["Washington, DC"].infantry["USA"]==15 and a.spaces["Zanesville"].infantry["USA"]+a.spaces["Urbana"].infantry["USA"]==7 and len(details["transfers"])==1)
    a.validate()
    check("actual allcomponent and deckinvariants",True)
    check("still no completedSummerturn orgame",a.turn==2 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":17,"choice":"SUMMER_B_USA","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"positive_supply":positive,"actualroute":list(route),"actualsourceedges":list(ids),"halt_retained":True,"original_choice_retained":True,"not_an_additional_normal_play":True,"physical_result":{"USA_infantry":35,"CSA_infantry":28,"WashingtonDC":15,"Zanesville":3,"Urbana":4,"used_strategic":3,"limit":15},"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","scripts/run_operator_pilot.py","src/simulation/services.py","src/simulation/graph.py","src/simulation/supply.py","docs/FORCE_PROCEDURE.md","evidence/pass13/operator_pilot/halt_017.json","evidence/pass13/operator_pilot/private_after_016.json","evidence/pass13/operator_pilot/private_after_017.json")},
         "limits":["Actual StepB transfer; neither a card action nor an extra game sample","RetainedIOboundary halt is evidenceofneededadaptercorrection; selectedmovementdidnotchange","Goal15remainsoriginalpolicy and notproofbalancedoroptimalplay","Futurearrivinggeneralidentities/cardsstillblindandunqueried"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_B_USA.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass14/operator_review_SUMMER_B_USA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    print(json.dumps({"choice":"SUMMER_B_USA","checks_passed":len(checks),"infantry":{"USA":35,"CSA":28},"used_strategic":3,"completed_games":0}))


if __name__=="__main__":main()
