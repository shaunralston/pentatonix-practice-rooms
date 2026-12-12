"""Selected mix pitch estimates, timing cues, and instructional copy."""

from timeline import cuts, events

# Performance callouts are estimates of selected audible pitches in the full mix.
# All source timings refer to the 2016 video.
live = [[] for _ in cuts]


def part(i, p, ns):
    for s, e, n in ns:
        live[i].append((s, e, n, p))


part(
    0,
    0,
    [
        (37.53, 38.05, 50),
        (38.05, 38.52, 53),
        (38.52, 40.47, 55),
        (41.45, 41.8, 55),
        (41.8, 42.17, 53),
        (42.17, 44.06, 50),
    ],
)
part(0, 1, [(38.48, 40.46, 58), (42.48, 44.33, 58)])
part(0, 2, [(38.63, 40.49, 39), (42.54, 44.35, 43)])
part(
    1,
    0,
    [
        (49.42, 49.79, 55),
        (49.79, 50.17, 53),
        (50.17, 51.67, 50),
        (51.67, 51.94, 51),
        (51.94, 52.31, 50),
        (52.31, 54.00, 48),
        (54.0, 55.66, 46),
        (58.02, 58.24, 53),
        (58.24, 58.39, 55),
        (58.39, 59.69, 53),
        (59.79, 60.10, 50),
        (60.10, 60.81, 48),
        (61.78, 61.97, 50),
        (61.97, 62.49, 51),
        (62.49, 63.19, 53),
        (63.73, 64.26, 51),
        (64.26, 64.93, 53),
        (64.93, 65.49, 55),
    ],
)
part(
    1,
    1,
    [
        (50.82, 51.75, 58),
        (53.31, 53.97, 57),
        (53.97, 54.45, 58),
        (55.72, 56, 58),
        (56, 56.3, 57),
        (56.3, 56.61, 55),
        (57.21, 57.86, 58),
        (59.21, 59.82, 58),
        (61.22, 61.77, 58),
        (63.23, 63.79, 58),
        (65.20, 65.73, 58),
    ],
)
part(
    1,
    2,
    [
        (50.46, 52.29, 46),
        (52.40, 54.24, 41),
        (55.66, 56, 46),
        (56, 56.34, 45),
        (56.34, 57.38, 43),
        (57.71, 58, 43),
        (58, 58.34, 45),
        (58.34, 59.66, 46),
        (60.02, 60.31, 45),
        (60.31, 61.23, 43),
        (61.69, 62, 43),
        (62, 62.35, 45),
        (62.35, 63.48, 46),
        (64, 64.34, 45),
        (64.34, 65.31, 43),
    ],
)
part(
    2,
    0,
    [
        (117.92, 118.24, 62),
        (118.33, 118.49, 63),
        (118.49, 119.12, 65),
        (119.12, 119.94, 65),
        (120.03, 120.34, 65),
        (120.55, 121.43, 67),
    ],
)
part(
    2,
    1,
    [
        (113.24, 113.82, 62),
        (115.27, 115.80, 62),
        (117.24, 117.92, 62),
        (118.63, 119.99, 53),
        (120.54, 121.06, 50),
    ],
)
part(
    2,
    2,
    [
        (111.67, 112, 46),
        (112, 112.34, 45),
        (112.34, 113.33, 43),
        (113.68, 114, 43),
        (114, 114.34, 45),
        (114.34, 115.38, 46),
        (115.68, 116, 46),
        (116, 116.34, 45),
        (116.34, 117.37, 43),
        (117.77, 118.02, 43),
        (118.02, 118.38, 45),
        (118.38, 119.97, 46),
        (119.97, 120.31, 45),
        (120.55, 121.36, 43),
    ],
)
part(
    3,
    0,
    [
        (161.87, 162.14, 65),
        (162.14, 162.31, 63),
        (162.31, 162.65, 62),
        (162.65, 163.04, 63),
        (163.04, 164.13, 65),
        (164.56, 165.53, 69),
        (166.19, 166.45, 62),
        (166.49, 167.87, 65),
        (168.04, 168.20, 65),
        (168.27, 168.53, 65),
        (168.54, 168.96, 67),
        (169.04, 169.49, 67),
    ],
)
part(
    4,
    0,
    [
        (241.57, 244.34, 70),
        (244.34, 245.66, 69),
        (245.68, 246.06, 67),
        (246.18, 246.42, 65),
        (246.48, 248.31, 70),
        (249.31, 250.03, 58),
        (250.05, 250.48, 57),
        (250.49, 252.67, 55),
    ],
)
part(
    4,
    2,
    [
        (241.50, 242.23, 39),
        (242.32, 242.71, 41),
        (243.45, 244.33, 58),
        (244.36, 246.03, 53),
        (246.75, 248.26, 63),
        (249.43, 249.96, 51),
        (250.04, 250.47, 41),
        (250.47, 252.68, 43),
    ],
)


# Rehearsal playback can group two harmony notes into a chord event.
def reduced(start, end, parts):
    return [
        (e["start"], e["end"], e["midi"], parts.index(e["part"]))
        for e in events
        if start <= e["start"] < end and e["part"] in parts
    ]


etudes = [
    (13, 29, 4, [1, 2, 3]),
    (46, 58, 4, [2, 0, 1, 3]),
    (68, 77, 4.5, [0, 2, 3]),
    (86, 98, 4, [0, 1, 3]),
]
guide = [reduced(a, b, ps) for a, b, d, ps in etudes]
# Each panel appears for the indicated number of seconds after a section starts.
explanations = [
    [
        (
            0,
            "Listen for B-flat",
            "The lead climbs to G. Listen|above it for a steady B-flat.",
            "FIRST CHORD",
            "E♭ major",
        ),
        (
            4.0,
            "One note stays",
            "The lead settles on D. B-flat|returns above a different bass.",
            "SECOND CHORD",
            "G minor",
        ),
    ],
    [
        (
            0,
            "Scott lets go",
            "Follow the last vowel down.|His D falls to C, then B-flat.",
            "LEAD LINE",
            "D3    C3    B♭2",
        ),
        (
            5.7,
            "A new pulse",
            "Short replies take over while|the long vowel fades. Count|the space between them.",
            "BASS MOTION",
            "B♭2    A2    G2",
        ),
        (
            10.15,
            "Hum first",
            "The hum previews the new|voice. Listen for the shift from|a closed mouth to clear words.",
            "NEXT LEAD",
            "Avi Kaplan",
        ),
        (
            13.05,
            "Avi takes over",
            "Keep the first consonants light.|Let the pulse below carry|the momentum.",
            "VERSE ENTRANCE",
            "D3    E♭3    F3",
        ),
    ],
    [
        (
            0,
            "Count the replies",
            "Avi leaves room for a repeating|backing figure. Count three|high replies before the lead.",
            "LISTEN FOR",
            "Three short chords",
        ),
        (
            5.24,
            "Enter early",
            "Kirstin starts on D before the|bass reaches B-flat. The vowel|opens as she arrives on F.",
            "PICKUP TO LANDING",
            "D4    E♭4    F4",
        ),
    ],
    [
        (
            0,
            "Build the peak",
            "Kirstin’s line rises through the|growing chord. Follow the swell|in the full mix below.",
            "DYNAMIC SHAPE",
            "Build    •    release",
        ),
        (
            4.84,
            "Pull back",
            "Hear how close Mitch sounds|after the swell. Keep the air|moving as you sing softly.",
            "CHANGE IN THE FULL MIX",
            "About −9 dB",
        ),
    ],
    [
        (
            0,
            "Listen again",
            "Follow one high line as it falls|from B-flat through A and G.|Keep the vowel connected.",
            "SELECTED PITCHES",
            "B♭4    A4    G4",
        ),
        (
            5.58,
            "The last breath",
            "Let the chord ring into the gap.|Then close to a hum. Listen for|G minor returning underneath.",
            "HUMMED CHORD",
            "G    B♭    D",
        ),
    ],
]
instructions = [
    [
        (
            "Find B-flat",
            "Sing B-flat on “oo” twice.|Give both notes the same|tone and volume.",
            "COMMON TONE",
            "B♭3",
        ),
        (
            "Change the bass",
            "E-flat moves up to G.|Stay on the same B-flat as|the bass changes underneath.",
            "BASS",
            "E♭2    to    G2",
        ),
        (
            "Add the lead",
            "B-flat is the fifth of E-flat major|and the minor third of G minor.|Listen for that change of color.",
            "HARMONY",
            "5th    to    minor 3rd",
        ),
        (
            "Your turn",
            "The top note is missing.|Supply B-flat twice as the|other two voices move.",
            "SING THE MISSING PART",
            "B♭3    then    B♭3",
        ),
    ],
    [
        (
            "Walk the bass",
            "Count two groups of three.|Let the short A lead you to|the next long note.",
            "SUBDIVIDE",
            "1   2   3     4   5   6",
        ),
        (
            "Add the reply",
            "Sing “ah” on count 4.|Let go just before the bass|reaches A on count 6.",
            "BACKING VOICES",
            "B♭3    +    D4",
        ),
        (
            "Let the lead in",
            "Sing over the two replies.|Keep the lead connected as|the bass moves in short steps.",
            "COORDINATION",
            "Long over short",
        ),
    ],
    [
        (
            "Start on D",
            "Give the pickup less weight.|Move through E-flat to F in|half a second.",
            "THE TARGET",
            "F4",
        ),
        (
            "Meet the bass",
            "Keep the pickup light. Match|the F to the arrival of B-flat|below it.",
            "LAND TOGETHER",
            "F4    over    B♭2",
        ),
    ],
    [
        (
            "Sing it evenly",
            "Use a steady tone and hold|the last G nearly to the end.|Notice how little room is left.",
            "FIRST PASS",
            "Even tone",
        ),
        (
            "Shape the line",
            "Start lightly. Let F bloom,|then let G fade and leave a|short gap before the repeat.",
            "SPACE TO BREATHE",
            "0.45 seconds",
        ),
        (
            "Add the harmony",
            "Keep the same shape as the|lower voices join. Taper the|last note together.",
            "RELEASE",
            "One shared breath",
        ),
    ],
]
