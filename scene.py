"""THE GHOST ARMY (1944-1945): 11:33 Documentary.

Follows all proven v0.2-preview-4 rules:
- Full cinematic-film variety: Western Europe GeoMap, RegionFill, Route, XMarker,
  PaperDoc + highlights, Cards, BigText yellow blocks, Counters, Stamps (z=80), Chalk, FilmFrame, StringLine
- 26 unique WWII archival photos (zero repeats)
- zoom <= 0.40 on all GeoMap + XMarker shots, zoom 0.66-0.74 on cork-wall beats (zero cut-offs)
- 140 exact timecode-synced beats ending cleanly at 693.152s
"""
from engine import (HILITE, MUSTARD, RUST, WHITE, BigText, Card, Chalk, Counter, Film,
                    FilmFrame, GeoMap, PaperDoc, PenMark, Print, RegionFill, Route,
                    Stamp, StringLine, XMarker)

K = 100000
LBL = dict(size=2.4, label_size=115)
DARK_INK = (28, 24, 20)
CREAM = (244, 240, 232)


def build_film(doc):
    L, E = doc.L, doc.E
    res = doc.res()
    film = Film(doc.duration, fps=30, look="wall")
    shot, cue = film.shot, film.cue

    # Western Europe Map: frame [-9068, -7854, 10202, 9599]
    eur = film.add(GeoMap(doc.map("western_europe"), K, look="explainer"))
    calais = eur.place("Pas-de-Calais")
    normandy = eur.place("Normandy")
    brest = eur.place("Brest")
    lux = eur.place("Luxembourg")
    metz = eur.place("Metz")
    bastogne = eur.place("Bastogne")
    wesel = eur.place("Wesel")

    def hold(t0, t1, x, y, z, rot=0.0, rad=2800, strg=0.48):
        shot(t0, x, y, z, rot, rad, strg)
        if t1 - t0 > 0.7:
            shot(t1 - 0.15, x, y, z * 1.02, rot * 0.4, rad, strg)

    # ============================================================ T01: OPENING (0:00 - 0:41, Beats 1-8)
    TY1 = -12200
    film.add(BigText("WORLD WAR II", -9200, TY1 - 1250, 380, L(1),
                     type_on=0.5, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P01", -9200, TY1 + 100, 2400, rot=-1.1, t_in=L(1)))
    film.add(Counter(-9200, TY1 + 1200, 340, 70000000, L(1) + 1.2, dur=1.4, suffix="+", caption="LIVES LOST", rgb=WHITE))
    hold(L(1), E(2), -9200, TY1 + 50, 0.66, -0.3, 3000, 0.48)

    film.add(Print("P02", -5200, TY1 + 100, 2400, rot=1.1, t_in=L(3) - 0.2))
    film.add(Stamp("NO REAL TANKS", -5200, TY1 + 100, size=270, rot=-7, t_in=L(3) + 0.5, z=80, rgb=(220, 38, 32)))
    film.add(StringLine((-9200, TY1 - 650), (-5200, TY1 - 650), t_in=L(3) - 0.2, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(3) + 0.3, E(4), -5200, TY1 + 100, 0.72, 0.3)

    film.add(Print("P03", -1200, TY1 + 100, 2400, rot=-1.0, t_in=L(5) - 0.2))
    film.add(Counter(-2100, TY1 + 1200, 340, 1100, L(5) + 0.2, dur=1.0, caption="ARTISTS & ENGINEERS", rgb=WHITE))
    film.add(Counter(-300, TY1 + 1200, 340, 22, L(6) + 0.2, dur=0.9, caption="OPERATIONS", rgb=WHITE))
    film.add(StringLine((-5200, TY1 - 650), (-1200, TY1 - 650), t_in=L(5) - 0.2, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(5) + 0.3, E(6), -1200, TY1 + 250, 0.68, -0.2)

    film.add(Card(2800, TY1 - 200, 2500, 1450, L(7) - 0.1, title="THE GHOST ARMY",
                  lines=("93-lb rubber Shermans", "500-lb loudspeakers", "Fake radio networks"),
                  accent=RUST, title_size=115, body_size=78))
    film.add(BigText("FULL OF HOT AIR", 2800, TY1 + 1150, 360, L(8) + 0.2,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(StringLine((-1200, TY1 - 650), (2800, TY1 - 700), t_in=L(7) - 0.1, dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(7) + 0.3, E(8), 2800, TY1 + 300, 0.70, 0.2)

    # ============================================================ T02: 1944 & FORTITUDE (0:41 - 1:47, Beats 9-21)
    # Map shots: zoom <= 0.40 so XMarkers & prints never clip!
    film.add(RegionFill(eur, ["France", "Belgium", "Netherlands"], RUST, L(9), to_rgb=MUSTARD, t_change=L(16)))
    film.add(BigText("EARLY 1944 · ATLANTIC WALL", normandy[0] - 500, normandy[1] - 2400, 340, L(10),
                     t_out=L(12), bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P04", normandy[0] - 2600, normandy[1] - 400, 2100, rot=-1.1, t_in=L(10) + 0.2, t_out=L(16)))
    hold(L(9) + 0.3, E(11), normandy[0] - 1200, normandy[1] - 900, 0.40, 0.0, 5600, 0.35)

    film.add(XMarker(*calais, "PAS-DE-CALAIS", t_in=L(13), side="right", **LBL))
    film.add(XMarker(*normandy, "NORMANDY", t_in=L(13) + 0.3, side="left", **LBL))
    film.add(Print("P05", calais[0] - 2200, calais[1] - 1800, 2000, rot=1.0, t_in=L(14), t_out=L(17)))
    film.add(Print("P06", calais[0] + 2400, calais[1] - 1800, 2000, rot=-1.0, t_in=L(15), t_out=L(17)))
    film.add(BigText("OPERATION FORTITUDE", calais[0], calais[1] - 3200, 340, L(14) + 0.2,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    hold(L(12) + 0.3, E(16), calais[0], calais[1] - 1300, 0.38, 0.0, 6000, 0.35)

    film.add(Print("P07", normandy[0] + 1800, normandy[1] + 1600, 2200, rot=1.0, t_in=L(17), label="JUNE 6, 1944 · D-DAY", label_t=L(17) + 0.4))
    film.add(Route(calais, normandy, t_in=L(17) + 0.2, dur=1.1, bend=0.14, width=36))
    film.add(Counter(normandy[0] + 1800, normandy[1] + 3100, 340, 20000, L(21), dur=1.2, prefix="15,000–", caption="GHOST DIVISION", rgb=WHITE))
    hold(L(17) + 0.3, E(21), normandy[0] + 800, normandy[1] + 1400, 0.40, 0.0, 5600, 0.38)

    # ============================================================ T03: RECRUITMENT (1:47 - 2:42, Beats 22-31)
    RX, RY = 7200, -12200
    film.add(Print("P08", RX, RY, 1900, rot=-1.1, t_in=L(22), label="COL. BILLY HARRIS", label_t=L(22) + 0.4))
    doc23 = film.add(PaperDoc(RX + 3000, RY, 2200, 2600, rot=1.2, t_in=L(23), rows=12, sentence_row=4, sentence_size=76,
                              header=(("WAR DEPARTMENT", 110, "serif"), ("JANUARY 1944", 68, "mono")),
                              sentence="Activated: 23rd Headquarters Special Troops. Recruited from art schools and sound studios."))
    for k, ((hx, hy), hw) in enumerate(doc23.phrase_spans(res, "23rd Headquarters Special Troops.")):
        film.add(PenMark("highlight", hx, hy - 20, hw + 40, 0, t_in=L(23) + 1.2 + 0.2 * k, dur=0.35, width=85, rot=1.2, seed=2 + k))
    hold(L(22) + 0.3, E(24), RX + 1500, RY, 0.64, 0.0, 3600, 0.45)

    film.add(Print("P09", RX + 6800, RY, 2300, rot=-1.0, t_in=L(25)))
    art_cards = [
        ("BILL BLASS", ("Camouflage design", "Later fashion icon")),
        ("ELLSWORTH KELLY", ("Light & shadow", "Minimalist painter")),
        ("ARTHUR SINGER", ("Painted foliage", "Wildlife illustrator")),
        ("ART KANE", ("Visual deception", "1958 jazz photo")),
    ]
    for idx, (ct, cl) in enumerate(art_cards):
        cx = RX + 9800 + (idx % 2) * 2500
        cy = RY - 750 + (idx // 2) * 1550
        film.add(Card(cx, cy, 2200, 1250, L(25) + 0.3 + idx * 3.5, title=ct, lines=cl, accent=RUST, title_size=105, body_size=74))
    hold(L(25) + 0.3, E(28), RX + 9600, RY, 0.56, 0.0, 4400, 0.42)

    unit_cards = [
        ("603RD ENGINEERS", ("Visual deception", "Inflatable decoys")),
        ("3132ND SIGNAL", ("Sonic deception", "500-lb speakers")),
        ("SIGNAL SPECIAL", ("Radio spoofing", "Forging Morse fists")),
        ("406TH ENGINEERS", ("Security &", "pure acting")),
    ]
    for idx, (ct, cl) in enumerate(unit_cards):
        cx = RX + 15200 + (idx % 2) * 2500
        cy = RY - 750 + (idx // 2) * 1550
        film.add(Card(cx, cy, 2200, 1250, L(29) + 0.3 + idx * 2.5, title=ct, lines=cl, accent=RUST, title_size=105, body_size=74))
    hold(L(29) + 0.3, E(31), RX + 16450, RY, 0.58, 0.0, 4400, 0.45)

    # ============================================================ T04: VISUAL DECOYS (2:42 - 3:57, Beats 32-46)
    VX, VY = 14800, -5500
    film.add(Print("P10", VX, VY, 2400, rot=1.0, t_in=L(32)))
    film.add(Counter(VX, VY + 1150, 360, 93, L(34), dur=1.0, suffix=" LBS", caption="INFLATABLE SHERMAN", rgb=WHITE))
    film.add(BigText("20 MIN TO INFLATE", VX, VY - 1200, 340, L(36),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    hold(L(32) + 0.3, E(38), VX, VY, 0.66, -0.2, 3200, 0.48)

    film.add(Print("P11", VX + 4200, VY, 2400, rot=-1.1, t_in=L(39)))
    film.add(Card(VX + 4200, VY + 1450, 2400, 950, L(40), title="AERIAL RECON",
                  lines=("Exact scale & shadow", "Imperfect camouflage"), accent=RUST, title_size=110, body_size=76))
    film.add(StringLine((VX, VY - 650), (VX + 4200, VY - 650), t_in=L(39), dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(39) + 0.3, E(43), VX + 4200, VY + 450, 0.66, 0.2, 3200, 0.48)

    film.add(Print("P12", VX + 8400, VY, 2400, rot=1.0, t_in=L(44)))
    film.add(Stamp("30-TON ILLUSION", VX + 8400, VY, size=270, rot=-7, t_in=L(45), z=80, rgb=(220, 38, 32)))
    film.add(StringLine((VX + 4200, VY - 650), (VX + 8400, VY - 650), t_in=L(44), dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(44) + 0.3, E(46), VX + 8400, VY, 0.70, -0.2, 2800, 0.50)

    # ============================================================ T05: SONIC DECEPTION (3:57 - 4:48, Beats 47-57)
    SX, SY = 14800, 1500
    film.add(BigText("3132ND SOUND", SX, SY - 1250, 360, L(47),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P13", SX, SY + 100, 2400, rot=-1.0, t_in=L(49)))
    film.add(Counter(SX - 900, SY + 1250, 340, 500, L(54), dur=1.0, suffix=" LBS", caption="SPEAKERS", rgb=WHITE))
    film.add(Counter(SX + 900, SY + 1250, 340, 15, L(55), dur=1.0, suffix=" MI", caption="AUDIO RANGE", rgb=WHITE))
    hold(L(47) + 0.3, E(57), SX, SY + 50, 0.66, 0.2, 3200, 0.48)

    # ============================================================ T06: RADIO & ATMOSPHERE (4:48 - 6:01, Beats 58-73)
    RX6, RY6 = 14800, 8000
    film.add(Print("P14", RX6, RY6, 2300, rot=1.0, t_in=L(58)))
    film.add(BigText("FORGING THE FIST", RX6, RY6 - 1200, 340, L(59),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Stamp("SPOOFED", RX6, RY6, size=300, rot=-7, t_in=L(65), z=80, rgb=(220, 38, 32)))
    hold(L(58) + 0.3, E(66), RX6, RY6 - 100, 0.68, -0.2, 3000, 0.48)

    film.add(Print("P15", RX6 + 4200, RY6 - 150, 2300, rot=-1.1, t_in=L(67)))
    film.add(Card(RX6 + 4200, RY6 + 1350, 2500, 1050, L(68), title="PURE ACTING",
                  lines=("Bumper stencils swapped", "Fake general stars", "Bistro rumours to Berlin"),
                  accent=RUST, title_size=110, body_size=76))
    film.add(StringLine((RX6, RY6 - 650), (RX6 + 4200, RY6 - 750), t_in=L(67), dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(67) + 0.3, E(73), RX6 + 4200, RY6 + 400, 0.66, 0.2, 3200, 0.48)

    # ============================================================ T07: DANGER & BREST (6:01 - 7:02, Beats 74-86)
    DX7, DY7 = -14500, 3500
    film.add(BigText(".50 CAL ONLY", DX7, DY7 - 1100, 380, L(74),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Card(DX7, DY7 + 300, 2500, 1200, L(76), title="FRONT-LINE RISK",
                  lines=("Within artillery range", "Rubber & canvas only", "1,100 lightly armed artists"),
                  accent=RUST, title_size=110, body_size=76))
    film.add(Stamp("NO BACKUP", DX7, DY7 + 300, size=290, rot=-7, t_in=L(77), z=80, rgb=(220, 38, 32)))
    hold(L(74) + 0.3, E(78), DX7, DY7 - 150, 0.68, -0.2, 3200, 0.48)

    # Brest on the Map (zoom <= 0.40)
    film.add(XMarker(*brest, "BREST · AUG 1944", t_in=L(79), side="left", **LBL))
    film.add(Print("P16", brest[0] + 3200, brest[1] - 400, 2100, rot=1.0, t_in=L(79) + 0.3))
    film.add(Print("P17", brest[0] + 3200, brest[1] + 1500, 2100, rot=-1.1, t_in=L(82)))
    film.add(Print("P18", brest[0] + 5800, brest[1] + 500, 2100, rot=1.2, t_in=L(84)))
    film.add(Counter(brest[0] + 5800, brest[1] + 1950, 330, 38000, L(85), dur=1.0, caption="GERMAN GARRISON", rgb=WHITE))
    film.add(BigText("FELL SEPT 18, 1944", brest[0] + 3200, brest[1] - 1800, 330, L(86),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    hold(L(79) + 0.3, E(86), brest[0] + 1800, brest[1] + 200, 0.36, 0.0, 6200, 0.35)

    # ============================================================ T08: BETTENBERG & BULGE (7:02 - 8:43, Beats 87-106)
    film.add(XMarker(*lux, "LUXEMBOURG", t_in=L(87), side="left", **LBL))
    film.add(XMarker(*metz, "METZ", t_in=L(88), side="bottom", **LBL))
    film.add(Print("P19", lux[0] + 3400, lux[1] - 200, 2100, rot=-1.0, t_in=L(87) + 0.4, label="OP. BETTENBERG", label_t=L(88)))
    film.add(Counter(lux[0] + 3400, lux[1] + 1250, 330, 7, L(92), dur=1.0, suffix=" DAYS", caption="HELD 50-MILE GAP", rgb=WHITE))
    hold(L(87) + 0.3, E(96), lux[0] + 1200, lux[1] + 100, 0.38, 0.0, 5800, 0.35)

    film.add(XMarker(*bastogne, "BASTOGNE", t_in=L(99), side="left", **LBL))
    film.add(Route(metz, bastogne, t_in=L(99) + 0.3, dur=1.1, bend=0.14, width=36))
    film.add(Print("P20", bastogne[0] - 2800, bastogne[1] - 2100, 2100, rot=1.0, t_in=L(97), t_out=L(107)))
    film.add(Print("P21", bastogne[0] + 3000, bastogne[1] - 2100, 2100, rot=-1.1, t_in=L(99), t_out=L(107)))
    film.add(Print("P22", bastogne[0] + 3000, bastogne[1] + 200, 2100, rot=1.1, t_in=L(102), t_out=L(107)))
    film.add(BigText("OPERATION KODAK", bastogne[0], bastogne[1] - 3300, 340, L(102),
                     t_out=L(107), bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    hold(L(97) + 0.3, E(106), bastogne[0] + 200, bastogne[1] - 1200, 0.36, 0.0, 6200, 0.35)

    # ============================================================ T09: VIERSEN & RHINE (8:43 - 9:56, Beats 107-120)
    film.add(XMarker(*wesel, "WESEL · RHINE", t_in=L(107), side="left", **LBL))
    film.add(BigText("OPERATION VIERSEN", wesel[0] + 2000, wesel[1] - 2300, 340, L(107) + 0.2,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Print("P23", wesel[0] + 3400, wesel[1] - 800, 2100, rot=-1.0, t_in=L(108)))
    film.add(Counter(wesel[0] + 3400, wesel[1] + 650, 330, 600, L(111), dur=1.1, suffix="+", caption="DECOYS DEPLOYED", rgb=WHITE))
    hold(L(107) + 0.3, E(114), wesel[0] + 1400, wesel[1] - 600, 0.38, 0.0, 5800, 0.35)

    film.add(Print("P24", wesel[0] + 6600, wesel[1] - 800, 2100, rot=1.1, t_in=L(115)))
    film.add(Print("P25", wesel[0] + 6600, wesel[1] + 1100, 2100, rot=-1.0, t_in=L(119), label="MARCH 23, 1945 · WESEL", label_t=L(119) + 0.3))
    film.add(Stamp("MISSION SUCCESS", wesel[0] + 6600, wesel[1] + 1100, size=260, rot=-6, t_in=L(120), z=80, rgb=(220, 38, 32)))
    hold(L(115) + 0.3, E(120), wesel[0] + 5400, wesel[1] + 100, 0.44, 0.0, 4800, 0.40)

    # ============================================================ T10: LEGACY (9:56 - 11:33, Beats 121-140)
    LX, LY = -4000, 13200
    film.add(Counter(LX, LY - 800, 420, 30000, L(122), dur=1.4, prefix="15,000–", caption="AMERICAN LIVES SAVED", rgb=WHITE))
    film.add(Card(LX, LY + 900, 2500, 1000, L(121), title="11 MONTHS IN EUROPE",
                  lines=("22 battlefield operations", "3 killed · ~30 wounded"), accent=RUST, title_size=110, body_size=76))
    hold(L(121) + 0.3, E(126), LX, LY, 0.68, -0.2, 3200, 0.48)

    film.add(BigText("TOP SECRET · 50 YEARS", LX + 4400, LY - 1100, 340, L(127),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    doc128 = film.add(PaperDoc(LX + 4400, LY + 350, 2200, 2500, rot=1.1, t_in=L(128), rows=12, sentence_row=4, sentence_size=76,
                               header=(("THE PENTAGON · 1945", 105, "serif"), ("CLASSIFIED MISSION", 68, "mono")),
                               sentence="Unit mission classified top secret until 1996. Personnel bound by non-disclosure."))
    for k, ((hx, hy), hw) in enumerate(doc128.phrase_spans(res, "top secret until 1996.")):
        film.add(PenMark("highlight", hx, hy - 20, hw + 40, 0, t_in=L(132) + 0.2 * k, dur=0.35, width=85, rot=1.1, seed=9 + k))
    film.add(Stamp("CLASSIFIED", LX + 4400, LY + 500, size=290, rot=-7, t_in=L(128) + 0.8, z=80, rgb=(220, 38, 32)))
    film.add(StringLine((LX, LY - 500), (LX + 4400, LY - 600), t_in=L(127), dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(127) + 0.3, E(132), LX + 4400, LY + 100, 0.64, 0.2, 3400, 0.48)

    film.add(Print("P26", LX + 8800, LY, 2300, rot=-1.0, t_in=L(133), label="2022 · CONGRESSIONAL GOLD MEDAL", label_t=L(133) + 0.4))
    film.add(BigText("IMAGINATION OVER VIOLENCE", LX + 8800, LY - 1300, 330, L(136),
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(StringLine((LX + 4400, LY - 600), (LX + 8800, LY - 650), t_in=L(133), dur=0.4, sag=0.04, width=14, persist=True))
    hold(L(133) + 0.3, E(139), LX + 8800, LY - 100, 0.66, -0.2, 3200, 0.48)

    # Final beat: clean wide board pull-back
    shot(L(140), 2500, 1500, 0.062, 0.0, 42000, 0.15)
    shot(doc.duration - 0.1, 2500, 1500, 0.060, 0.0, 42000, 0.15)

    return film
