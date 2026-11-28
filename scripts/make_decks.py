#!/usr/bin/env python3
"""Build the original Dispatch decks. No commercial card text or artwork."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
# Each row is an ordered list of decision purposes, never extra game actions.
TEMPLATES={
 'USA':[
  ('The Border Matters',['POLITICS','MANEUVER','SUPPORT','ATTACK','EVENT'],'Secure the next state-control threshold.','steady'),
  ('River Gates',['NAVAL','SUPPORT','MANEUVER','POLITICS','ATTACK'],'Open a legal river or coastal approach that improves supply or denies reinforcement.','steady'),
  ('Converging Columns',['CAMPAIGN','MANEUVER','ATTACK','SUPPORT','POLITICS'],'Make distinct forces advance the same strategic purpose.','press'),
  ('Keep the Army Moving',['MANEUVER','ATTACK','SUPPORT','POLITICS','EVENT'],'Approach an important objective without abandoning the capital or supply.','steady'),
  ('Men and Materiel',['EVENT','SUPPORT','COMMAND','POLITICS','MANEUVER'],'Improve the force that can achieve the current objective.','cautious'),
  ('The Long War',['EVENT','POLITICS','NAVAL','SUPPORT','ATTACK'],'Prefer permanent pressure over a raid that cannot hold its gains.','steady'),
  ('A Decisive Opening',['ATTACK','CAMPAIGN','MANEUVER','POLITICS','SUPPORT'],'Exploit an exposed objective using the actual battle prospects.','press'),
  ('Protect the Republic',['SECURE','COMMAND','FORT','SUPPORT','MANEUVER'],'Remove a public threat to the capital, an Army or a vital supply connection.','cautious'),
 ],
 'CSA':[
  ('Interior Lines',['COMMAND','SUPPORT','MANEUVER','ATTACK','POLITICS'],'Create a useful field command, then concentrate against an exposed force.','steady'),
  ('A Costly Advance',['SECURE','FORT','ATTACK','SUPPORT','POLITICS'],'Make the Union pay for a meaningful objective; do not defend an expendable space to destruction.','cautious'),
  ('The Northern Road',['RAID','MANEUVER','ATTACK','POLITICS','SUPPORT'],'Threaten Union will with a legal and sustainable operation.','press'),
  ('Keep the Confederacy Connected',['SECURE','SUPPORT','FORT','MANEUVER','EVENT'],'Protect a supply junction, an unspent resource or a still-useful port.','cautious'),
  ('Strike a Separated Column',['ATTACK','CAMPAIGN','SUPPORT','MANEUVER','POLITICS'],'Counterattack a separated Union force at acceptable actual prospects.','press'),
  ('Political Endurance',['EVENT','POLITICS','SECURE','SUPPORT','MANEUVER'],'Preserve Strategic Will and complete control before the political phase.','steady'),
  ('Campaign in Earnest',['CAMPAIGN','ATTACK','MANEUVER','SUPPORT','POLITICS'],'Use distinct forces; reassess after every activation and interruption.','press'),
  ('No Empty Gestures',['COMMAND','POLITICS','SUPPORT','RAID','MANEUVER'],'Improve a useful command or turn a card into a measurable political improvement.','steady'),
 ]}
THEATRES=[['EAST','CENTER','WEST'],['CENTER','WEST','EAST'],['WEST','EAST','CENTER']]
cards=[]
for side,rows in TEMPLATES.items():
 for rotation,theatres in enumerate(THEATRES):
  for index,(name,purposes,goal,risk) in enumerate(rows):
   n=rotation*len(rows)+index+1
   cards.append({'id':f'{side}-{n:02d}','side':side,'title':name,
    'purposes':purposes,'theatres':theatres,
    'goal':goal,'risk':risk,
    'normal_attack_wins_required':27 if risk=='cautious' else 18 if risk=='press' else 24,
    'tie_direction':'ascending' if rotation!=1 else 'descending',
    'reminder':'Mandatory play, immediate victory and emergency defense come first. Spend one real Strategy card. Recheck legality after changes.'})
(ROOT/'data/dispatch_decks.json').write_text(json.dumps({'version':'0.1.0','cards_per_side':24,'cards':cards},indent=2)+'\n')
print(f'Wrote {len(cards)} original Dispatch cards')

if __name__=='__main__':
 pass
