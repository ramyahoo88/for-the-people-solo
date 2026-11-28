"""Actual five-source Summer CSA strategic transfer, private post-choice audit."""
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
    b=WorldState.from_dict(json.loads((folder/"private_after_017.json").read_text()))
    a=WorldState.from_dict(json.loads((folder/"private_after_018.json").read_text()))
    row=next(r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"]==18)
    choice=row["choice"];details=row["receipt"]["details"];view=policy_view(b,"CSA")
    graph=MapGraph.load();supply=SupplyResolver(b,graph,NavalResolver(b,graph))
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("actual pre and post journal hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact own public snapshot hash",digest(view)==choice["public_view_hash"])
    check("no opposing private hand or random future",not any(k in view for k in ("seed","deck","opponent_hand","dice_rng_state","general_rng_state")) and view["own_hand"]==[] and view["opponent_card_count"]==0)
    check("actual SummerCSAStepB to Unionblindplacement",b.turn==a.turn==2 and b.phase==choice["phase"]=="reinforcement_B_CSA" and a.phase=="reinforcement_C_USA")
    check("no cards or normal action",asdict(b.deck)==asdict(a.deck) and b.hands==a.hands=={"USA":[],"CSA":[]} and b.strategy_round==a.strategy_round==8 and b.normal_round==a.normal_round=={"USA":4,"CSA":4})
    check("dice and blindgeneral RNG unchanged",b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state)
    donors=("Artesia","Branchville","Charlotte","Albany","Baldwin")
    check("actual ordered five independent oneinfantry sources",choice["phase_choices"]["strategic"]==[{"origin":n,"destination":"Manassas","infantry":1,"mode":"ordinary"} for n in donors] and [r["origin"] for r in details["transfers"]]==list(donors))
    check("finitecapitalapproach goal8validratio notArmy15goal",choice["public_needs"][0]["required_total_infantry"]==8 and b.spaces["Washington, DC"].infantry["USA"]==15 and 15<2*8 and b.spaces["Manassas"].infantry["CSA"]==3 and a.spaces["Manassas"].infantry["CSA"]==8)
    check("ordinaryCSA capacity5of7 no extraallowance",details["used"]==5 and details["limit"]==7 and sum(r["infantry"] for r in details["transfers"])==5)
    check("allfive original donors have1andno generalArmyfort",all(b.spaces[n].infantry["CSA"]==1 and not b.spaces[n].generals and b.spaces[n].army is None and b.spaces[n].fort is None and not b.spaces[n].cavalry for n in donors))
    check("allfive emptyingdonors have no capital or liveobjectiveguard",all(n not in b.capitals.values() for n in donors) and b.objectives["CSA"]=={"target":None,"plays_remaining":0})
    check("allfive donorandManassas actualLOCpositive",all(supply.loc("CSA",n).status=="supplied" for n in donors+("Manassas",)))
    check("Manassasstationary8 legalgeneral support notmovingCorpscap",b.spaces["Manassas"].army is None and a.spaces["Manassas"].generals==["Beauregard"] and len(a.spaces["Manassas"].generals)<=8+1)
    check("currentWestEastCenter ascending tie order",view["face_up_dispatch"]["id"]=="CSA-19" and view["face_up_dispatch"]["theatres"]==["WEST","EAST","CENTER"] and view["face_up_dispatch"]["tie_direction"]=="ascending" and b.spaces["Artesia"].state=="Mississippi" and [b.spaces[n].state for n in donors[1:]]==["South Carolina","North Carolina","Georgia","Florida"] and list(donors[1:3])==sorted(donors[1:3]) and list(donors[3:])==sorted(donors[3:]))
    check("usefulportresourcecommand andcapitals retained",all(asdict(b.spaces[n])==asdict(a.spaces[n]) for n in ("New Orleans","Mobile","Richmond","Charleston, SC","Columbus, GA","Norfolk","Nashville","Memphis","Winchester, VA","Fayetteville, AR")))
    #Actual policy ranks unassigned inland sources below useful ports/resources.
    #The five selected donors tie at one removable infantry and precede the
    #remaining ordinary blank-source names within their theatre.
    blanks=[]
    for n,s in b.spaces.items():
        props=graph.nodes[n]["properties"]
        if not s.infantry["CSA"] or s.generals or s.army or s.fort or s.cavalry or n in b.capitals.values():continue
        if props.get("port") or props.get("river_port_codes") or s.resource_value:continue
        blanks.append(n)
    check("selected sources are actual unassigned inland blanks",all(n in blanks for n in donors))
    theatre_rank={"Mississippi":0,"South Carolina":1,"North Carolina":1,"Georgia":2,"Florida":2,"Tennessee":2}
    check("actualblankdonor queue selectsfivebeforeChattanooga",tuple(sorted(blanks,key=lambda n:(theatre_rank[b.spaces[n].state],n))[:5])==donors)
    witnesses=[];tokens=[]
    for i,r in enumerate(details["transfers"]):
        origin=r["origin"];path=r["route"]["path"];ids=r["route"]["edge_ids"]
        check(origin+" exactordinary positive route receipt",r["mode"]=="ordinary" and r["destination"]=="Manassas" and r["infantry"]==1 and r["route"]["status"]=="allowed" and path==choice["source_checks"]["routes"][origin] and path[0]==origin and path[-1]=="Manassas")
        check(origin+" actualallfriendly railspaces",all(b.spaces[n].control=="CSA" and not b.spaces[n].infantry["USA"] and b.spaces[n].fort!="USA" for n in path))
        check(origin+" exactsource railconnections turn2legal",len(ids)==len(path)-1 and all(any(other==destination and e["source_record_id"]==ident and "rail" in e["modes"] and supply._land_allowed("CSA",from_space,destination,e)[0] is True for other,e in graph.structural_neighbors(from_space,mode="rail",turn=2,ordinary_strategy_round=False)) for from_space,destination,ident in zip(path,path[1:],ids)))
        check(origin+" quantityexactlyremainingneedsourcecapacitymin",r["infantry"]==min(8-(3+i),1,7-i))
        check(origin+" one originalinfantry token",len(r["infantry_tokens"])==1 and r["infantry_tokens"][0].endswith(":"+origin))
        tokens.extend(r["infantry_tokens"]);witnesses.append({"origin":origin,"path":path,"source_edge_ids":ids})
    check("fiveunique movedinfantry identities neverreused",len(tokens)==len(set(tokens))==5 and b.used_strategic_infantry["CSA"]==[] and a.used_strategic_infantry["CSA"]==tokens and b.used_strategic_infantry["USA"]==a.used_strategic_infantry["USA"])
    baldwin=next(r["route"]["path"] for r in details["transfers"] if r["origin"]=="Baldwin")
    check("Baldwin exactcoastal railroad no navalhop",baldwin[:8]==["Baldwin","Live Oak","Lantin","Tebeauville","Screvern","Walthourville","Savannah","Charleston, SC"])
    check("ProUnionnodes legaltransit notarrivalexceptions",any("Knoxville" in w["path"] for w in witnesses) and all(n not in ("Knoxville","Rodgersville","Cleveland, TN") for n in donors))
    exact=True
    for n,s in b.spaces.items():
        expected=asdict(s)
        if n in donors:expected["infantry"]["CSA"]-=1
        if n=="Manassas":expected["infantry"]["CSA"]+=5
        exact &= expected==asdict(a.spaces[n])
    check("exactonlyfive donorsandManassas infantrychange",exact)
    check("bothinfantry totalsconserved35and28",b.total_infantry("USA")==a.total_infantry("USA")==35 and b.total_infantry("CSA")==a.total_infantry("CSA")==28)
    check("no freeArmy creation generalCavalryorblindidentity",b.generals==a.generals and b.armies==a.armies and b.cavalry==a.cavalry and b.general_pools==a.general_pools and b.blind_arrivals==a.blind_arrivals==[])
    check("noSWfortcapitalresourcePCstatechange",b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and b.available_forts==a.available_forts and b.capitals==a.capitals and b.destroyed_resources==a.destroyed_resources and b.state_control==a.state_control and b.event_flags==a.event_flags)
    check("finite needcomplete stopswithtwo unusedcapacity",8-a.spaces["Manassas"].infantry["CSA"]==0 and details["used"]==5<7)
    a.validate()
    check("actualstate andcardcomponentinvariants",True)
    check("no completedSummerturn orgame",a.turn==2 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":18,"choice":"SUMMER_B_CSA","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"route_witnesses":witnesses,"tokens_unique":len(set(tokens)),"physical_result":{"USA_infantry":35,"CSA_infantry":28,"Manassas":8,"used_strategic":5,"limit":7},"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/graph.py","src/simulation/supply.py","docs/FORCE_PROCEDURE.md","evidence/pass13/operator_pilot/private_after_017.json","evidence/pass13/operator_pilot/private_after_018.json")},
         "limits":["Need8isfiniteoriginaldefensivepolicy; no guaranteeofwinningorallapproachcoverage","Port/resource donorpriority isasstatedpublicpolicy; no stronger fullyenumerated tacticaloptimumclaimed","Sourcequalifiedfriendlyrail routes includelegalProUniontransit; fullphysicalmapparityunverified","Summerstillawaitsactualblindarrivals andStrategyplay"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_B_CSA.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass14/operator_review_SUMMER_B_CSA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    print(json.dumps({"choice":"SUMMER_B_CSA","checks_passed":len(checks),"infantry":{"USA":35,"CSA":28},"used_strategic":5,"completed_games":0}))


if __name__=="__main__":main()
