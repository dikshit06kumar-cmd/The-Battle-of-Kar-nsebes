"""THE BATTLE OF KARÁNSEBES (1788): 2-Minute Symmetrical Cinematic-Film Preview.

Fixes every v1.0 issue:
- 22 unique timecoded shots (0:00..2:00), one new pinned Print per timecode, zero repeats
- Serpentine S-curve grid (3800px spacing) so adjacent prints overlap in frame during transitions (zero empty dead frames)
- Generous zoom (0.82-0.86) on 2800px wide prints so top pin, image, and bottom label/counter all sit comfortably inside 5%+ safe margins
- No burned-in caption strip covering labels
"""
from engine import (HILITE, RUST, WHITE, BigText, Counter, Film, PenMark, Print, Stamp, StringLine)

DARK_INK = (28, 24, 20)

# Serpentine grid coordinates (3800px X step, 3400px Y step)
POS = [
    (0, -3400), (3800, -3400), (7600, -3400), (11400, -3400), (15200, -3400), (19000, -3400), (22800, -3400),
    (22800, 0), (19000, 0), (15200, 0), (11400, 0), (7600, 0), (3800, 0), (0, 0), (-3800, 0),
    (-3800, 3400), (0, 3400), (3800, 3400), (7600, 3400), (11400, 3400), (15200, 3400), (19000, 3400),
]

LABELS = {
    1: "MILITARY DISASTERS",
    3: "FLANKING MANOEUVRE",
    4: "FOGGY VALLEY",
    5: "NOT CHESS",
    8: "HUMAN STUPIDITY",
    11: "SEPTEMBER 1788 · KARÁNSEBES",
    13: "OTTOMAN FRONTIER",
    14: "NO AMBUSH",
    15: "MILES AWAY",
    16: "SCHNAPPS BRAWL",
    17: "FRIENDLY FIRE",
    18: "ARTILLERY FIRE",
    19: "PANDEMONIUM",
    20: "SEPTEMBER 24 · OTTOMANS",
}


def build_film(doc):
    L, E = doc.L, doc.E
    film = Film(doc.duration, fps=24, look="wall")
    shot, cue = film.shot, film.cue

    prints = []
    for idx in range(1, 23):
        x, y = POS[idx - 1]
        t_in = 0.0 if idx == 1 else max(0.0, L(idx) - 0.15)
        rot = -1.1 if idx % 2 == 1 else 1.1
        lbl = LABELS.get(idx)
        pr = film.add(Print(
            f"P{idx:02d}", x, y, 2800, rot=rot, t_in=t_in,
            label=lbl, label_t=(L(idx) + 0.35) if lbl else None
        ))
        prints.append(pr)
        if idx > 1:
            px, py = POS[idx - 2]
            film.add(StringLine((px, py - 760), (x, y - 760), t_in=L(idx) - 0.1, dur=0.45, sag=0.04, width=14, persist=True))

    # Key graphic accents placed symmetrically inside the frame
    # Beat 12: 100,000 MEN counter centered cleanly below P12
    x12, y12 = POS[11]
    film.add(Counter(x12, y12 + 1220, 380, 100000, L(12) + 0.2, dur=1.2, caption="IMPERIAL ARMY", rgb=WHITE))

    # Beat 14: NO AMBUSH stamp
    x14, y14 = POS[13]
    film.add(Stamp("NO AMBUSH", x14, y14, size=290, rot=-7, t_in=L(14) + 1.2, z=80, rgb=(220, 38, 32)))

    # Beat 16: Pen circle around schnapps brawl
    x16, y16 = POS[15]
    film.add(PenMark("ellipse", x16, y16, 2500, 1450, t_in=L(16) + 0.8, dur=0.55, width=20, rot=1.1))

    # Beat 19: PANDEMONIUM stamp
    x19, y19 = POS[18]
    film.add(Stamp("PANDEMONIUM", x19, y19, size=310, rot=-6, t_in=L(19) + 1.5, z=80))
    cue("boom", L(19) + 1.5, 0.5)

    # Beat 22: SELF-INFLICTED stamp
    x22, y22 = POS[21]
    film.add(Stamp("SELF-INFLICTED", x22, y22, size=320, rot=-6, t_in=L(22) + 0.3, z=80, rgb=(220, 38, 32)))
    cue("boom", L(22) + 0.3, 0.55)

    # Camera & spotlight: smooth, centered, generous 12-19% margin on all 4 sides
    for idx in range(1, 23):
        x, y = POS[idx - 1]
        cy = y + (240 if idx == 12 else 60)
        z0 = 0.82 if idx != 12 else 0.78
        t0, t1 = L(idx), E(idx)
        # Land on the new print right at L(idx) + 0.35s, hold gently with 2% drift until E(idx) - 0.25s
        t_land = t0 if idx == 1 else t0 + 0.45
        shot(t_land, x, cy, z0, -0.4 if idx % 2 else 0.4, 2400, 0.52)
        if t1 - t_land > 0.6:
            shot(t1 - 0.20, x, cy, z0 * 1.025, 0.2 if idx % 2 else -0.2, 2400, 0.52)

    return film
