"""Every footage source for 'GTA 5 vs GTA 6' in one place: key -> file, on-screen name, letterbox fill scale.
GTA 6 = Rockstar trailers in Day One/broll. GTA 5 = Rockstar's official GTA V videos in broll5 (downloaded 2026-11-14)."""
BROLL6 = 'D:/GTA6/Day One/broll'
BROLL5 = 'D:/GTA6/GTA5 vs GTA6/broll5'

FILES = {
    # GTA 6
    'T1': f'{BROLL6}/rs_QdBZY2fkU-0.mp4', 'T2': f'{BROLL6}/rs_VQRLujxTm3c.mp4', 'LT': f'{BROLL6}/rs_rz1B4B2yBZY.mp4',
    'PL': f'{BROLL6}/rs__yl5ELcmugI.mp4', 'PS': f'{BROLL6}/rs_8L0CzL2V72c.mp4', 'CA': f'{BROLL6}/rs_EiQEBYDox_k.mp4',
    'EL': f'{BROLL6}/rs_qq76pQsI1iw.mp4',
    # GTA 5
    'VG': f'{BROLL5}/g5_N-xHcvug3WI.mp4',    # Official Gameplay Video (2013), HUD, 720p
    'VO': f'{BROLL5}/g5_olEGtoYs_8A.mp4',    # GTA Online Official Gameplay Video, 720p
    'VF': f'{BROLL5}/g5_7oFmRN0oadI.mp4',    # First Person Experience (2014), 1080p
    'VM': f'{BROLL5}/g5_Bf38HiYPMiI.mp4',    # Michael. Franklin. Trevor. (letterboxed)
    'VA': f'{BROLL5}/g5_HqZXw5M6qQY.mp4',    # Michael trailer (letterboxed)
    'VB': f'{BROLL5}/g5_kfzrQGU6jhM.mp4',    # Franklin trailer (letterboxed)
    'VT': f'{BROLL5}/g5_hvoD7ehZPcM.mp4',    # The Official Trailer 2013 (letterboxed)
    'V0': f'{BROLL5}/g5_QkkoHAzjnUs.mp4',    # first GTA V trailer 2011 (letterboxed)
    'VN': f'{BROLL5}/g5_foUaOCzfIRU.mp4',    # Coming to New Generation Consoles (letterboxed)
    'VP': f'{BROLL5}/g5_VNbONMSObfs.mp4',    # PS5 / Series X|S, Coming March 2022 (letterboxed)
    'VQ': f'{BROLL5}/g5_lqiZdynJmag.mp4',    # PS5 / Series X|S, Out Now
}
NAME = {'T1': 'GTA VI \u00b7 TRAILER 1', 'T2': 'GTA VI \u00b7 TRAILER 2', 'LT': 'GTA VI \u00b7 LAUNCH TRAILER',
        'PL': 'GTA VI \u00b7 PRE-LOAD SPOT', 'PS': 'GTA VI \u00b7 FEATURES TRAILER', 'CA': 'GTA VI \u00b7 COVER ART',
        'EL': 'GTA VI \u00b7 EXTENDED LOOK', 'VG': 'GTA V \u00b7 GAMEPLAY VIDEO', 'VO': 'GTA ONLINE \u00b7 GAMEPLAY VIDEO',
        'VF': 'GTA V \u00b7 FIRST PERSON', 'VM': 'GTA V \u00b7 TRAILER', 'VA': 'GTA V \u00b7 MICHAEL', 'VB': 'GTA V \u00b7 FRANKLIN',
        'VT': 'GTA V \u00b7 TRAILER', 'V0': 'GTA V \u00b7 TRAILER', 'VN': 'GTA V \u00b7 NEW GEN', 'VP': 'GTA V \u00b7 PS5',
        'VQ': 'GTA V \u00b7 PS5'}
BARS = {'T2': 1.25, 'LT': 1.125, 'PL': 1.125, 'VM': 1.25, 'VA': 1.25, 'VB': 1.25, 'VT': 1.25, 'V0': 1.25, 'VN': 1.25, 'VP': 1.25}
GTA5 = {k for k in FILES if k.startswith('V')}


def path(key): return FILES[key]

# Title cards, logos, ESRB screens, black and burned-in marketing text: never cut into these (source seconds).
# Deliberately NOT listed (used on purpose): LT 79.4-85.5 'NOVEMBER 19, 2026' card, EL 14-22 'AN EXTENDED LOOK / NETFLIX AUG 27',
# VT 27.5-30 GTA V logo over Los Santos.
BAD = {
    'PS': [(0, 3.3), (5.0, 8.2), (15.0, 17.4), (22.8, 26.5), (28.6, 31.6), (35.8, 38.3), (45.4, 49.1)],
    'LT': [(0, 2.05), (14.4, 18.35), (22.0, 25.4), (76.2, 79.4), (85.5, 90.1)],
    'PL': [(0, 2.05), (6.1, 8.4), (14.6, 17.0), (20.0, 30.1)],
    'T1': [(0, 2.7), (14.2, 18.4), (78.8, 90.2)],
    'T2': [(0, 6.6), (70.3, 74.6), (156.5, 166.9)],
    'EL': [(0, 6.0), (22.0, 25.2)], 'CA': [(0, 33)],
    'VG': [(0, 6.0), (48.0, 51.6), (119.5, 123.2), (281.5, 290.2)], 'VO': [(0, 3.6), (20.5, 24.1), (173.5, 183.3)],
    'VF': [(0, 18.2)], 'VM': [(0, 9.2), (74.5, 93.6), (142.5, 162.2), (218.0, 232.7)],
    'VN': [(0, 3.2), (9.0, 12.2), (84.0, 96.9)], 'VP': [(0, 3.2), (18.0, 24.2), (30.0, 36.2), (51.0, 58.2), (66.0, 71.0)],
    'VQ': [(0, 3.2), (9.0, 27.2), (50.5, 57.7)], 'VT': [(0, 1.0), (9.0, 12.2), (18.0, 21.2), (54.0, 60.9)],
    'V0': [(0, 6.2), (12.5, 15.2), (27.5, 30.2), (70.0, 84.4)], 'VA': [(0, 77.7)], 'VB': [(0, 63.7)],
}


def bad(key, inn, dur):
    return any(inn < b and inn + dur > a for a, b in BAD.get(key, ()))
