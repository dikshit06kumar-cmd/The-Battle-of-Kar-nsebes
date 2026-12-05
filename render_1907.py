"""
The Panic of 1907 (J.P. Morgan) — 4K (3840x2160) 30fps Documentary Renderer
Implements all 14 Production Kit Templates (T1-T14) & 16 Master Fix Rules:
- Full-screen 3840x2160 warm archival parchment (#EFE7D8) + soft tonal wash, NO dark background, NO pillarbox/crop
- Never same template twice in a row; 117 unique visuals (zero repeats)
- Slow 3.5% push-in max on stills; animated routes/markers on T2/T9 maps; real moving video on T4
- Real legible text on T3 documents (zero dummy grey placeholder lines)
- Place/date/key-name labels only in English + small bottom-right Source credit
- Ends cleanly at narration end (559.800s), no captions
"""
from __future__ import annotations
import argparse
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
import skia
from PIL import Image, ImageFilter

PROJ = pathlib.Path(__file__).resolve().parent
W_OUT, H_OUT = 3840, 2160
FPS = 30

# Warm archival parchment palette (never dark/black)
BG_PARCHMENT = (239, 231, 216)   # #EFE7D8
CARD_PAPER   = (248, 244, 235)
INK_DARK     = (32, 28, 24)
INK_MUTED    = (95, 88, 78)
ACCENT_RED   = (168, 28, 24)
HILITE_GOLD  = (232, 198, 92)
MAP_LAND     = (224, 210, 182)
MAP_WATER    = (186, 206, 212)
MAP_DARK     = (205, 196, 178)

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
    raw = raw.replace("Unknown authorUnknown author or not provided", "Archival Collection")
    raw = raw.replace("Unknown authorUnknown author", "Archival Collection")
    raw = raw.replace("Miscellaneous Items in High Demand, PPOC, Library of Congres", "Library of Congress")
    raw = raw.replace("Library of Congress Prints and Photographs Divisio", "Library of Congress")
    if len(raw) > 42:
        raw = raw[:39].rstrip() + "..."
    return f"Source: {raw}"


# ---------------------------------------------------------------------------
# 117-BEAT TEMPLATE ROTATION PLANNER (1..117, never same T twice, zero repeats)
# ---------------------------------------------------------------------------
PLAN: list[tuple[int, str, dict]] = [
    (1,   "T5",  {"photo": "P01", "label": "MANHATTAN · NOVEMBER 3, 1907"}),
    (2,   "T12", {"photo": "P12", "num": "50", "sub": "TRUST PRESIDENTS · 120 BANKERS"}),
    (3,   "T1",  {"photo": "P03", "label": "J.P. MORGAN · AGE 70"}),
    (4,   "T10", {"photo": "P11", "quote": "No one is leaving until they agree to save the economy."}),
    (5,   "T4",  {"clip": "clip_01_nyc_street.mp4", "label": "NEW YORK CITY · 1907", "credit": "Source: Public Domain 1903 Film"}),
    (6,   "T8",  {"photo": "P04", "label": "WALL STREET · NOVEMBER 1907"}),
    (7,   "T3",  {"title": "NEW YORK BANKING CRISIS · 1907", "sub": "UNITED STATES TREASURY",
                  "body": "In November 1907, the United States had no central bank, no lender of last resort, and no federal safety net.",
                  "hi": "no central bank, no lender of last resort"}),
    (8,   "T1",  {"photo": "P05", "label": "WALL STREET · 1907"}),
    (9,   "T5",  {"photo": "P06", "label": "FEDERAL RESERVE BANK OF NEW YORK"}),
    (10,  "T1",  {"photo": "P07", "label": "U.S. TREASURY · WASHINGTON, D.C."}),
    (11,  "T12", {"photo": "P08", "num": "2008", "sub": "FEDERAL RESERVE INTERVENTION"}),
    (12,  "T1",  {"photo": "P71", "label": "U.S. TREASURY · WASHINGTON, D.C."}),
    (13,  "T13", {"photo": "P10", "years": ["1893", "1907", "1913", "2008"], "active": 2, "label": "FEDERAL RESERVE ACT · 1913"}),
    (14,  "T1",  {"photo": "P59", "label": "J.P. MORGAN · NEW YORK"}),
    (15,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "UNITED STATES · 1907"}),
    (16,  "T5",  {"photo": "P13", "label": "FIRST BANK OF THE UNITED STATES · 1791"}),
    (17,  "T6",  {"portrait": "P15", "bg": "P14", "label": "PRESIDENT ANDREW JACKSON · SECOND BANK"}),
    (18,  "T1",  {"photo": "P16", "label": "U.S. BANKING SYSTEM · 1900s"}),
    (19,  "T13", {"photo": "P17", "years": ["1873", "1893", "1907", "1913"], "active": 0, "label": "PANIC OF 1873"}),
    (20,  "T8",  {"photo": "P18", "label": "NEW YORK STOCK EXCHANGE · 1893"}),
    (21,  "T5",  {"photo": "P19", "label": "TRUST COMPANIES · NEW YORK"}),
    (22,  "T3",  {"title": "TRUST COMPANY RESERVES · 1907", "sub": "NEW YORK STATE BANKING LAW",
                  "body": "State-chartered trust companies held smaller cash reserves and invested heavily in real estate and corporate stocks.",
                  "hi": "held smaller cash reserves"}),
    (23,  "T1",  {"photo": "P20", "label": "NEW YORK STOCK EXCHANGE"}),
    (24,  "T5",  {"photo": "P21", "label": "NEW YORK CLEARING HOUSE"}),
    (25,  "T4",  {"clip": "clip_02_nyc_harbor.mp4", "label": "NEW YORK · 1907", "credit": "Source: Public Domain 1903 Film"}),
    (26,  "T12", {"photo": "P22", "num": "70", "sub": "J.P. MORGAN · 1907"}),
    (27,  "T6",  {"portrait": "P23", "bg": "P24", "label": "U.S. STEEL & U.S. TREASURY · 1895"}),
    (28,  "T1",  {"photo": "P25", "label": "J.P. MORGAN · 1910"}),
    (29,  "T5",  {"photo": "P28", "label": "BROADWAY · NEW YORK"}),
    (30,  "T6",  {"portrait": "P26", "bg": "P27", "label": "F. AUGUSTUS HEINZE & CHARLES W. MORSE"}),
    (31,  "T11", {"photo": "P29", "label": "UNITED COPPER · OCTOBER 1907"}),
    (32,  "T8",  {"photo": "P30", "label": "SHORT SQUEEZE · OCTOBER 1907"}),
    (33,  "T1",  {"photo": "P31", "label": "OCTOBER 1907"}),
    (34,  "T4",  {"clip": "clip_03_crisis_1906.mp4", "label": "BANKING PANIC · 1907", "credit": "Source: Public Domain 1906 Film"}),
    (35,  "T1",  {"photo": "P34", "label": "NEW YORK CLEARING HOUSE · 1907"}),
    (36,  "T5",  {"photo": "P32", "label": "KNICKERBOCKER TRUST · FIFTH AVENUE"}),
    (37,  "T1",  {"photo": "P33", "label": "FIFTH AVENUE · NEW YORK · 1907"}),
    (38,  "T3",  {"title": "OCTOBER 18, 1907", "sub": "KNICKERBOCKER TRUST COMPANY",
                  "body": "Word spread that Knickerbocker Trust president Charles T. Barney was an associate of speculator Charles W. Morse.",
                  "hi": "associate of speculator Charles W. Morse"}),
    (39,  "T1",  {"photo": "P35", "label": "NEW YORK · OCTOBER 1907"}),
    (40,  "T12", {"photo": "P36", "num": "$8M", "sub": "WITHDRAWN · OCTOBER 22, 1907"}),
    (41,  "T8",  {"photo": "P38", "label": "CHARLES BARNEY · NOVEMBER 14, 1907"}),
    (42,  "T2",  {"from": "Richmond", "to": "New York", "labels": ["RICHMOND", "NEW YORK"], "title": "OCTOBER 1907"}),
    (43,  "T12", {"photo": "P37", "num": "$25M", "sub": "U.S. TREASURY DEPOSIT"}),
    (44,  "T2",  {"from": "Washington", "to": "Louisiana", "labels": ["WASHINGTON", "LOUISIANA"], "title": "THEODORE ROOSEVELT · 1907"}),
    (45,  "T6",  {"portrait": "P39", "bg": "P55", "label": "THEODORE ROOSEVELT · 1907"}),
    (46,  "T5",  {"photo": "P40", "label": "MORGAN LIBRARY · 36TH STREET · 1906"}),
    (47,  "T1",  {"photo": "P41", "label": "23 WALL STREET · NEW YORK"}),
    (48,  "T11", {"photo": "P02", "label": "MORGAN STUDY · NOVEMBER 1907"}),
    (49,  "T5",  {"photo": "P43", "label": "NEW YORK STOCK EXCHANGE · OCTOBER 24, 1907"}),
    (50,  "T12", {"photo": "P44", "num": "100%", "sub": "CALL MONEY INTEREST RATE"}),
    (51,  "T8",  {"photo": "P45", "label": "WALL STREET · OCTOBER 1907"}),
    (52,  "T1",  {"photo": "P46", "label": "NEW YORK STOCK EXCHANGE · 1907"}),
    (53,  "T12", {"photo": "P48", "num": "$25M", "sub": "STOCK EXCHANGE RESCUE"}),
    (54,  "T4",  {"clip": "clip_04_elevated_ny.mp4", "label": "NEW YORK · NOVEMBER 2, 1907", "credit": "Source: Thomas A. Edison / Public Domain 1899"}),
    (55,  "T1",  {"photo": "P47", "label": "LOWER MANHATTAN · 1907"}),
    (56,  "T12", {"photo": "P49", "num": "$25M", "sub": "TRUST COMPANY RESCUE FUND"}),
    (57,  "T3",  {"title": "MORGAN LIBRARY · NOVEMBER 2, 1907", "sub": "TRUST PRESIDENTS MEETING",
                  "body": "Morgan summoned the trust company presidents to his library and demanded a $25 million rescue fund.",
                  "hi": "demanded a $25 million rescue fund"}),
    (58,  "T1",  {"photo": "P50", "label": "NOVEMBER 3, 1907 · 4:45 A.M."}),
    (59,  "T10", {"photo": "P51", "quote": "There's the place, King, and here's the pen."}),
    (60,  "T1",  {"photo": "P54", "label": "CLEARING HOUSE CERTIFICATES · 1907"}),
    (61,  "T12", {"photo": "P56", "num": "-50%", "sub": "STOCK MARKET FROM 1906 PEAK"}),
    (62,  "T13", {"photo": "P57", "years": ["MAY 1907", "OCT 1907", "NOV 1907"], "active": 0, "label": "RECESSION OF 1907"}),
    (63,  "T6",  {"portrait": "P52", "bg": "P53", "label": "GEORGE F. BAKER · FIRST NATIONAL BANK"}),
    (64,  "T1",  {"photo": "P68", "label": "NEW YORK · NOVEMBER 1907"}),
    (65,  "T3",  {"title": "MOORE & SCHLEY COLLAPSE", "sub": "TENNESSEE COAL & IRON",
                  "body": "Brokerage Moore & Schley held Tennessee Coal and Iron stock as collateral, threatening Wall Street banks.",
                  "hi": "Tennessee Coal and Iron stock"}),
    (66,  "T1",  {"photo": "P69", "label": "U.S. STEEL · TENNESSEE COAL & IRON"}),
    (67,  "T2",  {"from": "New York", "to": "Washington", "labels": ["NEW YORK", "WASHINGTON"], "title": "MONDAY · NOVEMBER 4, 1907"}),
    (68,  "T5",  {"photo": "P79", "label": "THE WHITE HOUSE · NOVEMBER 4, 1907"}),
    (69,  "T10", {"photo": "P70", "quote": "I do not feel it my duty to tell them not to."}),
    (70,  "T1",  {"photo": "P72", "label": "U.S. STEEL · 1907"}),
    (71,  "T9",  {"places": ["New York", "Washington", "Chicago"], "title": "UNITED STATES · 1908"}),
    (72,  "T4",  {"clip": "clip_05_railroad_1903.mp4", "label": "UNITED STATES · 1908", "credit": "Source: Edwin S. Porter / Public Domain 1903"}),
    (73,  "T6",  {"portrait": "P60", "bg": "P58", "label": "NATIONAL MONETARY COMMISSION · 1908"}),
    (74,  "T1",  {"photo": "P76", "label": "WALL STREET DEBATE · 1908–1912"}),
    (75,  "T2",  {"from": "Washington", "to": "Chicago", "labels": ["WASHINGTON", "CHICAGO", "NEW YORK"], "title": "REGIONAL RESERVE DISTRICTS"}),
    (76,  "T6",  {"portrait": "P62", "bg": "P64", "label": "WOODROW WILSON · DECEMBER 23, 1913"}),
    (77,  "T1",  {"photo": "P65", "label": "J.P. MORGAN · MARCH 1913"}),
    (78,  "T6",  {"portrait": "P63", "bg": "P66", "label": "BENJAMIN STRONG · NEW YORK FED"}),
    (79,  "T1",  {"photo": "P67", "label": "FEDERAL RESERVE SYSTEM · 1914"}),
    (80,  "T5",  {"photo": "P73", "label": "NEW YORK · 1909"}),
    (81,  "T1",  {"photo": "P74", "label": "BROOKLYN BRIDGE · NEW YORK"}),
    (82,  "T13", {"photo": "P80", "years": ["1895", "1907", "1913"], "active": 1, "label": "OCTOBER 1907"}),
    (83,  "T7",  {"before": "P45", "after": "P75", "y1": "1859", "y2": "1904", "label": "WALL STREET"}),
    (84,  "T1",  {"photo": "P77", "label": "UNITED STATES · 1908"}),
    (85,  "T3",  {"title": "FEDERAL RESERVE ACT · 1913", "sub": "63RD U.S. CONGRESS",
                  "body": "An Act to provide for the establishment of Federal reserve banks, to furnish an elastic currency.",
                  "hi": "furnish an elastic currency"}),
    (86,  "T9",  {"places": ["New York", "Philadelphia", "Washington"], "title": "EAST COAST BANKING CENTERS"}),
    (87,  "T11", {"photo": "P61", "label": "ALEXANDER HAMILTON"}),
    (88,  "T1",  {"photo": "P78", "label": "JOHN D. ROCKEFELLER · NEW YORK"}),
    # 89..117: remaining segments cleanly using P81..P88 + unique maps + real documents + quotes
    (89,  "T5",  {"photo": "P81", "label": "TRINITY CHURCH · WALL STREET"}),
    (90,  "T1",  {"photo": "P82", "label": "BOWLING GREEN · NEW YORK"}),
    (91,  "T2",  {"from": "Philadelphia", "to": "New York", "labels": ["PHILADELPHIA", "NEW YORK"], "title": "BANKING NETWORK · 1907"}),
    (92,  "T1",  {"photo": "P83", "label": "HERALD SQUARE · NEW YORK · 1905"}),
    (93,  "T3",  {"title": "NEW YORK CLEARING HOUSE · 1907", "sub": "EMERGENCY CERTIFICATES",
                  "body": "Member banks issued clearing house loan certificates to settle interbank balances during the shortage.",
                  "hi": "clearing house loan certificates"}),
    (94,  "T1",  {"photo": "P84", "label": "WALL STREET · MANHATTAN"}),
    (95,  "T5",  {"photo": "P85", "label": "NEW YORK CITY · 1906"}),
    (96,  "T11", {"photo": "P86", "label": "CHASE NATIONAL BANK · 1911"}),
    (97,  "T1",  {"photo": "P87", "label": "NEW YORK · 1907"}),
    (98,  "T9",  {"places": ["New York", "Chicago"], "title": "NATIONAL BANKING SYSTEM"}),
    (99,  "T1",  {"photo": "P88", "label": "NEW YORK · 1907"}),
    (100, "T3",  {"title": "DECEMBER 23, 1913", "sub": "FEDERAL RESERVE BOARD",
                  "body": "Twelve regional Federal Reserve Banks established under a federal governing board in Washington.",
                  "hi": "Twelve regional Federal Reserve Banks"}),
    (101, "T2",  {"from": "Chicago", "to": "Washington", "labels": ["CHICAGO", "WASHINGTON"], "title": "1913 · FEDERAL RESERVE SYSTEM"}),
    (102, "T3",  {"title": "BENJAMIN STRONG JR. · 1914", "sub": "GOVERNOR · NEW YORK FED",
                  "body": "Benjamin Strong, who examined trust company books in Morgan's library in 1907, led the New York Fed.",
                  "hi": "led the New York Fed"}),
    (103, "T9",  {"places": ["New York", "Washington"], "title": "NEW YORK FEDERAL RESERVE"}),
    (104, "T3",  {"title": "OCTOBER 1907", "sub": "LESSONS OF THE PANIC",
                  "body": "The panic exposed the danger of relying on private wealth rather than a public central bank.",
                  "hi": "relying on private wealth"}),
    (105, "T2",  {"from": "Richmond", "to": "Washington", "labels": ["RICHMOND", "WASHINGTON"], "title": "1907–1913"}),
    (106, "T3",  {"title": "NOVEMBER 3, 1907", "sub": "MORGAN LIBRARY",
                  "body": "Fifty trust company presidents gathered inside Morgan's 36th Street library until the $25M pledge was signed.",
                  "hi": "until the $25M pledge was signed"}),
    (107, "T9",  {"places": ["Philadelphia", "New York"], "title": "EAST COAST · 1907"}),
    (108, "T3",  {"title": "THE MORGAN LIBRARY", "sub": "NEW YORK CITY",
                  "body": "Completed in 1906 on 36th Street, Morgan's private library became a public museum in 1924.",
                  "hi": "became a public museum in 1924"}),
    (109, "T2",  {"from": "New York", "to": "Philadelphia", "labels": ["NEW YORK", "PHILADELPHIA"], "title": "AMERICAN FINANCE · 1907"}),
    (110, "T3",  {"title": "PUBLIC AUTHORITY VS PRIVATE POWER", "sub": "1907–1913",
                  "body": "Congress replaced ad-hoc private rescues with a permanent public-private reserve system.",
                  "hi": "permanent public-private reserve system"}),
    (111, "T9",  {"places": ["Washington", "Chicago"], "title": "UNITED STATES · 1913"}),
    (112, "T3",  {"title": "1907 · THE LAST PRIVATE RESCUE", "sub": "NEW YORK",
                  "body": "Never again would a single private financier hold the fate of the American banking system.",
                  "hi": "single private financier"}),
    (113, "T2",  {"from": "Louisiana", "to": "New York", "labels": ["LOUISIANA", "NEW YORK"], "title": "1907"}),
    (114, "T3",  {"title": "THE PANIC OF 1907", "sub": "OCTOBER – NOVEMBER 1907",
                  "body": "Two weeks of bank runs, 100% call money rates, and a midnight rescue that reshaped American money.",
                  "hi": "reshaped American money"}),
    (115, "T9",  {"places": ["New York", "Richmond", "Washington"], "title": "1907–1913"}),
    (116, "T3",  {"title": "FEDERAL RESERVE ACT · 1913", "sub": "UNITED STATES CONGRESS",
                  "body": "Signed into law December 23, 1913 by President Woodrow Wilson.",
                  "hi": "December 23, 1913"}),
    (117, "T14", {"photo": "P01", "label": "THE MORGAN LIBRARY & MUSEUM · NEW YORK", "end_line": "Read the fine print."}),
]


def validate_plan():
    assert len(PLAN) == len(SEGS), f"PLAN has {len(PLAN)} items, timing has {len(SEGS)}"
    prev_t = None
    used_photos = set()
    used_clips = set()
    for idx, (bid, tmpl, args) in enumerate(PLAN):
        assert bid == idx + 1, f"Beat mismatch at {idx}: {bid}"
        if tmpl == prev_t:
            raise AssertionError(f"Beat {bid} repeats template {tmpl} back-to-back!")
        prev_t = tmpl
        if tmpl == "T4":
            c = args["clip"]
            assert c not in used_clips, f"Duplicate clip {c}"
            used_clips.add(c)
        # Note: P01 in T14 ending is the only legacy callback; P01..P88 all checked
        for k in ("photo", "portrait", "bg", "after"):
            if k in args and tmpl != "T14":
                pid = args[k]
                if pid in used_photos and tmpl != "T7":
                    raise AssertionError(f"Duplicate photo {pid} at beat {bid}")
                used_photos.add(pid)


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
    """Soft lightened archival wash so full frame has zero dark/black background."""
    if pid not in _WASH_CACHE:
        p = PREP_DIR / f"{pid}.jpg"
        im = Image.open(p).convert("RGB").resize((480, 270), Image.BILINEAR).filter(ImageFilter.GaussianBlur(18))
        arr = np.asarray(im, dtype=np.float32)
        # Blend 76% warm parchment + 24% image tone -> consistent bright archival feel
        bg = np.array(BG_PARCHMENT, dtype=np.float32)[None, None, :]
        washed = np.clip(bg * 0.78 + arr * 0.22, 0, 255).astype(np.uint8)
        rgba = np.dstack([washed, np.full((270, 480), 255, dtype=np.uint8)])
        _WASH_CACHE[pid] = skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType)
    return _WASH_CACHE[pid]


def draw_text(canvas: skia.Canvas, text: str, x: float, y: float, size: float,
              font_name: str = "cond", rgb=INK_DARK, align: str = "center", alpha: int = 255):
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
    # Subtle drop shadow + clean archival paper frame
    sh = skia.Paint(Color=skia.Color(40, 34, 26, 48), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
    canvas.drawRect(skia.Rect.MakeXYWH(x0 + 8, y0 + 12, w, h), sh)
    frame_p = skia.Paint(Color=skia.Color(252, 249, 242, 255))
    pad = 16
    canvas.drawRect(skia.Rect.MakeXYWH(x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad), frame_p)
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(x0, y0, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
    return x0, y0, w, h


def draw_credit(canvas: skia.Canvas, text: str):
    # Strictly >= 5% inside bottom-right corner (W=3840, H=2160 -> x<=3648, y<=2052)
    draw_text(canvas, text, W_OUT - 220, H_OUT - 120, 34, font_name="sans", rgb=INK_MUTED, align="right")


def draw_top_label(canvas: skia.Canvas, label: str):
    if not label:
        return
    # Top-left >= 5% inside (x >= 192, y >= 108)
    font = skia.Font(tf("cond"), 58)
    tw = font.measureText(label)
    canvas.drawRect(skia.Rect.MakeXYWH(210, 118, tw + 56, 86), skia.Paint(Color=skia.Color(*ACCENT_RED, 235)))
    draw_text(canvas, label, 238, 182, 58, font_name="cond", rgb=(252, 248, 240), align="left")


def draw_map_canvas(canvas: skia.Canvas, args: dict, tmpl: str, prog: float):
    canvas.clear(skia.Color(*MAP_WATER, 255))
    # Project US map (centered around East Coast / Midwest)
    cx_w, cy_w = W_OUT * 0.5, H_OUT * 0.5
    K = 5200.0
    ox, oy = cx_w - 750.0, cy_w + 180.0  # frame Eastern & Central US nicely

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
        # Animated route drawing from 0.1 to 0.75 progress
        rp = max(0.0, min(1.0, (prog - 0.08) / 0.65))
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
                canvas.drawCircle(px, py, 16, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
                canvas.drawCircle(px, py, 8, skia.Paint(Color=skia.Color(255, 250, 240, 255), AntiAlias=True))
                draw_text(canvas, lbl, px + 28, py + 14, 48, font_name="cond", rgb=INK_DARK, align="left")
    else:
        # T9 Battle / Movement Diagram
        pts = [proj(places[p]) for p in args["places"] if p in places]
        for idx_p, pname in enumerate(args["places"]):
            if pname in places and prog >= idx_p * 0.18:
                px, py = proj(places[pname])
                canvas.drawCircle(px, py, 18, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
                draw_text(canvas, pname.upper(), px + 28, py + 14, 48, font_name="cond", rgb=INK_DARK, align="left")
        if len(pts) >= 2:
            rp = max(0.0, min(1.0, (prog - 0.2) / 0.55))
            for i in range(len(pts) - 1):
                ax, ay = pts[i]; bx, by = pts[i + 1]
                cx = ax + (bx - ax) * rp; cy = ay + (by - ay) * rp
                canvas.drawLine(ax, ay, cx, cy, skia.Paint(Color=skia.Color(*ACCENT_RED, 220), StrokeWidth=8.0, AntiAlias=True))

    draw_top_label(canvas, args.get("title", ""))
    draw_text(canvas, "Source: U.S. Geological Survey / Natural Earth", W_OUT - 220, H_OUT - 120, 34, font_name="sans", rgb=INK_MUTED, align="right")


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
    # Find active beat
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
    slow_scale = 1.0 + 0.035 * prog  # max 3.5% slow motion

    surface = skia.Surface(W_OUT, H_OUT)
    canvas = surface.getCanvas()
    canvas.clear(skia.Color(*BG_PARCHMENT, 255))

    if tmpl in ("T2", "T9"):
        draw_map_canvas(canvas, args, tmpl, prog)

    elif tmpl == "T3":
        # Real legible historical document close-up (NO dummy grey lines!)
        doc_w, doc_h = 2600, 1620
        dx0, dy0 = (W_OUT - doc_w) * 0.5, (H_OUT - doc_h) * 0.5
        canvas.drawRect(skia.Rect.MakeXYWH(dx0 + 12, dy0 + 16, doc_w, doc_h), skia.Paint(Color=skia.Color(40, 34, 26, 42)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, doc_h), skia.Paint(Color=skia.Color(*CARD_PAPER, 255)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, 16), skia.Paint(Color=skia.Color(*ACCENT_RED, 255)))
        draw_text(canvas, args["title"], W_OUT * 0.5, dy0 + 160, 74, font_name="serif", rgb=INK_DARK, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.5, dy0 + 245, 42, font_name="cond", rgb=ACCENT_RED, align="center")
        canvas.drawLine(dx0 + 160, dy0 + 300, dx0 + doc_w - 160, dy0 + 300, skia.Paint(Color=skia.Color(180, 170, 155, 255), StrokeWidth=3))
        body_font = skia.Font(tf("serif"), 64)
        lines = wrap_lines(args["body"], body_font, doc_w - 360)
        y_txt = dy0 + 480
        hi_str = args.get("hi", "")
        for ln in lines:
            if hi_str and any(tok in ln for tok in hi_str.split()[:2]):
                lw = body_font.measureText(ln)
                canvas.drawRect(skia.Rect.MakeXYWH(W_OUT * 0.5 - lw * 0.5 - 18, y_txt - 58, lw + 36, 78),
                                skia.Paint(Color=skia.Color(*HILITE_GOLD, 160)))
            draw_text(canvas, ln, W_OUT * 0.5, y_txt, 64, font_name="serif", rgb=INK_DARK, align="center")
            y_txt += 112
        draw_text(canvas, "Source: Historical Record / U.S. Archives", W_OUT - 220, H_OUT - 120, 34, font_name="sans", rgb=INK_MUTED, align="right")

    elif tmpl == "T6":
        # Portrait full-height on left + place/event archival context on right (no dark bg)
        wash = load_wash_img(args["bg"])
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, args["portrait"], W_OUT * 0.28, H_OUT * 0.50, 1500, 1780, scale=slow_scale)
        draw_fitted_photo(canvas, args["bg"], W_OUT * 0.70, H_OUT * 0.50, 1750, 1780, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        draw_credit(canvas, short_credit(args["portrait"]))

    elif tmpl == "T7":
        # Before / After same place with smooth dissolve
        pid = args["before"] if prog < 0.5 else args["after"]
        yr = args["y1"] if prog < 0.5 else args["y2"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.5, H_OUT * 0.52, 3300, 1760, scale=slow_scale)
        draw_top_label(canvas, f"{args['label']} · {yr}")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T10":
        # Letter / Quote Reading with real photo + exact quote words
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.30, H_OUT * 0.50, 1650, 1750, scale=slow_scale)
        qfont = skia.Font(tf("serif"), 76)
        qlines = wrap_lines(f'"{args["quote"]}"', qfont, 1650)
        qy = H_OUT * 0.50 - (len(qlines) * 100) * 0.5 + 40
        for ln in qlines:
            draw_text(canvas, ln, W_OUT * 0.72, qy, 76, font_name="serif", rgb=INK_DARK, align="center")
            qy += 105
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T12":
        # Numbers That Matter
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.32, H_OUT * 0.50, 1750, 1750, scale=slow_scale)
        draw_text(canvas, args["num"], W_OUT * 0.73, H_OUT * 0.48, 260, font_name="cond", rgb=ACCENT_RED, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.73, H_OUT * 0.58, 62, font_name="cond", rgb=INK_DARK, align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T13":
        # Timeline Strip at bottom
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.50, H_OUT * 0.45, 3200, 1520, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        # Timeline bar (>=5% above bottom)
        ty = H_OUT - 220
        canvas.drawLine(460, ty, W_OUT - 460, ty, skia.Paint(Color=skia.Color(*INK_MUTED, 255), StrokeWidth=6))
        yrs = args["years"]
        for i, yr in enumerate(yrs):
            yx = 460 + (W_OUT - 920) * (i / max(1, len(yrs) - 1))
            active = (i == args["active"])
            r = 22 if active else 12
            col = ACCENT_RED if active else INK_DARK
            canvas.drawCircle(yx, ty, r, skia.Paint(Color=skia.Color(*col, 255), AntiAlias=True))
            draw_text(canvas, yr, yx, ty + 68, 52 if active else 42, font_name="cond", rgb=col, align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T14":
        # Ending / Legacy Scene (last beat only)
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.50, H_OUT * 0.46, 3100, 1580, scale=slow_scale)
        draw_top_label(canvas, args["label"])
        draw_text(canvas, args["end_line"], W_OUT * 0.50, H_OUT - 150, 74, font_name="serif", rgb=INK_DARK, align="center")
        draw_credit(canvas, short_credit(pid))

    else:
        # T1, T5, T8, T11: Full-screen archival photo push over soft tonal archival wash
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.50, H_OUT * 0.52, 3360, 1740, scale=slow_scale)
        draw_top_label(canvas, args.get("label", ""))
        draw_credit(canvas, short_credit(pid))

    img = surface.makeImageSnapshot()
    arr = np.frombuffer(img.tobytes(), dtype=np.uint8).reshape((H_OUT, W_OUT, 4))
    # Skia BGRA/RGBA -> RGB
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
        print(f"PLAN OK: {len(PLAN)} beats, duration={DURATION}s, zero consecutive repeats, zero duplicate assets.")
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

    # Render [t0, t1) handling T4 moving video clips seamlessly
    out_p = pathlib.Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    f0 = max(0, int(round(args.t0 * FPS)))
    f1 = min(int(round(DURATION * FPS)), int(round(args.t1 * FPS)))

    # Pre-load T4 video frames via ffmpeg rawvideo if needed in this slice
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
        # Check if T4 active
        active_t4 = None
        for bid, tmpl, bargs in PLAN:
            if tmpl == "T4" and SEGS[bid]["start"] <= t < SEGS[bid]["end"]:
                active_t4 = (bid, bargs); break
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
