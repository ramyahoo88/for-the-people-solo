"""Independent actual CSA Summer StepA: state quotas, ports and used dice.

The review occurs after the operator's accepted choice. Dice are reconstructed
only for the four already executed rolls; no future roll is queried or shared.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime, timezone
from collections import deque
import hashlib, json, random, sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def friendly_rail(state,graph,origin,target):
    resolver=SupplyResolver(state,graph,NavalResolver(state,graph))
    todo=deque([(origin,(origin,),())]);seen={origin}
    while todo:
        name,path,ids=todo.popleft()
        if name==target:return {"path":list(path),"edge_ids":list(ids)}
        for other,edge in graph.structural_neighbors(name,mode="rail",turn=2,ordinary_strategy_round=False):
            s=state.spaces[other]
            if other in seen or s.control!="CSA" or s.infantry["USA"] or s.fort=="USA":continue
            allowed,_=resolver._land_allowed("CSA",name,other,edge)
            if allowed is not True:continue
            seen.add(other);todo.append((other,path+(other,),ids+(edge["source_record_id"],)))
    return None


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    b=WorldState.from_dict(json.loads((folder/"private_after_015.json").read_text()))
    a=WorldState.from_dict(json.loads((folder/"private_after_016.json").read_text()))
    row=next(r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"]==16)
    choice=row["choice"];receipt=row["receipt"]["details"];view=policy_view(b,"CSA")
    graph=MapGraph.load();naval=NavalResolver(b,graph);supply=SupplyResolver(b,graph,naval)
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exact actual phase before after hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact own public actor input hash",digest(view)==choice["public_view_hash"])
    check("no opposing identity or random future in input",not any(k in view for k in ("opponent_hand","seed","deck","dice_rng_state","general_rng_state")))
    check("actual Summer CSA StepA only",b.turn==a.turn==2 and b.scenario==a.scenario=="1861" and b.phase==choice["phase"]=="reinforcement_A_CSA" and a.phase=="reinforcement_B_USA")
    check("no Strategy deal or normal action",b.hands==a.hands=={"USA":[],"CSA":[]} and b.strategy_round==a.strategy_round==8 and b.normal_round==a.normal_round=={"USA":4,"CSA":4} and b.current_side is a.current_side is None)
    check("actual deck unchanged",asdict(b.deck)==asdict(a.deck) and len(a.deck.draw_pile)==122)
    check("no blind general draw transfer or cavalry",b.generals==a.generals and b.general_pools==a.general_pools and b.general_rng_state==a.general_rng_state and b.blind_arrivals==a.blind_arrivals==[] and b.armies==a.armies and b.cavalry==a.cavalry)
    original_states={"Alabama","Arkansas","Florida","Georgia","Louisiana","Mississippi","North Carolina","South Carolina","Tennessee","Texas","Virginia"}
    check("all11 originalCSA states still CSA",all(b.state_control[n]=="CSA" for n in original_states))
    check("actual forts deny fullMississippi reduction",naval.mississippi_control() is False and b.spaces["New Orleans"].fort=="CSA" and b.spaces["Columbus, KY"].fort=="CSA" and receipt["mississippi_reduction"]==0)
    check("nine ordinary entitlement no lost units",receipt["ordinary_state_available"]==9 and receipt["lost_original_states"]==[] and receipt["lost_no_legal_state"]==0)
    arrivals=choice["phase_choices"]["arrivals"]
    state_names=arrivals["states"]
    check("actual9 distinct originalstate destinations",len(state_names)==len(set(state_names))==9 and len({b.spaces[n].state for n in state_names})==9 and all(b.spaces[n].state in original_states for n in state_names))
    check("no WVreinforcement and no uncontrolledMO orKYbonus",b.state_control["West Virginia"]=="CSA" and b.state_control["Missouri"] is None and b.state_control["Kentucky"] is None and arrivals["borders"]=={} and all(p["source"] not in ("West Virginia","Missouri","Kentucky") for p in receipt["placements"]))
    pro_union={"Clinton","Cleveland, TN","Knoxville","Rodgersville","Morgantown","Greenville, SC","Spartanburg","Alston"}
    check("no ProUnionarrival destination",all(n not in pro_union and not graph.nodes[n]["properties"].get("unionist_space") and not graph.nodes[n]["properties"].get("pro_union") for n in state_names))
    check("all9 friendly sites noUnionSPPCfort",all(b.spaces[n].control=="CSA" and not b.spaces[n].infantry["USA"] and b.spaces[n].fort!="USA" for n in state_names))
    supplied={n:supply.loc("CSA",n).to_dict() for n in state_names}
    check("positive actualLOC all9state sites",all(p["status"]=="supplied" for p in supplied.values()))
    public_paths=choice["source_checks"]["friendly_land_LOCs"]
    loc_witnesses=[]
    for name,path in public_paths.items():
        check("declared landLOC "+name+" allfriendly",all(b.spaces[n].control=="CSA" and not b.spaces[n].infantry["USA"] and b.spaces[n].fort!="USA" for n in path))
        links=[];valid=True
        for origin,destination in zip(path,path[1:]):
            options=[edge for other,edge in graph.structural_neighbors(origin,mode="land",turn=2,ordinary_strategy_round=False) if other==destination]
            allowed=[e for e in options if supply._land_allowed("CSA",origin,destination,e)[0] is True]
            valid &= bool(allowed)
            if allowed:links.append(allowed[0]["source_record_id"])
        check("declared landLOC "+name+" actual legal edges resourceend",valid and path[0]==name and b.spaces[path[-1]].resource_value>0 and not b.spaces[path[-1]].resource_destroyed)
        loc_witnesses.append({"space":name,"path":path,"source_edge_ids":links})
    zones=("North Atlantic","South Atlantic","East Gulf","West Gulf")
    ports=("Morehead City","Charleston, SC","Columbus, GA","Sabine City")
    check("actual four announced zone ports",arrivals["blockade"]==dict(zip(zones,ports)))
    expected_ports={
      "North Atlantic":{"Norfolk":False,"Morehead City":True,"Wilmington, NC":True},
      "South Atlantic":{"Charleston, SC":True,"Savannah":True,"Fernandina":True,"Jacksonville, FL":True},
      "East Gulf":{"Columbus, GA":True,"Pensacola":False,"St. Marks":False,"Mobile":True},
      "West Gulf":{"New Orleans":False,"Sabine City":True}}
    check("correct open closed statuses in each actualzone",{r["zone"]:r["ports"] for r in receipt["blockade"]}==expected_ports)
    for name in ports:
        path=public_paths[name]
        check("blockadeport "+name+" anotherresource witness",path[-1]!=name and b.spaces[path[-1]].resource_value>0 and b.spaces[name].control=="CSA" and not b.spaces[name].infantry["USA"])
    check("Charleston own coastalguard stillCSA",b.spaces["Fort Sumter"].control=="CSA" and b.spaces["Fort Sumter"].infantry["CSA"]==1)
    check("NorfolkNOandPensacola closed by actualguards",b.spaces["Fort Monroe"].control=="USA" and b.spaces["Forts St. Philip/Jackson"].control=="USA" and b.spaces["Fort Pickens"].control=="USA")
    check("StMarksnot activated by actualevent",b.event_flags.get("st_marks_blockade_runner",False) is False and expected_ports["East Gulf"]["St. Marks"] is False)
    check("closedrunnerNOLA stilllegalnormalLouisianainfantry",expected_ports["West Gulf"]["New Orleans"] is False and "New Orleans" in state_names and supplied["New Orleans"]["status"]=="supplied")
    rng=random.Random();rng.setstate(b.dice_rng_state)
    executed=[rng.randint(1,6) for _ in zones]
    check("exact4alreadyexecuted blockaderolls3one2four",executed==[3,1,2,4] and [r["die"] for r in receipt["blockade"]]==executed and rng.getstate()==a.dice_rng_state)
    check("all rolls strictly exceedactual0blockade",b.blockade==a.blockade==0 and all(r["success"] is True and r["blockade_value"]==0 and r["die"]>0 for r in receipt["blockade"]))
    check("each successfulzone exactlyoneinfantry",[(r["zone"],r["space"]) for r in receipt["blockade"]]==list(zip(zones,ports)) and len(receipt["placements"])==13 and all(p["infantry"]==1 for p in receipt["placements"]))
    expected={n:state_names.count(n)+ports.count(n) for n in set(state_names)|set(ports)}
    exact=True
    for name,s in b.spaces.items():
        target=asdict(s)
        target["infantry"]["CSA"]+=expected.get(name,0)
        exact &= target==asdict(a.spaces[name])
    check("only actual13infantry appear no movementorPC",exact and b.total_infantry("CSA")==15 and a.total_infantry("CSA")==28 and b.total_infantry("USA")==a.total_infantry("USA")==35)
    check("no SWpenalty from closedindividualport whenzonehasopenalternative",b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and receipt["sw_transactions"]==[])
    check("statefortresourcecapital unchanged",b.state_control==a.state_control and b.border_first_control==a.border_first_control and b.available_forts==a.available_forts and b.capitals==a.capitals and b.destroyed_resources==a.destroyed_resources and b.event_flags==a.event_flags)
    need=choice["public_needs"][0]
    check("finitepublicManassasneed8isnotArmygoal15",need["space"]=="Manassas" and need["required_total_infantry"]==8 and b.spaces["Manassas"].infantry["CSA"]==2 and b.spaces["Washington, DC"].infantry["USA"]==12 and 15<2*8)
    check("actualfirstarrivalonly3leaves5strategicdeficit",a.spaces["Manassas"].infantry["CSA"]==3 and 8-a.spaces["Manassas"].infantry["CSA"]==5 and b.used_strategic_infantry==a.used_strategic_infantry)
    check("Manassas approach true public Armyconnection",any(other=="Manassas" for other,e in graph.structural_neighbors("Washington, DC",mode="land",turn=2,ordinary_strategy_round=True)) and b.spaces["Washington, DC"].army is not None)
    feeder_paths={n:friendly_rail(b,graph,n,"Manassas") for n in state_names if n!="Manassas"}
    check("all8selectednormalfeeders havepositivefriendlyrail",all(p is not None for p in feeder_paths.values()))
    check("no futureGeneralStrategyorRNGusedinfinitegoal",view["own_hand"]==[] and view["opponent_card_count"]==0 and view["face_up_dispatch"]["id"]=="CSA-19" and view["face_up_dispatch"]["tie_direction"]=="ascending")
    #Within each actual selected state, review the printed ascending name tie
    #only among positively qualified allfriendly rail feeders. Missing paths
    #remain uncertified; this is not a complete negative map proof.
    min_feeders={};policy_findings=[]
    for name in state_names:
        state=b.spaces[name].state
        eligible=[]
        for n,s in b.spaces.items():
            if s.state!=state or s.control!="CSA" or s.infantry["USA"] or s.fort=="USA" or n in pro_union:continue
            if supply.loc("CSA",n).status=="supplied" and friendly_rail(b,graph,n,"Manassas") is not None:eligible.append(n)
        min_feeders[state]=min(eligible) if eligible else None
        if name!="Manassas" and min_feeders[state]!=name:
            policy_findings.append({"state":state,"accepted_choice":name,"prior_ascending_eligible_source":min_feeders[state],"positive_LOC":supply.loc("CSA",min_feeders[state]).to_dict(),"friendly_rail_witness":friendly_rail(b,graph,min_feeders[state],"Manassas"),"game_action_legal":True,"policy_name_tie_satisfied":False,"original_action_retained":True})
        else:
            check("positivefeeder source ascendingtie "+state,True)
    check("confirmed uniqueLouisianapolicydeviation retained",len(policy_findings)==1 and policy_findings[0]["state"]=="Louisiana" and policy_findings[0]["accepted_choice"]=="New Orleans" and policy_findings[0]["prior_ascending_eligible_source"]=="Monroe")
    a.validate()
    check("actualstate cardandcomponent invariants",True)
    check("notcompletedSummerturnscenarioorCampaign",not a.game_over and a.result is None and a.turn==2)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"status":"accepted_legal_play_with_one_recorded_policy_deviation","accepted_actual_index":16,"choice":"SUMMER_A_CSA","checks_passed":len(checks),"checks":checks,"policy_findings":policy_findings,"policy_perfect":False,"public_view_hash":digest(view),"actual_before_state_hash":b.canonical_hash(),"actual_after_state_hash":a.canonical_hash(),"ordinary_LOCs":supplied,"all_declared_LOC_witnesses":loc_witnesses,"positive_feeder_paths":feeder_paths,"positivefeeder_name_ties":min_feeders,"used_dice":executed,"physical_result":{"USA_infantry":35,"CSA_infantry":28,"Manassas":3,"finite_public_goal":8,"remaining_strategic_deficit":5},"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/graph.py","src/simulation/supply.py","src/simulation/naval.py","docs/FORCE_PROCEDURE.md","research/rules_2024_layout.txt","data/simulation/map_east.json","data/simulation/map_center.json","data/simulation/map_west.json","evidence/pass13/operator_pilot/private_after_015.json","evidence/pass13/operator_pilot/private_after_016.json")},
         "limits":["One actual mandatory arrival segment; futurestrategicmovement still separate","EightManassasdefenders preventordinarymax15Armycontinuationby5.73 ratio; notaguaranteedvictoryoruniversalcapitaldefense","Feeder/tieaudits usepositivelyqualifiedcurrentgraphpaths; completephysicalmapnegativeclaimsnotcertified","Onlyfourexecuteddice reconstructed afterchoice; nofuture RNGqueried"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_A_CSA.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass14/operator_review_SUMMER_A_CSA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    print(json.dumps({"choice":"SUMMER_A_CSA","checks_passed":len(checks),"policy_deviations":len(policy_findings),"infantry":{"USA":35,"CSA":28},"used_dice":executed,"completed_games":0}))


if __name__=="__main__":main()
