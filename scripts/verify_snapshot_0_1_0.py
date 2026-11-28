#!/usr/bin/env python3
"""Verify components and recorded operator completion, without unattended games."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run(args,logname):
    r=subprocess.run(args,cwd=ROOT,text=True,capture_output=True)
    output=r.stdout+r.stderr
    (ROOT/'evidence'/logname).write_text(output)
    if r.returncode:raise RuntimeError(f'{args} failed; see evidence/{logname}')
    return output

def main():
    receipt={'scope':'Component/artifact checks and recorded operator-scenario completion; no unattended games or full Campaign simulations',
        'complete_games':0,'completed_operator_scenarios':0,'automated_games':0,
        'full_campaigns':0,'new_games_from_replay':0,'human_tabletop_playtests':0,'checks':[]}
    unit=run([sys.executable,'-m','unittest','discover','-s','tests','-v'],'unit_test_output.txt')
    count=int(re.search(r'Ran (\d+) tests?',unit).group(1))
    receipt['checks'].append({'name':'unit_cases','passed':count,'failed':0})
    independent=run([sys.executable,'research/design_policy_assertions.py'],'independent_policy_output.txt')
    receipt['checks'].append({'name':'independent_policy_assertions','passed':int(re.search(r'Ran (\d+) tests?',independent).group(1)),'failed':0})
    retention=run([sys.executable,'research/retention_assertions.py'],'retention_policy_output.txt')
    receipt['checks'].append({'name':'independent_retention_assertions','passed':int(re.search(r'Ran (\d+) tests?',retention).group(1)),'failed':0})
    phase=run([sys.executable,'research/pass02_phase_assertions.py'],'independent_phase_output.txt')
    receipt['checks'].append({'name':'independent_phase_arithmetic_assertions','passed':int(re.search(r'Ran (\d+) tests?',phase).group(1)),'failed':0,'limit':'Arithmetic only; supply, exemptions andlegal transactionorder external'})
    run([sys.executable,'scripts/pass02_trace_check.py'],'official_turn_trace_output.txt')
    trace=json.loads((ROOT/'evidence/pass02/turn_trace.json').read_text())
    assert trace['passed']==trace['check_count']
    receipt['checks'].append({'name':'official_example_two_turn_accounting','passed':trace['passed'],'turns_reconstructed':2,'limit':'Published moves/dice replay; notbot-generated strategy, maplegalityoracle orcompletegame'})
    run([sys.executable,'scripts/pass03_generated_turns.py'],'generated_turn_output.txt')
    generated=json.loads((ROOT/'evidence/pass03/generated_receipt.json').read_text())
    for path,digest in generated['source_hashes'].items():assert sha(ROOT/path)==digest,path
    receipt['checks'].append({'name':'restricted_policy_generated_turns','turns':len(generated['runs']),'checks':[r['passed'] for r in generated['runs']],'limit':'Restricted source-grounded candidate provider; not full legal search or campaign strength'})
    pilot=run([sys.executable,'research/pass03_pilot_assertions.py'],'independent_pilot_output.txt')
    receipt['checks'].append({'name':'independent_pilot_ledger_review','passed_methods':int(re.search(r'Ran (\d+) tests?',pilot).group(1)),'limit':'Bounded ledger/provider audit on two retained development seeds'})
    run([sys.executable,'scripts/pass03_shortlist_adoption.py'],'shortlist_adoption_output.txt')
    reactions=json.loads((ROOT/'evidence/pass03/reaction_comparison.json').read_text())
    assert reactions['after_source_sha256']==sha(ROOT/'src/policy.py') and reactions['all_after_contracts_pass']
    receipt['checks'].append({'name':'retained_reaction_payment_comparison','cases':len(reactions['cases']),'limit':'Declared same-effect payments and external material-threat eligibility, not fullgame'})
    run([sys.executable,'scripts/pass04_order_probe.py'],'pass04/sw_grouping_output.txt')
    grouping=json.loads((ROOT/'evidence/pass04/sw_grouping_probe.json').read_text())
    assert grouping['all_match']
    phase_order=json.loads(run([sys.executable,'research/pass04_phases_assertions.py'],'pass04/independent_ordering_output.txt'))
    receipt['checks'].append({'name':'ordinary_sw_grouping_comparison','cases':grouping['multisets_with_start_direction_and_tail'],'permutation_evaluations':grouping['permutation_evaluations'],'independent_numeric_witnesses':phase_order['asserted_cases'],'limit':'Same-step interchangeable ordinary effects with fixed tail; no phase legality or victory engine'})
    with tempfile.TemporaryDirectory() as helper_temp:
        fresh=Path(helper_temp)/'helper.html'
        run([sys.executable,'scripts/build_helper.py','--output',str(fresh)],'pass04/fresh_helper_output.txt')
        assert fresh.read_bytes()==(ROOT/'output/For_the_People_Dispatch_Helper.html').read_bytes()
    receipt['checks'].append({'name':'helper_fresh_source_rebuild','byte_identical':True})
    node=os.environ.get('CODEX_PRIMARY_RUNTIME_NODE','node')
    clock=json.loads(run([node,'evidence/helper_clock_harness.cjs'],'pass05/helper_clock_results.json'))
    review_clock=json.loads(run([node,'research/pass05_helper_review.cjs',str(ROOT/'output/For_the_People_Dispatch_Helper.html')],'pass05/helper_review_results.json'))
    for result in (clock,review_clock):
        assert result['passed']==result['total'] and result['artifact_sha256']==sha(ROOT/'output/For_the_People_Dispatch_Helper.html')
    receipt['checks'].append({'name':'objective_clock_actual_javascript','passed':clock['passed'],'independent_transition_checks':review_clock['passed'],'limit':'Minimal DOM, not real browser or physical usability'})
    run([sys.executable,'scripts/pass05_tactical_probe.py'],'pass05/tactical_probe_output.txt')
    tactical=json.loads((ROOT/'evidence/pass05/tactical_results.json').read_text())
    assert tactical['all_contracts_pass']
    receipt['checks'].append({'name':'bounded_tactical_priority_probe','decisions':tactical['decisions'],'limit':'One supplied position,24Dispatches and4contexts, not games'})
    run([sys.executable,'scripts/pass05_reinforcements_probe.py'],'pass05/reinforcements_probe_output.txt')
    run([sys.executable,'research/pass05_naval_position_probe.py'],'pass05/naval_position_probe_output.txt')
    run([sys.executable,'research/pass05_naval_review_assertions.py'],'pass05/naval_independent_output.txt')
    naval=json.loads((ROOT/'evidence/pass05/naval_position_execution.json').read_text())
    assert naval['source_sha256']==sha(ROOT/'src/naval_choice.py')
    receipt['checks'].append({'name':'named_naval_tie_fixture','baseline_order_executions':len(naval['selected']),'independent_methods':5,'limit':'Externally checked route/LOC/force; not general naval legality or game'})

    cards=json.loads((ROOT/'data/module_cards.json').read_text())
    events=json.loads((ROOT/'data/event_policy.json').read_text())
    assert len(cards)==130 and {c['number'] for c in cards}==set(range(1,131))
    assert len(events['cards'])==130 and {c['number'] for c in events['cards']}==set(range(1,131))
    byid={c['number']:c for c in cards}
    for row in events['cards']:
        c=byid[row['number']]
        assert (row['ops'],row['event_side'])==(c['ops'],c['event_side'])
        assert row['target_selector'] in events['selector_definitions']
    receipt['checks'].append({'name':'event_manifest_identity_and_selector_coverage','passed':130,'failed':0,
        'limit':'Coverage and factual card metadata, not execution of 130 event effects'})
    run([sys.executable,'scripts/pass06_military_trace.py'],'pass06/military_trace_output.txt')
    military=json.loads((ROOT/'evidence/pass06/military_trace.json').read_text())
    for name,digest in military['source_hashes'].items():assert sha(ROOT/name)==digest,name
    run([sys.executable,'research/pass06_response_review_trace_assertions.py'],'pass06/independent_military_output.txt')
    run([sys.executable,'research/pass06_response_review_assertions.py'],'pass06/response_manuscript_output.txt')
    run([sys.executable,'scripts/pass06_concentration_probe.py'],'pass06/concentration_probe_output.txt')
    receipt['checks'].append({'name':'complete_selected_military_activation','checks':military['checks_passed'],'independent_methods':5,'limit':'One fixed branch, human legal interception and external route/LOC; not turn/game'})
    run([sys.executable,'scripts/pass07_campaign_trace.py'],'pass07/campaign_trace_output.txt')
    campaign=json.loads((ROOT/'evidence/pass07/campaign_trace.json').read_text())
    for name,digest in campaign['source_hashes'].items():assert sha(ROOT/name)==digest,name
    run([sys.executable,'research/pass07_campaign_review_assertions.py'],'pass07/independent_campaign_output.txt')
    receipt['checks'].append({'name':'complete_selected_csa_campaign_play','checks':campaign['checks_passed'],'independent_methods':5,'limit':'One Campaign event with human interrupt and externally grounded routes/LOC, not turn/game'})
    run([sys.executable,'scripts/pass11_naval_trace.py'],'pass11/naval_trace_output.txt')
    naval_trace=json.loads((ROOT/'evidence/pass11/naval_trace.json').read_text())
    assert naval_trace['passed']==28 and naval_trace['failed']==0
    for source,digest in naval_trace['source_hashes'].items():assert sha(ROOT/source)==digest,source
    naval_review=json.loads((ROOT/'evidence/pass11/naval_review_receipt.json').read_text())
    assert naval_review['tests_run']==9 and naval_review['failures']==naval_review['errors']==0
    for source,digest in naval_review['reviewed_sha256'].items():
        if (ROOT/source).exists():assert sha(ROOT/source)==digest,source
        else:assert source=='research/rules_2024.pdf',source
    run([sys.executable,'research/pass11_naval_review_assertions.py','--components-only'],'pass11/naval_review_components_output.txt')
    component_review=json.loads((ROOT/'evidence/pass11/naval_review_components.json').read_text())
    assert component_review['tests_run']==8 and component_review['failures']==component_review['errors']==0
    receipt['checks'].append({'name':'two_selected_naval_political_plays','checks':28,'conditional_crt_pairs':36,'retained_independent_source_review_tests':9,'fresh_source_free_review_tests':8,'limit':'One constructed two-play operation, not turn/campaign; commercial face audit retained, not rerun without originals'})
    run([sys.executable,'scripts/pass08_endgame_probe.py'],'pass08/endgame_probe_output.txt')
    run([sys.executable,'scripts/pass08_retreat_probe.py'],'pass08/retreat_probe_output.txt')
    run([sys.executable,'scripts/pass08_specials_probe.py'],'pass08/specials_probe_output.txt')
    endgame=json.loads((ROOT/'evidence/pass08/endgame_results.json').read_text())
    for name in ['endgame_results.json','retreat_probe.json','specials_probe.json']:
        for source,digest in json.loads((ROOT/'evidence/pass08'/name).read_text())['source_hashes'].items():assert sha(ROOT/source)==digest,source
    assert endgame['all_contracts_pass']
    receipt['checks'].append({'name':'end_phase_caller_classification_probe','paired_decisions':endgame['paired_decisions'],'terminal_rescues_before':endgame['before_terminal_rescues'],'terminal_rescues_after':endgame['after_terminal_rescues'],'scope':'Two supplied Fall positions across48Dispatches andfourcontexts; classification contract, not phase engine'})
    specials=json.loads((ROOT/'evidence/pass08/specials_probe.json').read_text())
    receipt['checks'].append({'name':'special_card_boundary_probe','timing_contracts':specials['timing_contracts'],'recomputed_eligibility_cases':specials['recomputed_eligibility_cases'],'dispatch_scope_comparisons':specials['dispatch_scope_comparisons'],'limit':'Supplied card legality/eligibility contexts; no full hand or effect engine'})
    run([sys.executable,'scripts/pass09_scope_postfix.py'],'pass09/scope_postfix_output.txt')
    run([sys.executable,'research/pass09_design_postfix_review.py'],'pass09/design_postfix_output.txt')
    scope=json.loads((ROOT/'evidence/pass09/scope_postfix.json').read_text())
    design=json.loads((ROOT/'evidence/pass09/design/postfix_review.json').read_text())
    layout=json.loads((ROOT/'evidence/pass09/layout_final_audit.json').read_text())
    assert all(c['passed'] for c in scope['checks']) and all(design['checks'].values()) and layout['passed']
    receipt['checks'].append({'name':'independent_paper_scope_design_and_layout','dispatch_cards':48,'event_identities':130,'scope_postfix_checks':scope['checks_count'],'design_postfix_checks':design['check_count'],'retained_pass09_layout_checks':len(layout['checks']),'limit':'Current source/PDF/helper scope/design consistency; pass09 visual receipt retained at its frozen hashes, later layout changes reviewed separately. No games/native browser'})
    historical10=json.loads((ROOT/'evidence/pass10/layout_audit.json').read_text())
    assert historical10['passed'] and len(historical10['checks'])==22
    receipt['checks'].append({'name':'retained_edition_profile_layout_review','changed_book_pages':[1,9,10,11,12,13,14],'checks':22,'limit':'Historical pass10 review at its frozen PDF hashes; not a current visual stamp'})
    run([sys.executable,'research/pass11_layout_check.py'],'pass11/layout_check_output.txt')
    receipt['checks'].append({'name':'land_vs_amphibious_entry_layout_review','changed_book_pages':[11,12,13,14,15,16],'checks':19,'limit':'Version-pinned current PDF/packet checks; targeted independent visual review, not browser/physical testing'})
    usability=json.loads((ROOT/'evidence/pass11/usability_postfix.json').read_text())
    assert usability['passed']==6 and all(usability['checks'].values())
    for source,digest in usability['hashes'].items():assert sha(ROOT/source)==digest,source
    receipt['checks'].append({'name':'independent_land_amphibious_wording_postfix','passed':6,'documentary_admin_paths':5,'limit':'Actual PDF text/procedure and retained land controls; not physical trials or new games'})
    run([sys.executable,'scripts/pass06_packet_check.py'],'pass06/packet_parity_output.txt')
    run([sys.executable,'research/pass06_packet_review.py'],'pass06/packet_review_output.txt')
    packet=json.loads((ROOT/'evidence/pass06/packet_parity.json').read_text())
    assert packet['packet_sha256']==sha(ROOT/'output/For_the_People_Print_and_Play.pdf')
    receipt['checks'].append({'name':'assembled_packet_parity','copied_pages':packet['copied_pages_compared'],'total_pages':packet['packet_pages'],'text_geometry_and_pixels_match':True,'bookmarks_match':packet['bookmarks_match'],'limit':'72dpi copied-page comparison; cover separately visually reviewed'})
    # The original source PDFs stay private; the shipped rule/deck PDFs are
    # independently built into two fresh directories before comparison.
    with tempfile.TemporaryDirectory(prefix='ftp-build-a-') as a,tempfile.TemporaryDirectory(prefix='ftp-build-b-') as b:
        for dest in [a,b]:
            r=subprocess.run([sys.executable,'scripts/build_printables.py','--output',dest],cwd=ROOT,text=True,capture_output=True)
            if r.returncode:raise RuntimeError(r.stderr)
        pdfs=[]
        for original in sorted((ROOT/'output').glob('*.pdf')):
            first=Path(a)/original.name;second=Path(b)/original.name
            assert original.read_bytes()==first.read_bytes()==second.read_bytes(),original.name
            pdfs.append({'file':original.name,'sha256':sha(original),'two_fresh_builds_byte_identical':True})
    receipt['checks'].append({'name':'printable_rebuilds','outputs':pdfs})
    import fitz
    pdf_checks=[]
    for f in sorted((ROOT/'output').glob('*.pdf')):
        doc=fitz.open(f);text='\n'.join(p.get_text() for p in doc)
        for page in doc:
            for block in page.get_text('blocks'):
                assert block[0]>=0 and block[1]>=0 and block[2]<=page.rect.width+.1 and block[3]<=page.rect.height+.1,(f.name,block[:4])
        if 'Dispatches' in f.name:
            side='USA' if 'Union' in f.name else 'CSA'
            ids=re.findall(r'\b'+side+r'-\d\d\b',text)
            assert len(ids)==24 and len(set(ids))==24
        if 'Quick_Reference' in f.name:assert len(doc)==1
        if 'Event_Guide' in f.name:
            ids=re.findall(r'(?m)^(\d{3}) \|',text)
            assert len(ids)==130 and {int(i) for i in ids}==set(range(1,131))
        pdf_checks.append({'file':f.name,'pages':len(doc),'text_within_page_bounds':True})
    receipt['checks'].append({'name':'pdf_text_bounds_and_card_inventory','outputs':pdf_checks,
        'limit':'Text bounds are not a replacement for rendered-page review'})
    with fitz.open(ROOT/'output/For_the_People_Bot_Rules.pdf') as player_book:
        assert 'Highest-value validation before integration' not in ''.join(page.get_text() for page in player_book)
    aid=json.loads((ROOT/'evidence/battle_aid_verification.json').read_text())
    assert aid['pdf_sha256']==sha(ROOT/'output/For_the_People_Battle_Aid.pdf')
    for path,digest in aid['source_hashes'].items():assert sha(ROOT/path)==digest,path
    receipt['checks'].append({'name':'retained_paper_battle_aid_verification','raw_entries':aid['independent_raw_table_entries'],'minimum_cells':aid['printed_pdf_cells_match_source'],'conditional_forecasts':aid['fast_path_conditional_forecasts']+aid['low_sp_shortcut_conditional_forecasts'],'limit':'Conditional outcomes before retreats/casualties/responses, not games'})
    helper=json.loads((ROOT/'evidence/helper_dom_results.json').read_text())
    assert helper['artifact_sha256']==sha(ROOT/'output/For_the_People_Dispatch_Helper.html')
    assert helper['passed']==helper['total']
    receipt['checks'].append({'name':'retained_actual_shipped_javascript_bookkeeping','passed':helper['passed'],'failed':0,
        'limit':'Minimal DOM execution, not real browser rendering/native file/storage/UI checks'})
    receipt['source_hashes']={p:sha(ROOT/p) for p in ['src/policy.py','src/combat.py','src/phase_math.py','src/formation_search.py','src/naval_choice.py','scripts/pass02_trace_check.py','data/rules_profile.json','data/dispatch_decks.json','data/event_policy.json','scripts/build_printables.py','scripts/build_battle_aid.py','scripts/build_packet.py','scripts/build_helper.py']}
    receipt['known_limits']=['External legal candidate generation and final DRM calculation','No complete campaign, balance estimate or physical playtest',
        '130 event policy rows have not all been independently played through','Sourced244-space graph exists; full legal-route and autonomous policy coverage remain incomplete',
        'Land fort mutual-elimination profile is an explicit inference with sensitivity option','Real browser blocked or unavailable; see helper_validation.md']
    run([sys.executable,'scripts/verify_simulation.py','--skip-unit'],'simulation/verification_output.txt')
    simulation=json.loads((ROOT/'evidence/simulation/verification.json').read_text())
    assert simulation['passed'] and simulation['complete_games']==simulation['full_campaigns']==0
    receipt['checks'].append({'name':'simulation_engine_foundation','checks':simulation['checks'],'complete_games':0,'limit':'Actual state/deck/graph/effects and bounded phase/action components; first two attempts stop before full legal action generation'})
    if (ROOT/'scripts/verify_pass13.py').exists():
        run([sys.executable,'scripts/verify_pass13.py'],'pass13/current_verification_output.txt')
        current=json.loads((ROOT/'evidence/pass13/current_verification.json').read_text())
        assert current['passed'] and current['complete_games']==current['completed_operator_scenarios'] in {0,1}
        assert current['automated_games']==current['full_campaigns']==0
        operator_counts={key:current[key] for key in ('complete_games','completed_operator_scenarios',
            'automated_games','full_campaigns','new_games_from_replay','normal_plays_current_turn','normal_plays_total')}
        receipt.update(operator_counts)
        receipt['checks'].append({'name':'current_simulation_integration','checks':current['checks'],
            **operator_counts,'limit':'Recorded operator scenario and scoped components; replay adds no game, unattended sample or win-rate evidence'})
    (ROOT/'evidence/SNAPSHOT_VERIFICATION.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
