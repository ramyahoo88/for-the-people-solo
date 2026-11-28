"""Independent source fixtures for bounded supply and endphase adapters.

Every position is constructed and none is a played game. Actual WorldState
resource totals are conserved except explicitly stated terminal SW fixtures.
"""
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.phases import resolve_political_pc, resolve_attrition, resolve_weariness, register_phase_components
from src.simulation.turns import TurnDriver


def transfer(s, side, origin, target, n):
    s.spaces[origin].infantry[side] -= n
    s.spaces[target].infantry[side] += n


def cavalry_from_infantry(s, general, side, origin, target):
    s.spaces[origin].infantry[side] -= 1
    s.spaces[target].cavalry.append(general)
    s.spaces[target].generals.append(general)
    s.generals[general].update(status='map', space=target, revealed=True)
    s.cavalry[general] = {'general': general, 'side': side, 'space': target, 'sp': 1}


def one_port_graph(name, state, *, river_class=None):
    props = {'port': True, 'coastal_fort': False, 'resource_value': 0,
             'union_state_capital': False, 'north_edge_rail_exit': False}
    if river_class is not None:
        props['river_port_codes'] = river_class
    return MapGraph([{'name': name, 'state': state}], [{'region': 'independent-partial-fixture',
        'nodes': [{'name': name, 'state': state, 'reviewed': True, 'properties': props}], 'edges': []}])


def coastal_resource_fixture():
    s = new_1861_state(61); s.phase = 'political_pc'
    transfer(s, 'CSA', 'Nashville', 'Richmond', 1)
    s.spaces['Nashville'].generals.remove('A. Johnston')
    s.spaces['Richmond'].generals.append('A. Johnston')
    s.generals['A. Johnston']['space'] = 'Richmond'
    transfer(s, 'USA', 'Cincinnati', 'Nashville', 1)
    transfer(s, 'USA', 'Fort Monroe', 'Fort Fisher', 1)
    s.validate()
    return s


def isolated_csa_monroe():
    #6.83 permits fourCSA SP here; Williamsburg/Norfolk hostile cuts all
    #ordinaryCSA exits. This is the retained material8.3/9.2 source question.
    s = new_1861_state(62); s.phase = 'attrition'
    transfer(s, 'USA', 'Fort Monroe', 'Washington, DC', 1)
    s.spaces['Fort Monroe'].generals.remove('Butler')
    s.spaces['Washington, DC'].generals.append('Butler')
    s.generals['Butler']['space'] = 'Washington, DC'
    s.armies['Army of the Potomac']['subordinates'].append('Butler')
    for origin in ['Richmond', 'Mobile', 'Fort Sumter', 'Manassas']:
        transfer(s, 'CSA', origin, 'Fort Monroe', 1)
    s.spaces['Fort Monroe'].pc = 'CSA'
    s.spaces['Williamsburg'].pc = 'USA'; s.spaces['Norfolk'].pc = 'USA'
    s.validate()
    return s


class IndependentSupplyPhaseContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = MapGraph.load()

    def test_actual_supply_witness_and_private_identity_independence(self):
        s = new_1861_state(51); r = SupplyResolver(s, self.graph)
        for side, name in [('USA', 'Washington, DC'), ('USA', 'Cincinnati'), ('USA', 'Fort Monroe'),
                           ('CSA', 'Richmond'), ('CSA', 'Manassas')]:
            result = r.loc(side, name)
            self.assertEqual(result.status, 'supplied', result.to_dict())
            self.assertEqual((result.path[0], result.path[-1]), (name, result.source))
        other = s.clone(); other.deck.draw_pile.reverse()
        other.logs.append({'private_note': 'not supply information'})
        self.assertEqual(r.loc('CSA', 'Manassas').to_dict(), SupplyResolver(other, self.graph).loc('CSA', 'Manassas').to_dict())
        proof = r.loc('CSA', 'Richmond').evidence['source_evidence']
        path = proof.get('paired_source_path') or proof.get('required_resource_path')
        self.assertGreaterEqual(len(path), 2)
        self.assertNotEqual(path[0], path[-1])

    def test_missing_port_classification_cannot_create_free_sea_source(self):
        s = new_1861_state(52)
        g = one_port_graph('Cincinnati', 'Ohio')
        result = SupplyResolver(s, g, lambda _name: False).loc('USA', 'Cincinnati')
        self.assertEqual(result.status, 'unknown', result.to_dict())

    def test_missing_guard_edge_does_not_make_mobile_unguarded(self):
        s = new_1861_state(53)
        transfer(s, 'CSA', 'Mobile', 'Memphis', 1)
        transfer(s, 'USA', 'Cincinnati', 'Mobile', 1)
        s.spaces['Mobile'].pc = 'USA'; s.validate()
        self.assertEqual(s.control_of('Fort Morgan'), 'CSA')
        result = SupplyResolver(s, one_port_graph('Mobile', 'Alabama', river_class=[]),
                                lambda _name: False).loc('USA', 'Mobile')
        self.assertEqual(result.status, 'unknown', result.to_dict())

    def test_controlled_dual_river_coastal_new_orleans_has_actual_sea_source(self):
        s = new_1861_state(54)
        transfer(s, 'USA', 'Cincinnati', 'New Orleans', 1)
        s.spaces['New Orleans'].pc = 'USA'; s.spaces['Forts St. Philip/Jackson'].pc = 'USA'
        s.spaces['New Orleans'].resource_destroyed = True
        s.destroyed_resources.append('New Orleans'); s.validate()
        result = SupplyResolver(s, self.graph).loc('USA', 'New Orleans')
        self.assertEqual((result.status, result.source), ('supplied', 'New Orleans'), result.to_dict())

    def test_cavalry_removal_opens_dependent_infantry_conversion(self):
        s = new_1861_state(55); s.phase = 'political_pc'
        transfer(s, 'USA', 'Pittsburgh', 'Lexington, KY', 1)
        cavalry_from_infantry(s, 'Pleasonton', 'USA', 'Pittsburgh', 'Falmouth')
        #Lexington's actual three land neighbors areFalmouth,Frankfort,Somerset.
        #The latter two are hostile; clearingFalmouth opens the only landLOC.
        for name in ['Falmouth', 'Lexington, KY', 'Frankfort', 'Somerset']:
            s.spaces[name].pc = 'CSA'
        s.validate()
        self.assertEqual(SupplyResolver(s, self.graph).loc('USA', 'Lexington, KY').status, 'unknown')
        receipt = resolve_political_pc(s, lambda work, side, name: SupplyResolver(work, self.graph).loc(side, name))
        self.assertIsNone(s.spaces['Falmouth'].pc)  #Cavalry removes, neverplaces.
        self.assertEqual(s.control_of('Lexington, KY'), 'USA')
        self.assertEqual(receipt.details['cavalry_pc_removals'], [{'space': 'Falmouth', 'side': 'USA'}])
        self.assertEqual((s.total_infantry('USA'), len(s.cavalry)), (18, 1))

    def test_actual_infantry_chain_reaches_fixed_point(self):
        s = new_1861_state(56); s.phase = 'political_pc'
        transfer(s, 'USA', 'Pittsburgh', 'Falmouth', 1)
        transfer(s, 'USA', 'Pittsburgh', 'Lexington, KY', 1)
        transfer(s, 'USA', 'Columbus, OH', 'Frankfort', 1)
        for name in ['Falmouth', 'Lexington, KY', 'Frankfort', 'Louisville', 'Somerset']:
            s.spaces[name].pc = 'CSA'
        s.validate()
        receipt = resolve_political_pc(s, lambda work, side, name: SupplyResolver(work, self.graph).loc(side, name))
        self.assertEqual([x['space'] for x in receipt.details['conversions']], ['Falmouth', 'Lexington, KY', 'Frankfort'])
        self.assertTrue(all(s.control_of(n) == 'USA' for n in ['Falmouth', 'Lexington, KY', 'Frankfort']))
        self.assertEqual(s.sw['USA']['value'], 100)

    def test_real_nashville_and_fisher_sw_apply_once(self):
        s = coastal_resource_fixture()
        self.assertEqual(s.spaces['Nashville'].resource_value, 5)
        receipt = resolve_political_pc(s, lambda work, side, name: SupplyResolver(work, self.graph).loc(side, name))
        self.assertEqual(s.sw, {'USA': {'value': 108, 'direction': '+'}, 'CSA': {'value': 91, 'direction': '-'}})
        self.assertEqual(receipt.details['resources_destroyed'], [{'space': 'Nashville', 'value': 5}])
        self.assertTrue(s.spaces['Nashville'].resource_destroyed)
        self.assertEqual(s.control_of('Fort Fisher'), 'USA')
        old = json.loads(json.dumps(s.sw))
        resolve_political_pc(s, lambda *_: None)
        self.assertEqual(s.sw, old)
        self.assertEqual(s.destroyed_resources.count('Nashville'), 1)

    def test_unknown_pc_dependency_rolls_back_certain_fort_sw(self):
        s = coastal_resource_fixture(); before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            resolve_political_pc(s, lambda _work, _side, name: True if name == 'Fort Fisher' else None)
        self.assertEqual(s.canonical_hash(), before)
        self.assertEqual(s.control_of('Fort Fisher'), 'CSA')

    def test_declared_resource_cannot_be_overridden_to_zero(self):
        s = coastal_resource_fixture(); before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            resolve_political_pc(s, lambda *_: True, resource_values=lambda *_: 0)
        self.assertEqual(s.canonical_hash(), before)

    def test_official_isolated_washington_seven_loses_two_then_one(self):
        s = new_1861_state(57); s.phase = 'attrition'
        transfer(s, 'USA', 'Frederick', 'Washington, DC', 1)
        transfer(s, 'USA', 'Pittsburgh', 'Washington, DC', 1)
        for name in ['Baltimore', 'Annapolis', 'Frederick']:
            s.spaces[name].pc = 'CSA'
        s.spaces['Acquia Creek'].fort = 'CSA'  #Exactmoduleidentifier; officialtextspellsAquia.
        s.available_forts['CSA'] -= 1
        s.validate()
        #6.63B explicit isolatedWashington witness, not absence-of-path guess.
        receipt = resolve_attrition(s, lambda _work, _side, name: False if name == 'Washington, DC' else True)
        row = next(x for x in receipt.details['losses'] if x['space'] == 'Washington, DC')
        self.assertEqual((row['initial_sp'], row['normal_loss'], row['after_normal'], row['forage_loss'], row['final_sp']), (7, 2, 5, 1, 4))
        self.assertEqual((s.total_infantry('USA'), s.total_infantry('CSA')), (16, 12))

    def test_three_sp_unknown_loc_is_immaterial_not_false_supply(self):
        s = new_1861_state(58); s.phase = 'attrition'
        transfer(s, 'USA', 'Washington, DC', 'Pittsburgh', 2)
        def loc(_work, _side, name):
            if name == 'Washington, DC':
                raise AssertionError('3->2 cannot owe forage regardless of LOC')
            return True
        receipt = resolve_attrition(s, loc)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'], 2)
        self.assertFalse(any(x['space'] == 'Washington, DC' for x in receipt.details['supply_checks']))

    def test_material_unknown_attrition_rolls_back_previous_losses(self):
        s = new_1861_state(59); s.phase = 'attrition'
        transfer(s, 'USA', 'Pittsburgh', 'Cincinnati', 2)
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            resolve_attrition(s, lambda _work, _side, name: None if name == 'Washington, DC' else True)
        self.assertEqual(s.canonical_hash(), before)

    def test_material_confederate_monroe_forage_ruling_is_explicit(self):
        s = isolated_csa_monroe(); before = s.canonical_hash()
        loc = lambda _work, _side, name: False if name == 'Fort Monroe' else True
        with self.assertRaises(RulesBlocked):
            resolve_attrition(s, loc)
        self.assertEqual(s.canonical_hash(), before)
        for exempt, expected in [(True, 3), (False, 2)]:
            clone = s.clone()
            resolve_attrition(clone, loc, coastal_forage_exempt=exempt)
            self.assertEqual(clone.spaces['Fort Monroe'].infantry['CSA'], expected)

    def test_cavalry_loss_consequence_blocks_instead_of_assuming_a_choice(self):
        s = new_1861_state(60); s.phase = 'attrition'
        transfer(s, 'USA', 'Pittsburgh', 'Cincinnati', 1)
        cavalry_from_infantry(s, 'Pleasonton', 'USA', 'Pittsburgh', 'Cincinnati')
        s.validate(); before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as exc:
            resolve_attrition(s, lambda *_: True)
        self.assertEqual(exc.exception.subsystem, 'attrition_casualties')
        self.assertEqual(s.canonical_hash(), before)

    def test_pc_checkpoint_stops_before_later_steps(self):
        s = new_1861_state(63, 'campaign'); s.phase = 'political_pc'
        transfer(s, 'USA', 'Fort Monroe', 'Fort Fisher', 1)
        s.sw['CSA'] = {'value': 1, 'direction': '-'}
        d = TurnDriver(s)
        register_phase_components(d, lambda work, side, name: SupplyResolver(work, self.graph).loc(side, name))
        d.advance_phase()
        self.assertTrue(s.game_over); self.assertEqual(s.phase, 'game_over')
        self.assertEqual((s.result['winner'], s.result['checkpoint']), ('USA', 'political_pc'))
        with self.assertRaises(ValueError):
            d.advance_phase()

    def test_unregistered_step_two_cannot_be_skipped(self):
        s = new_1861_state(64); s.phase = 'political_pc'
        d = TurnDriver(s); register_phase_components(d, lambda *_: None)
        d.advance_phase(); self.assertEqual(s.phase, 'political_state')
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            d.advance_phase()
        self.assertEqual(s.canonical_hash(), before)

    def test_fall_guilt_and_weariness_use_real_direction_and_checkpoint(self):
        s = new_1861_state(65, 'campaign'); s.phase = 'political_weariness'; s.turn = 3; s.emancipation = True
        s.sw['CSA'] = {'value': 5, 'direction': '-'}
        d = TurnDriver(s); register_phase_components(d, lambda *_: None)
        d.advance_phase()
        self.assertEqual(s.sw, {'USA': {'value': 95, 'direction': '-'}, 'CSA': {'value': 0, 'direction': '-'}})
        self.assertTrue(s.game_over); self.assertEqual(s.result['checkpoint'], 'political_weariness')


if __name__ == '__main__':
    stream = StringIO()
    paths = ['src/simulation/state.py', 'src/simulation/turns.py', 'src/simulation/graph.py',
             'src/simulation/supply.py', 'src/simulation/phases.py', 'evidence/simulation/supply_phase_review_assertions.py']
    before = {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IndependentSupplyPhaseContracts))
    after = {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
    receipt = {'scope': 'Independent supply/endphase source fixtures and atomic integration; no played game or fullphaseengine',
               'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
               'source_stable_during_run': before == after, 'source_sha256': after,
               'results': stream.getvalue(), 'completed_games': 0, 'full_campaigns': 0, 'physical_trials': 0}
    (ROOT / 'evidence/simulation/supply_phase_review_results.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(stream.getvalue())
    sys.exit(0 if result.wasSuccessful() and before == after else 1)
