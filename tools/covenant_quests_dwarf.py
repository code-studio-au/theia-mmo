"""Orndal, Karvek and Kar Durn. Runtime bindings for the Dwarven opening.

Sources in theia-story/Theia are Campaigns/Dwarves_1_20_Campaign.md,
Campaigns/Dwarves_1_20_Optional_NPC_Dialogue_Scripts.md and
Characters/Dwarven_1_20_Zone_NPC_Register.md. Keep the mixed D/K side IDs.
The numbered steps, staging, additional voices and wild creature names here
are playable adaptations. The narrative registers own the story and endpoints.
"""

RACE = 'dwarf'
NOTES = [
    'Travelling characters have fixed stations in successive holds. The camps do not phase.',
    'Marked field approaches stand in for sealed galleries, the excavation, lair and watchtower.',
    'Escorts, rescues, scouting, repairs and forge work use route checkpoints and conversations. '
    'There is no moving caravan, stealth failure, dynamic collapse, flood or persistent outpost change.',
    'The commander encounter uses ordered machinery, reinforcement and boss objectives. '
    'His earlier speech is reported by a witness. His employers remain unknown.',
    'Weapon and Deepsteel gifts are narrative acknowledgements pending class-specific rewards.',
]

# Keep itinerant cast members visually recognisable between their stations.
ALIASES = {
    'dw-karvek-haldrek': 'dw-haldrek', 'dw-court-haldrek': 'dw-haldrek',
    'dw-karvek-borin': 'borin', 'dw-cut-borin': 'borin',
    'dw-karvek-torven': 'torven', 'dw-cut-torven': 'torven',
    'dw-muster-dagna': 'dagna',
    'dw-karvek-harek': 'd3-harek', 'dw-camp-harek': 'd3-harek',
}

CONTACTS = {
    # Orndal's exchange, Stonebarley Farm, memorial road and the old workings.
    'dw-haldrek': ('Thane Haldrek', 6027, 6621, 'noble', False,
                   'A hall with empty benches costs as much to heat as a full one.'),
    'dw-helga': ('Helga', 5990, 6621, 'cook', True,
                 'A covered coal will keep all night. A careless one takes the house.'),
    'dw-odrik': ('Odrik', 5826, 6532, 'farmer', False,
                 'I know every bell in that flock by the sound of it.'),
    'dw-thrain': ('Thrain', 5706, 6633, 'scribe', False,
                  'Even an apprentice has a place in the roll of the hold.'),
    'dw-freyda': ('Freyda', 5824, 6486, 'farmer', True,
                  'There is a week between a full barley head and a field of fallen grain.'),
    'dw-trammer': ('Trapped trammer', 6439, 6789, 'worker', True,
                   'Quiet a moment. Can you hear someone knocking back?'),
    'dw-driller': ('Trapped driller', 6461, 6760, 'worker', False,
                   'Three knocks for help. Two more if you can still walk.'),
    # Karvek Exchange, West Heading and the east claim.
    'dw-karvek-haldrek': ('Thane Haldrek', 8006, 6204, 'noble', False,
                          'Every wagon that comes in needs a return load.'),
    'dw-karvek-borin': ('Borin - Shift foreman', 7961, 6191, 'worker', False,
                        'Check the line of the roof before you enter a new cut.'),
    'dw-karvek-torven': ('Torven - Apprentice', 7982, 6205, 'smith', False,
                         'Dagna can hear a flaw before I can see it. I am learning.'),
    'dw-karvek-harek': ('Captain Harek', 8046, 6205, 'captain', False,
                        'Give your route to the watch. It tells us where to start looking.'),
    'dw-brunna': ('Merchant Brunna', 8024, 6204, 'merchant', True,
                  'I can wait on a late shipment of iron. Bread is another matter.'),
    'dw-keldrin': ('Engineer Keldrin', 7961, 6162, 'worker', False,
                   'See that thin line of dust? That is what a moving joint leaves behind.'),
    'dw-orvik': ('Farmer Orvik', 8036, 6241, 'farmer', False,
                 'I can grow barley in a handspan of soil. Rubble takes a little longer.'),
    'dw-prospector': ('Imprisoned prospector', 8376, 5958, 'worker', True,
                      'We were counting the carts when someone struck our lantern.'),
    'dw-sentry': ('Claim sentry', 8290, 6061, 'guard', False,
                  'Keep to this side of the cut. Voices carry over the iron gate.'),
    # Kar Durn's court, muster, eastern advance post and two highland paths.
    'dw-court-haldrek': ('Thane Haldrek', 10874, 6159, 'noble', False,
                         'A thane answers for the orders given in his name.'),
    'dw-muster-dagna': ('Dagna - Expedition smith', 10834, 6260, 'smith', True,
                        'Try the weight with gloves on. You will feel the difference.'),
    'dw-astrid': ('Astrid', 10868, 6408, 'hunter', True,
                  'I was arranging supper for the gathering when the first herders came in.'),
    'dw-camp-harek': ('Captain Harek', 11154, 6243, 'captain', False,
                      'Supplies on the high side, stretchers on the low. Leave a path between.'),
    'dw-cut-borin': ('Borin - Rescue crew', 11269, 6217, 'worker', False,
                     'I can hear the prisoners through the timbers.'),
    'dw-cut-torven': ('Torven - Rescue crew', 11236, 6213, 'smith', False,
                      'I filed these wedges myself. We can lift a beam an inch at a time.'),
    'dw-prisoner': ('Captive pump tender', 11311, 6223, 'worker', True,
                    'The pump stopped at the last change of watch.'),
    'dw-patrol': ('Wounded sentry', 10545, 6123, 'guard', True,
                  'The tower bell was still ringing when we lost the path.'),
}


# Main entries are in prerequisite order. Optional work opens locally at its
# stated level, independently of the neighbouring main entries.
QUESTS = [
    # D1 — Orndal
    ('DW-M01', 'A Hold in Decline', 1, True, 'borin', 'borin',
     'The empty galleries once fed half the glade. Follow the haul road southeast of Orndal and '
     'clear the mine entrance so Torven can see what remains.', [
         ('visit', 6410, 6818, 'Find the Old Mine entrance'),
         ('kill', 81001, 1, 'Clear the gallery bat from the mouth of the mine'),
         ('talk', 'borin', 'Can Torven go in now?',
          'Aye. A pair of sound tools might put two more hands back to work. Find him at the mine.'),
     ]),
    ('DW-M02', 'Beneath the Glade', 2, True, 'torven', 'torven',
     'The old crews have scattered to other holds. Search the upper gallery with Torven for '
     'equipment he can put back into service.', [
         ('talk', 'torven', 'Where did the first shift leave its tools?',
          'By the pegs on the timber case. I almost took my own tools away last winter.'),
         ('kill', 81002, 1, 'Defeat the spider blocking the upper gallery'),
         ('pickup', 6411, 6818, 'Abandoned drill and tongs', 'Recover the drill and tongs beside Torven'),
     ]),
    ('DW-M03', 'The Nest Below', 3, True, 'borin', 'borin',
     'The spiders keep crawling out of two egg beds above the mine. Stamp out both nests and '
     'kill Flintjaw before the next shift goes down.', [
         ('visit', 6472, 6795, 'Crush the first egg bed at the broken props'),
         ('visit', 6498, 6780, 'Break up the second nest on the ledge'),
         ('kill', 81003, 1, 'Defeat Flintjaw, the brood mother'),
         ('talk', 'borin', 'The upper gallery is clear.',
          'Then Durnik can mend picks again instead of making splints. You earned a good weapon today.'),
     ]),
    ('DW-M04', 'When the Mountain Falls', 4, True, 'borin', 'borin',
     'A roof has fallen at the mine. Two knocks mean someone can still walk. Bring both workers '
     'back to daylight and leave the tools behind.', [
         ('talk', 'dw-driller', 'Leave the drill. Can you get to the tram line?',
          'With your shoulder under mine, yes. There was an answer down by the empty trucks.'),
         ('talk', 'dw-trammer', 'Both of you, follow the outside rail.',
          'The inside rail is buckling. Get us round the bend before the roof goes.'),
         ('visit', 6410, 6818, 'Lead the miners out to the forecourt'),
         ('talk', 'borin', 'Both are safe at the entrance.',
          'That makes a full shift. The fall tore through a wall behind them. I want a closer look.'),
     ]),
    ('DW-M05', 'Beyond the Broken Wall', 5, True, 'borin', 'dagna',
     'The fall opened workings missing from every plan in Orndal. Find the seam behind the '
     'broken wall and bring Dagna a clean sample.', [
         ('visit', 6447, 6770, 'Cross the breach above the mine'),
         ('visit', 6480, 6758, 'Trace the forgotten gallery along the cut'),
         ('pickup', 6495, 6754, 'Unusual ore sample', 'Chip a fresh sample from the exposed seam'),
     ]),
    ('DW-M06', 'A Metal Unlike Any Other', 6, True, 'dagna', 'dagna',
     'Dagna wants enough material for several heats. Collect flux from Gann and cover the crew '
     'while they cut more ore. One lucky bar proves little.', [
         ('talk', 'gann', 'Pack the flux for Dagna’s tests.',
          'One bag of lime, one of clean sand. I have marked each measure on the sack.'),
         ('kill', 81004, 1, 'Protect the extraction shift from the seam crawler'),
         ('visit', 6495, 6754, 'Collect the crew’s second cut of ore'),
         ('talk', 'dagna', 'Here are the flux and the second cut.',
          'Enough for three heats. We can test one to destruction and still have two to compare.'),
     ]),
    ('DW-M07', 'The First Deepsteel', 7, True, 'dagna', 'torven',
     'Work the bellows at Dagna’s forge. Test the new bar against ordinary iron, then take the '
     'results to Torven at the mine.', [
         ('talk', 'gann', 'Hold the heat steady while I skim the slag.',
          'Clean pour. Let both bars cool together. Dagna has the weights ready.'),
         ('either', 'dagna', [
             ('Add equal weights to both bars.', 'The iron bends two weights sooner. Deepsteel. That name will do.'),
             ('Load each bar to the same bend.', 'Two extra weights on the new bar. We shall call it Deepsteel.'),
         ]),
         ('talk', 'torven', 'The Deepsteel bar held under the heavier load.',
          'I could make hinges with that stock. Or a whole hoist. I think I will stay in Orndal.'),
     ]),
    ('DW-M08', 'A Future Reclaimed', 7, True, 'dw-haldrek', 'dw-haldrek',
     'Haldrek wants a guard on the seam and a crew ready for Karvek. Orndal can plan for winter '
     'once the hold knows how far the deposit runs.', [
         ('talk', 'borin', 'Post a rotating watch at the deposit.',
          'I will put one worker at the seam and one at the bend. Nobody goes in alone.'),
         ('talk', 'helva', 'Set aside enough food for the Karvek expedition.',
          'Dried apples for the drivers. Salt beef and lentils for the first week at the claim.'),
         ('talk', 'dw-haldrek', 'The watch is set and our wagons are provisioned.',
          'Good. Our next stop is the mine forecourt. The cart road takes us east from there.'),
     ]),
    ('DW-O-S1', 'The Cold Hearth', 1, False, 'dw-helga', 'dw-helga',
     'Bruni’s next load of fuel will arrive after the first frost. Recover dry fuel from the '
     'old store on the western tool road.', [
         ('visit', 5877, 6671, 'Find the track to The Returned Tools'),
         ('pickup', 5868, 6684, 'Dry hearth coal', 'Gather a sack of dry coal from the stores'),
     ]),
    ('DW-O-S2', "A Shepherd's Worry", 2, False, 'dw-odrik', 'dw-odrik',
     'Something scattered Odrik’s flock below Stonebarley Farm. Follow the bells down the track '
     'and bring the strays back past the fence.', [
         ('kill', 81005, 1, 'Kill the glade stalker near the farm track'),
         ('visit', 5823, 6588, 'Gather the strays by the lower bend'),
         ('visit', 5828, 6524, 'Drive the flock up to Odrik’s pasture'),
     ]),
    ('DW-O-S3', "Our Fathers' Names", 3, False, 'dw-thrain', 'dw-thrain',
     'A washout on the path to Bellstone Abbey carried off the memorial stones of ordinary '
     'workers. Help Thrain restore the names to their families.', [
         ('visit', 5630, 6596, 'Follow the washout along the abbey track'),
         ('pickup', 5558, 6546, 'Engraved memorial stones', 'Recover the stones with the workers’ names'),
     ]),
    ('DW-O-S4', 'A Forge Worth Keeping', 5, False, 'dagna', 'dagna',
     'Dagna and Durnik can replace a rotten handle in an afternoon. Bring them the good steel '
     'left at the abandoned workshop.', [
         ('visit', 6410, 6818, 'Check the old work benches at the mine'),
         ('pickup', 6408, 6819, 'Salvaged workshop tools', 'Salvage Dagna’s workshop tools'),
     ]),
    ('DW-O-S5', 'The Last Harvest', 6, False, 'dw-freyda', 'dw-freyda',
     'Stonebarley has one harvest left before winter. Hold off the raiders while the farmhands '
     'recover the provisions.', [
         ('kill', 81006, 1, 'Drive off the barley raider'),
         ('talk', 'road-otti', 'Roll the grain sacks clear of the field.',
          'Take the small one. That is the seed for next spring. The rest can go on the cart.'),
         ('talk', 'dw-freyda', 'Here is the seed barley. The cart has the rest.',
          'Food on the table and a field to sow next year. We can face the cold now.'),
     ]),
    # D2 — Karvek. Haldrek leaves with the wagons from Orndal. His last
    # Karvek assignment ends in the Great Hall at Kar Durn.
    ('DW-M09', 'Into Karvek', 8, True, 'dw-haldrek', 'dw-karvek-haldrek',
     'See the expedition wagons over the pass from Orndal. Follow the cart road east from '
     'the Old Mine and keep the supply crew together until Karvek Exchange.', [
         ('visit', 6410, 6818, 'Assemble the wagons at the mine forecourt'),
         ('visit', 7120, 6532, 'Escort the rear wagon to the pass'),
         ('kill', 81007, 1, 'Repel the ambusher at the Karvek end of the pass'),
         ('visit', 7900, 6208, 'Bring the wagons through the west entrance of Karvek'),
         ('talk', 'dw-karvek-haldrek', 'Every wagon made it over the pass.',
          'Welcome to Karvek. Borin has the West Heading crew. I want them working as soon as we can.'),
     ]),
    ('DW-M10', 'The Caverns Awaken', 9, True, 'dw-karvek-borin', 'dw-karvek-borin',
     'The West Heading opens into warm, damp stone. Study the creatures’ trail, clear their '
     'territorial leader and mark a safe way for the crews.', [
         ('visit', 7961, 6160, 'Inspect the warm wall at the winding wheel'),
         ('visit', 7926, 6208, 'Trace shed scales through the western cut'),
         ('kill', 81008, 1, 'Defeat the Copperback at the cavern approach'),
         ('talk', 'dw-karvek-borin', 'Use the dry side of the cut. I marked it in chalk.',
          'Good. The hatchlings will keep to the warm wall. We can share a mountain if we pay attention.'),
     ]),
    ('DW-M11', 'Breaking Point', 10, True, 'dw-karvek-borin', 'dw-karvek-borin',
     'Dust is falling through the loading platforms. Get the crew clear, then challenge '
     'Haldrek’s order to expand before the supports have been checked.', [
         ('visit', 7961, 6176, 'Warn the crews on the ore platforms'),
         ('talk', 'dw-keldrin', 'Stop the hoist and send everyone down the tramway.',
          'I can hear loose stone hitting the canopy. I will walk the last pair out.'),
         ('visit', 7961, 6208, 'Bring the last shift to firm ground'),
         ('talk', 'dw-karvek-haldrek', 'Your timetable nearly cost us a shift. Close the platforms.',
          'I thought we had another week on those braces. I was wrong. Stop the work until Keldrin clears it.'),
     ]),
    ('DW-M12', 'The Missing Expedition', 11, True, 'dw-karvek-harek', 'dw-karvek-harek',
     'Prospectors on the Anvil Road missed their return. Pick up the trail from their discarded '
     'gear and follow the boot prints to the edge of the claim.', [
         ('visit', 8100, 6208, 'Find the discarded survey chain'),
         ('visit', 8176, 6136, 'Follow the prints beside the road'),
         ('visit', 8256, 6088, 'Check where a second set of boots joins the trail'),
         ('talk', 'dw-karvek-harek', 'Heavy boots flanked the survey crew beyond the boundary.',
          'Those tracks go well outside their assignment. Someone took them off our claim.'),
     ]),
    ('DW-M13', 'Beyond the Claim', 12, True, 'dw-karvek-harek', 'dw-karvek-harek',
     'Keep your distance from the concealed workings. Identify the machinery and what the '
     'crews are hauling without starting a fight.', [
         ('visit', 8193, 6128, 'Watch the covered excavation from the approach'),
         ('visit', 8240, 6098, 'Sight the winch and count its loaded skips'),
         ('talk', 'dw-sentry', 'Can you see the cut face on the ore?',
          'Clean grey under the rind, like the sample from Orndal. That winch runs every hour.'),
         ('talk', 'dw-karvek-harek', 'They are extracting Deepsteel. I saw no identifying marks.',
          'We know what they are doing. We still need to find our people. Speak with Borin.'),
     ]),
    ('DW-M14', 'Prisoners Below', 13, True, 'dw-karvek-borin', 'dw-karvek-borin',
     'The missing prospectors are held past the claim line. Break through the unmarked watch '
     'and guide the prisoners back along the survey trail.', [
         ('kill', 81009, 1, 'Defeat the unmarked guard at the excavation'),
         ('talk', 'dw-prospector', 'The way is open. Bring the others with you.',
          'There are four of us. We never heard a name for the people in charge.'),
         ('visit', 8256, 6088, 'Guide the four prospectors back to the claim line'),
         ('talk', 'dw-karvek-borin', 'All four got out. None could name their captors.',
          'We will tell Haldrek what we can prove. There is enough trouble here without guessing.'),
     ]),
    ('DW-M15', 'Behind the Iron Gate', 14, True, 'dw-karvek-haldrek', 'dw-karvek-haldrek',
     'Commander Varek claims authority for the extraction. Hear him at the iron gate before '
     'Haldrek decides what an unsupported claim is worth.', [
         ('visit', 8344, 6000, 'Approach the iron gate under a flag of truce'),
         ('talk', 'dw-sentry', 'Listen to Varek’s answer across the cut.',
          'Varek calls down, “I have authority to work this seam. Withdraw your people.” '
          'He has refused to name a hold or a thane.'),
         ('talk', 'dw-karvek-haldrek', 'Varek claims authority. He named no one who granted it.',
          'No hold has given him leave. I reject that claim. Get our last people out.'),
     ]),
    ('DW-M16', 'Authority Questioned', 14, True, 'dw-karvek-haldrek', 'd3-bromund',
     'The gate watch has turned on the expedition. Get through their cordon and follow the '
     'Anvil Road to report the unlawful extraction to High Thane Bromund.', [
         ('kill', 81010, 1, 'Break through the gate enforcer’s cordon'),
         ('visit', 8672, 5662, 'Escape beyond the excavation onto the Anvil Road'),
         ('visit', 10636, 6240, 'Enter Kar Durn from the western pass'),
         ('talk', 'd3-bromund', 'Varek is working the seam without the holds’ consent.',
          'Each hold speaks for its own ground. I will hear your witnesses and Haldrek together.'),
     ]),
    ('DW-D-S1', 'Iron and Bread', 8, False, 'dw-brunna', 'dw-brunna',
     'Brunna needs the southbound trade road kept open. Walk a load of iron down to the '
     'caravan rendezvous and bring the bread wagon back to the market.', [
         ('visit', 8000, 6308, 'Join the iron wagon on the Treaty caravan road'),
         ('visit', 7953, 6353, 'Exchange the iron load for the morning bread wagon'),
         ('visit', 8000, 6240, 'Escort the bread wagon back past Karvek’s fields'),
     ]),
    ('DW-D-S2', 'Weight of the Mountain', 9, False, 'dw-keldrin', 'dw-keldrin',
     'Recover the bracing stock from the infested western gallery before Keldrin sends '
     'anyone onto the platforms.', [
         ('kill', 81011, 1, 'Kill the timber borer in the western cut'),
         ('pickup', 7921, 6208, 'Iron straps and brace pins', 'Salvage the reinforcement materials'),
     ]),
    ('DW-K-S3', 'The Price of Progress', 10, False, 'dw-orvik', 'dw-orvik',
     'Blasting cracked Orvik’s field wall. Inspect the damage and hear the crew’s account '
     'before brokering a settlement.', [
         ('visit', 8036, 6259, 'Inspect the cracks along the barley field'),
         ('talk', 'dw-keldrin', 'When did your crew fire the last charge?',
          'Before dawn. We felt the fracture run farther than expected. I can spare hands or a cart of stone.'),
         ('either', 'dw-orvik', [
             ('The crew can rebuild the wall with you.', 'Send them at first light. I will feed them.'),
             ('Take cut stone so you can mend it before the rain.', 'That saves two days at the quarry. Agreed.'),
         ]),
     ]),
    ('DW-D-S4', 'Below the Waterline', 11, False, 'dw-keldrin', 'dw-keldrin',
     'Water is backing up at the West Heading. Trace the flooded channel beneath the tramway '
     'and open the drain from the dry side.', [
         ('visit', 7961, 6186, 'Trace the flooded channel below the ore tram'),
         ('visit', 7961, 6151, 'Locate the blocked outfall beyond the rock arch'),
         ('talk', 'dw-keldrin', 'Hold the lever while I clear the grate.',
          'There it goes. Keep your hands well back until the last of that silt passes.'),
     ]),
    ('DW-K-S5', "An Apprentice's Measure", 12, False, 'dw-karvek-torven', 'dw-karvek-torven',
     'Torven has won his first independent commission. Gather the materials for a pair of '
     'hinges and leave the workmanship to him.', [
         ('talk', 'd2-ragnik', 'May we use the straight offcuts for Torven’s hinges?',
          'Take two from the same bar. They will move together when the door takes the sun.'),
         ('talk', 'd2-bregan', 'Weigh out four pins against Torven’s account.',
          'Four pins. It is good to see his own name in the trade book.'),
         ('talk', 'dw-karvek-torven', 'Two matched lengths and four pins.',
          'Lovely. Dagna is going to ask to see these before I dress the edges.'),
     ]),
    ('DW-K-S6', 'The Broken Crossing', 13, False, 'dw-karvek-harek', 'dw-karvek-harek',
     'A damaged crossing has halted repairs on the southern supply road. Clear the approach '
     'and check that the repair crew can reach the far side.', [
         ('visit', 7953, 6353, 'Follow the Treaty caravan road to the damaged approach'),
         ('kill', 81012, 1, 'Drive the crossing lurker away from the repair crew'),
         ('pickup', 7882, 6480, 'Far bank survey peg', 'Retrieve the crew’s survey peg as proof the far bank is clear'),
     ]),
    # D3 — Kar Durn. The Torven who closes the homeland arc is back in Orndal.
    ('DW-M17', 'Before the High Thane', 15, True, 'dw-court-haldrek', 'd3-bromund',
     'Give the Great Hall a witness account of the prisoners, the machinery and Varek’s claim. '
     'Haldrek has asked to answer for his own part.', [
         ('talk', 'dw-court-haldrek', 'Will you tell the hall why the crews were rushed?',
          'I pressed for new claims before the platforms were safe. I should have questioned the work sooner.'),
         ('talk', 'd3-volda', 'Enter the prospectors’ account and my own testimony.',
          'Four workers taken, one working excavation, no authority established. I will read that back.'),
         ('talk', 'd3-bromund', 'Will you authorise an inquiry into the extraction?',
          'You may investigate on behalf of the holds. Take the loose fittings to Brynja in the Chain House.'),
     ]),
    ('DW-M18', 'Steel Without a Maker', 15, True, 'd3-brynja', 'd3-brynja',
     'Brynja can identify Deepsteel by how it wears. Compare the anonymous fittings at the '
     'Chain House with the parts on the western approach. Scouts are searching there too.', [
         ('talk', 'd3-brynja', 'What should I look for on the coupling?',
          'Two grooves of equal depth and a narrow tooth. The fit is excellent. There is no maker’s stamp.'),
         ('kill', 81013, 1, 'Drive off the lookout west of Kar Durn'),
         ('pickup', 10632, 6240, 'Unmarked Deepsteel couplings', 'Collect the matching couplings for Brynja'),
     ]),
    ('DW-M19', 'The Forgotten Passage', 16, True, 'd3-rurik', 'd3-rurik',
     'Rurik suspects an ancient freight passage reaches the mines by another route. Inspect '
     'the supports and scout the way under the northern ridge.', [
         ('visit', 10864, 6094, 'Follow the North Gallery beneath the ridge'),
         ('kill', 81014, 1, 'Clear the vault bat from the far exit'),
         ('visit', 10896, 5974, 'Locate the old approach from the Freight incline'),
         ('talk', 'd3-rurik', 'The north exit leads to the eastern haul road.',
          'Then we have a second approach. I will have a crew check those old props before we march.'),
     ]),
    ('DW-M20', 'Muster of the Holds', 17, True, 'd3-bromund', 'dw-camp-harek',
     'The holds are acting together. Collect Dagna’s gear, muster with Harek and take the '
     'eastern road to secure the forward camp. Torven has volunteered for the rescue crew.', [
         ('talk', 'dw-muster-dagna', 'Issue the expedition tools to the rescue crew.',
          'Bars, picks and two sets of wedges. Torven made the smaller set. He went ahead with the first cart.'),
         ('talk', 'd3-harek', 'The expedition is equipped. Where are we making camp?',
          'Beyond the east gate where the roads come together. Lay out the stretchers before the tents.'),
         ('visit', 11168, 6235, 'Set out the forward camp along the convoy road'),
         ('kill', 81015, 1, 'Repel the attack on the forward camp'),
         ('talk', 'dw-cut-torven', 'You volunteered to reach the prisoners?',
          'Aye. I know what it sounds like when timber starts to give. Borin will need me.'),
     ]),
    ('DW-M21', 'Reclaim the Depths', 18, True, 'dw-camp-harek', 'dw-camp-harek',
     'Advance with the soldiers along the eastern cut. Stop the extraction winch and break '
     'the officers’ hold on the route to the prisoners.', [
         ('talk', 'dw-camp-harek', 'Send the first file ahead. I will take the winch.',
          'They will cover you at the turn. Pull the drive pin before you release the brake.'),
         ('visit', 11248, 6211, 'Disable the extraction winch at the bend'),
         ('kill', 81016, 1, 'Defeat the officer commanding the winch crew'),
         ('talk', 'dw-camp-harek', 'The winch is stopped and the prison route is open.',
          'Borin is at the next prop. Get to him before the guards close that opening.'),
     ]),
    ('DW-M22', 'No Dwarf Left Behind', 18, True, 'dw-cut-borin', 'dw-cut-torven',
     'Free the prisoners and get them to Torven. Listen for the rescue crew behind you as '
     'the last of the gallery timbers give way.', [
         ('talk', 'dw-prisoner', 'I have the latch. Take the others back along the rail.',
          'Everyone is through. Wait, that beam came down across Borin’s leg!'),
         ('talk', 'dw-cut-torven', 'Borin is trapped. Bring your wedges.',
          'I am not leaving him behind. Tap in the little pair first. I will take the strain on the bar.'),
         ('talk', 'dw-cut-borin', 'Torven has the beam up. Take my arm.',
          'Got it. I can stand. Tell that apprentice his wedges held better than my best pit props.'),
         ('visit', 11248, 6211, 'Bring Borin clear of the fallen beam'),
     ]),
    ('DW-M23', 'The Last Commander', 19, True, 'dw-camp-harek', 'dw-camp-harek',
     'End Varek’s occupation. Stop the haul machinery, break his reinforcements and cross the '
     'failing walkway to face him at the last cut.', [
         ('visit', 11328, 6230, 'Jam the drive chain before the next lift arrives'),
         ('kill', 81017, 1, 'Defeat the rear guard reinforcing Varek'),
         ('visit', 11385, 6238, 'Cross the collapsing walkway on the outside beam'),
         ('kill', 81018, 1, 'Defeat Commander Varek'),
         ('talk', 'dw-camp-harek', 'Varek is dead. The last cut is ours.',
          'He died without naming his employers. The occupation is over. Report our victory to Bromund.'),
     ]),
    ('DW-M24', 'The Mountain Endures', 20, True, 'd3-bromund', 'torven',
     'Report the recovery of the mines, then take the west road home through Karvek. Visit '
     'Dagna at the Orndal forge and find Torven at the Old Mine.', [
         ('talk', 'd3-bromund', 'The prisoners are safe and the holds have their mines again.',
          'Then go and see what you helped save. A full shift in Orndal will tell you more than a speech here.'),
         ('visit', 6010, 6618, 'Return to the recovering glade at Orndal'),
         ('talk', 'dagna', 'How are the new crews faring?',
          'Two shifts and a waiting list. Torven has a piece for you. He forged it himself.'),
         ('talk', 'torven', 'Is that the first Deepsteel from our seam?',
          'Aye. I thought I would leave Orndal for good. Now I have work enough to stay. '
          'I wanted you to carry something made here.'),
     ]),
    ('DW-K-S1', 'The Halls That Endured', 15, False, 'd3-aldrun', 'd3-aldrun',
     'Aldrun wants you to read the city’s history in its stone. Find the old foundations, '
     'the repaired ribs and the vault that survived the Divine War.', [
         ('visit', 10810, 6194, 'Study the foundations of Custody Hall'),
         ('visit', 10864, 6156, 'Compare the repaired ribs of the Great Hall'),
         ('visit', 10864, 6094, 'Inspect the ancient vault of the North Gallery'),
     ]),
    ('DW-K-S2', 'An Oath Between Peoples', 16, False, 'd3-aldrun', 'd3-aldrun',
     'Trace the old Human–Dwarven treaty from the first trade road to the holds’ own record '
     'of what each people agreed to honour.', [
         ('talk', 'd3-sten', 'Which road brought the first treaty caravans?',
          'The west road. The carters kept two measures under the seat, one for each market.'),
         ('visit', 10919, 6194, 'Read the reciprocal trade obligations in the Treaty Archive'),
         ('talk', 'd3-aldrun', 'Both peoples kept their own laws and honoured the same road.',
          'Exactly. There is room for two measures on a cart and two sovereign peoples in an agreement.'),
     ]),
    ('DW-D-S3', 'The Watchtower Above', 17, False, 'd3-harek', 'd3-harek',
     'The western watchtower has gone silent. Follow the Anvil Road up the cliff, find the '
     'overdue patrol and drive the territorial hunter from the heights.', [
         ('kill', 81019, 1, 'Clear the cliff bat from the path'),
         ('talk', 'dw-patrol', 'Who is still on the heights?',
          'Both of us got out. My partner is sheltering in the lee. Rimewing has the tower.'),
         ('kill', 81020, 1, 'Defeat Rimewing above the cliff path'),
         ('visit', 10537, 6096, 'Secure the signal post for the returning sentries'),
         ('talk', 'dw-patrol', 'The path is clear. Can you relieve the watch?',
          'I can take the first bell. Send a fresh pair up with oil before dark.'),
     ]),
    ('DW-K-S4', 'Beneath the Great Hall', 18, False, 'd3-rurik', 'd3-rurik',
     'The maintenance crew has been driven out of the west service run. Start at Rurik’s '
     'inspection bay and clear the drain mouth outside the city.', [
         ('visit', 10737, 6200, 'Inspect the props at the Maintenance Cut'),
         ('kill', 81021, 1, 'Clear the drain crawler from the western outlet'),
         ('talk', 'd3-rurik', 'The outlet is clear. Send the repair crew down.',
          'We will work in pairs. One to check the brackets and one to keep an eye on the drain.'),
     ]),
    ('DW-D-S5', "The Mountain's Claim", 19, False, 'dw-astrid', 'dw-astrid',
     'Travellers and herders on the Foundry Steps report the same heavy tracks. Follow them '
     'through the highland woods to Greymaw’s lair. Take company if you need it.', [
         ('visit', 10896, 6500, 'Find the first tracks below the southern gate'),
         ('visit', 11056, 6493, 'Trace the prints through the mountain woodland'),
         ('visit', 11186, 6640, 'Locate the lair in the rocky slope'),
         ('kill', 81022, 1, 'Defeat Greymaw at its lair'),
     ]),
]

# Use credited, non-field groups so killing a roaming copy cannot skip a scene.
GROUPS = {
    81001: ('Gallery bat', 6458, 6815, 'theia.foe.bat.1', False),
    81002: ('Mine spider', 6483, 6811, 'theia.foe.spider.2', False),
    81003: ('Flintjaw', 6524, 6804, 'theia.foe.spider.3.boss', True),
    81004: ('Seam crawler', 6506, 6743, 'theia.foe.spider.6', False),
    81005: ('Glade stalker', 5803, 6566, 'theia.foe.spider.2', False),
    81006: ('Barley raider', 5863, 6482, 'theia.foe.goblin.6', False),
    81007: ('Pass ambusher', 7578, 6464, 'theia.foe.goblin.8', False),
    81008: ('The Copperback', 7889, 6200, 'theia.foe.cobra.9.boss', True),
    81009: ('Unmarked guard', 8340, 6023, 'theia.foe.pirate.13', False),
    81010: ('Gate enforcer', 8401, 5923, 'theia.foe.pirate.14', False),
    81011: ('Timber borer', 7918, 6219, 'theia.foe.spider.9', False),
    81012: ('Crossing lurker', 7892, 6441, 'theia.foe.troll.13', False),
    81013: ('Lookout', 10608, 6242, 'theia.foe.pirate.15', False),
    81014: ('Vault bat', 10843, 6003, 'theia.foe.bat.16', False),
    81015: ('Camp raider', 11193, 6247, 'theia.foe.pirate.17', False),
    81016: ('Winch officer', 11306, 6233, 'theia.foe.pirate_captain.18', False),
    81017: ('Rear guard', 11354, 6230, 'theia.foe.pirate.19', False),
    81018: ('Commander Varek', 11413, 6236, 'theia.foe.pirate_captain.19.boss', True),
    81019: ('Cliff bat', 10578, 6201, 'theia.foe.bat.17', False),
    81020: ('Rimewing', 10527, 6077, 'theia.foe.bat.17.boss', True),
    81021: ('Drain crawler', 10614, 6266, 'theia.foe.spider.18', False),
    81022: ('Greymaw', 11199, 6647, 'theia.foe.werewolf.19.boss', True),
}
