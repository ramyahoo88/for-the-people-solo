"""Source-derived map traps; structural queries grant no legal permission."""
import unittest
from src.simulation.graph import MapGraph, GraphNotReady


class MapContracts(unittest.TestCase):
    def make_graph(self, edges):
        names = {x for e in edges for x in (e['a'], e['b'])}
        nodes = [{'name': n, 'state': 'test'} for n in names]
        part = {'region': 'test', 'nodes': [dict(n, reviewed=True, properties={}) for n in nodes], 'edges': edges}
        return MapGraph(nodes, [part])

    def test_dated_rail_does_not_erase_earlier_road(self):
        #2024 5.93 Greensboro–Danville: ordinary road before rail completion.
        e = {'a': 'Greensboro', 'b': 'Danville', 'modes': ['road', 'rail'],
             'available_from_turn': 1, 'mode_available_from_turn': {'road': 1, 'rail': 10}, 'reviewed': True}
        g = self.make_graph([e])
        self.assertEqual(len(g.structural_neighbors('Greensboro', mode='road', turn=9)), 1)
        self.assertEqual(g.structural_neighbors('Greensboro', mode='rail', turn=9), [])
        self.assertEqual(len(g.structural_neighbors('Greensboro', mode='rail', turn=10)), 1)

    def test_two_cairo_paducah_routes_keep_different_blue_bar_ends(self):
        edges = [dict(a='Cairo', b='Paducah', modes=['road'], available_from_turn=1,
                      reviewed=True, blue_bar_at_endpoints={'Cairo': a, 'Paducah': not a}) for a in (True, False)]
        g = self.make_graph(edges)
        got = g.structural_neighbors('Cairo', mode='land', turn=1)
        self.assertEqual(len(got), 2)
        self.assertEqual({(e['blue_bar_at_endpoints']['Cairo'], e['blue_bar_at_endpoints']['Paducah']) for _, e in got},
                         {(True, False), (False, True)})

    def test_coastal_association_never_becomes_land_path(self):
        g = self.make_graph([dict(a='Fort Fisher', b='Wilmington', modes=['coastal'],
                                 available_from_turn=1, reviewed=True)])
        self.assertEqual(g.structural_paths('Fort Fisher', 'Wilmington', mode='land'), [])
        self.assertEqual(len(g.structural_paths('Fort Fisher', 'Wilmington', mode='coastal')), 1)

    def test_bo_special_link_not_an_ordinary_strategy_route(self):
        g = self.make_graph([dict(a='Grafton', b='Harpers Ferry', modes=['rail'], available_from_turn=1,
                                 reviewed=True, ordinary_strategy_movement=False)])
        self.assertEqual(g.structural_neighbors('Grafton', mode='rail', turn=1), [])
        self.assertEqual(len(g.structural_neighbors('Grafton', mode='rail', turn=1,
                                              ordinary_strategy_round=False)), 1)

    def test_unknown_date_blocks_instead_of_inventing_permanent_connection(self):
        g = self.make_graph([dict(a='A', b='B', modes=['rail'], available_from_turn=None, reviewed=True)])
        with self.assertRaises(GraphNotReady):
            g.structural_neighbors('A', mode='rail', turn=1)

    def test_structural_path_is_explicitly_not_legal_certification(self):
        g = self.make_graph([dict(a='A', b='B', modes=['road'], available_from_turn=1, reviewed=True)])
        self.assertFalse(g.structural_paths('A', 'B')[0].legal_movement_certified)
        with self.assertRaises(GraphNotReady):
            g.require_legal_route('A', 'B')


if __name__ == '__main__':
    unittest.main()
