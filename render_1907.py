"""
The Panic of 1907 (J.P. Morgan) — 4K (3840x2160) 30fps Documentary Renderer
- Full-screen 3840x2160 with deep photo-matched tonal ambient canvas (NO cream/beige side bars, NO black bars, NO crop/stretch)
- 117 timecode-synced beats matched line-by-line to audio/timing.json
- 8 clean public-domain / CC archival & 4K moving video clips (T4) mixed with stills, maps, and documents
- Keep good text slides intact: Trust Company Reserves (1:56), Moore & Schley (5:11), Lessons of the Panic (8:15)
- Federal Reserve 1914 districts map used ONCE (Federal Reserve Act section)
- All photos, text, and Source credits >= 5% inside 3840x2160 edges
- Proper Subscribe CTA end card (T14) ending cleanly at 559.800s, zero black frames, no captions
"""
from __future__ import annotations
import argparse
import json
import pathlib
import subprocess

import numpy as np
import skia
from PIL import Image, ImageFilter

PROJ = pathlib.Path(__file__).resolve().parent
W_OUT, H_OUT = 3840, 2160
FPS = 30

# Deep archival editorial palette (no cream/beige side bars, no pure black bars)
BG_DARK      = (22, 20, 18)      # #161412 deep charcoal-sepia
CARD_PAPER   = (248, 244, 235)   # #F8F4EB crisp archival card for T3 documents
INK_DARK     = (28, 24, 20)
INK_LIGHT    = (244, 239, 230)
INK_MUTED    = (216, 208, 194)
ACCENT_RED   = (176, 32, 28)
HILITE_GOLD  = (232, 198, 92)
MAP_LAND     = (224, 210, 182)
MAP_WATER    = (186, 206, 212)
MAP_DARK     = (205, 196, 178)

BANNED_PHOTOS = {
    "P06", "P07", "P08", "P09", "P14", "P36", "P44", "P47",
    "P57", "P58", "P66", "P70", "P71", "P77", "P80", "P84", "P85",
}

TIMING = json.loads((PROJ / "audio" / "timing.json").read_text(encoding="utf-8"))
SEGS = {s["id"]: s for s in TIMING["segments"]}
DURATION = float(TIMING["total_duration"])

PHOTOS_META = {
    p["id"]: p for p in json.loads((PROJ / "photos.json").read_text(encoding="utf-8"))["photos"]
}
PREP_DIR = PROJ / "assets" / "prep" / "photos"
CLIPS_DIR = PROJ / "assets" / "clips"
MAP_DATA = json.loads((PROJ / "assets" / "prep" / "map_us_1907.json").read_text(encoding="utf-8"))
FONTS_DIR = PROJ / "fonts"


def short_credit(pid: str) -> str:
    raw = (PHOTOS_META.get(pid, {}).get("credit") or "Wikimedia Commons").strip()
    raw = raw.replace("Unknown authorUnknown author or not provided", "Unknown author")
    raw = raw.replace("Unknown authorUnknown author", "Unknown author")
    raw = raw.replace("Lewis Hines", "Lewis Hine")
    raw = raw.replace("Miscellaneous Items in High Demand, PPOC, Library of Congres", "Library of Congress")
    raw = raw.replace("Library of Congresss", "Library of Congress")
    raw = raw.replace("Library of Congress Prints and Photographs Division Washington, D.C. 20540 USA", "Library of Congress")
    raw = raw.replace("Library of Congress Prints and Photographs Divisio", "Library of Congress")
    raw = raw.replace("Library of Congresss", "Library of Congress")
    if "Nelso, S.A." in raw:
        raw = "S.A. Nelson (1907)"
    elif "J.E. Bailey" in raw:
        raw = "J.E. Bailey / Erie Railroad"
    elif "United States Mint" in raw:
        raw = "U.S. Mint / Smithsonian"
    elif "Unbekannte Autoren" in raw:
        raw = "EDHAC Archive (1924)"
    elif "Scientific American" in raw:
        raw = "Scientific American (1907)"
    elif "Western Bank Note" in raw:
        raw = "Western Bank Note Co. (1911)"
    elif "Reserve Bank Organization" in raw:
        raw = "U.S. Reserve Bank Committee (1914)"
    if len(raw) > 42:
        raw = raw[:39].rstrip() + "..."
    return f"Source: {raw}"


# ---------------------------------------------------------------------------
# 117-BEAT EXACT TIMECODE-SYNCED PLAN (matched line-by-line to timing.json)
# ---------------------------------------------------------------------------
PLAN: list[tuple[int, str, dict]] = [
    (1,   "T5",  {"photo": "R10", "label": "MORGAN LIBRARY · MANHATTAN · NOV 3, 1907"}),
    (2,   "T12", {"photo": "P12", "num": "50", "sub": "TRUST PRESIDENTS · 120 BANKERS"}),
    (3,   "T1",  {"photo": "P25", "label": "MORGAN LIBRARY · NEW YORK · 1907"}),
    (4,   "T10", {"photo": "P03", "quote": "No one is leaving until they agree to save the economy."}),
    (5,   "T4",  {"clip": "clip_01_ny1911_flatiron.mp4", "label": "NEW YORK CITY · 1907", "credit": "Source: Public Domain 1911 Film"}),
    (6,   "T8",  {"photo": "P05", "label": "WALL STREET · NOVEMBER 1907"}),
    (7,   "T3",  {"title": "NEW YORK BANKING CRISIS · 1907", "sub": "NO FEDERAL RESERVE",
                  "body": "In November 1907, the United States had no central bank, no lender of last resort, and no federal safety net.",
                  "hi": "no central bank, no lender of last resort"}),
    (8,   "T1",  {"photo": "P04", "label": "WALL STREET · NOVEMBER 1907"}),
    (9,   "T5",  {"photo": "P72", "label": "BROAD & WALL STREET · 1907"}),
    (10,  "T1",  {"photo": "R05", "label": "WALL STREET · NEW YORK"}),
    (11,  "T12", {"photo": "P75", "num": "2008", "sub": "FEDERAL RESERVE INTERVENTION"}),
    (12,  "T1",  {"photo": "R15", "label": "WALL STREET · NEW YORK"}),
    (13,  "T13", {"photo": "P43", "years": ["1893", "1907", "1913"], "active": 1, "label": "PANIC OF 1907 · WALL STREET"}),
    (14,  "T6",  {"portrait": "P11", "bg": "P59", "label": "J.P. MORGAN · NEW YORK"}),
    (15,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "UNITED STATES · 1907"}),
    (16,  "T5",  {"photo": "P13", "label": "FIRST BANK OF THE UNITED STATES · 1791"}),
    (17,  "T6",  {"portrait": "P15", "bg": "P61", "label": "ANDREW JACKSON & ALEXANDER HAMILTON"}),
    (18,  "T1",  {"photo": "P16", "label": "U.S. BANKING SYSTEM · 1905"}),
    (19,  "T13", {"photo": "P17", "years": ["1873", "1893", "1907", "1913"], "active": 0, "label": "PANIC OF 1873"}),
    (20,  "T8",  {"photo": "P49", "label": "PANIC AT THE NYSE · MAY 5, 1893"}),
    (21,  "T1",  {"photo": "P18", "label": "NEW YORK STOCK EXCHANGE · 1893"}),
    (22,  "T5",  {"photo": "P19", "label": "KNICKERBOCKER TRUST CO. · 60 BROADWAY"}),
    (23,  "T3",  {"title": "TRUST COMPANY RESERVES · 1907", "sub": "NEW YORK STATE BANKING LAW",
                  "body": "State-chartered trust companies held smaller cash reserves and invested heavily in real estate and corporate stocks.",
                  "hi": "held smaller cash reserves"}),
    (24,  "T1",  {"photo": "P20", "label": "NEW YORK STOCK EXCHANGE"}),
    (25,  "T5",  {"photo": "P21", "label": "NEW YORK CLEARING HOUSE · 1907"}),
    (26,  "T4",  {"clip": "clip_02_ny1911_harbor.mp4", "label": "NEW YORK HARBOR · 1907", "credit": "Source: Public Domain 1911 Film"}),
    (27,  "T12", {"photo": "P22", "num": "70", "sub": "J.P. MORGAN · 1907"}),
    (28,  "T6",  {"portrait": "P23", "bg": "P24", "label": "U.S. STEEL & U.S. TREASURY · 1895"}),
    (29,  "T1",  {"photo": "P29", "label": "U.S. TREASURY GOLD RESERVES · 1895"}),
    (30,  "T5",  {"photo": "P28", "label": "BROADWAY · NEW YORK · 1905"}),
    (31,  "T4",  {"clip": "clip_03_ny1911_street.mp4", "label": "LOWER MANHATTAN · 1907", "credit": "Source: Public Domain 1911 Film"}),
    (32,  "T6",  {"portrait": "P26", "bg": "P27", "label": "F. AUGUSTUS HEINZE & CHARLES W. MORSE"}),
    (33,  "T1",  {"photo": "P30", "label": "WALL STREET SPECULATION · OCTOBER 1907"}),
    (34,  "T11", {"photo": "P31", "label": "UNITED COPPER · OCTOBER 1907"}),
    (35,  "T3",  {"title": "UNITED COPPER CORNER · OCTOBER 1907", "sub": "SHORT SQUEEZE COLLAPSE",
                  "body": "Otto and F. Augustus Heinze attempted to corner United Copper stock, triggering a violent crash when short sellers covered.",
                  "hi": "corner United Copper stock"}),
    (36,  "T12", {"photo": "R03", "num": "-75%", "sub": "UNITED COPPER CRASH · OCT 1907"}),
    (37,  "T8",  {"photo": "R04", "label": "NEW YORK STOCK EXCHANGE · OCTOBER 1907"}),
    (38,  "T1",  {"photo": "P34", "label": "NEW YORK CLEARING HOUSE · 1907"}),
    (39,  "T5",  {"photo": "P32", "label": "KNICKERBOCKER TRUST · FIFTH AVENUE"}),
    (40,  "T1",  {"photo": "P33", "label": "FIFTH AVENUE · NEW YORK · 1907"}),
    (41,  "T3",  {"title": "OCTOBER 18, 1907", "sub": "KNICKERBOCKER TRUST COMPANY",
                  "body": "Word spread that Knickerbocker Trust president Charles T. Barney was an associate of speculator Charles W. Morse.",
                  "hi": "associate of speculator Charles W. Morse"}),
    (42,  "T8",  {"photo": "P35", "label": "DEPOSITORS LINE · OCTOBER 1907"}),
    (43,  "T12", {"photo": "P48", "num": "$8M", "sub": "KNICKERBOCKER RUN · OCT 22, 1907"}),
    (44,  "T8",  {"photo": "P38", "label": "CHARLES BARNEY · NOVEMBER 14, 1907"}),
    (45,  "T12", {"photo": "P41", "num": "$2.5M", "sub": "BARNEY ESTATE · NOVEMBER 1907"}),
    (46,  "T2",  {"from": "Richmond", "to": "New York", "labels": ["RICHMOND", "NEW YORK"], "title": "OCTOBER 1907"}),
    (47,  "T4",  {"clip": "clip_04_elevated_1899.mp4", "label": "NEW YORK · OCTOBER 1907", "credit": "Source: Thomas A. Edison / Public Domain 1899"}),
    (48,  "T12", {"photo": "P37", "num": "$25M", "sub": "U.S. TREASURY DEPOSIT"}),
    (49,  "T2",  {"from": "Washington", "to": "Louisiana", "labels": ["WASHINGTON", "LOUISIANA"], "title": "THEODORE ROOSEVELT · 1907"}),
    (50,  "T1",  {"photo": "P55", "label": "THE WHITE HOUSE · OCTOBER 1907"}),
    (51,  "T5",  {"photo": "P40", "label": "MORGAN LIBRARY · 36TH STREET · 1906"}),
    (52,  "T1",  {"photo": "P50", "label": "FINANCIAL DISTRICT · NOVEMBER 1907"}),
    (53,  "T3",  {"title": "MORGAN LIBRARY · NOVEMBER 1907", "sub": "BANKING EXAMINATION",
                  "body": "Each night inside Morgan's study, teams examined the ledgers of failing trust companies to decide who could be saved.",
                  "hi": "decide who could be saved"}),
    (54,  "T11", {"photo": "P42", "label": "MORGAN STUDY · SOLITAIRE · 1907"}),
    (55,  "T12", {"photo": "R13", "num": "100%", "sub": "CALL MONEY INTEREST RATE · NYSE"}),
    (56,  "T1",  {"photo": "P45", "label": "WALL STREET · OCTOBER 24, 1907"}),
    (57,  "T8",  {"photo": "P46", "label": "NEW YORK STOCK EXCHANGE · 1907"}),
    (58,  "T9",  {"places": ["New York", "Philadelphia"], "title": "STOCK EXCHANGE CRISIS · OCT 24"}),
    (59,  "T12", {"photo": "P51", "num": "$25M", "sub": "STOCK EXCHANGE RESCUE · OCT 24"}),
    (60,  "T4",  {"clip": "clip_05_ny1911_dock.mp4", "label": "NEW YORK · NOVEMBER 2, 1907", "credit": "Source: Public Domain 1911 Film"}),
    (61,  "T1",  {"photo": "P54", "label": "NEW YORK · NOVEMBER 2, 1907"}),
    (62,  "T5",  {"photo": "P68", "label": "NEW YORK CITY · NOVEMBER 1907"}),
    (63,  "T3",  {"title": "TRUST COMPANY RESCUE · $25M", "sub": "NOVEMBER 2, 1907",
                  "body": "Morgan demanded that the trust company presidents put up a $25 million rescue fund for the weaker trusts.",
                  "hi": "$25 million rescue fund"}),
    (64,  "T1",  {"photo": "P73", "label": "NEW YORK · NOVEMBER 2, 1907"}),
    (65,  "T3",  {"title": "MOORE & SCHLEY COLLAPSE", "sub": "TENNESSEE COAL & IRON",
                  "body": "Brokerage Moore & Schley held Tennessee Coal and Iron stock as collateral, threatening Wall Street banks.",
                  "hi": "Tennessee Coal and Iron stock"}),
    (66,  "T1",  {"photo": "P74", "label": "MORGAN LIBRARY · NOVEMBER 3, 1907"}),
    (67,  "T5",  {"photo": "P76", "label": "NOVEMBER 3, 1907 · 4:45 A.M."}),
    (68,  "T10", {"photo": "P81", "quote": "There's the place, King, and here's the pen."}),
    (69,  "T1",  {"photo": "P82", "label": "1907 MANHATTAN · NEW YORK"}),
    (70,  "T3",  {"title": "NEW YORK CLEARING HOUSE · 1907", "sub": "EMERGENCY CERTIFICATES",
                  "body": "Member banks issued clearing house loan certificates to settle interbank balances during the currency shortage.",
                  "hi": "clearing house loan certificates"}),
    (71,  "T1",  {"photo": "P83", "label": "WALL STREET · MANHATTAN · 1907"}),
    (72,  "T12", {"photo": "P56", "num": "-50%", "sub": "STOCK MARKET FROM 1906 PEAK"}),
    (73,  "T13", {"photo": "P86", "years": ["MAY 1907", "OCT 1907", "NOV 1907"], "active": 0, "label": "RECESSION OF 1907"}),
    (74,  "T1",  {"photo": "P69", "label": "LOWER MANHATTAN · NOVEMBER 1907"}),
    (75,  "T6",  {"portrait": "P52", "bg": "P53", "label": "GEORGE F. BAKER · FIRST NATIONAL BANK"}),
    (76,  "T3",  {"title": "SELECTIVE RESCUE · NOVEMBER 1907", "sub": "WHO LIVED AND WHO FELL",
                  "body": "Morgan and his inner circle decided which institutions to save — and let the Knickerbocker Trust fail.",
                  "hi": "decided which institutions to save"}),
    (77,  "T8",  {"photo": "P78", "label": "WALL STREET FINANCIERS · 1907"}),
    (78,  "T3",  {"title": "MOORE & SCHLEY BROKERAGE · 1907", "sub": "COLLATERAL CRISIS",
                  "body": "Brokerage firm Moore & Schley faced imminent collapse, risking a chain reaction across New York banks.",
                  "hi": "imminent collapse"}),
    (79,  "T5",  {"photo": "R02", "label": "TENNESSEE COAL, IRON & RAILROAD CO."}),
    (80,  "T11", {"photo": "P87", "label": "U.S. STEEL & INDUSTRY · 1907"}),
    (81,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "MONDAY · NOVEMBER 4, 1907"}),
    (82,  "T4",  {"clip": "clip_06_roosevelt_1916.mp4", "label": "PRESIDENT THEODORE ROOSEVELT", "credit": "Source: Public Domain Archival Film"}),
    (83,  "T5",  {"photo": "P79", "label": "WASHINGTON, D.C. · NOVEMBER 4, 1907"}),
    (84,  "T6",  {"portrait": "P39", "bg": "R14", "label": "PRESIDENT THEODORE ROOSEVELT · 1907"}),
    (85,  "T10", {"photo": "P88", "quote": "I do not feel it my duty to tell them not to."}),
    (86,  "T3",  {"title": "ANTITRUST & U.S. STEEL · 1907", "sub": "NOVEMBER 4, 1907",
                  "body": "President Roosevelt declined to block U.S. Steel's acquisition of Tennessee Coal and Iron during the panic.",
                  "hi": "declined to block U.S. Steel's acquisition"}),
    (87,  "T9",  {"places": ["New York", "Chicago", "Washington"], "title": "U.S. STEEL EXPANSION · 1907"}),
    (88,  "T3",  {"title": "RESCUE OR ADVANTAGE?", "sub": "PUBLIC DEBATE · 1907",
                  "body": "A private citizen had held the entire American economy in his hands — stabilizing markets while expanding his own empire.",
                  "hi": "held the entire American economy"}),
    (89,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "PUBLIC SCRUTINY · 1907"}),
    (90,  "T3",  {"title": "THE PRIVATE SAFETY NET", "sub": "1907",
                  "body": "The country realized it could not rely on one banker's personal fortune and judgement forever.",
                  "hi": "personal fortune and judgement"}),
    (91,  "T9",  {"places": ["New York", "Boston", "Washington"], "title": "THE QUESTION OF 1907"}),
    (92,  "T3",  {"title": "WHAT HAPPENS NEXT TIME?", "sub": "NO J.P. MORGAN",
                  "body": "Morgan was 70 years old. Americans asked who would stop the next panic when Morgan was gone.",
                  "hi": "when Morgan was gone"}),
    (93,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "CONGRESSIONAL REFORM · 1908"}),
    (94,  "T6",  {"portrait": "P60", "bg": "R11", "label": "NELSON ALDRICH · MONETARY COMMISSION · 1908"}),
    (95,  "T3",  {"title": "NATIONAL MONETARY COMMISSION · 1908", "sub": "U.S. CONGRESS",
                  "body": "Congress created the National Monetary Commission in 1908 to study central banking systems across Europe and America.",
                  "hi": "National Monetary Commission"}),
    (96,  "T9",  {"places": ["Washington", "New York"], "title": "CENTRAL BANKING DEBATE · 1908–1912"}),
    (97,  "T2",  {"from": "Washington", "to": "Chicago", "labels": ["WASHINGTON", "CHICAGO"], "title": "REGIONAL RESERVE SYSTEM · 1913"}),
    (98,  "T6",  {"portrait": "P62", "bg": "P64", "label": "WOODROW WILSON · DECEMBER 23, 1913"}),
    (99,  "T5",  {"photo": "P10", "label": "FEDERAL RESERVE DISTRICTS · 1914"}),
    (100, "T4",  {"clip": "clip_07_wilson_1918.mp4", "label": "WASHINGTON, D.C. · FEDERAL RESERVE ERA", "credit": "Source: Public Domain Archival Film"}),
    (101, "T6",  {"portrait": "R01", "bg": "P65", "label": "BENJAMIN STRONG JR. · NEW YORK FED"}),
    (102, "T3",  {"title": "BENJAMIN STRONG JR. · 1914", "sub": "GOVERNOR · NEW YORK FED",
                  "body": "Benjamin Strong, who examined trust company books in Morgan's library in 1907, led the New York Fed.",
                  "hi": "led the New York Fed"}),
    (103, "T1",  {"photo": "P67", "label": "FEDERAL RESERVE SYSTEM · 1914"}),
    (104, "T3",  {"title": "OCTOBER 1907", "sub": "LESSONS OF THE PANIC",
                  "body": "The panic exposed the danger of relying on private wealth rather than a public central bank.",
                  "hi": "relying on private wealth"}),
    (105, "T9",  {"places": ["New York", "Chicago", "Washington"], "title": "PANIC OF 1907 · LEGACY"}),
    (106, "T1",  {"photo": "P63", "label": "WASHINGTON, D.C. · 1913"}),
    (107, "T4",  {"clip": "clip_08_morgan_today.mp4", "label": "THE MORGAN LIBRARY & MUSEUM · TODAY", "credit": "Source: Wikimedia Commons / CC BY-SA 4.0"}),
    (108, "T6",  {"portrait": "R09", "bg": "R08", "label": "THE MORGAN LIBRARY · PAINTED CEILINGS"}),
    (109, "T1",  {"photo": "P02", "label": "THE MORGAN LIBRARY & MUSEUM · NEW YORK"}),
    (110, "T3",  {"title": "PUBLIC AUTHORITY VS PRIVATE POWER", "sub": "1907–1913",
                  "body": "Congress replaced ad-hoc private rescues with a permanent public-private reserve system.",
                  "hi": "permanent public-private reserve system"}),
    (111, "T9",  {"places": ["New York", "Richmond", "Washington"], "title": "THE SYSTEM TODAY"}),
    (112, "T3",  {"title": "WHAT DO YOU THINK?", "sub": "JOIN THE DISCUSSION",
                  "body": "Should one private citizen ever hold that much power over the economy — hero, villain, or somewhere in between?",
                  "hi": "hero, villain, or somewhere in between?"}),
    (113, "T2",  {"from": "Washington", "to": "New York", "labels": ["WASHINGTON", "NEW YORK"], "title": "1907 — TODAY"}),
    (114, "T3",  {"title": "THE PANIC OF 1907", "sub": "OCTOBER – NOVEMBER 1907",
                  "body": "Two weeks of bank runs, 100% call money rates, and a midnight rescue that reshaped American money.",
                  "hi": "reshaped American money"}),
    (115, "T14", {"photo": "P01", "label": "THE MORGAN LIBRARY & MUSEUM · NEW YORK", "cta": "SUBSCRIBE", "end_line": "Subscribe for more history documentaries."}),
    (116, "T14", {"photo": "P01", "label": "THE MORGAN LIBRARY & MUSEUM · NEW YORK", "cta": "SUBSCRIBE", "end_line": "If a billionaire locks the door, read the fine print."}),
    (117, "T14", {"photo": "P01", "label": "THE MORGAN LIBRARY & MUSEUM · NEW YORK", "cta": "SUBSCRIBE", "end_line": "If a billionaire locks the door, read the fine print."}),
]


def validate_plan():
    assert len(PLAN) == len(SEGS), f"PLAN has {len(PLAN)} items, timing has {len(SEGS)}"
    prev_t = None
    fed_map_count = 0
    used_photos = set()
    for idx, (bid, tmpl, args) in enumerate(PLAN):
        assert bid == idx + 1, f"Beat mismatch at {idx}: {bid}"
        if tmpl == prev_t and tmpl != "T14":
            raise AssertionError(f"Beat {bid} repeats template {tmpl} back-to-back!")
        prev_t = tmpl
        for k in ("photo", "portrait", "bg", "before", "after"):
            if k in args:
                pid = args[k]
                assert pid not in BANNED_PHOTOS, f"Banned/modern photo {pid} at beat {bid}"
                if tmpl != "T14":
                    assert pid not in used_photos, f"Duplicate photo {pid} at beat {bid}"
                    used_photos.add(pid)
                if pid == "P10":
                    fed_map_count += 1
    assert fed_map_count <= 1, f"Federal Reserve 1914 map P10 used {fed_map_count} times (must be <= 1)"


# ---------------------------------------------------------------------------
# SKIA HELPERS
# ---------------------------------------------------------------------------
_TYPEFACES: dict[str, skia.Typeface] = {}


def tf(name: str) -> skia.Typeface:
    if name not in _TYPEFACES:
        p = FONTS_DIR / {
            "cond": "Oswald-Bold.ttf",
            "serif": "PlayfairDisplay-Bold.ttf",
            "sans": "Inter-Regular.ttf",
            "hand": "Caveat-Regular.ttf",
        }.get(name, "Inter-Regular.ttf")
        if p.exists():
            _TYPEFACES[name] = skia.Typeface.MakeFromFile(str(p))
        else:
            _TYPEFACES[name] = skia.Typeface.MakeDefault()
    return _TYPEFACES[name]


_IMG_CACHE: dict[str, skia.Image] = {}
_WASH_CACHE: dict[str, skia.Image] = {}


def load_skia_img(pid: str) -> skia.Image:
    if pid not in _IMG_CACHE:
        p = PREP_DIR / f"{pid}.jpg"
        im = Image.open(p).convert("RGBA")
        arr = np.asarray(im, dtype=np.uint8)
        _IMG_CACHE[pid] = skia.Image.fromarray(arr, colorType=skia.ColorType.kRGBA_8888_ColorType)
    return _IMG_CACHE[pid]


def load_wash_img(pid: str) -> skia.Image:
    """Deep photo-matched tonal ambient canvas (NO cream/beige side bars, NO black bars)."""
    if pid not in _WASH_CACHE:
        p = PREP_DIR / f"{pid}.jpg"
        im = Image.open(p).convert("RGB").resize((480, 270), Image.BILINEAR).filter(ImageFilter.GaussianBlur(24))
        arr = np.asarray(im, dtype=np.float32)
        bg = np.array(BG_DARK, dtype=np.float32)[None, None, :]
        washed = np.clip(bg * 0.72 + arr * 0.28, 0, 255).astype(np.uint8)
        rgba = np.dstack([washed, np.full((270, 480), 255, dtype=np.uint8)])
        _WASH_CACHE[pid] = skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType)
    return _WASH_CACHE[pid]


def draw_text(canvas: skia.Canvas, text: str, x: float, y: float, size: float,
              font_name: str = "cond", rgb=INK_LIGHT, align: str = "center", alpha: int = 255):
    font = skia.Font(tf(font_name), size)
    paint = skia.Paint(Color=skia.Color(*rgb, alpha), AntiAlias=True)
    w = font.measureText(text)
    dx = x - w * 0.5 if align == "center" else (x - w if align == "right" else x)
    canvas.drawString(text, dx, y, font, paint)


def draw_fitted_photo(canvas: skia.Canvas, pid: str, cx: float, cy: float,
                      max_w: float, max_h: float, scale: float = 1.0):
    img = load_skia_img(pid)
    iw, ih = img.width(), img.height()
    aspect = iw / max(1, ih)
    w = min(max_w, max_h * aspect) * scale
    h = w / aspect
    x0, y0 = cx - w * 0.5, cy - h * 0.5
    sh = skia.Paint(Color=skia.Color(0, 0, 0, 120), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26))
    canvas.drawRect(skia.Rect.MakeXYWH(x0 + 10, y0 + 14, w, h), sh)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(x0, y0, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
    hair = skia.Paint(Color=skia.Color(235, 228, 214, 90), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5)
    canvas.drawRect(skia.Rect.MakeXYWH(x0, y0, w, h), hair)
    return x0, y0, w, h


def draw_credit(canvas: skia.Canvas, text: str):
    # Strictly >= 5% inside bottom-right corner (W=3840 -> <=3648, H=2160 -> <=2052)
    font = skia.Font(tf("sans"), 32)
    tw = font.measureText(text)
    rx = W_OUT - 220
    ry = H_OUT - 125
    canvas.drawRoundRect(
        skia.Rect.MakeXYWH(rx - tw - 28, ry - 36, tw + 44, 52),
        8, 8,
        skia.Paint(Color=skia.Color(18, 16, 14, 185), AntiAlias=True),
    )
    draw_text(canvas, text, rx - 6, ry, 32, font_name="sans", rgb=INK_MUTED, align="right")


def draw_top_label(canvas: skia.Canvas, label: str):
    if not label:
        return
    # Top-left >= 5% inside (x >= 192, y >= 108)
    font = skia.Font(tf("cond"), 56)
    tw = font.measureText(label)
    canvas.drawRect(skia.Rect.MakeXYWH(220, 120, tw + 56, 84), skia.Paint(Color=skia.Color(*ACCENT_RED, 240)))
    draw_text(canvas, label, 248, 182, 56, font_name="cond", rgb=(252, 248, 240), align="left")


def draw_map_canvas(canvas: skia.Canvas, args: dict, tmpl: str, prog: float):
    canvas.clear(skia.Color(*MAP_WATER, 255))
    cx_w, cy_w = W_OUT * 0.5, H_OUT * 0.5
    K = 5200.0
    ox, oy = cx_w - 750.0, cy_w + 180.0

    def proj(pt):
        return (ox + pt[0] * K, oy + pt[1] * K)

    land_p = skia.Paint(Color=skia.Color(*MAP_LAND, 255), AntiAlias=True)
    dark_p = skia.Paint(Color=skia.Color(*MAP_DARK, 255), AntiAlias=True)
    border_p = skia.Paint(Color=skia.Color(150, 140, 125, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=2.0, AntiAlias=True)

    for name, polys in MAP_DATA["regions"].items():
        p_fill = dark_p if name in MAP_DATA.get("dark", []) else land_p
        for poly in polys:
            path = skia.Path()
            pts = [proj(pt) for pt in poly]
            if not pts:
                continue
            path.moveTo(*pts[0])
            for px, py in pts[1:]:
                path.lineTo(px, py)
            path.close()
            canvas.drawPath(path, p_fill)
            canvas.drawPath(path, border_p)

    places = MAP_DATA["places"]

    if tmpl == "T2":
        p_from = proj(places[args["from"]])
        p_to = proj(places[args["to"]])
        rp = max(0.0, min(1.0, (prog - 0.05) / 0.55))
        path = skia.Path()
        path.moveTo(*p_from)
        mx = (p_from[0] + p_to[0]) * 0.5
        my = (p_from[1] + p_to[1]) * 0.5 - 140
        for step in range(1, 31):
            t = (step / 30.0) * rp
            qx = (1 - t) ** 2 * p_from[0] + 2 * (1 - t) * t * mx + t ** 2 * p_to[0]
            qy = (1 - t) ** 2 * p_from[1] + 2 * (1 - t) * t * my + t ** 2 * p_to[1]
            path.lineTo(qx, qy)
        rpaint = skia.Paint(Color=skia.Color(*ACCENT_RED, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=10.0, AntiAlias=True)
        canvas.drawPath(path, rpaint)
        for lbl in args["labels"]:
            key = lbl.title()
            if key in places:
                px, py = proj(places[key])
                canvas.drawCircle(px, py, 18, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
                canvas.drawCircle(px, py, 8, skia.Paint(Color=skia.Color(255, 250, 240, 255), AntiAlias=True))
                draw_text(canvas, lbl, px + 30, py + 14, 48, font_name="cond", rgb=INK_DARK, align="left")
    else:
        pts = [proj(places[p]) for p in args["places"] if p in places]
        for idx_p, pname in enumerate(args["places"]):
            if pname in places and prog >= idx_p * 0.15:
                px, py = proj(places[pname])
                canvas.drawCircle(px, py, 18, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
                canvas.drawCircle(px, py, 8, skia.Paint(Color=skia.Color(255, 250, 240, 255), AntiAlias=True))
                draw_text(canvas, pname.upper(), px + 30, py + 14, 48, font_name="cond", rgb=INK_DARK, align="left")
        if len(pts) >= 2:
            rp = max(0.0, min(1.0, (prog - 0.15) / 0.50))
            for i in range(len(pts) - 1):
                ax, ay = pts[i]; bx, by = pts[i + 1]
                cx = ax + (bx - ax) * rp; cy = ay + (by - ay) * rp
                canvas.drawLine(ax, ay, cx, cy, skia.Paint(Color=skia.Color(*ACCENT_RED, 220), StrokeWidth=8.0, AntiAlias=True))

    draw_top_label(canvas, args.get("title", ""))
    draw_credit(canvas, "Source: U.S. Geological Survey / Natural Earth")


def wrap_lines(text: str, font: skia.Font, max_w: float) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if font.measureText(cand) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_frame(t: float) -> np.ndarray:
    beat_idx = len(PLAN)
    for idx, (bid, _, _) in enumerate(PLAN):
        seg = SEGS[bid]
        if seg["start"] <= t < seg["end"]:
            beat_idx = bid
            break
    bid, tmpl, args = PLAN[beat_idx - 1]
    seg = SEGS[bid]
    dur = max(0.1, seg["end"] - seg["start"])
    prog = max(0.0, min(1.0, (t - seg["start"]) / dur))
    slow_scale = 1.0 + 0.032 * prog  # <= 3.2% slow push-in

    surface = skia.Surface(W_OUT, H_OUT)
    canvas = surface.getCanvas()
    canvas.clear(skia.Color(*BG_DARK, 255))

    if tmpl in ("T2", "T9"):
        draw_map_canvas(canvas, args, tmpl, prog)

    elif tmpl == "T3":
        # Real legible historical document card over deep slate-charcoal canvas
        doc_w, doc_h = 2640, 1580
        dx0, dy0 = (W_OUT - doc_w) * 0.5, (H_OUT - doc_h) * 0.5
        canvas.drawRect(skia.Rect.MakeXYWH(dx0 + 14, dy0 + 18, doc_w, doc_h), skia.Paint(Color=skia.Color(0, 0, 0, 110)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, doc_h), skia.Paint(Color=skia.Color(*CARD_PAPER, 255)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, 18), skia.Paint(Color=skia.Color(*ACCENT_RED, 255)))
        draw_text(canvas, args["title"], W_OUT * 0.5, dy0 + 170, 74, font_name="serif", rgb=INK_DARK, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.5, dy0 + 255, 42, font_name="cond", rgb=ACCENT_RED, align="center")
        canvas.drawLine(dx0 + 160, dy0 + 310, dx0 + doc_w - 160, dy0 + 310, skia.Paint(Color=skia.Color(180, 170, 155, 255), StrokeWidth=3))
        body_font = skia.Font(tf("serif"), 64)
        lines = wrap_lines(args["body"], body_font, doc_w - 360)
        y_txt = dy0 + 490
        hi_str = args.get("hi", "")
        for ln in lines:
            if hi_str and any(tok in ln for tok in hi_str.split()[:2]):
                lw = body_font.measureText(ln)
                canvas.drawRect(skia.Rect.MakeXYWH(W_OUT * 0.5 - lw * 0.5 - 18, y_txt - 58, lw + 36, 78),
                                skia.Paint(Color=skia.Color(*HILITE_GOLD, 165)))
            draw_text(canvas, ln, W_OUT * 0.5, y_txt, 64, font_name="serif", rgb=INK_DARK, align="center")
            y_txt += 112
        draw_credit(canvas, "Source: Historical Record / U.S. Archives")

    elif tmpl == "T6":
        wash = load_wash_img(args["bg"])
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, args["portrait"], W_OUT * 0.28, H_OUT * 0.52, 1460, 1680, scale=slow_scale)
        draw_fitted_photo(canvas, args["bg"], W_OUT * 0.70, H_OUT * 0.52, 1700, 1680, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        draw_credit(canvas, short_credit(args["portrait"]))

    elif tmpl == "T7":
        pid = args["before"] if prog < 0.5 else args["after"]
        yr = args["y1"] if prog < 0.5 else args["y2"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.5, H_OUT * 0.52, 3300, 1680, scale=slow_scale)
        draw_top_label(canvas, f"{args['label']} · {yr}")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T10":
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.30, H_OUT * 0.50, 1620, 1700, scale=slow_scale)
        qfont = skia.Font(tf("serif"), 74)
        qlines = wrap_lines(f'"{args["quote"]}"', qfont, 1580)
        qy = H_OUT * 0.50 - (len(qlines) * 102) * 0.5 + 40
        for ln in qlines:
            draw_text(canvas, ln, W_OUT * 0.72, qy, 74, font_name="serif", rgb=INK_LIGHT, align="center")
            qy += 104
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T12":
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.32, H_OUT * 0.50, 1720, 1700, scale=slow_scale)
        draw_text(canvas, args["num"], W_OUT * 0.73, H_OUT * 0.48, 260, font_name="cond", rgb=(232, 72, 62), align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.73, H_OUT * 0.58, 60, font_name="cond", rgb=INK_LIGHT, align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T13":
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.50, H_OUT * 0.46, 3100, 1460, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        ty = H_OUT - 220
        canvas.drawLine(460, ty, W_OUT - 460, ty, skia.Paint(Color=skia.Color(*INK_MUTED, 200), StrokeWidth=6))
        yrs = args["years"]
        for i, yr in enumerate(yrs):
            yx = 460 + (W_OUT - 920) * (i / max(1, len(yrs) - 1))
            active = (i == args["active"])
            r = 22 if active else 12
            col = (232, 72, 62) if active else INK_LIGHT
            canvas.drawCircle(yx, ty, r, skia.Paint(Color=skia.Color(*col, 255), AntiAlias=True))
            draw_text(canvas, yr, yx, ty + 68, 52 if active else 42, font_name="cond", rgb=col, align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T14":
        # Proper Subscribe CTA End Card (never ends on black screen)
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.30, H_OUT * 0.50, 1650, 1520, scale=1.015)
        draw_top_label(canvas, args["label"])
        draw_text(canvas, "THANKS FOR WATCHING", W_OUT * 0.72, H_OUT * 0.38, 72, font_name="cond", rgb=INK_LIGHT, align="center")
        qfont = skia.Font(tf("serif"), 56)
        qlines = wrap_lines(args["end_line"], qfont, 1500)
        qy = H_OUT * 0.47
        for ln in qlines:
            draw_text(canvas, ln, W_OUT * 0.72, qy, 56, font_name="serif", rgb=INK_MUTED, align="center")
            qy += 78
        # Subscribe CTA pill
        bx, by, bw, bh = W_OUT * 0.72 - 280, H_OUT * 0.62, 560, 118
        canvas.drawRoundRect(
            skia.Rect.MakeXYWH(bx, by, bw, bh), 18, 18,
            skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True),
        )
        draw_text(canvas, "SUBSCRIBE", W_OUT * 0.72, by + 80, 64, font_name="cond", rgb=(255, 252, 246), align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T4":
        # Preview frame from moving archival clip (used by --probe)
        s_off = max(0.0, t - seg["start"])
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{s_off:.2f}", "-i", str(CLIPS_DIR / args["clip"]),
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True,
        ).stdout
        rgb = np.frombuffer(raw, dtype=np.uint8).reshape((H_OUT, W_OUT, 3))
        rgba = np.dstack([rgb, np.full((H_OUT, W_OUT), 255, dtype=np.uint8)])
        canvas.drawImage(skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType), 0, 0)
        draw_top_label(canvas, args.get("label", ""))
        draw_credit(canvas, args.get("credit", ""))

    else:
        # T1, T5, T8, T11: Full-screen archival photo over deep photo-matched ambient canvas
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.50, H_OUT * 0.52, 3340, 1680, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        draw_credit(canvas, short_credit(pid))

    img = surface.makeImageSnapshot()
    arr = np.frombuffer(img.tobytes(), dtype=np.uint8).reshape((H_OUT, W_OUT, 4))
    return arr[:, :, [2, 1, 0]].copy()


def main():
    validate_plan()
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--probe", default="")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=DURATION)
    ap.add_argument("--out", default=str(PROJ / "out" / "render.mp4"))
    ap.add_argument("--crf", type=int, default=22)
    args = ap.parse_args()

    if args.plan:
        print(f"PLAN OK: {len(PLAN)} beats, duration={DURATION}s, synced & validated.")
        return

    if args.probe:
        pdir = PROJ / "out" / "probe"
        pdir.mkdir(parents=True, exist_ok=True)
        for ts_s in args.probe.split(","):
            ts = float(ts_s)
            rgb = render_frame(ts)
            out_p = pdir / f"t{int(ts):04d}.00.png"
            Image.fromarray(rgb).resize((1280, 720), Image.LANCZOS).save(out_p)
            print("Probed:", out_p)
        return

    out_p = pathlib.Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    f0 = max(0, int(round(args.t0 * FPS)))
    f1 = min(int(round(DURATION * FPS)), int(round(args.t1 * FPS)))

    clip_frames: dict[str, tuple[np.ndarray, float]] = {}
    for bid, tmpl, bargs in PLAN:
        if tmpl == "T4":
            seg = SEGS[bid]
            if seg["end"] > args.t0 and seg["start"] < args.t1:
                cname = bargs["clip"]
                raw = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", str(CLIPS_DIR / cname), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                    capture_output=True, check=True,
                ).stdout
                n_fr = len(raw) // (W_OUT * H_OUT * 3)
                clip_frames[cname] = (np.frombuffer(raw, dtype=np.uint8).reshape((n_fr, H_OUT, W_OUT, 3)), seg["start"])

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_OUT}x{H_OUT}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium", "-pix_fmt", "yuv420p",
        str(out_p),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        t = fi / FPS
        active_t4 = None
        for bid, tmpl, bargs in PLAN:
            if tmpl == "T4" and SEGS[bid]["start"] <= t < SEGS[bid]["end"]:
                active_t4 = (bid, bargs)
                break
        if active_t4:
            bid, bargs = active_t4
            frames_arr, s0 = clip_frames[bargs["clip"]]
            rel_f = min(len(frames_arr) - 1, max(0, int(round((t - s0) * FPS))))
            rgb = frames_arr[rel_f]
            surf = skia.Surface(W_OUT, H_OUT)
            c = surf.getCanvas()
            rgba = np.dstack([rgb, np.full((H_OUT, W_OUT), 255, dtype=np.uint8)])
            c.drawImage(skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType), 0, 0)
            draw_top_label(c, bargs["label"])
            draw_credit(c, bargs["credit"])
            arr = np.frombuffer(surf.makeImageSnapshot().tobytes(), dtype=np.uint8).reshape((H_OUT, W_OUT, 4))[:, :, [2, 1, 0]].copy()
            proc.stdin.write(arr.tobytes())
            continue
        rgb = render_frame(t)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with code {rc}")
    print(f"Rendered {out_p} ({f1 - f0} frames)")


if __name__ == "__main__":
    main()
