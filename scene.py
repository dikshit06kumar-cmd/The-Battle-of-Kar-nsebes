"""The Ghost Army (1944-1945) — Documentary Scene (v2, zero overlaps / timecode-synced)."""
from __future__ import annotations
import json
from pathlib import Path

from engine import (
    BigText,
    Card,
    Counter,
    Film,
    GeoMap,
    PaperDoc,
    Print,
    RegionFill,
    Route,
    Stamp,
    XMarker,
)

# ---------- Map geometry & place helpers ----------
MAP_X = -20000
MAP_Y = 0
MAP_PATH = Path(__file__).resolve().parent / "assets" / "prep" / "map_western_europe.json"
_MAP_DATA = json.loads(MAP_PATH.read_text(encoding="utf-8"))
_PLACES = _MAP_DATA["places"]


def mp(name: str) -> tuple[float, float]:
    px, py = _PLACES[name]
    return (MAP_X + px * 100000.0, MAP_Y + py * 100000.0)


def build_film(doc):
    film = Film(doc.duration, fps=30, look="wall")
    L = doc.L

    # Track photo usage so NO photo is ever repeated.
    used_photos: list[str] = []

    def add_photo(key: str, x: float, y: float, w: float, t_in: float, t_out: float | None,
                  rot: float = 0.0, label: str | None = None, label_t: float | None = None):
        if key in used_photos:
            raise ValueError(f"Duplicate photo {key}!")
        used_photos.append(key)
        film.add(Print(
            key, x, y, w=w, rot=rot, t_in=t_in, t_out=t_out,
            label=label, label_t=label_t, pin=True,
        ))

    _prev_cam = None

    def cut(t: float, x: float, y: float, z: float, rot: float = 0.0, radius: float = 3800, strength: float = 0.44):
        """Hold previous shot until just before t, then snap/glide cleanly to (x, y, z)."""
        nonlocal _prev_cam
        if _prev_cam is not None:
            px, py, pz, prot, prad, pstr = _prev_cam
            t_hold = max(0.0, t - 0.20)
            film.shot(t_hold, px, py, pz, rot=prot, radius=prad, strength=pstr)
        film.shot(t, x, y, z, rot=rot, radius=radius, strength=strength)
        _prev_cam = (x, y, z, rot, radius, strength)

    # =========================================================================
    # BASE GEO MAP (used in Ch2, Ch6, Ch7, Ch8, Ch9 — never zoomed out at end)
    # =========================================================================
    gmap = GeoMap(doc.map("western_europe"), 100000, origin=(MAP_X, MAP_Y), t_in=L(9) - 0.5)
    film.add(gmap)
    film.add(RegionFill(gmap, ["France", "Belgium", "Luxembourg", "Netherlands"],
                        (216, 162, 64), t_in=L(9) - 0.4, t_out=L(120) + 0.5, alpha=0.92, sfx=False))
    film.add(RegionFill(gmap, ["United Kingdom"],
                        (182, 190, 180), t_in=L(9) - 0.4, t_out=L(120) + 0.5, alpha=0.90, sfx=False))
    film.add(RegionFill(gmap, ["Germany"],
                        (188, 188, 182), t_in=L(9) - 0.4, t_out=L(120) + 0.5, alpha=0.90, sfx=False))

    # Helper for cork-board beats: centered cleanly in 3840x2160 world, zoom=0.72
    # At zoom=0.72, visible viewport is 5333 x 3000.
    # Every beat fades out cleanly (t_out = next_start + 0.12) before the next beat arrives.
    CORK_X, CORK_Y = 6000.0, 0.0

    def cork_solo_photo(idx: int, key: str, title: str | None = None,
                        rot: float = -1.2, w: float = 2500, z: float = 0.72,
                        bar: tuple[int, int, int] | None = None):
        t0 = max(0.0, L(idx) - 0.10)
        t1 = L(idx + 1) + 0.12
        if title:
            add_photo(key, CORK_X - 1050, CORK_Y, w=2100, t_in=t0, t_out=t1, rot=rot)
            film.add(BigText(title, CORK_X + 1250, CORK_Y, 130, t_in=t0 + 0.15, t_out=t1,
                             rules=True, bar=bar))
        else:
            add_photo(key, CORK_X, CORK_Y, w=w, t_in=t0, t_out=t1, rot=rot)
        cut(L(idx) + 0.05, CORK_X, CORK_Y, z, rot=rot * 0.25)

    def cork_photo_card(idx: int, key: str, card_title: str, lines: list[str],
                        accent=(176, 24, 20), rot: float = -1.2, z: float = 0.70):
        t0 = max(0.0, L(idx) - 0.10)
        t1 = L(idx + 1) + 0.12
        tsize = 105 if len(card_title) > 16 else 125
        bsize = 64 if max((len(x) for x in lines), default=0) > 28 else 74
        add_photo(key, CORK_X - 1100, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=rot)
        film.add(Card(CORK_X + 1200, CORK_Y, 2200, 1250, t_in=t0 + 0.15, t_out=t1,
                      title=card_title, lines=lines, accent=accent, rot=-rot * 0.5,
                      title_size=tsize, body_size=bsize))
        cut(L(idx) + 0.05, CORK_X, CORK_Y, z, rot=0.0)

    def cork_card(idx: int, title: str, lines: list[str], accent=(176, 24, 20),
                  rot: float = 0.8, z: float = 0.76):
        t0 = max(0.0, L(idx) - 0.10)
        t1 = L(idx + 1) + 0.12
        tsize = min(135, max(82, int(2450 / max(1, len(title)) * 1.35)))
        max_ln = max((len(x) for x in lines), default=1)
        bsize = min(80, max(58, int(2450 / max_ln * 1.45)))
        film.add(Card(CORK_X, CORK_Y, 2850, 1420, t_in=t0, t_out=t1,
                      title=title, lines=lines, accent=accent, rot=rot,
                      title_size=tsize, body_size=bsize))
        cut(L(idx) + 0.05, CORK_X, CORK_Y, z, rot=rot * 0.2)

    def cork_counter(idx: int, value: int, caption: str, prefix: str = "", suffix: str = "",
                     key: str | None = None, title: str | None = None, z: float = 0.72):
        t0 = max(0.0, L(idx) - 0.10)
        t1 = L(idx + 1) + 0.12
        if key:
            add_photo(key, CORK_X - 1100, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=-1.2)
            film.add(Counter(CORK_X + 1200, CORK_Y - 120, 320, value, t_in=t0 + 0.15, t_out=t1,
                             prefix=prefix, suffix=suffix, caption=caption))
            if title:
                film.add(BigText(title, CORK_X + 1200, CORK_Y + 420, 110, t_in=t0 + 0.3, t_out=t1,
                                 bar=(176, 24, 20)))
        else:
            film.add(Counter(CORK_X, CORK_Y - 80, 380, value, t_in=t0, t_out=t1,
                             prefix=prefix, suffix=suffix, caption=caption))
            if title:
                film.add(BigText(title, CORK_X, CORK_Y + 480, 120, t_in=t0 + 0.25, t_out=t1,
                                 bar=(176, 24, 20)))
        cut(L(idx) + 0.05, CORK_X, CORK_Y, z, rot=0.0)

    def cork_bigtext(idx: int, text: str, sub: str | None = None,
                     bar: tuple[int, int, int] | None = (176, 24, 20), z: float = 0.76):
        t0 = max(0.0, L(idx) - 0.10)
        t1 = L(idx + 1) + 0.12
        y0 = CORK_Y - 140 if sub else CORK_Y
        film.add(BigText(text, CORK_X, y0, 180, t_in=t0, t_out=t1, rules=True, bar=bar))
        if sub:
            film.add(BigText(sub, CORK_X, CORK_Y + 260, 105, t_in=t0 + 0.25, t_out=t1,
                             rgb=(220, 214, 202), bar=None))
        cut(L(idx) + 0.05, CORK_X, CORK_Y, z, rot=0.0)

    # =========================================================================
    # CHAPTER 1: OPENING (Beats 1-8, 0.0s - 41.0s)
    # =========================================================================
    # 1: WWII deadliest conflict, 70M+
    add_photo("P27", CORK_X - 1100, CORK_Y, w=2050, t_in=0.0, t_out=L(2) + 0.12, rot=-1.4)
    film.add(BigText("WORLD WAR II", CORK_X + 1200, CORK_Y - 380, 140, t_in=0.1, t_out=L(2) + 0.12,
                     bar=(176, 24, 20)))
    film.add(Counter(CORK_X + 1200, CORK_Y + 120, 340, 70, t_in=0.6, t_out=L(2) + 0.12,
                     suffix="M+", caption="HUMAN FATALITIES"))
    cut(0.0, CORK_X, CORK_Y, 0.72)

    # 2: Critical battles on Western Front
    cork_solo_photo(2, "P01", "WESTERN FRONT", rot=1.2, bar=(176, 24, 20))
    # 3: Didn't have real tanks, artillery, almost never fired a live bullet
    cork_card(3, "NO REAL WEAPONS", [
        "No real tanks",
        "No real artillery",
        "Almost never fired a live bullet",
    ], accent=(176, 24, 20))
    # 4: 1,100 men, painters, illustrators, sound engineers
    cork_counter(4, 1100, "PAINTERS · ILLUSTRATORS · SOUND ENGINEERS", key="P09")
    # 5: Architects, actors recruited from art schools across America
    cork_solo_photo(5, "P37", "ARTISTS & ACTORS", rot=-1.5, bar=(206, 98, 34))
    # 6: Fooled German high command across 22 battlefield operations
    cork_counter(6, 22, "BATTLEFIELD OPERATIONS", key="P02", title="FOOLED GERMAN COMMAND")
    # 7: 93-lb inflatable Shermans, 500-lb loudspeakers, fake radio networks
    cork_card(7, "THE GHOST ARMY", [
        "93-lb rubber Shermans",
        "500-lb loudspeakers",
        "Fake radio networks",
    ], accent=(206, 98, 34), rot=-0.6)
    # 8: Literally full of hot air
    t0, t1 = L(8) - 0.10, L(9) + 0.12
    add_photo("P03", CORK_X - 1050, CORK_Y, w=2100, t_in=t0, t_out=t1, rot=1.0)
    film.add(Stamp("FULL OF HOT AIR", CORK_X + 1200, CORK_Y, size=150, rot=-7.0, t_in=t0 + 0.35, t_out=t1))
    cut(L(8) + 0.05, CORK_X, CORK_Y, 0.72)

    # =========================================================================
    # CHAPTER 2: ATLANTIC WALL & FORTITUDE (Beats 9-21, 41.0s - 107.0s) — MAP
    # =========================================================================
    # Map center for Western Europe overview: (-21000, -1200), zoom=0.38
    ch2_end = L(22) - 0.15

    # 9: Early 1944
    film.add(BigText("EARLY 1944", MAP_X - 2400, MAP_Y - 2400, 175, t_in=L(9) - 0.1, t_out=L(10) + 0.1,
                     bar=(176, 24, 20)))
    cut(L(9) + 0.05, MAP_X - 1500, MAP_Y - 1200, 0.38)

    # 10: Atlantic Wall, concrete pillboxes, artillery
    add_photo("P28", MAP_X + 2200, MAP_Y - 1200, w=3200, t_in=L(10) - 0.1, t_out=L(11) + 0.1, rot=1.2)
    film.add(BigText("ATLANTIC WALL", MAP_X - 2800, MAP_Y - 2200, 160, t_in=L(10), t_out=L(12) + 0.1,
                     bar=(176, 24, 20)))
    cut(L(10) + 0.05, MAP_X - 400, MAP_Y - 1200, 0.38)

    # 11: Millions of landmines, Norway to Spanish border
    add_photo("P04", MAP_X + 2200, MAP_Y - 1200, w=3200, t_in=L(11) - 0.1, t_out=L(12) + 0.1, rot=-1.0)
    film.add(BigText("NORWAY TO SPAIN", MAP_X - 2800, MAP_Y - 1000, 130, t_in=L(11), t_out=L(12) + 0.1))
    cut(L(11) + 0.05, MAP_X - 400, MAP_Y - 1200, 0.38)

    # 12: Rundstedt and Rommel
    add_photo("P30", MAP_X - 3000, MAP_Y - 1200, w=2800, t_in=L(12) - 0.1, t_out=L(13) + 0.1,
              rot=-1.4, label="ROMMEL")
    add_photo("P31", MAP_X + 1800, MAP_Y - 1200, w=2800, t_in=L(12) + 0.1, t_out=L(13) + 0.1,
              rot=1.4, label="RUNDSTEDT")
    cut(L(12) + 0.05, MAP_X - 600, MAP_Y - 1200, 0.38)

    # 13: Seal off beachhead
    add_photo("P29", MAP_X - 600, MAP_Y - 1200, w=3600, t_in=L(13) - 0.1, t_out=L(14) + 0.1, rot=0.8)
    cut(L(13) + 0.05, MAP_X - 600, MAP_Y - 1200, 0.40)

    # 14: Operation Fortitude, Patton in SE England
    pdc = mp("Pas-de-Calais")
    se_eng = (MAP_X - 1800, MAP_Y - 3800)
    film.add(BigText("OPERATION FORTITUDE", MAP_X - 2600, MAP_Y - 4000, 150, t_in=L(14) - 0.1, t_out=L(17) + 0.1,
                     bar=(176, 24, 20)))
    add_photo("P15", MAP_X + 2200, MAP_Y - 2600, w=2800, t_in=L(14) - 0.1, t_out=L(15) + 0.1,
              rot=1.0, label="GEN. PATTON")
    cut(L(14) + 0.05, MAP_X - 400, MAP_Y - 2600, 0.38)

    # 15: Fake planes, mock barracks, fake radio
    add_photo("P05", MAP_X - 2800, MAP_Y - 2000, w=2900, t_in=L(15) - 0.1, t_out=L(16) + 0.1, rot=-1.2)
    add_photo("P06", MAP_X + 2000, MAP_Y - 2000, w=2900, t_in=L(15) + 0.15, t_out=L(16) + 0.1, rot=1.2)
    cut(L(15) + 0.05, MAP_X - 400, MAP_Y - 2200, 0.38)

    # 16: Pas-de-Calais, not Normandy
    film.add(XMarker(pdc[0], pdc[1], label="PAS-DE-CALAIS", side="right", t_in=L(16) - 0.1, t_out=ch2_end, size=1.1))
    film.add(Route(se_eng, pdc, t_in=L(16), dur=1.0, bend=-0.22, width=12, t_out=ch2_end))
    cut(L(16) + 0.05, pdc[0] + 400, pdc[1] - 400, 0.40)

    # 17: Hitler pinned reserves for weeks after June 6, 1944 (Normandy)
    norm = mp("Normandy")
    film.add(XMarker(norm[0], norm[1], label="NORMANDY · JUNE 6", side="left", t_in=L(17) - 0.1, t_out=ch2_end, size=1.1))
    add_photo("P32", norm[0] + 2800, norm[1] + 500, w=3200, t_in=L(17) - 0.1, t_out=L(18) + 0.1, rot=1.0)
    cut(L(17) + 0.05, norm[0] + 900, norm[1], 0.40)

    # 18: Real divisions had to pull out in secret
    add_photo("P07", norm[0] + 2400, norm[1] + 400, w=3400, t_in=L(18) - 0.1, t_out=L(19) + 0.1, rot=-0.8)
    cut(L(18) + 0.05, norm[0] + 900, norm[1], 0.40)

    # 19: Left a gaping hole
    add_photo("P33", norm[0] + 2400, norm[1] + 400, w=3200, t_in=L(19) - 0.1, t_out=L(20) + 0.1, rot=1.0)
    film.add(BigText("GAPING HOLE IN THE LINE", norm[0] - 1000, norm[1] - 1300, 140,
                     t_in=L(19), t_out=L(20) + 0.1, bar=(176, 24, 20)))
    cut(L(19) + 0.05, norm[0] + 800, norm[1] - 200, 0.40)

    # 20: Panzer counterattack could split armies
    add_photo("P34", norm[0] + 2400, norm[1] + 400, w=3200, t_in=L(20) - 0.1, t_out=L(21) + 0.1, rot=-1.0)
    film.add(BigText("PANZER COUNTERATTACK", norm[0] - 1000, norm[1] - 1300, 140,
                     t_in=L(20), t_out=L(21) + 0.1, bar=(176, 24, 20)))
    cut(L(20) + 0.05, norm[0] + 800, norm[1] - 200, 0.40)

    # 21: Mimic division of 15-20,000 men for 3-4 days, then vanish
    film.add(Counter(norm[0] + 1200, norm[1] - 200, 420, 20000, t_in=L(21) - 0.1, t_out=ch2_end,
                     prefix="15,000–", caption="GHOST DIVISION SIZE"))
    film.add(BigText("3–4 DAYS · THEN VANISH", norm[0] + 1200, norm[1] + 650, 130,
                     t_in=L(21) + 0.3, t_out=ch2_end, bar=(206, 98, 34)))
    cut(L(21) + 0.05, norm[0] + 1000, norm[1], 0.40)

    # =========================================================================
    # CHAPTER 3: BIRTH OF THE 23RD & ARTISTS (Beats 22-31, 107.0s - 162.0s)
    # =========================================================================
    cork_photo_card(22, "P08", "JANUARY 1944", [
        "Col. Billy Harris",
        "Maj. Ralph Ingersoll",
        "23rd HQ Special Troops",
    ], accent=(176, 24, 20))
    cork_solo_photo(23, "P35", "PRATT INSTITUTE", rot=1.2, bar=(206, 98, 34))
    cork_photo_card(24, "P36", "ART SCHOOLS & STUDIOS", [
        "Cooper Union",
        "Art Students League NY",
        "Madison Ave & Hollywood",
    ], accent=(58, 84, 122))
    cork_card(25, "PVT. BILL BLASS", [
        "Later built a fashion empire",
        "Designed battlefield camouflage",
    ], accent=(176, 24, 20))
    cork_card(26, "ELLSWORTH KELLY", [
        "Celebrated minimalist painter",
        "Studied light & shadow on decoys",
    ], accent=(206, 98, 34))
    cork_card(27, "ARTHUR SINGER", [
        "Famous bird guide illustrator",
        "Painted foliage on fake vehicles",
    ], accent=(58, 110, 72))
    cork_card(28, "ART KANE", [
        "Shot the 1958 jazz photograph",
        "Worked in visual deception",
    ], accent=(58, 84, 122))

    # 29: 82 officers + 1,023 enlisted men
    t0, t1 = L(29) - 0.10, L(30) + 0.12
    film.add(Counter(CORK_X - 1150, CORK_Y - 100, 380, 82, t_in=t0, t_out=t1, caption="OFFICERS"))
    film.add(Counter(CORK_X + 1150, CORK_Y - 100, 380, 1023, t_in=t0 + 0.2, t_out=t1, caption="ENLISTED MEN"))
    cut(L(29) + 0.05, CORK_X, CORK_Y, 0.72)

    cork_card(30, "VISUAL & SOUND UNITS", [
        "603rd Engineer Camouflage Bn",
        "3132nd Signal Service Co.",
    ], accent=(176, 24, 20))
    cork_card(31, "RADIO & SECURITY UNITS", [
        "Signal Company Special",
        "406th Combat Engineer Co.",
    ], accent=(58, 84, 122))

    # =========================================================================
    # CHAPTER 4: INFLATABLE M4 SHERMAN (Beats 32-46, 162.0s - 237.0s)
    # =========================================================================
    cork_solo_photo(32, "P10", "INFLATABLE M4 SHERMAN", rot=-1.2, bar=(176, 24, 20))
    cork_card(33, "EARLY DECOYS", [
        "Crude wood and burlap",
        "Slow to build",
        "Easy to break",
    ], accent=(206, 98, 34))
    cork_counter(34, 93, "POUNDS · RUBBER SHERMAN", suffix=" LB", title="GOODYEAR & FIRESTONE")
    cork_solo_photo(35, "P11", "TWO MEN · ONE BAG", rot=1.0, bar=(58, 84, 122))
    cork_counter(36, 20, "MINUTES TO INFLATE", suffix=" MIN", title="CANVAS TURRET & WOOD GUN")

    # 37: Howitzers & anti-aircraft guns
    t0, t1 = L(37) - 0.10, L(38) + 0.12
    add_photo("P38", CORK_X - 1150, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=-1.2)
    add_photo("P39", CORK_X + 1150, CORK_Y, w=2050, t_in=t0 + 0.15, t_out=t1, rot=1.2)
    cut(L(37) + 0.05, CORK_X, CORK_Y, 0.70)

    cork_bigtext(38, "AT 10 FEET: OBVIOUSLY FAKE", "RUBBER SAGGED · NO STEEL BOLTS")
    cork_solo_photo(39, "P40", "FROM THOUSANDS OF FEET", rot=-1.0, bar=(58, 84, 122))
    cork_solo_photo(40, "P12", "EXACT SCALE & SHADOW", rot=1.2, bar=(176, 24, 20))
    cork_solo_photo(41, "P41", "TREE LINES & HEDGES", rot=-1.1, bar=(58, 110, 72))
    cork_solo_photo(42, "P42", "IMPERFECT CAMOUFLAGE", rot=1.0, bar=(206, 98, 34))

    # 43: Analysts read it as authentic
    t0, t1 = L(43) - 0.10, L(44) + 0.12
    film.add(Card(CORK_X - 800, CORK_Y, 2100, 1100, t_in=t0, t_out=t1,
                  title="GERMAN ANALYSTS", lines=["Trained to spot flaws", "Flipped-up corner = real"],
                  accent=(58, 110, 72)))
    film.add(Stamp("AUTHENTIC", CORK_X + 1250, CORK_Y, size=160, rot=-8.0, t_in=t0 + 0.3, t_out=t1, rgb=(44, 120, 62)))
    cut(L(43) + 0.05, CORK_X, CORK_Y, 0.70)

    cork_counter(44, 30, "TONNE TANK TRACKS CARVED", suffix=" T", title="406TH TRACKMAKERS")
    cork_card(45, "LIFTING A 30-TONNE TANK", [
        "Two men carried it like a sofa",
        "Until an officer yelled: DROP IT!",
    ], accent=(176, 24, 20))
    cork_bigtext(46, "BEFORE A FARMER SAW THE IMPOSSIBLE")

    # =========================================================================
    # CHAPTER 5: SONIC, RADIO & ATMOSPHERE (Beats 47-77, 237.0s - 380.0s)
    # =========================================================================
    cork_bigtext(47, "FOG & BAD WEATHER", "PLANES COULDN'T FLY")
    cork_solo_photo(48, "P43", "PARABOLIC MICROPHONES", rot=-1.2, bar=(58, 84, 122))
    cork_card(49, "3132ND SIGNAL CO.", [
        "Partnered with Bell Telephone Labs",
        "Acoustic battlefield deception",
    ], accent=(176, 24, 20))
    cork_solo_photo(50, "P44", "WIRE RECORDERS", rot=1.2, bar=(206, 98, 34))
    cork_card(51, "REAL ARMOUR SOUNDS", [
        "Diesel engines in freezing mud",
        "Treads on cobblestones",
        "Men digging foxholes",
    ], accent=(58, 84, 122))
    cork_solo_photo(52, "P55", "MARCHING & PONTOONS", rot=-1.0, bar=(176, 24, 20))
    cork_solo_photo(53, "P45", "16-INCH DISCS & SPOOLS", rot=1.2, bar=(206, 98, 34))
    cork_counter(54, 500, "POUND SPEAKERS ON HALF-TRACKS", suffix=" LB", key="P13")
    cork_counter(55, 15, "MILE ACOUSTIC RANGE", suffix=" MI", title="ACROSS RIVER VALLEYS")
    cork_card(56, "500 YARDS DOWN THE ROAD", [
        "Faded idling tanks from truck to truck",
        "Created moving column illusion",
    ], accent=(58, 84, 122))
    cork_bigtext(57, "WHOLE COLUMN: LEFT TO RIGHT")

    cork_solo_photo(58, "P46", "RADIO NETWORKS", rot=-1.2, bar=(58, 84, 122))
    cork_solo_photo(59, "P47", "MORSE CODE 'FIST'", rot=1.2, bar=(206, 98, 34))

    # 60: German index cards
    t0, t1 = L(60) - 0.10, L(61) + 0.12
    film.add(PaperDoc(CORK_X, CORK_Y, 2100, 1500, rot=-0.8, t_in=t0, t_out=t1,
                      header=[("GERMAN INTELLIGENCE", 56, "serif"), ("OPERATOR INDEX CARD", 40, "mono")],
                      sentence="Speed, rhythm, pauses, pressure logged per operator.",
                      sentence_row=6, sentence_size=56))
    cut(L(60) + 0.05, CORK_X, CORK_Y, 0.72)

    cork_solo_photo(61, "P14", "FORGING THE FIST", rot=-1.0, bar=(176, 24, 20))
    cork_card(62, "RADIO HANDOFF", [
        "Real division slipped away silently",
        "Ghost Army kept the same call signs",
    ], accent=(58, 84, 122))
    cork_bigtext(63, "ROUTINE RADIO TRAFFIC", bar=(58, 84, 122))
    cork_card(64, "FAKE TRANSMISSIONS", [
        "Requests for socks & grease",
        "Weather reports & patrol skirmishes",
        "Deliberate fake confusion",
    ], accent=(206, 98, 34))

    t0, t1 = L(65) - 0.10, L(66) + 0.12
    add_photo("P48", CORK_X - 1050, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=1.0)
    film.add(Stamp("STILL IN TRENCHES", CORK_X + 1200, CORK_Y, size=140, rot=-6.0,
                   t_in=t0 + 0.25, t_out=t1, rgb=(44, 120, 62)))
    cut(L(65) + 0.05, CORK_X, CORK_Y, 0.72)

    cork_bigtext(66, "ATMOSPHERE · PURE ACTING", bar=(206, 98, 34))
    cork_solo_photo(67, "P49", "FRENCH VILLAGES", rot=-1.2, bar=(176, 24, 20))
    cork_solo_photo(68, "P50", "2 MEN = 30 INFANTRY", rot=1.2, bar=(206, 98, 34))
    cork_card(69, "IN THE WOODS", [
        "Changed bumper stencils",
        "Swapped shoulder patches",
        "Drove back 20 minutes later",
    ], accent=(58, 110, 72))
    cork_solo_photo(70, "P51", "FAKE GENERAL STARS", rot=-1.0, bar=(176, 24, 20))
    cork_card(71, "BISTRO PERFORMANCE", [
        "Unfolded maps with big red arrows",
        "Ordered wine",
        "Whispered loud enough for the waiter",
    ], accent=(206, 98, 34))
    cork_bigtext(72, "'MAIN PUSH READY BY DAWN'")
    cork_bigtext(73, "1 HOUR TO GERMAN BUNKER", bar=(58, 84, 122))
    cork_card(74, "DANGEROUSLY CLOSE", [
        "Within enemy artillery range",
        "Only rubber and canvas for cover",
    ], accent=(176, 24, 20))
    cork_solo_photo(75, "P52", ".50 CALIBRE ONLY", rot=1.0, bar=(176, 24, 20))
    cork_bigtext(76, "1,100 LIGHTLY ARMED ARTISTS")
    cork_bigtext(77, "NORMANDY TO THE RHINE", bar=(206, 98, 34))

    # =========================================================================
    # CHAPTER 6: BREST — AUGUST 1944 (Beats 78-86, 380.0s - 425.0s) — MAP
    # =========================================================================
    brest = mp("Brest")
    ch6_end = L(87) - 0.15
    film.add(XMarker(brest[0], brest[1], label="BREST · AUG 1944", side="left",
                     t_in=L(78) - 0.1, t_out=ch6_end, size=1.1))
    add_photo("P16", brest[0] + 2700, brest[1] - 400, w=3200, t_in=L(78) - 0.1, t_out=L(79) + 0.1, rot=-1.0)
    cut(L(78) + 0.05, brest[0] + 800, brest[1] - 200, 0.38)

    # 79: 38,000 German troops under Ramcke
    add_photo("P53", brest[0] + 1000, brest[1] - 400, w=2300, t_in=L(79) - 0.1, t_out=L(80) + 0.1,
              rot=-1.0, label="GEN. RAMCKE")
    film.add(Counter(brest[0] + 3800, brest[1] - 400, 360, 38000, t_in=L(79), t_out=L(80) + 0.1,
                     caption="GERMAN DEFENDERS"))
    cut(L(79) + 0.05, brest[0] + 2200, brest[1] - 300, 0.38)

    # 80: Gen Troy Middleton 8th Corps
    add_photo("P54", brest[0] + 1000, brest[1] - 400, w=2300, t_in=L(80) - 0.1, t_out=L(81) + 0.1,
              rot=1.0, label="GEN. MIDDLETON")
    film.add(BigText("AUG 25 · 8TH CORPS", brest[0] + 3800, brest[1] - 400, 140,
                     t_in=L(80), t_out=L(81) + 0.1, bar=(58, 84, 122)))
    cut(L(80) + 0.05, brest[0] + 2200, brest[1] - 300, 0.38)

    # 81: Draw attention to flanks
    add_photo("P17", brest[0] + 2700, brest[1] - 400, w=3200, t_in=L(81) - 0.1, t_out=L(82) + 0.1, rot=1.0)
    cut(L(81) + 0.05, brest[0] + 1200, brest[1] - 300, 0.38)

    # 82: Pretending to be 6th Armoured
    film.add(Card(brest[0] + 2600, brest[1] - 300, 3400, 1700, t_in=L(82) - 0.1, t_out=L(83) + 0.1,
                  title="PHANTOM 6TH ARMOURED",
                  lines=["Real division withdrew 2 weeks prior", "Impersonated 2 tank battalions"],
                  accent=(176, 24, 20)))
    cut(L(82) + 0.05, brest[0] + 1800, brest[1] - 300, 0.38)

    # 83: Inflated dummy tanks, sounds, radio
    add_photo("P18", brest[0] + 2700, brest[1] - 400, w=3200, t_in=L(83) - 0.1, t_out=L(84) + 0.1, rot=-0.8)
    cut(L(83) + 0.05, brest[0] + 1200, brest[1] - 300, 0.38)

    # 84-86: Did not surrender, 27 days, fell Sept 18
    film.add(BigText("RAMCKE HELD OUT", brest[0] + 2600, brest[1] - 400, 160,
                     t_in=L(84) - 0.1, t_out=L(85) + 0.1, bar=(176, 24, 20)))
    cut(L(84) + 0.05, brest[0] + 1800, brest[1] - 300, 0.38)

    film.add(Counter(brest[0] + 2600, brest[1] - 400, 420, 27, t_in=L(85) - 0.1, t_out=L(86) + 0.1,
                     suffix=" DAYS", caption="38,000 TROOPS HELD"))
    cut(L(85) + 0.05, brest[0] + 1800, brest[1] - 300, 0.38)

    film.add(Stamp("FELL SEPT 18, 1944", brest[0] + 2600, brest[1] - 300, size=180, rot=-6.0,
                   t_in=L(86) - 0.1, t_out=ch6_end, rgb=(176, 24, 20)))
    cut(L(86) + 0.05, brest[0] + 1800, brest[1] - 300, 0.38)

    # =========================================================================
    # CHAPTER 7: OPERATION BETTENBERG (Beats 87-96, 425.0s - 480.0s) — MAP
    # =========================================================================
    lux = mp("Luxembourg")
    metz = mp("Metz")
    ch7_end = L(97) - 0.15
    # Center camera cleanly on Luxembourg/Metz so Pas-de-Calais (already faded out!) never clips!
    cam7_x, cam7_y = lux[0] + 800, lux[1] + 200
    film.add(XMarker(lux[0], lux[1], label="LUXEMBOURG", side="left", t_in=L(87) - 0.1, t_out=ch7_end, size=1.05))
    film.add(XMarker(metz[0], metz[1], label="METZ", side="left", t_in=L(87) - 0.1, t_out=ch7_end, size=1.05))
    film.add(BigText("OP. BETTENBERG · SEPT 1944", cam7_x + 400, lux[1] - 1800, 150,
                     t_in=L(87) - 0.1, t_out=L(90) + 0.1, bar=(176, 24, 20)))
    cut(L(87) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(Counter(cam7_x + 2200, lux[1] + 100, 380, 50, t_in=L(88) - 0.1, t_out=L(89) + 0.1,
                     suffix=" MI", caption="GAP IN THE LINE"))
    cut(L(88) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(Counter(cam7_x + 2200, lux[1] + 100, 380, 70, t_in=L(89) - 0.1, t_out=L(90) + 0.1,
                     suffix=" MI", caption="TO NEAREST CORPS"))
    cut(L(89) + 0.05, cam7_x, cam7_y, 0.40)

    add_photo("P19", cam7_x + 2200, lux[1] + 100, w=3000, t_in=L(90) - 0.1, t_out=L(91) + 0.1,
              rot=0.8, label="BETTEMBOURG")
    cut(L(90) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(Card(cam7_x + 2200, lux[1] + 100, 3200, 1600, t_in=L(91) - 0.1, t_out=L(92) + 0.1,
                  title="PHANTOM 6TH ARMOURED",
                  lines=["Reinforced 43rd Cavalry", "Drew pressure off Metz"],
                  accent=(58, 84, 122)))
    cut(L(91) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(Counter(cam7_x + 2200, lux[1] + 100, 380, 7, t_in=L(92) - 0.1, t_out=L(93) + 0.1,
                     suffix=" DAYS", caption="PLANNED 60 HRS · HELD 7 DAYS"))
    cut(L(92) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(BigText("HOWITZERS & SOUND TRUCKS", cam7_x + 2000, lux[1] + 100, 130,
                     t_in=L(93) - 0.1, t_out=L(94) + 0.1, bar=(206, 98, 34)))
    cut(L(93) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(BigText("SMOKE & SENTRIES IN FOG", cam7_x + 2000, lux[1] + 100, 130,
                     t_in=L(94) - 0.1, t_out=L(95) + 0.1, bar=(58, 84, 122)))
    cut(L(94) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(Stamp("NEVER ATTACKED", cam7_x + 2000, lux[1] + 100, size=170, rot=-6.0,
                   t_in=L(95) - 0.1, t_out=L(96) + 0.1, rgb=(44, 120, 62)))
    cut(L(95) + 0.05, cam7_x, cam7_y, 0.40)

    film.add(BigText("DIVERSION WORKED", cam7_x + 2000, lux[1] + 100, 145,
                     t_in=L(96) - 0.1, t_out=ch7_end, bar=(44, 120, 62)))
    cut(L(96) + 0.05, cam7_x, cam7_y, 0.40)

    # =========================================================================
    # CHAPTER 8: BATTLE OF THE BULGE / OP. KODAK (Beats 97-105, 480.0s - 523.0s) — MAP
    # =========================================================================
    bast = mp("Bastogne")
    ch8_end = L(106) - 0.15
    cam8_x, cam8_y = bast[0] + 900, bast[1] - 100
    film.add(XMarker(bast[0], bast[1], label="BASTOGNE", side="left", t_in=L(97) - 0.1, t_out=ch8_end, size=1.1))
    film.add(BigText("DEC 16, 1944 · THE BULGE", cam8_x + 400, bast[1] - 1800, 145,
                     t_in=L(97) - 0.1, t_out=L(99) + 0.1, bar=(176, 24, 20)))
    cut(L(97) + 0.05, cam8_x, cam8_y, 0.40)

    add_photo("P56", cam8_x + 2100, bast[1] - 100, w=2900, t_in=L(98) - 0.1, t_out=L(99) + 0.1, rot=-1.0)
    film.add(Counter(cam8_x - 1600, bast[1] + 1100, 320, 250000, t_in=L(98), t_out=L(99) + 0.1,
                     caption="GERMAN OFFENSIVE"))
    cut(L(98) + 0.05, cam8_x, cam8_y, 0.40)

    film.add(Route(metz, bast, t_in=L(99) - 0.1, dur=1.0, bend=0.18, width=12, t_out=ch8_end))
    film.add(BigText("PATTON MARCHED NORTH", cam8_x + 2100, bast[1] - 100, 140,
                     t_in=L(99), t_out=L(100) + 0.1, bar=(58, 84, 122)))
    cut(L(99) + 0.05, cam8_x, cam8_y, 0.40)

    add_photo("P57", cam8_x + 2100, bast[1] - 100, w=3000, t_in=L(100) - 0.1, t_out=L(101) + 0.1,
              rot=1.0, label="101ST AIRBORNE")
    cut(L(100) + 0.05, cam8_x, cam8_y, 0.40)

    add_photo("P20", cam8_x + 2100, bast[1] - 100, w=3000, t_in=L(101) - 0.1, t_out=L(102) + 0.1, rot=-1.0)
    cut(L(101) + 0.05, cam8_x, cam8_y, 0.40)

    film.add(BigText("OPERATION KODAK · DEC 22", cam8_x + 400, bast[1] - 1800, 145,
                     t_in=L(102) - 0.1, t_out=ch8_end, bar=(176, 24, 20)))
    film.add(Card(cam8_x + 2100, bast[1] - 100, 3100, 1600, t_in=L(102), t_out=L(103) + 0.1,
                  title="RADIO-ONLY DECEPTION",
                  lines=["No inflatable tanks", "No sound trucks in snow"],
                  accent=(176, 24, 20)))
    cut(L(102) + 0.05, cam8_x, cam8_y, 0.40)

    add_photo("P21", cam8_x + 2100, bast[1] - 100, w=3000, t_in=L(103) - 0.1, t_out=L(104) + 0.1, rot=0.8)
    cut(L(103) + 0.05, cam8_x, cam8_y, 0.40)

    film.add(Card(cam8_x + 2100, bast[1] - 100, 3100, 1600, t_in=L(104) - 0.1, t_out=L(105) + 0.1,
                  title="MASKED PATTON'S MOVE",
                  lines=["Faked 80th & 4th Armoured", "Sitting near Eckendorf"],
                  accent=(58, 84, 122)))
    cut(L(104) + 0.05, cam8_x, cam8_y, 0.40)

    add_photo("P22", cam8_x + 2100, bast[1] - 100, w=2900, t_in=L(105) - 0.1, t_out=ch8_end, rot=-1.0)
    film.add(Stamp("SIEGE BROKEN", cam8_x - 1200, bast[1] + 1000, size=170, rot=-7.0,
                   t_in=L(105) + 0.25, t_out=ch8_end, rgb=(44, 120, 62)))
    cut(L(105) + 0.05, cam8_x, cam8_y, 0.40)

    # =========================================================================
    # CHAPTER 9: OPERATION VIERSEN & RHINE (Beats 106-119, 523.0s - 591.0s) — MAP
    # =========================================================================
    wesel = mp("Wesel")
    ch9_end = L(120) - 0.15
    cam9_x, cam9_y = wesel[0] - 800, wesel[1] + 200
    film.add(XMarker(wesel[0], wesel[1], label="WESEL · RHINE", side="right", t_in=L(106) - 0.1, t_out=ch9_end, size=1.1))
    # Keep OPERATION VIERSEN well inside viewport (wesel[1] - 1400, NOT clipped at top edge!)
    film.add(BigText("OP. VIERSEN · MARCH 1945", cam9_x, wesel[1] - 1450, 145,
                     t_in=L(106) - 0.1, t_out=ch9_end, bar=(176, 24, 20)))
    cut(L(106) + 0.05, cam9_x, cam9_y, 0.40)

    add_photo("P58", cam9_x - 2100, wesel[1] + 400, w=2300, t_in=L(107) - 0.1, t_out=L(108) + 0.1,
              rot=-1.0, label="MONTGOMERY")
    film.add(BigText("OPERATION PLUNDER", cam9_x + 1200, wesel[1] + 1200, 140,
                     t_in=L(107), t_out=L(108) + 0.1, bar=(58, 84, 122)))
    cut(L(107) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(Counter(cam9_x - 1600, wesel[1] + 400, 380, 40000, t_in=L(108) - 0.1, t_out=L(109) + 0.1,
                     caption="30TH & 79TH DIVISIONS"))
    cut(L(108) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(BigText("IMPERSONATE TWO DIVISIONS", cam9_x - 1400, wesel[1] + 500, 145,
                     t_in=L(109) - 0.1, t_out=L(110) + 0.1, bar=(206, 98, 34)))
    cut(L(109) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(Counter(cam9_x - 1600, wesel[1] + 400, 420, 10, t_in=L(110) - 0.1, t_out=L(111) + 0.1,
                     suffix=" MI", caption="SOUTH OF REAL CROSSING"))
    cut(L(110) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(Counter(cam9_x - 1600, wesel[1] + 400, 420, 600, t_in=L(111) - 0.1, t_out=L(112) + 0.1,
                     suffix="+", caption="DECOYS DEPLOYED"))
    cut(L(111) + 0.05, cam9_x, cam9_y, 0.40)

    add_photo("P23", cam9_x - 2200, wesel[1] + 400, w=2700, t_in=L(112) - 0.1, t_out=L(113) + 0.1, rot=-1.0)
    film.add(Card(cam9_x + 1500, wesel[1] + 900, 2900, 1500, t_in=L(112) + 0.1, t_out=L(113) + 0.1,
                  title="FAKE BUILDUP", lines=["Tanks & artillery parks", "Canvas field hospitals", "Painted ammo crates"],
                  accent=(176, 24, 20)))
    cut(L(112) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(BigText("SMOKE SCREENS & DARKNESS", cam9_x - 1000, wesel[1] + 600, 140,
                     t_in=L(113) - 0.1, t_out=L(114) + 0.1, bar=(58, 84, 122)))
    cut(L(113) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(BigText("ASSAULT CRAFT & PONTOONS", cam9_x - 1000, wesel[1] + 600, 140,
                     t_in=L(114) - 0.1, t_out=L(115) + 0.1, bar=(206, 98, 34)))
    cut(L(114) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(Card(cam9_x - 1200, wesel[1] + 600, 3200, 1600, t_in=L(115) - 0.1, t_out=L(116) + 0.1,
                  title="TWO DIVISION NETWORKS",
                  lines=["Faked headquarters", "Regiments & artillery battalions"],
                  accent=(58, 84, 122)))
    cut(L(115) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(BigText("GERMAN RECON FOOLED", cam9_x - 1000, wesel[1] + 600, 145,
                     t_in=L(116) - 0.1, t_out=L(117) + 0.1, bar=(176, 24, 20)))
    cut(L(116) + 0.05, cam9_x, cam9_y, 0.40)

    film.add(Stamp("SHIFTED 10 MI SOUTH", cam9_x - 1000, wesel[1] + 600, size=165, rot=-6.0,
                   t_in=L(117) - 0.1, t_out=L(118) + 0.1, rgb=(176, 24, 20)))
    cut(L(117) + 0.05, cam9_x, cam9_y, 0.40)

    add_photo("P24", cam9_x - 1800, wesel[1] + 500, w=3200, t_in=L(118) - 0.1, t_out=L(119) + 0.1,
              rot=-0.8, label="MARCH 23 · WESEL")
    cut(L(118) + 0.05, cam9_x, cam9_y, 0.40)

    add_photo("P25", cam9_x - 2400, wesel[1] + 500, w=2600, t_in=L(119) - 0.1, t_out=ch9_end, rot=-1.2)
    add_photo("P59", cam9_x + 1400, wesel[1] + 700, w=2400, t_in=L(119) + 0.15, t_out=ch9_end, rot=1.2)
    cut(L(119) + 0.05, cam9_x, cam9_y, 0.40)

    # =========================================================================
    # CHAPTER 10: COST, SECRECY & LEGACY (Beats 120-140, 591.0s - 693.152s) — CORK
    # (NO final zoomed-out map pull-back!)
    # =========================================================================
    # 120: 3 killed, 30 wounded
    t0, t1 = L(120) - 0.10, L(121) + 0.12
    film.add(Counter(CORK_X - 1100, CORK_Y - 100, 380, 3, t_in=t0, t_out=t1, caption="KILLED IN ACTION"))
    film.add(Counter(CORK_X + 1100, CORK_Y - 100, 380, 30, t_in=t0 + 0.2, t_out=t1, caption="WOUNDED"))
    cut(L(120) + 0.05, CORK_X, CORK_Y, 0.72)

    cork_counter(121, 30000, "ESTIMATED AMERICAN LIVES SAVED", prefix="15,000–")
    cork_bigtext(122, "DRAWING FIRE AWAY", "PLUGGING GAPS · MISLEADING ATTACKS")
    cork_card(123, "A FULL LIFE AHEAD", [
        "Tens of thousands came home",
        "Married and raised children",
    ], accent=(58, 110, 72))
    cork_solo_photo(124, "P60", "88MM SHELL AVOIDED", rot=-1.2, bar=(176, 24, 20))
    cork_bigtext(125, "ALL NIGHT IN THE RAIN", "RUBBER TANK & WIRE RECORDER")
    cork_card(126, "MAY 1945 · NO PARADES", [
        "No ticker tape parades",
        "No headlines, no medals",
    ], accent=(176, 24, 20))

    # 127: Pentagon classified top secret + NDA (ZERO StringLines!)
    t0, t1 = L(127) - 0.10, L(128) + 0.12
    add_photo("P61", CORK_X - 1250, CORK_Y, w=1900, t_in=t0, t_out=t1, rot=-1.2, label="THE PENTAGON")
    film.add(PaperDoc(CORK_X + 1150, CORK_Y, 1950, 1450, rot=0.8, t_in=t0 + 0.1, t_out=t1,
                      header=[("THE PENTAGON · 1945", 52, "serif"), ("TOP SECRET CLASSIFICATION", 38, "mono")],
                      sentence="Mission classified top secret. Personnel bound by non-disclosure.",
                      sentence_row=6, sentence_size=52))
    film.add(Stamp("TOP SECRET", CORK_X + 1150, CORK_Y + 320, size=145, rot=-8.0, t_in=t0 + 0.45, t_out=t1))
    cut(L(127) + 0.05, CORK_X, CORK_Y, 0.70)

    cork_bigtext(128, "BOUND TO SILENCE", "NOT EVEN WIVES OR CHILDREN")
    cork_card(129, "BACK TO ART", [
        "Returned to sketchbooks",
        "Design studios and canvas",
    ], accent=(58, 84, 122))
    cork_counter(130, 50, "YEARS OF SILENCE", suffix="+ YRS")
    cork_bigtext(131, "'CAMOUFLAGE & LOGISTICS'", bar=(206, 98, 34))

    # 132: 1996 declassified + Joe Biden 2022
    t0, t1 = L(132) - 0.10, L(133) + 0.12
    add_photo("P62", CORK_X - 1050, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=-1.0)
    film.add(Stamp("DECLASSIFIED · 1996", CORK_X + 1200, CORK_Y, size=140, rot=-6.0,
                   t_in=t0 + 0.25, t_out=t1, rgb=(44, 120, 62)))
    cut(L(132) + 0.05, CORK_X, CORK_Y, 0.72)

    cork_card(133, "2022 · CONGRESSIONAL GOLD MEDAL", [
        "Highest civilian honour",
        "Awarded to surviving veterans",
    ], accent=(206, 98, 34))
    cork_solo_photo(134, "P63", "IN THE HISTORY BOOKS", rot=1.0, bar=(58, 110, 72))
    cork_bigtext(135, "THE 20TH CENTURY", bar=(58, 84, 122))
    cork_card(136, "IMAGINATION OVER VIOLENCE", [
        "1,100 dreamers, painters,",
        "and sound engineers",
    ], accent=(206, 98, 34))
    cork_bigtext(137, "ART AS SALVATION", bar=(176, 24, 20))
    cork_counter(138, 30000, "LIVES SAVED")
    cork_card(139, "THE IMPOSSIBLE MADE REAL", [
        "An air compressor,",
        "a paintbrush, and courage",
    ], accent=(206, 98, 34))

    # 140: Clean closing visual — Congressional Gold Medal + subscribe (NO zoomed-out map!)
    t0 = L(140) - 0.10
    t1 = doc.duration
    add_photo("P26", CORK_X - 1050, CORK_Y, w=2100, t_in=t0, t_out=t1, rot=-0.8)
    film.add(Card(CORK_X + 1200, CORK_Y, 2050, 1150, t_in=t0 + 0.15, t_out=t1,
                  title="THE GHOST ARMY",
                  lines=["1944 – 1945", "Subscribe for more stories"],
                  accent=(206, 98, 34), rot=0.6))
    cut(L(140) + 0.05, CORK_X, CORK_Y, 0.72)

    return film
