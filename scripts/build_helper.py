#!/usr/bin/env python3
"""Build the offline Dispatch drawer from original policy data, deterministically."""
from pathlib import Path
import hashlib
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from player_text import TIMING,ROUTINE_NAMES

ROOT=Path(__file__).resolve().parents[1]
SOURCES=['src/helper.template.html','data/dispatch_decks.json','data/event_policy.json','scripts/build_helper.py','scripts/player_text.py']

def selector_numbers(data):
    """Stable printed routine numbers, shared by both player-facing builds."""
    return {name:index+1 for index,name in enumerate(data['selector_definitions'])}

def player_text(text,numbers):
    pattern=re.compile(r'\b('+'|'.join(re.escape(k) for k in sorted(numbers,key=len,reverse=True))+r')\b')
    return pattern.sub(lambda m:'target routine '+str(numbers[m.group(1)]),text)

def build(output=None):
    dispatches=json.loads((ROOT/SOURCES[1]).read_text())
    events=json.loads((ROOT/SOURCES[2]).read_text())
    digest=hashlib.sha256(b''.join((ROOT/name).read_bytes() for name in SOURCES)).hexdigest()
    numbers=selector_numbers(events)
    rows=[{key:player_text(value,numbers) if key in {
        'guidance','fallback','cleanup_override','source_caution'} else value
        for key,value in card.items()}|{'timing_text':TIMING[card['window']]} for card in events['cards']]
    payload={'version':dispatches['version'],'dispatches':dispatches['cards'],
             'events':rows,'selectors':{name:player_text(value,numbers)
                 for name,value in events['selector_definitions'].items()},
             'selector_numbers':numbers,'selector_names':ROUTINE_NAMES,'source_sha256':digest}
    serialized=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(ROOT/SOURCES[0]).read_text().replace('__POLICY_DATA__',serialized)
    path=Path(output) if output else ROOT/'output/For_the_People_Dispatch_Helper.html'
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(html)
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'source_sha256':digest,'dispatch_count':len(dispatches['cards']),'event_count':len(events['cards'])}

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output')
    args=parser.parse_args();print(json.dumps(build(args.output),indent=2))
