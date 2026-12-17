"""Small staffed stops in the long gaps between the new Covenant settlements."""
from covenant_campaign import add_choice
from covenant_wardrobe import resident_appearance
from covenant_streets import shift

# Surveyed flat shoulders. The positive local Z axis points away from traffic.
# The mail relay in S6 is an incidental encounter on the only approach road.
STOPS = {
    'D2': (9179.13,5556.84,8.64,'The Spare Shoe','Fenni Ninepins','dwarf','smith',True,
           'Spare wheels and cold iron on the Anvil Road.', 'Which wheel gives out first?',
           'The downhill one. A loose pin sings when you turn. Listen for it on the descent into Karvek.',
           ('workbench','grindstone','orecart','firewood','ore')),
    'K1': (6470.35,2567.13,177.67,'The Empty Bowl','Marruk','korrath','cook',False,
           'A hot meal on the Road of First Witness.', 'Why leave a place empty?',
           'The last hunter through the door has walked the farthest. I save the crust for them.',
           ('tent','cookpot','graincart','grainbags','basket')),
    'K2': (7082.78,2644.82,26.62,'Witness Cairn','Eshra','korrath','scribe',True,
           'Family marks cut into stone beside the highland road.', 'Can a traveller leave a mark?',
           'Tell me the name of someone who should have made this crossing with you. I’ll cut it into the lee side.',
           ('totem','rune','tent','board','lantern')),
    'S3': (9708.97,3749.39,143.64,'Split Measure','Gilda Brazen','dwarf','merchant',True,
           'A second set of weights for disputed loads.', 'Who checks the basin scales?',
           'We swap weights with the yard on alternate mornings. Last week both sets came back short.',
           ('stall','cargo','cart','grainbags','bucket')),
    'S4': (11889.28,5669.96,-6.05,'The Twisted Axle','Kerr Bell','human','worker',False,
           'A recovery crew salvages a wreck on the Iron Spur.', 'Did anyone get hurt?',
           'The driver leapt clear. The ox ran halfway to the Scar with a length of chain dangling from the harness.',
           ('smashcart','rubble','workbench','timbers','sack')),
    'S5': (9929.89,3502.7,-85.21,'Fog Bell','Dorna Pale','dwarf','guard',True,
           'The last warning bell below the upland survey camp.', 'How do I find the pass in fog?',
           'Stop when you hear two bells at once. The second sound comes back from the blind wall. Wait here until the wind shifts.',
           ('bell','seat','tent','firewood','lantern')),
    'S6': (12802.18,6007.57,178.78,'The Mail Relay','Neve Fell','human','scribe',True,
           'Fresh wax and a change of horse on Letters of Passage.', 'Why so many seals?',
           'Each rider stamps the fold before passing the bag on. If a letter goes astray, we know which stretch of road to search.',
           ('coach','hitch','board','hay','sack')),
    'S7': (10323.19,10863.95,-150.07,'The Last Bucket','Varro Pike','human','farmer',False,
           'Water for the southern cart teams on Anchor Road.', 'Who dug the well?',
           'My sons. We lower the bucket twice for a loaded cart. The teams have another long climb beyond us.',
           ('stonewell','tub','wagon','hay','bucket')),
    'S8': (11203.15,7655.11,35.23,'Bark and Balm','Nialen','aelari','healer',False,
           'Wild herbs drying for the station on the Foundry Steps.', 'Why turn the leaves at midday?',
           'A damp leaf spoils a whole sack. When the underside curls, I tie the bunch with blue thread for the next runner.',
           ('dryingrack','basket','marketcart','tent','posy')),
}


def build(r, pins):
    for code,(x,z,yaw,title,_,_,_,_,tip,_,_,goods) in STOPS.items():
        def point(u,v):
            return shift(x,z,yaw,u,v)
        if code!='S6':
            pins.append(dict(name=title,xz=[x,z],major=False,description=tip))
        r.paint(x,z,7,'dirt',.78)
        # Keep a clear strip across the middle so the speaker is visible and
        # approachable directly from the carriageway, even beside a wagon.
        for key,(u,v,rot,scale) in zip(goods,[
                (-5,.45,-7,1.08),(-1.68,.7,2,.9),(4.,.24,82,1.),(8,.4,-7,.89),(1.2,.3,23,1.)],strict=True):
            r.put(key,*point(u,v),yaw+rot,scale,sink=.07,solid=abs(u)>=4 and key!='dryingrack')
        r.put('lamp',*point(-8,-.25),yaw,1.15,sink=.12)
        a,b = point(-8,-.25)
        r.light(a,r.ground(a,b)+2.64,b)
        for i in range(10):
            r.put(('grasses','chips','fern')[i%3],*point(i*1.9-8.6,2.4+i%3*.25),
                  yaw+i*114,.65+i%4*.13,sink=.09)
    for i,(x,z,yaw,*_,goods) in enumerate(TRAVELLERS):
        if not goods:
            continue
        # Leave the centre and the carriageway clear. Small cargo on the
        # steep verges is passable, while carts and work tables have bodies.
        for key,(u,v,t) in zip(goods.split(),[(-3.,.12,78),(2.6,.33,19),(5.4,.15,103)]):
            solid = key in ('handcart','marketcart','graincart','orecart','workbench','tent')
            r.put(key,*shift(x,z,yaw,u,v),yaw+t,.94,sink=.087,solid=solid)
        for j in range(7):
            r.put(('grasses','chips','fern')[(i+j)%3],
                  *shift(x,z,yaw,j*1.36-4,2.3+j%2*.36),yaw+102*j,.8,sink=.13)
        if i in (0,2,6,8,9,12):
            a,b = shift(x,z,yaw,-5.7,0)
            r.put('lamp',a,b,yaw,1.12,sink=.12)
            r.light(a,r.ground(a,b)+2.5,b)


def install(zone,ground,marks,speakers):
    for code,(x,z,yaw,title,name,race,role,female,tip,question,answer,_) in STOPS.items():
        slug = 'road-stop-'+code.lower()
        number = 652000+int(code[1])+10*'DKS'.index(code[0])
        _speaker(zone,ground,marks,speakers,slug,number,shift(x,z,yaw,0,-1.7),yaw,
                 name,race,role,female,tip,question,answer)
    for i,(x,z,yaw,name,race,role,female,tip,question,answer,_) in enumerate(TRAVELLERS):
        _speaker(zone,ground,marks,speakers,f'road-traveller-{i}',653000+i,(x,z),yaw,
                 name,race,role,female,tip,question,answer)


def _speaker(zone,ground,marks,speakers,slug,number,point,yaw,name,race,role,female,tip,question,answer):
    key = 'theia.people.'+slug
    settings = dict(appearance=resident_appearance(race,slug,name,role,female))
    if race!='human':
        settings['stature'] = 'dwarven' if race=='dwarf' else race
    marker = dict(id=number,kind='npc',name=name,
                  definition=key,yaw_degrees=yaw%360,radius_metres=1.,npc=settings,
                  position=ground.feet(*point))
    marks[slug] = marker
    zone['markers'].append(marker)
    welcome = dict(id=key+'.welcome',text=tip,choices=[])
    person = dict(schema=1,id=key+'.dialogue',npc=key,name=name,start=welcome['id'],nodes=[welcome])
    add_choice(person,key+'.life',question,answer,None)
    speakers.append(person)


# Each point was surveyed against the graded shoulder and the nearest stops
# in both directions. The high ridges have space for a lone traveller only.
# Position, yaw, identity, race, trade, body, greeting, question, reply, props.
TRAVELLERS = [
    (8552.78,12883.41,-125.11,'Saerin Vale','aelari','ranger',True,
     'I keep a dry blanket here for the litter teams from Ridgewatch.',
     'Which way to the city?',
     'Stay on the Green Stair heading south. Take the lower lane at the gate if you have wheels.',
     'tent dryingrack firepit'),
    (11165.22,4883.51,-38.23,'Drenn Coil','dwarf','worker',False,
     'That chain was warm when I picked it up. The last convoy passed a minute ago.',
     'Where are they headed?',
     'Down the Iron Spur. You’ll hear them long before you see the Scar.', 'ore bucket'),
    (11686.01,8794.73,-142.31,'Meriel Pace','human','merchant',True,
     'Salt fish on the way home, onions on the way out. By the end you can hardly tell them apart.',
     'Is the port far?',
     'Head east. Where the road widens you will see the Gate of Embassies above the roofs.',
     'marketcart grainbags cask'),
    (7957.26,2934.02,127.62,'Zorrek','korrath','hunter',False,
     'Somebody is taking my snares apart and leaving the cord tied up in a neat coil.',
     'A rival hunter?',
     'More likely my sister. She brings the goats through here at this time of year.', 'hitch sack'),
    (8583.38,4853.48,-55.57,'Ravka Ash','korrath','scribe',True,
     'We wrap the records in oiled cloth for the climb through Chronicle Pass.',
     'Where do I take a family account?',
     'North to Drom Kar. Ask for the archive before the hearing ring fills.', 'totem lantern'),
    (7359.4,1948.61,-126.3,'Tarun of the Fold','korrath','farmer',False,
     'I trade a sack of wool for a sack of salt. Guess which one the mule prefers to carry.',
     'Why take the long road?',
     'The low ground is kinder to the ewes. I can make the uplands in two days if I keep to Heatherway.', 'hay sack'),
    (8482.93,12072.68,-19.26,'Virel Moss','aelari','healer',False,
     'My patients like the taste of this bark even less than the fever.',
     'Who takes the medicine north?',
     'The empty litter crews. They pass right by the Ridgewatch infirmary.', 'handcart basket posy'),
    (9999.32,5503.74,-171.47,'Torri Whitecap','dwarf','guard',True,
     'Careful along this edge. When the cloud lifts you’ll see why.',
     'How do I reach Kar Durn?',
     'Keep east on the Anvil Road. Rest below the pass before you push on to the Great Gate.', ''),
    (8536.28,13638.02,89.86,'Ilyra Finch','aelari','farmer',True,
     'Windfall fruit for the court kitchens. The cooks want the bruised ones for vinegar.',
     'Can I follow this road to Sylvaren?',
     'Yes. Go through the north approach and ask the market porters where to leave your load.',
     'graincart bucket basket'),
    (11978.08,8127.,136.11,'Petrel Oak','human','sailor',False,
     'This is the first place on the walk back where I can smell the tide.',
     'Did you come from the station?',
     'Yes, by the Screening Road. Keep west until the lanterns take over from the road posts.',
     'tent cask firewood'),
    (11245.6,6850.29,112.93,'Olga Rill','dwarf','smith',True,
     'The teams cool their axles here before they try the Foundry Steps.',
     'Is that water for drinking?',
     'Only if you like the taste of iron filings. Carry your own on the climb.', 'tub bucket'),
    (8975.88,4024.15,18.,'Uldrek','korrath','guard',False,
     'Two drivers swear they brought me the same load. One must have turned round at the scales.',
     'Where are the scales?',
     'On the way to the basin. Look for Gilda’s weights beside the road.', 'board sack'),
    (10774.3,8435.11,83.02,'Selis Thorn','aelari','ranger',True,
     'Last night a deer stood just beyond the lantern until I put the shutter down.',
     'Where does this post road go?',
     'North to the Guardian Field Station. South takes you back towards Valecrown.', 'canopy seat lantern'),
    (7896.3,2342.,90.,'Vorren','korrath','worker',False,
     'Someone has to pull splinters out of these rails before the next team comes down.',
     'How often do they need mending?',
     'Every thaw. Water gets into the joints and the first loaded wagon does the rest.', 'workbench stump'),
    (7543.4,7395.28,-21.67,'Ada Plait','human','merchant',True,
     'The flour stays covered until the wagon reaches the pass. I learnt that the expensive way.',
     'Who buys the flour?',
     'The cooks along the treaty road. They trade in loaves on the return journey.', 'grainbags cask handcart'),
    (9107.73,11311.79,-159.57,'Elren Blue','aelari','hunter',False,
     'The tracks here run under the wagon ruts. That puts the pack through before dawn.',
     'Is the western trail clear?',
     'Clear as far as the slate. Past there keep to the road until you can see the game hall.', 'tent dryingrack'),
    (7416.11,6491.,16.53,'Helvi Flint','dwarf','worker',True,
     'I mark the carts by the sound of the wheel against the stone.',
     'Can you hear an empty one?',
     'Half a mile off. They come back light from Karvek and the pins dance in their sockets.', 'orecart ore workbench'),
    (11450.36,5171.63,-51.32,'Bren Nine Knots','human','worker',False,
     'No load goes up the incline with a frayed rope. I would rather lose a day than a team.',
     'Where do old ropes go?',
     'Cut into short lengths for tying the return cargo. You’ll see my knots all through the yard.', 'sack cask'),
    (10708.42,4614.8,17.65,'Torra Yoke','dwarf','smith',True,
     'If you find a chain link stamped with a crescent, bring it straight back.',
     'Is there a fault in it?',
     'There might be. I can check the whole batch against the one we kept at the basin.', 'grindstone workbench ore'),
    (7842.87,1701.68,38.68,'Korun','korrath','guard',False,
     'Walk in the prints ahead of you. The shoulder crumbles when the snow goes.',
     'Which road reaches the watch?',
     'Follow Heatherway east to the camp. The southern turn goes down towards the witnesses.', ''),
    (11322.05,9042.57,42.96,'Celia Reed','human','scribe',True,
     'I carry the court letters out to the harbour. The seals take longer to check than the messages.',
     'Which way to the palace?',
     'West on the Embassy Highway. Past the farms, look for the Kingsguard at the inner gate.', 'hitch board'),
]
