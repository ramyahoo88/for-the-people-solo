#!/usr/bin/env python3
"""Independent numeric/full-world state-control checks; no complete games.

All positions are constructed phase inputs, not claimed historical playthroughs.
External predicates remain explicit and cannot certify missing naval/LOC engines.
"""
from pathlib import Path
from copy import deepcopy
import hashlib,json,unittest,sys,io
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state,WorldState,RulesBlocked
from src.simulation.state_control import resolve_state_control,register_state_control,STATE_PARAMETERS,MISSISSIPPI_PORTS
from src.simulation.phases import resolve_weariness
from src.simulation.turns import TurnDriver
from src.simulation.victory import campaign_final

PARAMS={'Missouri':(7,10),'Kentucky':(7,10),'West Virginia':(4,5),'Tennessee':(13,10),'Arkansas':(6,5),'Texas':(3,7),'Louisiana':(6,7),'Mississippi':(10,7),'Alabama':(9,7),'Georgia':(12,15),'Florida':(5,5),'North Carolina':(10,7),'South Carolina':(9,7),'Virginia':(14,15)}
PORTS={'Wheeling','Parkersburg','Cincinnati','Evansville','Louisville','Paducah','Columbus, KY','Cairo','Alton','Memphis','Clarksville, TN','Dover, TN','Nashville','Pittsburg Landing','Vicksburg','Grand Gulf','Port Hudson','New Orleans','Forts St. Philip/Jackson','Baton Rouge','Tuscumbia','Decatur, AL','New Madrid','St. Louis'}

def world(*,turn=2,scenario='1861'):
 s=new_1861_state(7401,scenario=scenario);s.turn=turn;s.phase='political_state';return s

def mark(s,state,side,count,exclude=()):
 enemy='CSA' if side=='USA' else'USA'
 candidates=[x for x in s.spaces.values() if x.state==state and x.name not in exclude and not x.infantry[enemy] and x.fort!=enemy]
 assert len(candidates)>=count,(state,count,len(candidates))
 for x in candidates[:count]:x.pc=side
 return [x.name for x in candidates[:count]]

def destroyed(s,*names):
 for name in names:
  s.spaces[name].resource_destroyed=True
  if name not in s.destroyed_resources:s.destroyed_resources.append(name)

def clear_river_denials(s):
 for name in PORTS:
  q=s.spaces[name]
  if q.fort=='CSA':q.fort=None;s.available_forts['CSA']+=1
  if q.coastal_fort:q.pc='USA'
  q.naval_weapons={}

def cavalry(s,target):
 s.spaces['Pittsburgh'].infantry['USA']-=1
 s.generals['Pleasonton'].update(status='map',space=target,revealed=True)
 s.spaces[target].generals.append('Pleasonton');s.spaces[target].cavalry.append('Pleasonton')
 s.cavalry['Pleasonton']={'general':'Pleasonton','side':'USA','space':target,'sp':1}

def all_sp(s):return sum(s.total_infantry(side) for side in ['USA','CSA'])+sum(x['sp'] for x in s.cavalry.values())

class StateControlReview(unittest.TestCase):
 def test_01_actual_layout_table_and_exact24_ports(self):
  self.assertEqual({n:(r['threshold'],r['sw']) for n,r in STATE_PARAMETERS.items()},PARAMS)
  self.assertEqual(set(MISSISSIPPI_PORTS),PORTS);self.assertEqual(len(MISSISSIPPI_PORTS),24)

 def test_02_first_border_control_six_literal_sw_cases(self):
  for state,(threshold,value) in list(PARAMS.items())[:3]:
   for side in ['USA','CSA']:
    with self.subTest(state=state,side=side):
     s=world();mark(s,state,side,threshold);before=all_sp(s)
     resolve_state_control(s)
     self.assertEqual(s.state_control[state],side);self.assertEqual(s.border_first_control[state],side)
     self.assertEqual(s.sw[side],{'value':100+value+(2 if side=='USA' else 0),'direction':'+'})
     other='CSA' if side=='USA' else'USA';self.assertEqual(s.sw[other],{'value':100,'direction':'+' if other=='CSA' else '-'})
     self.assertEqual(all_sp(s),before)

 def test_03_first_fill_preserves_enemy_force_fort_and_friendly_cavalry(self):
  s=world();q=s.spaces['Jefferson City'];q.pc='USA';q.fort='USA';s.available_forts['USA']-=1
  mark(s,'Missouri','CSA',7,exclude=['St. Louis','Jefferson City'])
  resolve_state_control(s)
  self.assertEqual(s.spaces['St. Louis'].pc,'USA');self.assertEqual(s.spaces['Jefferson City'].pc,'USA')
  self.assertEqual(s.spaces['Jefferson City'].fort,'USA');self.assertEqual(s.border_first_control['Missouri'],'CSA')
  t=world(turn=10,scenario='campaign');target='Charleston, WV';mark(t,'West Virginia','USA',4,exclude=[target]);t.spaces[target].pc='CSA';cavalry(t,target)
  resolve_state_control(t)
  self.assertIsNone(t.spaces[target].pc);self.assertEqual(t.state_control['West Virginia'],'USA')

 def test_04_csa_first_conversion_has_both_sw_effects_no_second_fill(self):
  s=world();s.state_control['Missouri']='CSA';s.border_first_control['Missouri']='CSA'
  rows=[x for x in s.spaces.values() if x.state=='Missouri']
  for x in rows:x.pc='CSA'
  for x in rows[:7]:x.pc='USA'
  untouched=rows[-1].name;resolve_state_control(s)
  self.assertEqual(s.sw,{'USA':{'value':112,'direction':'+'},'CSA':{'value':87,'direction':'-'}})
  self.assertEqual(s.spaces[untouched].pc,'CSA');self.assertEqual(s.border_first_control['Missouri'],'CSA')
  for x in rows:x.pc='CSA'
  before=deepcopy(s.sw);s.turn=3;resolve_state_control(s)
  self.assertEqual(s.state_control['Missouri'],'USA');self.assertEqual(s.sw,before)

 def test_05_original_state_conversion_loses_only_confederate_value_once(self):
  s=world();mark(s,'Texas','USA',3);destroyed(s,'Marshall')
  resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
  self.assertEqual(s.state_control['Texas'],'USA');self.assertEqual(s.sw['USA']['value'],100)
  self.assertEqual(s.sw['CSA'],{'value':90,'direction':'-'})
  for q in s.spaces.values():
   if q.state=='Texas':q.pc='CSA'
  s.turn=3;resolve_state_control(s)
  self.assertEqual(s.state_control['Texas'],'USA');self.assertEqual(s.sw['CSA']['value'],90)

 def test_06_unknown_and_contradictory_conditions_roll_back_whole_step(self):
  s=world();mark(s,'West Virginia','USA',4);mark(s,'Texas','USA',3)
  before=s.canonical_hash()
  with self.assertRaises(RulesBlocked):resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
  self.assertEqual(s.canonical_hash(),before) #KnownliveMarshallcannotbeoverruled.
  destroyed(s,'Marshall');before=s.canonical_hash()
  with self.assertRaises(RulesBlocked):resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:None)
  self.assertEqual(s.canonical_hash(),before)
  with self.assertRaises(ValueError):resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:'closed')
  self.assertEqual(s.canonical_hash(),before)

 def test_07_two_original_union_states_repeat_but_border_never_joins_penalty(self):
  s=world();s.sw={'USA':{'value':100,'direction':'+'},'CSA':{'value':100,'direction':'-'}}
  for name in ['Uniontown','Johnstown','Lewistown','Trenton','Camden, NJ','Atlantic City']:s.spaces[name].pc='CSA'
  s.state_control['Kentucky']='USA';s.border_first_control['Kentucky']='USA';mark(s,'Kentucky','CSA',7)
  before=all_sp(s);resolve_state_control(s)
  self.assertEqual(s.sw,{'USA':{'value':87,'direction':'-'},'CSA':{'value':112,'direction':'+'}})
  self.assertEqual(s.state_control['Kentucky'],'USA');self.assertEqual(all_sp(s),before)
  s.turn=3;resolve_state_control(s)
  self.assertEqual(s.sw,{'USA':{'value':77,'direction':'-'},'CSA':{'value':122,'direction':'+'}})

 def test_08_valley_doubles_pc_spaces_not_cavalry_presence(self):
  s=world(turn=10,scenario='campaign');valley={'Winchester, VA','Staunton','Strasburg'}
  for name in ['Winchester, VA','Staunton']:s.spaces[name].pc='USA'
  existing={q.name for q in s.spaces.values() if q.state=='Virginia' and q.control=='USA'}
  mark(s,'Virginia','USA',7,exclude=valley|existing);cavalry(s,'Strasburg');destroyed(s,'Richmond')
  resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
  self.assertEqual(s.state_control['Virginia'],'CSA') #2starting+4valley+7ordinary=13.
  s.spaces['Strasburg'].pc='USA';resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
  self.assertEqual(s.state_control['Virginia'],'USA');self.assertEqual(s.sw['CSA']['value'],82)

 def test_09_mississippi_foreign_intervention_unknowns_and_once_only(self):
  s=world();s.foreign_intervention=True;clear_river_denials(s);before=s.canonical_hash()
  with self.assertRaises(RulesBlocked):resolve_state_control(s)
  self.assertEqual(s.canonical_hash(),before)
  with self.assertRaises(RulesBlocked):resolve_state_control(s,mississippi_control=lambda _:None)
  self.assertEqual(s.canonical_hash(),before)
  with self.assertRaises(ValueError):resolve_state_control(s,mississippi_control=lambda _:1)
  self.assertEqual(s.canonical_hash(),before)
  resolve_state_control(s,mississippi_control=lambda _:True)
  self.assertEqual(s.sw,{'USA':{'value':112,'direction':'+'},'CSA':{'value':100,'direction':'+'}})
  self.assertTrue(s.mississippi_bonus_awarded)
  s.spaces['Columbus, KY'].fort='CSA';s.available_forts['CSA']-=1;s.turn=3
  def prohibited(_):raise AssertionError('Alreadyawardedbonusneedsnoneworacle')
  resolve_state_control(s,mississippi_control=prohibited);self.assertEqual(s.sw['USA']['value'],112)

 def test_10_hunley_torpedo_do_not_deny_but_ironclad_does(self):
  for weapon,awarded in [('Hunley',True),('torpedo',True),('ironclad',False)]:
   s=world();clear_river_denials(s);s.spaces['New Orleans'].naval_weapons={weapon:'CSA'}
   resolve_state_control(s,mississippi_control=lambda _:True)
   self.assertEqual(s.mississippi_bonus_awarded,awarded)
   self.assertEqual(s.sw['USA']['value'],112 if awarded else 100)

 def test_11_border_history_migration_and_public17_3_distinction(self):
  raw=world().to_dict();raw.pop('border_first_control')
  self.assertEqual(WorldState.from_dict(raw).border_first_control,{'Missouri':None,'Kentucky':None,'West Virginia':None})
  raw['state_control']['Kentucky']='USA'
  with self.assertRaises(RulesBlocked):WorldState.from_dict(raw)
  for first in ['USA','CSA']:
   x=deepcopy(raw);x['border_first_control']={'Missouri':None,'Kentucky':first,'West Virginia':None}
   restored=WorldState.from_dict(x);self.assertEqual(restored.public_view('USA')['border_first_control']['Kentucky'],first)
   #17.3 scalar witness only: caller-derivedcancellationmustdistinguishhistory.
   result=campaign_final(controlled_states=10,cancelled_states=1 if first=='USA' else 0,union_sw=100,confederate_sw=100)
   self.assertEqual(result.winner,'CSA' if first=='USA' else 'USA')

 def test_12_csa_fall_order_projects_ep_tail_only_when_real(self):
  for turn,ep,expected in [(2,False,{'value':98,'direction':'+'}),(3,False,{'value':98,'direction':'+'}),(3,True,{'value':96,'direction':'-'})]:
   s=world(turn=turn);s.emancipation=ep;s.sw['CSA']={'value':104,'direction':'+'}
   s.state_control['Missouri']='CSA';s.border_first_control['Missouri']='CSA'
   for q in s.spaces.values():
    if q.state=='Missouri':q.pc='CSA'
   mark(s,'Missouri','USA',7)
   for n in ['Uniontown','Johnstown','Lewistown']:s.spaces[n].pc='CSA'
   resolve_state_control(s);self.assertEqual(s.sw['CSA'],expected)
   if ep:
    s.phase='political_weariness';resolve_weariness(s);self.assertEqual(s.sw['CSA'],{'value':91,'direction':'-'})

 def test_13_actual_step2_ending_stops_driver_before_weariness(self):
  s=world(scenario='campaign');s.sw['CSA']={'value':9,'direction':'+'};mark(s,'Texas','USA',3);destroyed(s,'Marshall')
  d=TurnDriver(s);register_state_control(d,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
  d.advance_phase()
  self.assertTrue(s.game_over);self.assertEqual(s.phase,'game_over');self.assertIsNone(s.current_side)
  self.assertEqual(s.sw['CSA'],{'value':-1,'direction':'-'});self.assertEqual(s.result['checkpoint'],'political_state')
  before=s.canonical_hash()
  with self.assertRaises(ValueError):d.advance_phase()
  self.assertEqual(s.canonical_hash(),before)

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(StateControlReview);out=io.StringIO();result=unittest.TextTestRunner(stream=out,verbosity=2).run(suite)
 paths=['src/simulation/state_control.py','src/simulation/state.py','src/simulation/phases.py','src/simulation/turns.py','src/simulation/victory.py']
 receipt={'scope':'Independent12.1/12.4/12.8/17.3-history phase fixtures and numeric witnesses; not a complete game or all-condition oracle','tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'results':out.getvalue(),'source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},'source_review':{'rules_sha256':'4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4','printed_page39_layout_viewed':True,'actual82_face_viewed':True,'references':['12.1.1-12.1.4','8.43','12.4','12.8','4.42','17.3']},'literal_threshold_rows':14,'literal_mississippi_ports':24,'first_border_numeric_cases':6,'full_games':0,'limits':['Constructedphasepositions;nofullpriorhistory','Actualport/LOCnavalstatepredicatesremainexternallycertified','Optionalfirst-borderfillusesfixedpolicytofillalleligibleemptyspaces','17.3scalarcancellationwitnessisnotanintegratedWorldStateendgameexecutor','No full2024physicalcomponentclaim or competitive win rate']}
 (ROOT/'evidence/simulation/state_control_review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(out.getvalue());sys.exit(0 if result.wasSuccessful() else 1)
