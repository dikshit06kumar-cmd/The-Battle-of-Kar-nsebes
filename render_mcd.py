"""
How McDonald's Really Makes Money — 4K (3840x2160) 30fps Documentary Renderer
- Full-screen 3840x2160 with deep photo-matched tonal ambient canvas (NO cream/beige side bars, NO black bars, NO crop/stretch)
- 185 timecode-synced beats matched line-by-line to audio/timing.json (769.800s)
- 8 clean CC / public-domain 4K moving video clips (T4) mixed with stills, animated maps, financial/document cards, and quotes
- Zero repeated photos across beats 1..182; never same template back-to-back
- All photos, text, and Source credits >= 5% inside 3840x2160 edges
- Proper Subscribe CTA end card (T14) ending cleanly at 769.800s, zero black frames, no captions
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

BG_DARK      = (22, 20, 18)      # #161412 deep charcoal
CARD_PAPER   = (248, 244, 235)   # #F8F4EB crisp archival card for T3 documents
INK_DARK     = (28, 24, 20)
INK_LIGHT    = (244, 239, 230)
INK_MUTED    = (216, 208, 194)
ACCENT_RED   = (196, 36, 28)
HILITE_GOLD  = (242, 196, 68)
MAP_LAND     = (224, 210, 182)
MAP_WATER    = (186, 206, 212)
MAP_DARK     = (205, 196, 178)

BANNED_PHOTOS = {"M028", "M101", "M116", "M135", "M136"}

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


def short_credit(pid: str) -> str:
    raw = (PHOTOS_META.get(pid, {}).get("credit") or "Wikimedia Commons").strip()
    raw = raw.replace("\n", " ").strip()
    if len(raw) > 42:
        raw = raw[:39].rstrip() + "..."
    return f"Source: {raw}"


# ---------------------------------------------------------------------------
# 185-BEAT EXACT TIMECODE-SYNCED PLAN (matched line-by-line to timing.json)
# ---------------------------------------------------------------------------
PLAN: list[tuple[int, str, dict]] = [
    # Scene 1: Hook — What business is McDonald's in? (0:00 - 1:14)
    (1,   "T5",  {"photo": "M125", "label": "WHAT BUSINESS IS MCDONALD'S IN?"}),
    (2,   "T1",  {"photo": "M138", "label": "BURGERS · THE OBVIOUS ANSWER"}),
    (3,   "T8",  {"photo": "M126", "label": "BILLIONS WITHOUT ANYONE NOTICING"}),
    (4,   "T12", {"photo": "M001", "num": "43,000+", "sub": "RESTAURANTS IN 100+ COUNTRIES"}),
    (5,   "T11", {"photo": "M002", "label": "69 MILLION CUSTOMERS DAILY · $130B SALES"}),
    (6,   "T12", {"photo": "M056", "num": "$25.9B", "sub": "MCDONALD'S CORPORATION REVENUE"}),
    (7,   "T3",  {"title": "THE REVENUE GAP · 2024", "sub": "WHERE DID THE REST GO?",
                  "body": "Over $130 billion flowed through restaurant registers in 2024, yet McDonald's Corporation reported $25.9 billion in revenue.",
                  "hi": "$25.9 billion in revenue"}),
    (8,   "T10", {"photo": "M045", "quote": "McDonald's isn't really in the food business at all."}),
    (9,   "T4",  {"clip": "clip_01_chicago_aerial1.mp4", "label": "THE REAL ESTATE BUSINESS", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (10,  "T1",  {"photo": "M091", "label": "IT JUST HAPPENS TO SELL HAMBURGERS"}),
    (11,  "T5",  {"photo": "M096", "label": "NEVER LOOK AT A HAPPY MEAL THE SAME WAY"}),
    (12,  "T1",  {"photo": "M137", "label": "BUY BEEF · COOK IT · SELL IT"}),
    (13,  "T11", {"photo": "M099", "label": "THE BETTER THE BURGER?"}),
    (14,  "T8",  {"photo": "M003", "label": "MASSIVE GLOBAL SCALE"}),
    (15,  "T1",  {"photo": "M004", "label": "PROFITS LIKE A FLOOD?"}),
    (16,  "T3",  {"title": "THE POPULAR ASSUMPTION", "sub": "CHEAP INGREDIENTS · HUGE VOLUME",
                  "body": "Most people assume McDonald's profits come directly from cooking and selling burgers at massive scale.",
                  "hi": "cooking and selling burgers"}),
    (17,  "T5",  {"photo": "M005", "label": "WHAT THE NUMBERS ACTUALLY SHOW"}),
    (18,  "T12", {"photo": "M006", "num": "95%", "sub": "RESTAURANTS ARE FRANCHISED"}),
    (19,  "T1",  {"photo": "M007", "label": "INDEPENDENT BUSINESS OWNERS"}),
    (20,  "T5",  {"photo": "M119", "label": "BUY BEEF · HIRE WORKERS · FLIP BURGERS"}),
    (21,  "T3",  {"title": "THE CORE QUESTION", "sub": "95% FRANCHISED",
                  "body": "If independent franchisees own and run 95% of the restaurants, what is McDonald's actually selling them?",
                  "hi": "what is McDonald's actually selling them?"}),

    # Scene 2: San Bernardino, 1948 (1:14 - 1:58)
    (22,  "T2",  {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "SAN BERNARDINO, CALIFORNIA · 1940s"}),
    (23,  "T5",  {"photo": "M081", "label": "1940s DRIVE-IN BARBECUE"}),
    (24,  "T13", {"photo": "M019", "years": ["1940", "1948", "1949", "1954"], "active": 1, "label": "1948 · TEARING UP THE MODEL"}),
    (25,  "T3",  {"title": "SAN BERNARDINO · 1948", "sub": "THE NINE-ITEM MENU",
                  "body": "Dick and Mac McDonald cut the menu to nine items: hamburgers, cheeseburgers, soft drinks, milk, coffee, potato chips, and pie.",
                  "hi": "cut the menu to nine items"}),
    (26,  "T1",  {"photo": "M016", "label": "FRIES & SHAKES ADDED · 1949"}),
    (27,  "T8",  {"photo": "M134", "label": "ASSEMBLY-LINE KITCHEN"}),
    (28,  "T5",  {"photo": "M027", "label": "SPEEDEE SERVICE SYSTEM · 1948"}),
    (29,  "T1",  {"photo": "M021", "label": "INVENTING MODERN FAST FOOD"}),
    (30,  "T12", {"photo": "M020", "num": "14 → 10", "sub": "EARLY BROTHER FRANCHISES"}),
    (31,  "T1",  {"photo": "M026", "label": "ENTER RAY KROC · 1954"}),

    # Scene 3: Ray Kroc, 1954-1955 (1:58 - 2:59)
    (32,  "T12", {"photo": "M017", "num": "52", "sub": "RAY KROC · MULTIMIXER SALESMAN"}),
    (33,  "T11", {"photo": "M018", "label": "8 MULTIMIXERS ORDERED BY ONE STORE"}),
    (34,  "T2",  {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "KROC TRAVELS WEST · 1954"}),
    (35,  "T1",  {"photo": "M022", "label": "WHAT THE BROTHERS DIDN'T SEE"}),
    (36,  "T3",  {"title": "A MACHINE YOU COULD COPY", "sub": "RAY KROC · 1954",
                  "body": "Ray Kroc didn't see just one successful drive-in. He saw a standardized system ready to copy across the entire country.",
                  "hi": "standardized system ready to copy"}),
    (37,  "T5",  {"photo": "M043", "label": "DES PLAINES, ILLINOIS · APRIL 1955"}),
    (38,  "T1",  {"photo": "M015", "label": "MCDONALD'S NO. 1 · DES PLAINES"}),
    (39,  "T8",  {"photo": "M046", "label": "SUCCESSFUL, YET NEARLY BROKE"}),
    (40,  "T12", {"photo": "M025", "num": "1.9%", "sub": "FRANCHISEE FEE · 0.5% BROTHERS"}),
    (41,  "T11", {"photo": "M042", "label": "1.4% SHARE FOR KROC BEFORE EXPENSES"}),
    (42,  "T1",  {"photo": "M050", "label": "BIGGER EMPIRE · LESS MONEY"}),
    (43,  "T3",  {"title": "THE ROYALTY TRAP · 1955", "sub": "1.4% WAS NOT ENOUGH",
                  "body": "Ray Kroc was running the fastest-growing restaurant chain in America, and out of 1.4% of sales he couldn't pay himself.",
                  "hi": "couldn't pay himself"}),
    (44,  "T1",  {"photo": "M053", "label": "A FIX THAT HAD NOTHING TO DO WITH FOOD"}),

    # Scene 4: Harry Sonneborn, 1956 (2:59 - 4:18)
    (45,  "T13", {"photo": "M044", "years": ["1948", "1955", "1956", "1961"], "active": 2, "label": "HARRY SONNEBORN · 1956"}),
    (46,  "T3",  {"title": "HARRY SONNEBORN'S INSIGHT · 1956", "sub": "THE CASH-FLOW TRAP",
                  "body": "Financial executive Harry Sonneborn saw that earning a tiny sliver of burger sales would keep McDonald's starved of cash.",
                  "hi": "starved of cash"}),
    (47,  "T1",  {"photo": "M048", "label": "NO MATTER HOW MANY STORES OPENED"}),
    (48,  "T5",  {"photo": "M049", "label": "A COMPLETELY DIFFERENT IDEA"}),
    (49,  "T1",  {"photo": "M057", "label": "MORE THAN JUST THE NAME"}),
    (50,  "T4",  {"clip": "clip_03_chicago_drone1.mp4", "label": "CONTROLLING THE GROUND", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (51,  "T5",  {"photo": "M067", "label": "PROMISING PLOTS OF LAND"}),
    (52,  "T1",  {"photo": "M068", "label": "BUILD · SUBLEASE WITH A MARKUP"}),
    (53,  "T12", {"photo": "M071", "num": "RENT + %", "sub": "MONTHLY LEASE + SALES ROYALTY"}),
    (54,  "T8",  {"photo": "M058", "label": "A SEPARATE REAL ESTATE ARM · 1956"}),
    (55,  "T1",  {"photo": "M009", "label": "NOT DEPENDENT ON BURGER SALES"}),
    (56,  "T5",  {"photo": "M010", "label": "PAID WHEN YOU OPENED THE DOOR"}),
    (57,  "T10", {"photo": "M059", "quote": "We are not technically in the food business. We are in the real estate business."}),
    (58,  "T1",  {"photo": "M060", "label": "WALL STREET ANALYSTS · THE LEGEND"}),
    (59,  "T5",  {"photo": "M061", "label": "LAND GAVE POWER OVER FRANCHISEES"}),
    (60,  "T3",  {"title": "NO TRANSCRIPT SURVIVES", "sub": "COMPANY HISTORY",
                  "body": "No verbatim transcript of Sonneborn's remark survives, and accounts differ on the audience.",
                  "hi": "No verbatim transcript"}),
    (61,  "T1",  {"photo": "M062", "label": "THE EXACT LOGIC FOR DECADES"}),
    (62,  "T5",  {"photo": "M063", "label": "A DETAIL THAT SOUNDS TRIVIAL"}),
    (63,  "T8",  {"photo": "M065", "label": "LONG-TERM FRANCHISEE LEASES"}),
    (64,  "T1",  {"photo": "M014", "label": "THEY DON'T JUST RUN A MCDONALD'S"}),
    (65,  "T3",  {"title": "THE REAL ESTATE RELATIONSHIP", "sub": "FRANCHISEE LEASES",
                  "body": "Every McDonald's franchisee signs a long-term lease tied to the building. They pay McDonald's to let them operate.",
                  "hi": "pay McDonald's to let them"}),

    # Scene 5: Rent vs Royalty (4:18 - 5:15)
    (66,  "T1",  {"photo": "M066", "label": "THINK ABOUT THE ECONOMICS"}),
    (67,  "T5",  {"photo": "M130", "label": "THIN RESTAURANT MARGINS"}),
    (68,  "T3",  {"title": "RESTAURANT OPERATING RISKS", "sub": "OPERATOR BURDEN",
                  "body": "Beef prices spike, labor costs rise, and a bad week of weather ruins an operator's numbers.",
                  "hi": "Beef prices spike, labor costs rise"}),
    (69,  "T1",  {"photo": "M072", "label": "RENT DOESN'T WORK LIKE THAT"}),
    (70,  "T8",  {"photo": "M073", "label": "SALES UP? RENT & ROYALTY GO UP"}),
    (71,  "T1",  {"photo": "M120", "label": "SALES DOWN? LEASE STILL DUE"}),
    (72,  "T3",  {"title": "RISK VS REWARD", "sub": "ASYMMETRIC MODEL",
                  "body": "The operating risk lands on the person running the kitchen, while the steady reward flows to the owner of the land.",
                  "hi": "flows to the owner of the land"}),
    (73,  "T4",  {"clip": "clip_02_chicago_aerial2.mp4", "label": "LAND APPRECIATES OVER TIME", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (74,  "T5",  {"photo": "M069", "label": "COMMERCIAL PROPERTY PORTFOLIO"}),
    (75,  "T1",  {"photo": "M070", "label": "HIGHWAYS & BUSY CITY CENTERS"}),
    (76,  "T12", {"photo": "M074", "num": "45% / 70%", "sub": "WORLDWIDE LAND & BUILDINGS OWNED"}),
    (77,  "T11", {"photo": "M047", "label": "CONSOLIDATED MARKETS · 56% LAND / 80% BUILDINGS"}),
    (78,  "T1",  {"photo": "M008", "label": "EXPOSED TO ONE TYPE OF TENANT"}),
    (79,  "T5",  {"photo": "M011", "label": "PAYS ON TIME · BUILT FOR ONE PURPOSE"}),

    # Scene 6: The Margins: 84% vs 15% (5:15 - 6:25)
    (80,  "T12", {"photo": "M012", "num": "$130B", "sub": "SYSTEMWIDE RESTAURANT SALES"}),
    (81,  "T11", {"photo": "M051", "label": "$25.9 BILLION CORPORATE REVENUE"}),
    (82,  "T3",  {"title": "ACCOUNTING FOR FRANCHISES", "sub": "WHY REVENUE LOOKS SMALLER",
                  "body": "McDonald's only counts rent and royalties as its own corporate revenue — not the burger sales.",
                  "hi": "only counts rent and royalties"}),
    (83,  "T1",  {"photo": "M013", "label": "BURGER CASH STAYS WITH FRANCHISEE"}),
    (84,  "T5",  {"photo": "M052", "label": "WHAT THAT DOES TO PROFITABILITY"}),
    (85,  "T12", {"photo": "M054", "num": "84%", "sub": "FRANCHISED MARGIN · 2024"}),
    (86,  "T1",  {"photo": "M055", "label": "LOW COST OF COLLECTING RENT"}),
    (87,  "T12", {"photo": "M121", "num": "15%", "sub": "COMPANY-OPERATED MARGIN · 2024"}),
    (88,  "T8",  {"photo": "M064", "label": "NOT THE SAME FINANCIAL UNIVERSE"}),
    (89,  "T1",  {"photo": "M076", "label": "PER DOLLAR OF RENT & ROYALTY"}),
    (90,  "T12", {"photo": "M077", "num": "84¢ vs 15¢", "sub": "FRANCHISED VS COMPANY-OWNED"}),
    (91,  "T3",  {"title": "CLARIFYING THE MATH", "sub": "NOT PER CUSTOMER DOLLAR",
                  "body": "That 84% margin is on the rent and royalty McDonald's collects — not on every dollar a customer spends.",
                  "hi": "rent and royalty McDonald's collects"}),
    (92,  "T12", {"photo": "M079", "num": "13–14¢", "sub": "COLLECTED PER CUSTOMER DOLLAR"}),
    (93,  "T1",  {"photo": "M030", "label": "WHY KEEP COMPANY STORES AT ALL?"}),
    (94,  "T5",  {"photo": "M097", "label": "FIRST, A DARKER CHAPTER"}),

    # Scene 7: The Buyout, 1961 (6:25 - 7:21)
    (95,  "T13", {"photo": "M023", "years": ["1955", "1956", "1961", "2024"], "active": 2, "label": "EARLY 1960s · FULL CONTROL"}),
    (96,  "T12", {"photo": "M024", "num": "$2.7M", "sub": "1961 BUYOUT PRICE"}),
    (97,  "T1",  {"photo": "M029", "label": "NOTHING COMPARED TO THE FUTURE"}),
    (98,  "T3",  {"title": "THE HANDSHAKE DISPUTE · 1961", "sub": "FAMILY CLAIM",
                  "body": "The brothers' family claims a handshake deal promised 0.5 percent of future sales for life.",
                  "hi": "0.5 percent of future sales"}),
    (99,  "T1",  {"photo": "M098", "label": "NEVER HONORED, ACCORDING TO FAMILY"}),
    (100, "T3",  {"title": "THE WRITTEN CONTRACT · 1961", "sub": "NO ONGOING ROYALTIES",
                  "body": "The signed buyout agreement stated no ongoing royalties of any kind.",
                  "hi": "no ongoing royalties"}),
    (101, "T1",  {"photo": "M031", "label": "BROTHERS SET THE $2.7M PRICE"}),
    (102, "T5",  {"photo": "M032", "label": "NO WRITTEN RECORD OF HANDSHAKE"}),
    (103, "T2",  {"from": "Chicago", "to": "San Bernardino", "labels": ["CHICAGO", "SAN BERNARDINO"], "title": "SAN BERNARDINO · 1961"}),
    (104, "T1",  {"photo": "M100", "label": "RENAMED \"THE BIG M\" · KROC DOWN THE STREET"}),
    (105, "T8",  {"photo": "M082", "label": "ORIGINAL STORE OUT OF BUSINESS"}),
    (106, "T10", {"photo": "M033", "quote": "The man who invented the format lost the name, and the man who understood the real estate won it."}),

    # Scene 8: The System — Suppliers, Flywheel, Laboratory (7:21 - 9:41)
    (107, "T5",  {"photo": "M123", "label": "FOLLOW THE MONEY · ONE STORE"}),
    (108, "T1",  {"photo": "M114", "label": "A VERY LARGE SUM TO START"}),
    (109, "T8",  {"photo": "M115", "label": "UPFRONT FEE & PERSONAL CASH"}),
    (110, "T1",  {"photo": "M108", "label": "OWNER-OPERATOR EVERY SINGLE DAY"}),
    (111, "T5",  {"photo": "M109", "label": "EVERY MONTH YOU PAY MCDONALD'S"}),
    (112, "T1",  {"photo": "M129", "label": "1. PERCENTAGE RENT WITH A MINIMUM"}),
    (113, "T12", {"photo": "M034", "num": "4% / 5%", "sub": "ROYALTY · EXISTING VS NEW SINCE JAN 2024"}),
    (114, "T1",  {"photo": "M035", "label": "3. GIANT ADVERTISING FUND"}),
    (115, "T3",  {"title": "STRAIGHT BACK TO CORPORATE", "sub": "BEFORE OPERATING COSTS",
                  "body": "A franchisee sends rent, royalties, and ad fees back to corporate before paying for food, staff, or electricity.",
                  "hi": "before paying for food, staff, or electricity"}),
    (116, "T1",  {"photo": "M036", "label": "FRANCHISEE PROFIT IS WHAT'S LEFT"}),
    (117, "T5",  {"photo": "M037", "label": "A LIVING ON LANDLORD TERMS"}),
    (118, "T1",  {"photo": "M038", "label": "WHERE THE MODEL GETS CLEVERER"}),
    (119, "T8",  {"photo": "M039", "label": "BEYOND JUST THE REAL ESTATE"}),
    (120, "T4",  {"clip": "clip_06_mcd_food.mp4", "label": "CONTROLLING WHAT FLOWS INSIDE", "credit": "Source: Wikimedia Commons / CC BY 2.0"}),
    (121, "T1",  {"photo": "M092", "label": "NETWORK OF APPROVED SUPPLIERS"}),
    (122, "T5",  {"photo": "M093", "label": "DECADES-LONG SUPPLIER TIES"}),
    (123, "T1",  {"photo": "M094", "label": "ENORMOUS BUYING POWER"}),
    (124, "T2",  {"from": "Columbus", "to": "San Bernardino", "labels": ["OHIO", "CALIFORNIA"], "title": "OHIO TO OSAKA · CONSISTENCY"}),
    (125, "T4",  {"clip": "clip_08_osaka_street.mp4", "label": "OSAKA, JAPAN · IDENTICAL BIG MAC", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (126, "T1",  {"photo": "M110", "label": "THE SUPPLIER FLYWHEEL"}),
    (127, "T3",  {"title": "THE FLYWHEEL EFFECT", "sub": "LOWER COSTS · MORE STORES",
                  "body": "More restaurants drive supplier volume, lowering costs and creating better deals for franchisees — fueling more restaurants.",
                  "hi": "lowering costs"}),
    (128, "T1",  {"photo": "M095", "label": "MORE THAN JUST REAL ESTATE"}),
    (129, "T5",  {"photo": "M040", "label": "WHY MCDONALD'S LASTED"}),
    (130, "T1",  {"photo": "M102", "label": "A SYSTEM ANYONE CAN RUN"}),
    (131, "T8",  {"photo": "M103", "label": "WHY KEEP LOWER-MARGIN STORES?"}),
    (132, "T1",  {"photo": "M104", "label": "COMPANY STORES AS A LABORATORY"}),
    (133, "T4",  {"clip": "clip_07_seoul_fastfood.mp4", "label": "TESTING NEW MENUS & KITCHENS", "credit": "Source: Wikimedia Commons / CC BY-SA 4.0"}),
    (134, "T1",  {"photo": "M078", "label": "NEW ORDERING TECH & RUSH FLOW"}),
    (135, "T5",  {"photo": "M111", "label": "ROLL OUT WINNERS · CONTAIN FLOPS"}),
    (136, "T1",  {"photo": "M112", "label": "NOT JUST A LANDLORD"}),
    (137, "T3",  {"title": "THE BUNDLED MACHINE", "sub": "LANDLORD · BRAND · SCHOOL · AD ENGINE",
                  "body": "McDonald's is a landlord, brand, training school, purchasing giant, and advertising machine bundled into one.",
                  "hi": "bundled into one"}),
    (138, "T5",  {"photo": "M041", "label": "HAMBURGER UNIVERSITY"}),
    (139, "T1",  {"photo": "M113", "label": "REAL ESTATE IS THE FOUNDATION"}),
    (140, "T8",  {"photo": "M139", "label": "THE BURGER ISN'T THE PRODUCT"}),
    (141, "T1",  {"photo": "M140", "label": "WORTH RENTING"}),

    # Scene 9: The Cost ($5 Meal Deal, 2024) & The Close (9:41 - 12:49.8)
    (142, "T5",  {"photo": "M105", "label": "THE COST FALLS ON FRANCHISEES"}),
    (143, "T3",  {"title": "SALES VS PROFIT", "sub": "MISALIGNED INCENTIVES",
                  "body": "Because corporate earns royalties on sales rather than profit, its incentives don't always match its franchisees'.",
                  "hi": "royalties on sales rather than profit"}),
    (144, "T1",  {"photo": "M106", "label": "CHEAP DEALS STILL PAY CORPORATE"}),
    (145, "T5",  {"photo": "M107", "label": "RECENT FLASHPOINT · 2024"}),
    (146, "T12", {"photo": "M117", "num": "$5 DEAL", "sub": "LAUNCHED JUNE 25, 2024"}),
    (147, "T1",  {"photo": "M118", "label": "TRAFFIC RETURNED THROUGH THE DOORS"}),
    (148, "T8",  {"photo": "M122", "label": "ARGUMENT OVER DISCOUNT COSTS"}),
    (149, "T12", {"photo": "M075", "num": "30% / $4.6M", "sub": "DISCOUNT DISPUTE · COCA-COLA SUBSIDY"}),
    (150, "T5",  {"photo": "M080", "label": "PROMOTIONS OPERATORS COULDN'T AFFORD"}),
    (151, "T3",  {"title": "THE CORE TRADE-OFF", "sub": "FRANCHISEE OPERATING RISK",
                  "body": "McDonald's stays profitable because independent operators absorb operating risk — and don't always feel like partners.",
                  "hi": "absorb operating risk"}),
    (152, "T1",  {"photo": "M083", "label": "WHO BEARS THE RISK?"}),
    (153, "T4",  {"clip": "clip_04_chicago_drone2.mp4", "label": "WHAT SONNEBORN BUILT", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (154, "T1",  {"photo": "M084", "label": "UNUSUALLY STEADY INCOME"}),
    (155, "T5",  {"photo": "M085", "label": "SALADS, BURGERS, OR BEEF SPIKES"}),
    (156, "T1",  {"photo": "M086", "label": "TRADING DOWN IN RECESSIONS"}),
    (157, "T8",  {"photo": "M087", "label": "CAPITAL-LIGHT EXPANSION"}),
    (158, "T1",  {"photo": "M088", "label": "APPROVE THE SITE AND COLLECT"}),
    (159, "T5",  {"photo": "M089", "label": "SHIELDED FROM RESTAURANT SLUMPS"}),
    (160, "T1",  {"photo": "M090", "label": "OPERATOR'S PROBLEM FIRST"}),
    (161, "T3",  {"title": "A PROPERTY & ROYALTY BUSINESS", "sub": "WHY INVESTORS LOVE IT",
                  "body": "Investors have long treated McDonald's less like a food company and more like a steady property and royalty business.",
                  "hi": "property and royalty business"}),
    (162, "T1",  {"photo": "M124", "label": "KROC DIDN'T INVENT THE HAMBURGER"}),
    (163, "T5",  {"photo": "M127", "label": "DIDN'T INVENT THE ASSEMBLY KITCHEN"}),
    (164, "T1",  {"photo": "M128", "label": "DIDN'T EVEN INVENT THE NAME"}),
    (165, "T8",  {"photo": "M131", "label": "WHERE POWER REALLY SITS"}),
    (166, "T10", {"photo": "M132", "quote": "The brothers built a restaurant. Kroc built a landlord."}),
    (167, "T4",  {"clip": "clip_05_chicago_lights.mp4", "label": "THE ANSWER TO OUR QUESTION", "credit": "Source: Wikimedia Commons / CC BY 3.0"}),
    (168, "T1",  {"photo": "M133", "label": "WHAT BUSINESS IS MCDONALD'S IN?"}),
    (169, "T3",  {"title": "OWNING THE GROUND", "sub": "THE REAL BUSINESS",
                  "body": "McDonald's is in the business of owning the ground beneath the people who sell hamburgers.",
                  "hi": "owning the ground"}),
    (170, "T9",  {"places": ["San Bernardino", "Chicago", "New York"], "title": "OWNING THE BRAND"}),
    (171, "T3",  {"title": "ONE OF THE GREATEST BUSINESS MODELS", "sub": "DRIVE-THRU ECONOMICS",
                  "body": "Every time you pull into a drive-thru, you take part in a machine built on land, leases, and brand power.",
                  "hi": "land, leases, and brand power"}),
    (172, "T2",  {"from": "Des Plaines", "to": "New York", "labels": ["DES PLAINES", "NEW YORK"], "title": "BUYING A BURGER"}),
    (173, "T3",  {"title": "FLOWING TO LAND & NAME", "sub": "MONTH AFTER MONTH",
                  "body": "A chunk of every burger purchase flows, month after month, to the company that owns the land and the name.",
                  "hi": "owns the land and the name"}),
    (174, "T9",  {"places": ["Chicago", "New York", "San Bernardino"], "title": "HOTELS · GAS STATIONS · COFFEE CHAINS"}),
    (175, "T3",  {"title": "LOOK UNDERNEATH", "sub": "THE HIDDEN ENGINE",
                  "body": "The business you think you're looking at is rarely the business that's making the money.",
                  "hi": "rarely the business that's making the money"}),
    (176, "T2",  {"from": "San Bernardino", "to": "Columbus", "labels": ["SAN BERNARDINO", "COLUMBUS"], "title": "IN A MCDONALD'S PARKING LOT"}),
    (177, "T3",  {"title": "BUILDING · SIGN · GROUND", "sub": "WORTH MORE THAN THE MENU",
                  "body": "The building, the sign, and the ground it sits on may be worth more than anything on the menu.",
                  "hi": "worth more than anything on the menu"}),
    (178, "T9",  {"places": ["New York", "Chicago", "Washington"], "title": "A CHALLENGE FOR YOU"}),
    (179, "T3",  {"title": "WHAT BUSINESS IS SECRETLY DIFFERENT?", "sub": "TELL US IN THE COMMENTS",
                  "body": "What's another business that is secretly in a completely different business than it looks?",
                  "hi": "completely different business"}),
    (180, "T2",  {"from": "Washington", "to": "Chicago", "labels": ["WASHINGTON", "CHICAGO"], "title": "COFFEE SHOP OR DATA COMPANY?"}),
    (181, "T3",  {"title": "THEATER OR POPCORN COMPANY?", "sub": "SHARE YOUR BEST PICK",
                  "body": "A coffee shop that's really a data company? A movie theater that's really a popcorn company?",
                  "hi": "really a popcorn company?"}),
    (182, "T9",  {"places": ["San Bernardino", "Des Plaines", "New York"], "title": "BEST ANSWERS PINNED"}),
    (183, "T14", {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "cta": "SUBSCRIBE", "end_line": "Subscribe for the next hidden business engine."}),
    (184, "T14", {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "cta": "SUBSCRIBE", "end_line": "The burger is just the bait."}),
    (185, "T14", {"photo": "M125", "label": "HOW MCDONALD'S REALLY MAKES MONEY", "cta": "SUBSCRIBE", "end_line": "The burger is just the bait."}),
]


def validate_plan():
    assert len(PLAN) == len(SEGS), f"PLAN has {len(PLAN)} items, timing has {len(SEGS)}"
    prev_t = None
    used_photos = set()
    for idx, (bid, tmpl, args) in enumerate(PLAN):
        assert bid == idx + 1, f"Beat mismatch at {idx}: {bid}"
        if tmpl == prev_t and tmpl != "T14":
            raise AssertionError(f"Beat {bid} repeats template {tmpl} back-to-back!")
        prev_t = tmpl
        for k in ("photo", "portrait", "bg", "before", "after"):
            if k in args:
                pid = args[k]
                assert pid not in BANNED_PHOTOS, f"Banned photo {pid} at beat {bid}"
                if tmpl != "T14":
                    if pid in used_photos:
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
    font = skia.Font(tf("cond"), 56)
    tw = font.measureText(label)
    canvas.drawRect(skia.Rect.MakeXYWH(220, 120, tw + 56, 84), skia.Paint(Color=skia.Color(*ACCENT_RED, 240)))
    draw_text(canvas, label, 248, 182, 56, font_name="cond", rgb=(252, 248, 240), align="left")


def draw_map_canvas(canvas: skia.Canvas, args: dict, tmpl: str, prog: float):
    canvas.clear(skia.Color(*MAP_WATER, 255))
    cx_w, cy_w = W_OUT * 0.5, H_OUT * 0.5
    K = 4600.0
    ox, oy = cx_w - 300.0, cy_w + 140.0  # frame full US from California to East Coast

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
        my = (p_from[1] + p_to[1]) * 0.5 - 160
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
    slow_scale = 1.0 + 0.032 * prog

    surface = skia.Surface(W_OUT, H_OUT)
    canvas = surface.getCanvas()
    canvas.clear(skia.Color(*BG_DARK, 255))

    if tmpl in ("T2", "T9"):
        draw_map_canvas(canvas, args, tmpl, prog)

    elif tmpl == "T3":
        doc_w, doc_h = 2640, 1580
        dx0, dy0 = (W_OUT - doc_w) * 0.5, (H_OUT - doc_h) * 0.5
        canvas.drawRect(skia.Rect.MakeXYWH(dx0 + 14, dy0 + 18, doc_w, doc_h), skia.Paint(Color=skia.Color(0, 0, 0, 110)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, doc_h), skia.Paint(Color=skia.Color(*CARD_PAPER, 255)))
        canvas.drawRect(skia.Rect.MakeXYWH(dx0, dy0, doc_w, 18), skia.Paint(Color=skia.Color(*ACCENT_RED, 255)))
        draw_text(canvas, args["title"], W_OUT * 0.5, dy0 + 170, 74, font_name="serif", rgb=INK_DARK, align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.5, dy0 + 255, 42, font_name="cond", rgb=ACCENT_RED, align="center")
        canvas.drawLine(dx0 + 160, dy0 + 310, dx0 + doc_w - 160, dy0 + 310, skia.Paint(Color=skia.Color(180, 170, 155, 255), StrokeWidth=3))
        body_font = skia.Font(tf("serif"), 62)
        lines = wrap_lines(args["body"], body_font, doc_w - 360)
        y_txt = dy0 + 490
        hi_str = args.get("hi", "")
        for ln in lines:
            if hi_str and any(tok in ln for tok in hi_str.split()[:2]):
                lw = body_font.measureText(ln)
                canvas.drawRect(skia.Rect.MakeXYWH(W_OUT * 0.5 - lw * 0.5 - 18, y_txt - 56, lw + 36, 76),
                                skia.Paint(Color=skia.Color(*HILITE_GOLD, 165)))
            draw_text(canvas, ln, W_OUT * 0.5, y_txt, 62, font_name="serif", rgb=INK_DARK, align="center")
            y_txt += 110
        draw_credit(canvas, "Source: McDonald's 2024 Form 10-K / Historical Record")

    elif tmpl == "T10":
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.30, H_OUT * 0.50, 1620, 1700, scale=slow_scale)
        qfont = skia.Font(tf("serif"), 72)
        qlines = wrap_lines(f'"{args["quote"]}"', qfont, 1580)
        qy = H_OUT * 0.50 - (len(qlines) * 100) * 0.5 + 40
        for ln in qlines:
            draw_text(canvas, ln, W_OUT * 0.72, qy, 72, font_name="serif", rgb=INK_LIGHT, align="center")
            qy += 102
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T12":
        pid = args["photo"]
        wash = load_wash_img(pid)
        canvas.drawImageRect(wash, skia.Rect.MakeXYWH(0, 0, W_OUT, H_OUT), skia.SamplingOptions(skia.FilterMode.kLinear))
        draw_fitted_photo(canvas, pid, W_OUT * 0.32, H_OUT * 0.50, 1720, 1700, scale=slow_scale)
        num_s = args["num"]
        nsize = 250 if len(num_s) <= 6 else (180 if len(num_s) <= 10 else 150)
        draw_text(canvas, num_s, W_OUT * 0.73, H_OUT * 0.48, nsize, font_name="cond", rgb=(242, 196, 68), align="center")
        draw_text(canvas, args["sub"], W_OUT * 0.73, H_OUT * 0.58, 56, font_name="cond", rgb=INK_LIGHT, align="center")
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
            col = (242, 196, 68) if active else INK_LIGHT
            canvas.drawCircle(yx, ty, r, skia.Paint(Color=skia.Color(*col, 255), AntiAlias=True))
            draw_text(canvas, yr, yx, ty + 68, 52 if active else 42, font_name="cond", rgb=col, align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T14":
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
        bx, by, bw, bh = W_OUT * 0.72 - 280, H_OUT * 0.62, 560, 118
        canvas.drawRoundRect(
            skia.Rect.MakeXYWH(bx, by, bw, bh), 18, 18,
            skia.Paint(Color=skia.Color(*ACCENT_RED, 255), AntiAlias=True),
        )
        draw_text(canvas, "SUBSCRIBE", W_OUT * 0.72, by + 80, 64, font_name="cond", rgb=(255, 252, 246), align="center")
        draw_credit(canvas, short_credit(pid))

    elif tmpl == "T4":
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
