"""Shared player wording for the PDFs, Dispatch data and offline helper."""
VERSION='0.1.2'
DISPATCH_REMINDER='Forced play / win / crisis / live objective first. Pay one real Strategy card. Follow the rulebook.'
TIMING={
 'normal':'Normal bot Strategy round.',
 'normal_or_enemy_activation':'Normal round or the printed enemy activation window.',
 'normal_and_forced_next_union_round':'Normal round; also follow the special next-Union-round instructions.',
 'normal_forced_oc_union':'Union must use OC with the printed consequences.',
 'first_eligible_own_strategy_round_or_final_oc':'First eligible own round; otherwise the official final-card OC exception.',
 'normal_or_final_special_slot':'Use the official Special-event and late-hand sequence.',
 'enemy_land_entry':'The printed enemy land-entry window.',
 'enemy_land_move_before_limit_exceeded':'The printed enemy land-movement window, before its limit is exceeded.',
 'enemy_eligible_general_activation':'The printed eligible-enemy-general activation window.',
 'normal_or_enemy_land_entry':'Normal round or the printed enemy land-entry window.',
 'enemy_naval_move_initiated_by_3oc':'The printed enemy 3-OC naval-movement window.',
 'normal_or_battle_start':'Normal round or the printed battle-start window.',
 'normal_union_or_battle_start_csa':'Union normal round; Confederate printed battle-start window.',
 'normal_union_only':'Union normal round only.',
 'battle_start_with_confederate_fort':'The printed Confederate-fort battle-start window.'}
ROUTINE_NAMES=dict(zip([
 'NONE','REINFORCE','REINFORCE_PORT','ENEMY_LOSS','OWN_LOSS','PC_GAIN','PC_DENIAL','OWN_PC_LOSS',
 'PC_ENEMY_SW','FORT','NAVAL_DEFENSE','IRONCLAD','ENEMY_IRONCLAD','NAVAL_MOVE','NAVAL_PROGRAM',
 'ELITE_ARMY','ENEMY_ARMY_ROSTER','DETACHED_ENEMY_CAVALRY','SMALL_CORPS','COMMAND_CHANGE',
 'CONCENTRATION','CONCENTRATION_OR_COMMAND','CONCENTRATION_OR_INTERCEPT','REACTION_STOP',
 'REACTION_INTERCEPT','REACTION_NAVAL_STOP','REACTION_SIEGE','REINFORCE_OR_BATTLE','BATTLE_OR_PC',
 'SPECIAL_RAID','COASTAL_RETAKE','ST_MARKS','SHENANDOAH','FORCED_RELOCATION','FORCED_RICHMOND',
 'RED_RIVER','SPECIAL_EP','SPECIAL_FI','ENEMY_LOSS_OR_CANCEL','RANDOM_HAND','CAMPAIGN','COTTON_BRANCH'],[
 'No target choice','Reinforce','Port reinforcement','Enemy SP loss','Own SP loss','PC gain','PC denial',
 'Own PC loss','PC or enemy SW','Fort','Naval defense','Ironclad','Enemy ironclad','Naval move',
 'Naval program','Elite Army','Enemy Army roster','Detached enemy cavalry','Small Corps',
 'Command change','Concentration','Concentration or command','Concentration or interception',
 'Stop a move','Interception','Stop a naval move','Siege response','Reinforce or battle',
 'Battle or PC','Special raid','Retake a coastal fort','St. Marks','Shenandoah','Forced relocation',
 'Forward to Richmond','Red River','Special EP','Special FI','Enemy loss or cancellation',
 'Random hand discard','Campaign','Cotton is King branch']))
