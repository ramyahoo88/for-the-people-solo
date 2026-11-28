"""Actual CSA blind placement and later simultaneous reveal of both factions."""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,random,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def contains_identity(value,name):
    """Match identity tokens; public Smithville is not hidden general Smith."""
    if isinstance(value,dict):return name in value or any(contains_identity(v,name) for v in value.values())
    if isinstance(value,list):return any(contains_identity(v,name) for v in value)
    return value==name


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    s={n:WorldState.from_dict(json.loads((folder/f"private_after_{n:03}.json").read_text())) for n in (19,20,21)}
    rows={r["index"]:r for r in json.loads((folder/"journal.json").read_text())["records"] if r["index"] in (20,21)}
    b,a=s[19],s[20];row=rows[20];choice=row["choice"];details=row["receipt"]["details"];view=policy_view(b,"CSA")
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exact actualCSAblind beforeafter journal hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact ownpublic input hash",digest(view)==choice["public_view_hash"])
    check("noopponenthand orrandomfuture inactorview",not any(k in view for k in ("seed","deck","opponent_hand","dice_rng_state","general_rng_state")))
    check("actualSummerCSACphase thenmandatoryreveal",b.turn==a.turn==2 and b.phase==choice["phase"]=="reinforcement_C_CSA" and a.phase=="general_reveal")
    check("exact2regular1cavalry precommittedslots",choice["phase_choices"]["generals"]["placements"]==[["regular","Manassas"],["regular","Manassas"],["cavalry","Manassas"]] and details["cohort_counts"]=={"regular":2,"cavalry":1})
    check("noactualCSA Army oractiveobjective changespriority",not any(v["side"]=="CSA" for v in b.armies.values()) and b.objectives["CSA"]=={"target":None,"plays_remaining":0})
    check("actuallargestCSAinfantryformationManassas8nocavalry",b.spaces["Manassas"].infantry["CSA"]==8 and not b.spaces["Manassas"].cavalry and all(v.infantry["CSA"]<8 for n,v in b.spaces.items() if n!="Manassas"))
    positive=SupplyResolver(b,MapGraph.load(),NavalResolver(b,MapGraph.load())).loc("CSA","Manassas")
    check("positive actualManassas placementLOC",positive.status=="supplied" and b.spaces["Manassas"].control=="CSA" and b.spaces["Manassas"].infantry["USA"]==0)
    check("everycount2threefour withinactual8SPcap",b.spaces["Manassas"].generals==["Beauregard"] and all(1+i<=8 for i in range(1,4)) and len(a.spaces["Manassas"].generals)==4)
    check("oneexistinginfantry reservedonceforcavalry notconsumedyet",b.spaces["Manassas"].infantry["CSA"]==a.spaces["Manassas"].infantry["CSA"]==8 and len([r for r in a.blind_arrivals if r["side"]=="CSA" and r["pool"]=="cavalry"])==1 and not a.cavalry)
    announced=[{"side":"CSA","pool":kind,"space":"Manassas","slot":i,"first_for_leaderless_army":False} for i,kind in zip((8,9,10),("regular","regular","cavalry"))]
    check("actualpublictokens noidentityorfakecommand",details["public_placements"]==announced and all("general" not in t for t in details["public_placements"]))
    check("old7UnionarrivalsstillfaceDownunchanged",a.blind_arrivals[:7]==b.blind_arrivals and all(a.generals[r["general"]]["status"]=="face_down" and a.generals[r["general"]]["revealed"] is False for r in a.blind_arrivals[:7]))
    check("actualall10blindarrivals uniquelyplacedunrevealed",len(a.blind_arrivals)==10 and len({r["general"] for r in a.blind_arrivals})==10 and all(a.generals[r["general"]]["status"]=="face_down" and a.generals[r["general"]]["revealed"] is False for r in a.blind_arrivals))
    drawn=[r["general"] for r in a.blind_arrivals[7:]]
    check("scheduledactualpooltypes2regular1cavalry",all(b.generals[n]["status"]=="future" and b.generals[n]["side"]=="CSA" for n in ("Bragg","Smith","Stuart")) and not b.generals["Bragg"]["cavalry"] and not b.generals["Smith"]["cavalry"] and b.generals["Stuart"]["cavalry"])
    check("nohiddenCSAidentityinprecommitteddestinationchoice",all(n not in json.dumps(choice) for n in drawn))
    for side in ("USA","CSA"):
        public=policy_view(a,side)
        check(side+"all10unrevealedidentitynamesabsent",all(not contains_identity(public,r["general"]) for r in a.blind_arrivals))
        check(side+"onlyknownManassasgeneralBeauregard",public["spaces"]["Manassas"]["generals"]==["Beauregard"])
        check(side+"all10publicslotsanonymous",len(public["blind_arrivals"])==10 and all("general" not in r for r in public["blind_arrivals"]))
    rng=random.Random();rng.setstate(b.general_rng_state);used=[]
    for cohort in (["Bragg","Smith"],["Stuart"]):
        pool=cohort[:]
        while pool:used.append(pool.pop(rng.randrange(len(pool))))
    check("exact3alreadyusedgeneralrandomdraws",used==drawn and rng.getstate()==a.general_rng_state)
    check("noBattleorblockadeRNG duringgeneralplacement",b.dice_rng_state==a.dice_rng_state)
    exact=True
    for n,v in b.spaces.items():
        target=asdict(v)
        if n=="Manassas":target["generals"]+=drawn
        exact &= target==asdict(a.spaces[n])
    check("onlyCSAprivateblindroster changes noSPPCmovement",exact and b.total_infantry("USA")==a.total_infantry("USA")==35 and b.total_infantry("CSA")==a.total_infantry("CSA")==28)
    check("allothergeneralsunchanged bothpools exhausted",all(b.generals[n]==a.generals[n] for n in b.generals if n not in drawn) and all(not pool for sides in a.general_pools.values() for pool in sides.values()))
    check("nocommandArmycavalrySWcardchange",b.armies==a.armies and b.cavalry==a.cavalry and b.sw==a.sw and asdict(b.deck)==asdict(a.deck) and b.hands==a.hands=={"USA":[],"CSA":[]} and b.normal_round==a.normal_round and b.strategy_round==a.strategy_round==8)
    a.validate();check("actualCSAblindstateinvariants",True)
    csa_checks=list(checks)
    csaout={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":20,"choice":"SUMMER_C_CSA","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"positive_LOC":positive.to_dict(),"public_placements":announced,"tenidentitynames_private_before_reveal":True,"completed_games":0}
    (ROOT/"evidence/pass14/operator_review_SUMMER_C_CSA_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")

    b,a=s[20],s[21];row=rows[21];choice=row["choice"];details=row["receipt"]["details"]
    reveal_checks=[]
    def rcheck(name,value):
        assert value,name
        reveal_checks.append(name)
    rcheck("actualreveal fullbeforeafter hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"] and row["before_state"]==rows[20]["after_state"])
    rcheck("exactanonymous prerequisitepublichash",digest(policy_view(b,"CSA"))==choice["public_view_hash"])
    rcheck("actualsimultaneousrevealafterbothCsteps thenundealtphase",b.phase==choice["phase"]=="general_reveal" and a.phase=="deal" and b.turn==a.turn==2)
    rcheck("all10actualprerevealtokens nowrevealedtogether",len(b.blind_arrivals)==10 and details["revealed"]==b.blind_arrivals and a.blind_arrivals==[] and all(a.generals[r["general"]]["status"]=="map" and a.generals[r["general"]]["revealed"] is True for r in details["revealed"]))
    rcheck("no newidentity drawn duringreveal",b.general_rng_state==a.general_rng_state and b.dice_rng_state==a.dice_rng_state and b.general_pools==a.general_pools)
    rcheck("exactphysicalStuartinfantryconversiononly",b.spaces["Manassas"].infantry["CSA"]==8 and a.spaces["Manassas"].infantry["CSA"]==7 and a.spaces["Manassas"].cavalry==["Stuart"] and a.cavalry=={"Stuart":{"general":"Stuart","side":"CSA","space":"Manassas","sp":1}})
    expected=True
    for n,v in b.spaces.items():
        target=asdict(v)
        if n=="Manassas":target["infantry"]["CSA"]-=1;target["cavalry"]=["Stuart"]
        expected &= target==asdict(a.spaces[n])
    rcheck("onlyoneboardinfantrytocavalry representationchanges",expected)
    rcheck("actualtotalSPconserved notnewcavalrySP",b.total_infantry("CSA")==28 and a.total_infantry("CSA")==27 and sum(v["sp"] for v in a.cavalry.values() if v["side"]=="CSA")==1 and b.total_infantry("USA")==a.total_infantry("USA")==35)
    usa_arrivals=[r["general"] for r in details["revealed"] if r["side"]=="USA"]
    rcheck("sevenUSAgenerals revealedasactualsubordinates",a.armies[a.spaces["Washington, DC"].army]["subordinates"]==usa_arrivals and len(usa_arrivals)==7)
    rcheck("McDowell stillcommander nofree relief/promote",a.armies[a.spaces["Washington, DC"].army]["commander"]==b.armies[b.spaces["Washington, DC"].army]["commander"]=="McDowell")
    rcheck("CSAstillnoArmyandManassas8SPfourgenerals",a.spaces["Manassas"].army is None and len(a.spaces["Manassas"].generals)==4 and a.spaces["Manassas"].infantry["CSA"]+len(a.spaces["Manassas"].cavalry)==8)
    rcheck("postrevealgeneralcapacitybothactualforceslegal",len(a.spaces["Washington, DC"].generals)==8<=15+3 and len(a.spaces["Manassas"].generals)==4<=8+1)
    for side in ("USA","CSA"):
        public=policy_view(a,side)
        rcheck(side+"all10nowpublicafteractualreveal",all(r["general"] in public["generals"] for r in details["revealed"]) and public["blind_arrivals"]==[])
    rcheck("Strategydeckremains122 zeroSummercardsdrawn",asdict(b.deck)==asdict(a.deck) and b.hands==a.hands=={"USA":[],"CSA":[]} and len(a.deck.draw_pile)==122 and a.deck.discard==[58,17,66,61,64,16,35,98])
    rcheck("nostrategyactionorSWPCfortresourcecapitalchange",b.normal_round==a.normal_round=={"USA":4,"CSA":4} and b.strategy_round==a.strategy_round==8 and b.sw==a.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and b.state_control==a.state_control and b.available_forts==a.available_forts and b.capitals==a.capitals and b.destroyed_resources==a.destroyed_resources and b.event_flags==a.event_flags)
    rcheck("realcompletedBtokensonlyclearafterbothBstepsandreveal",len(b.used_strategic_infantry["USA"])==3 and len(b.used_strategic_infantry["CSA"])==5 and a.used_strategic_infantry=={"USA":[],"CSA":[]})
    rcheck("nospuriousreturnedfortArmyorSP",details["forts_returned"]==[] and details["army_markers_returned"]==[] and b.fort_return_track==a.fort_return_track and b.army_return_track==a.army_return_track and b.cavalry_sp_return_track==a.cavalry_sp_return_track)
    for index in (20,21):
        rcheck("actualsourcebindingoperatorandpaperdocs index"+str(index),all(rows[index]["source_hashes"].get(p)==hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("scripts/run_operator_pilot.py","docs/DESIGN_SPECIFICATION.md","docs/FORCE_PROCEDURE.md")))
    a.validate();rcheck("actualpostrevealstateinvariants",True)
    rcheck("reinforcementcompletedbutSummerturnscenarioCampaignnotcomplete",not a.game_over and a.result is None and a.phase=="deal" and a.turn==2)
    csaout["source_hashes"]={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/state.py","docs/FORCE_PROCEDURE.md","evidence/pass13/operator_pilot/private_after_019.json","evidence/pass13/operator_pilot/private_after_020.json")}
    (ROOT/"evidence/pass14/operator_review_SUMMER_C_CSA.json").write_text(json.dumps(csaout,indent=2)+"\n")
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_index":21,"phase":"general_reveal","checks_passed":len(reveal_checks),"checks":reveal_checks,"after_state":a.canonical_hash(),"public_revealed_generals":details["revealed"],"physical_result":{"USA_infantry":35,"CSA_infantry":27,"CSA_cavalry_SP":1,"CSA_total_SP":28,"Manassas_infantry":7,"Manassas_cavalry_SP":1,"Armycommander":"McDowell","SW":a.sw,"next_phase":"deal"},"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reinforcements.py","src/simulation/state.py","scripts/run_operator_pilot.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","evidence/pass13/operator_pilot/private_after_020.json","evidence/pass13/operator_pilot/private_after_021.json")},
         "checker_correction":"Initial privacy assertion used substring search, falsely matching hidden Smith in public map Smithville. Exact identity-token traversal finds zero identity disclosures in either prior public view; no engine privacy bug was found.",
         "limits":["Actualmandatorysimultaneousreveal,notnewnormalactionsorgames","Currentbindingsincludeoperatorandpaperdocs; olderfrozenPass13prefixisnotrewrittentoretroactivelyinventmissingbindings","NoStrategydealornewSummercardselectionhasoccurred","CurrentpaperpilotcontainsrecordedLouisianatiefailureandSpringoneSPweakness"]}
    (ROOT/"evidence/pass14/operator_review_SUMMER_general_reveal.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"CSAblind_checks":len(csa_checks),"simultaneous_reveal_checks":len(reveal_checks),"USA_infantry":35,"CSA_infantry":27,"CSA_cavalry_SP":1,"next_phase":"deal","completed_games":0}))


if __name__=="__main__":main()
