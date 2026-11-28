"""Public-input operator Campaign choices, recorded after each actual move.

This is research orchestration, not an autonomous planner or shipped helper.
Earlier committed choices replay unchanged after an interrupted development
attempt; a different public result blocks rather than silently changes them.
"""
from copy import deepcopy
import json
from pathlib import Path

from src.simulation.services import public_hash
from src.simulation.state import RulesBlocked


def checked_decision(row,view,ledger):
    if row.get('public_view_hash')!=public_hash(view) or row.get('ledger_hash')!=public_hash(ledger):
        raise RulesBlocked('Campaign choice belongs to a different public position or component ledger',subsystem='campaign_operator_input')
    if not isinstance(row.get('decision'),dict):
        raise RulesBlocked('Campaign needs an explicit actual activation choice',subsystem='campaign_operator_input')
    return deepcopy(row['decision'])


class RecordedCampaignChoices:
    def __init__(self,records):
        self.records=deepcopy(records);self.cursor=0

    def __call__(self,view,ledger):
        if self.cursor>=len(self.records):
            raise RulesBlocked('Recorded Campaign has no next activation decision',subsystem='campaign_operator_input')
        decision=checked_decision(self.records[self.cursor],view,ledger)
        self.cursor+=1
        return decision

    def assert_exhausted(self):
        if self.cursor!=len(self.records):
            raise RulesBlocked('Campaign replay left unused recorded decisions',subsystem='campaign_operator_input')


class LiveCampaignChoices(RecordedCampaignChoices):
    def __init__(self,directory):
        self.directory=Path(directory).resolve();self.directory.mkdir(parents=True,exist_ok=True)
        self.record_file=self.directory/'decisions.json'
        records=json.loads(self.record_file.read_text()) if self.record_file.exists() else []
        super().__init__(records)

    def __call__(self,view,ledger):
        if self.cursor<len(self.records):return super().__call__(view,ledger)
        request=self.directory/f'public_request_{self.cursor+1:02}.json'
        request.write_text(json.dumps({'public_view_hash':public_hash(view),'ledger_hash':public_hash(ledger),
            'view':view,'ledger':ledger,'scope':'Only own hand/public current board and actual used components; no future outcomes'},indent=2)+'\n')
        print(json.dumps({'awaiting_campaign_decision':True,'request_file':str(request)}),flush=True)
        line=input()
        supplied=json.loads(line);choice_path=Path(supplied['choice_file']).resolve()
        if not choice_path.is_relative_to(self.directory):
            raise ValueError('Live Campaign decision file must stay in its declared episode directory')
        row=json.loads(choice_path.read_text());decision=checked_decision(row,view,ledger)
        self.records.append(deepcopy(row));self.cursor+=1
        self.record_file.write_text(json.dumps(self.records,indent=2)+'\n')
        return decision
