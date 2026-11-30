"""Positive, witnessed LOC queries for GMT2024 sections8.1/8.2/8.11/8.12.

A sourced road/rail path can prove supply before the entire game engine exists.
Failure to find such a path cannot prove OOS in an incomplete graph. Naval
pressure is never guessed: actual river-route and control facts are injected.
Coastal OOS immunity (8.3) is deliberately NOT a source of LOC.
"""
from __future__ import annotations
from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Any

from .graph import GraphNotReady, MapGraph
from .state import WorldState

SIDES={'USA','CSA'}
BR_PORTS={
    'Norfolk','Morehead City','Wilmington, NC','Charleston, SC','Savannah',
    'Fernandina','Jacksonville, FL','Columbus, GA','Pensacola','St. Marks',
    'Mobile','New Orleans','Sabine City',
}


# Explicit2024 6.62.4 source relations. Absence of a coastal edge from a partial
# graph must never turn a guarded port into an unguarded one.
COASTAL_GUARDS={
    'Mobile':'Fort Morgan','New Orleans':'Forts St. Philip/Jackson',
    'Pensacola':'Fort Pickens','Columbus, GA':'Fort Gadson','Savannah':'Fort Pulaski',
    'Charleston, SC':'Fort Sumter','Wilmington, NC':'Fort Fisher','Norfolk':'Fort Monroe',
}
# Reviewed sea-facing identities. This is positive source evidence, not a
# fallback that calls every port with missing river metadata coastal.
SEA_PORTS=BR_PORTS | {
    'Annapolis','Atlantic City','Baltimore','Cedar Key','Dover, DE','New Bern',
    'Philadelphia','St. Augustine','Urbanna','Wilmington, DE',
}


@dataclass(frozen=True)
class SupplyCompleteness:
    """External certification, never inferred from a244-node inventory."""
    land_complete: bool=False
    river_complete: bool=False
    naval_complete: bool=False
    sources_complete: bool=False

    def __post_init__(self):
        if any(type(v) is not bool for v in asdict(self).values()):
            raise ValueError('Completeness flags must be explicit booleans')

    @property
    def complete(self):
        return all(asdict(self).values())


# The transcribed map: all 244 spaces and 432 links reviewed, with every
# resource, port and coastal-fort property known (graph.py). Rules services
# treat it as the complete route/source model, so a search that finds no LOC
# is a proof of no LOC (8.1), not an unknown. Per-link unknowns (an unknown
# weapon identity or naval-control fact) still stay unknown.
TRANSCRIBED_MAP_COMPLETE=SupplyCompleteness(True,True,True,True)


@dataclass(frozen=True)
class SupplyResult:
    status: str
    path: tuple[str,...]
    source: str|None
    reason: str
    evidence: dict[str,Any]=field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


class SupplyResolver:
    """Read actual live WorldState; no cached PC/control or hand identities.

    Optional naval_oracle may expose naval_control(space)->bool|None (True means
    Union naval control), and river_loc_allowed(side,a,b,edge)->bool|None. The
    latter certifies the whole depicted river route's omitted naval topology.
    A callable alone is treated as naval_control. Unknown is never False.
    """
    def __init__(self,state:WorldState,graph:MapGraph,naval_oracle=None,*,
                 completeness:SupplyCompleteness|None=None,event117_active:bool|None=None):
        self.state=state;self.graph=graph;self.naval_oracle=naval_oracle
        self.completeness=completeness or SupplyCompleteness()
        if not isinstance(self.completeness,SupplyCompleteness):
            raise TypeError('completeness must be SupplyCompleteness')
        if event117_active is not None and type(event117_active) is not bool:
            raise TypeError('event117_active must be True/False/None')
        self.event117_active=event117_active

    def _props(self,name):
        node=self.graph.nodes.get(name)
        return node.get('properties',{}) if node and node.get('reviewed') else {}

    def _enemy(self,side):
        return 'CSA' if side=='USA' else 'USA'

    def _enemy_sp(self,side,name):
        enemy=self._enemy(side);space=self.state.spaces[name]
        return space.infantry.get(enemy,0)+sum(
            self.state.cavalry[c].get('sp',1) for c in space.cavalry
            if c in self.state.cavalry and self.state.cavalry[c].get('side')==enemy)

    def _enemy_fort(self,side,name):
        s=self.state.spaces[name];enemy=self._enemy(side)
        return s.fort==enemy or (s.coastal_fort and s.control==enemy)

    def _naval_control(self,name):
        oracle=self.naval_oracle
        method=getattr(oracle,'naval_control',None)
        if method is None and callable(oracle):method=oracle
        if method is None:return None
        result=method(name)
        if result is not None and type(result) is not bool:
            raise TypeError('naval_control must return True/False/None')
        return result

    def _river_permission(self,side,a,b,edge):
        method=getattr(self.naval_oracle,'river_loc_allowed',None)
        if method is None:return None
        result=method(side,a,b,edge)
        if result is not None and type(result) is not bool:
            raise TypeError('river_loc_allowed must return True/False/None')
        return result

    def _crossed_bar_control(self,name,edge):
        method=getattr(self.naval_oracle,'crossed_bar_control',None)
        if method is not None:
            result=method(name,edge)
            if result is not None and type(result) is not bool:
                raise TypeError('crossed_bar_control must return True/False/None')
            return result
        #Dover is on two distinct rivers; whole-port control cannot certify
        #its west-facing Tennessee bar under6.26. Old partial oracles remain
        #usable at the other ordinary junctions, never for this exception.
        if name=='Dover, TN':return None
        return self._naval_control(name)

    def _ironclad(self,name,enemy):
        """Return True/False/None; unfamiliar enemy weapon identity stays unknown."""
        unknown=False
        for kind,owner in self.state.spaces[name].naval_weapons.items():
            if owner!=enemy:continue
            key=str(kind).lower().replace('css ','').replace('_',' ')
            if 'ironclad' in key or key in {'virginia','tennessee','arkansas'}:return True
            if key not in {'hunley','torpedo','torpedoes','submarine'}:unknown=True
        return None if unknown else False

    def _land_allowed(self,side,a,b,edge):
        restriction=edge.get('restrictions',{})
        if restriction.get('LOC') is False or restriction.get('loc') is False:return False,'LOC expressly forbidden'
        allowed_side=restriction.get('side')
        if allowed_side is not None and allowed_side!=side:return False,'Wrong side for restricted LOC link'
        if restriction.get('sides') is not None and side not in restriction['sides']:return False,'Wrong side for restricted LOC link'
        if edge.get('ordinary_strategy_movement') is False and restriction.get('loc') is not True:
            return None,'Nonordinary link lacks explicit LOC permission'
        bars=edge.get('blue_bar_at_endpoints',{})
        if any(bars.get(n) is None for n in (a,b)):return None,'Endpoint blue-bar fact unknown'
        for n in (a,b):
            if bars[n] is not True:continue
            if self._enemy_fort(side,n):return False,'Enemy fort blocks the blue-bar crossing'
            if side=='CSA':
                naval=self._crossed_bar_control(n,edge)
                if naval is None:return None,'Union naval control unknown at crossed endpoint'
                if naval:return False,'Confederate LOC cannot cross Union-controlled river'
        return True,'Reviewed road/rail LOC link'

    def _destination_allowed(self,side,name,mode):
        s=self.state.spaces[name]
        if self._enemy_fort(side,name):return False,'Enemy fort on LOC path'
        enemy_present=self._enemy_sp(side,name)>0
        friendly=s.control in {None,side}
        if mode=='river' and side=='USA':
            ironclad=self._ironclad(name,'CSA')
            if ironclad is None:return None,'Enemy naval weapon identity unknown'
            if ironclad:return False,'Confederate ironclad blocks Union river LOC'
            if friendly and not enemy_present:return True,'Friendly/neutral river space'
            naval=self._naval_control(name)
            if naval is None:return None,'River exception needs actual Union naval control'
            return (True,'8.12 Union naval-control exception') if naval else (False,'Enemy river space without Union naval control')
        if enemy_present:return False,'Enemy SP on LOC path'
        if not friendly:return False,'Enemy PC/control on LOC path'
        return True,'Friendly/neutral unoccupied path space'

    def _path(self,side,origin,targets,*,excluded_spaces=frozenset()):
        """Witness a positive path. Own origin is exempt under8.1, not later spaces."""
        if origin not in self.state.spaces or origin not in self.graph.expected:
            return (),(),['LOC source/path origin missing from current graph: '+origin]
        if origin in excluded_spaces:return (),(),['LOC origin is explicitly excluded']
        queue=deque([(origin,(origin,),())]);seen={origin};unknown=[]
        while queue:
            a,path,links=queue.popleft()
            if a in targets:return path,links,unknown
            for mode in ('land','river'):
                try:
                    neighbors=self.graph.structural_neighbors(a,mode=mode,turn=self.state.turn,
                                                               ordinary_strategy_round=False)
                except GraphNotReady as exc:
                    unknown.append(str(exc));continue
                for b,edge in neighbors:
                    if b in excluded_spaces:continue
                    if b not in self.state.spaces:
                        unknown.append('Missing live state for '+b);continue
                    if b in seen:continue
                    if mode=='land':
                        ok,reason=self._land_allowed(side,a,b,edge)
                    else:
                        permission=self._river_permission(side,a,b,edge)
                        ok,reason=permission,'River route needs explicit naval/topology authorization'
                    if ok is None:unknown.append(f'{a}->{b}: {reason}');continue
                    if not ok:continue
                    ok,reason=self._destination_allowed(side,b,mode)
                    if ok is None:unknown.append(f'{a}->{b}: {reason}');continue
                    if not ok:continue
                    seen.add(b)
                    evidence={'from':a,'to':b,'source_record_id':edge['source_record_id'],
                              'mode':mode,'rule':'8.1/8.11/8.12','reason':reason}
                    queue.append((b,path+(b,),links+(evidence,)))
        return (),(),unknown

    def _coastal_guards(self):
        guards=dict(COASTAL_GUARDS)
        for edge in self.graph.edges:
            if edge['modes']!=['coastal'] or not edge.get('reviewed'):continue
            a,b=edge['a'],edge['b']
            if self._props(a).get('coastal_fort') is True:
                if b not in guards:guards[b]=a
            elif self._props(b).get('coastal_fort') is True:
                if a not in guards:guards[a]=b
        return guards

    def _has_free_sea_source(self,name,guards):
        props=self._props(name);s=self.state.spaces[name]
        if props.get('port') is not True:return False,None
        weapon=self._ironclad(name,'CSA')
        if weapon is None:return None,'Enemy naval weapon identity unknown'
        # 6.62: a Confederate ironclad denies Union naval control of its space,
        # and 6.7 eliminates it under a Union PC or Union SP, so a port holding
        # one is never a Union sea source. Torpedoes and the Hunley do not
        # affect LOC (8.12).
        if weapon:return False,None
        # Sea-facing coastal fort:6.11 ports +8.2 and explicit pp7-8 Pulaski
        # conversion.8.3 immunity is NOT used as supply proof.
        if props.get('coastal_fort') is True:
            present=s.infantry.get('USA',0)>0 or any(self.state.cavalry[c].get('side')=='USA' for c in s.cavalry if c in self.state.cavalry)
            if s.control=='USA' or present:
                return True,'Sea-facing coastal fort;6.11/6.61/8.2 and published pp7-8 occupied-Pulaski LOC witness'
            return False,None
        guard=guards.get(name)
        river_codes=props.get('river_port_codes')
        river_code=props.get('river_code')
        explicit_coastal=(name in SEA_PORTS or guard is not None or
                          props.get('port_kind') in {'coastal','river_and_coastal'})
        explicit_nonriver=(isinstance(river_codes,list) and not river_codes)
        if not explicit_coastal:
            if river_code or (isinstance(river_codes,list) and river_codes):return False,None
            if not explicit_nonriver:return None,'Sea-facing/river port classification is unknown'
        # Known dual river/coastal NewOrleans remains a sea source when its
        # actual guarding fort is Union-controlled; its M code does not erase it.
        if s.control!='USA':return False,None
        if guard is not None:
            if guard not in self.state.spaces:return None,'Guarding coastal-fort state is missing'
            if self.state.spaces[guard].control!='USA':return False,None
            guard_weapon=self._ironclad(guard,'CSA')
            if guard_weapon is None:return None,'Enemy naval weapon identity unknown at guarding fort'
            if guard_weapon:return False,None
        return True,'Union-controlled sea-facing port with its actual associated fort controlled;8.2'

    def _resource_candidates(self):
        result=set()
        for name,s in self.state.spaces.items():
            value=s.resource_value if s.resource_value is not None else self._props(name).get('resource_value')
            if value and not s.resource_destroyed and name not in self.state.destroyed_resources and s.control=='CSA' and not self._enemy_sp('CSA',name):
                result.add(name)
        return result

    def _csa_sources(self,*,excluded_spaces=frozenset()):
        resources=self._resource_candidates();guards=self._coastal_guards()
        sources={};unknown=[];open_ports={}
        #10.52: an open BR port needs a LOC to ANOTHER resource, not merely
        #another port. Two isolated ports cannot recursively certify each other.
        for name in sorted((BR_PORTS & set(self.state.spaces))-excluded_spaces):
            s=self.state.spaces[name]
            if s.control!='CSA' or self._enemy_sp('CSA',name):continue
            guard=guards.get(name)
            if guard is not None:
                if guard not in self.state.spaces:
                    unknown.append(name+': guarding coastal-fort state is missing');continue
                if self.state.spaces[guard].control!='CSA':continue
            if name=='St. Marks' and self.event117_active is not True:
                if self.event117_active is None:unknown.append('St. Marks activation117 is unknown')
                continue
            path,links,questions=self._path('CSA',name,resources-{name},excluded_spaces=excluded_spaces)
            unknown.extend(questions)
            if path:open_ports[name]={'type':'open_blockade_port','required_resource_path':list(path),'links':list(links)}
        for name in sorted(resources-excluded_spaces):
            targets=(resources | set(open_ports))-{name}
            path,links,questions=self._path('CSA',name,targets,excluded_spaces=excluded_spaces)
            unknown.extend(questions)
            if path:sources[name]={'type':'paired_confederate_resource','paired_source_path':list(path),'links':list(links)}
        sources.update(open_ports)
        return sources,unknown

    def _union_sources(self,origin=None):
        sources={};unknown=[];guards=self._coastal_guards()
        for name in self.state.spaces:
            props=self._props(name)
            if props.get('north_exit_rail') is True or props.get('north_edge_rail_exit') is True:
                # Settled ruling: the exit space is the last space of the LOC,
                # and 8.1 requires every path space but the unit's own to be
                # friendly or neutral, so an exit under Confederate control
                # supplies only a Union unit standing in it.
                if self.state.spaces[name].control in {'USA',None} or name==origin:
                    sources[name]={'type':'north_edge_union_rail','rule':'8.2'}
                continue
            sea,reason=self._has_free_sea_source(name,guards)
            if sea is True:sources[name]={'type':'coastal_sea_source','rule':'6.11/6.61/8.2','basis':reason};continue
            if sea is None:unknown.append(name+': '+str(reason))
            if props.get('port') is True:
                if self._ironclad(name,'CSA') is True:continue   # 6.62: no Union naval control there
                naval=self._naval_control(name)
                if naval is True:sources[name]={'type':'naval_controlled_port','rule':'8.2'}
                elif naval is None:unknown.append(name+': naval-control source status unknown')
        return sources,unknown

    def loc(self,side,space,*,excluded_space=None)->SupplyResult:
        if side not in SIDES:raise ValueError('side must be USA or CSA')
        if space not in self.state.spaces or space not in self.graph.expected:raise KeyError(space)
        if excluded_space is not None and excluded_space not in self.state.spaces:raise KeyError(excluded_space)
        excluded=frozenset() if excluded_space is None else frozenset({excluded_space})
        sources,questions=self._union_sources(origin=space) if side=='USA' else self._csa_sources(excluded_spaces=excluded)
        sources={n:v for n,v in sources.items() if n not in excluded}
        path,links,uncertain=self._path(side,space,set(sources),excluded_spaces=excluded);questions.extend(uncertain)
        if path:
            source=path[-1]
            return SupplyResult('supplied',path,source,'Actual positive LOC witness under8.1/8.2',
                                {'rule_sections':['8.1','8.2','8.11' if side=='CSA' else '8.12'],
                                 'source_evidence':sources[source],'links':list(links),
                                 'excluded_spaces':sorted(excluded),
                                 'coastal_OOS_immunity_used_as_LOC':False})
        # External completeness certificates cannot turn explicitly missing
        # graph/property facts into false. A positive path above needs no such
        # global proof, but a negative result does.
        if set(self.graph.expected)-set(self.graph.nodes):questions.append('Source graph has missing node records')
        for name,node in self.graph.nodes.items():
            if not node.get('reviewed'):questions.append('Unreviewed source node '+name)
            props=node.get('properties',{})
            if any(props.get(k) is None for k in ('resource_value','port','coastal_fort')):
                questions.append('Unknown source properties at '+name)
        if any(not e.get('reviewed') for e in self.graph.edges):questions.append('Unreviewed source edge records')
        questions=sorted(set(questions))
        if self.completeness.complete and not questions:
            return SupplyResult('out_of_supply',(),None,'No LOC in externally certified complete route/source model',
                                {'completeness':asdict(self.completeness),'rule_sections':['8.1','8.2']})
        return SupplyResult('unknown',(),None,'No positive LOC found; incomplete or unresolved rules cannot prove OOS',
                            {'completeness':asdict(self.completeness),'unresolved':questions,
                             'coastal_OOS_immunity_used_as_LOC':False})

    def loc_to(self,side,space,targets)->SupplyResult:
        """Witness8.1 connectivity to explicit destinations, not8.2 sources.

        Used for8.42's attrition-only Valley source and other rules which
        explicitly require a LOC between two locations. A positive result
        cannot be reused as ordinary supply or a strategic rail certificate.
        """
        if side not in SIDES:raise ValueError('side must be USA or CSA')
        if isinstance(targets,str):targets=(targets,)
        targets=frozenset(targets)
        if space not in self.state.spaces or not targets or any(n not in self.state.spaces for n in targets):
            raise ValueError('Actual origin and named destination spaces required')
        path,links,unknown=self._path(side,space,targets)
        if path:
            return SupplyResult('supplied',path,path[-1],'Positive8.1 LOC to explicit destination; not an8.2 ultimate-source test',
                                {'rule_sections':['8.1','8.11' if side=='CSA' else '8.12'],
                                 'links':list(links),'purpose':'explicit_destination_connectivity',
                                 'ordinary_ultimate_supply_certified':False})
        if self.completeness.complete and not unknown:
            return SupplyResult('out_of_supply',(),None,'No destination LOC in the complete route model',
                                {'purpose':'explicit_destination_connectivity','rule_sections':['8.1'],
                                 'ordinary_ultimate_supply_certified':False})
        return SupplyResult('unknown',(),None,'No positive destination LOC; complete negative proof remains required',
                            {'unresolved':sorted(set(unknown)),'purpose':'explicit_destination_connectivity',
                             'ordinary_ultimate_supply_certified':False})
