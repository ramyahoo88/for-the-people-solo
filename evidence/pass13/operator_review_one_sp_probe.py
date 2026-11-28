"""Design-only counterstroke experiment; no paper rule is adopted here.

The baseline is actual proposedUSA_003. Controls are named constructed battle
positions/contexts, not new games. Opposing hand identities never enter the
proposed guard. A reachable counterstroke is conditional on a legal ordinary
activation; its OC is not assumed to be in the actual opponent hand.
"""
from pathlib import Path
from collections import deque
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view,prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.supply import SupplyResolver
from src.simulation.responses import MoveWindow,response_options
from src.combat import Battle,forecast


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def lower_bound(graph,origin,destination,turn):
    q=deque([(origin,(origin,))]);seen={origin}
    while q:
        n,path=q.popleft()
        if n==destination:return path
        for other,edge in graph.structural_neighbors(n,mode="land",turn=turn,ordinary_strategy_round=True):
            if other not in seen:
                seen.add(other);q.append((other,path+(other,)))
    return ()


def proposed_guard(*,defender_sp=1,defender_general=False,defender_fort=False,
                   reachable=True,enemy_cards=2,capture_pairs=36,escape=False,
                   actual_held_reply=False,mandatory_or_emergency=False):
    return (defender_sp==1 and not defender_general and not defender_fort and
            reachable and enemy_cards>0 and capture_pairs==36 and not escape and
            not actual_held_reply and not mandatory_or_emergency)


def main():
    p=ROOT/"evidence/pass13/operator_pilot"
    state=WorldState.from_dict(json.loads((p/"private_after_004.json").read_text()))
    prepare_normal_dispatch(state)
    view=policy_view(state,"USA")
    choice=json.loads((p/"USA_003.json").read_text())
    assert digest(view)==choice["public_view_hash"]
    assert view["own_hand"]==[35,64] and view["opponent_card_count"]==2
    assert not any(k in view for k in ("seed","deck","opponent_hand","dice_rng_state"))
    graph=MapGraph.load()
    route=("Manassas","Strasburg","Franklin, WV","Lewisburg","Charleston, WV")
    edges=[]
    for a,b in zip(route,route[1:]):
        options=[e for other,e in graph.structural_neighbors(a,mode="land",turn=1,ordinary_strategy_round=True) if other==b]
        assert options and all(not any(e["blue_bar_at_endpoints"].values()) for e in options)
        assert not any(view["spaces"][b]["infantry"].values())
        edges.append(options[0]["source_record_id"])
    assert edges==["east:0021","east:0095","east:0098","east:0103"]
    assert view["spaces"]["Manassas"]["infantry"]["CSA"]==3 and view["spaces"]["Manassas"]["generals"]==["Beauregard"]
    assert view["generals"]["Beauregard"]["offense"]==1 and view["generals"]["Beauregard"]["strategy"]==2
    assert len(route)-1<=8
    #Only public board facts are used to establish an unopposed approach.
    own_interceptors=[]
    for n,s in view["spaces"].items():
        if s["infantry"]["USA"] and any(view["generals"][g]["side"]=="USA" for g in s["generals"]):
            neighbors={other for other,e in graph.structural_neighbors(n,mode="land",turn=1,ordinary_strategy_round=True)}
            if neighbors.intersection(route[1:]):own_interceptors.append(n)
    assert not own_interceptors
    #Project the declared field move only; this is not an executed pilot state.
    projected=state.clone()
    projected.spaces["Cincinnati"].infantry["USA"]-=1
    projected.spaces["Charleston, WV"].infantry["USA"]+=1
    supply=SupplyResolver(projected,graph,NavalResolver(projected,graph))
    attacker_loc=supply.loc("CSA","Lewisburg")
    defender_loc=supply.loc("USA","Charleston, WV",excluded_space="Lewisburg")
    assert attacker_loc.status==defender_loc.status=="supplied"
    f=forecast(Battle(3,1,3,0,attacker_force="corps"))
    assert (f["capture_pairs"],f["attacker_alive_pairs"],f["battle_win_pairs"])==(36,36,21)
    #A fort/general/secondSP can change either capture or before-battle escape;
    #we do not infer every threat is fatal just because it can reach the target.
    second=forecast(Battle(3,2,1,0,attacker_force="corps"))
    fort=forecast(Battle(3,1,3,2,defender_fort=True,attacker_force="corps"))
    weak=forecast(Battle(3,1,2,0,attacker_force="corps"))
    strong_two=forecast(Battle(2,1,3,0,attacker_force="corps"))
    assert second["capture_pairs"]<36 and fort["capture_pairs"]<36 and weak["capture_pairs"]==30
    assert strong_two["capture_pairs"]==36
    #5.91 ordinary Corps range is8. Even ignoring rivers/hostile obstacles,
    #a far-west constructed Corps position needs12landsteps to this endpoint.
    far_path=lower_bound(graph,"Fayetteville, AR","Charleston, WV",1)
    assert len(far_path)-1==12
    #Actual Manassas->Washington connection has a receiving blue bar and a
    #real Union fort. It cannot be called a reachable CSA counterstroke.
    washington_edge=next(e for e in graph.edges if {e["a"],e["b"]}=={"Manassas","Washington, DC"})
    assert washington_edge["blue_bar_at_endpoints"]["Washington, DC"] and view["spaces"]["Washington, DC"]["fort"]=="USA"
    #Synthetic own-response control:1isheldandnotpaidforourdeparture.11is
    #an illustrative ordinary2OCpayment, not a claim about an enemy hand.
    reply_view=deepcopy(view);reply_view["own_hand"]=[1]
    window=MoveWindow("probe-counterstroke","CSA","activation","land",11,"OC",commander="Beauregard",origin="Manassas",destination="Strasburg")
    actual_reply=any(o.card_number==1 and o.action=="cancel_activation" for o in response_options(reply_view,"USA",window))
    assert actual_reply
    actual_remaining=[n for n in view["own_hand"] if n!=choice["card_number"]]
    no_actual_reply_view=deepcopy(view);no_actual_reply_view["own_hand"]=actual_remaining
    assert not any(o.action=="cancel_activation" for o in response_options(no_actual_reply_view,"USA",window))
    cases=[
        ("actualUSA003publiccounterstroke",{},True),
        ("twoSPgarrison",{"defender_sp":2,"capture_pairs":second["capture_pairs"]},False),
        ("actualfortprotects",{"defender_fort":True,"capture_pairs":fort["capture_pairs"]},False),
        ("regularDef1allowslegalprebattleattempt",{"defender_general":True,"escape":True},False),
        ("threeSPzerooffenseonly30capturepairs",{"capture_pairs":weak["capture_pairs"]},False),
        ("twoSPoffense3stillcertaincapture",{"capture_pairs":strong_two["capture_pairs"]},True),
        ("farwestshortestpath12exceedsCorps8",{"reachable":False},False),
        ("actualriverenemyfortprohibitscrossing",{"reachable":False},False),
        ("opponentpublichandempty",{"enemy_cards":0},False),
        ("ownactuallegalEmptyHaversacksretained",{"actual_held_reply":actual_reply},False),
        ("sameEmptyHaversacksspentcannotprotect",{"actual_held_reply":False},True),
        ("certifiedimmediatevictoryexception",{"mandatory_or_emergency":True},False),
        ("certifieddefeatpreventionexception",{"mandatory_or_emergency":True},False),
        ("legallymandatorymovementexception",{"mandatory_or_emergency":True},False),
        ("ordinaryfieldstillunsafealthoughlightfailed",{},True),
    ]
    rows=[]
    for name,inputs,expected in cases:
        actual=proposed_guard(**inputs)
        assert actual==expected,name
        rows.append({"case":name,"reject_under_proposal":actual,"scope":"actualbaseline" if name.startswith("actualUSA003") else "constructedcontrol","inputs":inputs})
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"status":"design_proposal_only_not_adopted",
         "baseline_choice":"USA_003","public_view_hash":digest(view),"public_force":"Beauregard3infManassas","counterstroke_route":list(route),"edge_ids":edges,"ordinary_range":8,"required_ops":2,
         "counterstroke_condition":"If legally activated on an ordinary card. No opposing held identity or future card is known or assumed.",
         "battle":{"attacker_sp":3,"defender_sp":1,"drm":[3,0],"capture_pairs":36,"attacker_alive_pairs":36,"formal_battle_wins":21,"reason":"No fort/general and7.33eliminated-defender occupation; CRTvictoryaloneisnottherequiredoutcome"},
         "positive_supply":{"attacker":attacker_loc.to_dict(),"defender":defender_loc.to_dict()},
         "actual_own_reply_remaining":actual_remaining,"cases":rows,"controls_passed":len(rows),
         "far_path_lower_bound":list(far_path),"proposed_wording":"For an ordinary voluntary unfortified, general-free one-SP endpoint or planned drop, reject when a public enemy force can reach it before the next own normal play by one legal ordinary activation and the actual conditional battle produces surviving enemy occupation in all36CRT pairs, unless a legal before-battle escape or a retained actual own reply prevents that result. Keep mandatory and immediate-victory/defeat-prevention exceptions. Do not inspect the opposing hand.",
         "administration_limit":"Apply narrowly to one-SP unfortified general-free endpoints/drops; a simple small-battle prefilter can avoid many new tallies. Unknown reachability is not a proved certain counterstroke. This experiment does not validate a full reachability enumerator or every exception assessment.",
         "no_adopted_paper_fix":True,"no_player_rules_changed":True,"completed_games":0,
         "limits":["Constructedpolicycounterexample/controlcatalogue,notgamesorwinrates","Generalpresence/controlflagsarenarrowpreconditionsratherthanauniversalbattle-safetytheorem","Actualbaselinechoiceisretained; anyadoptednewbotpolicyneedsa separatelyversionedcomparison"],
         "source_hashes":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in ("docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","src/combat.py","src/simulation/graph.py","src/simulation/responses.py","src/simulation/supply.py","data/simulation/map_east.json","evidence/pass13/operator_pilot/USA_003.json")}}
    (ROOT/"evidence/pass13/operator_review_one_sp_probe.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"status":out["status"],"cases":len(rows),"baseline_capture_pairs":36,"completed_games":0}))


if __name__=="__main__":main()
