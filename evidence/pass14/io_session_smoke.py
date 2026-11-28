"""One terminal handshake/recovery smoke. No actual game or card is played."""
from pathlib import Path
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.operator_campaign_choices import LiveCampaignChoices

directory=ROOT/'tmp/campaign_io_smoke_a'
if directory.exists():raise ValueError('Use the preserved evidence; this first-handshake smoke must not masquerade as another fresh run')
view={'own_hand':[15],'opponent_card_count':2,'scope':'Declared IO fixture, not a real game position'}
ledger={'slots_used':1,'used_components':['fixture-component']}
live=LiveCampaignChoices(directory)
decision=live(view,ledger);live.assert_exhausted()
assert decision=={'stop':True,'reason':'Explicit IO fixture stop; no game played'}
#A process restart must reproduce the committed choice without another prompt.
restored=LiveCampaignChoices(directory)
assert restored(view,ledger)==decision;restored.assert_exhausted()
receipt={'passed':True,'scope':'Real PTY stdin pause, public-file selection and recorded-prefix restart; no game/physical/browser test',
         'fresh_operator_handshakes':1,'same_choice_restart_replays':1,'complete_games':0,
         'source_sha256':hashlib.sha256((ROOT/'scripts/operator_campaign_choices.py').read_bytes()).hexdigest()}
(ROOT/'evidence/pass14/campaign_io_smoke.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt),flush=True)
