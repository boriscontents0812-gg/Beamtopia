"""Edit plan for 'Is GTA 6's Map Actually Bigger Than GTA 5's? I Timed It' (Titus pipeline, purple-pink palette, Dan voice).
GTA 6 = Rockstar trailers, GTA 5 = Rockstar's official GTA V videos (src.py). EDL: per paragraph, (cue phrase, item) beats; each
beat runs until the next. Items: ('v', key, t) clip | ('gfx', name) full-frame graphic or X post (xp_*) | ('still', name) | ('find', name).
Cue phrases are the SPOKEN words ('GTA Six', 'GTA Five'). B-roll mix target: 50% clips / 30% images / 20% X posts (+ motion graphics)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cues import cue, sentence_starts, SEC, END, WORDS  # noqa: E402
import tshots  # noqa: E402

ROOT = 'D:/GTA6/GTA6 Map Timed'
STILLS = 'D:/GTA6/10 Things/stills'
MAXV, MINV = 5.2, 0.9
CARD_DUR = 2.4
NITEMS = 10
WATCH_CUE = 'Stopwatch, test'          # every test ends on the stopwatch readout

EDL = {
    'p01': [(None, ('v', 'PS', 44.2)), ('GTA Five took about ten', ('v', 'VQ', 4.5)), ('And Rockstar says the new map', ('v', 'T1', 37.0)),
            ("Here's the problem", ('gfx', 'g_three')), ('One of them is wrong', ('v', 'T2', 155.0)), ('and by the end of this', ('v', 'LT', 25.0))],
    'p01b': [(None, ('v', 'LT', 27.0)), ("GTA Six isn't out until Thursday", ('v', 'LT', 80.2)), ('What I can do is take every', ('v', 'T2', 35.2)),
             ('the GTA Five runs people', ('v', 'VG', 154.5)), ('the previews from people', ('v', 'PS', 33.0)), ('and the trailers', ('v', 'T1', 3.0)),
             ("I'm running ten tests", ('gfx', 'g_grid')), ('Some of them make the map', ('v', 'T2', 7.0)), ('By the end', ('v', 'LT', 3.0)),
             ('why the thirty-five minute', ('v', 'PS', 21.0)), ('and the one clock that matters', ('v', 'T1', 23.2)), ('So drop a like', ('v', 'T2', 155.2))],
    # 10 what Rockstar said
    'p02': [(None, ('v', 'T1', 19.0)), ('Not the rumors', ('v', 'T1', 13.0)), ('Aaron Garbut from Rockstar North', ('v', 'T2', 155.4)),
            ('Rob Nelson, the co-head', ('v', 'LT', 25.4)), ('He said it has more detail', ('v', 'T1', 19.4)), ('Two different people at the studio', ('v', 'T1', 37.4)),
            ('That matters, because Rockstar', ('v', 'T2', 7.4)), ("They don't give square miles", ('gfx', 'g_twice')),
            ("So that's our starting point", ('v', 'T2', 7.2)), (WATCH_CUE, ('v', 'PS', 44.6))],
    # 9 "combined"
    'p03': [(None, ('v', 'LT', 3.0)), ('In Edge magazine', ('v', 'T2', 35.6)), ("Rockstar said Leonida's total landmass", ('gfx', 'g_combined')),
            ("But here's the funny part", ('v', 'VT', 27.8)), ('Back in 2012', ('v', 'VQ', 7.5)), ('So Rockstar loves the word', ('v', 'VO', 4.5)),
            ('And the Red Dead comparison', ('v', 'VG', 37.5)), ("It depends on whether you count", ('v', 'VG', 163.5)),
            ("That's why Rob Nelson was specific", ('v', 'T2', 139.0)), ('When you line all of these up', ('v', 'T1', 37.6)),
            (WATCH_CUE, ('v', 'T2', 155.6))],
    # 8 GTA 5 baseline
    'p04': [(None, ('v', 'VQ', 46.5)), ('Because twice the size', ('v', 'VO', 28.5)), ("You'll see people say", ('v', 'VG', 7.5)),
            ('but a lot of that is ocean', ('v', 'VG', 19.5)), ('So forget square miles', ('v', 'VG', 130.5)), ('And GTA Five has a funny', ('v', 'VG', 154.5)),
            ('In the story, Los Santos to Paleto', ('gfx', 'g_baseline')), ('Tip to tip in a fast', ('v', 'VO', 67.5)),
            ('On foot, one player timed', ('v', 'VG', 28.5)), ('So when people say', ('v', 'VO', 10.5)), (WATCH_CUE, ('v', 'VQ', 43.5))],
    # 7 the 35-minute rumor
    'p05': [(None, ('v', 'PS', 21.4)), ('A few weeks ago', ('v', 'T2', 35.0)), ('Another version went even further', ('v', 'T2', 139.4)),
            ('Those numbers spread everywhere', ('v', 'T1', 33.0)), ('But they came from fans measuring', ('v', 'T1', 37.2)),
            ("And here's why they don't add up", ('gfx', 'g_rumor')), ('Rockstar said two', ('v', 'LT', 25.6)),
            ('So either the map', ('v', 'T2', 155.0)), ("I'm guessing red lights", ('v', 'T1', 33.4)), (WATCH_CUE, ('v', 'PS', 21.0))],
    # 6 the math
    'p06': [(None, ('v', 'T1', 3.2)), ('When Rockstar says twice the size', ('gfx', 'g_pizza')), ('One post broke this down', ('v', 'T2', 7.2)), ('and driving is closer to eleven', ('v', 'PS', 21.4)),
            ("Let's check that against", ('gfx', 'g_calc')), ('Two completely separate ways', ('v', 'LT', 3.4)), (WATCH_CUE, ('v', 'PS', 33.2))],
    # 5 the shape
    'p07': [(None, ('v', 'T1', 37.0)), ("GTA Five's map is basically one chunky", ('v', 'VG', 145.5)), ('Leonida is a whole state', ('v', 'T2', 7.0)),
            ('From the previews', ('v', 'LT', 3.0)), ('from Mount Kalaga National Park', ('v', 'T2', 139.0)), ('down past Vice City', ('v', 'T2', 155.2)),
            ('and into the Leonida Keys', ('v', 'T1', 37.4)), ('Fans have been rebuilding', ('v', 'T2', 35.4)), ("That's a good sign", ('v', 'LT', 25.2)),
            ("But here's the catch", ('gfx', 'g_shape')), ('My estimate, running the numbers', ('v', 'T1', 37.8)), ('So the drive from the top', ('v', 'T2', 9.0)), (WATCH_CUE, ('v', 'T1', 37.6))],
    # 4 the regions
    'p08': [(None, ('v', 'T2', 155.0)), ('Rockstar has named six', ('gfx', 'g_regions')), ('so just the city part', ('v', 'T2', 155.8)), ('The Keys are islands', ('v', 'T1', 37.2)),
            ('Grassrivers is swamp', ('v', 'T2', 139.2)), ('Ambrosia even shows up', ('v', 'T2', 36.6)), ('And Mount Kalaga is the national', ('v', 'T1', 21.0)),
            ('Previews also say Leonida opens', ('v', 'LT', 3.2)), ('So your crossing time depends', ('v', 'T2', 47.0)), ('Through the city', ('v', 'T1', 33.0)),
            ('Down the Keys', ('v', 'T2', 7.6)), ('Through the swamp', ('v', 'T2', 141.0)), (WATCH_CUE, ('v', 'T2', 155.6))],
    # 3 the traffic
    'p09': [(None, ('v', 'T1', 33.0)), ('Every number so far assumes', ('v', 'PS', 21.2)), ('and Vice City is not an empty', ('v', 'T2', 153.0)),
            ('Previews say Vice City has narrower', ('v', 'T2', 87.0)), ('Previews also reported that the built-up', ('v', 'T2', 155.2)),
            ("That's a lot of junctions", ('v', 'T1', 33.4)), ('Now think about how you actually drive', ('v', 'PS', 33.0)),
            ('But if heavy traffic costs you', ('gfx', 'g_traffic')), ('So the honest answer', ('v', 'LT', 47.2)), (WATCH_CUE, ('v', 'T2', 153.2))],
    # 2 the shortcuts
    'p10': [(None, ('v', 'LT', 27.2)), ('You might not drive at all', ('v', 'T1', 3.4)), ('GTA Six has a fully working bus', ('v', 'LT', 27.4)),
            ('In GTA Five, the closest thing', ('v', 'VO', 10.5)), ('In GTA Six, getting around is part', ('gfx', 'g_transit')),
            ('Which makes the whole thirty-five', ('v', 'T2', 155.0)), ('You just press skip', ('v', 'PS', 44.2)), (WATCH_CUE, ('v', 'LT', 25.4))],
    # 1 the clock that matters
    'p11': [(None, ('v', 'T1', 23.2)), ('But nobody plays GTA like that', ('v', 'T2', 141.0)), ('Rockstar has said this map has way more', ('v', 'T2', 89.0)),
            ('Garbut talked about more detail', ('v', 'T1', 19.2)), ('There are more than a hundred and seventy', ('gfx', 'g_explore')),
            ("That's the stopwatch I trust", ('v', 'LT', 55.0)), ('In GTA Five, the map was big', ('v', 'VG', 13.5)), ('In GTA Six, the map is about', ('v', 'T2', 155.4)),
            (WATCH_CUE, ('v', 'T1', 21.2))],
    'p12': [(None, ('gfx', 'g_verdict')), ('And if you take the bus', ('v', 'T2', 35.6)), ('The thirty-five minute number only works', ('v', 'T1', 33.2)), ('GTA Six is out November', ('v', 'LT', 80.5)),
            ('The full drive, top of Mount', ('v', 'T2', 7.2)), ('So tell me in the comments', ('v', 'T2', 155.2)), ('Subscribe so you see', ('v', 'T1', 3.2)),
            ("I'll see you in Leonida", ('v', 'T1', 13.0))],
}

# extra clips used to break up long beats (stay on topic per paragraph)
POOL = {
    'p01': [('T1', 25.0), ('PS', 35.6)], 'p01b': [('T2', 35.4), ('LT', 49.0), ('T1', 37.4)],
    'p02': [('T2', 155.6), ('T1', 37.6), ('LT', 25.6)], 'p03': [('T1', 37.8), ('T2', 9.0), ('LT', 3.4)],
    'p04': [('T2', 7.4), ('PS', 21.0)], 'p05': [('T1', 33.6), ('PS', 21.6), ('T2', 47.2)],
    'p06': [('T1', 3.6), ('T2', 7.8), ('LT', 55.0)], 'p07': [('T2', 9.4), ('T1', 37.8), ('LT', 3.6), ('T2', 139.6)],
    'p08': [('T2', 9.4), ('T1', 11.0), ('LT', 5.0)], 'p09': [('T1', 33.8), ('PS', 33.6), ('T2', 153.4), ('LT', 47.6)],
    'p10': [('LT', 27.6), ('T2', 35.8), ('PS', 44.4)], 'p11': [('T2', 141.4), ('LT', 75.0), ('PS', 19.0), ('T1', 21.4)],
    'p12': [('T1', 37.4), ('LT', 25.4)],
}
# GTA 5-only fills: a GTA 5 line that runs past its clip keeps going on GTA 5 footage
POOL5 = {
    'p01': [('VQ', 4.8), ('VQ', 40.5)], 'p01b': [('VG', 157.5), ('VO', 10.5)], 'p02': [('VQ', 4.8)],
    'p03': [('VQ', 46.5), ('VO', 4.8), ('VG', 7.8), ('VN', 22.5)], 'p04': [('VO', 64.5), ('VG', 16.5), ('VQ', 40.5), ('VG', 157.5), ('VF', 30.0)],
    'p05': [('VQ', 43.6)], 'p06': [('VQ', 4.8)], 'p07': [('VG', 133.5), ('VG', 13.8)], 'p08': [('VQ', 4.8)], 'p09': [('VO', 64.5)],
    'p10': [('VO', 10.8), ('VG', 268.5)], 'p11': [('VG', 13.8), ('VG', 16.5), ('VN', 22.5)], 'p12': [('VQ', 4.8)],
}

CARDS = {10: ('what rockstar', 'said', 'Straight from the studio'), 9: ("rockstar's favorite", 'word', 'Combined, again'),
         8: ('the gta v', 'baseline', 'How long GTA 5 really takes'), 7: ('the 35-minute', 'rumor', 'Where it came from'),
         6: ('the', 'math', 'Area is not distance'), 5: ('the', 'shape', 'Long and thin'), 4: ('the', 'regions', 'Not every mile is equal'),
         3: ('the', 'traffic', 'Vice City is not empty'), 2: ('the', 'shortcuts', 'Ride it or skip it'), 1: ('the clock that', 'matters', 'How long until you stop')}
# stopwatch readout at the end of every test: (label, value)
READOUT = {10: ('THE AREA', '2× GTA V'), 9: ('ROCKSTAR SAYS', 'STILL 2×'), 8: ('GTA V, FAST CAR', '8–10 MIN'), 7: ('THE RUMOR', '35 MIN'),
           6: ('THE MATH', '11–14 MIN'), 5: ('THE SHAPE', '13–16 MIN'), 4: ('VICE CITY', '2× LOS SANTOS'), 3: ('IN TRAFFIC', '~20 MIN'),
           2: ('SKIP THE RIDE', '0 MIN'), 1: ('EXPLORING', '2 HOURS')}
METER = {n: 100 for n in READOUT}      # kept for code that expects it

# top headlines: (paragraph, cue phrase, text, gradient word indexes). Shown until the next (max 3.2 s).
CAPS = [
    ('p01', 'GTA Five took about ten', 'gta v: about 10 minutes', [2, 3]), ('p01', 'And Rockstar says the new map', 'rockstar: twice as big', [1]),
    ('p01b', "GTA Six isn't out until Thursday", 'out thursday · nov 19', [1, 2, 3]), ('p01b', 'Some of them make the map', 'bigger · or smaller?', [0, 2]),
    ('p02', 'Not the rumors', 'no rumors, no leaks', [0, 3]), ('p02', 'Two different people at the studio', 'two interviews, one number', [2, 3]),
    ('p02', "So that's our starting point", 'starting point: 2×', [2]),
    ('p03', "But here's the funny part", 'rockstar has done this before', [2]), ('p03', 'Back in 2012', '2012: gta v "combined"', [0, 3]),
    ('p03', 'And the Red Dead comparison', 'red dead 2 vs gta v?', [0, 1]), ("p03", "That's why Rob Nelson was specific", '3× the playable area', [2]),
    ('p04', "You'll see people say", '"49 square miles"', [0, 1]), ('p04', 'So forget square miles', 'time it instead', [0]),
    ('p04', 'Tip to tip in a fast', 'supercar: 8–10 minutes', [1, 2]), ('p04', 'On foot, one player timed', 'on foot: ~48 minutes', [2, 3]),
    ('p05', 'A few weeks ago', 'the viral post', [1, 2]), ('p05', 'But they came from fans measuring', 'fan measurements, not rockstar', [0, 1]),
    ('p05', 'Rockstar said two', 'rockstar said: 2×', [2]), ("p05", "I'm guessing red lights", 'or... red lights', [2, 3]),
    ('p06', 'One post broke this down', 'walk ~70 · drive ~11', [1, 3]), ('p06', 'Two completely separate ways', 'two methods, same answer', [2, 3]),
    ("p07", "GTA Five's map is basically one chunky", 'gta v: one chunky island', [2, 3, 4]), ('p07', 'Leonida is a whole state', 'leonida: a whole state', [1, 3]),
    ('p07', 'from Mount Kalaga National Park', 'mount kalaga → vice city → the keys', [0, 1, 7]), ('p07', 'Fans have been rebuilding', 'mapping project: ~2.1×', [1, 2]),
    ('p07', 'So the drive from the top', 'top to bottom: 13–16 min', [3, 4]),
    ('p08', 'The Keys are islands', 'the keys: straight and fast', [1, 3]), ('p08', 'Grassrivers is swamp', 'grassrivers: swamp', [0, 1]),
    ('p08', 'Ambrosia even shows up', 'ambrosia: on the road signs', [0]), ('p08', 'And Mount Kalaga is the national', 'mount kalaga: the national park', [0, 1]),
    ('p08', 'So your crossing time depends', 'your route = your time', [1, 4]),
    ('p09', 'Every number so far assumes', 'empty roads? not in vice city', [1, 4, 5]), ('p09', "That's a lot of junctions", 'junctions · lights · people', [0, 2, 4]),
    ('p09', 'So the honest answer', 'gta driving ~15 · normal ~20', [2, 5]),
    ('p10', 'You might not drive at all', 'you might not drive at all', [4]), ('p10', 'In GTA Five, the closest thing', 'gta v: taxi + skip', [2, 4]),
    ('p10', 'In GTA Six, getting around is part', 'trains · buses · rideshare', [0, 2, 4]),
    ('p11', 'But nobody plays GTA like that', 'nobody plays gta like that', [0]), ('p11', 'Garbut talked about more detail', 'more detail, more density', [1, 4]),
    ('p11', 'In GTA Five, the map was big', 'gta v: cross it before your coffee cools', [5, 6]),
    ('p12', 'The thirty-five minute number only works', 'only with every red light', [3, 4]), ('p12', 'GTA Six is out November', 'out november 19', [1, 2]),
    ('p12', 'So tell me in the comments', 'your guess: how many minutes?', [3, 4]),
]

QUOTES = []
# source pills: (paragraph, cue, text, duration)
PILLS = [('p02', 'Aaron Garbut from Rockstar North', 'AARON GARBUT · ROCKSTAR NORTH · GAME INFORMER', 3.0),
         ('p02', 'Rob Nelson, the co-head', 'ROB NELSON · CO-HEAD, ROCKSTAR NORTH · TO TGG', 3.0),
         ('p03', 'In Edge magazine', 'EDGE 430 · NOV 2026', 2.6), ('p04', 'The GTA wiki points out', 'GTA WIKI', 2.0)]
STAMPS = []                            # no pop-up words over footage
LIKES = [('p01b', 'So drop a like', 3.0), ('p12', 'Subscribe so you see', 3.0)]
XPOSTS = {'xp_35b': '2116311791114637404', 'xp_gi': '2104975449969340786', 'xp_tgg': '2093478776604860838', 'xp_edge': '2115604733515952540', 'xp_edge2': '2115671675995869644',
          'xp_rdr': '1740317496320692261', 'xp_35': '2116311791114637404', 'xp_180': '2114809293266407688', 'xp_pizza': '2115470398133563660',
          'xp_vc2': '2093064090495152455', 'xp_11x': '2093074820032262566', 'xp_noroam': '2096260505711034788', 'xp_train': '2115617991060844740',
          'xp_bus': '2093592307899539539', 'xp_rideme': '2094191686830170571', 'xp_df': '2093064974109172146', 'xp_explore': '2110324749050028107',
          'xp_combined': '2115599476572541426', 'xp_zoo': '2093057183726395433', 'xp_vc2b': '2093620584064114826'}
# X post slots: (paragraph, start cue, gfx name, end cue or None = end of paragraph). The post replaces every beat in between.
XP_AT = [('p01', 'takes thirty-five minutes', 'xp_35', 'And Rockstar says the new map'),
         ('p02', 'Aaron Garbut from Rockstar North', 'xp_gi', 'He said it has more detail'),
         ('p02', 'The map is twice the size of GTA Five, three', 'xp_tgg', 'Two different people at the studio'),
         ('p03', 'In Edge magazine', 'xp_edge2', "Rockstar said Leonida's total landmass"),
         ('p03', 'because fans have argued', 'xp_rdr', 'It depends on whether you count'),
         ('p03', 'When you line all of these up', 'xp_df', 'A map that'),
         ('p05', 'A few weeks ago', 'xp_35b', 'Another version went even further'),
         ('p05', 'Another version went even further', 'xp_180', 'Those numbers spread everywhere'),
         ('p06', 'One post broke this down', 'xp_pizza', 'and driving is closer to eleven'),
         ('p07', 'From the previews', 'xp_noroam', 'from Mount Kalaga National Park'),
         ('p08', 'Vice City is the big one', 'xp_vc2', 'so just the city part'),
         ('p09', 'Previews also reported that the built-up', 'xp_11x', "That's a lot of junctions"),
         ('p10', 'GTA Six has a fully working bus', 'xp_train', 'Previews say you can wait'),
         ('p10', 'Previews say you can wait', 'xp_bus', "There's also a rideshare app"),
         ('p10', "There's also a rideshare app", 'xp_rideme', 'In GTA Five, the closest thing'),
         ('p11', 'Rockstar has said this map has way more', 'xp_edge', 'Garbut talked about more detail'),
         ('p11', 'One creator spent two whole hours', 'xp_explore', "That's the stopwatch I trust")]

# ---------------------------------------------------------------- b-roll images (official Rockstar stills + frame grabs)
IMG_SHARE = 0.34                     # of the b-roll (everything on V1 except the full-frame g_* motion graphics)
IMG_MIN, IMG_MAX = 1.5, 6.6
STILL_TAGS = {
    'Boobie_Ike_01': 'club owner', 'Boobie_Ike_02': 'phone app', 'Brian_Heder_01': 'car cars drive', 'Brian_Heder_02': 'bar',
    'Brian_Heder_03': 'mission story', 'Cal_Hampton_01': 'zoo alligators animals wildlife species', 'Cal_Hampton_02': 'pool',
    'Cal_Hampton_03': 'feed', 'Cal_Hampton_04': 'street pedestrians', 'DreQuan_Priest_01': 'club night', 'DreQuan_Priest_02': 'studio',
    'DreQuan_Priest_04': 'radio', 'Grassrivers_07': 'grassrivers swamp airboats', 'Grassrivers_08': 'swamp boat',
    'Jason_Duval_01': 'bike dirt races motorcycle', 'Jason_Duval_02': 'house', 'Jason_Duval_03': 'boat fishing kayaks water keys',
    'Jason_Duval_04': 'vice night city', 'Jason_Duval_05': 'rifle', 'Jason_Duval_06': 'bar coffee', 'Jason_Duval_11': 'chase bike lights',
    'Jason_Duval_12': 'pistol', 'Jason_Duval_13': 'races racing street junctions', 'Jason_Duval_14': 'truck', 'Jason_Duval_15': 'gym gyms',
    'Jason_Duval_16': 'shoot', 'Jason_Duval_17': 'cover', 'Jason_Duval_18': 'garage', 'Jason_Duval_19': 'drive driving traffic roads road car',
    'Jason_Lucia_Lock_And_Load_landscape': 'november launch thursday', 'Jason_Lucia_Rooftop_landscape': 'city skyline studio rockstar',
    'Jason_and_Lucia_14': 'club', 'Jason_and_Lucia_15': 'store', 'Jason_and_Lucia_16': 'explore exploring lost world open hours',
    'Jason_and_Lucia_17': 'pull', 'Jason_and_Lucia_18': 'bar crowd people talk', 'Jason_and_Lucia_19': 'chase traffic',
    'Jason_and_Lucia_20': 'ride convertible seat', 'Leonida_Keys_07': 'keys islands underwater', 'Lucia_Caminos_01': 'gun',
    'Lucia_Caminos_02': 'pool', 'Lucia_Caminos_03': 'bar', 'Lucia_Caminos_04': 'deal', 'Lucia_Caminos_05': 'prison',
    'Lucia_Caminos_06': 'club neon party', 'Lucia_Caminos_11': 'neon', 'Lucia_Caminos_12': 'aim', 'Lucia_Caminos_13': 'range',
    'Lucia_Caminos_14': 'police lights red', 'Port_Gellhorn_07': 'port gellhorn coast', 'Raul_Bautista_01': 'heist',
    'Real_Dimez_01': 'viral', 'Real_Dimez_02': 'dance', 'Vice_City_13': 'night neon', 'Vice_City_14': 'conversation people',
    'Vice_City_15': 'map leonida regions skyline vice city', 'Vice_City_16': 'trouble', 'Vice_City_17': 'police boat',
    'Vice_City_18': 'money', 'Vice_City_19': 'dog', 'Vice_City_20': 'people pedestrians crowd density',
    'Vice_City_21': 'gang', 'Vice_City_22': 'gas station fuel', 'Vice_City_23': 'drinks', 'Vice_City_24': 'luxury',
    'Vice_City_25': 'party', 'Vice_City_26': 'density detail interiors aerial city built', 'Vice_City_27': 'city skyline los santos twice'}
STILL_TAGS = {k: set(v.split()) for k, v in STILL_TAGS.items()}
PARA_STILLS = {   # chapter-fitting stills used when no still matches the words of the line
    'p01': ['Vice_City_15', 'Jason_Duval_19'], 'p01b': ['Jason_Lucia_Lock_And_Load_landscape', 'Vice_City_27', 'Jason_and_Lucia_20'],
    'p02': ['Jason_Lucia_Rooftop_landscape', 'Vice_City_15', 'Vice_City_26'], 'p03': ['Vice_City_27', 'Grassrivers_07', 'Jason_Duval_03'],
    'p04': ['Vice_City_15'], 'p05': ['Jason_Duval_19', 'Jason_and_Lucia_19', 'Jason_Duval_13'],
    'p06': ['Vice_City_26', 'Vice_City_27', 'Jason_and_Lucia_20'], 'p07': ['Leonida_Keys_07', 'Grassrivers_08', 'Jason_Duval_03', 'Port_Gellhorn_07'],
    'p08': ['Vice_City_15', 'Grassrivers_07', 'Port_Gellhorn_07', 'Leonida_Keys_07', 'Vice_City_27', 'Jason_Duval_04'],
    'p09': ['Jason_Duval_19', 'Vice_City_20', 'Jason_Duval_13', 'Jason_and_Lucia_19', 'Jason_Duval_11', 'Cal_Hampton_04'],
    'p10': ['Jason_and_Lucia_20', 'Boobie_Ike_02', 'Brian_Heder_01', 'Vice_City_22'],
    'p11': ['Jason_and_Lucia_16', 'Cal_Hampton_01', 'Jason_Duval_15', 'Jason_Duval_01', 'Vice_City_26', 'Jason_Duval_03', 'Cal_Hampton_02'],
    'p12': ['Jason_Lucia_Lock_And_Load_landscape', 'Vice_City_15', 'Vice_City_27', 'Jason_and_Lucia_16']}


def apply_posts():
    """Put every XP_AT post into the EDL: it starts at its cue and drops the beats until its end cue; the clip that was
    playing at the end cue picks up again there."""
    for p, ph, name, end in XP_AT:
        beats = EDL[p]; t0 = cue(ph, sec=p); t1 = cue(end, sec=p) if end else 1e9
        tm = [(-1.0 if b is None else cue(b, sec=p)) for b, _ in beats]
        active = None
        for (b, it), t in zip(beats, tm):
            if t <= t1 + 0.01: active = it
        keep = [(b, it) for (b, it), t in zip(beats, tm) if not (t0 - 0.01 <= t < t1 - 0.01)]
        new = keep + [(ph, ('gfx', name))]
        if end and not any(b == end for b, _ in keep): new.append((end, active))
        EDL[p] = sorted(new, key=lambda bi: -1.0 if bi[0] is None else cue(bi[0], sec=p))


apply_posts()


def para_order(): return ['p01', 'p01b'] + [f'p{i:02d}' for i in range(2, 13)]


def anchor_times():
    """[(time, para, item)] for every beat, resolved in order."""
    out = []
    for p in para_order():
        t = 0.0 if p == 'p01' else SEC[p]['start'] - 0.06
        last = t
        for ph, item in EDL[p]:
            if ph is not None:
                t = cue(ph, after=last, sec=p) - 0.04
            out.append((round(t, 3), p, item)); last = t + 0.05
    return out


def card_spans():
    return {SEC[p]['num']: (round(SEC[p]['card'] - 0.08, 3), round(SEC[p]['card'] - 0.08 + CARD_DUR, 3)) for p in SEC if SEC[p].get('num')}


def plan():
    beats = anchor_times()
    segs = []
    for i, (t, p, item) in enumerate(beats):
        e = beats[i + 1][0] if i + 1 < len(beats) else END
        segs.append([t, e, p, item])
    # merge too-short trailer beats into the previous one
    merged = []
    for s in segs:
        if merged and s[1] - s[0] < MINV and s[3][0] == 'v':
            merged[-1][1] = s[1]; continue
        merged.append(s)
    used, pidx, pidx5 = {}, {p: 0 for p in POOL}, {p: 0 for p in POOL5}
    shots = []
    for a, b, p, item in merged:
        kind = item[0]
        if kind != 'v':
            shots.append((a, b, kind, item[1], 0.0)); continue
        # split long trailer beats at sentence starts (or evenly) and fill the extra pieces from the pool
        cuts = [a] + [c - 0.04 for c in sentence_starts(a + 2.0, b - 2.0)] + [b]
        pieces = []
        for x, y in zip(cuts, cuts[1:]):
            n = max(1, round((y - x) / 3.6)) if y - x > MAXV else 1
            pieces += [(x + (y - x) * k / n, x + (y - x) * (k + 1) / n) for k in range(n)]
        queue = [(x, y, (item[1], item[2]) if j == 0 else None) for j, (x, y) in enumerate(pieces)]
        five = item[1] in tshots.GTA5                               # fill a GTA 5 line with GTA 5 footage only
        pool, pix = (POOL5, pidx5) if five else (POOL, pidx)
        while queue:
            x, y, src = queue.pop(0)
            if src is None:
                src = pool[p][pix[p] % len(pool[p])]; pix[p] += 1
            key, t0 = src; dur = y - x
            # stay inside the intended trailer shot: cut where it ends and fill the rest from the pool
            a_s, b_s = tshots.shot_at(key, t0)
            avail = b_s - 0.06 - t0
            if dur > avail + 0.25:
                if b_s - a_s - 0.12 >= dur:                          # whole slot fits in this shot: end it where the shot ends
                    t0 = b_s - 0.06 - dur
                else:
                    if avail < 1.8 and b_s - a_s - 0.12 >= 1.8:      # start earlier inside the same shot
                        t0 = a_s + 0.06; avail = b_s - 0.06 - t0
                    if avail >= 1.8 and dur - avail >= 1.2:
                        queue.insert(0, (x + avail, y, None)); y = x + avail; dur = avail
            inn = tshots.safe_in(key, t0, dur)
            if inn is None:                                          # short source shot: use what it has, fill the rest from the pool
                a_s, b_s = tshots.shot_at(key, t0); avail = b_s - 0.06 - max(t0, a_s + 0.06)
                if avail < 0.8: t0 = a_s + 0.06; avail = b_s - 0.06 - t0          # start at the head of the shot
                if avail >= 0.8 and dur - avail >= 0.8:
                    t0 = max(t0, a_s + 0.06); queue.insert(0, (x + avail, y, None)); y = x + avail; dur = avail
                    inn = tshots.safe_in(key, t0, dur) or t0
                else:
                    inn = tshots.safe_in(key, t0, min(dur, 1.6)) or t0
            if tshots.bad(key, inn, y - x) or not tshots.ok(key, inn, y - x):   # never land on a title card / logo / flash
                for k2 in range(len(pool[p])):
                    alt = pool[p][(pix[p] + k2) % len(pool[p])]; ai = tshots.safe_in(alt[0], alt[1], y - x)
                    if ai is not None: key, inn = alt[0], ai; pix[p] += k2 + 1; break
            shots.append((round(x, 3), round(y, 3), 'vid', key, inn))
            used[(key, round(t0))] = used.get((key, round(t0)), 0) + 1
    return add_images(shots)


def _norm(w):
    import re
    return re.sub(r"[^a-z0-9'\-]", '', w.lower()).strip("'-")


def add_images(shots):
    """v3: turn trailer slots into b-roll images until images are ~IMG_SHARE of the b-roll, spread evenly through the video
    (never two images in a row, never under a number card, change meter or like/subscribe). A GTA 6 line gets the official
    Rockstar still that best matches its words (else a chapter still); anything else is a frame grab of the clip it replaces,
    so a GTA 5 line still shows GTA 5."""
    para_of = lambda t: next((p for p in para_order()[::-1] if t >= (0.0 if p == 'p01' else SEC[p]['start'] - 0.06)), 'p01')
    keep_vid = list(card_spans().values())
    keep_vid += [(cue(WATCH_CUE, sec=p) - 0.1, cue(WATCH_CUE, sec=p) + 3.4) for p in SEC if SEC[p].get('num')]
    keep_vid += [(cue(ph, sec=p) - 0.1, cue(ph, sec=p) + d) for p, ph, d in LIKES]
    broll = sum(e - s for s, e, k, src, i in shots if not (k == 'gfx' and src.startswith('g_')))
    target = IMG_SHARE * broll
    total = sum(e - s for s, e, k, src, i in shots if k in ('still', 'find'))
    used = {src for s, e, k, src, i in shots if k == 'still'}
    out, run_b, run_i, grabbed = [], 0.0, 0.0, {}
    for n, (s, e, k, src, inn) in enumerate(shots):
        name = None
        d = e - s
        is_broll = not (k == 'gfx' and src.startswith('g_'))
        prev_img = bool(out) and out[-1][2] in ('still', 'find')
        if (k == 'vid' and n > 0 and IMG_MIN <= d <= IMG_MAX and not prev_img and total < target
                and not any(a < e and b > s for a, b in keep_vid) and run_i + d <= IMG_SHARE * (run_b + d) + 1.5):
            p = para_of(s)
            if src not in tshots.GTA5:
                ws = {_norm(w['w']) for w in WORDS if s - 0.1 <= w['s'] < e}
                pool = PARA_STILLS.get(p, [])
                cands = [(len(ws & tags) * 2 + (st in pool), -(pool.index(st) if st in pool else 99), st)
                         for st, tags in STILL_TAGS.items() if st not in used]
                sc, _, best = max(cands) if cands else (0, 0, None)
                if sc >= 1: name = best
            gt = inn + 0.3 * d
            if name is None and any(abs(gt - t) < 4.0 for t in grabbed.get(src, ())):
                name = 'skip'                                # same shot as an earlier grab: stay on video
            if name is None: name = f'gr_{src}_{gt:.2f}'; grabbed.setdefault(src, []).append(gt)
        if name and name != 'skip':
            used.add(name); out.append((s, e, 'still', name, 0.0)); total += d; run_i += d
        else:
            out.append((s, e, k, src, inn))
            if k in ('still', 'find'): run_i += d
        if is_broll: run_b += d
    return out


SHOTS = plan()


def captions():
    out = []
    for p, ph, txt, hl in CAPS:
        out.append((cue(ph, sec=p) - 0.05, txt, hl))
    out.sort()
    res = []
    for i, (t, txt, hl) in enumerate(out):
        e = min(t + 3.2, out[i + 1][0] - 0.08) if i + 1 < len(out) else t + 3.0
        res.append((round(t, 3), round(e, 3), txt, hl))
    return res


def blocked_spans():
    """Windows where captions / source tags should not appear: number cards and full-frame finds/graphics."""
    b = list(card_spans().values())
    b += [(s, e) for s, e, k, src, inn in SHOTS if k in ('find', 'gfx')]
    return sorted(b)


if __name__ == '__main__':
    import collections
    d = [e - s for s, e, k, src, i in SHOTS]
    print('shots', len(SHOTS), collections.Counter(k for _, _, k, _, _ in SHOTS))
    ds = sorted(d); print('median', round(ds[len(ds) // 2], 2), 'avg', round(sum(d) / len(d), 2), 'min', round(ds[0], 2), 'max', round(ds[-1], 2))
    tot = collections.Counter()
    for s, e, k, src, i in SHOTS: tot[k] += e - s
    T = sum(tot.values()); print({k: f'{v / T * 100:.0f}%' for k, v in tot.items()}, 'end', round(SHOTS[-1][1], 2), 'END', END)
    mix = collections.Counter()
    for s, e, k, src, i in SHOTS:
        b = 'graphic' if k == 'gfx' and src.startswith('g_') else 'xpost' if k == 'gfx' else 'image' if k in ('still', 'find') else 'video'
        mix[b] += e - s
    B = sum(v for k, v in mix.items() if k != 'graphic')
    print('b-roll mix (excl. motion graphics):', {k: f'{mix[k]:.0f}s {mix[k] / B * 100:.0f}%' for k in ('video', 'image', 'xpost')},
          '| graphics', round(mix['graphic']), 's')
    print('stills', sum(1 for *_, k, src, i in [(0, 0) + x[2:] for x in SHOTS] if k == 'still' and not src.startswith('gr_')),
          'grabs', sum(1 for x in SHOTS if x[2] == 'still' and x[3].startswith('gr_')), 'xposts', sum(1 for x in SHOTS if x[3].startswith('xp_')))
    for s, e, k, src, i in SHOTS:
        if k == 'gfx' and src.startswith('xp_'): print(f'  {src:11s} {s:7.2f} {e - s:5.2f}s')
    prev = 0
    for s, e, k, src, i in SHOTS:
        if abs(s - prev) > 0.02: print('GAP/OVERLAP', round(prev, 2), round(s, 2), k, src)
        prev = e
    bad = [(round(s, 2), src, i) for s, e, k, src, i in SHOTS if k == 'vid' and not tshots.ok(src, i, e - s)]
    print('flash-unsafe vid slots:', len(bad), bad[:12])
    print('captions', len(captions()))
