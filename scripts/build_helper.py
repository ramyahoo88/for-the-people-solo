#!/usr/bin/env python3
"""Build the offline Dispatch drawer from original policy data, deterministically."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
SOURCES=['src/helper.template.html','data/dispatch_decks.json','data/event_policy.json']

def build(output=None):
    dispatches=json.loads((ROOT/SOURCES[1]).read_text())
    events=json.loads((ROOT/SOURCES[2]).read_text())
    digest=hashlib.sha256(b''.join((ROOT/name).read_bytes() for name in SOURCES)).hexdigest()
    payload={'version':dispatches['version'],'dispatches':dispatches['cards'],
             'events':events['cards'],'selectors':events['selector_definitions'],'source_sha256':digest}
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
