"""Independent source contracts for actual paid military/Campaign operations.

Fixtures are constructed here from physical-state metadata. They do not import
the target's author tests, and no game/strength claim is emitted.
"""
from pathlib import Path
import hashlib
import json
import sys
import unittest
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.turns import TurnDriver
from src.simulation.military import (MilitaryStep, prepare_military_move,
    play_prepared_military_move, play_create_army, prepare_campaign_military_move,
    execute_prepared_military_activation, play_build_fort)
from src.simulation.campaign import CampaignActivation, CampaignActivationResult, play_campaign

GRAPH = MapGraph.load()


def fixture(card=9, side="USA"):
    state = new_1861_state(130061)
    attach_known_map_properties(state, GRAPH)
    for space in state.spaces.values():
        space.infantry = {"USA":0,"CSA":0}
        space.generals = []
        space.army = None
        space.cavalry = []
        space.fort = None
    state.armies = {}
    state.cavalry = {}
    state.available_forts = {"USA":12,"CSA":6}
    for general in state.generals.values():
        general.update(status="future",space=None,arrival_turn=None,revealed=False)
    state.phase="strategy"
    state.current_side=side
    state.deck.draw_pile.remove(card)
    state.hands[side].append(card)
    state.validate()
    return state


def add_general(state, name, space):
    state.generals[name].update(status="map",space=space,revealed=True)
    state.spaces[space].generals.append(name)


def add_cavalry(state, name, space):
    add_general(state,name,space)
    side=state.generals[name]["side"]
    state.cavalry[name]={"side":side,"space":space,"sp":1,"general":name}
    state.spaces[space].cavalry.append(name)


def add_army(state, name, space, commander, infantry, companions=()):
    side=state.generals[commander]["side"] if commander else "USA"
    if commander:
        add_general(state,commander,space)
    for general in companions:
        add_general(state,general,space)
    state.spaces[space].infantry[side]=infantry
    state.spaces[space].army=name
    state.spaces[space].pc=side
    state.armies[name]={"side":side,"space":space,"commander":commander,
                       "subordinates":list(companions),"cavalry":[],"elite":0}


def step(a,b):
    edge=next(e for e in GRAPH.edges if {e["a"],e["b"]}=={a,b} and
              e.get("ordinary_strategy_movement") is not False and
              ("rail" in e["modes"] or "road" in e["modes"]))
    mode="rail" if "rail" in edge["modes"] else "road"
    return MilitaryStep("move",b,edge["source_record_id"],mode)


def no_enemy_response(state, formation, origin, destination, edge, context):
    enemy="CSA" if formation["side"]=="USA" else "USA"
    if state.hands[enemy] or any(s.infantry[enemy] or any(
        state.cavalry[c]["side"]==enemy for c in s.cavalry) for s in state.spaces.values()):
        raise RulesBlocked("This independent fixture has acquired an enemy card/force",subsystem="review_fixture")
    return {"implemented":True,"source_sections":("4.25","5.81","7.2"),
            "scope":"Constructed fixture with no enemy cards or field forces"}


class IndependentMilitaryReview(unittest.TestCase):
    def test_army_with_regular_subordinate_and_cavalry_has_real_second(self):
        s=fixture()
        add_army(s,"Army of the Tennessee","Cincinnati","Grant",5,("Sherman",))
        add_cavalry(s,"Pleasonton","Cincinnati")
        s.armies["Army of the Tennessee"]["cavalry"]=["Pleasonton"]
        s.spaces["Falmouth"].pc="USA"
        p=prepare_military_move(s,GRAPH,"USA",9,kind="ARMY",commander="Grant",infantry=5,
            cavalry=("Pleasonton",),steps=(step("Cincinnati","Falmouth"),))
        self.assertEqual(p.second_in_command,"Sherman")
        before=(s.total_infantry("USA"),len(s.cavalry))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=no_enemy_response)
        self.assertEqual((s.total_infantry("USA"),len(s.cavalry)),before)
        self.assertEqual(s.cavalry["Pleasonton"]["space"],"Falmouth")
        self.assertEqual(s.generals["Pleasonton"]["space"],"Falmouth")
        self.assertEqual(s.spaces["Falmouth"].army,"Army of the Tennessee")

    def test_default_army_entry_does_not_compare_cavalry_political_none(self):
        s=fixture()
        add_general(s,"Burnside","Cincinnati")
        s.spaces["Cincinnati"].infantry["USA"]=2
        add_army(s,"Army of the Potomac","Falmouth",None,1)
        add_cavalry(s,"Pleasonton","Cairo")
        p=prepare_military_move(s,GRAPH,"USA",9,kind="CORPS",commander="Burnside",infantry=2,
            steps=(step("Cincinnati","Falmouth"),))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=no_enemy_response)
        self.assertEqual(s.armies["Army of the Potomac"]["commander"],"Burnside")
        self.assertEqual(s.spaces["Falmouth"].infantry["USA"],3)
        self.assertEqual(s.sw["USA"],{"value":100,"direction":"-"})

    def test_create_army_ignores_unranked_external_cavalry(self):
        s=fixture()
        add_general(s,"Grant","Cincinnati")
        s.spaces["Cincinnati"].infantry["USA"]=5
        add_cavalry(s,"Pleasonton","Cairo")
        play_create_army(TurnDriver(s),"USA",9,"Cincinnati","Army of the Tennessee","Grant",lambda *a:True)
        self.assertEqual(s.armies["Army of the Tennessee"]["commander"],"Grant")
        self.assertEqual(s.sw["USA"],{"value":100,"direction":"-"})

    def test_general_alone_delegates_unlimited_rail_to_reorganization(self):
        s=fixture()
        add_general(s,"Burnside","Cincinnati")
        for name in ("Cincinnati","Falmouth"):
            s.spaces[name].fort="USA"
            s.spaces[name].pc="USA"
            s.available_forts["USA"]-=1
        instructions=tuple(step("Cincinnati","Falmouth") if i%2==0
            else step("Falmouth","Cincinnati") for i in range(11))
        s.validate()
        before=s.to_dict()
        with self.assertRaises(RulesBlocked) as raised:
            prepare_military_move(s,GRAPH,"USA",9,kind="CORPS",commander="Burnside",infantry=0,steps=instructions)
        self.assertEqual(raised.exception.subsystem,"general_only_reorganization")
        self.assertEqual(s.to_dict(),before)

    def test_army_space_excess_stays_while_actual_fifteen_move(self):
        s=fixture()
        add_army(s,"Army of the Tennessee","Cincinnati","Grant",17)
        s.spaces["Falmouth"].pc="USA"
        p=prepare_military_move(s,GRAPH,"USA",9,kind="ARMY",commander="Grant",infantry=15,
            steps=(step("Cincinnati","Falmouth"),))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=no_enemy_response)
        self.assertEqual(s.spaces["Cincinnati"].infantry["USA"],2)
        self.assertEqual(s.spaces["Falmouth"].infantry["USA"],15)
        self.assertEqual(s.total_infantry("USA"),17)

    def test_actual_cavalry_pickup_preserves_general_and_sp_link(self):
        s=fixture()
        add_general(s,"Burnside","Cincinnati")
        s.spaces["Cincinnati"].infantry["USA"]=2
        add_cavalry(s,"Pleasonton","Falmouth")
        s.spaces["Falmouth"].pc="USA"
        s.spaces["Lexington, KY"].pc="USA"
        p=prepare_military_move(s,GRAPH,"USA",9,kind="CORPS",commander="Burnside",infantry=2,
            steps=(step("Cincinnati","Falmouth"),MilitaryStep("transfer",pickup_cavalry=("Pleasonton",)),
                   step("Falmouth","Lexington, KY")))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=no_enemy_response)
        self.assertEqual(s.cavalry["Pleasonton"]["space"],"Lexington, KY")
        self.assertEqual(s.generals["Pleasonton"]["space"],"Lexington, KY")
        self.assertEqual(s.total_infantry("USA"),2)
        self.assertEqual(len(s.cavalry),1)

    def test_independent_cavalry_cannot_pick_up_infantry(self):
        s=fixture(side="CSA")
        add_cavalry(s,"Stuart","Winchester, VA")
        s.spaces["Winchester, VA"].infantry["CSA"]=1
        p=prepare_military_move(s,GRAPH,"CSA",9,kind="CAVALRY",commander="Stuart",infantry=0,
            cavalry=("Stuart",),steps=(MilitaryStep("transfer",pickup_infantry=1),step("Winchester, VA","Strasburg")))
        before=s.to_dict()
        with self.assertRaises(ValueError):
            play_prepared_military_move(TurnDriver(s),GRAPH,p,response=no_enemy_response)
        self.assertEqual(s.to_dict(),before)

    def test_army_conversion_before_1864_requires_actual_loc(self):
        s=fixture()
        add_army(s,"Army of the Tennessee","Falmouth","Grant",5)
        p=prepare_military_move(s,GRAPH,"USA",9,kind="ARMY",commander="Grant",infantry=5,
            steps=(step("Falmouth","Lexington, KY"),MilitaryStep("convert")))
        before=s.to_dict()
        with self.assertRaises(ValueError):
            play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda *a:False,response=no_enemy_response)
        self.assertEqual(s.to_dict(),before)

    def test_army_conversion_1864_does_not_invent_loc_requirement(self):
        s=fixture()
        s.scenario="campaign"
        s.turn=10
        add_army(s,"Army of the Tennessee","Falmouth","Grant",5)
        p=prepare_military_move(s,GRAPH,"USA",9,kind="ARMY",commander="Grant",infantry=5,
            steps=(step("Falmouth","Lexington, KY"),MilitaryStep("convert")))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda *a:None,response=no_enemy_response)
        self.assertEqual(s.spaces["Lexington, KY"].control,"USA")

    def test_csa_actual_fort_cost_rejects_two_oc(self):
        s=fixture(card=11,side="CSA")
        #Actual11 OPS2, despiteUnioneventallegiance, is a legalCSAOCpayment.
        self.assertEqual(next(x for x in json.loads((ROOT/"data/module_cards.json").read_text()) if x["number"]==11)["ops"],2)
        before=s.to_dict()
        with self.assertRaises(ValueError):
            play_build_fort(TurnDriver(s),"CSA",11,"Nashville",lambda *a:True)
        self.assertEqual(s.to_dict(),before)

    def campaign_callbacks(self, reuse=False):
        def select(view, ledger):
            second=bool(ledger["activations"])
            origin="Falmouth" if second and reuse else "Washington, DC" if second else "Cincinnati"
            commander="Burnside" if reuse or not second else "Butler"
            destination="Cincinnati" if second and reuse else "Frederick" if second else "Falmouth"
            tokens=tuple(sorted(t for t,place in ledger["infantry_positions"].items() if place==origin))
            return CampaignActivation("move2" if second else "move1",
                {"kind":"CORPS","side":"USA","origin":origin,"commander":commander,
                 "army":None,"infantry":1,"generals":(commander,),"cavalry":()},tokens,
                payload={"destination":destination})
        def execute(work, activation, reaction, ledger):
            f=activation.formation
            destination=activation.payload["destination"]
            p=prepare_campaign_military_move(work,GRAPH,"USA",85,kind="CORPS",commander=f["commander"],infantry=1,
                steps=(step(f["origin"],destination),))
            r=execute_prepared_military_activation(work,GRAPH,p,response=no_enemy_response,context={"reaction_state":reaction})
            return CampaignActivationResult(r,infantry_updates=tuple((t,destination) for t in activation.infantry_tokens))
        return select,execute

    def test_actual_minor_campaign_moves_distinct_real_components_once(self):
        s=fixture(card=85)
        add_general(s,"Burnside","Cincinnati")
        add_general(s,"Butler","Washington, DC")
        s.spaces["Cincinnati"].infantry["USA"]=1
        s.spaces["Washington, DC"].infantry["USA"]=1
        s.spaces["Falmouth"].pc="USA"
        select,execute=self.campaign_callbacks()
        r=play_campaign(TurnDriver(s),"USA",85,select,execute)
        self.assertEqual(s.generals["Burnside"]["space"],"Falmouth")
        self.assertEqual(s.generals["Butler"]["space"],"Frederick")
        self.assertEqual(s.deck.discard,[85])
        self.assertEqual(s.normal_round["USA"],1)
        self.assertEqual(s.total_infantry("USA"),2)
        self.assertEqual(r.details["campaign_ledger"]["slots_used"],2)

    def test_campaign_used_general_reactivation_rolls_back_outer_card(self):
        s=fixture(card=85)
        add_general(s,"Burnside","Cincinnati")
        s.spaces["Cincinnati"].infantry["USA"]=1
        s.spaces["Falmouth"].pc="USA"
        select,execute=self.campaign_callbacks(reuse=True)
        before=s.to_dict()
        with self.assertRaises(ValueError):
            play_campaign(TurnDriver(s),"USA",85,select,execute)
        self.assertEqual(s.to_dict(),before)


if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(IndependentMilitaryReview)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    paths=("src/simulation/military.py","src/simulation/campaign.py","src/simulation/state.py",
           "src/simulation/turns.py","research/pass13_military_review.py")
    receipt={"checked_utc":datetime.now(timezone.utc).isoformat(),
             "passed":result.wasSuccessful(),"methods_run":result.testsRun,
             "failures":len(result.failures),"errors":len(result.errors),
             "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
             "scope":"Independent constructed-position military/Campaign contracts; no completed game or strength claim",
             "completed_games":0}
    out=ROOT/"evidence/pass13/military_review.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(receipt,indent=2)+"\n")
    raise SystemExit(0 if result.wasSuccessful() else 1)
