"""Independent index26 follow-through audit; one same-card clone replay only."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.run_operator_pilot import apply_choice
from src.simulation.controller import policy_view, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.services import RulesServices, public_hash
from src.simulation.state import WorldState

PILOT = ROOT / 'evidence/pass13/operator_pilot'
OUT = ROOT / 'evidence/pass16/union_followthrough_actual.json'
TARGETS = ('Wheeling', 'Parkersburg', 'Grafton')
PATHS = (
 'src/simulation/political_action.py','src/simulation/services.py',
 'src/simulation/state.py','src/simulation/turns.py','src/simulation/controller.py',
 'src/simulation/supply.py','src/simulation/naval.py','src/simulation/graph.py',
 'scripts/run_operator_pilot.py','data/module_cards.json','data/rules_profile.json',
 'data/simulation/map_east.json','data/simulation/map_center.json',
 'data/simulation/map_west.json','data/simulation/naval_network.json',
 'docs/DESIGN_SPECIFICATION.md','docs/QUICK_REFERENCE.md',
 'evidence/pass13/operator_pilot/private_after_025.json',
 'evidence/pass13/operator_pilot/private_after_026.json',
 'evidence/pass13/operator_pilot/USA_006.json',
 'evidence/pass16/union_followthrough_check.py',
)
def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))
def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()
def hashes():
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in PATHS}

def main():
    started=datetime.now(timezone.utc).isoformat()
    before_hashes=hashes(); checks=[]; observations={}
    def require(condition, label):
        if not condition:
            raise AssertionError(label)
        checks.append(label)
    result={'schema':1,'started_utc':started,
        'scope':'Independent bounded source/accounting review of actual USA006/index26 only; one clone replay is the same recorded card, not a game/sample.',
        'index':26,'choice':'USA_006','passed':False,'checks':checks,
        'source_author_overlap':'Reviewer authored responses/Campaign and related framework checks, not political_action.py or the USA006 actor choice. Same engine/runtime; not a second rules oracle.',
        'future_CSA006_choice_read':False,'pilot_mutated':False,
        'isolated_same_card_replays':0,'completed_games':0,
        'new_games_from_replay':0,'private_opponent_hand_identities_written':False}
    try:
        before_raw=json.loads((PILOT/'private_after_025.json').read_text())
        after_raw=json.loads((PILOT/'private_after_026.json').read_text())
        #Read only the requested journal row; never access a later choice.
        row=next(r for r in json.loads((PILOT/'journal.json').read_text())['records']
                 if r['index']==26)
        choice=deepcopy(row['choice'])
        require(choice==json.loads((PILOT/'USA_006.json').read_text()),
                'immutable actual row26 matches the recorded own-public USA006 choice')
        state=WorldState.from_dict(before_raw);expected=WorldState.from_dict(after_raw)
        state.validate();expected.validate()
        require(state.phase=='strategy' and state.current_side=='USA' and state.turn==2,
                'actual Summer strategy position belongs to Union')
        require(choice['kind']=='politics' and choice['use']=='OC' and
                choice['card_number']==101 and tuple(choice['payload']['targets'])==TARGETS,
                'actual action is only101OC with three ordered named targets')
        cards=json.loads((ROOT/'data/module_cards.json').read_text())
        card=next(c for c in cards if c['number']==101)
        with zipfile.ZipFile(ROOT.parent/'upload/For_the_People_3.5.vmod.zip') as z:
            face_sha=hashlib.sha256(z.read('images/101.png')).hexdigest()
        require(card['ops']==3 and card['event_side']=='CSA' and
                card['image_sha256']==face_sha,
                'actual visually inspected101face and metadata bind3OC; CSA event is not played')
        observations['card_face_sha256']=face_sha
        old_dispatch=deepcopy(state.dispatch_state)
        old_deck=state.deck.to_dict()
        old_rng=digest((state.dice_rng_state,state.general_rng_state))
        revealed=prepare_normal_dispatch(state)
        prepared=state.to_dict();prepared_hash=state.canonical_hash()
        require(prepared_hash==row['before_state'],
                'after025 plus the required one normal Dispatch preparation equals exact row26 prehash')
        require(revealed=='USA-12' and old_dispatch['USA']['deck']['current']=='USA-04',
                'one required current normal face advancesUSA04toUSA12')
        before_d=old_dispatch['USA']['deck'];after_d=state.dispatch_state['USA']['deck']
        require(len(after_d['draw_pile'])==len(before_d['draw_pile'])-1 and
                after_d['discard']==before_d['discard']+[before_d['current']] and
                after_d['reshuffles']==before_d['reshuffles'],
                'normal preparation consumes exactly one Dispatch without a reshuffle')
        require(canonical(old_dispatch['CSA'])==canonical(state.dispatch_state['CSA']) and
                canonical(old_deck)==canonical(state.deck.to_dict()) and
                old_rng==digest((state.dice_rng_state,state.general_rng_state)),
                'required normal Dispatch preparation changes no opposing Dispatch, Strategy zone or game RNG')
        require(prepare_normal_dispatch(state)==revealed and state.canonical_hash()==prepared_hash,
                'normal Dispatch preparation is idempotent before the same actual action')
        view=policy_view(state,'USA')
        require(public_hash(view)==choice['public_view_hash'],
                'actual own-public view hash matches selectedUSA006 input')
        require(not any(k in view for k in ('hands','deck','seed','dice_rng_state',
                'general_rng_state','dispatch_state')) and view['opponent_card_count']==4,
                'own-public input contains no opposing hand or future deck/RNG')
        require(101 in view['own_hand'] and len(view['own_hand'])==4,
                'the real3OC payment is in the Union own hand')
        require(view['face_up_dispatch']['id']=='USA-12',
                'follow-through reads the actual currentUSA12face without another reveal')
        require(state.capitals['USA']=='Washington, DC' and
                state.spaces['Washington, DC'].control=='USA' and
                not state.spaces['Washington, DC'].infantry['CSA'] and
                not any(state.cavalry[c]['side']=='CSA'for c in state.spaces['Washington, DC'].cavalry),
                'Union government remains at its supplied friendly capital; no11.3B capture gate')
        require(state.objectives['USA']=={'target':'West Virginia control (4 spaces)','plays_remaining':1},
                'the existing objective has exactly one normal follow-through play left')
        graph=MapGraph.load();services=RulesServices(state,graph,local_connectivity_complete=True)
        initial_supply={}
        for name,quantity in zip(TARGETS,(1,1,5)):
            space=state.spaces[name]
            require(space.state=='West Virginia' and space.pc=='CSA' and
                    space.infantry['USA']==quantity and space.infantry['CSA']==0 and
                    not space.fort and not space.coastal_fort and
                    not any(state.cavalry[c]['side']=='CSA'for c in space.cavalry) and
                    not any(state.generals[g]['side']=='CSA'for g in space.generals),
                    name+': actual hostile-PC space has required friendly infantry and no unresolved enemy force/fort/general')
            prior_query_hash=state.canonical_hash()
            supply=services.supply(state,'USA',name)
            require(supply.status=='supplied' and supply.path[0]==name and
                    supply.source==supply.path[-1] and state.canonical_hash()==prior_query_hash,
                    name+': fresh nonmutating positive LOC witness before any placement')
            initial_supply[name]=supply.to_dict()
        require(initial_supply['Wheeling']['source']=='Wheeling' and
                initial_supply['Parkersburg']['source']=='Parkersburg',
                'Ohio port endpoints have actual8.2naval-control supply sources')
        require(initial_supply['Grafton']['path']==('Grafton','Uniontown','Pittsburgh') or
                list(initial_supply['Grafton']['path'])==['Grafton','Uniontown','Pittsburgh'],
                'Grafton has independent pre-flip northern LOC via Uniontown/Pittsburgh')
        require(state.state_control['West Virginia']=='CSA' and
                state.border_first_control['West Virginia']=='CSA',
                'West Virginia remains the previously Confederate-controlled Border State before this OC')
        receipt=apply_choice(state,graph,choice,'play')
        result['isolated_same_card_replays']=1
        after=state.to_dict()
        require(receipt==row['receipt'],
                'isolated same-card replay reproduces the full recorded receipt including ordered live LOC checks')
        require(state.canonical_hash()==row['after_state']==expected.canonical_hash(),
                'isolated replay equals exact immutable026poststate and journal posthash')
        require(receipt['action_id']=='normal-oc-political-placement' and
                receipt['details']['ops']==3 and receipt['details']['targets']==list(TARGETS),
                'one normal3OCfunction pays exactly three placements')
        changes={}
        for name in prepared['spaces']:
            if canonical(prepared['spaces'][name])!=canonical(after['spaces'][name]):
                changes[name]={k:[prepared['spaces'][name].get(k),after['spaces'][name].get(k)]
                               for k in set(prepared['spaces'][name])|set(after['spaces'][name])
                               if canonical(prepared['spaces'][name].get(k))!=canonical(after['spaces'][name].get(k))}
        require(changes=={name:{'pc':['CSA','USA']}for name in TARGETS},
                'the only244space changes are the exact threeCSA-to-USA PC flips')
        require(all(c['eligibility']=='own_supplied_infantry_11.3A' and
                c['before_control']=='CSA' and c['after_control']=='USA'
                for c in receipt['details']['conversions']) and
                [c['space']for c in receipt['details']['conversions']]==list(TARGETS),
                'each ordered conversion uses the actual11.3Ainfantry condition once')
        require([q['space']for q in receipt['details']['supply_checks']]==list(TARGETS) and
                all(q['result']['status']=='supplied'for q in receipt['details']['supply_checks']) and
                receipt['details']['supply_checks'][-1]['result']['path']==['Grafton','Parkersburg'],
                'sequential recheck uses the new friendly Parkersburg source for final Grafton placement')
        for key in ('armies','generals','cavalry','capitals','state_control','border_first_control',
                    'destroyed_resources','event_flags','available_forts','fort_return_track',
                    'army_return_track','cavalry_sp_return_track','blockade','amphibious',
                    'emancipation','foreign_intervention','used_strategic_infantry'):
            require(canonical(prepared[key])==canonical(after[key]),key+': no unrelated change')
        require(canonical(prepared['sw'])==canonical(after['sw']) and
                all(after['sw'][side]=={'value':103,'direction':'+'}for side in ('USA','CSA')),
                'no premature state/resource/fort/battle SW or fortune adjustment')
        require(all(not receipt['details'][key]for key in ('resources_destroyed',
                'coastal_captures','weapons_removed','sw_transactions')) and
                receipt['details']['terminal_result'] is None and not state.game_over,
                'receipt grants no early state/fort/resource/weapon/terminal consequence')
        union_wv=[name for name,space in state.spaces.items()
                  if space.state=='West Virginia' and space.control=='USA']
        require(set(union_wv)=={'Charleston, WV',*TARGETS} and
                state.state_control['West Virginia']=='CSA',
                'four-PC threshold position is present while actual state-control flag waits for Political phase')
        expected_deck=deepcopy(prepared['deck'])
        expected_deck['hands']['USA'].remove(101)
        expected_deck['discard'].append(101)
        require(canonical(expected_deck)==canonical(after['deck']),
                'one101leaves Union hand for ordinary discard; no replacement/removal/reshuffle/opposing-hand change')
        require(state.normal_round=={'USA':2,'CSA':1} and state.strategy_round==3 and
                state.current_side=='CSA' and state.phase=='strategy',
                'exactly one normal/strategy round advances and play alternates to CSA')
        require(state.objectives['USA']=={'target':None,'plays_remaining':0} and
                canonical(prepared['objectives']['CSA'])==canonical(after['objectives']['CSA']),
                'one Union objective tick expires follow-through without a state-control award')
        require(canonical(prepared['dispatch_state'])==canonical(after['dispatch_state']),
                'political effect itself reveals no extra Dispatch for its three markers')
        require(canonical(prepared['dice_rng_state'])==canonical(after['dice_rng_state']) and
                canonical(prepared['general_rng_state'])==canonical(after['general_rng_state']),
                'no die/general randomness or concealed selection is consumed')
        require(len(after['logs'])==len(prepared['logs'])+1 and
                after['logs'][-1]['kind']=='normal' and after['logs'][-1]['card']==101 and
                after['logs'][-1]['use']=='OC',
                'one normal101OC receipt is logged; no event/concentration or response activation')
        observations.update(before_state=row['before_state'],after_state=row['after_state'],
            own_public_hash=choice['public_view_hash'],normal_dispatch={'old':'USA-04','new':'USA-12','extra_during_effect':0},
            initial_positive_supply=initial_supply,actual_sequential_supply=receipt['details']['supply_checks'],
            changed_spaces=changes,Union_WV_PC_spaces=sorted(union_wv),state_control_WV=state.state_control['West Virginia'],
            normal_round=state.normal_round,strategy_round=state.strategy_round,
            objective=state.objectives['USA'],sw=state.sw,infantry={side:state.total_infantry(side)for side in ('USA','CSA')},
            hand_counts={side:len(state.hands[side])for side in ('USA','CSA')},
            effect_receipt=receipt)
        result['passed']=True
    except Exception as exc:
        result['failure']={'class':type(exc).__name__,'message':str(exc)}
        result['traceback']=traceback.format_exc()
    after_hashes=hashes()
    if before_hashes!=after_hashes:
        result['passed']=False
        result['source_changed_during_audit']=[p for p in before_hashes if before_hashes[p]!=after_hashes[p]]
    result.update(finished_utc=datetime.now(timezone.utc).isoformat(),
        checks_passed=len(checks),observations=observations,source_hashes=after_hashes,
        source_stable=before_hashes==after_hashes,
        source_basis={'rules':'GMT2024','sections':['4.1F','8.1-8.2','11.3A-C','12.1.3-12.1.4'],
          'official_pdf_sha256':'4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4',
          'actual_face':'immutable module images/101.png, visually viewed3OC/CSAevent',
          'paper_objective':'DESIGN_SPECIFICATION priority6 and two-own-normal-play limit'},
        limits=['This is actual index26only, not another independent sample or full game.',
          'Replay uses the same implementation/runtime; no full autonomous policy or exhaustive alternative proof.',
          'No prospective CSA006 choice or later action inspected.',
          'FourUnionPCs establish a later-check position; no guaranteed future control or SW.',
          'One-SP garrisons retain their previously recorded baseline vulnerability.'])
    OUT.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k]for k in ('passed','checks_passed','source_stable','isolated_same_card_replays','completed_games')},indent=2))
    if not result['passed']:
        print(result.get('traceback',result.get('source_changed_during_audit')))
    return 0 if result['passed']else 1

if __name__=='__main__':
    raise SystemExit(main())
