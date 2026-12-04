"""The Pig War (1859) — Documentary Scene v2 (68 unique images, tight voiceover sync)."""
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
    Stamp,
    XMarker,
)

MAP_X = -25000.0
MAP_Y = 0.0
MAP_K = 220000.0
MAP_PATH = Path(__file__).resolve().parent / "assets" / "prep" / "map_pacific_northwest.json"
_MAP_DATA = json.loads(MAP_PATH.read_text(encoding="utf-8"))
_PLACES = _MAP_DATA["places"]


def mp(name: str) -> tuple[float, float]:
    px, py = _PLACES[name]
    return (MAP_X + px * MAP_K, MAP_Y + py * MAP_K)


def build_film(doc):
    film = Film(doc.duration, fps=30, look="wall")
    L = doc.L
    W = doc.W

    used_photos: list[str] = []

    def add_photo(key: str, x: float, y: float, w: float, t_in: float, t_out: float | None,
                  rot: float = 0.0, label: str | None = None, label_t: float | None = None):
        if key in used_photos:
            raise ValueError(f"Duplicate photo {key}!")
        used_photos.append(key)
        info = doc.meta.get(key)
        if info and info["h"] > info["w"]:
            w = min(w, int(1950 * (info["w"] / info["h"])))
        film.add(Print(
            key, x, y, w=w, rot=rot, t_in=t_in, t_out=t_out,
            label=label, label_t=label_t, pin=True,
        ))

    _prev_cam = None

    def cut(t: float, x: float, y: float, z: float, rot: float = 0.0, radius: float = 3800, strength: float = 0.44):
        """Hold previous shot until just before t, then snap/glide cleanly to (x, y, z)."""
        nonlocal _prev_cam
        t_arr = max(0.0, t)
        if _prev_cam is not None:
            px, py, pz, prot, prad, pstr = _prev_cam
            film.shot(max(0.0, t_arr - 0.18), px, py, pz, rot=prot, radius=prad, strength=pstr)
        film.shot(t_arr, x, y, z, rot=rot, radius=radius, strength=strength)
        _prev_cam = (x, y, z, rot, radius, strength)

    # =========================================================================
    # BASE GEO MAP: Pacific Northwest (used in Ch2 & Ch8, never zoomed out at end)
    # =========================================================================
    gmap = GeoMap(doc.map("pacific_northwest"), MAP_K, origin=(MAP_X, MAP_Y), t_in=L(12) - 0.5)
    film.add(gmap)
    film.add(RegionFill(gmap, ["United States of America"], (216, 162, 64), t_in=L(12) - 0.4, alpha=0.92, sfx=False))
    film.add(RegionFill(gmap, ["Canada"], (182, 190, 180), t_in=L(12) - 0.4, alpha=0.90, sfx=False))

    CORK_X, CORK_Y = 6000.0, 120000.0

    def beat_span(idx: int) -> tuple[float, float]:
        t0 = max(0.0, L(idx) - 0.18)
        t1 = (L(idx + 1) - 0.16) if idx < 104 else doc.duration
        return t0, t1

    def cork_photo(idx: int, key: str, title: str | None = None,
                   rot: float = -1.2, w: float = 2500, z: float = 0.72,
                   bar: tuple[int, int, int] | None = (176, 24, 20)):
        t0, t1 = beat_span(idx)
        if title:
            tsize = min(130, max(86, int(1950 / max(1, len(title)) * 1.45)))
            add_photo(key, CORK_X - 1050, CORK_Y, w=2100, t_in=t0, t_out=t1, rot=rot)
            film.add(BigText(title, CORK_X + 1250, CORK_Y, tsize, t_in=t0 + 0.08, t_out=t1,
                             rules=True, bar=bar))
        else:
            add_photo(key, CORK_X, CORK_Y, w=w, t_in=t0, t_out=t1, rot=rot)
        cut(L(idx) - 0.08, CORK_X, CORK_Y, z, rot=rot * 0.25)

    def cork_photo_card(idx: int, key: str, card_title: str, lines: list[str],
                        accent=(176, 24, 20), rot: float = -1.2, z: float = 0.70):
        t0, t1 = beat_span(idx)
        tsize = min(125, max(80, int(1850 / max(1, len(card_title)) * 1.35)))
        max_ln = max((len(x) for x in lines), default=1)
        bsize = min(74, max(54, int(1850 / max_ln * 1.45)))
        add_photo(key, CORK_X - 1100, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=rot)
        film.add(Card(CORK_X + 1200, CORK_Y, 2200, 1250, t_in=t0 + 0.08, t_out=t1,
                      title=card_title, lines=lines, accent=accent, rot=-rot * 0.5,
                      title_size=tsize, body_size=bsize))
        cut(L(idx) - 0.08, CORK_X, CORK_Y, z, rot=0.0)

    def cork_card(idx: int, title: str, lines: list[str], accent=(176, 24, 20),
                  rot: float = 0.8, z: float = 0.76):
        t0, t1 = beat_span(idx)
        tsize = min(135, max(82, int(2450 / max(1, len(title)) * 1.35)))
        max_ln = max((len(x) for x in lines), default=1)
        bsize = min(80, max(58, int(2450 / max_ln * 1.45)))
        film.add(Card(CORK_X, CORK_Y, 2850, 1420, t_in=t0, t_out=t1,
                      title=title, lines=lines, accent=accent, rot=rot,
                      title_size=tsize, body_size=bsize))
        cut(L(idx) - 0.08, CORK_X, CORK_Y, z, rot=rot * 0.2)

    def cork_counter(idx: int, value: int, caption: str, prefix: str = "", suffix: str = "",
                     key: str | None = None, title: str | None = None, z: float = 0.72):
        t0, t1 = beat_span(idx)
        if key:
            add_photo(key, CORK_X - 1100, CORK_Y, w=2050, t_in=t0, t_out=t1, rot=-1.2)
            film.add(Counter(CORK_X + 1200, CORK_Y - 120, 320, value, t_in=t0 + 0.08, t_out=t1,
                             prefix=prefix, suffix=suffix, caption=caption))
            if title:
                film.add(BigText(title, CORK_X + 1200, CORK_Y + 420, 105, t_in=t0 + 0.18, t_out=t1,
                                 bar=(176, 24, 20)))
        else:
            film.add(Counter(CORK_X, CORK_Y - 80, 380, value, t_in=t0, t_out=t1,
                             prefix=prefix, suffix=suffix, caption=caption))
            if title:
                film.add(BigText(title, CORK_X, CORK_Y + 480, 115, t_in=t0 + 0.15, t_out=t1,
                                 bar=(176, 24, 20)))
        cut(L(idx) - 0.08, CORK_X, CORK_Y, z, rot=0.0)

    def cork_bigtext(idx: int, text: str, sub: str | None = None,
                     bar: tuple[int, int, int] | None = (176, 24, 20), z: float = 0.76):
        t0, t1 = beat_span(idx)
        tsize = min(175, max(105, int(4200 / max(1, len(text)) * 1.45)))
        y0 = CORK_Y - 140 if sub else CORK_Y
        film.add(BigText(text, CORK_X, y0, tsize, t_in=t0, t_out=t1, rules=True, bar=bar))
        if sub:
            film.add(BigText(sub, CORK_X, CORK_Y + 260, 100, t_in=t0 + 0.15, t_out=t1,
                             rgb=(220, 214, 202), bar=None))
        cut(L(idx) - 0.08, CORK_X, CORK_Y, z, rot=0.0)

    # =========================================================================
    # CHAPTER 1: HOOK & THE 49TH PARALLEL (Beats 1-11, 0.0s - 52.0s)
    # =========================================================================
    cork_photo(1, "P01", "1859 · ON THE BRINK", rot=-1.2, bar=(176, 24, 20))
    cork_photo_card(2, "P36", "NOT OVER EMPIRES OR GOLD", [
        "Not over slavery or trade",
        "Not over a king, flag, or gold mine",
    ], accent=(176, 24, 20))
    cork_photo(3, "P02", "OVER A PIG", rot=1.2, bar=(206, 98, 34))
    cork_counter(4, 2000, "BRITISH SAILORS & MARINES", suffix="+", key="P03", title="WARSHIPS DEPLOYED")
    cork_photo(5, "P37", "POINTED AT A TINY ISLAND", rot=-1.0, bar=(58, 84, 122))
    cork_photo(6, "P04", "CANNONS AIMED", rot=1.0, bar=(176, 24, 20))

    # 7: Only casualty was the pig
    t0, t1 = beat_span(7)
    film.add(Counter(CORK_X - 750, CORK_Y, 380, 1, t_in=t0, t_out=t1, caption="TOTAL CASUALTIES"))
    film.add(Stamp("ONE PIG", CORK_X + 1000, CORK_Y, size=180, rot=-7.0,
                   t_in=max(t0 + 0.1, W(7, "pig") - 0.15), t_out=t1))
    cut(L(7) - 0.08, CORK_X, CORK_Y, 0.72)

    cork_photo(8, "P38", "STRANGER THAN IT STARTED", rot=-1.0, bar=(58, 84, 122))
    cork_photo(9, "P05", "49TH PARALLEL", rot=1.0, bar=(58, 84, 122))
    cork_photo_card(10, "P39", "THE TIDY STORY", [
        "Two friendly neighbours",
        "Polite diplomats & treaties",
        "Line along the 49th parallel",
    ], accent=(58, 84, 122))
    cork_bigtext(11, "ARGUED OVER FOR DECADES", "THE PIG WAR · MOST RIDICULOUS EXAMPLE")

    # =========================================================================
    # CHAPTER 2: THE 1846 OREGON TREATY & TWO CHANNELS (Beats 12-20, 52.0s - 94.0s) — MAP
    # =========================================================================
    ch2_end = L(21) - 0.18
    sji = mp("San Juan Island")
    haro = mp("Haro Strait")
    ros = mp("Rosario Strait")
    par49 = mp("49th Parallel")

    cork_photo_card(12, "P06", "1846 · OREGON TREATY", [
        "Britain & America split",
        "the Pacific Northwest",
    ], accent=(58, 84, 122))

    # 13: Border along 49th parallel
    film.add(XMarker(par49[0], par49[1], label="49TH PARALLEL", side="right",
                     t_in=L(13) - 0.18, t_out=ch2_end, size=1.05))
    film.add(BigText("1846 BORDER LINE", MAP_X - 600, MAP_Y - 2200, 140,
                     t_in=L(13) - 0.15, t_out=L(15) - 0.16, bar=(58, 84, 122)))
    cut(L(13) - 0.08, MAP_X + 600, MAP_Y - 300, 0.36)

    # 14: West to the water, middle of channel from Vancouver Island
    add_photo("P07", MAP_X - 2400, MAP_Y + 400, w=2600, t_in=L(14) - 0.18, t_out=L(15) - 0.16, rot=-1.0)
    cut(L(14) - 0.08, MAP_X, MAP_Y, 0.36)

    # 15: Not one channel — two!
    film.add(BigText("TWO CHANNELS", MAP_X + 600, MAP_Y - 2200, 155,
                     t_in=L(15) - 0.18, t_out=L(17) - 0.16, bar=(176, 24, 20)))
    cut(L(15) - 0.08, MAP_X + 600, MAP_Y, 0.38)

    # 16: Haro Strait (west) vs Rosario Strait (east)
    film.add(XMarker(haro[0], haro[1], label="HARO STRAIT (W)", side="left",
                     t_in=L(16) - 0.18, t_out=ch2_end, size=1.0))
    film.add(XMarker(ros[0], ros[1], label="ROSARIO STRAIT (E)", side="right",
                     t_in=max(L(16), W(16, "Rosario") - 0.15), t_out=ch2_end, size=1.0))
    cut(L(16) - 0.08, MAP_X + 600, MAP_Y + 200, 0.38)

    # 17: Right between them: San Juan Islands
    film.add(XMarker(sji[0], sji[1], label="SAN JUAN ISLANDS", side="bottom",
                     t_in=L(17) - 0.18, t_out=ch2_end, size=1.1))
    add_photo("P08", MAP_X - 2800, MAP_Y + 600, w=2400, t_in=L(17) - 0.15, t_out=L(18) - 0.16, rot=-0.8)
    cut(L(17) - 0.08, MAP_X + 200, MAP_Y + 300, 0.38)

    # 18: Control access to Puget Sound
    pug = mp("Puget Sound")
    film.add(XMarker(pug[0], pug[1], label="PUGET SOUND", side="right",
                     t_in=L(18) - 0.18, t_out=ch2_end, size=1.0))
    cut(L(18) - 0.08, MAP_X + 800, MAP_Y + 1200, 0.38)

    # 19: Haro = American, Rosario = British
    film.add(Card(MAP_X - 2400, MAP_Y - 800, 2900, 1400, t_in=L(19) - 0.18, t_out=L(20) - 0.16,
                  title="THE AMBIGUOUS TREATY",
                  lines=["Haro Strait -> American", "Rosario Strait -> British"],
                  accent=(176, 24, 20), title_size=110, body_size=68))
    cut(L(19) - 0.08, MAP_X - 600, MAP_Y, 0.36)

    # 20: Hole big enough to sail a warship through
    film.add(Stamp("TREATY LOOPHOLE", MAP_X - 1800, MAP_Y - 1200, size=160, rot=-6.0,
                   t_in=L(20) - 0.18, t_out=ch2_end, rgb=(176, 24, 20)))
    cut(L(20) - 0.08, MAP_X - 400, MAP_Y, 0.36)

    # =========================================================================
    # CHAPTER 3: COMPETING CLAIMS & THE PIG (Beats 21-36, 94.0s - 177.0s) — CORK
    # =========================================================================
    cork_photo(21, "P40", "BOTH SIDES CLAIMED IT", rot=-1.0, bar=(206, 98, 34))
    cork_photo(22, "P09", "1853 · HUDSON'S BAY CO.", rot=1.0, bar=(176, 24, 20))
    cork_photo(23, "P10", "BRITISH SHEEP RANCH", rot=-1.0, bar=(58, 110, 72))
    cork_photo(24, "P11", "1859 · US SETTLERS", rot=1.0, bar=(58, 84, 122))
    cork_photo_card(25, "P41", "TAXING BRITISH SHEEP", [
        "Washington Territory claimed it",
        "Tried to tax the company's sheep",
    ], accent=(206, 98, 34))
    cork_photo_card(26, "P42", "ONE ISLAND · TWO LAWS", [
        "Two governments, two rival claims",
        "All it needed was a spark",
    ], accent=(176, 24, 20))
    cork_photo(27, "P12", "LYMAN CUTLAR'S PATCH", rot=-1.2, bar=(58, 110, 72))
    cork_photo(28, "P13", "BIG BLACK BOAR", rot=1.2, bar=(176, 24, 20))
    cork_photo_card(29, "P43", "CHARLES GRIFFIN", [
        "Irishman managing the ranch",
        "Owned the potato-eating boar",
    ], accent=(58, 84, 122))
    cork_photo(30, "P44", "JUNE 15, 1859", rot=-1.0, bar=(206, 98, 34))
    cork_photo(31, "P45", "ONE RIFLE SHOT · PIG DEAD", rot=1.0, bar=(176, 24, 20))

    # 32-33: $10 vs $100
    cork_counter(32, 10, "CUTLAR OFFERED", prefix="$", key="P46", title="COMPENSATION OFFERED")
    cork_counter(33, 100, "GRIFFIN DEMANDED", prefix="$", title="TRESPASSING DISPUTE")

    cork_photo_card(34, "P47", "INSULTS & ESCALATION", [
        "Griffin's bosses got involved",
        "British threatened arrest",
    ], accent=(176, 24, 20))
    cork_photo(35, "P14", "BRITISH TRIAL THREAT", rot=-1.0, bar=(176, 24, 20))
    cork_photo(36, "P48", "SETTLERS PANICKED", rot=1.0, bar=(206, 98, 34))

    # =========================================================================
    # CHAPTER 4: HARNEY, PICKETT & THE ESCALATION (Beats 37-60, 177.0s - 294.0s)
    # =========================================================================
    t0, t1 = beat_span(37)
    film.add(PaperDoc(CORK_X, CORK_Y, 2100, 1500, rot=-0.8, t_in=t0, t_out=t1,
                      header=[("SAN JUAN SETTLERS · 1859", 50, "serif"), ("PETITION FOR PROTECTION", 38, "mono")],
                      sentence="American citizens request immediate United States military protection.",
                      sentence_row=6, sentence_size=52))
    cut(L(37) - 0.08, CORK_X, CORK_Y, 0.72)

    cork_photo(38, "P15", "GEN. WILLIAM S. HARNEY", rot=-1.2, bar=(176, 24, 20))
    cork_photo(39, "P16", "SEMINOLE WAR VETERAN", rot=1.2, bar=(206, 98, 34))
    cork_photo(40, "P49", "HARNEY SAW AN OPPORTUNITY", rot=-1.0, bar=(176, 24, 20))
    cork_photo(41, "P17", "CAPT. GEORGE PICKETT", rot=1.0, bar=(176, 24, 20))
    cork_counter(42, 66, "U.S. SOLDIERS LANDED", key="P50", title="JULY 27, 1859")
    cork_photo(43, "P18", "GOV. JAMES DOUGLAS", rot=1.0, bar=(58, 84, 122))
    cork_photo(44, "P51", "'MAKE A BUNKER HILL OF IT'", rot=-1.0, bar=(176, 24, 20))
    cork_bigtext(45, "FIGHT TO THE LAST MAN", "OVERWHELMING ODDS", bar=(176, 24, 20))
    cork_photo(46, "P31", "COMPANY DUG IN", rot=-1.0, bar=(58, 110, 72))
    cork_photo(47, "P19", "ROYAL NAVY WARSHIPS", rot=1.2, bar=(176, 24, 20))
    cork_counter(48, 5, "WARSHIPS OFF SAN JUAN", key="P52", title="FIRST 1 · THEN 3 · SOON 5")
    cork_photo(49, "P34", "HMS TRIBUNE ANCHORED", rot=-1.0, bar=(58, 84, 122))
    cork_photo(50, "P53", "PICKETT REFUSED AGAIN", rot=1.0, bar=(176, 24, 20))
    cork_counter(51, 460, "U.S. SOLDIERS · 14 CANNON", key="P20", title="MID-AUGUST 1859")
    cork_counter(52, 70, "NAVAL GUNS · 5 WARSHIPS", key="P54", title="2,000+ SAILORS & MARINES")
    cork_photo(53, "P55", "FACING AN ENTIRE FLEET", rot=-1.0, bar=(176, 24, 20))
    cork_card(54, "ORDERS & PRIDE", [
        "Both sides had orders",
        "Officers not afraid of a fight",
    ], accent=(176, 24, 20))
    cork_card(55, "ONE SPARK AWAY", [
        "One nervous soldier",
        "One misunderstood bugle call",
        "One itchy trigger finger",
    ], accent=(176, 24, 20))
    cork_bigtext(56, "WAR BETWEEN TWO EMPIRES?", "DOUGLAS WANTED AN ASSAULT", bar=(176, 24, 20))
    cork_photo(57, "P21", "ADM. ROBERT BAYNES", rot=-1.0, bar=(58, 84, 122))
    cork_bigtext(58, "BAINES REFUSED", "LOOKED AT HIS ORDERS", bar=(44, 120, 62))

    t0, t1 = beat_span(59)
    film.add(Card(CORK_X - 750, CORK_Y, 2100, 1150, t_in=t0, t_out=t1,
                  title="ADMIRAL BAYNES",
                  lines=["'Absurd to plunge two great", "nations into war over a pig.'"],
                  accent=(58, 110, 72), title_size=110, body_size=64))
    film.add(Stamp("STAND DOWN", CORK_X + 1250, CORK_Y, size=150, rot=-7.0,
                   t_in=max(t0 + 0.1, W(59, "absurd") - 0.1), t_out=t1, rgb=(44, 120, 62)))
    cut(L(59) - 0.08, CORK_X, CORK_Y, 0.70)

    cork_bigtext(60, "NO WAR OF 1859", "ONE ADMIRAL'S JUDGEMENT", bar=(44, 120, 62))

    # =========================================================================
    # CHAPTER 5: WASHINGTON & WINFIELD SCOTT (Beats 61-68, 294.0s - 335.0s)
    # =========================================================================
    cork_photo(61, "P22", "PRES. JAMES BUCHANAN", rot=-1.2, bar=(58, 84, 122))
    cork_photo(62, "P56", "SLIDING TOWARD CIVIL WAR", rot=1.0, bar=(176, 24, 20))
    cork_photo(63, "P23", "GEN. WINFIELD SCOTT", rot=-1.0, bar=(58, 84, 122))
    cork_counter(64, 73, "YEARS OLD · WAR HERO", title="SOLDIER & DIPLOMAT")
    cork_photo_card(65, "P57", "LATE 1859 · COMPROMISE", [
        "Scott sat down with Gov. Douglas",
        "Worked out a peaceful solution",
    ], accent=(58, 110, 72))
    cork_counter(66, 100, "SOLDIERS PER NATION MAX", title="JOINT OCCUPATION")
    cork_bigtext(67, "HARNEY PULLED OFF THE JOB", bar=(176, 24, 20))
    cork_bigtext(68, "AN UNEXPECTED TURN", bar=(206, 98, 34))

    # =========================================================================
    # CHAPTER 6: 12 YEARS OF PEACEFUL NEIGHBOURS (Beats 69-77, 335.0s - 377.0s)
    # =========================================================================
    cork_counter(69, 12, "YEARS OF JOINT OCCUPATION", suffix=" YRS", key="P58")
    cork_photo_card(70, "P59", "NOT 12 YEARS OF TENSION", [
        "No glaring across muddy fields",
        "Something very different happened",
    ], accent=(58, 110, 72))
    cork_photo(71, "P24", "ROYAL MARINES · NORTH END", rot=-1.0, bar=(176, 24, 20))
    cork_photo(72, "P25", "ENGLISH CAMP · FRIENDS", rot=1.0, bar=(58, 110, 72))
    cork_card(73, "INSTANT FRIENDSHIP", [
        "Visited each other's camps",
        "Shared meals & sports",
        "Threw parties together",
    ], accent=(58, 110, 72))
    cork_photo(74, "P26", "4TH OF JULY · BRITISH GUESTS", rot=-1.2, bar=(58, 84, 122))
    cork_photo(75, "P27", "QUEEN VICTORIA'S BIRTHDAY", rot=1.2, bar=(176, 24, 20))
    cork_photo(76, "P60", "12 YEARS AS NEIGHBOURS", rot=-1.0, bar=(58, 110, 72))
    cork_card(77, "WHO WANTED THE WAR?", [
        "Never between the soldiers",
        "Between people at desks far away",
    ], accent=(206, 98, 34))

    # =========================================================================
    # CHAPTER 7: CIVIL WAR, KAISER'S VERDICT & LEGACY (Beats 78-104, 377.0s - 507.6s)
    # =========================================================================
    cork_photo(78, "P61", "AMERICAN CIVIL WAR · 1861–65", rot=1.0, bar=(176, 24, 20))
    cork_photo(79, "P28", "PICKETT'S CHARGE · GETTYSBURG", rot=-1.0, bar=(176, 24, 20))
    cork_photo(80, "P62", "SETTLING REMAINING DISPUTES", rot=1.0, bar=(58, 84, 122))
    cork_photo(81, "P29", "1871 · TREATY OF WASHINGTON", rot=-1.0, bar=(58, 84, 122))
    cork_photo(82, "P30", "KAISER WILHELM I · REFEREE", rot=1.0, bar=(206, 98, 34))
    cork_photo(83, "P63", "NO STAKE IN THE FIGHT", rot=-1.0, bar=(58, 84, 122))
    cork_photo_card(84, "P64", "COMMISSION OF 3 EXPERTS", [
        "Studied 1846 treaty language",
        "Examined old maps & arguments",
    ], accent=(58, 84, 122))

    # 85-87: Oct 21, 1872 verdict — Map confirmation
    ch8_end = L(88) - 0.18
    film.add(XMarker(haro[0], haro[1], label="HARO STRAIT", side="left",
                     t_in=L(85) - 0.18, t_out=ch8_end, size=1.05))
    film.add(XMarker(sji[0], sji[1], label="SAN JUAN -> U.S.", side="right",
                     t_in=L(86) - 0.15, t_out=ch8_end, size=1.1))
    film.add(BigText("OCTOBER 21, 1872 · VERDICT", MAP_X + 200, MAP_Y - 2100, 145,
                     t_in=L(85) - 0.15, t_out=L(87) - 0.16, bar=(44, 120, 62)))
    cut(L(85) - 0.08, MAP_X + 200, MAP_Y + 200, 0.38)

    film.add(Stamp("U.S. TERRITORY", MAP_X - 1800, MAP_Y - 800, size=170, rot=-6.0,
                   t_in=L(86) - 0.18, t_out=ch8_end, rgb=(44, 120, 62)))
    cut(L(86) - 0.08, MAP_X + 200, MAP_Y + 200, 0.38)

    film.add(BigText("ROYAL MARINES DEPARTED · NOV 1872", MAP_X + 200, MAP_Y + 2100, 120,
                     t_in=L(87) - 0.18, t_out=ch8_end, bar=(58, 84, 122)))
    cut(L(87) - 0.08, MAP_X + 200, MAP_Y + 200, 0.38)

    # Back to Cork for final reflection & outro (Beats 88-104)
    cork_counter(88, 13, "YEARS TO RESOLVE", suffix=" YRS", title="ZERO HUMAN CASUALTIES")
    cork_bigtext(89, "BODY COUNT: ONE PIG", bar=(176, 24, 20))
    cork_photo_card(90, "P65", "HOW THE BORDER WAS DRAWN", [
        "Sloppy treaty language",
        "Local pride & hotheaded general",
    ], accent=(206, 98, 34))
    cork_card(91, "AND ONE SENSIBLE ADMIRAL", [
        "A stubborn farmer",
        "A sensible admiral",
        "And a pig wanting potatoes",
    ], accent=(58, 110, 72))
    cork_photo(92, "P33", "SAN JUAN NATIONAL PARK", rot=-1.0, bar=(58, 110, 72))
    cork_photo(93, "P66", "PEACEFUL ISLAND TODAY", rot=1.0, bar=(58, 110, 72))
    cork_photo(94, "P32", "AMERICAN REDOUBT", rot=-1.0, bar=(58, 84, 122))
    cork_photo(95, "P68", "OVERLOOKING THE WATER", rot=1.0, bar=(58, 84, 122))
    cork_photo_card(96, "P67", "THE LESSON OF HISTORY", [
        "World-changing moments",
        "Often come down to small things",
    ], accent=(58, 84, 122))
    cork_bigtext(97, "THE RIGHT PERSON", "ON THE RIGHT DAY")
    cork_bigtext(98, "COMEDY INSTEAD OF TRAGEDY", bar=(44, 120, 62))
    cork_card(99, "YOUR TURN IN THE COMMENTS", [
        "What's the pettiest thing you've",
        "seen escalate out of control?",
    ], accent=(206, 98, 34))
    cork_card(100, "COMMENT BELOW", [
        "Neighbour feud?",
        "Family argument?",
        "Group chat meltdown?",
    ], accent=(58, 84, 122))
    cork_bigtext(101, "PINNING MY FAVOURITE", "MIGHT BECOME A FUTURE EPISODE")
    cork_bigtext(102, "SUBSCRIBE FOR THE NEXT STORY", bar=(176, 24, 20))
    cork_bigtext(103, "EVEN WEIRDER NEXT TIME", bar=(206, 98, 34))

    # 104: Clean closing visual (NO zoomed-out map!)
    t0, t1 = L(104) - 0.18, doc.duration
    add_photo("P35", CORK_X - 1050, CORK_Y, w=1100, t_in=t0, t_out=t1, rot=-0.8)
    film.add(Card(CORK_X + 1200, CORK_Y, 2150, 1150, t_in=t0 + 0.08, t_out=t1,
                  title="THE PIG WAR · 1859",
                  lines=["Thanks for watching!", "Always keep your pigs fenced in."],
                  accent=(206, 98, 34), rot=0.6, title_size=120, body_size=64))
    cut(L(104) - 0.08, CORK_X, CORK_Y, 0.72)

    return film
