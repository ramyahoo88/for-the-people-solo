#!/usr/bin/env python3
"""Independent event-number and real-driver integration checks.

Default includes a source-face digest check and requires the supplied ZIP.
--components-only excludes only that source-byte test and writes a separate
receipt. Neither mode replays a complete game or independently generates moves.
"""
from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import hashlib,json,random,sys,unittest,zipfile,io
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.events import prepare_event,apply_prepared_event,ordinary_oc_event_effects,resolve_event_roll,EventError,UnsupportedEvent,event_coverage
from src.simulation.event_adapter import play_normal_event
from src.simulation.state import WorldState,RulesBlocked,new_1861_state
from src.simulation.turns import TurnDriver

# Read independently from all32 supplied actual card faces, not imported from events.py.
FIXED={12:('CSA','USA',-3),18:('USA','CSA',-2),32:('CSA','CSA',3),48:('CSA','CSA',3),49:('CSA','USA',-2),50:('CSA','USA',-1),52:('CSA','CSA',5),62:('CSA','USA',-2),64:('USA','USA',1),77:('CSA','USA',-5),90:('CSA','USA',-2),91:('CSA','CSA',1),97:('CSA','CSA',3),108:('USA','CSA',-2),110:('USA','USA',3)}
IDS={2,12,18,26,32,45,48,49,50,52,62,63,64,67,68,69,70,71,72,77,90,91,97,98,108,110,116,120,123,127,128,129}
REMOVALS={26,48,52,68,77,90,91,108,110,116,123,127,128,129}
SIDES={n:a for n,(a,_,_) in FIXED.items()}|{2:'CSA',26:'USA',45:'USA',63:'USA',67:'USA',68:'USA',69:'USA',70:'USA',71:'USA',72:'USA',98:'USA',116:'CSA',120:'USA',123:'USA',127:'USA',128:'CSA',129:'CSA'}

def pure_state(side,card,*,direction='+',blockade=0,amphibious=2,fi=False):
 return {'phase':'strategy','current_side':side,'sw':{'USA':{'value':100,'direction':direction},'CSA':{'value':100,'direction':direction}},'blockade':blockade,'amphibious':amphibious,'foreign_intervention':fi,'own_hand':[card]}

def controlled(seed=9021,*,usa=(67,68,45,26),csa=(116,128,129,120),scenario='1861'):
 # Declared controlled4-card hands. Starting pieces are normal; no random-deal
 # or prior-game reachability claim is made for these isolated fixtures.
 s=new_1861_state(seed,scenario=scenario)
 assert len(set(usa+csa))==len(usa+csa)
 held=set(usa+csa);s.deck.draw_pile=[n for n in s.deck.draw_pile if n not in held]
 s.deck.hands={'USA':list(usa),'CSA':list(csa)};s.deck.draws=len(held)
 s.phase='initiative';d=TurnDriver(s);d.choose_first('USA');s.validate()
 return s,d

class EventReview(unittest.TestCase):
 def test_01_source_face_bytes(self):
  cards={x['number']:x for x in json.loads((ROOT/'data/module_cards.json').read_text())}
  original=ROOT.parent/'upload/For_the_People_3.5.vmod.zip'
  self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),'a0ce1251e7858f48f68e2274ddb1a508a2557f77540681946d64e21fc3455224')
  self.assertEqual(hashlib.sha256((ROOT/'research/rules_2024.pdf').read_bytes()).hexdigest(),'4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4')
  with zipfile.ZipFile(original) as z:
   for n in IDS:
    c=cards[n]
    self.assertEqual(hashlib.sha256(z.read(c['image_member'])).hexdigest(),c['image_sha256'])
    self.assertEqual(c['event_disposition_prototype']=='Card Removed',n in REMOVALS)

 def test_02_all_fixed_sw_cards_both_fortune_directions(self):
  for n,(actor,affected,delta) in FIXED.items():
   for direction in ['+','-']:
    before=pure_state(actor,n,direction=direction);copy=deepcopy(before)
    p=prepare_event(n,actor,before,[n]);after=apply_prepared_event(before,p)
    self.assertEqual(before,copy)
    extra=2 if delta>0 and direction=='-' else -3 if delta<0 and direction=='+' else 0
    self.assertEqual(after['sw'][affected],{'value':100+delta+extra,'direction':'+' if delta>0 else '-'})
    other='CSA' if affected=='USA' else 'USA';self.assertEqual(after['sw'][other],before['sw'][other])

 def test_03_both_sided120_exact_effect(self):
  for side,delta in [('USA',1),('CSA',-1)]:
   before=pure_state(side,120,direction='-')
   after=apply_prepared_event(before,prepare_event(120,side,before,[120]))
   self.assertEqual(after['sw']['USA'],{'value':103 if side=='USA' else 99,'direction':'+' if side=='USA' else '-'})
   self.assertEqual(after['sw']['CSA'],before['sw']['CSA'])

 def test_04_food_shortage_zero_does_not_invent_fortune(self):
  for direction in ['+','-']:
   before=pure_state('USA',45,direction=direction,blockade=0)
   after=apply_prepared_event(before,prepare_event(45,'USA',before,[45]));self.assertEqual(after['sw'],before['sw'])
  before=pure_state('USA',45,blockade=4)
  after=apply_prepared_event(before,prepare_event(45,'USA',before,[45]))
  self.assertEqual(after['sw']['CSA'],{'value':93,'direction':'-'})

 def test_05_blockade_caps_floor_and_each_choice_branch(self):
  for card in [63,68,98,127]:
   for fi,cap in [(False,5),(True,4)]:
    before=pure_state('USA',card,blockade=cap,fi=fi)
    after=apply_prepared_event(before,prepare_event(card,'USA',before,[card]));self.assertEqual(after['blockade'],cap)
  for card in [69,71]:
   before=pure_state('USA',card,blockade=2,amphibious=2)
   a=apply_prepared_event(before,prepare_event(card,'USA',before,[card],{'branch':'blockade'}))
   b=apply_prepared_event(before,prepare_event(card,'USA',before,[card],{'branch':'amphibious'}))
   self.assertEqual((a['blockade'],a['amphibious']),(3,2));self.assertEqual((b['blockade'],b['amphibious']),(2,4))
  before=pure_state('CSA',128,blockade=0)
  self.assertEqual(apply_prepared_event(before,prepare_event(128,'CSA',before,[128]))['blockade'],0)

 def test_06_amphibious_track_is_distinct_from_final_drm_cap(self):
  for n in [67,70,72]:
   before=pure_state('USA',n,amphibious=6)
   self.assertEqual(apply_prepared_event(before,prepare_event(n,'USA',before,[n]))['amphibious'],8)

 def test_07_partial_and_unknown_branches_abort_without_mutation(self):
  for n,side,kwargs in [(2,'CSA',{}),(26,'CSA',{}),(123,'CSA',{}),(116,'CSA',{'amphibious':0}),(129,'CSA',{'amphibious':0})]:
   before=pure_state(side,n,**kwargs);copy=deepcopy(before)
   with self.assertRaises(UnsupportedEvent):prepare_event(n,side,before,[n])
   self.assertEqual(before,copy)
  before=pure_state('USA',61)
  with self.assertRaises(UnsupportedEvent):prepare_event(61,'USA',before,[61])
  for n in [69,71]:
   with self.assertRaises(EventError):prepare_event(n,'USA',pure_state('USA',n),[n],{'branch':'both'})

 def test_08_116_roll_is_deferred_and_all_six_faces_use_strict_greater(self):
  before=pure_state('CSA',116,amphibious=2);p=prepare_event(116,'CSA',before,[116]);self.assertIsNotNone(p.pending_randomness)
  with self.assertRaises(EventError):apply_prepared_event(before,p)
  for die in range(1,7):
   done=resolve_event_roll(p,die);after=apply_prepared_event(before,done)
   self.assertEqual(after['amphibious'],2 if die<=2 else 1)
  with self.assertRaises(EventError):prepare_event(116,'CSA',before,[116],{'die':6})

 def test_09_actual_eight_card_segment_save_restore_and_full_ledger(self):
  s,d=controlled();s.sw={'USA':{'value':100,'direction':'+'},'CSA':{'value':100,'direction':'+'}}
  before_totals={side:s.total_infantry(side) for side in ['USA','CSA']}
  sequence=[('USA',67),('CSA',116),('USA',68),('CSA',128),('USA',45),('CSA',129),('USA',26),('CSA',120)]
  for side,card in sequence[:3]:play_normal_event(d,side,card)
  restored=WorldState.from_dict(json.loads(json.dumps(s.to_dict())));rd=TurnDriver(restored)
  for side,card in sequence[3:]:
   play_normal_event(d,side,card);play_normal_event(rd,side,card)
  self.assertEqual(s.canonical_hash(),restored.canonical_hash())
  self.assertEqual(s.normal_round,{'USA':4,'CSA':4});self.assertEqual(s.phase,'capital_relocation');self.assertEqual(s.current_side,None)
  self.assertEqual(s.hands,{'USA':[],'CSA':[]});self.assertEqual(s.deck.resolving,[])
  self.assertEqual(set(s.deck.removed),{68,116,128,129,26});self.assertEqual(set(s.deck.discard),{67,45,120})
  self.assertEqual(len(s.deck.draw_pile),122);self.assertEqual(s.deck.draws,8)
  self.assertEqual(s.sw,{'USA':{'value':96,'direction':'-'},'CSA':{'value':95,'direction':'-'}})
  self.assertEqual({side:s.total_infantry(side) for side in before_totals},before_totals)
  # The next required phase is not implemented by this event adapter.
  last=s.canonical_hash()
  with self.assertRaises(RulesBlocked):d.advance_phase()
  self.assertEqual(s.canonical_hash(),last)

 def test_10_mandatory_and_hidden_rng_boundaries(self):
  s,d=controlled(usa=(67,81,68,18),csa=(116,12,32,52));s.ep_qualified_while_held=True
  before=s.canonical_hash()
  with self.assertRaises(ValueError):play_normal_event(d,'USA',67)
  self.assertEqual(s.canonical_hash(),before)
  view=s.public_view('USA')
  for forbidden in ['dice_rng_state','general_rng_state','draw_pile','hands','logs']:self.assertNotIn(forbidden,view)
  self.assertEqual(view['own_hand'],[67,81,68,18]);self.assertEqual(view['opponent_card_count'],4)

 def test_11_post_die_failure_rolls_back_ledger_and_rng(self):
  s,d=controlled();play_normal_event(d,'USA',67);before=s.to_dict();called=[]
  def fail(pub,plan):
   self.assertNotIn(116,pub['own_hand']);self.assertIsNotNone(plan.resolution);called.append(plan.resolution['die'])
   raise RulesBlocked('Independent injected post-die failure',subsystem='event_review_injection')
  with patch('src.simulation.event_adapter.apply_prepared_event',side_effect=fail):
   with self.assertRaises(RulesBlocked):play_normal_event(d,'CSA',116)
  self.assertEqual(len(called),1);self.assertEqual(s.to_dict(),before)

 def test_12_campaign_terminal_and_1861_nonterminal_are_separate(self):
  for scenario in ['campaign','1861']:
   s,d=controlled(usa=(18,68,67,45),csa=(12,32,52,77),scenario=scenario)
   s.sw['CSA']={'value':1,'direction':'-'}
   play_normal_event(d,'USA',18)
   self.assertEqual(s.sw['CSA'],{'value':-1,'direction':'-'})
   self.assertIn(18,s.deck.discard);self.assertNotIn(18,s.hands['USA'])
   if scenario=='campaign':
    self.assertTrue(s.game_over);self.assertEqual(s.phase,'game_over');self.assertIsNone(s.current_side)
    self.assertEqual(s.result['winner'],'USA');self.assertEqual(s.result['rule'],'17.21');self.assertEqual(s.result['checkpoint'],'after_effect')
    before=s.canonical_hash()
    with self.assertRaises(RulesBlocked):play_normal_event(d,'CSA',12)
    self.assertEqual(s.canonical_hash(),before)
   else:
    self.assertFalse(s.game_over);self.assertEqual(s.current_side,'CSA');self.assertEqual(s.phase,'strategy')

 def test_14_only_committed_random_event_advances_one_die(self):
  s,d=controlled();initial=s.dice_rng_state
  expected=random.Random();expected.setstate(initial);die=expected.randint(1,6)
  play_normal_event(d,'USA',67);self.assertEqual(s.dice_rng_state,initial)
  receipt=play_normal_event(d,'CSA',116)
  self.assertEqual(receipt.details['event_plan']['resolution']['die'],die)
  self.assertEqual(s.dice_rng_state,expected.getstate())
  self.assertEqual(s.amphibious,2 if die<=2 else 1)

 def test_13_all_prepared_identity_disposition_and_coverage(self):
  c=event_coverage();self.assertEqual(set(c['normal_handler_ids']),IDS)
  self.assertEqual(c['counts'],{'effect_builder_complete':27,'partial_effect_builder':5,'blocked':98})
  for n in IDS:
   side=SIDES[n];choices={'branch':'sw'} if n==2 else {'branch':'blockade'} if n in {69,71} else None
   p=prepare_event(n,side,pure_state(side,n),[n],choices)
   self.assertEqual(p.disposition,'removed' if n in REMOVALS else 'discard')
   self.assertEqual(ordinary_oc_event_effects(n,side,[n]),())

if __name__=='__main__':
 component='--components-only' in sys.argv
 tests=unittest.defaultTestLoader.loadTestsFromTestCase(EventReview)
 if component:tests=unittest.TestSuite(t for t in tests if t._testMethodName!='test_01_source_face_bytes')
 else:
  if not (ROOT.parent/'upload/For_the_People_3.5.vmod.zip').exists() or not (ROOT/'research/rules_2024.pdf').exists():raise SystemExit('Strict source audit requires original module ZIP and2024rulesPDF')
 stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(tests)
 sources=['src/simulation/events.py','src/simulation/event_adapter.py','src/simulation/state.py','src/simulation/turns.py','src/simulation/victory.py','data/module_cards.json','data/simulation/event_coverage.json']
 receipt={'scope':'Independent32-face numeric/event-driver review; scripted eight-card Strategy segment, not whole turn/game/campaign or strategic policy sample','components_only':component,'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'results':stream.getvalue(),'fixed_sw_pairs':30,'visually_reviewed_card_faces':32 if not component else 'Retained source audit, not repeated in component mode','source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sources},'full_games':0,'limits':['Only27complete builders/5partial branches;98cards blocked','Actual suppliedmodulefaces, no full2024physicaldeck equivalence claim','No all-card movement/battle/phase engine or win rates','Controlled hands/sequence, not bot-selected Strategy deal','Components mode excludes only originalZIP bytecheck; it does not repeat a visual audit']}
 target='event_review_components.json' if component else 'event_review_receipt.json'
 (ROOT/'evidence/simulation'/target).write_text(json.dumps(receipt,indent=2)+'\n')
 print(stream.getvalue());sys.exit(0 if result.wasSuccessful() else 1)
