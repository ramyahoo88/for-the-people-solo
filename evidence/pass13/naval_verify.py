"""Reproduce the current naval author suite and bind its actual source files."""
from pathlib import Path
from hashlib import sha256
from io import StringIO
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
modules=['tests.simulation.test_naval','tests.simulation.test_naval_actions','tests.simulation.test_naval_retreat']
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(m) for m in modules)
stream=StringIO()
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
paths=['src/simulation/naval.py','src/simulation/naval_actions.py','src/simulation/naval_retreat.py',
       'data/simulation/naval_network.json','tests/simulation/test_naval.py',
       'tests/simulation/test_naval_actions.py','tests/simulation/test_naval_retreat.py',
       'src/simulation/battle.py','src/simulation/military.py','src/simulation/responses.py',
       'src/simulation/state.py','src/simulation/supply.py']
receipt={'scope':'Current naval author components; not games or strength evidence',
         'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
         'skips':len(result.skipped),'passed':result.wasSuccessful(),'completed_games':0,
         'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
         'sources':'Actual2014map;2024rules27/28/29rendered;57/58/59faces;officialQA8/2004and3/2017freshlyopened'}
folder=ROOT/'evidence/pass13'
(folder/'naval_receipt_postfix.json').write_text(json.dumps(receipt,indent=2)+'\n')
(folder/'naval_postfix_output.txt').write_text(stream.getvalue())
print(stream.getvalue())
print(json.dumps(receipt,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
