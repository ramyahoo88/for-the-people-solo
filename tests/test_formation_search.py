"""Bounded shortlist behaviour, not map or full operation legality tests."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from formation_search import Formation,shortlist

class ShortlistCases(unittest.TestCase):
    def fixture(self):
        return [Formation('Banks',6,3,0,6),Formation('Burnside',3,2,0,6),Formation('McDowell Army',5,3,7,36)]
    def test_confirmed_middle_army_miss_is_found_at_all_normal_gates(self):
        for gate in [18,24,27]:
            old=shortlist(self.fixture(),gate,fallback=False);new=shortlist(self.fixture(),gate)
            self.assertEqual(old['qualified'],[])
            self.assertEqual(new['qualified'],['McDowell Army'])
            self.assertEqual(len(new['examined']),3)
    def test_qualifying_cheapest_is_preserved_despite_high_drm_small_force(self):
        # Independently grounded named counterfixture; defender gets its compulsory+2 at1:3.
        f=[Formation('Largest',6,3,0,6),Formation('Grant Corps',4,1,3,24),Formation('Sherman Army',1,1,7,0)]
        r=shortlist(f,24);self.assertEqual(r['qualified'],['Grant Corps']);self.assertFalse(r['fallback_examined'])
    def test_no_fallback_when_largest_already_qualifies(self):
        f=self.fixture();f[0]=Formation('Banks',6,3,0,30)
        r=shortlist(f,24);self.assertEqual(r['examined'],r['initial'])
    def test_inspection_never_adds_more_than_one_reserve(self):
        f=self.fixture()+[Formation('Fourth',4,3,6,36),Formation('Fifth',2,3,5,36)]
        self.assertEqual(len(shortlist(f,24)['examined']),3)
    def test_illegal_prepared_force_is_not_rescued(self):
        f=self.fixture();f[2]=Formation('McDowell Army',5,3,7,36,False)
        self.assertEqual(shortlist(f,24)['qualified'],[])
    def test_zero_one_two_candidates(self):
        self.assertEqual(shortlist([],24)['examined'],[])
        for n in [1,2]:self.assertEqual(len(shortlist(self.fixture()[:n],24)['examined']),n)
    def test_emergency_gate_cannot_silently_use_ordinary_search(self):
        with self.assertRaises(ValueError):shortlist(self.fixture(),0)
    def test_extra_plan_does_not_remove_any_initial_qualified_plan(self):
        for first in range(0,37,6):
            for second in range(0,37,6):
                f=[Formation('A',6,3,0,first),Formation('B',3,2,0,second),Formation('C',5,3,7,36)]
                for gate in [18,24,27]:
                    old=shortlist(f,gate,fallback=False);new=shortlist(f,gate)
                    self.assertTrue(set(old['qualified'])<=set(new['qualified']))
                    if old['qualified']:self.assertEqual(old,new)

if __name__=='__main__':unittest.main(verbosity=2)
