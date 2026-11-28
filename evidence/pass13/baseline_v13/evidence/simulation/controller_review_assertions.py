"""Independent Dispatch/normal-round/attempt-boundary review.

Five bounded cases. Raw Campaign/response reservations probe lifecycle guards,
not the legality/effect execution of those still-unimplemented game actions.
"""
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.controller import initialize_dispatches,prepare_normal_dispatch,policy_view
from src.simulation.event_adapter import play_normal_event
from src.simulation.runner import Journal,start_attempt,summarize_attempts
from src.simulation.state import WorldState,new_1861_state
from src.simulation.turns import TurnDriver

OBSERVATIONS={}
PATHS=['src/simulation/controller.py','src/simulation/runner.py','src/simulation/state.py',
       'src/simulation/turns.py','src/simulation/event_adapter.py','src/policy.py',
       'data/dispatch_decks.json','docs/DESIGN_SPECIFICATION.md']
BEFORE_HASH={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in PATHS}


def fixture(usa=(68,67,10,18),csa=(12,32,52,77),seed=47):
    s=new_1861_state(seed);initialize_dispatches(s)
    used=set(usa+csa)
    s.deck.draw_pile=[n for n in s.deck.draw_pile if n not in used]
    s.deck.hands={'USA':list(usa),'CSA':list(csa)};s.deck.draws=len(used)
    s.phase='initiative';d=TurnDriver(s);d.choose_first('USA');s.validate()
    return s,d


def all_keys(value):
    if isinstance(value,dict):
        for k,v in value.items():
            yield k
            yield from all_keys(v)
    elif isinstance(value,list):
        for v in value:yield from all_keys(v)


class ControllerReview(unittest.TestCase):
    def test01_independent_setup_then_normal_sequence_and_no_strategy_resource(self):
        s=new_1861_state(47)
        cards_before=deepcopy(s.deck.to_dict());dice_before=s.dice_rng_state
        initialize_dispatches(s)
        expected={}
        for side,salt in [('USA',0x555341),('CSA',0x435341)]:
            ids=[f'{side}-{n:02}' for n in range(1,25)]
            random.Random(47^salt).shuffle(ids)
            expected[side]={'setup':ids.pop(),'normal1':ids.pop()}
            row=s.dispatch_state[side]['deck']
            self.assertEqual(row['current'],expected[side]['setup'])
            self.assertEqual((len(row['draw_pile']),len(row['discard'])),(23,0))
            self.assertEqual(len(set(row['draw_pile']+[row['current']])),24)
        self.assertEqual(s.deck.to_dict(),cards_before)
        d=TurnDriver(s);d.deal();d.choose_first('USA')
        dealt=deepcopy(s.deck.to_dict());infantry={side:s.total_infantry(side) for side in ('USA','CSA')}
        normal=prepare_normal_dispatch(s)
        self.assertEqual(normal,expected['USA']['normal1'])
        self.assertEqual(s.dispatch_state['USA']['deck']['discard'],[expected['USA']['setup']])
        self.assertEqual(s.deck.to_dict(),dealt)
        self.assertEqual(s.dice_rng_state,dice_before)
        self.assertEqual(s.strategy_round,0)
        self.assertEqual({side:s.total_infantry(side) for side in infantry},infantry)
        self.assertEqual([s.logs[i]['kind'] for i in (0,1)],['dispatch_setup_response','dispatch_setup_response'])
        OBSERVATIONS['seed47_expected_faces']=expected

    def test02_real_normal_events_decrement_only_actors_clock_once(self):
        s,d=fixture();s.objectives['USA']={'target':'Kentucky','plays_remaining':2}
        cards_before=s.deck.draws;steps=[]
        for side,n in [('USA',68),('CSA',12),('USA',67)]:
            before=deepcopy(s.objectives['USA'])
            current=prepare_normal_dispatch(s)
            self.assertEqual(s.objectives['USA'],before)
            hash_after_reveal=s.canonical_hash()
            self.assertEqual(prepare_normal_dispatch(s),current)
            self.assertEqual(s.canonical_hash(),hash_after_reveal)
            play_normal_event(d,side,n)
            steps.append({'side':side,'card':n,'face':current,'objective_after':deepcopy(s.objectives['USA'])})
        self.assertEqual(steps[0]['objective_after'],{'target':'Kentucky','plays_remaining':1})
        self.assertEqual(steps[1]['objective_after'],{'target':'Kentucky','plays_remaining':1})
        self.assertEqual(steps[2]['objective_after'],{'target':None,'plays_remaining':0})
        self.assertEqual(s.normal_round,{'USA':2,'CSA':1})
        self.assertEqual(s.deck.draws,cards_before)
        self.assertEqual(s.dispatch_state['USA']['prepared_normal_round'],[1,2])
        self.assertEqual(len(s.dispatch_state['USA']['deck']['draw_pile']),21)
        self.assertEqual(len(s.dispatch_state['CSA']['deck']['draw_pile']),22)
        OBSERVATIONS['objective_postfix_controlled_events']=steps

    def test03_active_campaign_response_and_reinforcement_never_flip(self):
        s,_=fixture(usa=(83,68,67,10),csa=(89,12,32,52))
        s.objectives['USA']={'target':'Kentucky','plays_remaining':2}
        prepare_normal_dispatch(s)
        # Bookkeeping-window fixture only; no Campaign/Quaker effect is executed.
        s.deck.reserve('USA',83,'EC',kind='normal')
        before=s.canonical_hash()
        with self.assertRaises(ValueError):prepare_normal_dispatch(s)
        self.assertEqual(s.canonical_hash(),before)
        s.deck.reserve('CSA',89,'EC',kind='response')
        before=s.canonical_hash()
        with self.assertRaises(ValueError):prepare_normal_dispatch(s)
        self.assertEqual(s.canonical_hash(),before)
        s.deck.finish(89)
        before=s.canonical_hash()
        with self.assertRaises(ValueError):prepare_normal_dispatch(s)
        self.assertEqual(s.canonical_hash(),before)
        self.assertEqual(s.normal_round,{'USA':0,'CSA':0})
        self.assertEqual(s.objectives['USA'],{'target':'Kentucky','plays_remaining':2})
        self.assertEqual(s.dispatch_state['USA']['prepared_normal_round'],[1,1])
        self.assertEqual(len(s.dispatch_state['USA']['deck']['draw_pile']),22)
        r,_=fixture();r.phase='reinforcement_C_USA';before=r.canonical_hash()
        with self.assertRaises(ValueError):prepare_normal_dispatch(r)
        self.assertEqual(r.canonical_hash(),before)
        OBSERVATIONS['response_fixture_scope']='Raw real-card reservation/disposition and controller gating; not complete Campaign or response execution'

    def test04_private_restore_reentry_and_hidden_order_boundary(self):
        s,_=fixture();prepare_normal_dispatch(s)
        restored=WorldState.from_dict(json.loads(json.dumps(s.to_dict())))
        self.assertEqual(restored.canonical_hash(),s.canonical_hash())
        before=restored.canonical_hash();face=prepare_normal_dispatch(restored)
        self.assertEqual(face,s.dispatch_state['USA']['deck']['current'])
        self.assertEqual(restored.canonical_hash(),before)
        public=policy_view(restored,'USA')
        forbidden={'seed','draw_pile','rng_state','dice_rng_state','general_rng_state','dispatch_state'}
        self.assertFalse(set(all_keys(public))&forbidden)
        # Swap enemy hidden identities with real undealt cards, conserving all130.
        altered=restored.clone();old=altered.hands['CSA'][0];new=altered.deck.draw_pile.pop()
        altered.hands['CSA'][0]=new;altered.deck.draw_pile.append(old);altered.validate()
        self.assertEqual(policy_view(altered,'USA'),public)
        with self.assertRaises(ValueError):initialize_dispatches(restored)
        # Malformed saved bot decks must fail before pending-token shortcuts and
        # before public access; generic WorldState restore may defer this check.
        malformed=[]
        for label,mutate in [
            ('duplicate_id',lambda r:r['deck']['draw_pile'].__setitem__(-1,r['deck']['draw_pile'][0])),
            ('wrong_side',lambda r:r['deck'].__setitem__('side','CSA')),
            ('enemy_current',lambda r:r['deck'].__setitem__('current','CSA-01')),
            ('future_token',lambda r:r.__setitem__('prepared_normal_round',[2,1])),
            ('invalid_rng',lambda r:r['deck'].__setitem__('rng_state',None)),
        ]:
            raw=restored.to_dict();mutate(raw['dispatch_state']['USA'])
            broken=WorldState.from_dict(raw)
            unchanged=broken.canonical_hash()
            for operation in (lambda:prepare_normal_dispatch(broken),lambda:policy_view(broken,'USA')):
                with self.assertRaises(ValueError):operation()
                self.assertEqual(broken.canonical_hash(),unchanged)
            malformed.append(label)
        # Validator accepts tuples as equivalent private token representation.
        # Re-entry must therefore normalize it rather than reveal another card.
        raw=restored.to_dict();raw['dispatch_state']['USA']['prepared_normal_round']=(1,1)
        tuple_state=WorldState.from_dict(raw);unchanged=tuple_state.canonical_hash()
        same=prepare_normal_dispatch(tuple_state)
        self.assertEqual(same,restored.dispatch_state['USA']['deck']['current'])
        self.assertEqual(tuple_state.canonical_hash(),unchanged)
        self.assertEqual(policy_view(tuple_state,'USA'),public)
        OBSERVATIONS['snapshot_postfix']={'rejected_without_mutation':malformed,
                                          'accepted_tuple_same_round_is_idempotent':True}

    def test05_seeded_attempts_halt_before_missing_choices_and_never_get_rates(self):
        rows=[start_attempt(n) for n in (1,2,7)]
        for row in rows:
            self.assertFalse(row['completed']);self.assertFalse(row['countable_complete_game'])
            self.assertEqual(row['classification'],'unsupported_rule')
            self.assertEqual(row['normal_plays_completed'],0)
            self.assertIsNone(row['winner']);Journal.validate(row['journal'])
            final=WorldState.from_dict(row['final_private_replay_state'])
            self.assertEqual({s:len(final.hands[s]) for s in ('USA','CSA')},{'USA':4,'CSA':4})
            self.assertEqual(len(final.deck.draw_pile),122)
            self.assertEqual(final.deck.discard+final.deck.removed+final.deck.resolving,[])
            if row['halt']['subsystem']=='legal_candidate_generation':
                before=final.canonical_hash();prepare_normal_dispatch(final)
                self.assertEqual(final.canonical_hash(),before)
            self.assertFalse(set(all_keys(row['next_policy_view']))&{'seed','draw_pile','rng_state','dice_rng_state','dispatch_state'})
            self.assertIn('Python',row['rng_replay']['implementation'])
            self.assertIn('JavaScript',row['rng_replay']['scope'])
        self.assertEqual([r['halt']['subsystem'] for r in rows],['legal_candidate_generation','legal_candidate_generation','initiative_policy'])
        self.assertNotIn('normal_dispatch',[x['kind'] for x in rows[2]['journal']])
        self.assertEqual(rows[2]['final_private_replay_state']['dispatch_state']['CSA']['prepared_normal_round'],None)
        summary=summarize_attempts(rows)
        self.assertEqual((summary['started_attempts'],summary['completed_games'],summary['draws']),(3,0,0))
        self.assertIsNone(summary['union_win_rate']);self.assertIsNone(summary['confederate_win_rate'])
        OBSERVATIONS['attempts']=[{'seed':r['seed'],'halt':r['halt']['subsystem'],'normal_plays':r['normal_plays_completed']} for r in rows]
        OBSERVATIONS['summary']=summary


if __name__=='__main__':
    stream=StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ControllerReview))
    after_hash={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in PATHS}
    receipt={'scope':'Independent five-case Dispatch/controller/attempt boundary audit; not whole-game or response/Campaign execution validation',
             'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'output':stream.getvalue(),
             'source_epoch_unchanged_during_run':BEFORE_HASH==after_hash,'source_sha256':after_hash,
             'observations':OBSERVATIONS,'complete_games':0,'physical_trials':0}
    out=ROOT/'evidence/simulation/controller_review_receipt.json';out.write_text(json.dumps(receipt,indent=2)+'\n')
    print(stream.getvalue());print(json.dumps({'tests_run':result.testsRun,'passed':result.wasSuccessful(),'source_epoch_unchanged':BEFORE_HASH==after_hash}))
    sys.exit(0 if result.wasSuccessful() and BEFORE_HASH==after_hash else 1)
