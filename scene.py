"""THE BATTLE OF KARÁNSEBES (1788): 2-Minute Rich Cinematic-Film Preview.

Combines full cinematic-film variety (GeoMap, RegionFill, Route, XMarker, PaperDoc + highlight,
Cards, BigText yellow blocks, Counters, Stamps, Chalk, FilmFrame, PenMarks, StringLines)
with strict symmetry, >=10% safe margins (no cut-offs), and exact 22-beat timecode sync.
"""
from engine import (HILITE, MUSTARD, RUST, WHITE, BigText, Card, Chalk, Counter, Film,
                    FilmFrame, GeoMap, PaperDoc, PenMark, Print, RegionFill, Route,
                    Stamp, StringLine, XMarker)

K = 80000
LBL = dict(size=2.5, label_size=120)
DARK_INK = (28, 24, 20)
CREAM = (244, 240, 232)


def build_film(doc):
    L, E = doc.L, doc.E
    res = doc.res()
    film = Film(doc.duration, fps=24, look="wall")
    shot, cue = film.shot, film.cue

    # Map in center: frame [-11640, -11170, 14550, 11170]
    eur = film.add(GeoMap(doc.map("balkans"), K, look="explainer"))
    vienna = eur.place("Vienna")
    karan = eur.place("Karánsebes")
    belgrade = eur.place("Belgrade")
    const = eur.place("Constantinople")

    def hold(t0, t1, x, y, z, rot=0.0, rad=2800, strg=0.50):
        shot(t0, x, y, z, rot, rad, strg)
        if t1 - t0 > 0.7:
            shot(t1 - 0.15, x, y, z * 1.025, rot * 0.4, rad, strg)

    # ============================================================ CLUSTER 1: NORTH CORK (Beats 1-10)
    NY = -15200
    # 1: War room + BigText yellow block
    film.add(BigText("MILITARY DISASTERS", -11000, NY - 1150, 380, L(1) + 0.1,
                     type_on=0.5, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P01", -11000, NY + 200, 2500, rot=-1.1, t_in=L(1)))
    hold(L(1), E(1), -11000, NY - 200, 0.72, -0.3)

    # 2: Defeat + DEFEAT stamp
    film.add(Print("P02", -7200, NY + 200, 2500, rot=1.1, t_in=L(2) - 0.1))
    film.add(StringLine((-11000, NY - 500), (-7200, NY - 500), t_in=L(2) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    film.add(Stamp("DEFEAT", -7200, NY + 200, size=300, rot=-7, t_in=L(2) + 1.5, z=80, rgb=(220, 38, 32)))
    hold(L(2) + 0.4, E(2), -7200, NY + 200, 0.74, 0.3)

    # 3: Flanking manoeuvre + Card
    film.add(Print("P03", -3400, NY + 200, 2400, rot=-1.0, t_in=L(3) - 0.1, label="FLANKING MANOEUVRE", label_t=L(3) + 0.4))
    film.add(StringLine((-7200, NY - 500), (-3400, NY - 500), t_in=L(3) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(3) + 0.4, E(3), -3400, NY + 250, 0.72, -0.3)

    # 4: Foggy valley + BigText
    film.add(Print("P04", 400, NY + 200, 2400, rot=1.2, t_in=L(4) - 0.1))
    film.add(BigText("SURPRISE AMBUSH?", 400, NY - 1100, 360, L(4) + 0.3,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(StringLine((-3400, NY - 500), (400, NY - 500), t_in=L(4) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(4) + 0.4, E(4), 400, NY - 150, 0.72, 0.3)

    # 5: Chess + NOT CHESS strike
    film.add(Print("P05", 4200, NY + 200, 2400, rot=-1.1, t_in=L(5) - 0.1))
    film.add(BigText("GAME OF CHESS", 4200, NY + 1250, 350, L(5) + 0.2,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(PenMark("strike", 4200, NY + 1100, 2200, 0, t_in=L(5) + 1.5, dur=0.4, width=24))
    film.add(StringLine((400, NY - 500), (4200, NY - 500), t_in=L(5) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(5) + 0.4, E(5), 4200, NY + 450, 0.70, -0.2)

    # 6: Commanders + Card
    film.add(Print("P06", 8000, NY - 100, 2300, rot=1.0, t_in=L(6) - 0.1))
    film.add(Card(8000, NY + 1350, 2300, 950, L(6) + 0.3, title="THE MYTH",
                  lines=("Stone-faced masterminds", "Total troop control"), accent=RUST, title_size=110, body_size=78))
    film.add(StringLine((4200, NY - 500), (8000, NY - 600), t_in=L(6) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(6) + 0.4, E(6), 8000, NY + 550, 0.68, 0.2)

    # 7: Reality of war + PaperDoc with highlighter swipe
    film.add(Print("P07", 11600, NY + 200, 2300, rot=-1.1, t_in=L(7) - 0.1))
    doc7 = film.add(PaperDoc(14600, NY + 200, 2200, 2600, rot=1.2, t_in=L(7) + 0.2, rows=12, sentence_row=4, sentence_size=78,
                             header=(("MILITARY REALITY", 110, "serif"), ("COMBAT PSYCHOLOGY", 68, "mono")),
                             sentence="Human beings in high-stress situations do not behave like rational chess pieces."))
    for k, ((hx, hy), hw) in enumerate(doc7.phrase_spans(res, "high-stress situations")):
        film.add(PenMark("highlight", hx, hy - 22, hw + 40, 0, t_in=L(7) + 1.4 + 0.2 * k, dur=0.35, width=90, rot=1.2, seed=3 + k))
    film.add(StringLine((8000, NY - 600), (11600, NY - 450), t_in=L(7) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(7) + 0.4, E(7), 13100, NY + 200, 0.64, 0.0, 3600, 0.48)

    # 8: Wounded + BigText HUMAN STUPIDITY
    film.add(Print("P08", 18000, NY + 200, 2400, rot=1.0, t_in=L(8) - 0.1))
    film.add(BigText("HUMAN STUPIDITY", 18000, NY - 1100, 380, L(8) + 0.8,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(StringLine((14600, NY - 500), (18000, NY - 500), t_in=L(8) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(8) + 0.4, E(8), 18000, NY - 150, 0.72, 0.2)

    # 9: River crossing disaster + Chalk tally
    film.add(Print("P09", 21800, NY, 2400, rot=-1.1, t_in=L(9) - 0.1))
    film.add(Chalk(21300, NY + 1250, [L(9) + 0.4, L(9) + 1.0, L(9) + 1.6, L(9) + 2.2],
                   height=190, gap=80, rgb=CREAM, width=18))
    film.add(StringLine((18000, NY - 500), (21800, NY - 650), t_in=L(9) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(9) + 0.4, E(9), 21800, NY + 350, 0.72, -0.3)

    # 10: Panoramic battlefield + FilmFrame
    p10 = film.add(Print("P10", 25600, NY + 200, 2400, rot=1.0, t_in=L(10) - 0.1))
    film.add(FilmFrame(p10, t_in=L(10) + 0.2))
    film.add(StringLine((21800, NY - 650), (25600, NY - 450), t_in=L(10) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(10) + 0.4, E(10), 25600, NY + 200, 0.72, 0.2)

    # ============================================================ CLUSTER 2: EUROPE MAP (Beats 11-15)
    # 11: Karánsebes Sept 1788 on the Balkans GeoMap
    film.add(RegionFill(eur, ["Austria", "Hungary", "Romania", "Serbia", "Croatia"], RUST, L(11) - 0.2, to_rgb=MUSTARD, t_change=L(15)))
    film.add(XMarker(*karan, "KARÁNSEBES", t_in=L(11) + 0.1, side="left", **LBL))
    film.add(BigText("SEPTEMBER 1788", karan[0] + 1000, karan[1] - 1250, 380, L(11) + 0.3,
                     type_on=0.4, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P11", karan[0] + 4200, karan[1] - 100, 2200, rot=-1.2, t_in=L(11) + 0.5))
    film.add(StringLine(karan, (karan[0] + 3100, karan[1] - 700), t_in=L(11) + 0.5, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(11) + 0.5, E(11), karan[0] + 1200, karan[1] - 250, 0.38, 0.0, 6200, 0.32)

    # 12: 100,000 Imperial Army + Counter
    film.add(XMarker(*vienna, "VIENNA", t_in=L(12) - 0.1, side="left", **LBL))
    film.add(Print("P12", vienna[0] + 1600, vienna[1] - 200, 2300, rot=1.1, t_in=L(12) - 0.1))
    film.add(Counter(vienna[0] + 1600, vienna[1] + 1000, 380, 100000, L(12) + 0.3, dur=1.2, caption="IMPERIAL ARMY", rgb=WHITE))
    hold(L(12) + 0.4, E(12), vienna[0] + 700, vienna[1] + 250, 0.52, -0.2, 4200, 0.42)

    # 13: Route from Vienna to Karansebes + night march print
    film.add(Route(vienna, karan, t_in=L(13) - 0.1, dur=1.2, bend=0.14, width=38))
    film.add(Print("P13", belgrade[0] - 1200, belgrade[1] + 1200, 2200, rot=-1.2, t_in=L(13) + 0.3,
                   label="OTTOMAN FRONTIER", label_t=L(13) + 0.8))
    hold(L(13) + 0.4, E(13), belgrade[0] - 600, belgrade[1] + 800, 0.54, 0.2, 4000, 0.42)

    # 14: Empty forest + NO AMBUSH stamp
    film.add(Print("P14", belgrade[0] + 3200, belgrade[1] + 3200, 2300, rot=1.1, t_in=L(14) - 0.1))
    film.add(Stamp("NO AMBUSH", belgrade[0] + 3200, belgrade[1] + 3200, size=300, rot=-7, t_in=L(14) + 1.0, z=80, rgb=(220, 38, 32)))
    hold(L(14) + 0.4, E(14), belgrade[0] + 3200, belgrade[1] + 3200, 0.66, -0.2, 3200, 0.48)

    # 15: Distant Ottoman camp near Constantinople
    film.add(XMarker(*const, "OTTOMAN ARMY", t_in=L(15) - 0.1, side="bottom", **LBL))
    film.add(Print("P15", const[0], const[1] - 1550, 2200, rot=-1.0, t_in=L(15) - 0.1, label="MILES AWAY", label_t=L(15) + 0.5))
    hold(L(15) + 0.4, E(15), const[0], const[1] - 600, 0.40, 0.0, 5600, 0.35)

    # ============================================================ CLUSTER 3: SOUTH CORK (Beats 16-22)
    SY = 15200
    # 16: Schnapps brawl + PenMark ellipse + BigText
    film.add(Print("P16", -10800, SY, 2400, rot=1.1, t_in=L(16) - 0.1))
    film.add(PenMark("ellipse", -10800, SY, 2200, 1300, t_in=L(16) + 0.6, dur=0.5, width=20, rot=1.1))
    film.add(BigText("SCHNAPPS BRAWL", -10800, SY - 1200, 360, L(16) + 0.2,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(StringLine(karan, (-10800, SY - 700), t_in=L(16) - 0.1, dur=0.5, sag=0.04, width=14, persist=True))
    hold(L(16) + 0.4, E(16), -10800, SY - 200, 0.72, -0.3)

    # 17: Friendly fire + Card
    film.add(Print("P17", -6800, SY - 150, 2300, rot=-1.1, t_in=L(17) - 0.1))
    film.add(Card(-6800, SY + 1350, 2300, 950, L(17) + 0.3, title="FRIENDLY FIRE",
                  lines=("Language barrier", "Retreating hussars mistaken"), accent=RUST, title_size=110, body_size=76))
    film.add(StringLine((-10800, SY - 700), (-6800, SY - 750), t_in=L(17) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(17) + 0.4, E(17), -6800, SY + 500, 0.68, 0.3)

    # 18: Artillery fire + POINT-BLANK stamp
    film.add(Print("P18", -2800, SY, 2400, rot=1.0, t_in=L(18) - 0.1, label="ARTILLERY FIRE", label_t=L(18) + 0.4))
    film.add(Stamp("POINT-BLANK", -2800, SY, size=290, rot=-8, t_in=L(18) + 1.0, z=80, rgb=(220, 38, 32)))
    film.add(StringLine((-6800, SY - 750), (-2800, SY - 650), t_in=L(18) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(18) + 0.4, E(18), -2800, SY + 100, 0.72, -0.2)

    # 19: Pandemonium + Stamp + BigText
    film.add(Print("P19", 1200, SY, 2400, rot=-1.1, t_in=L(19) - 0.1))
    film.add(Stamp("PANDEMONIUM", 1200, SY, size=300, rot=6, t_in=L(19) + 1.2, z=80, rgb=(220, 38, 32)))
    film.add(BigText("EMPEROR IN CREEK", 1200, SY + 1250, 340, L(19) + 0.3,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    cue("boom", L(19) + 1.2, 0.5)
    film.add(StringLine((-2800, SY - 650), (1200, SY - 650), t_in=L(19) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(19) + 0.4, E(19), 1200, SY + 350, 0.70, 0.2)

    # 20: Ottoman scouts 2 days later + PaperDoc
    film.add(Print("P20", 5200, SY, 2300, rot=1.0, t_in=L(20) - 0.1))
    doc20 = film.add(PaperDoc(8000, SY, 2200, 2600, rot=-1.2, t_in=L(20) + 0.3, rows=12, sentence_row=4, sentence_size=78,
                              header=(("SEPTEMBER 24, 1788", 110, "serif"), ("OTTOMAN ARRIVAL", 68, "mono")),
                              sentence="Two days later they found thousands of dead and wounded soldiers in the grass."))
    for k, ((hx, hy), hw) in enumerate(doc20.phrase_spans(res, "thousands of dead and wounded")):
        film.add(PenMark("highlight", hx, hy - 22, hw + 40, 0, t_in=L(20) + 1.6 + 0.2 * k, dur=0.35, width=90, rot=-1.2, seed=7 + k))
    film.add(StringLine((1200, SY - 650), (5200, SY - 650), t_in=L(20) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(20) + 0.4, E(20), 6600, SY, 0.64, 0.0, 3600, 0.48)

    # 21: Abandoned cannons aftermath + Counter
    film.add(Print("P21", 11800, SY - 100, 2300, rot=1.1, t_in=L(21) - 0.1))
    film.add(Counter(11800, SY + 1150, 380, 1000, L(21) + 0.3, dur=1.2, prefix="~", suffix="+", caption="LOST & ABANDONED", rgb=WHITE))
    film.add(StringLine((8000, SY - 650), (11800, SY - 750), t_in=L(21) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(21) + 0.4, E(21), 11800, SY + 350, 0.70, -0.2)

    # 22: Self-inflicted stamp + pull back across board
    film.add(Print("P22", 15600, SY, 2400, rot=-1.1, t_in=L(22) - 0.1))
    film.add(Stamp("SELF-INFLICTED", 15600, SY, size=310, rot=-6, t_in=L(22) + 0.2, z=80, rgb=(220, 38, 32)))
    cue("boom", L(22) + 0.2, 0.55)
    film.add(StringLine((11800, SY - 750), (15600, SY - 650), t_in=L(22) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(22) + 0.3, E(22), 15600, SY, 0.72, 0.0, 2800, 0.50)

    return film
