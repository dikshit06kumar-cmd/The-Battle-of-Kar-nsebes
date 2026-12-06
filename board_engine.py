import numpy as np, cv2, math, sys, subprocess, os, pathlib, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = pathlib.Path(__file__).resolve().parent
A = str(BASE / "prints") + "/"
IMG = {k: A + f"{k}.jpg" for k in (
    "night", "burger", "global1", "global2", "nyse", "kroc", "happy", "fran",
    "sbd1", "sbd2", "speedee", "kroc2", "despl", "despl2", "chi1", "hwy1",
    "wallst", "hwy2", "chi2", "buyout", "bigm", "bigmac", "hambu", "coke"
)}
IMG["map"] = A + "map_us.jpg"

W, H, FPS = 1920, 1080, 30
DUR = 769.772
MONO = str(BASE / "fonts" / "mono.ttf")
SERIF = str(BASE / "fonts" / "serif.ttf")
RED = (208, 49, 45)
WW, WH = 5000, 4100
R = 2.0

def font(p, s): return ImageFont.truetype(p, int(s))
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease(x): x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x+2)**3/2
def backout(x, s=1.7): x = clamp(x) - 1; return 1 + (s+1)*x**3 + s*x**2

rng = np.random.default_rng(1)
def build_bg():
    bg = np.zeros((WH, WW, 3), np.float32) + np.array([42, 40, 22], np.float32)
    n = cv2.resize(rng.random((WH//40, WW//40)).astype(np.float32), (WW, WH), interpolation=cv2.INTER_CUBIC)
    bg += (n[..., None] - .5) * 14
    m = cv2.cvtColor(cv2.imread(IMG["map"]), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    m = cv2.resize(m, (684*3, 528*3), interpolation=cv2.INTER_CUBIC)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    dark, light = np.array([40, 38, 20]), np.array([150, 150, 112])
    tint = dark + (light - dark) * m[..., None]
    x0, y0 = 1500, 1000
    fy = np.minimum(np.arange(m.shape[0]), np.arange(m.shape[0])[::-1]) / 320
    fx = np.minimum(np.arange(m.shape[1]), np.arange(m.shape[1])[::-1]) / 320
    f = np.clip(np.minimum(fy[:, None], fx[None, :]), 0, 1)[..., None] * .8
    reg = bg[y0:y0+m.shape[0], x0:x0+m.shape[1]]
    bg[y0:y0+m.shape[0], x0:x0+m.shape[1]] = reg * (1 - f) + tint * f
    for g in range(0, WW, 250): bg[:, g:g+2] += 6
    for g in range(0, WH, 250): bg[g:g+2, :] += 6
    return np.clip(bg, 0, 255).astype(np.uint8)
MAP = lambda x, y: (1500 + x*3, 1000 + y*3)

def make_card(path, wworld, border=14, crop=None, gray=False):
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    if gray: im = im.convert("L").convert("RGB")
    pw = int(wworld * R); ph = int(im.height * pw / im.width)
    im = im.resize((pw, ph), Image.LANCZOS)
    b = int(border * R); pad = int(50 * R)
    cw, ch = pw + 2*b, ph + 2*b
    c = Image.new("RGBA", (cw + 2*pad, ch + 2*pad), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0); ImageDraw.Draw(sh).rectangle([pad, pad + 16*R, pad+cw, pad+ch+16*R], fill=130)
    sh = sh.filter(ImageFilter.GaussianBlur(14*R))
    c.paste((0, 0, 0, 255), (0, 0), sh)
    paper = Image.new("RGBA", (cw, ch), (234, 227, 210, 255))
    paper.paste(im, (b, b))
    c.alpha_composite(paper, (pad, pad))
    a = np.array(c); return cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)

def card_local_to_world(cd, lx_world, ly_world):
    rr = math.radians(cd["rot"])
    c, s = math.cos(rr), math.sin(rr)
    return (cd["c"][0] + c * lx_world - s * ly_world,
            cd["c"][1] + s * lx_world + c * ly_world)

def card_anchor(cd, u=0.0, v=0.0, pad_world=50.0):
    h_px, w_px = cd["img"].shape[:2]
    bw = w_px / R - 2 * pad_world
    bh = h_px / R - 2 * pad_world
    return card_local_to_world(cd, u * bw, v * bh)

def make_paper_tracked(lines, wworld, hworld):
    pw, ph = int(wworld*R), int(hworld*R); pad = int(50*R)
    c = Image.new("RGBA", (pw+2*pad, ph+2*pad), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0); ImageDraw.Draw(sh).rectangle([pad, pad+16*R, pad+pw, pad+ph+16*R], fill=130)
    c.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14*R)))
    p = Image.new("RGBA", (pw, ph), (228, 218, 196, 255)); d = ImageDraw.Draw(p)
    for i in range(0, ph, int(26*R)): d.line([(0, i), (pw, i)], fill=(205, 196, 176), width=2)
    y = 40*R; line_boxes = []
    for txt, sz in lines:
        f = font(MONO, sz*R)
        x0 = 36*R
        d.text((x0, y), txt, font=f, fill=(40, 36, 32))
        bb = f.getbbox(txt) if txt else (0, 0, 0, int(sz*R))
        line_boxes.append((x0 + bb[0], y + bb[1], x0 + bb[2], y + bb[3]))
        y += sz*R*1.7
    c.alpha_composite(p, (pad, pad))
    meta = dict(pw=pw, ph=ph, lines=line_boxes)
    return cv2.cvtColor(np.array(c), cv2.COLOR_RGBA2BGRA), meta

def text_underline_world(cd, meta, line_idx, y_pad=6.0):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    pw, ph = meta["pw"], meta["ph"]
    lx0, lx1 = (x0 - pw/2) / R, (x1 - pw/2) / R
    ly = (y1 - ph/2) / R + y_pad
    return card_local_to_world(cd, lx0, ly), card_local_to_world(cd, lx1, ly)

def text_circle_world(cd, meta, line_idx, pad_x=18.0, pad_y=12.0):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    pw, ph = meta["pw"], meta["ph"]
    cx, cy = card_local_to_world(cd, ((x0+x1)/2 - pw/2) / R, ((y0+y1)/2 - ph/2) / R)
    return (cx, cy), (x1 - x0) / (2*R) + pad_x, (y1 - y0) / (2*R) + pad_y

def make_stamp(text):
    f = font(SERIF, 110*R); tw = f.getbbox(text)[2] + 60*R; th = 160*R
    c = Image.new("RGBA", (int(tw), int(th)), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([6*R, 6*R, tw-6*R, th-6*R], outline=RED+(235,), width=int(9*R))
    d.text((30*R, 12*R), text, font=f, fill=RED+(235,))
    a = np.array(c); noise = rng.random(a.shape[:2]) > .22; a[..., 3] = a[..., 3] * noise
    return cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)

CARDS = []
def add(img, cx, cy, rot, t0):
    cd = dict(img=img, c=(cx, cy), rot=rot, t0=t0)
    CARDS.append(cd)
    return cd

# Camera keyframes across 769.772s (smooth continuous TubeRise camera)
K = [
    (0.0,   750,  580, 1.08, -1.5), (10.0,  780,  590, 1.24, -1.0),
    (11.0, 1550,  580, 1.05,  1.0), (22.0, 1580,  600, 1.22,  1.2),
    (23.0, 2250,  600, 1.20,  0.0), (38.0, 2270,  610, 1.32,  0.0),
    (39.0, 1400, 1250, 1.10, -1.5), (58.0, 1430, 1270, 1.28, -1.0),
    (59.5,  800, 1450, 1.15,  1.5), (74.0,  820, 1460, 1.30,  1.5),
    (75.0, 1600, 2000, 0.72,  0.0), (118.0,1520, 2100, 1.15, -1.0),
    (119.5,2450, 1400, 1.10,  1.5), (178.0,2520, 1450, 1.26,  1.0),
    (180.0,3200, 1200, 1.05, -1.0), (258.0,3260, 1250, 1.24, -1.0),
    (260.0,3400, 2050, 1.10,  1.0), (315.0,3450, 2100, 1.28,  1.0),
    (316.5,2600, 2300, 1.08, -1.5), (385.0,2640, 2320, 1.25, -1.0),
    (386.5,3550, 2900, 1.12,  1.5), (445.0,3580, 2940, 1.28,  1.2),
    (446.5,2700, 3250, 1.08, -1.0), (540.0,2750, 3280, 1.24, -1.0),
    (541.5,4150, 2400, 1.05,  1.0), (595.0,4180, 2430, 1.22,  1.0),
    (597.0,4150, 1400, 1.12, -1.5), (660.0,4180, 1430, 1.28, -1.0),
    (662.0,3100, 2200, 0.55,  0.0), (710.0,2950, 2200, 0.44,  0.0),
    (712.0,2600, 2100, 0.42,  0.0), (760.0,2550, 2100, 0.40,  0.0),
    (762.0,2550, 2100, 0.38,  0.0), (DUR,  2550, 2100, 0.36,  0.0),
]

def cam(t):
    for i in range(len(K)-1):
        a, b = K[i], K[i+1]
        if a[0] <= t <= b[0]:
            u = ease((t-a[0])/(b[0]-a[0]))
            z = math.exp(math.log(a[3]) + (math.log(b[3])-math.log(a[3]))*u)
            return (a[1]+(b[1]-a[1])*u, a[2]+(b[2]-a[2])*u, z, a[4]+(b[4]-a[4])*u)
    return K[-1][1:]

CHI = MAP(399.4, 216.2)
SBD = MAP(31.2, 346.2)
DES = MAP(396.3, 213.6)
NYC = MAP(568.6, 208.7)

TAGS = [
    ((750, 420),   "43,000+ RESTAURANTS / 100+ COUNTRIES", 10.5, (-220, -40)),
    ((1550, 420),  "$130B SYSTEMWIDE / $25.9B REVENUE",     22.0, (-180, -40)),
    ((2250, 440),  "RAY KROC · THE LEGEND",                 30.5, (40, -40)),
    ((1400, 1080), "95% FRANCHISED RESTAURANTS",            62.5, (-160, -40)),
    (SBD,          "SAN BERNARDINO, CA · 1948",             74.5, (30, 30)),
    ((1520, 2200), "SPEEDEE SERVICE SYSTEM",                95.0, (40, -60)),
    (DES,          "DES PLAINES, IL · APRIL 1955",          140.0, (30, -50)),
    ((2500, 1250), "1.9% FEE -> 1.4% KROC / 0.5% BROTHERS", 155.0, (-140, -40)),
    ((3250, 1050), "HARRY SONNEBORN · 1956",                180.0, (40, -40)),
    ((3450, 1880), "45% LAND / 70% BUILDINGS WORLDWIDE",    295.0, (-120, -40)),
    ((2620, 2140), "84% FRANCHISED VS 15% COMPANY MARGIN",  334.0, (-160, -40)),
    ((3560, 2740), "1961 BUYOUT · $2.7 MILLION",            390.0, (40, -40)),
    ((2720, 3080), "4% / 5% ROYALTY + RENT + AD FUND",      463.0, (-120, -40)),
    ((4160, 2240), "HAMBURGER UNIVERSITY · LAB STORES",     567.0, (-140, -40)),
    ((4160, 1240), "JUNE 25, 2024 · $5 MEAL DEAL",          600.0, (-140, -40)),
    (NYC,          "STEADY PROPERTY & ROYALTY ENGINE",      668.0, (-200, 40)),
]

LINES = []
ELLS = []
ROUTE = [CHI, ((CHI[0]+SBD[0])*0.5, (CHI[1]+SBD[1])*0.5 - 120), SBD]

def to_screen(p, C):
    cx, cy, z, r = C; a = math.radians(-r)
    x, y = (p[0]-cx)*z, (p[1]-cy)*z
    return (x*math.cos(a) - y*math.sin(a) + W/2, x*math.sin(a) + y*math.cos(a) + H/2)

def world_M(C):
    cx, cy, z, r = C; a = math.radians(-r); c, s = math.cos(a)*z, math.sin(a)*z
    return np.array([[c, -s, W/2 - c*cx + s*cy], [s, c, H/2 - s*cx - c*cy]], np.float32)

def blend(frame, bgra, M):
    w = cv2.warpAffine(bgra, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = w[..., 3:4].astype(np.float32) / 255
    frame[:] = frame * (1 - a) + w[..., :3] * a

def card_M(cd, C, extra_scale=1, dy=0):
    h, w = cd["img"].shape[:2]
    rr = math.radians(cd["rot"]); k = extra_scale / R
    c, s = math.cos(rr)*k, math.sin(rr)*k
    L = np.array([[c, -s, cd["c"][0] - (c*w/2 - s*h/2)], [s, c, cd["c"][1] + dy - (s*w/2 + c*h/2)], [0, 0, 1]])
    Wm = np.vstack([world_M(C), [0, 0, 1]])
    return (Wm @ L)[:2].astype(np.float32)

def wobble_ellipse(c, rx, ry, frac, C, seed=0):
    n = int(90*frac)+2; pts = []
    for i in range(n):
        th = -2.3 + 2*math.pi*1.08*(i/89)
        jit = 1 + .04*math.sin(i*.7+seed)
        pts.append(to_screen((c[0]+rx*jit*math.cos(th), c[1]+ry*jit*math.sin(th)), C))
    return np.array(pts, np.int32)

def draw_overlays(img, t, C):
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil, "RGBA")
    z = C[2]
    for c, rx, ry, t0, du in ELLS:
        if t < t0: continue
        pts = wobble_ellipse(c, rx, ry, clamp((t-t0)/du), C, seed=t0)
        d.line([tuple(p) for p in pts], fill=RED+(240,), width=max(3, int(5*z)), joint="curve")
    for A_, B_, t0, du, kind in LINES:
        if t < t0: continue
        u = ease((t-t0)/du); a = to_screen(A_, C); b0 = to_screen(B_, C)
        b = (a[0]+(b0[0]-a[0])*u, a[1]+(b0[1]-a[1])*u + math.sin(u*math.pi)*25*z)
        d.line([a, b], fill=RED+(230,), width=max(2, int(4*z)))
        for p in (a, b): d.ellipse([p[0]-7, p[1]-7, p[0]+7, p[1]+7], fill=RED+(255,))
    if t > 119.0:
        u = clamp((t-119.0)/3.0); pts = [to_screen(p, C) for p in ROUTE]
        segs = len(pts)-1; L = u*segs
        for i in range(segs):
            if L <= i: break
            f = min(1, L-i); a, b = pts[i], pts[i+1]; b = (a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f)
            n = int(math.dist(a, b)//14)
            for k in range(0, n, 2):
                p, q = k/max(n, 1), min(1, (k+1)/max(n, 1))
                d.line([(a[0]+(b[0]-a[0])*p, a[1]+(b[1]-a[1])*p), (a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q)], fill=RED+(240,), width=5)
    fm = font(MONO, 28)
    for anchor, txt, t0, off in TAGS:
        if t < t0: continue
        life = 1 - ss((t-t0-7)/.5)
        if t > 712.0: life = max(life, ss((t-712.0)/.8))
        if life <= 0: continue
        LA = int(235*life)
        n = min(len(txt), int((t-t0)*22)); s = txt[:n]
        if n < len(txt) or (int(t*2.5) % 2 == 0 and t-t0 < 3): s += "_"
        p = to_screen(anchor, C); q = (p[0]+off[0], p[1]+off[1])
        if not (-500 < q[0] < W+100 and -100 < q[1] < H+100): continue
        tw = fm.getbbox(txt + "_")[2]
        d.line([p, (q[0], q[1]+22)], fill=RED+(LA,), width=2)
        d.ellipse([p[0]-6, p[1]-6, p[0]+6, p[1]+6], fill=RED+(LA,))
        d.rectangle([q[0]-10, q[1]-4, q[0]+tw+10, q[1]+42], fill=(14, 14, 14, LA))
        d.text((q[0], q[1]+2), s, font=fm, fill=(235, 235, 228, LA))
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

def text_center(d, y, s, f, fill):
    w = f.getbbox(s)[2]; d.text(((W-w)/2, y), s, font=f, fill=fill)

def draw_year_card(out, t, t0, t1, sub, yr):
    a = ss((t-t0)/.3) * (1-ss((t-(t1-.4))/.4))
    out *= 1 - .45*a
    fl = math.exp(-(t-t0)*5) * a
    yy, xx = np.ogrid[:H, :W]; g = np.exp(-(((xx-W/2)/700)**2 + ((yy-H/2)/400)**2))
    out += (g*fl*120)[..., None] * np.array([40, 120, 230]) / 230
    pil = Image.fromarray(cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil, "RGBA")
    al = int(255*a)
    text_center(d, 340, sub, font(MONO, 42), (220, 220, 210, al))
    text_center(d, 420, yr, font(SERIF, 185), (240, 236, 225, al))
    d.line([(560, 540), (860, 540)], fill=(200, 200, 190, al), width=2); d.line([(1060, 540), (1360, 540)], fill=(200, 200, 190, al), width=2)
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

def screen_overlays(img, t):
    out = img.astype(np.float32)
    if 82.0 < t < 85.2: return draw_year_card(out, t, 82.0, 85.2, "SAN BERNARDINO", "1948")
    if 179.0 < t < 182.2: return draw_year_card(out, t, 179.0, 182.2, "HARRY SONNEBORN", "1956")
    if 385.5 < t < 388.7: return draw_year_card(out, t, 385.5, 388.7, "THE BUYOUT", "1961")
    if 598.0 < t < 601.2: return draw_year_card(out, t, 598.0, 601.2, "$5 MEAL DEAL", "2024")
    # Thesis strike-through 30.0 - 38.5
    if 30.0 < t < 38.5:
        a = ss((t-30.0)/.5) * (1-ss((t-38.0)/.5))
        out *= 1 - .55*a
        pil = Image.fromarray(cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil, "RGBA")
        al = int(255*a); f1 = font(MONO, 50); s1 = "IN THE FOOD BUSINESS."
        n = min(len(s1), int(max(0, t-30.3)*18)); w1 = f1.getbbox(s1)[2]; x1 = (W-w1)/2
        d.text((x1, 400), s1[:n], font=f1, fill=(220, 220, 212, al))
        if t > 32.5:
            u = ease((t-32.5)/.5); d.line([(x1-10, 432), (x1-10+(w1+20)*u, 432)], fill=RED+(al,), width=6)
        if t > 34.0:
            f2 = font(SERIF, 92); s2 = "IN THE REAL ESTATE BUSINESS"; n2 = min(len(s2), int((t-34.0)*28)); w2 = f2.getbbox(s2 + ".")[2]
            d.text(((W-w2)/2, 500), s2[:n2], font=f2, fill=(242, 238, 228, al))
            if n2 == len(s2): d.text(((W-w2)/2 + f2.getbbox(s2)[2], 500), ".", font=f2, fill=RED+(al,))
        return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    if t > 762.0:
        a = ss((t-762.1)/.6); fade = 1 - ss((t-769.2)/.5)
        out *= (1 - .85*a)
        pil = Image.fromarray(cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil, "RGBA")
        f = font(SERIF, 108); text_center(d, 420, "THE BURGER IS JUST THE BAIT.", f, RED+(int(255*a),))
        text_center(d, 580, "HOW MCDONALD'S REALLY MAKES MONEY", font(MONO, 38), (220, 220, 212, int(255*a)))
        o = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
        if 762.1 < t < 762.7:
            for k in range(6):
                y = int(rng.integers(380, 620)); hh = int(rng.integers(8, 30)); sh = int(rng.integers(-60, 60))
                o[y:y+hh] = np.roll(o[y:y+hh], sh, axis=1)
        return (o * fade).astype(np.uint8)
    return np.clip(out, 0, 255).astype(np.uint8)

def build():
    add(make_card(IMG["night"], 760), 750, 580, -3, 0.2)
    c_g1 = add(make_card(IMG["global1"], 720), 1550, 580, 3, 9.5)
    c_ny = add(make_card(IMG["nyse"], 680), 2250, 600, -2, 21.5)
    add(make_card(IMG["kroc"], 560), 2750, 580, 4, 29.5)
    add(make_card(IMG["fran"], 680), 1400, 1250, -3, 58.0)
    add(make_card(IMG["burger"], 580), 800, 1450, 4, 42.0)
    add(make_card(IMG["sbd1"], 680), 1520, 2100, -3, 73.0)
    add(make_card(IMG["speedee"], 640), 1900, 2400, 3, 92.0)
    add(make_card(IMG["despl"], 700), 2450, 1400, -2, 138.0)
    p_trap, m_trap = make_paper_tracked([("1955 ROYALTY SPLIT", 30), ("", 18), ("1.9% TOTAL FEE", 26), ("0.5% BROTHERS", 26), ("1.4% RAY KROC", 26)], 540, 440)
    c_trap = add(p_trap, 2850, 1520, 2, 154.0)
    add(make_card(IMG["chi1"], 720), 3220, 1200, -3, 178.0)
    add(make_card(IMG["hwy1"], 680), 3420, 2050, 3, 258.0)
    add(make_card(IMG["wallst"], 620), 3750, 1450, -4, 224.0)
    p_marg, m_marg = make_paper_tracked([("2024 FORM 10-K", 30), ("", 18), ("84% FRANCHISED", 28), ("15% COMPANY-OWNED", 28)], 540, 400)
    c_marg = add(p_marg, 2600, 2300, -2, 316.0)
    add(make_card(IMG["buyout"], 680), 3550, 2900, 3, 386.0)
    p_buy, m_buy = make_paper_tracked([("1961 BUYOUT", 30), ("", 18), ("$2.7M PRICE", 26), ("0.5% ENDED", 26)], 500, 380)
    c_buy = add(p_buy, 4050, 3050, -3, 405.0)
    add(make_card(IMG["bigmac"], 680), 2700, 3250, -2, 446.0)
    add(make_card(IMG["hambu"], 720), 4150, 2400, 3, 540.0)
    add(make_card(IMG["coke"], 680), 4150, 1400, -2, 597.0)
    add(make_card(IMG["hwy2"], 680), 1950, 3100, 2, 650.0)

    LINES.extend([
        (card_anchor(c_g1, 0.45, 0), card_anchor(c_ny, -0.45, 0), 22.0, 0.8, "string"),
        (CHI, SBD, 74.0, 1.0, "string"),
        (CHI, DES, 139.0, 0.8, "string"),
        (card_anchor(c_trap, 0.45, 0), card_anchor(c_marg, 0, -0.45), 318.0, 1.0, "string"),
    ])
    c_pt1, rx1, ry1 = text_circle_world(c_trap, m_trap, 4, 22, 12)
    ELLS.append((c_pt1, rx1, ry1, 160.0, 0.5))
    c_pt2, rx2, ry2 = text_circle_world(c_marg, m_marg, 2, 22, 12)
    ELLS.append((c_pt2, rx2, ry2, 334.0, 0.5))
    c_pt3, rx3, ry3 = text_circle_world(c_buy, m_buy, 3, 22, 12)
    ELLS.append((c_pt3, rx3, ry3, 412.0, 0.5))
    return make_stamp("NO ROYALTIES")

def render(frames, out):
    bg = build_bg(); stamp = build()
    yy, xx = np.ogrid[:H, :W]; vig = 1 - .45*np.clip(((xx-W/2)/(W*.62))**2 + ((yy-H/2)/(H*.62))**2, 0, 1)
    vig = vig[..., None].astype(np.float32)
    grains = [rng.normal(0, 7, (H, W, 1)).astype(np.float32) for _ in range(6)]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in frames:
        t = fi / FPS; C = list(cam(t))
        for st in (168.0, 412.5):
            if st < t < st+.35:
                k = (1-(t-st)/.35)*14; C[0] += k*math.sin(t*90)/C[2]; C[1] += k*math.cos(t*77)/C[2]
        frame = cv2.warpAffine(bg, world_M(C), (W, H), flags=cv2.INTER_LINEAR, borderValue=(38, 38, 24)).astype(np.float32)
        for cd in CARDS:
            if t < cd["t0"]: continue
            u = (t - cd["t0"]) / .45
            sc = 1.12 - .12*backout(u); dy = -60*(1-ease(u))
            p = to_screen(cd["c"], C); r = max(cd["img"].shape[:2]) / R * C[2]
            if p[0]+r < 0 or p[0]-r > W or p[1]+r < 0 or p[1]-r > H: continue
            im = cd["img"]
            if u < 1:
                im = im.copy(); im[..., 3] = (im[..., 3] * ss(u*1.6)).astype(np.uint8)
            blend(frame, im, card_M(dict(cd, img=im), C, sc, dy))
        if t > 412.5:
            u = (t-412.5)/.2; sc = 1.6 - .6*backout(u, 2.2)
            sd = dict(img=stamp, c=(3880, 3160), rot=-10)
            blend(frame, stamp, card_M(sd, C, sc))
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        frame = draw_overlays(frame, t, C)
        frame = screen_overlays(frame, t)
        f = frame.astype(np.float32)
        if 412.5 < t < 412.7:
            f[..., 2] = np.roll(f[..., 2], 10, axis=1); f[..., 0] = np.roll(f[..., 0], -10, axis=1)
        f = f * vig + grains[fi % 6]
        if t < .5: f *= t/.5
        ff.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        ts = [float(x) for x in sys.argv[2].split(",")]
        for t in ts:
            render([int(t*FPS)], f"st_{int(t)}.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"st_{int(t)}.mp4", "-frames:v", "1", f"st_{int(t)}.jpg"], check=True)
    else:
        render(range(int(sys.argv[2]), int(sys.argv[3])), sys.argv[4])
