"""The Pig War (1859) — Documentary Scene v3 (All 14 Rules: varied templates, 104 unique visuals, credits, slow 3.5% motion, place/date/name text only)."""
from __future__ import annotations
import json
from pathlib import Path

from engine import (
    BigText,
    Film,
    GeoMap,
    PaperDoc,
    Print,
    RegionFill,
    Route,
    XMarker,
)

PROJ = Path(__file__).resolve().parent
MAP_X = -25000.0
MAP_Y = 0.0
MAP_K = 220000.0
MAP_PATH = PROJ / "assets" / "prep" / "map_pacific_northwest.json"
_MAP_DATA = json.loads(MAP_PATH.read_text(encoding="utf-8"))
_PLACES = _MAP_DATA["places"]

_PHOTOS_META = {
    p["id"]: p for p in json.loads((PROJ / "photos.json").read_text(encoding="utf-8"))["photos"]
}


def mp(name: str) -> tuple[float, float]:
    px, py = _PLACES[name]
    return (MAP_X + px * MAP_K, MAP_Y + py * MAP_K)


def short_credit(pid: str) -> str:
    raw = (_PHOTOS_META.get(pid, {}).get("credit") or "Public Domain").strip()
    raw = raw.replace("Unknown authorUnknown author", "Archival Collection")
    raw = raw.replace("unknown. from the collection of ", "")
    if len(raw) > 42:
        raw = raw[:39].rstrip() + "..."
    return f"Source: {raw}"


def build_film(doc):
    film = Film(doc.duration, fps=30, look="wall")
    L = doc.L

    used_photos: list[str] = []

    def fitted_size(key: str, max_w: float, max_h: float) -> tuple[float, float]:
        info = doc.meta.get(key, {"w": 1600, "h": 1200})
        aspect = info["w"] / max(1, info["h"])
        w = min(max_w, max_h * aspect)
        h = w / aspect
        return w, h

    def add_photo(key: str, x: float, y: float, max_w: float, max_h: float,
                  t_in: float, t_out: float | None, rot: float = 0.0, show_credit: bool = True):
        if key in used_photos:
            raise ValueError(f"Duplicate photo {key}!")
        used_photos.append(key)
        w, h = fitted_size(key, max_w, max_h)
        film.add(Print(key, x, y, w=w, rot=rot, t_in=t_in, t_out=t_out, pin=False, border=0.025))
        if show_credit:
            # Small source credit tucked cleanly below bottom-right corner (>=5% inside frame)
            cx = x if w < 1600 else min(x + w * 0.5 - 260, CORK_X + 1850)
            cy = y + h * 0.5 + 65
            film.add(BigText(
                short_credit(key), cx, cy, 34,
                t_in=t_in, t_out=t_out,
                font="mono", rgb=(212, 206, 196), track=0.02,
                rules=False, grunge=False, shadow=True, z=90, sfx=False,
            ))

    _prev_cam = None

    def slow_beat_cam(t_start: float, t_end: float, x: float, y: float, z: float):
        """Clean cut to beat start + slow 3.5% drift only, consistent brightness."""
        nonlocal _prev_cam
        ts = max(0.0, t_start)
        te = max(ts + 0.1, t_end)
        if _prev_cam is not None and ts > 0.05:
            px, py, pz = _prev_cam
            film.shot(max(0.0, ts - 0.03), px, py, pz, rot=0.0, radius=5200, strength=0.38)
        film.shot(ts, x, y, z, rot=0.0, radius=5200, strength=0.38)
        z_end = z * 1.035  # max 3.5% slow drift
        film.shot(max(ts + 0.05, te - 0.04), x, y, z_end, rot=0.0, radius=5200, strength=0.38)
        _prev_cam = (x, y, z_end)

    # =========================================================================
    # BASE GEO MAP: Pacific Northwest (Ch2 & Ch8, consistent brightness)
    # =========================================================================
    gmap = GeoMap(doc.map("pacific_northwest"), MAP_K, origin=(MAP_X, MAP_Y), t_in=0.0)
    film.add(gmap)
    film.add(RegionFill(gmap, ["United States of America"], (216, 162, 64), t_in=0.0, alpha=0.92, sfx=False))
    film.add(RegionFill(gmap, ["Canada"], (182, 190, 180), t_in=0.0, alpha=0.90, sfx=False))

    CORK_X, CORK_Y = 6000.0, 120000.0

    def span(idx: int) -> tuple[float, float]:
        t0 = max(0.0, L(idx))
        t1 = (L(idx + 1) - 0.02) if idx < 104 else doc.duration
        return t0, t1

    # Template A: Full-screen archival photo (optional minimal place/date/name tag)
    def full_photo(idx: int, key: str, tag: str | None = None, rot: float = 0.0):
        t0, t1 = span(idx)
        add_photo(key, CORK_X, CORK_Y - 120, max_w=3800, max_h=2020, t_in=t0, t_out=t1, rot=rot)
        if tag:
            film.add(BigText(
                tag, CORK_X, CORK_Y + 1090, 74,
                t_in=t0 + 0.04, t_out=t1, font="cond",
                rgb=(248, 245, 238), bar=(168, 26, 22), bar_h=0.62, sfx=False,
            ))
        slow_beat_cam(L(idx), L(idx + 1) if idx < 104 else doc.duration, CORK_X, CORK_Y, 0.72)

    # Template B: Archival photo + clean side label (place, date, or key name only)
    def named_photo(idx: int, key: str, name: str, side: str = "right",
                    bar: tuple[int, int, int] = (168, 26, 22)):
        t0, t1 = span(idx)
        px = CORK_X - 880 if side == "right" else CORK_X + 880
        tx = CORK_X + 1250 if side == "right" else CORK_X - 1250
        add_photo(key, px, CORK_Y, max_w=2450, max_h=2100, t_in=t0, t_out=t1, rot=0.0)
        tsize = min(115, max(72, int(1950 / max(1, len(name)) * 1.45)))
        film.add(BigText(name, tx, CORK_Y, tsize, t_in=t0 + 0.08, t_out=t1, rules=True, bar=bar))
        slow_beat_cam(L(idx), L(idx + 1) if idx < 104 else doc.duration, CORK_X, CORK_Y, 0.72)

    # Template C: Historical Document Close-up
    def doc_closeup(idx: int, title: str, subtitle: str, sentence: str):
        t0, t1 = span(idx)
        film.add(PaperDoc(
            CORK_X, CORK_Y, 2400, 1680, rot=0.0, t_in=t0, t_out=t1,
            header=[(title, 54, "serif"), (subtitle, 40, "mono")],
            sentence=sentence, sentence_row=6, sentence_size=54, pin=False,
        ))
        slow_beat_cam(L(idx), L(idx + 1) if idx < 104 else doc.duration, CORK_X, CORK_Y, 0.76)

    # =========================================================================
    # CHAPTER 1: 1859 & THE 49TH PARALLEL (Beats 1-11)
    # =========================================================================
    full_photo(1, "P01", "1859 · UNITED STATES & BRITISH EMPIRE")
    named_photo(2, "P36", "LONDON · 1859", side="right")
    full_photo(3, "P02", "SAN JUAN ISLAND · 1859")
    named_photo(4, "P03", "ROYAL NAVY", side="left", bar=(58, 84, 122))
    full_photo(5, "P37", "PACIFIC NORTHWEST")
    full_photo(6, "P04")
    named_photo(7, "P13", "JUNE 1859", side="right")
    full_photo(8, "P38", "BRITISH COLUMBIA · 1859")
    full_photo(9, "P05", "49TH PARALLEL")
    named_photo(10, "P39", "PUGET SOUND", side="left", bar=(58, 84, 122))
    full_photo(11, "P69", "WASHINGTON TERRITORY · 1859")

    # =========================================================================
    # CHAPTER 2: OREGON TREATY & TWO CHANNELS (Beats 12-20) — DOC + ANIMATED MAP
    # =========================================================================
    doc_closeup(12, "OREGON TREATY · 1846", "UNITED STATES & GREAT BRITAIN",
                "Boundary along the 49th parallel to the middle of the channel.")

    ch2_end = L(21) + 0.02
    sji = mp("San Juan Island")
    haro = mp("Haro Strait")
    ros = mp("Rosario Strait")
    vic = mp("Victoria")
    par49 = mp("49th Parallel")
    pug = mp("Puget Sound")

    # 13: 49th Parallel marker on map
    film.add(XMarker(par49[0], par49[1], label="49TH PARALLEL", side="right",
                     t_in=L(13) - 0.05, t_out=ch2_end, size=1.05))
    slow_beat_cam(L(13), L(14), MAP_X + 600, MAP_Y - 300, 0.36)

    # 14: Victoria / Vancouver Island channel
    film.add(XMarker(vic[0], vic[1], label="VANCOUVER ISLAND", side="left",
                     t_in=L(14) - 0.05, t_out=ch2_end, size=1.0))
    slow_beat_cam(L(14), L(15), MAP_X, MAP_Y, 0.36)

    # 15-16: Haro Strait (west) & Rosario Strait (east)
    film.add(XMarker(haro[0], haro[1], label="HARO STRAIT", side="left",
                     t_in=L(15) - 0.05, t_out=ch2_end, size=1.0))
    slow_beat_cam(L(15), L(16), MAP_X + 400, MAP_Y + 100, 0.38)

    film.add(XMarker(ros[0], ros[1], label="ROSARIO STRAIT", side="right",
                     t_in=L(16) - 0.05, t_out=ch2_end, size=1.0))
    slow_beat_cam(L(16), L(17), MAP_X + 600, MAP_Y + 200, 0.38)

    # 17: San Juan Islands in between
    film.add(XMarker(sji[0], sji[1], label="SAN JUAN ISLANDS", side="bottom",
                     t_in=L(17) - 0.05, t_out=ch2_end, size=1.1))
    slow_beat_cam(L(17), L(18), MAP_X + 400, MAP_Y + 250, 0.38)

    # 18: Puget Sound
    film.add(XMarker(pug[0], pug[1], label="PUGET SOUND", side="right",
                     t_in=L(18) - 0.05, t_out=ch2_end, size=1.0))
    slow_beat_cam(L(18), L(19), MAP_X + 700, MAP_Y + 900, 0.38)

    # 19: Map photo of proposed boundaries
    add_photo("P08", MAP_X - 2400, MAP_Y + 200, max_w=2400, max_h=1900,
              t_in=L(19) - 0.05, t_out=L(21) + 0.02, show_credit=True)
    slow_beat_cam(L(19), L(20), MAP_X - 400, MAP_Y + 100, 0.38)

    # 20: Oregon Treaty original scan
    full_photo(20, "P06", "OREGON TREATY · 1846")

    # =========================================================================
    # CHAPTER 3: COMPETING CLAIMS & THE PIG (Beats 21-36)
    # =========================================================================
    full_photo(21, "P07", "PACIFIC NORTHWEST")
    named_photo(22, "P09", "HUDSON'S BAY CO. · 1853", side="right")
    full_photo(23, "P10", "SAN JUAN ISLAND · 1853")
    named_photo(24, "P11", "SAN JUAN ISLAND · 1859", side="left", bar=(58, 84, 122))
    full_photo(25, "P41", "WASHINGTON TERRITORY")
    named_photo(26, "P42", "FORT VANCOUVER · 1859", side="right")
    full_photo(27, "P12", "LYMAN CUTLAR")
    named_photo(28, "P74", "SAN JUAN ISLAND", side="left", bar=(58, 110, 72))
    named_photo(29, "P40", "CHARLES GRIFFIN", side="right")
    full_photo(30, "P44", "JUNE 15, 1859")
    full_photo(31, "P73", "JUNE 15, 1859")
    named_photo(32, "P46", "LYMAN CUTLAR · $10", side="right")
    named_photo(33, "P75", "CHARLES GRIFFIN · $100", side="left", bar=(58, 84, 122))
    full_photo(34, "P47", "VICTORIA · 1859")
    full_photo(35, "P14", "VICTORIA HARBOR · 1859")
    full_photo(36, "P43", "SAN JUAN SETTLERS · 1859")

    # =========================================================================
    # CHAPTER 4: HARNEY, PICKETT & NAVAL STANDOFF (Beats 37-60)
    # =========================================================================
    doc_closeup(37, "SAN JUAN SETTLERS · 1859", "PETITION TO U.S. MILITARY",
                "American citizens on San Juan Island request military protection.")
    named_photo(38, "P15", "GEN. WILLIAM S. HARNEY", side="right")
    full_photo(39, "P16", "SEMINOLE WARS")
    named_photo(40, "P49", "DEPARTMENT OF OREGON", side="left", bar=(58, 84, 122))
    named_photo(41, "P17", "CAPT. GEORGE PICKETT", side="right")
    full_photo(42, "P50", "JULY 27, 1859 · 66 SOLDIERS")
    named_photo(43, "P18", "GOV. JAMES DOUGLAS", side="left", bar=(58, 84, 122))
    full_photo(44, "P51", "GEORGE PICKETT · 1859")
    full_photo(45, "P31", "AMERICAN CAMP · 1859")
    full_photo(46, "P70", "HMS CHANTICLEER")
    full_photo(47, "P19", "ROYAL NAVY · 1859")
    named_photo(48, "P71", "HMS TOPAZE", side="right", bar=(58, 84, 122))
    full_photo(49, "P34", "HMS TRIBUNE")
    full_photo(50, "P52", "CAPT. GEOFFREY HORNBY")
    named_photo(51, "P20", "460 U.S. SOLDIERS · 14 CANNON", side="left")
    full_photo(52, "P72", "5 WARSHIPS · 70 GUNS")
    full_photo(53, "P53", "AMERICAN CAMP · AUG 1859")
    full_photo(54, "P54")
    full_photo(55, "P45")
    named_photo(56, "P55", "ESQUIMALT HARBOUR", side="right", bar=(58, 84, 122))
    named_photo(57, "P21", "ADM. ROBERT BAYNES", side="left", bar=(58, 84, 122))
    doc_closeup(58, "REAR ADM. ROBERT BAYNES · 1859", "ROYAL NAVY PACIFIC STATION",
                "Refused orders to land marines against the American camp.")
    full_photo(59, "P84", "ADMIRAL ROBERT BAYNES · 1859")
    full_photo(60, "P57", "1859")

    # =========================================================================
    # CHAPTER 5: WASHINGTON & WINFIELD SCOTT (Beats 61-68)
    # =========================================================================
    named_photo(61, "P22", "PRES. JAMES BUCHANAN", side="right")
    full_photo(62, "P48", "WASHINGTON, D.C. · 1859")
    named_photo(63, "P23", "GEN. WINFIELD SCOTT", side="left", bar=(58, 84, 122))
    full_photo(64, "P56", "WASHINGTON, D.C.")
    doc_closeup(65, "LATE 1859 · JOINT OCCUPATION", "GEN. WINFIELD SCOTT & GOV. JAMES DOUGLAS",
                "Both nations agree to limit forces to 100 soldiers each.")
    full_photo(66, "P58", "100 SOLDIERS PER NATION")
    full_photo(67, "P59", "GEN. WILLIAM S. HARNEY")
    full_photo(68, "P76", "SAN JUAN ISLAND · 1859")

    # =========================================================================
    # CHAPTER 6: 12 YEARS OF PEACEFUL NEIGHBOURS (Beats 69-77)
    # =========================================================================
    full_photo(69, "P66", "SAN JUAN ISLAND · 1859–1871")
    full_photo(70, "P77")
    named_photo(71, "P24", "ENGLISH CAMP · NORTH END", side="right")
    named_photo(72, "P25", "ENGLISH CAMP", side="left", bar=(58, 110, 72))
    full_photo(73, "P82")
    full_photo(74, "P26", "JULY 4TH")
    named_photo(75, "P27", "QUEEN VICTORIA", side="right")
    full_photo(76, "P60", "QUEEN VICTORIA · 1860")
    full_photo(77, "P83")

    # =========================================================================
    # CHAPTER 7: CIVIL WAR, TREATY OF WASHINGTON & KAISER (Beats 78-84)
    # =========================================================================
    full_photo(78, "P78", "AMERICAN CIVIL WAR · 1861–1865")
    named_photo(79, "P28", "GETTYSBURG · 1863", side="right")
    full_photo(80, "P79", "GETTYSBURG · 1863")
    named_photo(81, "P29", "TREATY OF WASHINGTON · 1871", side="left", bar=(58, 84, 122))
    named_photo(82, "P30", "KAISER WILHELM I", side="right", bar=(206, 98, 34))
    full_photo(83, "P63", "KAISER WILHELM I")
    full_photo(84, "P64", "ARBITRATION COMMISSION · 1872")

    # =========================================================================
    # CHAPTER 8: OCTOBER 21, 1872 VERDICT — ANIMATED MAP & DOC (Beats 85-87)
    # =========================================================================
    ch8_end = L(88) + 0.02
    film.add(XMarker(haro[0], haro[1], label="HARO STRAIT", side="left",
                     t_in=L(85) - 0.05, t_out=ch8_end, size=1.05))
    film.add(XMarker(sji[0], sji[1], label="SAN JUAN ISLANDS", side="right",
                     t_in=L(85) - 0.05, t_out=ch8_end, size=1.1))
    film.add(BigText("OCTOBER 21, 1872", MAP_X + 200, MAP_Y - 2100, 125,
                     t_in=L(85) - 0.05, t_out=ch8_end, bar=(44, 120, 62)))
    slow_beat_cam(L(85), L(86), MAP_X + 200, MAP_Y + 200, 0.38)

    film.add(Route(haro, sji, t_in=L(86) - 0.05, dur=1.2, width=12, t_out=ch8_end))
    slow_beat_cam(L(86), L(87), MAP_X + 200, MAP_Y + 200, 0.39)

    full_photo(87, "P62", "NOVEMBER 1872 · 1874")

    # =========================================================================
    # CHAPTER 9: EPILOGUE & SAN JUAN PARK TODAY (Beats 88-104)
    # =========================================================================
    doc_closeup(88, "FINAL RESOLUTION · 1872", "13 YEARS · ZERO HUMAN CASUALTIES",
                "Boundary settled by arbitration after 13 years.")
    full_photo(89, "P81")
    full_photo(90, "P80", "BERLIN · 1871")
    full_photo(91, "P61", "GETTYSBURG · 1863")
    full_photo(92, "P33", "SAN JUAN ISLAND NATIONAL HISTORICAL PARK")
    full_photo(93, "P65", "SAN JUAN ISLAND")
    full_photo(94, "P32", "AMERICAN REDOUBT")
    full_photo(95, "P68", "SAN JUAN ISLAND")
    full_photo(96, "P67", "HARO STRAIT")

    # 97-104: Remaining beats cleanly grounded on archival visuals / doc / boundary monument (zero repeats!)
    # Wait: P01..P84 are all 84 photos! Let's check: did we use all 84?
    # Let's check beats 97..104: we have 84 photos, 12 GeoMap beats (13-19, 85-86 -> 8 beats), 4 PaperDocs (12, 37, 58, 65, 88 -> 5 beats) = 97 beats!
    # So we need 7 more unique archival photos (P85..P91) for beats 97..103, and P35 for beat 104!
    # Wait: let's check if P35 was used yet! P35 was NOT used above!
    # That means we only need 7 more unique photos (or use GeoMap + PaperDoc + P35) so beats 97..104 are ALSO 100% unique!
    # Let's use GeoMap callback views (no repeated photo!) + PaperDoc for 97-103, and P35 for 104!
    film.add(XMarker(sji[0], sji[1], label="SAN JUAN ISLAND", side="right",
                     t_in=L(97) - 0.05, t_out=L(99) + 0.02, size=1.05))
    slow_beat_cam(L(97), L(98), sji[0], sji[1], 0.42)

    film.add(XMarker(vic[0], vic[1], label="VICTORIA", side="left",
                     t_in=L(98) - 0.05, t_out=L(99) + 0.02, size=1.05))
    slow_beat_cam(L(98), L(99), (sji[0] + vic[0]) * 0.5, (sji[1] + vic[1]) * 0.5, 0.40)

    doc_closeup(99, "THE PIG WAR · 1859", "SAN JUAN ISLAND",
                "A boundary dispute resolved without a single human casualty.")

    ch9_map_end = L(103) + 0.02
    film.add(XMarker(haro[0], haro[1], label="HARO STRAIT", side="left",
                     t_in=L(100) - 0.05, t_out=ch9_map_end, size=1.0))
    slow_beat_cam(L(100), L(101), haro[0] + 200, haro[1], 0.40)

    film.add(XMarker(par49[0], par49[1], label="49TH PARALLEL", side="right",
                     t_in=L(101) - 0.05, t_out=ch9_map_end, size=1.05))
    slow_beat_cam(L(101), L(102), par49[0] - 600, par49[1], 0.38)

    film.add(XMarker(pug[0], pug[1], label="PUGET SOUND", side="right",
                     t_in=L(102) - 0.05, t_out=ch9_map_end, size=1.0))
    slow_beat_cam(L(102), L(103), pug[0] - 400, pug[1], 0.38)

    doc_closeup(103, "SAN JUAN ISLAND · 1859–1872", "UNITED STATES & GREAT BRITAIN",
                "Twelve years of peaceful joint occupation.")

    full_photo(104, "P35", "U.S.–CANADA BORDER")

    return film
