"""Local travelling companions and retryable decisions for the continent.

Escorts use independent contacts so the server can remember their destination
for each journal without moving a campaign giver or blocking another route.
"""
from covenant_campaign import add_choice
from covenant_wardrobe import resident_appearance


# A wrong answer returns a hint, without the objective's interaction event.
DECISIONS = {
    ('dw-keldrin', 'Hold the lever while I clear the grate.'): (
        'Open the tramway drain from the dry side',
        ('I’ll get into the channel and pull the grate free.',
         'Water goes through that opening faster than you can swim. Get a hand on the lever up here.')),
    ('ae-crossing', 'Stand beside Talan and leave the forest path open.'): (
        'Choose where to stand as the mother approaches',
        ('I’ll keep watch between the cubs and the forest.',
         'That would cut off her way home. We’ve made that mistake once already. Come back to my side.')),
    ('k2-rathen', 'I disconnected the outer housing before releasing the inner one.'): (
        'Tell Rathen how you isolated the seal',
        ('I released the inner housing with the outer device still attached.',
         'Then we would still hear the second note. Think back to the first housing you reached.')),
}

# Key, name, Sidekick, home, destination, destination label, title, offer, local tip.
# The local tip works at either end of the journey, including after a reload.
GUIDES = (
    ('bread-run', 'Yrsa Ovenhand', ('dwarf', 'cook', True), (8002,6299), (8002,6222),
     'Karvek market scales', 'The Miners’ Loaf',
     'Look at the heel of this loaf. Two knife cuts for the late shift. Walk north with me to the market scales before the first shift buys the lot.',
     'Where does the bread come from?',
     'A baker down on the treaty road takes our iron in trade. Last winter she sent the first wagon back with a stove for us as well.'),
    ('ward-round', 'Keeper Orrek', ('korrath', 'guard', False), (5582,2574), (5582,2488),
     'The foot of Memorial Rise', 'A Name for Each Door',
     'I’m walking the old road north from the farms. Stay close enough to hear me call the names. At Memorial Rise we’ll know which families still need a runner.',
     'Why count the doors by name?',
     'A house can be empty while its family is still up on the ridge. Ask for a name and a neighbour will tell you where they went.'),
    ('ridge-litter', 'Ithra Reed', ('aelari', 'healer', True), (7740,11692), (7619,11692),
     'Ridgewatch relief post', 'Room for Two Bearers',
     'We turn a litter sideways at the game hall when the pack road fills up. Come west with me and keep the other side clear until we reach the relief post.',
     'How do you carry someone down the slate?',
     'We put the taller bearer downhill and take a short step at a time. A shoulder under the crossbar will keep the patient level.'),
    ('tide-bell', 'Pilot Annet Reef', ('human', 'sailor', True), (13003,8514), (13129,8514),
     'Tidehold harbour steps', 'Before the Flood Tide',
     'The last boat in today carries a delegation and six barrels of live oysters. Walk east with me down the avenue. I need a second pair of eyes on the landing.',
     'Which channel do the fishing boats take?',
     'They come in under the light and tie up on the inside. The great ships need deep water even when the tide is running in.'),
)


def install(zone, ground, journal, plan, marks, speakers):
    for index,(slug,name,style,start,end,stop,title,offer,question,answer) in enumerate(GUIDES):
        race,role,female = style
        npc = 'theia.people.'+slug
        qid = 'theia.covenant.'+slug
        sid = qid+'.walk'
        destination = 651000+index
        if slug in marks:
            raise ValueError('Duplicate guide '+slug)
        presentation = dict(appearance=resident_appearance(race,slug,name,role,female))
        if race!='human':
            presentation['stature'] = 'dwarven' if race=='dwarf' else race
        yaw = 0 if end[1]<start[1] else (90 if end[0]<start[0] else 270)
        marker = dict(id=650000+index,kind='npc',definition=npc,name=name,npc=presentation,
                      position=ground.feet(*start),radius_metres=1.,yaw_degrees=yaw)
        marks[slug] = marker
        zone['markers'].extend([marker,dict(id=destination,kind='quest',name=stop,
            position=ground.feet(*end),radius_metres=1.,yaw_degrees=0.)])
        node = dict(id=npc+'.welcome',text=offer,choices=[])
        contact = dict(schema=1,id=npc+'.dialogue',npc=npc,name=name,start=node['id'],nodes=[node])
        add_choice(contact,npc+'.life',question,answer,None)
        speakers.append(contact)
        objective = dict(kind='follow_npc',id=qid+'.arrive',npc=npc,
            label=f'Walk with {name} to {stop}',
            travel=dict(destination=destination,max_distance_metres=10,
                        speed_millimetres_per_second=3500))
        journal.append(dict(id=qid,version=1,title=title,description=offer,giver=npc,turn_in=npc,
            experience=50,prerequisites=[],start_stage=sid,repeat_policy='once',credit_scope='character',
            stages=[dict(id=sid,objectives=[objective],completion=dict(kind='all'),next=None)]))
        plan['local'].append(qid)
