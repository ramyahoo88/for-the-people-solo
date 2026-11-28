import unittest
from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.reorganization import GeneralTransfer,prepare_reorganization,play_reorganization,play_prepared_reorganization
from src.simulation.turns import TurnDriver


class ReorganizationTests(unittest.TestCase):
    def setUp(self):
        self.s=new_1861_state(1);self.g=MapGraph.load()
        self.s.deck.draw_pile.remove(58);self.s.hands['USA'].append(58)
        self.s.phase='strategy';self.s.current_side='USA'

    def place(self,name,space):
        old=self.s.generals[name]['space']
        if old:self.s.spaces[old].generals.remove(name)
        self.s.generals[name].update(status='map',space=space,revealed=True)
        self.s.spaces[space].generals.append(name)

    def transfer(self,name,route,mode='rail'):
        ids=[]
        for a,b in zip(route,route[1:]):
            e=next(e for e in self.g.edges if {e['a'],e['b']}=={a,b} and mode in e['modes'])
            ids.append(e['source_record_id'])
        return GeneralTransfer(name,tuple(route),tuple(ids),mode)

    def test_one_oc_moves_strategy_three_general_eleven_friendly_rail_spaces(self):
        self.place('Fremont','Alton');self.s.spaces['Alton'].infantry['USA']=1
        route=('Alton','Jacksonville, IL','Springfield, IL','Bloomington, IL','Decatur, IL','Pana',
               'Salem/Vandalia','Terre Haute','Greencastle','Bloomington, IN','Vernon','Cincinnati')
        t=self.transfer('Fremont',route)
        before=self.s.total_infantry('USA')
        r=play_reorganization(TurnDriver(self.s),self.g,'USA',58,(t,))
        self.assertEqual(self.s.generals['Fremont']['space'],'Cincinnati')
        self.assertEqual(self.s.total_infantry('USA'),before)
        self.assertEqual(self.s.normal_round['USA'],1);self.assertEqual(self.s.deck.discard,[58])
        self.assertEqual(len(r.details['transfers'][0]['edge_ids']),11)

    def test_multiple_generals_move_on_one_real_card(self):
        self.place('Banks','Philadelphia')
        t1=self.transfer('Banks',('Philadelphia','Trenton'))
        self.s.spaces['Trenton'].infantry['USA']=1
        t2=GeneralTransfer('Butler',('Fort Monroe','Philadelphia'),(),'naval')
        play_reorganization(TurnDriver(self.s),self.g,'USA',58,(t1,t2))
        self.assertEqual(self.s.generals['Banks']['space'],'Trenton')
        self.assertEqual(self.s.generals['Butler']['space'],'Philadelphia')
        self.assertEqual(self.s.normal_round['USA'],1)

    def test_no_general_can_be_moved_twice(self):
        t=GeneralTransfer('Butler',('Fort Monroe','Philadelphia'),(),'naval')
        before=self.s.canonical_hash()
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,t))
        self.assertEqual(before,self.s.canonical_hash())

    def test_army_commander_cannot_reorganize(self):
        t=self.transfer('McDowell',('Washington, DC','Frederick'),'road')
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,))

    def test_highest_subordinate_is_protected(self):
        self.place('McClellan','Washington, DC')
        self.s.armies['Army of the Potomac']['subordinates']=['McClellan']
        t=self.transfer('McClellan',('Washington, DC','Frederick'),'road')
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,))

    def test_lower_subordinate_can_reorganize_with_actual_source_support(self):
        self.place('McClellan','Washington, DC');self.place('Grant','Washington, DC')
        self.s.armies['Army of the Potomac']['subordinates']=['McClellan','Grant']
        t=self.transfer('Grant',('Washington, DC','Frederick'),'road')
        play_reorganization(TurnDriver(self.s),self.g,'USA',58,(t,))
        self.assertEqual(self.s.generals['Grant']['space'],'Frederick')
        self.assertEqual(self.s.armies['Army of the Potomac']['subordinates'],['McClellan'])

    def test_unfortified_empty_destination_is_illegal(self):
        self.place('Banks','Philadelphia')
        t=self.transfer('Banks',('Philadelphia','Trenton'))
        before=self.s.canonical_hash()
        with self.assertRaises(ValueError):play_reorganization(TurnDriver(self.s),self.g,'USA',58,(t,))
        self.assertEqual(before,self.s.canonical_hash())

    def test_enemy_control_blocks_independent_general_even_if_friendly_sp_present(self):
        self.place('Banks','Philadelphia');self.s.spaces['Trenton'].infantry['USA']=1;self.s.spaces['Trenton'].pc='CSA'
        t=self.transfer('Banks',('Philadelphia','Trenton'))
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,))

    def test_cavalry_general_cannot_reorganize(self):
        self.place('Stuart','Manassas');self.s.spaces['Manassas'].infantry['CSA']-=1
        self.s.cavalry['Stuart']={'side':'CSA','space':'Manassas','general':'Stuart','sp':1};self.s.spaces['Manassas'].cavalry=['Stuart']
        self.s.deck.draw_pile.remove(64);self.s.hands['CSA']=[64];self.s.current_side='CSA'
        t=self.transfer('Stuart',('Manassas','Culpepper'))
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'CSA',64,(t,))

    def test_normal_default_army_entry_pays_political_penalty(self):
        self.s.spaces['Washington, DC'].generals.remove('McDowell');self.s.generals['McDowell'].update(status='removed',space=None)
        self.s.armies['Army of the Potomac']['commander']=None
        self.place('Burnside','Philadelphia')
        path=self.g.structural_paths('Philadelphia','Washington, DC',mode='rail',turn=1,limit=1)[0]
        t=GeneralTransfer('Burnside',path.spaces,path.edge_ids,'rail')
        play_reorganization(TurnDriver(self.s),self.g,'USA',58,(t,))
        self.assertEqual(self.s.armies['Army of the Potomac']['commander'],'Burnside')
        self.assertEqual(self.s.sw['USA']['value'],98)

    def test_one_general_cannot_mix_land_and_naval(self):
        t=GeneralTransfer('Butler',('Fort Monroe','Philadelphia'),('invented:road',),'naval')
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,))

    def test_stale_prepared_reorganization_rolls_back(self):
        t=GeneralTransfer('Butler',('Fort Monroe','Philadelphia'),(),'naval')
        p=prepare_reorganization(self.s,self.g,'USA',58,(t,))
        self.s.sw['USA']['value']-=1;before=self.s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_reorganization(TurnDriver(self.s),self.g,p)
        self.assertEqual(before,self.s.canonical_hash())

    def test_actual_road_connection_uses_road_mode_only(self):
        t=self.transfer('Butler',('Fort Monroe','Williamsburg'),'road')
        #Williamsburg is enemy-controlled even if a constructed friendly SP is there.
        self.s.spaces['Williamsburg'].infantry['USA']=1
        with self.assertRaises(ValueError):prepare_reorganization(self.s,self.g,'USA',58,(t,))


if __name__=='__main__':unittest.main()
