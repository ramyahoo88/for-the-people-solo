#!/usr/bin/env python3
"""Complete printed-example turn accounting, NOT a bot or full game engine.

Reconstructs Spring then Summer1861 from GMT2024 examplepp5-8/setup11.
Moves/routes are supplied from that example, not generated or topology-checked.
Actual card-face disposition is retained: #11 is discarded and #42 removed.
The trace checks accounting only; it does not generate bot decisions.
"""
from pathlib import Path
from copy import deepcopy
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[1]

def recorded_rules_digest():
 # Original commercial rules are deliberately omitted from the development ZIP.
 # Check their bytes when locally available; a clean rebuild uses the retained
 # declared-profile fingerprint for provenance, not a fresh rules-source audit.
 digest=json.loads((ROOT/'data/rules_profile.json').read_text())['rules_sha256']
 source=ROOT/'research/rules_2024.pdf'
 if source.exists():assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
 return digest

def run():
 ledger=[];checks=[]
 def check(label,value):
  checks.append({'check':label,'passed':bool(value)})
  assert value,label
 U={'Washington DC':5,'Springfield IL':1,'Cairo IL':1,'Indianapolis IN':1,'Frederick MD':1,'St Louis MO':2,'Cincinnati OH':1,'Columbus OH':1,'Pittsburgh PA':2,'Philadelphia PA':1,'Harpers Ferry VA':2,'Fort Monroe VA':1}
 C={'Fayetteville AR':1,'Little Rock AR':1,'Mobile AL':1,'Columbus KY':1,'Fort Sumter SC':1,'Dover TN':1,'Memphis TN':1,'Nashville TN':1,'Winchester VA':1,'Manassas VA':3,'Richmond VA':1}
 armies={'USA':{'Potomac':{'space':'Washington DC','commander':'McDowell'}},'CSA':{}}
 stocks={'USA':U,'CSA':C};cavalry={};sw={'USA':[100,'-'],'CSA':[100,'+']}
 pc={'USA':{'St Louis MO','Harpers Ferry VA','Fort Monroe VA','Fort Pickens FL'},'CSA':{'Columbus KY','New Madrid MO'}}
 hands={'USA':set(),'CSA':set()};removed=set();spent=[];blockade=0
 def total(side):return sum(stocks[side].values())+(sum(cavalry.values()) if side=='CSA' else 0)
 def change(side,n,why):
  before=sw[side][:];direction='+' if n>0 else '-';bonus=0
  if n and before[1]!=direction:bonus=2 if n>0 else -3
  sw[side]=[before[0]+n+bonus,direction if n else before[1]]
  return {'side':side,'reason':why,'base':n,'fortune':bonus,'before':before,'after':sw[side][:]}
 def snap(label,detail=None):
  check(label+' nonnegative infantry',all(v>=0 for s in stocks.values() for v in s.values()))
  ledger.append({'step':label,'detail':detail or {},'USA_total_SP':total('USA'),'CSA_total_SP':total('CSA'),
   'SW':deepcopy(sw),'blockade':blockade,'hands':{s:sorted(v) for s,v in hands.items()},'removed_cards':sorted(removed),
   'infantry':{s:{k:v for k,v in sorted(vals.items()) if v} for s,vals in stocks.items()},'cavalry':deepcopy(cavalry),
   'explicit_PCs':{s:sorted(v) for s,v in pc.items()},'armies':deepcopy(armies)})
 def take(side,card,use,remove=False):
  check(f'{side} actually holds card{card}',card in hands[side]);hands[side].remove(card)
  if remove:removed.add(card)
  spent.append({'side':side,'card':card,'use':use,'removed':remove})
 def add(side,space,n):stocks[side][space]=stocks[side].get(space,0)+n
 def transfer(side,source,dest,n):
  check(f'{side} {source} has {n} infantry',stocks[side].get(source,0)>=n)
  add(side,source,-n);add(side,dest,n)
 def place(side,spaces):
  for name in spaces:pc[side].add(name);pc['CSA' if side=='USA' else 'USA'].discard(name)
 def attrition(side,space):
  before=stocks[side].get(space,0)+(cavalry.get(space,0) if side=='CSA' else 0)
  loss=0 if before<=2 else 1 if before<=6 else 2
  check(f'{space} selected infantry can meet normal attrition',stocks[side].get(space,0)>=loss)
  add(side,space,-loss);return {'space':space,'before':before,'normal_loss':loss,'forage_loss':0,'after':before-loss}
 check('initialUSA19',total('USA')==19);check('initialCSA13',total('CSA')==13)
 hands={'USA':{29,43,44,68},'CSA':{91,12,50,42}};snap('Spring setup',{'source_pages':[5,11],'reinforcements':'Skipped','initiative':'Union; no CSA Campaign'})
 take('USA',29,'EC',True);place('USA',['Lexington KY','Louisville KY']);snap('Spring U1 #29')
 take('CSA',91,'EC',True);snap('Spring C1 #91',change('CSA',1,'Letters of Marque'))
 take('USA',43,'EC',True);add('USA','Kansas City MO',1);snap('Spring U2 #43',{'PC_placed_immediately':False})
 take('CSA',50,'EC');snap('Spring C2 #50',change('USA',-1,'CSS Sumter'))
 take('USA',44,'EC',True);place('USA',['Parkersburg WV','Grafton WV','Weston WV']);snap('Spring U3 #44')
 take('CSA',42,'EC',True);pc['USA']-={'Lexington KY','Louisville KY'};pc['CSA'].discard('Columbus KY');snap('Spring C3 #42',{'card_face_removal_applied':True})
 take('USA',68,'EC',True);blockade=1;snap('Spring U4 #68')
 take('CSA',12,'EC');snap('Spring C4 #12',change('USA',-3,'Cabinet Intrigue'))
 place('USA',['Kansas City MO']);place('CSA',['Columbus KY']);snap('Spring PC',{'state_conversion':[],'war_weariness':False,'war_guilt':False})
 spring_losses=[attrition('USA','Washington DC'),attrition('CSA','Manassas VA')];snap('Spring attrition/end',{'losses':spring_losses,'all_other_stacks_at_most2':True,'continue_to_Summer':True})
 check('Springend SW96-/101+',sw=={'USA':[96,'-'],'CSA':[101,'+']});check('Springend totals19/12',total('USA')==19 and total('CSA')==12)
 # Summer reinforcement and blockade, before strategic movement or arriving leaders.
 for s,n in [('Washington DC',8),('Cincinnati OH',6),('St Louis MO',4)]:add('USA',s,n)
 for s in ['Nashville TN','Fayetteville AR','Pensacola FL','Wilmington NC','Manassas VA','Charleston SC','Monroe LA','Fort Morgan AL','Atlanta GA']:add('CSA',s,1)
 for s in ['New Orleans LA','Mobile AL','Savannah GA']:add('CSA',s,1)
 bsw=change('CSA',-2,'North Atlantic blockade roll1 does not exceed level1')
 snap('Summer reinforcements',{'Union_new':18,'CSA_state_new':9,'CSA_blockade_new':3,'blockade_dice':[1,2,3,6],'blockade_SW':bsw})
 check('Summer reinforcement totals37/24',total('USA')==37 and total('CSA')==24)
 usm=[('Washington DC','Fort Monroe VA',2),('Springfield IL','Cairo IL',1),('Washington DC','Cairo IL',3),('Pittsburgh PA','Columbus OH',2),('Philadelphia PA','Cairo IL',1),('Cincinnati OH','Cairo IL',1)]
 csm=[('Wilmington NC','Manassas VA',1),('Charleston SC','Manassas VA',1),('Monroe LA','Nashville TN',1),('Pensacola FL','Columbus KY',1),('Mobile AL','Columbus KY',1),('New Orleans LA','Manassas VA',1),('Atlanta GA','Knoxville TN',1)]
 for a,b,n in usm:transfer('USA',a,b,n)
 for a,b,n in csm:transfer('CSA',a,b,n)
 check('Union strategic10<=15',sum(n for a,b,n in usm)==10);check('CSA strategic7<=7',sum(n for a,b,n in csm)==7)
 add('CSA','Manassas VA',-1);cavalry['Manassas VA']=1
 arrivals={'USA':{'Cincinnati OH':['Buell','Rosecrans'],'Cairo IL':['Halleck','Pope'],'Frederick MD':['McClellan'],'Harpers Ferry VA':['Banks'],'Washington DC':['Burnside']},'CSA':{'Manassas VA':['Stuart'],'Knoxville TN':['Smith'],'Nashville TN':['Bragg']}}
 snap('Summer strategic movement and simultaneous arrivals',{'US_moves':usm,'CSA_moves':csm,'arrivals_given_reveals':arrivals,'identity_used_to_select_destination':False,'Stuart_conversion':'1 infantry becomes1 cavalry; total unchanged'})
 hands={'USA':{11,83,84,56,71},'CSA':{88,41,60,102,82}};snap('Summer hands/initiative',{'CSA_first_requires_actual_Campaign':88})
 take('CSA',88,'EC');transfer('CSA','Fayetteville AR','Springfield MO',2);transfer('CSA','Little Rock AR','Springfield MO',1);transfer('CSA','Memphis TN','New Madrid MO',1)
 snap('Summer C1 #88',{'moves':[{'general':'Price','published_route':['Fayetteville AR','Clarksville AR','Little Rock AR','Clarksville AR','Fayetteville AR','Springfield MO'],'pickups':{'Little Rock AR':1},'end_SP':3},{'general':'Polk','published_endpoints':['Memphis TN','New Madrid MO'],'end_SP':1}],'activation_components_disjoint':True})
 take('USA',11,'EC');place('USA',['Ironton MO','Lexington MO','St Joseph MO']);snap('Summer U1 #11',{'removal_profile':'actual depicted/module face; discard'})
 take('CSA',41,'EC');add('CSA','Nashville TN',2);snap('Summer C2 #41')
 take('USA',83,'EC')
 add('USA','St Louis MO',-4);add('USA','Kansas City MO',-1)
 for s,n in [('Jefferson City MO',2),('Rolla MO',2),('Ironton MO',1)]:add('USA',s,n)
 add('USA','Columbus OH',-3);add('USA','Wheeling WV',1);add('USA','Lewisburg WV',2)
 transfer('USA','Fort Monroe VA','Fort Pulaski GA',2);add('USA','Fort Pulaski GA',-1)
 snap('Summer U2 #83',{'activation1':'Fremont takes4, picksup KC1, drops JeffCity2/Rolla2/Ironton1, returns to StLouis and its2stationarySP','activation2':'Division3fromColumbusOH dropsWheeling1 andendsLewisburg2','activation3':'Naval2fromFortMonroe assaultsFortPulaski','campaign_components_disjoint':True,'naval_activations':1,'battle':{'a_SP':2,'d_SP':0,'fort':True,'naval':True,'a_die':1,'d_die':2,'a_final_DRM':4,'d_final_DRM':2,'printed_losses':[1,1],'actual_losses':[1,0],'winner':'USA','occupant':'USA','PC_still_CSA_until_phase':True}})
 take('CSA',60,'OC');armies['CSA']['Tennessee']={'space':'Nashville TN','commander':'A S Johnston','subordinates':['Bragg']};snap('Summer C3 #60',{'Army_creation_OPS':2,'creation_SW':0,'strength':5})
 take('USA',84,'EC');transfer('USA','Washington DC','Manassas VA',6)
 take('CSA',102,'interrupt EC');transfer('CSA','Winchester VA','Manassas VA',1)
 add('USA','Manassas VA',-2);add('CSA','Manassas VA',-2);transfer('USA','Manassas VA','Frederick MD',4)
 armies['USA']['Potomac']={'space':'Frederick MD','commander':'McDowell','subordinates':['McClellan']}
 transfer('USA','Harpers Ferry VA','Winchester VA',2)
 add('USA','Cincinnati OH',-6)
 for s in ['Falmouth KY','Lexington KY','Somerset KY','Frankfort KY','Louisville KY','Lebanon KY']:add('USA',s,1)
 snap('Summer U3 #84 with #102 interrupt',{'activation1':{'route':['Washington DC','Frederick MD','Manassas VA'],'interception_route':['Winchester VA','Strasburg VA','Manassas VA'],'intercepted_by':'J Johnston with1SP','battle':{'a_SP':6,'d_SP':7,'a_die':5,'d_die':3,'a_final_DRM':1,'d_final_DRM':4,'printed_losses':[2,2],'actual_losses':[2,2],'winner':'CSA','leader_casualty_check':False},'retreat':'Army4returnsFrederick andabsorbsMcClellan+1SP; now5'},'activation2':'Banks2fromHarpersFerry toWinchester','activation3':'Buell6plusRosecrans: Cincinnati/Falmouth/Lexington/Somerset/Lexington/Frankfort/Louisville/Lebanon; oneinfantry at eachof6KYsites','response_spends_real_CSA_card':102,'CSA_next_normal_round_preserved':True,'campaign_components_disjoint':True})
 check('CSA onecard after interrupt',hands['CSA']=={82})
 take('CSA',82,'OC');armies['CSA']['Northern Virginia']={'space':'Manassas VA','commander':'J Johnston','subordinates':['Beauregard','Stuart']};snap('Summer C4 #82',{'last_card':True,'FI_qualified':False,'Army_creation_SW':0,'deck_reshuffle_required_after_turn':True})
 take('USA',56,'OC');armies['USA']['Potomac']={'space':'Frederick MD','commander':'McClellan'};snap('Summer U4 #56',{'relieved':'McDowell','returns':'Fall1861','SW':change('USA',-6,'full McDowell relief; medium defeat gives no large-battle discount')})
 take('USA',71,'EC');blockade=2;snap('Summer U5 #71',{'chosen_option':'blockade+1','amphibious_change':0,'CSA_hand_already_empty':True})
 check('All Summer hands empty',all(not v for v in hands.values()))
 check('BeforePC SW90-/96-',sw=={'USA':[90,'-'],'CSA':[96,'-']})
 place('CSA',['Springfield MO'])
 placed=['Jefferson City MO','Rolla MO','Wheeling WV','Lewisburg WV','Falmouth KY','Lexington KY','Frankfort KY','Louisville KY','Somerset KY','Lebanon KY','Winchester VA','Fort Pulaski GA'];place('USA',placed)
 fort_effects=[change('USA',1,'FortPulaski capture onPC placement'),change('CSA',-1,'FortPulaski capture onPC placement')]
 snap('Summer PC step1',{'new_Union_PCs':placed,'new_CSA_PCs':['Springfield MO'],'fort_SW_effects':fort_effects,'capital_replacement':None})
 check('MO reaches7 before automatic fill',len({x for x in pc['USA'] if x.endswith(' MO')})==7)
 check('WV reaches5 before automatic fill',len({x for x in pc['USA'] if x.endswith(' WV')})==5)
 check('KY remains6 below7',len({x for x in pc['USA'] if x.endswith(' KY')})==6)
 state_effects=[change('USA',5,'WestVirginia firstUnioncontrol'),change('USA',10,'Missouri firstUnioncontrol')]
 place('USA',['Franklin WV','Charleston WV','Greenville MO'])
 snap('Summer PC step2',{'state_conversions':['WV','MO'],'state_SW':state_effects,'automatic_PCs':['Franklin WV','Charleston WV','Greenville MO'],'enemy_occupied_exclusions':['Springfield MO','New Madrid MO'],'Kentucky_not_converted':True})
 snap('Summer PC step3',{'fall':False,'war_weariness':0,'war_guilt':0,'emancipation':False})
 check('SummerSW108+/95-',sw=={'USA':[108,'+'],'CSA':[95,'-']});check('Summer preattrition SP34/24',total('USA')==34 and total('CSA')==24)
 uloss=[attrition('USA',s) for s in ['Frederick MD','Cairo IL']]
 closs=[attrition('CSA',s) for s in ['Nashville TN','Manassas VA','Springfield MO','Columbus KY']]
 snap('Summer attrition/end',{'Union_losses':uloss,'CSA_losses':closs,'all_other_stacks_at_most2':True,'forage_losses':0,'scenario_complete':False,'automatic_victory':False,'advance_to':'Fall1861','reshuffle':True})
 check('FinalSP31/20',total('USA')==31 and total('CSA')==20)
 check('Cavalry preserved andcountedonce',cavalry=={'Manassas VA':1})
 check('No duplicate Strategy play',len(spent)==len({r['card'] for r in spent}))
 expected_removed={29,43,44,68,91,42}
 check('Actualcardface removalprofile',removed==expected_removed)
 eligible=[n for n in range(1,131) if n not in removed]
 check('FI returns todeck becauseusedOC',82 in eligible)
 check('Eligible reshuffle124',len(eligible)==124)
 return {'scope':'Complete two-turn official-example accounting reconstruction, not bot-generated choices, full engine, autonomous board legality audit, or campaign strength test',
  'source':{'rulebook':'GMT2024','pages':[5,6,7,8,11],'rulebook_sha256':recorded_rules_digest()},
  'profile':{'card11_removed':False,'card11_profile':'Actual face and official example agree: no removal instruction; card is discarded','optional_rules':False,'random_seed':None,'dice':'Published explicitdice fixture, not generatedrandomness'},
  'checks':checks,'check_count':len(checks),'passed':sum(r['passed'] for r in checks),'ledger':ledger,'spent_cards':spent,'eligible_reshuffle_ids':eligible,'final_board':ledger[-1]}

if __name__=='__main__':
 result=run()
 out=ROOT/'evidence/pass02/turn_trace.json'
 out.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'output':str(out),'checks':result['check_count'],'passed':result['passed'],'final_USA_SP':result['final_board']['USA_total_SP'],'final_CSA_SP':result['final_board']['CSA_total_SP'],'final_SW':result['final_board']['SW'],'eligible_reshuffle':len(result['eligible_reshuffle_ids'])},indent=2))
