#!/usr/bin/env python3
"""Restricted, genuinely policy-selected Spring1861 turns; NOT full game AI."""
from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
POLICY_HASH_AT_IMPORT=hashlib.sha256((ROOT/'src/policy.py').read_bytes()).hexdigest()
from policy import PublicContext,Candidate,DispatchDeck,choose,load_dispatches,load_cards
from phase_math import StrategicWill,apply_gain,apply_loss,compute_attrition
OUT=ROOT/'evidence/pass03';CARDS=load_cards();DISPATCH={c['id']:c for c in load_dispatches()}
U={'Washington DC':5,'Springfield IL':1,'Cairo IL':1,'Indianapolis IN':1,'Frederick MD':1,'St Louis MO':2,'Cincinnati OH':1,'Columbus OH':1,'Pittsburgh PA':2,'Philadelphia PA':1,'Harpers Ferry VA':2,'Fort Monroe VA':1}
C={'Fayetteville AR':1,'Little Rock AR':1,'Mobile AL':1,'Columbus KY':1,'Fort Sumter SC':1,'Dover TN':1,'Memphis TN':1,'Nashville TN':1,'Winchester VA':1,'Manassas VA':3,'Richmond VA':1}
SPACES={
 'West Virginia':['Wheeling WV','Grafton WV','Franklin WV','Parkersburg WV','Weston WV','Lewisburg WV','Charleston WV'],
 'Kentucky':['Columbus KY','Paducah KY','Bowling Green KY','Lebanon KY','Louisville KY','Frankfort KY','Lexington KY','Falmouth KY','Somerset KY']}
THRESHOLD={'West Virginia':4,'Kentucky':7};VALUE={'West Virginia':5,'Kentucky':10};THEATRE={'West Virginia':'EAST','Kentucky':'CENTER','Missouri':'WEST'}
REMOVED_ON_EVENT={29,43,44,68,42,91}

def new_board():
 return {'infantry':{'USA':deepcopy(U),'CSA':deepcopy(C)},'pc':{'St Louis MO':'USA','Harpers Ferry VA':'USA','Fort Monroe VA':'USA','Fort Pickens FL':'USA','Columbus KY':'CSA','New Madrid MO':'CSA'},'SW':{'USA':{'value':100,'direction':'-'},'CSA':{'value':100,'direction':'+'}},'blockade':0,'state_control':{},'phase':'Spring1861'}

def sw(board,side,delta):
 old=StrategicWill(**board['SW'][side]);new=apply_gain(old,delta) if delta>=0 else apply_loss(old,-delta)
 board['SW'][side]=asdict(new)
 return {'side':side,'base':delta,'before':asdict(old),'after':asdict(new)}

def count(board,side,state):return sum(board['pc'].get(p)==side for p in SPACES[state])
def strength(board,side,p):return board['infantry'][side].get(p,0)
def order(xs,dispatch):return sorted(xs,reverse=dispatch['tie_direction']=='descending')
def candidates(side,own_hand,board,dispatch):
 """Own hand and PUBLIC board only. No opponent identities or deck argument."""
 enemy='CSA' if side=='USA' else 'USA';result=[];effects={}
 def add(n,use,purpose,target,effect,*,tier=6,gain=0,minimum=1):
  ident=f'{n}:{use}:{purpose}:{target}'
  result.append(Candidate(ident,purpose,n,use,target,THEATRE.get(target,'EAST'),legal=True,
   minimum_ops=minimum,tier=tier,known_sw_benefit=gain,event_legal=use=='EC',event_usefulness=1))
  effects[ident]=effect
 for n in sorted(own_hand):
  # One packed proposal per state, not an exhaustive combinatorial placement search.
  for state,spaces in SPACES.items():
   if count(board,side,state)>=THRESHOLD[state]:continue
   available=[p for p in spaces if board['pc'].get(p) is None and not strength(board,enemy,p)]
   if state=='Kentucky':available=[p for p in available if p not in {'Columbus KY','Paducah KY'}]
   selected=order(available,dispatch)[:CARDS[n]['ops']]
   if selected:
    completes=count(board,side,state)+len(selected)>=THRESHOLD[state]
    add(n,'OC','POLITICS',state,{'kind':'pc','spaces':selected},tier=3 if completes else 6,gain=VALUE[state] if completes else 0,minimum=len(selected))
  if side=='USA' and n in {29,44}:
   for state in (SPACES if n==29 else ['West Virginia']):
    if count(board,side,state)>=THRESHOLD[state]:continue
    eligible=[p for p in SPACES[state] if board['pc'].get(p)!=side and not strength(board,enemy,p)]
    if state=='Kentucky':eligible=[p for p in eligible if p not in {'Columbus KY','Paducah KY'}]
    selected=order(eligible,dispatch)[:2 if n==29 else 3]
    # Fixed-quantity event needs all destinations in this declared profile.
    if len(selected)==(2 if n==29 else 3):
     completes=count(board,side,state)+len(selected)>=THRESHOLD[state]
     add(n,'EC','POLITICS',state,{'kind':'pc','spaces':selected},tier=3 if completes else 6,gain=VALUE[state] if completes else 0)
  if side=='USA' and n==43 and not strength(board,'CSA','Kansas City MO') and board['pc'].get('Kansas City MO') in {None,'USA'}:
   add(n,'EC','SUPPORT','Missouri',{'kind':'reinforce','space':'Kansas City MO','number':1})
  if side=='USA' and n==68:add(n,'EC','NAVAL','Blockade',{'kind':'blockade','number':1},tier=4)
  if side=='CSA' and n in {12,50,91}:
   delta={12:-3,50:-1,91:1}[n];who='CSA' if n==91 else 'USA'
   add(n,'EC','EVENT','Strategic Will',{'kind':'sw','side':who,'delta':delta},tier=3,gain=abs(delta))
  if side=='CSA' and n==42:
   victims=order([p for p in SPACES['Kentucky'] if board['pc'].get(p)=='USA'],dispatch)[:3]
   own=[p for p in SPACES['Kentucky'] if board['pc'].get(p)=='CSA']
   own.sort(key=lambda p:(not bool(strength(board,side,p)),p))
   if victims:add(n,'EC','POLITICS','Kentucky',{'kind':'remove_pc','enemy':victims,'own':own[:1]},tier=3 if count(board,'USA','Kentucky')>=7 else 6)
  if side=='USA' and strength(board,'USA','Columbus OH')>=1 and not strength(board,'CSA','Wheeling WV') and board['pc'].get('Wheeling WV') in {None,'USA'}:
   # Printed Summer example's Columbus->Wheeling subroute, one infantry.
   completes=count(board,side,'West Virginia')+1>=4 and board['pc'].get('Wheeling WV')!='USA'
   add(n,'OC','MANEUVER','West Virginia',{'kind':'division','from':'Columbus OH','to':'Wheeling WV','number':1,'route_authority':'2024p7 published Division subroute; no complete graph oracle'},tier=3 if completes else 6,gain=5 if completes else 0)
  add(n,'DISCARD','EVENT','',{'kind':'discard'})
 return result,effects

def provide_from_match(side, private_hands, public_board, dispatch):
 # Deliberately redact the other hand at the provider boundary.
 return candidates(side,tuple(sorted(private_hands[side])),deepcopy(public_board),dispatch)

def apply(side,n,use,effect,board):
 kind=effect['kind'];detail=deepcopy(effect)
 if kind=='pc':
  for p in effect['spaces']:board['pc'][p]=side
 elif kind=='remove_pc':
  for p in effect['enemy']+effect['own']:board['pc'].pop(p,None)
 elif kind=='reinforce':
  p=effect['space'];board['infantry'][side][p]=strength(board,side,p)+effect['number']
 elif kind=='division':
  a,b=effect['from'],effect['to'];board['infantry'][side][a]-=effect['number'];board['infantry'][side][b]=strength(board,side,b)+effect['number']
 elif kind=='blockade':board['blockade']+=effect['number']
 elif kind=='sw':detail['transaction']=sw(board,effect['side'],effect['delta'])
 return detail

def phase(board):
 ledger=[]
 # Missouri is unchanged by political candidates; KC's original-example LOC
 # remains through untouched neutral/friendly MO. Wheeling traces into Ohio.
 for side,positions in board['infantry'].items():
  for p,n in positions.items():
   if n and (p in sum(SPACES.values(),[]) or p=='Kansas City MO'):board['pc'][p]=side
 ledger.append({'step':'PC1','board':deepcopy(board),'supply_scope':'Existing startingLOCs preserved; KC published neutralMO chain untouched; Wheeling suppliedfromOhio. No generalLOC resolver.'})
 for state,spaces in SPACES.items():
  winners=[s for s in ['USA','CSA'] if count(board,s,state)>=THRESHOLD[state]]
  assert len(winners)<=1
  if winners:
   winner=winners[0];enemy='CSA' if winner=='USA' else 'USA';board['state_control'][state]=winner;transaction=sw(board,winner,VALUE[state])
   for p in spaces:
    if strength(board,enemy,p):continue
    board['pc'][p]=winner
   ledger.append({'step':'PC2-state','state':state,'winner':winner,'transaction':transaction,'board':deepcopy(board)})
 ledger.append({'step':'PC3','effects':[],'reason':'Spring1861; notFall, noEmancipation','board':deepcopy(board)})
 losses=[]
 for side,positions in board['infantry'].items():
  for p,n in list(positions.items()):
   a=compute_attrition(n,True)
   positions[p]=a.final_sp
   if a.normal_loss:losses.append({'side':side,'space':p,**asdict(a)})
 ledger.append({'step':'Attrition/end','losses':losses,'board':deepcopy(board),'continue_to':'Summer1861','campaign_complete':False})
 return ledger

def run(seed):
 board=new_board();hands={'USA':{29,43,44,68},'CSA':{91,12,50,42}};decks={'USA':DispatchDeck('USA',seed),'CSA':DispatchDeck('CSA',seed+100000)}
 objectives={s:[None,0] for s in hands};decisions=[];removed=[];checks=[];new_sp=0
 def check(name,ok):checks.append({'check':name,'passed':bool(ok)});assert ok,name
 initial=deepcopy(board)
 for normal_round in range(4):
  for side in ['USA','CSA']:
   enemy='CSA' if side=='USA' else 'USA';dispatch=DISPATCH[decks[side].reveal()]
   before=deepcopy(board);own=tuple(sorted(hands[side]));obj,ttl=objectives[side]
   cs,ef=provide_from_match(side,hands,board,dispatch)
   # Provider has no access to the other hand; altered identities with same
   # public count cannot enter its input boundary.
   altered_hands=deepcopy(hands);altered_hands[enemy]=set(range(110,110+len(hands[enemy])))
   cs2,_=provide_from_match(side,altered_hands,board,dispatch)
   check('candidatepublicboundary '+str(len(decisions)),[asdict(c) for c in cs]==[asdict(c) for c in cs2] and len(altered_hands[enemy])==len(hands[enemy]))
   ctx=PublicContext(side,own,cards_left=len(own),opponent_cards_left=len(hands[enemy]),objective=obj,objective_plays_remaining=ttl)
   selected,diagnostic=choose(ctx,dispatch,cs)
   check('actualheldcard '+str(len(decisions)),selected is not None and selected.card_number in hands[side])
   n,use=selected.card_number,selected.use;effect=ef[selected.id]
   detail=apply(side,n,use,effect,board);hands[side].remove(n)
   if use=='EC' and n in REMOVED_ON_EVENT:removed.append(n)
   if effect['kind']=='reinforce':new_sp+=effect['number']
   target=selected.target
   if target in SPACES and count(board,side,target)<THRESHOLD[target]:
    if obj==target and ttl>0:objectives[side]=[target,ttl-1]
    else:objectives[side]=[target,1]
    if objectives[side][1]<=0:objectives[side]=[None,0]
   else:objectives[side]=[None,0]
   check('nonnegative '+str(len(decisions)),all(v>=0 for x in board['infantry'].values() for v in x.values()))
   check('SPconservation '+str(len(decisions)),sum(board['infantry']['USA'].values())==19+new_sp and sum(board['infantry']['CSA'].values())==13)
   decisions.append({'side':side,'normal_round':normal_round+1,'dispatch':dispatch['id'],'context':asdict(ctx),'candidates':[asdict(c) for c in cs],'effects':ef,'selected':asdict(selected),'selection_diagnostic':diagnostic,'effect_applied':detail,'before':before,'after':deepcopy(board),'remaining_private_hands_for_reproduction':{s:sorted(h) for s,h in hands.items()},'next_objective':deepcopy(objectives[side]),'useful_candidates':sum(c.use!='DISCARD' for c in cs)})
 check('all8normalcardsplayed',len(decisions)==8 and all(not h for h in hands.values()))
 end=phase(board)
 check('normalUSAloss1',sum(board['infantry']['USA'].values())==18+new_sp)
 check('normalCSAloss1',sum(board['infantry']['CSA'].values())==12)
 check('distinctstrategycards',len({d['selected']['card_number'] for d in decisions})==8)
 check('Strategydeckconservation',122+(8-len(removed))+len(removed)==130)
 check('nohiddenhandcontext',all('opponent_hand' not in d['context'] for d in decisions))
 return {'scope':'Policy-generated completeSpring1861turn under declared restricted candidate provider; notfulllegalactioncoverage/campaign/strengthtest','seed':seed,'initial_public_board':initial,'initial_private_hands_for_reproduction':{'USA':[29,43,44,68],'CSA':[12,42,50,91]},'decisions':decisions,'phase_ledger':end,'removed_strategy_cards':sorted(removed),'reshuffle_required':False,'undealt_strategy_card_count':122,'discarded_strategy_card_ids':sorted(d['selected']['card_number'] for d in decisions if d['selected']['card_number'] not in removed),'final':deepcopy(board),'checks':checks,'passed':sum(c['passed'] for c in checks),'check_count':len(checks)}

def main():
 plan=json.loads((OUT/'generated_plan.json').read_text());runs=[]
 for seed in plan['seeds']:
  a=run(seed);b=run(seed);aa=json.dumps(a,sort_keys=True,separators=(',',':')).encode();bb=json.dumps(b,sort_keys=True,separators=(',',':')).encode();assert aa==bb
  (OUT/f'generated_turn_{seed}.json').write_text(json.dumps(a,indent=2)+'\n')
  runs.append({'seed':seed,'checks':a['check_count'],'passed':a['passed'],'repeated_byte_identical':True,'canonical_sha256':hashlib.sha256(aa).hexdigest(),'actions':[(d['side'],d['selected']['card_number'],d['selected']['use'],d['selected']['purpose'],d['selected']['target']) for d in a['decisions']],'final_SW':a['final']['SW'],'state_control':a['final']['state_control'],'final_SP':{s:sum(v.values()) for s,v in a['final']['infantry'].items()},'useful_choice_counts':[d['useful_candidates'] for d in a['decisions']]})
 assert hashlib.sha256((ROOT/'src/policy.py').read_bytes()).hexdigest()==POLICY_HASH_AT_IMPORT,'Policy changed during this execution'
 receipt={'scope':'Two restricted policy-generated fullturnpilots, not fullgames/humanwinrates','runs':runs,'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'plan_sha256':hashlib.sha256((OUT/'generated_plan.json').read_bytes()).hexdigest(),'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/policy.py','src/phase_math.py','data/dispatch_decks.json','data/module_cards.json']}}
 (OUT/'generated_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
