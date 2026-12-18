"""Local, optional errands for the six shared districts.

These are original incidents on the public streets. They have no campaign
references, grant no access and make no claims about the later story. The
ordinary homeland compiler owns dialogue, map pins, loot and enemy credit.
"""

from covenant_continent import SITES


def _point(site, east, south):
    x, z = SITES[site]
    return x + east, z + south


# South verge of Pillar Road, west of the civilian lane. Only this spider
# counts. Its short patrol stays clear of the normal approach to the shelter.
GROUPS = {
    84001: ('Trace spinner', *_point('S7', -126, 11), 'theia.foe.spider.18', False),
}


# Local ID, title, giver, turn-in, offer, ordered steps. Keep ground pickups
# last so that the hand-in consumes the object the player just recovered.
QUESTS = [
    ('s3.third-copy', 'The Third Copy', 's3-tally', 's3-drover',
     'The basin owes a drover a full load of copper. Two of my three slips say he '
     'already took it. Ask the Wheelwright which wagon he actually drove before '
     'we charge him for a second load.', [
         ('talk', 's3-axle', 'Which wagon did you mend for the drover?',
          'The one with the split nave. I wrapped it in iron myself. He went home '
          'empty, walking beside the team. Try the tram aisle between the two rows '
          'of ore carts. That was as far as his copper got.'),
         ('visit', *_point('S3', -37, -19), 'Check the ore carts below the Winding Yard'),
         ('talk', 's3-brake', 'Why did the copper stop at the winding wheels?',
          'I heard the axle crack and rang for a spare wagon. The apprentices at Copper '
          'Court put the lot in the warehouse instead. I tucked the third copy under '
          'the hitch across from the grain sacks. Give it to the drover. He can draw '
          'his load with that.'),
         ('pickup', *_point('S3', 41, -21), 'Copper Freight Slip',
          'Recover the third slip by the warehouse hitches'),
     ]),
    ('s4.blue-thread', 'A Hem of Blue', 's4-shelter', 's4-roll',
     'A woman at the Return Tent is looking for the apron her brother wore at '
     'the works. She sewed a blue hem on it every year he outgrew it. Help us '
     'return what we can without taking his name off the roll.', [
         ('talk', 's4-spotter', 'Did anyone bring clothing out past the lookout?',
          'A basket came down when the stone fell. I took it through the west gap '
          'and left it by the wagon. By morning someone had hung the lot out to dry.'),
         ('visit', *_point('S4', -43, 11), 'Follow the west lane past the recovery wagon'),
         ('either', 's4-aid', [
             ('Did you see the apron with the blue hem?',
              'Three rows of it, the last a little crooked. I folded it under the '
              'grain sack nearest the west turn. Take it to the Roll Keeper.'),
             ('Who washed the clothes from the basket?',
              'I did. There was so much grit in that apron I wore through my brush. '
              'Look under the grain sack at the west turn. The Roll Keeper knows '
              'which family to call.'),
         ]),
         ('pickup', *_point('S4', -39, 32), 'Apron with Three Blue Hems',
          'Collect the folded apron at the west turn of the Recovery Yard'),
     ]),
    ('s5.last-light', 'When the Ridge Disappears', 's5-registrar', 's5-warden',
     'The children at Last Light can point out the winter trail from the tents. '
     'Yesterday a veteran guide walked right past it. Trace the bend above camp '
     'and help the Ridge Warden give directions that work in a whiteout.', [
         ('talk', 's5-guide', 'Where did you lose the trail?',
          'Right at the first bend. The low stones vanish together under snow. '
          'I counted my steps to the old court, like my mother taught me. '
          'Try it from the bend and ask the surveyor what I missed.'),
         ('visit', *_point('S5', 22, -20), 'Start at the bend above the survey tents'),
         ('either', 's5-surveyor', [
             ('Mark the turn with a pole above the drift line.',
              'A tall one with an arm pointing back to camp. I can cut it to the '
              'height of last winter’s drift. Check the far bend for the return leg.'),
             ('Run a hand line back to the tents.',
              'A knot for every turn. I could find my way home in mittens. Check '
              'the far bend for the return leg before you report to the warden.'),
         ]),
         ('visit', *_point('S5', 64, -17), 'Trace the return bend east of the old court'),
     ]),
    ('s6.two-names', 'A Seat for Both Names', 's6-reader', 's6-post',
     'One account from the Empty Court is signed Iven and another Ivren. '
     'Each winter a family sends flowers for that seat. Find out what we can '
     'ask in the next coast dispatch before anyone tidies up the spelling.', [
         ('talk', 's6-copy', 'Were the two accounts copied from the same sheet?',
          'Separate sheets, separate hands. Both mention a bench at the far end. '
          'Stand between the rows in the Empty Court and see how many people '
          'might say they sat at the end.'),
         ('visit', *_point('S6', 39, 40), 'Stand between the two ranks of benches in the Empty Court'),
         ('talk', 's6-keeper', 'Where do the flowers go?',
          'On opposite benches. One winter the senders arrived together and '
          'shared the walk home. I never thought to ask them how they were kin.'),
         ('either', 's6-copy', [
             ('Send each family a copy of its own signature to check.',
              'I can trace those without copying a word of either account. The '
              'courier can take two folded notes in the same bag.'),
             ('Ask both families to a reading at Copyists’ Green.',
              'I’ll leave the names as written until we hear them spoken. The '
              'courier can carry the invitations on the next coast run.'),
         ]),
     ]),
    ('s7.reins', 'What Held the Horses', 's7-steward', 's7-convoy',
     'A team bolted on Pillar Road and the families here are afraid to use the '
     'west lane. The driver swears the cart pulled backwards. Ask the Stable '
     'Keeper what turned up on the harness. Come ready for a fight.', [
         ('talk', 's7-hay', 'What was caught in the traces?',
          'Silk as thick as a bootlace. The crew on Cartwright’s Row had to saw it '
          'off the wheel. Our observer was taking readings when the horses ran.'),
         ('talk', 's7-recorder', 'Did you see what spun that silk?',
          'A great spider, dragging a length of harness into the grass south of '
          'Pillar Road. Follow the road west past the shelter lane. Mind the ditch '
          'and give that thing room to turn.'),
         ('kill', 84001, 1, 'Slay the trace spinner on the south verge of Pillar Road'),
         ('visit', *_point('S7', -60, 29), 'Check the west turn into the civilian lane on your way back'),
     ]),
    ('s8.broth', 'Broth for the Late Watch', 's8-kitchen', 's8-scribe',
     'Last night two runners went looking for each other on the lantern round. '
     'Both came back hungry. Walk the route the Lantern School teaches and help '
     'the Station Scribe settle on a meeting point for the late watch.', [
         ('talk', 's8-observer', 'Where does the late watch start?',
          'Take the western post first. Stay under the canopy and follow the '
          'lamps around the north side. Ask the scout where a runner carrying '
          'a pot in both hands might lose the lights.'),
         ('visit', *_point('S8', -29, -18), 'Find the western lantern post'),
         ('visit', *_point('S8', 0, -34), 'Follow the north arc of the lantern round'),
         ('visit', *_point('S8', 20, -34), 'Reach the ring of lights in Lantern Glade'),
         ('either', 's8-scout', [
             ('Have the watches meet here in the glade.',
              'A light on either side of the path. Even with steam in my eyes I '
              'could find that. Ask the scribe to mark it on both copies.'),
             ('Keep the pot at the west post until both runners arrive.',
              'That saves a long walk with a hot pot, and the broth might even '
              'stay warm. Tell the scribe to give both watches the same starting bell.'),
         ]),
     ]),
]


def install(journal, contacts, plan, goals):
    """Use the shared compiler, keeping local work off all four story routes."""
    for key, title, start, end, description, steps in QUESTS:
        qid = f'theia.covenant.{key}'
        stages = []
        for index, op in enumerate(steps, 1):
            sid = f'{qid}.s{index}'
            if stages:
                stages[-1]['next'] = sid
            completion = dict(kind='at_least', count=1) if op[0] == 'either' else dict(kind='all')
            stages.append(dict(id=sid, objectives=goals(qid, f'{qid}.o{index}', op),
                               completion=completion, next=None))
        journal.append(dict(
            id=qid, version=2 if key == 's4.blue-thread' else 1, title=title, description=description,
            giver=contacts[start]['npc'], turn_in=contacts[end]['npc'],
            prerequisites=[], experience=75, stages=stages, start_stage=stages[0]['id'],
            repeat_policy='once', credit_scope='character'))
        plan['local'].append(qid)
