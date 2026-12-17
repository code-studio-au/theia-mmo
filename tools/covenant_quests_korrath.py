"""Korrath 1–20, from the First Highlands to Drom Kar.

Source of record in theia-story is KORRATH_LEVEL_1_20_APPROVED_ARC.md.
Theia/Characters/Korrath_1_20_Zone_NPC_Register.md supplies the endpoints.
Offers follow Theia/Campaigns/Korrath_1_20_NPC_Dialogue_Scripts.md. Staging,
additional exchanges and individual levels are local gameplay adaptations.
The story checkout is only needed for the optional source parity test.
"""

RACE = 'korrath'
NOTES = [
    'Travellers have fixed stations. Optional endpoints and Sela remain working story assignments.',
    'The Three Markers, western cut, Lower Sanctuary and northern pass stand in for the caves, '
    'deep chambers and final sanctuary. Stonewatch uses the fortified eastern exit of Drom Kar.',
    'The supply crossing uses the western camp approach. Repairs, gathering, escorts and rituals '
    'use ordered checkpoints and conversations. There is no moving escort or changing bridge.',
    'Three separate packs stand in for timed waves. Mana hazards use a guardian encounter and '
    'checkpoints. The staged creatures use existing combat models and remain in the shared world.',
    'Varokh is confronted at the last encounter. His defeat leaves his fate open. '
    'The level 20 council ends this chain before the shared campaign.',
]

ALIASES = {
    'k1-tarek': 'k3-tarek', 'k2-tarek': 'k3-tarek',
    'k1-sela': 'k3-sela', 'k2-sela': 'k3-sela', 'k2-urodan': 'k1-urodan',
}

CONTACTS = {
    'k1-raska': ('Captain Raska', 5615, 2490, 'captain', True,
                 'Listen for the horns. One from the watch, two if the road is cut.'),
    'k1-tarek': ('Tarek Oss', 5590, 2500, 'scribe', False,
                 'My grandfather could tell which quarry a stone came from by the dust on his hands.'),
    'k1-sela': ('Sela', 5561, 2518, 'delegate', True,
                'Anyone can sit at this hearth. You can even disagree with me.'),
    'k1-vorun': ('Vorun, village provisioner', 5608, 2518, 'merchant', False,
                 'You learn to reckon in mouths when the snows come.'),
    'k1-miren': ('Miren', 5598, 2551, 'farmer', True,
                 'You can always tell my leading ewe. She walks as if she owns the road.'),
    'k1-eran': ('Eran', 5549, 2483, 'scribe', False,
                'I keep a rubbing of every stone. In my lifetime we have had to recut some twice.'),
    'k1-dema': ('Dema Stonehand', 5536, 2545, 'smith', True,
                'Look at the length of this handle. Its last owner must have stood a head above me.'),
    'k1-scout': ('Stranded scout', 5680, 2508, 'hunter', True,
                 'There were three of us at the bend.'),
    'k1-bow': ('Wounded archer', 5719, 2481, 'hunter', False,
               'I can stand if I put my weight on the bow.'),
    'k1-tracker': ('Missing tracker', 5747, 2460, 'hunter', True,
                   'I tied a piece of my sleeve to the last pine. Did you see it?'),
    'k1-warder': ('Trapped custodian', 5579, 2440, 'guard', False,
                  'Keep your voice down. The sound carries along the ridge.'),
    'k1-mender': ('Injured custodian', 5589, 2417, 'smith', True,
                  'Give me a little time. My fingers are still numb.'),
    'k2-tarek': ('Tarek Oss', 8332, 1448, 'scribe', False,
                 'Put your finds on the table in the order you found them. Even a gap tells us something.'),
    'k2-urodan': ('Urodan', 8314, 1484, 'noble', False,
                  'My teachers stood here once. I wonder how much of this place they saw.'),
    'k2-sela': ('Sela', 8278, 1506, 'delegate', True,
                'If you have come to listen, there is a seat beside me.'),
    'k2-marek': ('Marek', 8352, 1476, 'ranger', False,
                 'Mark the way out as you go in. The light changes everything up here.'),
    'k2-rathen': ('Engineer Rathen', 8280, 1450, 'smith', False,
                  'The timber shrank when it dried. We will need another brace before winter.'),
    'k2-dovra': ('Dovra', 8305, 1451, 'worker', True,
                 'My grandmother remembered this place by the sound of the stones underfoot.'),
    'k2-jorin': ('Jorin', 8246, 1461, 'worker', False,
                 'Leave a space between the carts. The load is heavy enough as it is.'),
    'k2-olan': ('Olan Vey', 8291, 1496, 'scribe', False,
                'Bring the broken pieces too. Even the edge of a letter helps.'),
    'k2-reader': ('Captive reader', 8315, 1373, 'scribe', True,
                  'I heard the lock turn just before dawn.'),
    'k2-copyist': ('Captive copyist', 8326, 1359, 'scribe', False,
                   'I know that handwriting. I have copied it a hundred times.'),
    'k2-surveyor': ('Lost surveyor', 8315, 1526, 'ranger', True,
                    'I could see the camp when I left. Then the mist came down.'),
    'k2-chain': ('Missing chain bearer', 8324, 1550, 'worker', False,
                 'The chain caught under a rock and took me down the slope with it.'),
}

# Separate encounters have distinct group IDs even when they share a model.
GROUPS = {
    80801: ('Ridge Predator', 5685, 2573, 'theia.foe.werewolf.2', False),
    80802: ('Trail Prowler', 5699, 2474, 'theia.foe.werewolf.2', False),
    80803: ('Watchtower Pack Leader', 5620, 2611, 'theia.foe.werewolf.4.boss', True),
    80804: ('Cave Lurker', 5562, 2408, 'theia.foe.werewolf.5', False),
    80805: ('Western Pack', 5478, 2530, 'theia.foe.werewolf.5', False),
    80806: ('Gully Pack', 5520, 2602, 'theia.foe.werewolf.5', False),
    80807: ('Boundary Pack', 5651, 2603, 'theia.foe.werewolf.5', False),
    80808: ('Ward Saboteur', 5730, 2419, 'theia.foe.troll.6', False),
    80809: ('Flock Ravager', 5470, 2595, 'theia.foe.werewolf.2', True),
    80810: ('Mine Watcher', 5488, 2468, 'theia.foe.golem.3', False),
    80811: ('Ridge Stalker', 5747, 2499, 'theia.foe.werewolf.4.boss', True),
    80812: ('West Post Prowler', 8215, 1427, 'theia.foe.werewolf.7', False),
    80813: ('East Post Prowler', 8428, 1412, 'theia.foe.werewolf.7', False),
    80814: ('Armed Supply Raider', 8219, 1506, 'theia.foe.troll.7', False),
    80815: ('Sanctuary Watcher', 8249, 1543, 'theia.foe.golem.9', False),
    80816: ('Militant Sealbreaker', 8454, 1475, 'theia.foe.troll.10', False),
    80817: ('Resonant Guardian', 8276, 1552, 'theia.foe.golem.10.boss', True),
    80818: ('Militant Gaoler', 8348, 1354, 'theia.foe.troll.12', False),
    80819: ('Cave Trail Hunter', 8408, 1529, 'theia.foe.werewolf.7', False),
    80820: ('Signal Ridge Marauder', 8186, 1423, 'theia.foe.troll.7', False),
    80821: ('Crossing Ambusher', 8158, 1519, 'theia.foe.troll.10', False),
    80822: ('Guardian of the Deep', 8335, 1576, 'theia.foe.werewolf.10.boss', True),
    80823: ('Militant Smuggler', 8458, 3983, 'theia.foe.troll.14', False),
    80824: ('Stonewatch Assailant', 8458, 3948, 'theia.foe.troll.15', False),
    80825: ('Militant Road Guard', 8239, 3734, 'theia.foe.troll.17', False),
    80826: ('Ritual Defender', 8181, 3738, 'theia.foe.troll.18', False),
    80827: ('Varokh', 8142, 3723, 'theia.foe.troll.20', True),
    80828: ('Caravan Interceptor', 8506, 4026, 'theia.foe.troll.15', False),
    80829: ('Sentinel of the Heights', 8286, 3746, 'theia.foe.giant.19', True),
}

QUESTS = [
    # First Highlands
    ('K1-01', "A Keeper's Duty", 1, True, 'k1-urodan', 'k1-urodan',
     "The Keeper asks us to guard what we inherit. Some of us tend the memorial stones. Miren tends a "
     "flock, and Raska keeps the roads safe. None of those duties is lesser than another. The ridge "
     "predators have moved close to the farms, and that is where your work begins.",
     [
         ('talk', 'k1-raska', 'Where does the watch need me?',
          'Past the apple trees. The defenders there have been on their feet since last night.'),
         ('visit', 5642, 2543, 'Check the farm boundary by the orchard'),
         ('kill', 80801, 6, 'Defeat six ridge predators beyond the farms'),
     ]),
    ('K1-02', 'The Missing Hunters', 2, True, 'k1-raska', 'k1-raska',
     "Three hunters missed their return. Their families have been asking at the watch post since "
     "morning. I have enough people to guard the village or search the slopes, not both. Follow their "
     "trail and bring whoever you find to safety.",
     [
         ('visit', 5644, 2512, 'Follow the broken trail east on Hunter road'),
         ('talk', 'k1-scout', 'The road behind me is clear. Can you walk?',
          'I can. The other two went round the bend to draw the pack away from me.'),
         ('kill', 80802, 3, 'Drive the prowlers off the eastern bend'),
         ('talk', 'k1-bow', 'Follow the scout home. Where is the tracker?',
          'Look uphill for a strip of red cloth. She doubled back to see if I was still breathing.'),
         ('talk', 'k1-tracker', 'Both hunters made it out. Come down with me.',
          'Thank the Keeper. Let me take the rear in case the pack circles back.'),
         ('visit', 5620, 2512, 'Lead the hunters back to the village'),
     ]),
    ('K1-03', 'The Vigil of Stones', 3, True, 'k1-urodan', 'k1-urodan',
     "Help prepare the offerings and tend the old markers. Eran has spent years keeping the names on "
     "our memorials legible. Our people honour the Keeper, but memory is work we do with our own hands."
     " Tonight we remember those who kept this valley safe, including those whose names few now "
     "recognise.",
     [
         ('talk', 'k1-eran', 'Help me gather heather for the vigil.',
          'Take three sprigs from the basket. Touch each to the stone before you lay it down.'),
         ('visit', 5531, 2480, 'Lay heather at the western marker'),
         ('visit', 5547, 2474, 'Clear the offering bowl at the high marker'),
         ('visit', 5563, 2478, 'Tend the eastern marker'),
         ('talk', 'k1-nadru', 'Join the vigil and speak the names.',
          'I remember my aunt. Her hands shook so hard she could barely write, yet she taught half the valley.'),
     ]),
    ('K1-04', 'The Broken Watch', 4, True, 'k1-raska', 'k1-tarek',
     "The old watchtower is overrun. We rely on its position to see what approaches the village, and "
     "the marker beside the road should still be intact. Clear the tower and examine the stone. Tarek "
     "will want to know whether the damage came from wildlife or something else.",
     [
         ('visit', 5593, 2564, 'Search the broken watchtower south of the farms'),
         ('kill', 80803, 1, 'Defeat the watchtower pack leader'),
         ('pickup', 5576, 2573, 'Scored marker chip', 'Take a chip bearing parallel tool cuts back to Tarek'),
     ]),
    ('K1-05', 'Voices of the Unbound', 4, True, 'k1-urodan', 'k1-urodan',
     "Listen to the Unbound speakers before you judge their claims. The Keeper's traditions have guided"
     " us through difficult ages, but repeating an oath is not the same as understanding it. Sela has "
     "asked questions that deserve an answer, whether I agree with her or not.",
     [
         ('talk', 'k1-sela', 'Why do you gather here?',
          'Varokh and I once asked why we were trusted to tend the stones but never told their history. '
          'He was a respected Keeper then. He says asking is pointless now. I still believe they can answer.'),
         ('either', 'k1-sela', [
             ('Do you think he damaged the watch?',
              'A cut in a stone tells you very little about the hand holding the tool. Let Tarek investigate.'),
             ('What would you ask of Urodan?',
              'Sit with us. Tell us what he knows. If he has forgotten the reason for a rule, let us look together.'),
         ]),
         ('talk', 'k1-eran', 'Do people question the vigil too?',
          'Every year. Someone asks whose names are missing, and every year the list grows more truthful.'),
     ]),
    ('K1-06', 'The Missing Custodians', 5, True, 'k1-tarek', 'k1-tarek',
     "Two custodians have not returned from the caves. They were examining the ward equipment, not "
     "looking for a fight. Find them and recover anything they were inspecting. I'd rather hear their "
     "own account than try to reconstruct their last movements from scattered belongings.",
     [
         ('visit', 5584, 2458, 'Look for signs of the custodians by the northern cut'),
         ('kill', 80804, 3, 'Clear the cave approach'),
         ('talk', 'k1-warder', 'Let me free your ankle.',
          'The other custodian went further up the road. The stone had been opened before we arrived.'),
         ('talk', 'k1-mender', 'Take my hand. What did they remove?',
          'A brace from the ward housing. I caught a glimpse of it under the scree before the creatures came.'),
         ('pickup', 5584, 2412, 'Loose ward brace', 'Recover the missing ward component'),
     ]),
    ('K1-07', 'When the Stones Fall', 6, True, 'k1-raska', 'k1-urodan',
     "The outer markers have failed. Nadru is helping the families reach safety, and the watch cannot "
     "protect every doorway at once. Keep the creatures away from the evacuation route while we restore"
     " the boundary. People first. We can examine the stones when the danger has passed.",
     [
         ('talk', 'k1-nadru', 'Which way are you taking the families?',
          'West to the foot of the stones. Keep the creatures beyond the last cottage.'),
         ('kill', 80805, 2, 'Break the first wave on Hunter road'),
         ('kill', 80806, 2, 'Break the second wave in the south-west gully'),
         ('kill', 80807, 2, 'Break the third wave on the farm side'),
         ('visit', 5584, 2581, 'Seat the brace at the southern boundary'),
     ]),
    ('K1-08', 'Beyond the Old Road', 6, True, 'k1-tarek', 'k1-tarek',
     "The saboteurs fled along the old road. We have enough evidence to follow them, but not enough to "
     "claim we know their purpose. Recover the missing components and secure the passage. If the trail "
     "leads into the uplands, we'll need to prepare properly.",
     [
         ('visit', 5584, 2412, 'Pick up the trail on the old highland road'),
         ('visit', 5664, 2430, 'Follow the tracks along Heatherway'),
         ('kill', 80808, 3, 'Stop the fleeing ward saboteurs'),
         ('visit', 5744, 2432, 'Recover the stolen fittings beside the road'),
         ('talk', 'k1-raska', 'Can the watch hold the road while we leave?',
          'We can hold it. Tell Tarek the first supply wagons will be ready when he is.'),
     ]),
    ('K1-S01', 'Highland Provisions', 1, False, 'k1-vorun', 'k1-vorun',
     "The stores need provisions. Borga has been feeding people who spend their days repairing the "
     "boundary, and the usual supplies won't stretch indefinitely. Gather enough for the next round of "
     "meals. A village can't live on speeches about duty.",
     [
         ('visit', 5619, 2529, 'Collect roots from the produce stall'),
         ('visit', 5637, 2552, 'Gather windfalls in the orchard'),
         ('talk', 'k1-borga', 'Will these stretch to another meal?',
          'They will if you give me the little ones for the pot. Take the good apples to Vorun for the watch.'),
     ]),
    ('K1-S02', "The Shepherd's Loss", 2, False, 'k1-miren', 'k1-miren',
     "My flock has scattered along the ridge. Raska has enough to worry about without sending the watch"
     " after every wandering animal. Bring the livestock back and deal with the pack leader. They're "
     "our livelihood, not just marks on a tally.",
     [
         ('visit', 5527, 2563, 'Find the stragglers below the smithy'),
         ('kill', 80809, 1, 'Drive off the pack leader stalking the flock'),
         ('visit', 5553, 2538, 'Guide the ewes back between the cottages'),
     ]),
    ('K1-S03', 'Names in Stone', 3, False, 'k1-eran', 'k1-eran',
     "Some names are fading from the memorial stones. Urodan speaks of the ancestors at the ceremony, "
     "but I know their names from families who still live here. Help restore the worn inscriptions. A "
     "memorial should remember ordinary lives as well as great deeds.",
     [
         ('talk', 'k1-nadru', 'Read the damaged name on this rubbing.',
          'That last mark is part of the name. See how the stroke turns up? My aunt taught me that hand.'),
         ('visit', 5533, 2480, 'Recut the worn letters on the western stone'),
         ('visit', 5561, 2479, 'Brush the dust out of the eastern inscription'),
     ]),
    ('K1-S04', 'The Forgotten Mine', 4, False, 'k1-dema', 'k1-dema',
     "Tools were left in the old mine. Rovan and I can manage with the equipment we have, but good "
     "working tools are expensive to replace. Clear the way and recover them. I'd rather put a sound "
     "old tool to work than commission a new one for no reason.",
     [
         ('talk', 'k1-rovan', 'Which tools did the miners leave behind?',
          'Two augers and a stone hammer with a split haft. Look just past the western ledge.'),
         ('kill', 80810, 3, 'Clear the old mine approach'),
         ('visit', 5497, 2474, 'Retrieve the augers and stone hammer'),
     ]),
    ('K1-S05', 'The Ridge Stalker', 5, False, 'k1-raska', 'k1-raska',
     "A ridge stalker is threatening the outer trails. Miren's animals aren't the only ones exposed. "
     "People use those paths to reach their homes. Deal with the creature, but don't confuse courage "
     "with refusing help if you need it.",
     [
         ('visit', 5713, 2482, 'Find the stalker’s prints at the eastern bend'),
         ('kill', 80811, 1, 'Hunt the Ridge Stalker'),
     ]),

    # Wardstone Uplands. Join Tarek where the previous quest ends.
    ('K2-01', 'Into the Forbidden Highlands', 6, True, 'k1-tarek', 'k2-tarek',
     "Stay with the supply party until we reach a defensible camp. Hedra has accounted for the "
     "provisions, and the expedition needs them intact. The uplands are unfamiliar territory to many of"
     " our people. We should arrive together rather than rely on finding each other later.",
     [
         ('visit', 5584, 2412, 'Muster the supply party at the head of Heatherway'),
         ('visit', 6384, 2495, 'Count the wagons at the first turning'),
         ('visit', 7584, 1833, 'Guide the expedition up the long climb'),
         ('visit', 8220, 1456, 'Bring the wagons onto Signal Ridge'),
         ('talk', 'k2-quartermaster', 'Where should we pitch camp?',
          'South of the council tent. Leave room for the wagons to pass between the two signal towers.'),
         ('visit', 8333, 1478, 'Set the first tent lines in Forward Camp'),
     ]),
    ('K2-02', 'The Silent Outposts', 7, True, 'k2-tarek', 'k2-quartermaster',
     "Clear the two watch posts and relight their signals. Rathen will be able to assess what repairs "
     "are needed once the approaches are safe. Recover any surviving records as well. Knowing when the "
     "posts fell may tell us something about what happened here.",
     [
         ('kill', 80812, 2, 'Reclaim the western watch post'),
         ('visit', 8256, 1446, 'Light the western brazier'),
         ('kill', 80813, 2, 'Reclaim the eastern watch post'),
         ('visit', 8384, 1452, 'Light the eastern brazier'),
         ('talk', 'k2-rathen', 'Can we salvage the watch records?',
          'Here, the last two rolls survived. Both watches went silent before the relief crews were due.'),
     ]),
    ('K2-03', 'Ambush at the Crossing', 8, True, 'k2-quartermaster', 'k2-tarek',
     "The crossing is under attack. Every crate on that route represents food, tools or supplies "
     "someone at camp is waiting for. Protect the shipment and stop the armed party taking it. Tarek "
     "can investigate their purpose after we know the crew is safe.",
     [
         ('talk', 'k2-jorin', 'Where did the wagons stop?',
          'Below the western signal. The armed party let the empty carts through and went straight for the tools.'),
         ('visit', 8201, 1488, 'Find the supply wagons at the western crossing'),
         ('kill', 80814, 4, 'Repel the armed raiders threatening the crew'),
         ('visit', 8220, 1456, 'Guide the shipment to the camp approach'),
     ]),
    ('K2-04', 'The Sanctuary Below', 9, True, 'k2-tarek', 'k2-tarek',
     "The sanctuary may hold older accounts than those Urodan learned from his teachers. Olan Vey can "
     "help compare the inscriptions when they're recovered, but first we must secure the approach. "
     "Preserve what remains. A fragment can be valuable even when it doesn't answer the question we "
     "brought with us.",
     [
         ('visit', 8261, 1472, 'Follow the Quiet approach under the first arch'),
         ('kill', 80815, 3, 'Clear the lower ruins of hostile guardians'),
         ('visit', 8270, 1504, 'Trace the first inscription beside the quartz'),
         ('visit', 8288, 1507, 'Trace the broken lines on the second stone'),
         ('talk', 'k2-olan', 'What do the inscriptions say?',
          'The word repeated here means shelter. Our ancestors believed there was something they had to contain.'),
     ]),
    ('K2-05', 'The Other Teaching', 9, True, 'k2-tarek', 'k2-tarek',
     "Urodan asked us to hear the other teaching without turning the gathering into a confrontation. "
     "Sela's willingness to speak peacefully deserves the same respect we ask of her. Obtain a copy of "
     "the account so we can compare it with the records we already have.",
     [
         ('talk', 'k2-urodan', 'What would you have me ask the gathering?',
          'Ask what they believe we have lost. Give them the time I should have given them myself.'),
         ('visit', 8279, 1502, 'Take a place at the peaceful gathering'),
         ('either', 'k2-sela', [
             ('What does the other teaching promise?',
              'That our inheritance was taken from us. Varokh thinks breaking the seals will return it. '
              'I want to know what happened before anyone touches those stones.'),
             ('Would you break a seal to learn the truth?',
              'I still want the truth. I will never endanger our neighbours to obtain it. '
              'Varokh has chosen his path. Others here share my doubts.'),
         ]),
         ('talk', 'k2-sela', 'May Tarek compare your account with the inscriptions?',
          'Take my copy. Leave the margins as they are. Some of the questions there came from my children.'),
     ]),
    ('K2-06', 'The Broken Seal', 10, True, 'k2-tarek', 'k2-tarek',
     "Armed followers are dismantling a seal. We have heard Varokh's claims, but we still need to "
     "understand what these devices actually do. Stop the rite before the people nearby pay for an "
     "experiment they did not agree to.",
     [
         ('visit', 8420, 1456, 'Trace the failing seal beyond the eastern signal'),
         ('kill', 80816, 4, 'Stop the armed sealbreakers'),
         ('visit', 8442, 1469, 'Disconnect the outer device'),
         ('visit', 8431, 1475, 'Release the tension on the inner device'),
         ('talk', 'k2-rathen', 'I disconnected the outer housing before releasing the inner one.',
          'Something was drawing power through both housings. Listen. You can still hear it in the rock.'),
     ]),
    ('K2-07', 'Echoes of the Schism', 11, True, 'k2-tarek', 'k2-tarek',
     "The deeper chambers are unstable. The schism with the Vorrath belongs to our ancestors' history, "
     "and we have inherited competing explanations for it. I want the account in these chambers, not a "
     "version that merely makes our own people look wise. Recover it without ignoring the warnings that"
     " kept others away.",
     [
         ('visit', 8289, 1516, 'Locate a quiet interval in the eastern crystal pulses'),
         ('visit', 8264, 1508, 'Pass the western quartz before the next surge'),
         ('kill', 80817, 1, 'Quell the resonant guardian below the sanctuary'),
         ('talk', 'k2-olan', 'Did the catastrophe cause the break with the Vorrath?',
          'The amplification of divine power cost lives. It deepened the schism. '
          'These lines leave other grievances unresolved. Read the whole account.'),
         ('pickup', 8279, 1494, 'Account of the catastrophe', 'Retrieve the unabridged catastrophe account'),
     ]),
    ('K2-08', 'The Price of Revelation', 12, True, 'k2-tarek', 'k2-urodan',
     "The scholars are being held at the outpost. Olan's work has shown how much the interpretation "
     "depends on having the complete account. Free the captives and recover the altered records. We "
     "need the people who can explain them as much as we need the pages themselves.",
     [
         ('visit', 8320, 1392, 'Reach the northern outpost'),
         ('kill', 80818, 3, 'Overcome the militant gaolers'),
         ('talk', 'k2-reader', 'The gate is free. Where are the missing lines?',
          'Someone struck the deaths from the copy. What remains is genuine, even the promise of power.'),
         ('talk', 'k2-copyist', 'Can you bring the altered pages out?',
          'Here. The corrections arrived with supplies from outside the expedition. Nobody signed them.'),
         ('talk', 'k2-tarek', 'Compare the altered record against the original.',
          'Varokh has help. Whoever sent this knew exactly which lines to omit. '
          'Take both versions to Urodan, then follow the Wardstone Descent south to Drom Kar.'),
     ]),
    ('K2-S01', 'The Lost Surveyors', 6, False, 'k2-marek', 'k2-marek',
     "Our surveyors missed their check-in. They know the uplands well enough that I don't dismiss an "
     "overdue report as ordinary carelessness. Find them and escort them safely back. The rest of the "
     "survey can wait.",
     [
         ('talk', 'k2-surveyor', 'Did your partner reach the road?',
          'Look downhill. The chain dragged him past the last tent before I could get a grip on it.'),
         ('talk', 'k2-chain', 'Leave the chain and take my arm.',
          'Easy on the shoulder. I can walk once we get back to the path.'),
         ('visit', 8320, 1490, 'Escort the survey party up the expedition road'),
     ]),
    ('K2-S02', 'Teeth of the Mountain', 7, False, 'k2-marek', 'k2-marek',
     "Predators are moving toward the camp. Belka has people coming and going for meals, and the supply"
     " crews cannot keep watch while they carry loads. Thin the dangerous animals along the cave trail "
     "so the camp can function without constant interruptions.",
     [
         ('visit', 8365, 1472, 'Look for fresh spoor beyond the camp well'),
         ('kill', 80819, 4, 'Thin the predators on the cave trail'),
     ]),
    ('K2-S03', "The Watcher's Burden", 8, False, 'k2-rathen', 'k2-rathen',
     "We need the old watch post repaired. A working signal gives the expedition warning that no runner"
     " could deliver as quickly. Hold the site while we finish the work. I want the next crew to find a"
     " sound structure, not merely a light balanced on damaged stone.",
     [
         ('visit', 8251, 1440, 'Set the brace at the western post'),
         ('kill', 80820, 3, 'Hold the ridge while the engineers work'),
         ('visit', 8256, 1446, 'Test the repaired signal'),
     ]),
    ('K2-S04', 'Relics of the First Exile', 9, False, 'k2-dovra', 'k2-dovra',
     "My family left possessions in those ruins. They aren't relics of great power or treasures worth "
     "fighting over. They are things ordinary people once carried and used. If you can reach them "
     "safely, I'd like to see them brought home.",
     [
         ('visit', 8261, 1488, 'Find the remnants of a family hearth'),
         ('visit', 8280, 1509, 'Gather the two small clay cups'),
         ('talk', 'k2-olan', 'Is this a family mark on the base?',
          'A maker’s mark. Dovra draws the same shape on her work. She will want to see these.'),
     ]),
    ('K2-S05', 'The Broken Bridge', 10, False, 'k2-jorin', 'k2-jorin',
     "The bridge needs materials and protection for the crew. Hedra can account for what we've ordered,"
     " but a ledger cannot hold a damaged crossing together. Help us secure the work so the supply "
     "party can use it safely.",
     [
         ('talk', 'k2-quartermaster', 'I need the planks Jorin ordered.',
          'Take the ones with the blue stripe. The rest will split as soon as you drive a spike through them.'),
         ('visit', 8201, 1488, 'Deliver the timbers at the crossing'),
         ('kill', 80821, 3, 'Protect the bridge crew from ambushers'),
         ('visit', 8184, 1508, 'Check the supports on the far approach'),
     ]),
    ('K2-S06', 'Guardian of the Deep', 11, False, 'k2-olan', 'k2-olan',
     "A dangerous creature has claimed the deep cavern. Our surveys cannot continue while the approach "
     "remains unsafe. I would prefer to observe it from a distance, but we must address the threat "
     "before more crews enter. Don't underestimate an animal because it knows nothing of our quarrels.",
     [
         ('visit', 8320, 1556, 'Examine the tracks at the deep cavern approach'),
         ('kill', 80822, 1, 'Defeat the Guardian of the Deep'),
     ]),

    # Drom Kar and the Chronicle Basin
    ('K3-01', 'A City Divided', 12, True, 'k3-dromak', 'k3-dromak',
     "I have heard the reports from Urodan and Tarek. Drom Kar endured the Divine War. It must also "
     "endure disagreement among its own people. Sela's followers have a right to speak, and the "
     "militants have no right to harm their neighbours. Help Varka's watch protect the civilians while "
     "the council considers the evidence.",
     [
         ('talk', 'k3-varka', 'Where can I help the watch?',
          'Keep a clear way across the commons. Anyone who wants to leave the gathering must be able to do so.'),
         ('talk', 'k3-ranek', 'Can the speakers move back from the road?',
          'They can if the watch will give us room to stand. Half of us have children here.'),
         ('talk', 'k3-sela', 'The watch will keep the crossing open.',
          'I will keep the families together. Varokh once stood beside me here. I wish I could reach him now.'),
         ('visit', 8136, 3931, 'Lead families across the Upper Commons'),
         ('talk', 'k3-morden', 'Can the last families pass safely?',
          'All the way down. I have someone at each turning to point them towards the lower terraces.'),
     ]),
    ('K3-02', "The Keeper's Oath", 13, True, 'k3-urodan', 'k3-dromak',
     "Bring the evidence before the council and join the oath. The Keeper's traditions ask us to "
     "protect what we inherit, and I have come to understand that this includes explaining it. Let "
     "Dromak hear what our words have cost us, and let our actions show what those words should mean.",
     [
         ('talk', 'k3-tarek', 'Lay the two records side by side for the council.',
          'The lines match until the account of the deaths. Every cut has been made with care.'),
         ('visit', 8208, 3874, 'Present the two accounts in the council hall'),
         ('visit', 8280, 3874, 'Stand between the four stones in the Hall of the Oath'),
         ('either', 'k3-urodan', [
             ('I will keep the wards and tell their history.',
              'Then hold me to that duty as well. We swore it together.'),
             ('I will seek the truth and guard my neighbours.',
              'Both belong in the oath. Let the council hear what you have promised.'),
         ]),
     ]),
    ('K3-03', 'The Hidden Hand', 14, True, 'k3-dromak', 'k3-dromak',
     "The militants are receiving supplies from an unknown source. Someone is enabling a conflict "
     "within our own community, but I will not name an enemy before we have evidence. Intercept the "
     "shipment and preserve the correspondence so the council can judge what it actually establishes.",
     [
         ('talk', 'k3-tovrek', 'Which loads escaped the tally?',
          'A wagon went east empty and came back heavy enough to crack an axle. No seal on the cargo.'),
         ('visit', 8436, 3968, 'Trace the wagon through the eastern gate'),
         ('kill', 80823, 3, 'Intercept the militant smugglers'),
         ('pickup', 8470, 3987, 'Unsigned correspondence', 'Preserve the letters from the unknown supplier'),
     ]),
    ('K3-04', 'The Siege of Stonewatch', 15, True, 'k3-varka', 'k3-varka',
     "Stonewatch stands between the militants and the sanctuary road. Families and supply crews depend "
     "on that route remaining open. Hold the fort until the attack breaks. Whatever our people believe,"
     " they deserve to travel without fear of armed coercion.",
     [
         ('talk', 'k3-keldra', 'Where are the defenders falling back?',
          'Inside the eastern gate. Our last crew is bringing the injured down the road.'),
         ('visit', 8424, 3968, 'Take position at the Stonewatch gate'),
         ('kill', 80824, 5, 'Break the assault on Stonewatch'),
         ('visit', 8378, 3968, 'Hold the inner approach for the wounded'),
     ]),
    ('K3-05', "The Founders' Warning", 16, True, 'k3-urodan', 'k3-dromak',
     "The council has granted access to the old archive. Nera has cared for records that few outside "
     "the custodians have read. I once believed keeping such knowledge safe was enough. Varokh's "
     "choices have shown me how dangerous an unexplained restriction can become. Recover the founders’ "
     "warning safely.",
     [
         ('talk', 'k3-nera', 'The council has opened the archive.',
          'Oldren guards the originals behind the reading room. Ask for the warning kept with the earliest oath.'),
         ('talk', 'k3-oldren', 'Show me the first copy of the oath.',
          'Read the page facing it. The founders wrote down what happened when divine power was amplified.'),
         ('talk', 'k3-tarek', 'What were the safeguards intended to do?',
          'Contain another surge. Nobody had to forfeit an inheritance. The charge was to protect lives.'),
         ('pickup', 8136, 3874, 'The founders’ warning', 'Collect the complete warning in the reading room'),
     ]),
    ('K3-06', 'The Road to Unbinding', 18, True, 'k3-dromak', 'k3-varka',
     "The final rite is being prepared. Urodan has brought us the founders' warning, and we cannot "
     "ignore what it describes simply because our ancestors left questions unanswered. Help the "
     "expedition secure the sanctuary approach. We must prevent the danger without treating every "
     "peaceful reformer as our enemy.",
     [
         ('talk', 'k3-sela', 'Will the peaceful gathering leave the north road clear?',
          'Yes. Tell Varokh he still has time to listen. We can show him the records now.'),
         ('talk', 'k3-rusk', 'Which gate leads to the sanctuary?',
          'North, along the old descent. Armed guards have blocked the far side.'),
         ('visit', 8208, 3740, 'Reach the north end of Sanctuary road'),
         ('kill', 80825, 4, 'Break the militant roadblock'),
         ('visit', 8208, 3696, 'Open the pass to the expedition'),
     ]),
    ('K3-07', 'The Rite Reborn', 19, True, 'k3-varka', 'k3-urodan',
     "Reach the ritual chamber. We have tried to contain the danger before it reached this point, but "
     "Varokh's armed defenders now stand between us and the failing conduits. Defeat them and stop the "
     "rite. The people outside the sanctuary are depending on us.",
     [
         ('talk', 'k3-rusk', 'Has Varokh answered our warning?',
          'He shouted back that he had carried our oaths as faithfully as Urodan. '
          'He will not wait another generation for permission to know what was taken from us.'),
         ('visit', 8208, 3740, 'Enter the northern sanctuary approach'),
         ('kill', 80826, 3, 'Break through the armed ritual defenders'),
         ('kill', 80827, 1, 'Confront Varokh with the warning and defeat him'),
         ('visit', 8154, 3720, 'Disconnect the first conduit'),
         ('visit', 8170, 3707, 'Disable the second conduit'),
         ('visit', 8208, 3696, 'Stabilise the resonance and end the rite'),
     ]),
    ('K3-08', 'The Weight of the Ancestors', 20, True, 'k3-urodan', 'k3-dromak',
     "Present the records to Dromak. I have spent much of my life teaching our people to preserve the "
     "old safeguards, and I must now explain why I believe they remain necessary. Let the council hear "
     "the complete account, including the questions we once left unanswered.",
     [
         ('talk', 'k3-nera', 'Return the account and the founders’ warning.',
          'I will make a public copy. Both versions of the account will be preserved, with the omissions marked.'),
         ('talk', 'k3-sela', 'Will you bring the gathering to hear the evidence?',
          'We will come. I want the children who wrote in those margins to hear the answers for themselves.'),
         ('talk', 'k3-urodan', 'Tell the council what you would change.',
          'I should have listened when Varokh first asked. He should have listened when we found the warning. '
          'We owe our people an account that tells them both.'),
         ('talk', 'k3-dromak', 'Present the unabridged account to the council.',
          'We will keep the protections that are needed, and teach our children why we keep them. '
          'No one should have to break a stone to learn why it stands.'),
     ]),
    ('K3-S01', 'The Families Left Behind', 12, False, 'k3-mavra', 'k3-mavra',
     "People are trapped between the fighting. I have space for them on the lower terraces, but shelter"
     " is no use if families cannot reach it. Help them get clear of the danger. I don't ask which side"
     " of the argument they belong to.",
     [
         ('talk', 'k3-edda', 'Which families still need shelter?',
          'Two with young children and a grandfather who needs help on the turns. We can leave now.'),
         ('visit', 8092, 3931, 'Gather the last families at the west turn'),
         ('visit', 8092, 3968, 'Lead the families across Stonewatch road'),
         ('visit', 8092, 4023, 'Bring the families to shelter on the lower circuit'),
     ]),
    ('K3-S02', "The Elder's Trial", 14, False, 'k3-ordan', 'k3-ordan',
     "The old trial tests endurance, judgement and respect for the mountain. Some think strength means "
     "refusing to stop. I have watched enough young people exhaust themselves to know better. Walk the "
     "trial with care. The Keeper's traditions value what survives, not merely what impresses.",
     [
         ('visit', 8340, 3922, 'Take the first stone on the right'),
         ('visit', 8332, 3914, 'Cross to the left of the second stone'),
         ('visit', 8340, 3906, 'Climb back to the right'),
         ('visit', 8332, 3898, 'Pass the fourth stone on the left'),
         ('visit', 8340, 3890, 'Turn right above the fifth stone'),
         ('visit', 8332, 3882, 'Round the final stone'),
         ('visit', 8324, 3874, 'Recover your breath on Council Ascent'),
     ]),
    ('K3-S03', 'Supplies for the Watch', 15, False, 'k3-keldra', 'k3-keldra',
     "The watch needs supplies. Varka's defenders cannot hold the fort on determination alone, and the "
     "caravan crews are taking the same risks as everyone else on that road. Protect the shipment until"
     " it reaches the fort.",
     [
         ('talk', 'k3-marl', 'Is the caravan ready?',
          'The last harness is buckled. Keep the road open and I can get the whole train to the fort.'),
         ('visit', 8436, 3968, 'Guide the wagons through the eastern gate'),
         ('kill', 80828, 3, 'Protect the caravan from interceptors'),
         ('visit', 8422, 3968, 'Bring the supplies to the Stonewatch defenders'),
     ]),
    ('K3-S04', 'The Divided Household', 17, False, 'k3-korin', 'k3-vessa',
     "We cannot agree about the Unbound Path. Vessa and I have argued until even ordinary meals feel "
     "like council hearings. I don't expect you to settle what every Korrath should believe. Help us "
     "hear each other without making our quarrel worse.",
     [
         ('talk', 'k3-vessa', 'What do you wish Korin understood?',
          'I want our children to ask questions without having their loyalty weighed each time they speak.'),
         ('either', 'k3-korin', [
             ('Could you listen to one question over supper?',
              'I could do that. Ask Vessa to bring the children. I will set the table.'),
             ('What do you hope the children will remember?',
              'That we could disagree and still eat together. Tell Vessa there is a place for everyone tonight.'),
         ]),
     ]),
    ('K3-S05', 'Sentinel of the Heights', 19, False, 'k3-varka', 'k3-varka',
     "A sentinel is threatening the high pass. Tovrek has travellers asking whether the route is safe, "
     "and I cannot give them an answer I know to be false. Deal with the threat before more people are "
     "hurt. The watch will be able to assess the route afterward.",
     [
         ('talk', 'k3-tovrek', 'Where did the travellers see the sentinel?',
          'Above the north gate, on the eastern shoulder. The last party came back without its packs.'),
         ('visit', 8208, 3740, 'Inspect the high pass from the north gate'),
         ('kill', 80829, 1, 'Subdue the Sentinel of the Heights'),
     ]),
]
