"""THE BATTLE OF KARÁNSEBES (1788): Full 17:55 Documentary.

One continuous camera over a cork evidence wall:
- Center: Central & Southeastern Europe GeoMap (K=80000, frame [-11640,-11170,14550,11170])
- T01_opening (1-24): Top-left cork (y=-15500, x=-11500..13500)
- T02_historiography (25-30): Top-right cork (x=18500..25500, y=-15500..-10500)
- T03_geopolitics (31-46): On the map (Vienna, Berlin, Crimea, Belgrade, Karánsebes)
- T04_babel (47-72): West cork (x=-23500..-15500, y=-9000..8500)
- T05_schnapps (73-98): South-west cork (x=-23500..-15500, y=13000..18500)
- T06_the_shot (99-112): South cork left (x=-11500..-2000, y=15000..18500)
- T07_halt_allah (113-170): South cork center-east (x=1500..14500, y=14500..20500)
- T08_aftermath (171-185): East cork lower (x=18500..26000, y=3500..10500)
- T09_truth_and_lesson (186-224): East cork middle (x=18500..26000, y=-7000..500) + full board pull-back
"""
from engine import (HILITE, MUSTARD, RUST, WHITE, BigText, Card, Chalk, Counter, Film,
                    FilmFrame, GeoMap, PaperDoc, PenMark, Print, RegionFill, Route,
                    Stamp, StringLine, XMarker)

K = 80000
LBL = dict(size=2.6, label_size=130)
DARK_INK = (28, 24, 20)
CREAM = (244, 240, 232)


def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    res = doc.res()
    film = Film(doc.duration, fps=30, look="wall")
    shot, cue = film.shot, film.cue

    # Center Map: [-11640, -11170, 14550, 11170]
    eur = film.add(GeoMap(doc.map("balkans"), K, look="explainer"))
    vienna = eur.place("Vienna")
    karan = eur.place("Karánsebes")
    belgrade = eur.place("Belgrade")
    berlin = eur.place("Berlin")
    crimea = eur.place("Crimea")
    const = eur.place("Constantinople")

    # Helper to hold a shot cleanly across a range of lines
    def hold(t0, t1, x, y, zoom, rot=0.0, rad=2400, strg=0.55):
        shot(t0, x, y, zoom, rot, rad, strg)
        if t1 - t0 > 0.8:
            shot(t1 - 0.15, x + 30, y + 15, zoom * 1.02, rot * 0.5, rad, strg)

    # ============================================================ T01: OPENING (1-24)
    TY1 = -15500
    film.add(BigText("MILITARY DISASTERS", -10500, TY1 - 1900, 440, L(1) + 0.1,
                     type_on=0.5, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    p01 = film.add(Print("P01", -10500, TY1 + 300, 2800, rot=-1.2, t_in=L(1) + 0.2,
                         label="CHOTYN · 1788", label_t=L(2) + 0.1))
    p02 = film.add(Print("P02", -6600, TY1 + 300, 2800, rot=1.1, t_in=L(2) + 0.1))
    p03 = film.add(Print("P03", -2900, TY1 + 300, 2100, rot=-1.4, t_in=L(4) + 0.1,
                         label="OTTOMAN JANISSARY", label_t=L(4) + 0.4))
    p05_open = film.add(Print("P05", 600, TY1 + 300, 1900, rot=1.3, t_in=L(6) + 0.1,
                              label="EMPEROR JOSEPH II", label_t=L(6) + 0.3))
    p08_open = film.add(Print("P08", 4000, TY1 + 300, 1950, rot=-1.1, t_in=L(7) + 0.1))
    film.add(BigText("HUMAN STUPIDITY", 7600, TY1 - 600, 420, L(8) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))

    # Karansebes 1788 + 100,000 counter + brawl + self-inflicted stamps
    film.add(XMarker(*karan, "KARÁNSEBES", t_in=L(10) + 0.1, side="right", **LBL))
    film.add(BigText("SEPTEMBER 1788", karan[0], karan[1] - 1800, 460, L(10) + 0.2,
                     type_on=0.4, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Counter(11200, TY1 - 200, 680, 100000, L(11) + 0.1, dur=1.2, caption="IMPERIAL ARMY"))
    film.add(Stamp("NO AMBUSH", -2900, TY1 + 300, size=290, rot=-8, t_in=L(14) + 0.2, z=80))
    film.add(Stamp("PANDEMONIUM", 11200, TY1 + 1600, size=310, rot=-7, t_in=L(19) + 0.1, z=80))
    film.add(Stamp("SELF-INFLICTED", 7600, TY1 - 750, size=340, rot=-6, t_in=L(23) + 0.2, z=80))
    cue("boom", L(23) + 0.2, 0.55)

    hold(0.0, E(2), -10500, TY1 - 400, 0.72, -0.5, 2400, 0.52)
    hold(L(3), E(4), -4800, TY1 + 300, 0.72, 0.3, 2400, 0.52)
    hold(L(5), E(7), 2200, TY1 + 300, 0.68, -0.2, 2600, 0.52)
    hold(L(8), E(9), 7600, TY1 - 600, 0.80, 0.4, 2200, 0.55)
    hold(L(10), E(10), karan[0], karan[1] - 700, 0.78, -0.3, 2400, 0.50)
    hold(L(11), E(13), 11200, TY1 + 100, 0.74, 0.2, 2400, 0.55)
    hold(L(14), E(15), -2900, TY1 + 300, 0.80, -0.4, 2200, 0.55)
    hold(L(16), E(19), 11200, TY1 + 1200, 0.76, 0.3, 2400, 0.55)
    hold(L(20), E(24), 7600, TY1 - 500, 0.68, 0.0, 2800, 0.52)

    # ============================================================ T02: HISTORIOGRAPHY (25-30)
    HX, HY = 21500, -14500
    film.add(BigText("MYTH VS HISTORY", HX, HY - 1800, 440, L(25) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Card(HX - 1400, HY + 300, 2200, 1400, L(26) + 0.1, title="COMEDY",
                  lines=("Drunken brawl", "in the dark"), accent=RUST, title_size=130, body_size=90))
    film.add(Card(HX + 1400, HY + 300, 2200, 1400, L(26) + 0.4, title="MILITARY MYTH",
                  lines=("10,000 dead?", "Exaggerated lore"), accent=RUST, title_size=130, body_size=90))
    film.add(Counter(HX, HY + 2400, 680, 10000, L(27) + 0.1, dur=1.0, caption="CLAIMED CASUALTIES"))
    film.add(Stamp("EXAGGERATED", HX, HY + 2300, size=310, rot=-8, t_in=L(27) + 1.2, z=80))
    arch_doc = film.add(PaperDoc(HX + 4200, HY + 400, 2500, 3200, rot=1.4, t_in=L(28) + 0.1,
                                 rows=14, sentence_row=5, sentence_size=84,
                                 header=(("KRIEGSARCHIV WIEN", 120, "serif"), ("HABSBURG WAR ARCHIVES", 74, "mono")),
                                 sentence="Surviving muster rolls reveal a massive structural vulnerability across the imperial command."))
    spans2 = arch_doc.phrase_spans(res, "massive structural vulnerability")
    for k, ((sx, sy), sw) in enumerate(spans2):
        film.add(PenMark("highlight", sx, sy - 24, sw + 40, 0, t_in=L(30) + 0.2 + 0.2 * k, dur=0.35, width=100, rot=1.4, seed=2 + k))

    hold(L(25), E(26), HX, HY - 300, 0.65, -0.3, 3000, 0.50)
    hold(L(27), E(27), HX, HY + 2300, 0.82, 0.4, 2200, 0.55)
    hold(L(28), E(30), HX + 4200, HY + 400, 0.78, 0.5, 2400, 0.58)

    # ============================================================ T03: GEOPOLITICS (31-46)
    cue("riser", L(31) - 0.8, 0.45, dur=0.8)
    film.add(RegionFill(eur, ["Ukraine", "Moldova"], RUST, L(32) + 0.2, to_rgb=MUSTARD, t_change=L(36)))
    film.add(XMarker(*crimea, "CRIMEA", t_in=L(33) + 0.1, side="right", **LBL))
    film.add(XMarker(*const, "CONSTANTINOPLE", t_in=L(33) + 0.3, side="bottom", **LBL))
    film.add(XMarker(*vienna, "VIENNA", t_in=L(34) + 0.1, side="left", **LBL))
    film.add(XMarker(*berlin, "BERLIN", t_in=L(39) + 0.1, side="left", **LBL))
    film.add(XMarker(*belgrade, "BELGRADE", t_in=L(41) + 0.1, side="left", **LBL))

    p04 = film.add(Print("P04", crimea[0] - 2400, crimea[1] - 1900, 2100, rot=-1.2, t_in=L(32) + 0.2,
                         label="CATHERINE II · 1787", label_t=L(32) + 0.5))
    p05_geo = film.add(Print("P05", vienna[0] - 2400, vienna[1] - 1200, 1900, rot=1.4, t_in=L(34) + 0.2,
                             label="JOSEPH II", label_t=L(34) + 0.5))
    p15 = film.add(Print("P15", vienna[0] - 2400, vienna[1] + 1800, 2100, rot=-1.1, t_in=L(35) + 0.2))
    film.add(StringLine(vienna, crimea, t_in=L(36) + 0.2, dur=1.0, sag=0.04, width=18, persist=True))
    p06 = film.add(Print("P06", berlin[0] - 2200, berlin[1] + 400, 1900, rot=-1.3, t_in=L(39) + 0.1,
                         label="FREDERICK THE GREAT", label_t=L(39) + 0.4))
    p07 = film.add(Print("P07", belgrade[0] - 2300, belgrade[1] + 1600, 2100, rot=1.2, t_in=L(41) + 0.1,
                         label="TARGET: BELGRADE", label_t=L(41) + 0.4))
    film.add(Counter(karan[0] + 3200, karan[1] - 1800, 620, 200000, L(43) + 0.1, dur=1.1, caption="SPRING 1788 MOBILIZED"))
    film.add(Route(vienna, belgrade, t_in=L(44) + 0.1, dur=1.2, bend=0.12, width=42))
    film.add(Route(belgrade, karan, t_in=L(45) + 0.2, dur=0.9, bend=0.14, width=42))

    hold(L(31), E(31), 1000, -1000, 0.26, 0.0, 9500, 0.25)
    hold(L(32), E(33), crimea[0] - 1200, crimea[1] - 600, 0.55, -0.3, 3800, 0.45)
    hold(L(34), E(35), vienna[0] - 1200, vienna[1], 0.58, 0.3, 3500, 0.48)
    hold(L(36), E(38), 3000, -1000, 0.28, 0.0, 9000, 0.28)
    hold(L(39), E(40), berlin[0] - 1200, berlin[1] + 300, 0.65, -0.4, 3000, 0.50)
    hold(L(41), E(42), belgrade[0] - 1000, belgrade[1] + 1200, 0.65, 0.3, 3000, 0.50)
    hold(L(43), E(46), karan[0] + 1500, karan[1] - 500, 0.46, 0.0, 4800, 0.40)

    # ============================================================ T04: BABEL & STRESS (47-72)
    BX, BY = -19500, -7500
    film.add(BigText("ONE PROBLEM", BX, BY - 1600, 520, L(47) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(RegionFill(eur, ["Austria", "Hungary", "Romania", "Serbia", "Croatia", "Czechia", "Slovakia"],
                        RUST, L(48) + 0.2, alpha=0.85))
    eth_cards = [
        ("GERMAN · HUNGARIAN", ("Aristocratic officers", "& light hussars")),
        ("CZECH · SLOVAK", ("Conscripted", "infantrymen & rifles")),
        ("POLISH · CROATIAN", ("Grenadiers &", "frontier guards")),
        ("SERBIAN · ROMANIAN", ("Balkan volunteers", "& Transylvanians")),
    ]
    for idx, (ct, cl) in enumerate(eth_cards):
        film.add(Card(BX - 2400 + (idx % 2) * 2900, BY + 1200 + (idx // 2) * 2100, 2500, 1700,
                      L(51) + 0.1 + idx * 0.6, title=ct, lines=cl, accent=RUST, title_size=120, body_size=86))
    film.add(BigText("OFFICIAL: GERMAN", BX, BY + 5800, 440, L(56) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Card(BX, BY + 8000, 4600, 1600, L(59) + 0.1, title="TRANSLATION CHAIN",
                  lines=("German -> Hungarian -> Romanian -> Serbian", "Clumsy by day · Fatal in the dark"),
                  accent=RUST, title_size=125, body_size=90))
    film.add(Stamp("CLUMSY", BX + 1500, BY + 7900, size=280, rot=-7, t_in=L(61) + 0.2, z=80))
    film.add(Chalk(BX - 1200, BY + 10600, [L(63), L(64), L(65), L(66)], height=220, gap=90, rgb=CREAM, width=20))
    film.add(Card(BX - 1200, BY + 12200, 2600, 1500, L(64) + 0.1, title="DISEASE & HEAT",
                  lines=("Dysentery & malaria", "Rotting rations"), accent=RUST, title_size=125, body_size=88))
    p14_babel = film.add(Print("P14", BX + 2200, BY + 12200, 2100, rot=1.2, t_in=L(67) + 0.1,
                               label="ILL EMPEROR", label_t=L(67) + 0.4))
    p03_spahi = film.add(Print("P03", BX, BY + 15200, 2300, rot=-1.3, t_in=L(69) + 0.1,
                               label="FEAR OF SPAHIS", label_t=L(70) + 0.1))

    hold(L(47), E(47), BX, BY - 1600, 0.80, -0.3, 2400, 0.55)
    hold(L(48), E(50), -2500, -1500, 0.30, 0.0, 8500, 0.30)
    hold(L(51), E(55), BX - 950, BY + 2200, 0.54, 0.2, 4200, 0.48)
    hold(L(56), E(58), BX, BY + 5800, 0.80, -0.3, 2400, 0.55)
    hold(L(59), E(62), BX, BY + 8000, 0.72, 0.2, 2800, 0.55)
    hold(L(63), E(66), BX - 1200, BY + 11500, 0.72, -0.3, 2600, 0.55)
    hold(L(67), E(68), BX + 2200, BY + 12200, 0.82, 0.4, 2200, 0.58)
    hold(L(69), E(72), BX, BY + 15200, 0.78, -0.3, 2400, 0.58)

    # ============================================================ T05: SCHNAPPS (73-98)
    SX, SY = -19500, 14500
    film.add(BigText("SEPTEMBER 21, 1788", SX, SY - 1800, 440, L(73) + 0.1,
                     type_on=0.5, bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    p09_s = film.add(Print("P09", SX - 2200, SY + 400, 2600, rot=-1.2, t_in=L(75) + 0.1,
                           label="HUNGARIAN HUSSARS", label_t=L(75) + 0.4))
    film.add(Stamp("NO ENEMY", SX - 2200, SY + 400, size=290, rot=-8, t_in=L(77) + 0.2, z=80))
    p10_s = film.add(Print("P10", SX + 2000, SY + 400, 2200, rot=1.4, t_in=L(79) + 0.1,
                           label="PLUM SCHNAPPS (ȚUICĂ)", label_t=L(80) + 0.1))
    film.add(PenMark("ellipse", SX + 2000, SY + 400, 2300, 2800, t_in=L(82) + 0.2, dur=0.6, width=22, rot=1.4))
    p08_s = film.add(Print("P08", SX - 2200, SY + 3600, 2100, rot=1.1, t_in=L(84) + 0.1,
                           label="INFANTRY PATROL", label_t=L(84) + 0.4))
    film.add(StringLine((SX - 2200, SY + 2600), (SX + 2000, SY + 1200), t_in=L(85) + 0.1, dur=0.7, sag=0.05, width=16, persist=True))
    film.add(Stamp("REFUSED", SX + 2000, SY + 400, size=310, rot=8, t_in=L(88) + 0.2, z=80))
    film.add(BigText("FORTIFIED BOOZE", SX + 2000, SY + 3600, 420, L(92) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))

    hold(L(73), E(74), SX, SY - 1600, 0.78, -0.3, 2400, 0.55)
    hold(L(75), E(78), SX - 2200, SY + 400, 0.80, -0.4, 2200, 0.55)
    hold(L(79), E(83), SX + 2000, SY + 400, 0.80, 0.4, 2200, 0.55)
    hold(L(84), E(87), SX - 1200, SY + 2800, 0.72, 0.2, 2600, 0.55)
    hold(L(88), E(91), SX + 2000, SY + 400, 0.84, 0.3, 2200, 0.58)
    hold(L(92), E(98), SX + 1000, SY + 2400, 0.62, 0.0, 3400, 0.50)

    # ============================================================ T06: THE SHOT (99-112)
    TX6, TY6 = -7000, 16500
    film.add(BigText("ONE GUNSHOT", TX6 - 2200, TY6 - 1400, 480, L(100) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    cue("boom", L(100) + 0.1, 0.6)
    film.add(BigText("TURCI! TURCI!", TX6 + 2400, TY6 - 1400, 560, L(105) + 0.1,
                     rgb=(220, 45, 38)))
    film.add(Stamp("BLIND PANIC", TX6, TY6 + 800, size=340, rot=-7, t_in=L(107) + 0.2, z=80))
    film.add(Stamp("ROUT", TX6 + 2400, TY6 + 1800, size=320, rot=6, t_in=L(112) + 0.1, z=80))

    hold(L(99), E(103), TX6 - 2200, TY6 - 1400, 0.82, -0.4, 2400, 0.60)
    hold(L(104), E(106), TX6 + 2400, TY6 - 1400, 0.84, 0.5, 2200, 0.62)
    hold(L(107), E(112), TX6 + 400, TY6 + 600, 0.66, 0.0, 3200, 0.55)

    # ============================================================ T07: HALT! -> ALLAH! (113-170)
    HX7, HY7 = 6500, 16500
    film.add(BigText("HALT! HALT!", HX7 - 3200, HY7 - 1600, 560, L(120) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(PenMark("strike", HX7 - 3200, HY7 - 1800, 3600, 0, t_in=L(122) + 0.2, dur=0.4, width=28))
    film.add(BigText("ALLAH! ALLAH!", HX7 - 3200, HY7 + 200, 620, L(124) + 0.1,
                     rgb=(220, 45, 38)))
    film.add(Card(HX7 + 1600, HY7 - 800, 2600, 1600, L(125) + 0.1, title="MASS HYSTERIA",
                  lines=("Reciprocal friendly fire", "Regiments fire in the dark"), accent=RUST, title_size=130, body_size=90))
    p11_7 = film.add(Print("P11", HX7 + 5800, HY7 - 800, 2800, rot=1.3, t_in=L(135) + 0.1,
                           label="ARTILLERY PARK", label_t=L(135) + 0.4))
    film.add(Stamp("POINT-BLANK FIRE", HX7 + 5800, HY7 - 800, size=290, rot=-8, t_in=L(141) + 0.2, z=80))
    film.add(Card(HX7 + 5800, HY7 + 2200, 2600, 1500, L(143) + 0.1, title="CANISTER SHOT",
                  lines=("Giant shotgun shell", "Shreds tents & wagons"), accent=RUST, title_size=130, body_size=88))
    film.add(Card(HX7 + 1600, HY7 + 2200, 2600, 1500, L(147) + 0.1, title="SUPPLY STAMPEDE",
                  lines=("Horses & draft oxen", "Exploding ammo wagons"), accent=RUST, title_size=130, body_size=88))
    film.add(BigText("KNOCKED INTO CREEK", HX7 - 3200, HY7 + 2800, 420, L(165) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Stamp("SWALLOWED", HX7 + 1600, HY7 + 2200, size=290, rot=7, t_in=L(162) + 0.1, z=80))

    hold(L(113), E(119), HX7 - 3200, HY7 - 800, 0.72, -0.3, 2800, 0.55)
    hold(L(120), E(123), HX7 - 3200, HY7 - 1600, 0.84, 0.3, 2200, 0.58)
    hold(L(124), E(126), HX7 - 3200, HY7 + 100, 0.84, -0.4, 2400, 0.60)
    hold(L(127), E(134), HX7 + 1600, HY7 - 800, 0.76, 0.3, 2600, 0.55)
    hold(L(135), E(142), HX7 + 5800, HY7 - 650, 0.72, -0.3, 2400, 0.58)
    hold(L(143), E(146), HX7 + 5800, HY7 + 2200, 0.80, 0.4, 2400, 0.58)
    hold(L(147), E(158), HX7 + 1600, HY7 + 2200, 0.76, -0.3, 2600, 0.55)
    hold(L(159), E(170), HX7 - 3200, HY7 + 2800, 0.78, 0.3, 2600, 0.58)

    # ============================================================ T08: AFTERMATH (171-185)
    AX, AY = 21500, 6500
    film.add(BigText("SEPTEMBER 22 · SUNRISE", AX, AY - 1800, 420, L(171) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    film.add(Stamp("DISSOLVED", AX, AY - 400, size=340, rot=-7, t_in=L(175) + 0.2, z=80))
    p02_after = film.add(Print("P02", AX + 3800, AY + 400, 2800, rot=1.2, t_in=L(176) + 0.1,
                               label="SEPT 24 · OTTOMANS ARRIVE", label_t=L(176) + 0.4))
    film.add(BigText("ABSOLUTE SILENCE", AX + 3800, AY + 2800, 420, L(179) + 0.1,
                     rgb=CREAM))
    film.add(Stamp("CAPTURED WITHOUT A FIGHT", AX + 3800, AY + 400, size=250, rot=-6, t_in=L(184) + 0.2, z=80))

    hold(L(171), E(175), AX, AY - 800, 0.74, -0.3, 2800, 0.55)
    hold(L(176), E(180), AX + 3800, AY + 1000, 0.76, 0.3, 2600, 0.55)
    hold(L(181), E(185), AX + 3800, AY + 400, 0.80, -0.2, 2600, 0.58)

    # ============================================================ T09: TRUTH & LESSON (186-224)
    LX, LY = 21500, -4500
    film.add(Counter(LX, LY - 1600, 620, 1200, L(193) + 0.1, dur=1.2, prefix="150 – ", caption="ARCHIVAL CASUALTIES"))
    film.add(BigText("OPERATIONAL COLLAPSE", LX + 4200, LY - 1600, 400, L(195) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))
    p13_9 = film.add(Print("P13", LX + 4200, LY + 600, 2900, rot=-1.2, t_in=L(196) + 0.1,
                           label="BELGRADE · 1789", label_t=L(196) + 0.4))
    film.add(Stamp("PARALYZED", LX + 4200, LY + 600, size=310, rot=7, t_in=L(198) + 0.1, z=80))

    p14_9 = film.add(Print("P14", LX, LY + 1200, 2000, rot=1.3, t_in=L(200) + 0.1,
                           label="DIED 1790 · AGE 48", label_t=L(202) + 0.1))
    epi_doc = film.add(PaperDoc(LX + 4200, LY + 4000, 2500, 3000, rot=-1.2, t_in=L(204) + 0.1,
                                rows=12, sentence_row=5, sentence_size=88,
                                header=(("VIENNA · 1790", 120, "serif"), ("REQUESTED EPITAPH", 76, "mono")),
                                sentence="Here lies Joseph the Second, who failed in all he undertook."))
    spans9 = epi_doc.phrase_spans(res, "failed in all he undertook.")
    for k, ((ex, ey), ew) in enumerate(spans9):
        film.add(PenMark("highlight", ex, ey - 24, ew + 40, 0, t_in=L(206) + 0.1 + 0.2 * k, dur=0.35, width=100, rot=-1.2, seed=11 + k))

    film.add(Card(LX, LY + 4500, 2500, 1500, L(209) + 0.1, title="COMMUNICATION & TRUST",
                  lines=("100,000 moving parts", "Zero shared language"), accent=RUST, title_size=120, body_size=86))
    film.add(BigText("FEAR · PANIC · PARANOIA", LX, LY + 6800, 400, L(216) + 0.1,
                     bar=HILITE, bar_h=0.92, rgb=DARK_INK, shadow=False))

    hold(L(186), E(194), LX, LY - 1400, 0.74, -0.3, 2800, 0.55)
    hold(L(195), E(199), LX + 4200, LY + 200, 0.74, 0.3, 2800, 0.55)
    hold(L(200), E(203), LX, LY + 1200, 0.80, -0.3, 2400, 0.58)
    hold(L(204), E(207), LX + 4200, LY + 4000, 0.78, 0.4, 2400, 0.58)
    hold(L(208), E(215), LX, LY + 4500, 0.74, -0.2, 2800, 0.55)
    hold(L(216), E(217), LX, LY + 6800, 0.80, 0.3, 2400, 0.58)

    # Final pull-back across the entire cork wall
    shot(L(218), 1000, 1500, 0.056, 0.0, 42000, 0.15)
    shot(doc.duration - 0.2, 1000, 1500, 0.054, 0.0, 42000, 0.15)

    return film
