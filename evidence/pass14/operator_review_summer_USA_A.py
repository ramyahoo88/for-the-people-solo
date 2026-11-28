"""Independent actual Summer1861 Union StepA audit; no game mutation.

Retrospective replay snapshots are read only after the operator's choice and
accepted transition. The actor receives no private state or future randomness.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib, json, sys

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
    before=WorldState.from_dict(json.loads((folder/"private_after_014.json").read_text()))
    after=WorldState.from_dict(json.loads((folder/"private_after_015.json").read_text()))
    row=next(r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"]==15)
    choice=row["choice"]
    view=policy_view(before,"USA")
    graph=MapGraph.load()
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("actual pre and post journal hashes",before.canonical_hash()==row["before_state"] and after.canonical_hash()==row["after_state"])
    check("exact own public input hash",digest(view)==choice["public_view_hash"])
    check("no opposing hand or future RNG exposed",not any(k in view for k in ("opponent_hand","seed","deck","general_rng_state","dice_rng_state")))
    check("real Summer StepA only",before.turn==after.turn==2 and before.scenario==after.scenario=="1861" and before.phase==choice["phase"]=="reinforcement_A_USA" and after.phase=="reinforcement_A_CSA")
    check("both hands empty before Strategy deal",before.hands==after.hands=={"USA":[],"CSA":[]} and view["own_hand"]==[] and view["opponent_card_count"]==0)
    check("no card draw payment removal reshuffle",asdict(before.deck)==asdict(after.deck) and len(after.deck.draw_pile)==122)
    check("no dice or blindgeneral RNG consumed",before.dice_rng_state==after.dice_rng_state and before.general_rng_state==after.general_rng_state)
    check("no normal action or extra Strategy round",before.strategy_round==after.strategy_round==8 and before.normal_round==after.normal_round=={"USA":4,"CSA":4} and before.current_side is after.current_side is None)
    check("no blind general drawn placed or revealed",before.generals==after.generals and before.general_pools==after.general_pools and before.blind_arrivals==after.blind_arrivals==[])
    check("Army cavalry identity unmoved",before.armies==after.armies and before.cavalry==after.cavalry)
    check("no SW change",before.sw==after.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}})
    check("PC state forts capitals resources unchanged",before.state_control==after.state_control and before.border_first_control==after.border_first_control and before.capitals==after.capitals and before.available_forts==after.available_forts and before.destroyed_resources==after.destroyed_resources)
    check("no foreign intervention or hostile northern state capitals",not before.foreign_intervention and all(before.spaces[n].control!="CSA" for n,p in graph.nodes.items() if p["properties"].get("union_state_capital")))
    reductions=choice["phase_choices"]["arrivals"]["reductions"]
    check("actual zero regional reductions",reductions=={"EAST":0,"CENTRAL":0,"WEST":0} and row["receipt"]["details"]["controlled_union_capitals"]==[] and row["receipt"]["details"]["foreign_intervention_penalty"]==0)
    allocation=choice["phase_choices"]["arrivals"]["allocations"]
    check("exact entitled regional placements18",allocation=={"EAST":[["Washington, DC",8]],"CENTRAL":[["Zanesville",6]],"WEST":[["Urbana",4]]} and row["receipt"]["details"]["base"]=={"EAST":8,"CENTRAL":6,"WEST":4})
    expected={"Washington, DC":8,"Zanesville":6,"Urbana":4}
    exact=True
    for name,s in before.spaces.items():
        target=asdict(s)
        if name in expected:target["infantry"]["USA"]+=expected[name]
        exact &= target==asdict(after.spaces[name])
    check("only actual named new infantry appear",exact)
    check("actual Union17to35 Confederate15unchanged",before.total_infantry("USA")==17 and after.total_infantry("USA")==35 and before.total_infantry("CSA")==after.total_infantry("CSA")==15)
    check("destination strengths12 six four",after.spaces["Washington, DC"].infantry["USA"]==12 and after.spaces["Zanesville"].infantry["USA"]==6 and after.spaces["Urbana"].infantry["USA"]==4)
    check("regional placement geography",before.spaces["Zanesville"].state=="Ohio" and before.spaces["Urbana"].state=="Illinois")
    check("all arrival spaces controlled and free of enemySPfort",all(before.spaces[n].control=="USA" and before.spaces[n].infantry["CSA"]==0 and before.spaces[n].fort!="CSA" for n in expected))
    witnesses=[]
    def path_check(label,path,ids,north=False):
        path=tuple(path);ids=tuple(ids)
        check(label+" actual allfriendly spaces",all(before.spaces[n].control=="USA" and not before.spaces[n].infantry["CSA"] and before.spaces[n].fort!="CSA" for n in path))
        check(label+" exact sourcequalified rail links",len(ids)==len(path)-1 and all(any(other==b and edge["source_record_id"]==ident and "rail" in edge["modes"] for other,edge in graph.structural_neighbors(a,mode="rail",turn=2,ordinary_strategy_round=False)) for a,b,ident in zip(path,path[1:],ids)))
        if north:
            props=graph.nodes[path[-1]]["properties"]
            check(label+" real reviewed northern exit",graph.nodes[path[-1]]["reviewed"] is True and (props.get("north_exit_rail") is True or props.get("north_edge_rail_exit") is True))
        witnesses.append({"label":label,"path":list(path),"source_edge_ids":list(ids),"mode":"rail"})
    path_check("mandatoryWashington8railcondition",("Washington, DC","Baltimore","Wilmington, DE","Philadelphia"),("east:0018","east:0014","east:0011"),True)
    path_check("ZanesvilleCentralnorth",("Zanesville","Columbus, OH","Sidney"),("center:0031","center:0026"),True)
    path_check("UrbanaWestnorth",("Urbana","La Fayette"),("center:0007",),True)
    path_check("ZanesvillefutureArmyfeeder",("Zanesville","Coshocton","Pittsburgh","Johnstown","Lewistown","Harrisburg","York","Baltimore","Washington, DC"),("center:0032","center:0036","east:0001","east:0002","east:0003","east:0005","east:0008","east:0018"))
    path_check("UrbanafutureArmyfeeder",("Urbana","La Fayette","Greencastle","Indianapolis","Dayton","Columbus, OH","Coshocton","Pittsburgh","Johnstown","Lewistown","Harrisburg","York","Baltimore","Washington, DC"),("center:0007","center:0014","center:0016","center:0019","center:0027","center:0030","center:0036","east:0001","east:0002","east:0003","east:0005","east:0008","east:0018"))
    check("no witness relies on enemyWestVirginia or B&O",all(n not in {"Wheeling","Grafton","Franklin, WV","Parkersburg","Weston","Lewisburg"} for w in witnesses for n in w["path"]))
    supplies={n:SupplyResolver(before,graph,NavalResolver(before,graph)).loc("USA",n).to_dict() for n in expected}
    check("allactualdestinationLOCpositive",all(p["status"]=="supplied" for p in supplies.values()))
    check("actual usefulArmy goal15leaves3deficit not extra18bonus",len(before.armies)==1 and before.spaces["Washington, DC"].army is not None and before.spaces["Washington, DC"].infantry["USA"]==4 and not before.spaces["Washington, DC"].cavalry and 15-after.spaces["Washington, DC"].infantry["USA"]==3)
    check("discretionary regional theatre/name ties stated from actualfaceup",view["face_up_dispatch"]["id"]=="USA-14" and view["face_up_dispatch"]["theatres"]==["CENTER","WEST","EAST"] and view["face_up_dispatch"]["tie_direction"]=="descending")
    check("selectedCentralandWest highestprintedeligible regionalnames",max(n for n,s in before.spaces.items() if s.state=="Ohio")=="Zanesville" and max([n for n,s in before.spaces.items() if s.state=="Illinois"]+["St. Louis"])=="Urbana")
    check("mandatorysurplusislegalstaging not automatictransfer",sum(expected.values())==18 and expected["Zanesville"]+expected["Urbana"]==10 and 10-(15-12)==7 and before.used_strategic_infantry==after.used_strategic_infantry)
    after.validate()
    check("actual deck and board invariants validate",True)
    check("no completedgame or additionalturn",not after.game_over and after.result is None and after.turn==2)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":15,"choice":"SUMMER_A_USA","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"actual_before_state_hash":before.canonical_hash(),"actual_after_state_hash":after.canonical_hash(),"route_witnesses":witnesses,"positive_supply":supplies,
         "physical_result":{"USA_infantry":35,"CSA_infantry":15,"WashingtonDC":12,"Zanesville":6,"Urbana":4,"Armygoal":15,"remaining_Army_deficit":3,"unassigned_mandatoryregional_surplus_after_future3transfer":7},"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/graph.py","src/simulation/supply.py","docs/FORCE_PROCEDURE.md","data/simulation/map_east.json","data/simulation/map_center.json","evidence/pass13/operator_pilot/private_after_014.json","evidence/pass13/operator_pilot/private_after_015.json")},
         "limits":["One actual mandatory arrival segment, not an extra bot move","Army15isoriginalpolicygoal; no claimthatlargestArmyisuniversallybest","FutureStrategicMovement/generalarrivals/Strategydealnotperformedorassumed","Sourcequalifiedroutesnotcomplete2024physicalparityproof","Privatepostdecisionaccountingonly; nohiddenfactsfedtoactor"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_A_USA.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass14/operator_review_SUMMER_A_USA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    print(json.dumps({"choice":"SUMMER_A_USA","checks_passed":len(checks),"infantry":{"USA":35,"CSA":15},"completed_games":0}))


if __name__=="__main__":main()
