"""
How McDonald's Really Makes Money — TubeRise DocMaker 4K (3840x2160) 30fps Renderer
- Majority moving 4K stock footage (>55% of beats & runtime) with TubeRise overlays:
  * S_FULL: Full-screen 4K stock footage + typewriter mono tape tag + red leader line & pin
  * S_STAT: Full-screen 4K stock footage + bold TubeRise stat panel
  * S_CARD: Full-screen 4K stock footage + 3D rotated cream-bordered archival card & red pin
- Signature TubeRise Evidence-Board & Vintage 2D Insert grammar:
  * B_YEAR: Rolling serif Year Card (1948, 1955, 1956, 1961, 2024) on deep teal #16282A board
  * B_DOC: Ruled paper dossier with hand-wobble red underline/circle & RGB-split Stamp Slam
  * B_THESIS: Mono strike-through ("FOOD BUSINESS" -> "REAL ESTATE BUSINESS.")
  * B_MAP: Teal-tinted US map with animated red dashed route & pins
  * B_PHOTO: Evidence-board 3D rotated cream-bordered archival print with red pin & string
  * VINTAGE: 12fps boiling-ink 2D silent-film insert (1961 San Bernardino / "The Big M") + iris wipes
  * T14: Glitch End Title ("THE BURGER IS JUST THE BAIT.") + Subscribe CTA
- Streaming ffmpeg pipe per clip (<50 MB RAM, safe for 20-way GitHub Actions matrix), no captions, 769.800s exact end
"""
from __future__ import annotations
import argparse
import json
import math
import pathlib
import subprocess

import numpy as np
import skia
from PIL import Image, ImageFilter

PROJ = pathlib.Path(__file__).resolve().parent
W_OUT, H_OUT = 3840, 2160
FPS = 30

# TubeRise DocMaker Palette
TEAL_BG      = (22, 40, 42)      # #16282A deep teal evidence board
TEAL_DARK    = (16, 30, 32)
CARD_CREAM   = (234, 227, 210)   # #EAE3D2 cream paper border
RULED_PAPER  = (228, 218, 196)
INK_DARK     = (32, 28, 24)
INK_LIGHT    = (244, 239, 230)
INK_MUTED    = (216, 208, 194)
ACCENT_RED   = (208, 49, 45)     # #D0312D TubeRise signature red
SEPIA_PAPER  = (226, 208, 172)
SEPIA_INK    = (52, 38, 26)
SEPIA_MID    = (150, 124, 92)
MAP_LAND     = (150, 150, 112)
MAP_WATER    = (22, 40, 42)
MAP_DARK     = (92, 102, 78)

TIMING = json.loads((PROJ / "audio" / "timing.json").read_text(encoding="utf-8"))
SEGS = {s["id"]: s for s in TIMING["segments"]}
DURATION = float(TIMING["total_duration"])

PHOTOS_META = {
    p["id"]: p for p in json.loads((PROJ / "photos.json").read_text(encoding="utf-8"))["photos"]
}
PREP_DIR = PROJ / "assets" / "prep" / "photos"
CLIPS_DIR = PROJ / "assets" / "clips"
MAP_DATA = json.loads((PROJ / "assets" / "prep" / "map_us_mcd.json").read_text(encoding="utf-8"))
FONTS_DIR = PROJ / "fonts"

# 17 verified clean 4K stock clips
CLIPS = [
    "clip_01_chicago_aerial1.mp4",
    "clip_02_chicago_aerial2.mp4",
    "clip_03_chicago_drone1.mp4",
    "clip_04_chicago_drone2.mp4",
    "clip_05_chicago_lights.mp4",
    "clip_06_mcd_food.mp4",
    "clip_08_osaka_street.mp4",
    "clip_09_la_freeway1.mp4",
    "clip_10_la_freeway2.mp4",
    "clip_11_la_freeway3.mp4",
    "clip_14_mall_drive1.mp4",
    "clip_15_mall_drive2.mp4",
    "clip_16_chi_build1.mp4",
    "clip_17_chi_build2.mp4",
    "clip_18_cows_farm1.mp4",
    "clip_19_cows_farm2.mp4",
    "clip_24_mall_int1.mp4",
]

CLIP_CREDITS = {
    "clip_01_chicago_aerial1.mp4": "Source: Wikimedia Commons / CC BY 3.0",
    "clip_02_chicago_aerial2.mp4": "Source: Wikimedia Commons / CC BY 3.0",
    "clip_03_chicago_drone1.mp4":  "Source: Wikimedia Commons / CC BY 3.0",
    "clip_04_chicago_drone2.mp4":  "Source: Wikimedia Commons / CC BY 3.0",
    "clip_05_chicago_lights.mp4":  "Source: Wikimedia Commons / CC BY 3.0",
    "clip_06_mcd_food.mp4":        "Source: Wikimedia Commons / CC BY 3.0",
    "clip_08_osaka_street.mp4":    "Source: Wikimedia Commons / CC BY 3.0",
    "clip_09_la_freeway1.mp4":     "Source: Wikimedia Commons / CC BY 3.0",
    "clip_10_la_freeway2.mp4":     "Source: Wikimedia Commons / CC BY 3.0",
    "clip_11_la_freeway3.mp4":     "Source: Wikimedia Commons / CC BY 3.0",
    "clip_14_mall_drive1.mp4":     "Source: Wikimedia Commons / CC BY 3.0",
    "clip_15_mall_drive2.mp4":     "Source: Wikimedia Commons / CC BY 3.0",
    "clip_16_chi_build1.mp4":      "Source: Wikimedia Commons / CC BY 3.0",
    "clip_17_chi_build2.mp4":      "Source: Wikimedia Commons / CC BY 3.0",
    "clip_18_cows_farm1.mp4":      "Source: Wikimedia Commons / CC BY-SA 4.0",
    "clip_19_cows_farm2.mp4":      "Source: Wikimedia Commons / CC BY-SA 4.0",
    "clip_24_mall_int1.mp4":       "Source: Wikimedia Commons / CC BY-SA 4.0",
}


def short_credit(pid: str) -> str:
    raw = (PHOTOS_META.get(pid, {}).get("credit") or "Wikimedia Commons").strip().replace("\n", " ")
    if len(raw) > 42:
        raw = raw[:39].rstrip() + "..."
    return f"Source: {raw}"


# ---------------------------------------------------------------------------
# 185-BEAT TUBERISE DOCMAKER + MAJORITY 4K STOCK FOOTAGE PLAN (>55% STOCK!)
# ---------------------------------------------------------------------------
PLAN: list[tuple[int, str, dict]] = [
    # Scene 1: Hook (0:00 - 1:14)
    (1,   "S_CARD",   {"clip": "clip_01_chicago_aerial1.mp4", "photo": "M125", "tag": "WHAT BUSINESS IS MCDONALD'S IN?"}),
    (2,   "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "BURGERS · THE OBVIOUS ANSWER"}),
    (3,   "B_PHOTO",  {"photo": "M126", "tag": "BILLIONS WITHOUT ANYONE NOTICING", "rot": -2.5}),
    (4,   "S_STAT",   {"clip": "clip_02_chicago_aerial2.mp4", "num": "43,000+", "sub": "RESTAURANTS IN 100+ COUNTRIES"}),
    (5,   "S_CARD",   {"clip": "clip_24_mall_int1.mp4", "photo": "M002", "tag": "69M DAILY · $130B SYSTEM SALES"}),
    (6,   "S_STAT",   {"clip": "clip_03_chicago_drone1.mp4", "num": "$25.9B", "sub": "MCDONALD'S CORPORATION REVENUE"}),
    (7,   "B_DOC",    {"title": "THE REVENUE GAP · 2024", "lines": ["$130B SYSTEMWIDE REGISTER SALES", "$25.9B CORPORATE REVENUE", "WHERE DID THE REST GO?"], "circle": 2}),
    (8,   "B_THESIS", {"old": "IN THE FOOD BUSINESS.", "new": "IN THE REAL ESTATE BUSINESS.", "photo": "M045"}),
    (9,   "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "REAL ESTATE · IT JUST SELLS BURGERS"}),
    (10,  "S_CARD",   {"clip": "clip_09_la_freeway1.mp4", "photo": "M091", "tag": "THE BURGER IS THE BAIT"}),
    (11,  "B_PHOTO",  {"photo": "M096", "tag": "HAPPY MEAL · THE MACHINE", "rot": 2.8}),
    (12,  "S_FULL",   {"clip": "clip_18_cows_farm1.mp4", "tag": "BUY BEEF · COOK IT · SELL IT"}),
    (13,  "S_CARD",   {"clip": "clip_15_mall_drive2.mp4", "photo": "M099", "tag": "THE BETTER THE BURGER?"}),
    (14,  "S_FULL",   {"clip": "clip_10_la_freeway2.mp4", "tag": "SCALE SO LARGE · PROFITS FLOOD"}),
    (15,  "B_PHOTO",  {"photo": "M003", "tag": "CHEAP INGREDIENTS · VOLUME", "rot": -2.0}),
    (16,  "B_DOC",    {"title": "POPULAR ASSUMPTION", "lines": ["CHEAP INGREDIENTS", "MASSIVE BURGER VOLUME", "WHAT DO THE NUMBERS SHOW?"], "underline": 2}),
    (17,  "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "WHAT THE NUMBERS ACTUALLY SHOW"}),
    (18,  "S_STAT",   {"clip": "clip_11_la_freeway3.mp4", "num": "95%", "sub": "RESTAURANTS ARE FRANCHISED"}),
    (19,  "S_CARD",   {"clip": "clip_19_cows_farm2.mp4", "photo": "M007", "tag": "INDEPENDENT BUSINESS OWNERS"}),
    (20,  "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "BUY BEEF · HIRE · FLIP BURGERS"}),
    (21,  "B_DOC",    {"title": "CORE QUESTION", "lines": ["95% OWNED BY FRANCHISEES", "WHAT IS MCDONALD'S SELLING THEM?"], "circle": 1}),

    # Scene 2: San Bernardino, 1948 (1:14 - 1:58)
    (22,  "B_MAP",    {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "SAN BERNARDINO · 1940s"}),
    (23,  "B_PHOTO",  {"photo": "M081", "tag": "1940s DRIVE-IN BARBECUE", "rot": 2.4}),
    (24,  "B_YEAR",   {"year": "1948", "sub": "SAN BERNARDINO, CALIFORNIA"}),
    (25,  "B_DOC",    {"title": "THE NINE-ITEM MENU · 1948", "lines": ["HAMBURGERS & CHEESEBURGERS", "SOFT DRINKS · MILK · COFFEE", "POTATO CHIPS & PIE"], "underline": 0}),
    (26,  "B_PHOTO",  {"photo": "M016", "tag": "FRIES & SHAKES ADDED · 1949", "rot": -3.0}),
    (27,  "B_PHOTO",  {"photo": "M134", "tag": "ASSEMBLY-LINE KITCHEN", "rot": 2.2}),
    (28,  "B_PHOTO",  {"photo": "M027", "tag": "SPEEDEE SERVICE SYSTEM", "rot": -2.4}),
    (29,  "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "CHEAP · FAST · CONSISTENT"}),
    (30,  "S_STAT",   {"clip": "clip_14_mall_drive1.mp4", "num": "14 → 10", "sub": "EARLY BROTHER FRANCHISES"}),
    (31,  "B_PHOTO",  {"photo": "M026", "tag": "ENTER RAY KROC · 1954", "rot": 2.6}),

    # Scene 3: Ray Kroc, 1954-1955 (1:58 - 2:59)
    (32,  "B_YEAR",   {"year": "1954", "sub": "RAY KROC · MULTIMIXER SALESMAN"}),
    (33,  "S_STAT",   {"clip": "clip_10_la_freeway2.mp4", "num": "8", "sub": "MULTIMIXERS · ONE SMALL STORE"}),
    (34,  "B_MAP",    {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "KROC TRAVELS WEST · 1954"}),
    (35,  "S_CARD",   {"clip": "clip_15_mall_drive2.mp4", "photo": "M022", "tag": "A MACHINE YOU COULD COPY"}),
    (36,  "B_DOC",    {"title": "THE FRANCHISE MACHINE", "lines": ["STANDARDIZED SYSTEM", "COPY ACROSS THE COUNTRY"], "underline": 1}),
    (37,  "B_YEAR",   {"year": "1955", "sub": "DES PLAINES, ILLINOIS · APRIL 1955"}),
    (38,  "B_PHOTO",  {"photo": "M043", "tag": "MCDONALD'S NO. 1 · DES PLAINES", "rot": -2.2}),
    (39,  "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "SUCCESSFUL · YET NEARLY BROKE"}),
    (40,  "S_STAT",   {"clip": "clip_16_chi_build1.mp4", "num": "1.9%", "sub": "TOTAL ROYALTY · 0.5% BROTHERS"}),
    (41,  "S_CARD",   {"clip": "clip_01_chicago_aerial1.mp4", "photo": "M025", "tag": "KROC KEPT ONLY 1.4% OF SALES"}),
    (42,  "S_FULL",   {"clip": "clip_17_chi_build2.mp4", "tag": "BIGGER EMPIRE · LESS CASH"}),
    (43,  "B_DOC",    {"title": "THE 1955 CASH TRAP", "lines": ["FASTEST-GROWING CHAIN", "COULD NOT PAY HIMSELF"], "stamp": "STARVED OF CASH"}),
    (44,  "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "FIX HAD NOTHING TO DO WITH FOOD"}),

    # Scene 4: Harry Sonneborn, 1956 (2:59 - 4:18)
    (45,  "B_YEAR",   {"year": "1956", "sub": "HARRY SONNEBORN · FINANCIAL EXEC"}),
    (46,  "B_DOC",    {"title": "SONNEBORN'S DIAGNOSIS", "lines": ["SLIVER OF BURGER SALES", "ALWAYS STARVED OF CASH"], "circle": 1}),
    (47,  "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "NO MATTER HOW MANY OPENED"}),
    (48,  "S_CARD",   {"clip": "clip_11_la_freeway3.mp4", "photo": "M048", "tag": "A DIFFERENT IDEA · 1956"}),
    (49,  "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "MORE THAN JUST THE NAME"}),
    (50,  "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "CONTROL THE GROUND UNDERNEATH"}),
    (51,  "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "BUY OR LEASE PROMISING LAND"}),
    (52,  "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "BUILD · SUBLEASE WITH A MARKUP"}),
    (53,  "S_STAT",   {"clip": "clip_15_mall_drive2.mp4", "num": "RENT + %", "sub": "MONTHLY LEASE + SALES ROYALTY"}),
    (54,  "S_CARD",   {"clip": "clip_17_chi_build2.mp4", "photo": "M058", "tag": "SEPARATE REAL ESTATE ARM · 1956"}),
    (55,  "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "NOT DEPENDENT ON BURGER SALES"}),
    (56,  "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "PAID WHEN YOU OPENED THE DOOR"}),
    (57,  "B_PHOTO",  {"photo": "M059", "tag": "HARRY SONNEBORN · THE LEGEND", "rot": -2.5}),
    (58,  "B_THESIS", {"old": "IN THE FOOD BUSINESS.", "new": "IN THE REAL ESTATE BUSINESS.", "photo": "M057"}),
    (59,  "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "LAND GAVE POWER OVER FRANCHISEES"}),
    (60,  "B_DOC",    {"title": "COMPANY HISTORY NOTE", "lines": ["NO VERBATIM TRANSCRIPT SURVIVES", "LOGIC RAN THE COMPANY FOR DECADES"], "underline": 1}),
    (61,  "S_FULL",   {"clip": "clip_01_chicago_aerial1.mp4", "tag": "EXACT MODEL FOR DECADES"}),
    (62,  "S_CARD",   {"clip": "clip_10_la_freeway2.mp4", "photo": "M062", "tag": "A DETAIL THAT SOUNDS TRIVIAL"}),
    (63,  "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "LONG-TERM FRANCHISEE LEASES"}),
    (64,  "S_FULL",   {"clip": "clip_15_mall_drive2.mp4", "tag": "THEY DON'T JUST RUN A STORE"}),
    (65,  "B_DOC",    {"title": "THE LEASE REALITY", "lines": ["LONG-TERM LEASE TIED TO SITE", "THEY PAY MCDONALD'S TO LET THEM"], "circle": 1}),

    # Scene 5: Rent vs Royalty (4:18 - 5:15)
    (66,  "S_FULL",   {"clip": "clip_18_cows_farm1.mp4", "tag": "THINK ABOUT THE ECONOMICS"}),
    (67,  "S_CARD",   {"clip": "clip_19_cows_farm2.mp4", "photo": "M130", "tag": "THIN RESTAURANT MARGINS"}),
    (68,  "B_DOC",    {"title": "OPERATING RISKS", "lines": ["BEEF PRICES SPIKE", "LABOR COSTS RISE", "WEATHER RUINS YOUR WEEK"], "underline": 0}),
    (69,  "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "RENT DOESN'T WORK LIKE THAT"}),
    (70,  "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "SALES UP? RENT & ROYALTY GO UP"}),
    (71,  "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "SALES DOWN? LEASE STILL DUE"}),
    (72,  "B_DOC",    {"title": "RISK VS REWARD", "lines": ["RISK LANDS ON THE KITCHEN", "REWARD FLOWS TO THE LANDLORD"], "circle": 1}),
    (73,  "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "LAND RISES IN VALUE OVER TIME"}),
    (74,  "S_CARD",   {"clip": "clip_09_la_freeway1.mp4", "photo": "M069", "tag": "COMMERCIAL PROPERTY PORTFOLIO"}),
    (75,  "S_FULL",   {"clip": "clip_10_la_freeway2.mp4", "tag": "HIGHWAYS & BUSY CITY CENTERS"}),
    (76,  "S_STAT",   {"clip": "clip_11_la_freeway3.mp4", "num": "45% / 70%", "sub": "WORLDWIDE LAND & BUILDINGS OWNED"}),
    (77,  "S_STAT",   {"clip": "clip_16_chi_build1.mp4", "num": "56% / 80%", "sub": "CONSOLIDATED MARKETS OWNED"}),
    (78,  "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "EXPOSED TO ONE TYPE OF TENANT"}),
    (79,  "S_CARD",   {"clip": "clip_15_mall_drive2.mp4", "photo": "M008", "tag": "PAYS ON TIME · BUILT FOR ONE PURPOSE"}),

    # Scene 6: The Margins: 84% vs 15% (5:15 - 6:25)
    (80,  "S_STAT",   {"clip": "clip_05_chicago_lights.mp4", "num": "$130B", "sub": "SYSTEMWIDE RESTAURANT SALES"}),
    (81,  "S_STAT",   {"clip": "clip_06_mcd_food.mp4", "num": "$25.9B", "sub": "MCDONALD'S CORPORATE REVENUE"}),
    (82,  "B_DOC",    {"title": "2024 ACCOUNTING · FORM 10-K", "lines": ["CORPORATE BOOKS RENT & ROYALTY", "BURGER CASH STAYS WITH OPERATOR"], "underline": 0}),
    (83,  "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "BURGER CASH STAYS WITH OPERATOR"}),
    (84,  "S_FULL",   {"clip": "clip_01_chicago_aerial1.mp4", "tag": "WHAT THAT DOES TO MARGINS"}),
    (85,  "S_STAT",   {"clip": "clip_02_chicago_aerial2.mp4", "num": "84%", "sub": "FRANCHISED MARGIN · 2024"}),
    (86,  "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "LOW COST OF COLLECTING RENT"}),
    (87,  "S_STAT",   {"clip": "clip_14_mall_drive1.mp4", "num": "15%", "sub": "COMPANY-OPERATED MARGIN · 2024"}),
    (88,  "S_CARD",   {"clip": "clip_15_mall_drive2.mp4", "photo": "M064", "tag": "NOT THE SAME FINANCIAL UNIVERSE"}),
    (89,  "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "PER DOLLAR OF RENT & ROYALTY"}),
    (90,  "S_STAT",   {"clip": "clip_17_chi_build2.mp4", "num": "84¢ vs 15¢", "sub": "FRANCHISED VS COMPANY-OWNED"}),
    (91,  "B_DOC",    {"title": "CLARIFYING THE MATH", "lines": ["84% IS ON RENT & ROYALTY COLLECTED", "NOT ON EVERY CUSTOMER DOLLAR"], "circle": 0}),
    (92,  "S_STAT",   {"clip": "clip_24_mall_int1.mp4", "num": "13–14¢", "sub": "COLLECTED PER CUSTOMER DOLLAR"}),
    (93,  "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "WHY KEEP COMPANY STORES AT ALL?"}),
    (94,  "B_PHOTO",  {"photo": "M097", "tag": "FIRST, A DARKER CHAPTER", "rot": -2.8}),

    # Scene 7: The Buyout, 1961 (6:25 - 7:21) — includes TubeRise Vintage 2D Insert!
    (95,  "B_YEAR",   {"year": "1961", "sub": "KROC BUYS OUT THE BROTHERS"}),
    (96,  "S_STAT",   {"clip": "clip_05_chicago_lights.mp4", "num": "$2.7M", "sub": "1961 BUYOUT PRICE"}),
    (97,  "B_PHOTO",  {"photo": "M029", "tag": "NOTHING COMPARED TO WHAT CAME NEXT", "rot": 2.3}),
    (98,  "B_DOC",    {"title": "THE HANDSHAKE DISPUTE · 1961", "lines": ["FAMILY CLAIMS 0.5% FOR LIFE", "NO WRITTEN RECORD SURVIVES"], "underline": 0}),
    (99,  "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "NEVER HONORED, SAYS THE FAMILY"}),
    (100, "B_DOC",    {"title": "WRITTEN BUYOUT CONTRACT · 1961", "lines": ["0.5% ROYALTY ENDED BY DEAL", "BROTHERS SET THE $2.7M PRICE"], "stamp": "NO ROYALTIES"}),
    (101, "B_PHOTO",  {"photo": "M031", "tag": "CONTRACT SIGNED · 1961", "rot": -2.0}),
    (102, "B_MAP",    {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "SAN BERNARDINO · 1961"}),
    # Beats 103..106: TubeRise 2D Silent-Film Vintage Insert (12fps boiling ink + intertitle + iris!)
    (103, "VINTAGE",  {"phase": "map",       "label": "SAN BERNARDINO · 1961"}),
    (104, "VINTAGE",  {"phase": "street",    "label": "RENAMED \"THE BIG M\""}),
    (105, "VINTAGE",  {"phase": "intertitle","label": "ORIGINAL STORE CLOSED"}),
    (106, "VINTAGE",  {"phase": "outro",     "label": "THE LANDLORD WON THE NAME"}),

    # Scene 8: The System — Suppliers, Flywheel, Laboratory (7:21 - 9:41)
    (107, "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "FOLLOW THE MONEY · ONE STORE"}),
    (108, "S_CARD",   {"clip": "clip_15_mall_drive2.mp4", "photo": "M114", "tag": "VERY LARGE SUM TO START"}),
    (109, "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "UPFRONT FEE & PERSONAL CASH"}),
    (110, "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "OWNER-OPERATOR EVERY SINGLE DAY"}),
    (111, "S_FULL",   {"clip": "clip_01_chicago_aerial1.mp4", "tag": "EVERY MONTH YOU PAY MCDONALD'S"}),
    (112, "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "1. PERCENTAGE RENT + MINIMUM"}),
    (113, "S_STAT",   {"clip": "clip_03_chicago_drone1.mp4", "num": "4% / 5%", "sub": "ROYALTY · EXISTING VS NEW SINCE JAN 2024"}),
    (114, "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "3. GIANT ADVERTISING FUND"}),
    (115, "B_DOC",    {"title": "STRAIGHT BACK TO CORPORATE", "lines": ["RENT + ROYALTY + AD FUND", "PAID BEFORE FOOD, STAFF, OR POWER"], "circle": 1}),
    (116, "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "FRANCHISEE PROFIT IS WHAT'S LEFT"}),
    (117, "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "BUILT ON LANDLORD TERMS"}),
    (118, "S_FULL",   {"clip": "clip_10_la_freeway2.mp4", "tag": "WHERE THE MODEL GETS CLEVERER"}),
    (119, "S_FULL",   {"clip": "clip_18_cows_farm1.mp4", "tag": "CONTROLLING WHAT FLOWS INSIDE"}),
    (120, "S_FULL",   {"clip": "clip_19_cows_farm2.mp4", "tag": "NETWORK OF APPROVED SUPPLIERS"}),
    (121, "S_CARD",   {"clip": "clip_11_la_freeway3.mp4", "photo": "M092", "tag": "DECADES-LONG SUPPLIER TIES"}),
    (122, "S_FULL",   {"clip": "clip_17_chi_build2.mp4", "tag": "ENORMOUS BUYING POWER"}),
    (123, "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "IRON-CLAD CONSISTENCY"}),
    (124, "B_MAP",    {"from": "Columbus", "to": "San Bernardino", "labels": ["OHIO", "CALIFORNIA"], "title": "OHIO TO OSAKA · CONSISTENCY"}),
    (125, "S_FULL",   {"clip": "clip_08_osaka_street.mp4", "tag": "OSAKA, JAPAN · IDENTICAL BIG MAC"}),
    (126, "S_CARD",   {"clip": "clip_10_la_freeway2.mp4", "photo": "M110", "tag": "THE SUPPLIER FLYWHEEL"}),
    (127, "B_DOC",    {"title": "THE FLYWHEEL EFFECT", "lines": ["MORE STORES → MORE DEMAND", "LOWER COSTS → MORE FRANCHISEES"], "underline": 1}),
    (128, "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "REAL ESTATE FIRM WITH A BURGER?"}),
    (129, "S_FULL",   {"clip": "clip_15_mall_drive2.mp4", "tag": "WHY MCDONALD'S HAS LASTED"}),
    (130, "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "A SYSTEM ANYONE CAN RUN"}),
    (131, "S_FULL",   {"clip": "clip_01_chicago_aerial1.mp4", "tag": "WHY KEEP LOWER-MARGIN STORES?"}),
    (132, "S_CARD",   {"clip": "clip_16_chi_build1.mp4", "photo": "M104", "tag": "COMPANY STORES AS A LABORATORY"}),
    (133, "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "TESTING NEW MENUS & EQUIPMENT"}),
    (134, "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "NEW ORDERING TECH & RUSH FLOW"}),
    (135, "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "ROLL OUT WINNERS · CONTAIN FLOPS"}),
    (136, "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "NOT JUST A LANDLORD"}),
    (137, "B_DOC",    {"title": "THE BUNDLED MACHINE", "lines": ["LANDLORD · BRAND · SCHOOL", "PURCHASING GIANT · AD MACHINE"], "circle": 0}),
    (138, "B_PHOTO",  {"photo": "M041", "tag": "HAMBURGER UNIVERSITY · CHICAGO", "rot": 2.4}),
    (139, "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "REAL ESTATE IS THE FOUNDATION"}),
    (140, "S_FULL",   {"clip": "clip_11_la_freeway3.mp4", "tag": "THE BURGER ISN'T THE PRODUCT"}),
    (141, "S_CARD",   {"clip": "clip_17_chi_build2.mp4", "photo": "M140", "tag": "WORTH RENTING"}),

    # Scene 9: The Cost ($5 Meal Deal, 2024) & The Close (9:41 - 12:49.8)
    (142, "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "THE COST FALLS ON FRANCHISEES"}),
    (143, "B_DOC",    {"title": "SALES VS PROFIT", "lines": ["CORPORATE EARNS ON GROSS SALES", "OPERATOR EARNS ON PROFIT"], "underline": 0}),
    (144, "S_FULL",   {"clip": "clip_15_mall_drive2.mp4", "tag": "CHEAP DEALS STILL PAY CORPORATE"}),
    (145, "B_YEAR",   {"year": "2024", "sub": "JUNE 25, 2024 · $5 MEAL DEAL"}),
    (146, "S_STAT",   {"clip": "clip_24_mall_int1.mp4", "num": "$5 DEAL", "sub": "LAUNCHED JUNE 25, 2024"}),
    (147, "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "TRAFFIC RETURNED THROUGH DOORS"}),
    (148, "S_FULL",   {"clip": "clip_10_la_freeway2.mp4", "tag": "ARGUMENT OVER DISCOUNT COSTS"}),
    (149, "S_STAT",   {"clip": "clip_01_chicago_aerial1.mp4", "num": "30% / $4.6M", "sub": "DISCOUNT DISPUTE · COCA-COLA SUBSIDY"}),
    (150, "B_PHOTO",  {"photo": "M080", "tag": "COCA-COLA SUBSIDIZED PROMOTION", "rot": -2.2}),
    (151, "B_DOC",    {"title": "THE CORE TRADE-OFF", "lines": ["SOMEONE ELSE BEARS THE RISK", "NOT ALWAYS LIKE PARTNERS"], "circle": 0}),
    (152, "S_FULL",   {"clip": "clip_18_cows_farm1.mp4", "tag": "WHO BEARS OPERATING RISK?"}),
    (153, "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "WHAT SONNEBORN'S IDEA BUILT"}),
    (154, "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "UNUSUALLY STEADY INCOME"}),
    (155, "S_FULL",   {"clip": "clip_19_cows_farm2.mp4", "tag": "SALADS, BURGERS, OR BEEF SPIKES"}),
    (156, "S_FULL",   {"clip": "clip_11_la_freeway3.mp4", "tag": "TRADING DOWN IN RECESSIONS"}),
    (157, "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "CAPITAL-LIGHT EXPANSION"}),
    (158, "S_FULL",   {"clip": "clip_17_chi_build2.mp4", "tag": "APPROVE THE SITE AND COLLECT"}),
    (159, "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "SHIELDED FROM BAD MONTHS"}),
    (160, "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "OPERATOR'S PROBLEM FIRST"}),
    (161, "B_DOC",    {"title": "WALL STREET VIEW", "lines": ["LESS LIKE A FOOD COMPANY", "MORE LIKE PROPERTY & ROYALTY"], "underline": 1}),
    (162, "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "KROC DIDN'T INVENT THE BURGER"}),
    (163, "S_FULL",   {"clip": "clip_09_la_freeway1.mp4", "tag": "DIDN'T INVENT THE KITCHEN"}),
    (164, "S_FULL",   {"clip": "clip_10_la_freeway2.mp4", "tag": "DIDN'T EVEN INVENT THE NAME"}),
    (165, "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "WHERE POWER REALLY SITS"}),
    (166, "B_THESIS", {"old": "BUILT A RESTAURANT.", "new": "BUILT A LANDLORD.", "photo": "M033"}),
    (167, "S_FULL",   {"clip": "clip_01_chicago_aerial1.mp4", "tag": "THE ANSWER TO OUR QUESTION"}),
    (168, "S_FULL",   {"clip": "clip_02_chicago_aerial2.mp4", "tag": "WHAT BUSINESS IS MCDONALD'S IN?"}),
    (169, "S_FULL",   {"clip": "clip_15_mall_drive2.mp4", "tag": "OWNING THE GROUND BENEATH"}),
    (170, "S_FULL",   {"clip": "clip_08_osaka_street.mp4", "tag": "OWNING THE BRAND"}),
    (171, "S_FULL",   {"clip": "clip_11_la_freeway3.mp4", "tag": "PULLING INTO A DRIVE-THRU"}),
    (172, "S_FULL",   {"clip": "clip_24_mall_int1.mp4", "tag": "BUYING A BURGER"}),
    (173, "S_FULL",   {"clip": "clip_03_chicago_drone1.mp4", "tag": "FLOWING TO LAND & NAME"}),
    (174, "B_MAP",    {"from": "Chicago", "to": "New York", "labels": ["CHICAGO", "NEW YORK"], "title": "HOTELS · GAS STATIONS · COFFEE"}),
    (175, "B_DOC",    {"title": "LOOK UNDERNEATH", "lines": ["THE BUSINESS YOU SEE", "RARELY MAKES THE MONEY"], "circle": 1}),
    (176, "S_FULL",   {"clip": "clip_14_mall_drive1.mp4", "tag": "IN A MCDONALD'S PARKING LOT"}),
    (177, "S_FULL",   {"clip": "clip_04_chicago_drone2.mp4", "tag": "BUILDING · SIGN · GROUND"}),
    (178, "B_DOC",    {"title": "CHALLENGE FOR YOU", "lines": ["WHAT OTHER BUSINESS HAS", "A SECRET ENGINE UNDERNEATH?"], "underline": 1}),
    (179, "S_FULL",   {"clip": "clip_05_chicago_lights.mp4", "tag": "TELL ME IN THE COMMENTS"}),
    (180, "S_FULL",   {"clip": "clip_06_mcd_food.mp4", "tag": "COFFEE SHOP OR DATA COMPANY?"}),
    (181, "S_FULL",   {"clip": "clip_16_chi_build1.mp4", "tag": "THEATER OR POPCORN COMPANY?"}),
    (182, "S_FULL",   {"clip": "clip_17_chi_build2.mp4", "tag": "BEST ANSWERS PINNED"}),
    (183, "T14",      {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "end_line": "Subscribe for the next hidden business engine."}),
    (184, "T14",      {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "end_line": "THE BURGER IS JUST THE BAIT."}),
    (185, "T14",      {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "end_line": "THE BURGER IS JUST THE BAIT."}),
]


def validate_plan():
    assert len(PLAN) == len(SEGS), f"PLAN has {len(PLAN)} items, timing has {len(SEGS)}"
    stock_beats = sum(1 for _, tmpl, _ in PLAN if tmpl.startswith("S_"))
    print(f"Stock beats: {stock_beats}/{len(PLAN)} ({100*stock_beats/len(PLAN):.1f}%)")
    assert stock_beats > len(PLAN) / 2, "Must use stock footage MORE than images!"
    for idx, (bid, tmpl, args) in enumerate(PLAN):
        assert bid == idx + 1, f"Beat mismatch at {idx}: {bid}"
        if "clip" in args:
            assert (CLIPS_DIR / args["clip"]).exists(), f"Missing clip {args['clip']}"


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
        _TYPEFACES[name] = skia.Typeface.MakeFromFile(str(p)) if p.exists() else skia.Typeface.MakeDefault()
    return _TYPEFACES[name]


_IMG_CACHE: dict[str, skia.Image] = {}


def load_skia_img(pid: str) -> skia.Image:
    if pid not in _IMG_CACHE:
        p = PREP_DIR / f"{pid}.jpg"
        im = Image.open(p).convert("RGBA")
        arr = np.asarray(im, dtype=np.uint8)
        _IMG_CACHE[pid] = skia.Image.fromarray(arr, colorType=skia.ColorType.kRGBA_8888_ColorType)
    return _IMG_CACHE[pid]


def draw_text(canvas: skia.Canvas, text: str, x: float, y: float, size: float,
              font_name: str = "cond", rgb=INK_LIGHT, align: str = "center", alpha: int = 255):
    font = skia.Font(tf(font_name), size)
    paint = skia.Paint(Color=skia.Color(*rgb, alpha), AntiAlias=True)
    w = font.measureText(text)
    dx = x - w * 0.5 if align == "center" else (x - w if align == "right" else x)
    canvas.drawString(text, dx, y, font, paint)


def draw_teal_board(canvas: skia.Canvas):
    canvas.clear(skia.Color(*TEAL_BG, 255))
    grid_p = skia.Paint(Color=skia.Color(255, 255, 255, 14), StrokeWidth=2.0)
    for gx in range(0, W_OUT, 240):
        canvas.drawLine(gx, 0, gx, H_OUT, grid_p)
    for gy in range(0, H_OUT, 240):
        canvas.drawLine(0, gy, W_OUT, gy, grid_p)


def draw_cream_card(canvas: skia.Canvas, pid: str, cx: float, cy: float,
                    max_w: float, max_h: float, rot_deg: float = 0.0, scale: float = 1.0):
    img = load_skia_img(pid)
    iw, ih = img.width(), img.height()
    aspect = iw / max(1, ih)
    w = min(max_w, max_h * aspect) * scale
    h = w / aspect
    b = 26
    canvas.save()
    canvas.translate(cx, cy)
    canvas.rotate(rot_deg)
    sh = skia.Paint(Color=skia.Color(0, 0, 0, 130), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 28))
    canvas.drawRect(skia.Rect.MakeXYWH(-w*0.5 - b + 14, -h*0.5 - b + 20, w + 2*b, h + 2*b), sh)
    canvas.drawRect(skia.Rect.MakeXYWH(-w*0.5 - b, -h*0.5 - b, w + 2*b, h + 2*b), skia.Paint(Color=skia.Color(*CARD_CREAM, 255)))
    canvas.drawImageRect(img, skia.Rect.MakeXYWH(-w*0.5, -h*0.5, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
    # Red TubeRise pin at top-center
    canvas.drawCircle(0, -h*0.5 - b + 12, 14, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
    canvas.drawCircle(0, -h*0.5 - b + 12, 5, skia.Paint(Color=skia.Color(255, 245, 240, 255), AntiAlias=True))
    canvas.restore()


def draw_typewriter_tag(canvas: skia.Canvas, text: str, prog: float, dur: float):
    if not text:
        return
    # Black-tape mono label types on at ~22 chars/s with red leader line + pin
    n_chars = min(len(text), max(1, int(prog * dur * 24)))
    shown = text[:n_chars] + ("_" if n_chars < len(text) else "")
    font = skia.Font(tf("cond"), 52)
    tw = font.measureText(text)
    bx, by = 220, 120
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, tw + 72, 84), skia.Paint(Color=skia.Color(14, 16, 16, 225)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, 10, 84), skia.Paint(Color=skia.Color(*ACCENT_RED, 255)))
    draw_text(canvas, shown, bx + 32, by + 60, 52, font_name="cond", rgb=INK_LIGHT, align="left")
    # Red pin + short leader line
    canvas.drawCircle(bx - 28, by + 42, 12, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
    canvas.drawLine(bx - 28, by + 42, bx, by + 42, skia.Paint(Color=skia.Color(*ACCENT_RED, 240), StrokeWidth=5))


def draw_credit(canvas: skia.Canvas, text: str):
    font = skia.Font(tf("sans"), 32)
    tw = font.measureText(text)
    rx, ry = W_OUT - 220, H_OUT - 125
    canvas.drawRoundRect(
        skia.Rect.MakeXYWH(rx - tw - 28, ry - 36, tw + 44, 52), 8, 8,
        skia.Paint(Color=skia.Color(14, 16, 16, 195), AntiAlias=True),
    )
    draw_text(canvas, text, rx - 6, ry, 32, font_name="sans", rgb=INK_MUTED, align="right")


def draw_wobble_circle(canvas: skia.Canvas, cx: float, cy: float, rx: float, ry: float, frac: float):
    n = max(4, int(80 * frac))
    path = skia.Path()
    for i in range(n + 1):
        th = -2.2 + 2 * math.pi * 1.06 * (i / 80.0)
        jit = 1.0 + 0.035 * math.sin(i * 0.75)
        px, py = cx + rx * jit * math.cos(th), cy + ry * jit * math.sin(th)
        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)
    p = skia.Paint(Color=skia.Color(*ACCENT_RED, 240), Style=skia.Paint.kStroke_Style, StrokeWidth=8.0, AntiAlias=True)
    canvas.drawPath(path, p)


def draw_map_canvas(canvas: skia.Canvas, args: dict, prog: float):
    draw_teal_board(canvas)
    cx_w, cy_w = W_OUT * 0.5, H_OUT * 0.5
    K = 4600.0
    ox, oy = cx_w - 300.0, cy_w + 140.0

    def proj(pt):
        return (ox + pt[0] * K, oy + pt[1] * K)

    land_p = skia.Paint(Color=skia.Color(*MAP_LAND, 220), AntiAlias=True)
    dark_p = skia.Paint(Color=skia.Color(*MAP_DARK, 220), AntiAlias=True)
    border_p = skia.Paint(Color=skia.Color(40, 56, 56, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=2.5, AntiAlias=True)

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
    p_from = proj(places[args["from"]])
    p_to = proj(places[args["to"]])
    rp = max(0.0, min(1.0, (prog - 0.05) / 0.55))
    path = skia.Path()
    path.moveTo(*p_from)
    mx = (p_from[0] + p_to[0]) * 0.5
    my = (p_from[1] + p_to[1]) * 0.5 - 160
    for step in range(1, 31):
        t = (step / 30.0) * rp
        qx = (1 - t) ** 2 * p_from[0] + 2 * (1 - t) * t * mx + t ** 2 * p_to[0]
        qy = (1 - t) ** 2 * p_from[1] + 2 * (1 - t) * t * my + t ** 2 * p_to[1]
        path.lineTo(qx, qy)
    rpaint = skia.Paint(Color=skia.Color(*ACCENT_RED, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=10.0,
                        PathEffect=skia.DashPathEffect.Make([28.0, 18.0], 0.0), AntiAlias=True)
    canvas.drawPath(path, rpaint)
    for lbl in args["labels"]:
        key = lbl.title()
        if key in places:
            px, py = proj(places[key])
            canvas.drawCircle(px, py, 20, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
            canvas.drawCircle(px, py, 8, skia.Paint(Color=skia.Color(255, 250, 240, 255), AntiAlias=True))
            draw_text(canvas, lbl, px + 32, py + 14, 48, font_name="cond", rgb=INK_LIGHT, align="left")

    draw_typewriter_tag(canvas, args.get("title", ""), prog, 4.5)
    draw_credit(canvas, "Source: U.S. Geological Survey / Natural Earth")


def draw_vintage_insert(canvas: skia.Canvas, args: dict, prog: float, t: float):
    """TubeRise 2D silent-film insert (12fps boiling ink on sepia paper + intertitle + iris)."""
    q = int(t * 12)
    rng = np.random.default_rng(q * 97 + 13)
    phase = args["phase"]

    if phase == "intertitle":
        canvas.clear(skia.Color(14, 12, 10, 255))
        b1 = skia.Paint(Color=skia.Color(*SEPIA_PAPER, 230), Style=skia.Paint.kStroke_Style, StrokeWidth=6)
        b2 = skia.Paint(Color=skia.Color(*SEPIA_PAPER, 180), Style=skia.Paint.kStroke_Style, StrokeWidth=3)
        canvas.drawRect(skia.Rect.MakeXYWH(260, 220, W_OUT - 520, H_OUT - 440), b1)
        canvas.drawRect(skia.Rect.MakeXYWH(290, 250, W_OUT - 580, H_OUT - 500), b2)
        for cx, cy in [(275, 235), (W_OUT - 275, 235), (275, H_OUT - 235), (W_OUT - 275, H_OUT - 235)]:
            canvas.drawCircle(cx, cy, 14, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
        draw_text(canvas, "SAN BERNARDINO · 1961", W_OUT * 0.5, H_OUT * 0.42, 110, font_name="serif", rgb=SEPIA_PAPER, align="center")
        draw_text(canvas, "THE ORIGINAL STORE LOST ITS NAME", W_OUT * 0.5, H_OUT * 0.56, 62, font_name="cond", rgb=SEPIA_MID, align="center")
    else:
        canvas.clear(skia.Color(*SEPIA_PAPER, 255))
        grid_p = skia.Paint(Color=skia.Color(195, 175, 140, 140), StrokeWidth=2)
        for gy in range(0, H_OUT, 120):
            canvas.drawLine(0, gy, W_OUT, gy, grid_p)
        ink_p = skia.Paint(Color=skia.Color(*SEPIA_INK, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=10, AntiAlias=True)
        # Boiling street & drive-in silhouettes
        j1 = float(rng.uniform(-4, 4))
        canvas.drawLine(0, 1520 + j1, W_OUT, 1520 - j1, ink_p)
        if phase == "map":
            # Schematic San Bernardino boulevard + dashed red Kroc store down the street
            canvas.drawRect(skia.Rect.MakeXYWH(680 + j1, 820, 620, 420), ink_p)
            draw_text(canvas, "THE BIG M", 990, 1050, 72, font_name="cond", rgb=SEPIA_INK, align="center")
            u = min(1.0, prog / 0.7)
            canvas.drawLine(1320, 1030, 1320 + 1100 * u, 1030,
                            skia.Paint(Color=skia.Color(*ACCENT_RED, 240), StrokeWidth=14,
                                       PathEffect=skia.DashPathEffect.Make([32.0, 20.0], 0.0)))
            if u > 0.7:
                canvas.drawRect(skia.Rect.MakeXYWH(2460, 820, 680, 420),
                                skia.Paint(Color=skia.Color(*ACCENT_RED, 240), Style=skia.Paint.kStroke_Style, StrokeWidth=12))
                draw_text(canvas, "KROC'S MCDONALD'S", 2800, 1050, 64, font_name="cond", rgb=ACCENT_RED, align="center")
        else:
            # Side-view drive-in silhouette with golden-arch parabolic curves
            arch = skia.Path()
            arch.moveTo(1400, 1520); arch.quadTo(1650 + j1, 680, 1900, 1520)
            arch.moveTo(1940, 1520); arch.quadTo(2190 - j1, 680, 2440, 1520)
            canvas.drawPath(arch, skia.Paint(Color=skia.Color(*ACCENT_RED, 240), Style=skia.Paint.kStroke_Style, StrokeWidth=18, AntiAlias=True))
            draw_text(canvas, args["label"], W_OUT * 0.5, 420, 96, font_name="serif", rgb=SEPIA_INK, align="center")

    # Iris wipe at entry/exit of vintage insert
    if phase == "map" and prog < 0.25:
        r = (prog / 0.25) * 2400
        p = skia.Path()
        p.addRect(skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT))
        p.addCircle(W_OUT * 0.5, H_OUT * 0.5, max(10.0, r))
        p.setFillType(skia.PathFillType.kEvenOdd)
        canvas.drawPath(p, skia.Paint(Color=skia.Color(14, 12, 10, 255)))


def draw_stock_overlay(canvas: skia.Canvas, tmpl: str, args: dict, prog: float, dur: float):
    if tmpl == "S_FULL":
        draw_typewriter_tag(canvas, args.get("tag", ""), prog, dur)
    elif tmpl == "S_STAT":
        # Dark right-side gradient scrim + bold TubeRise stat
        scrim = skia.Paint(Color=skia.Color(16, 28, 30, 205))
        canvas.drawRect(skia.Rect.MakeXYWH(W_OUT * 0.54, 0, W_OUT * 0.46, H_OUT), scrim)
        canvas.drawRect(skia.Rect.MakeXYWH(W_OUT * 0.54, 0, 12, H_OUT), skia.Paint(Color=skia.Color(*ACCENT_RED, 240)))
        num_s = args["num"]
        nsize = 240 if len(num_s) <= 6 else (175 if len(num_s) <= 10 else 140)
        draw_text(canvas, num_s, W_OUT * 0.77, H_OUT * 0.48, nsize, font_name="cond", rgb=INK_LIGHT, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.77, H_OUT * 0.58, 54, font_name="cond", rgb=INK_MUTED, align="center")
    elif tmpl == "S_CARD":
        draw_cream_card(canvas, args["photo"], W_OUT * 0.74, H_OUT * 0.52, 1280, 1280, rot_deg=3.2, scale=1.0 + 0.025 * prog)
        draw_typewriter_tag(canvas, args.get("tag", ""), prog, dur)
    draw_credit(canvas, CLIP_CREDITS.get(args["clip"], "Source: Wikimedia Commons"))


def render_board_frame(t: float) -> np.ndarray:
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
    slow_scale = 1.0 + 0.032 * prog

    surface = skia.Surface(W_OUT, H_OUT)
    canvas = surface.getCanvas()

    if tmpl.startswith("S_"):
        s_off = max(0.0, t - seg["start"]) % 6.5
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{s_off:.2f}", "-i", str(CLIPS_DIR / args["clip"]),
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True,
        ).stdout
        rgb = np.frombuffer(raw, dtype=np.uint8).reshape((H_OUT, W_OUT, 3))
        rgba = np.dstack([rgb, np.full((H_OUT, W_OUT), 255, dtype=np.uint8)])
        canvas.drawImage(skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType), 0, 0)
        draw_stock_overlay(canvas, tmpl, args, prog, dur)

    elif tmpl == "VINTAGE":
        draw_vintage_insert(canvas, args, prog, t)

    elif tmpl == "B_MAP":
        draw_map_canvas(canvas, args, prog)

    elif tmpl == "B_YEAR":
        draw_teal_board(canvas)
        canvas.drawLine(720, H_OUT * 0.40, W_OUT - 720, H_OUT * 0.40, skia.Paint(Color=skia.Color(*CARD_CREAM, 180), StrokeWidth=5))
        canvas.drawLine(720, H_OUT * 0.62, W_OUT - 720, H_OUT * 0.62, skia.Paint(Color=skia.Color(*CARD_CREAM, 180), StrokeWidth=5))
        draw_text(canvas, args["year"], W_OUT * 0.5, H_OUT * 0.56, 300, font_name="serif", rgb=INK_LIGHT, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.5, H_OUT * 0.69, 54, font_name="cond", rgb=ACCENT_RED, align="center")

    elif tmpl == "B_THESIS":
        draw_teal_board(canvas)
        draw_cream_card(canvas, args["photo"], W_OUT * 0.28, H_OUT * 0.50, 1400, 1520, rot_deg=-3.0, scale=slow_scale)
        draw_text(canvas, args["old"], W_OUT * 0.69, H_OUT * 0.42, 72, font_name="cond", rgb=INK_MUTED, align="center")
        strike_u = min(1.0, prog / 0.35)
        canvas.drawLine(W_OUT * 0.52, H_OUT * 0.40, W_OUT * 0.52 + (W_OUT * 0.34) * strike_u, H_OUT * 0.40,
                        skia.Paint(Color=skia.Color(*ACCENT_RED, 255), StrokeWidth=12))
        if prog > 0.25:
            draw_text(canvas, args["new"], W_OUT * 0.69, H_OUT * 0.58, 92, font_name="serif", rgb=INK_LIGHT, align="center")
        draw_credit(canvas, short_credit(args["photo"]))

    elif tmpl == "B_DOC":
        draw_teal_board(canvas)
        dw, dh = 2480, 1460
        dx0, dy0 = (W_OUT - dw) * 0.5, (H_OUT - dh) * 0.5
        canvas.drawRect(skia.Rect.MakeXYWH(dx0 + 16, dy0 + 22, dw, dh), skia.Paint(Color=skia.Color(0, 0, 0, 120)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, dw, dh), skia.Paint(Color=skia.Color(*RULED_PAPER, 255)))
        for ry in range(int(dy0 + 120), int(dy0 + dh - 80), 92):
            canvas.drawLine(dx0 + 80, ry, dx0 + dw - 80, ry, skia.Paint(Color=skia.Color(195, 184, 162, 255), StrokeWidth=2))
        draw_text(canvas, args["title"], W_OUT * 0.5, dy0 + 180, 74, font_name="serif", rgb=INK_DARK, align="center")
        y_txt = dy0 + 420
        for i, ln in enumerate(args["lines"]):
            draw_text(canvas, ln, W_OUT * 0.5, y_txt, 66, font_name="cond", rgb=INK_DARK, align="center")
            if args.get("underline") == i and prog > 0.2:
                u = min(1.0, (prog - 0.2) / 0.35)
                lw = skia.Font(tf("cond"), 66).measureText(ln)
                canvas.drawLine(W_OUT * 0.5 - lw * 0.5, y_txt + 16, W_OUT * 0.5 - lw * 0.5 + lw * u, y_txt + 16,
                                skia.Paint(Color=skia.Color(*ACCENT_RED, 240), StrokeWidth=8))
            if args.get("circle") == i and prog > 0.25:
                lw = skia.Font(tf("cond"), 66).measureText(ln)
                draw_wobble_circle(canvas, W_OUT * 0.5, y_txt - 22, lw * 0.56, 56, min(1.0, (prog - 0.25) / 0.4))
            y_txt += 160
        if "stamp" in args and prog > 0.35:
            canvas.save()
            canvas.translate(W_OUT * 0.68, dy0 + dh - 260)
            canvas.rotate(-12)
            st_txt = args["stamp"]
            sw = skia.Font(tf("serif"), 104).measureText(st_txt) + 80
            canvas.drawRect(skia.Rect.MakeXYWH(-sw*0.5, -80, sw, 150),
                            skia.Paint(Color=skia.Color(*ACCENT_RED, 235), Style=skia.Paint.kStroke_Style, StrokeWidth=12))
            draw_text(canvas, st_txt, 0, 30, 104, font_name="serif", rgb=ACCENT_RED, align="center")
            canvas.restore()
        draw_credit(canvas, "Source: McDonald's 2024 Form 10-K / Historical Record")

    elif tmpl == "T14":
        draw_teal_board(canvas)
        draw_cream_card(canvas, args["photo"], W_OUT * 0.28, H_OUT * 0.50, 1520, 1460, rot_deg=-2.2, scale=1.015)
        draw_text(canvas, "THANKS FOR WATCHING", W_OUT * 0.72, H_OUT * 0.36, 68, font_name="cond", rgb=INK_MUTED, align="center")
        draw_text(canvas, args["end_line"], W_OUT * 0.72, H_OUT * 0.48, 82, font_name="serif", rgb=ACCENT_RED, align="center")
        bx, by, bw, bh = W_OUT * 0.72 - 280, H_OUT * 0.60, 560, 118
        canvas.drawRoundRect(skia.Rect.MakeXYWH(bx, by, bw, bh), 16, 16, skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True))
        draw_text(canvas, "SUBSCRIBE", W_OUT * 0.72, by + 80, 64, font_name="cond", rgb=(255, 252, 246), align="center")
        draw_credit(canvas, short_credit(args["photo"]))

    else:
        # B_PHOTO: Evidence-board rotated cream-bordered archival print
        draw_teal_board(canvas)
        draw_cream_card(canvas, args["photo"], W_OUT * 0.50, H_OUT * 0.52, 3100, 1580, rot_deg=args.get("rot", 0.0), scale=slow_scale)
        draw_typewriter_tag(canvas, args.get("tag", ""), prog, dur)
        draw_credit(canvas, short_credit(args["photo"]))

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
        print(f"PLAN OK: {len(PLAN)} beats, duration={DURATION}s.")
        return

    if args.probe:
        pdir = PROJ / "out" / "probe"
        pdir.mkdir(parents=True, exist_ok=True)
        for ts_s in args.probe.split(","):
            ts = float(ts_s)
            rgb = render_board_frame(ts)
            out_p = pdir / f"tr_{int(ts):04d}.00.png"
            Image.fromarray(rgb).resize((1280, 720), Image.LANCZOS).save(out_p)
            print("Probed:", out_p)
        return

    out_p = pathlib.Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    f0 = max(0, int(round(args.t0 * FPS)))
    f1 = min(int(round(DURATION * FPS)), int(round(args.t1 * FPS)))

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_OUT}x{H_OUT}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium", "-pix_fmt", "yuv420p",
        str(out_p),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # Stream 1 open clip decoder at a time (<50 MB RAM!)
    cur_clip_bid = None
    cur_clip_proc = None
    frame_bytes = W_OUT * H_OUT * 3

    try:
        for fi in range(f0, f1):
            t = fi / FPS
            active_bid = len(PLAN)
            for idx, (bid, _, _) in enumerate(PLAN):
                seg = SEGS[bid]
                if seg["start"] <= t < seg["end"]:
                    active_bid = bid
                    break
            bid, tmpl, bargs = PLAN[active_bid - 1]
            seg = SEGS[bid]
            dur = max(0.1, seg["end"] - seg["start"])
            prog = max(0.0, min(1.0, (t - seg["start"]) / dur))

            if tmpl.startswith("S_"):
                if cur_clip_bid != bid:
                    if cur_clip_proc is not None:
                        cur_clip_proc.stdout.close()
                        cur_clip_proc.wait()
                    s_off = max(0.0, t - seg["start"]) % 6.5
                    cur_clip_proc = subprocess.Popen(
                        ["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{s_off:.3f}", "-i", str(CLIPS_DIR / bargs["clip"]),
                         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                        stdout=subprocess.PIPE,
                    )
                    cur_clip_bid = bid
                raw = cur_clip_proc.stdout.read(frame_bytes)
                if len(raw) == frame_bytes:
                    rgb = np.frombuffer(raw, dtype=np.uint8).reshape((H_OUT, W_OUT, 3))
                    surf = skia.Surface(W_OUT, H_OUT)
                    c = surf.getCanvas()
                    rgba = np.dstack([rgb, np.full((H_OUT, W_OUT), 255, dtype=np.uint8)])
                    c.drawImage(skia.Image.fromarray(rgba, colorType=skia.ColorType.kRGBA_8888_ColorType), 0, 0)
                    draw_stock_overlay(c, tmpl, bargs, prog, dur)
                    arr = np.frombuffer(surf.makeImageSnapshot().tobytes(), dtype=np.uint8).reshape((H_OUT, W_OUT, 4))[:, :, [2, 1, 0]].copy()
                    proc.stdin.write(arr.tobytes())
                    continue
            else:
                if cur_clip_proc is not None:
                    cur_clip_proc.stdout.close()
                    cur_clip_proc.wait()
                    cur_clip_proc = None
                    cur_clip_bid = None

            rgb = render_board_frame(t)
            proc.stdin.write(rgb.tobytes())
    finally:
        if cur_clip_proc is not None:
            cur_clip_proc.stdout.close()
            cur_clip_proc.wait()

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with code {rc}")
    print(f"Rendered {out_p} ({f1 - f0} frames)")


if __name__ == "__main__":
    main()
