import numpy as np, cv2, math, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 30
F0, F1 = 12750, 13260
T0, T1 = F0 / FPS, F1 / FPS
S2 = T0 + 4.5
IMPACT = T0 + 9.0
MONO = str(BASE / "fonts" / "mono.ttf")
SERIF = str(BASE / "fonts" / "serif.ttf")
INK = (52, 38, 26); PAPER = (226, 208, 172); MID = (150, 124, 92); DARK = (88, 66, 46); RED = (178, 40, 32)
rng = np.random.default_rng(7)

def F(p, s): return ImageFont.truetype(p, int(s))
def cl(x, a=0, b=1): return max(a, min(b, x))
def ease(x): x = cl(x); return x*x*(3-2*x)
def J(t, k, a=2.0):
    q = int(t*12); r = np.random.default_rng(q*97 + k); return r.uniform(-a, a)

def wline(d, pts, t, k, fill=INK, w=5):
    pts = [(x+J(t, k+i), y+J(t, k+i+50)) for i, (x, y) in enumerate(pts)]
    d.line(pts, fill=fill, width=w, joint="curve")

def wpoly(d, pts, t, k, fill, outline=INK, w=4):
    pts = [(x+J(t, k+i, 1.5), y+J(t, k+i+50, 1.5)) for i, (x, y) in enumerate(pts)]
    d.polygon(pts, fill=fill); d.line(pts+[pts[0]], fill=outline, width=w)

BLVD_Y = 640
PATH = [(450, BLVD_Y), (980, BLVD_Y), (1380, BLVD_Y), (1380, 450)]
def map_scene(t):
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=(214, 195, 158), width=1)
    for x0 in range(80, W, 300):
        for y0 in (180, 380):
            if 1280 < x0+130 < 1480: continue
            wpoly(d, [(x0, y0), (x0+220, y0), (x0+220, y0+150), (x0, y0+150)], t, x0+y0, (205, 184, 146), DARK, 3)
    wline(d, [(0, BLVD_Y), (W, BLVD_Y)], t, 10, INK, 34); d.line([(0, BLVD_Y), (W, BLVD_Y)], fill=PAPER, width=24)
    wline(d, [(1380, BLVD_Y), (1380, 120)], t, 20, INK, 30); d.line([(1380, BLVD_Y-14), (1380, 120)], fill=PAPER, width=20)
    f = F(MONO, 26)
    d.text((620, BLVD_Y+30), "E STREET · SAN BERNARDINO", font=f, fill=INK)
    d.text((70, 60), "SAN BERNARDINO  ·  1961", font=F(SERIF, 54), fill=INK)
    d.rectangle([380, 520, 520, 600], fill=DARK, outline=INK, width=3)
    d.text((385, 470), "THE BIG M", font=f, fill=INK)
    u = ease((t-T0-0.5)/2.2)
    segs = [math.dist(PATH[i], PATH[i+1]) for i in range(3)]; L = u*sum(segs); pos = PATH[0]; trail = [PATH[0]]
    for i, s in enumerate(segs):
        if L <= s:
            a, b = PATH[i], PATH[i+1]; pos = (a[0]+(b[0]-a[0])*L/s, a[1]+(b[1]-a[1])*L/s); trail.append(pos); break
        L -= s; trail.append(PATH[i+1]); pos = PATH[i+1]
    for i in range(len(trail)-1):
        a, b = trail[i], trail[i+1]; n = int(math.dist(a, b)//22)
        for k in range(0, n, 2):
            p, q = k/max(n, 1), (k+1)/max(n, 1)
            d.line([(a[0]+(b[0]-a[0])*p, a[1]+(b[1]-a[1])*p), (a[0]+(b[0]-a[0])*q, a[1]+(b[1]-a[1])*q)], fill=RED, width=7)
    d.rounded_rectangle([pos[0]-22, pos[1]-14, pos[0]+22, pos[1]+14], 6, fill=INK)
    if t > T0+2.4:
        u2 = cl((t-T0-2.4)/.6); pts = []
        for i in range(int(60*u2)+2):
            th = -1.6 + 2*math.pi*1.05*i/60; pts.append((1380+120*math.cos(th)+J(t, i, 2), 450+90*math.sin(th)+J(t, i+9, 2)))
        d.line(pts, fill=RED, width=7)
        d.text((1040, 320), "KROC OPENS DOWN THE STREET"[:int((t-T0-2.4)*26)], font=F(MONO, 28), fill=RED)
    return im

def street(t):
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    lt = t - S2
    for i in range(0, 520, 8): d.rectangle([0, i, W, i+8], fill=tuple(int(c*(0.92+0.08*i/520)) for c in PAPER))
    # Drive-in silhouette & arches
    wpoly(d, [(580, 440), (1340, 440), (1380, 760), (540, 760)], t, 400, (196, 174, 138), INK, 4)
    d.rectangle([0, 760, W, 820], fill=(170, 146, 110)); d.line([(0, 820), (W, 820)], fill=INK, width=5)
    d.rectangle([0, 820, W, H], fill=(196, 176, 140))
    # Golden arches lines
    for ax in (760, 1020):
        pts = [(ax + x, 760 - 380*math.sin(math.pi*x/220)) for x in range(0, 221, 20)]
        wline(d, pts, t, ax, RED, 16)
    d.text((780, 520), "THE BIG M", font=F(SERIF, 62), fill=INK)
    # 1961 car passing
    cx = 2200 - 1600*ease(lt/4.0)
    wpoly(d, [(cx-180, 780), (cx+180, 780), (cx+150, 710), (cx-140, 710)], t, 300, DARK)
    for wx in (cx-110, cx+110): d.ellipse([wx-38, 765, wx+38, 841], fill=INK)
    return im

def intertitle(t):
    im = Image.new("RGB", (W, H), (18, 14, 10)); d = ImageDraw.Draw(im)
    d.rectangle([180, 140, W-180, H-140], outline=(200, 180, 140), width=4)
    d.rectangle([200, 160, W-200, H-160], outline=(200, 180, 140), width=1)
    for (x, y) in ((200, 160), (W-200, 160), (200, H-160), (W-200, H-160)): d.ellipse([x-12, y-12, x+12, y+12], fill=RED)
    for s, y, ff in (("The brothers lost the name.", 350, F(SERIF, 88)), ("The man who understood real estate won it.", 520, F(SERIF, 64))):
        w = ff.getbbox(s)[2]; d.text(((W-w)/2, y), s, font=ff, fill=(232, 218, 190))
    d.line([(W/2-160, 470), (W/2+160, 470)], fill=RED, width=4)
    return im

yy, xx = np.ogrid[:H, :W]
VIG = (1 - .62*np.clip(((xx-W/2)/(W*.58))**2 + ((yy-H/2)/(H*.58))**2, 0, 1))[..., None].astype(np.float32)
def film(img, t, fi):
    a = np.asarray(img).astype(np.float32)
    g = a.mean(axis=2, keepdims=True); sep = np.concatenate([g*1.07, g*.95, g*.78], 2)
    redmask = ((a[..., 0] > a[..., 1]*1.6) & (a[..., 0] > 120))[..., None]
    a = np.where(redmask, a, sep*.85 + a*.15)
    r = np.random.default_rng(fi)
    a *= 0.93 + 0.07*r.random()
    a = a*VIG + r.normal(0, 13, (H, W, 1))
    out = np.clip(a, 0, 255).astype(np.uint8)
    for _ in range(r.integers(0, 3)):
        x = int(r.integers(0, W)); cv2.line(out, (x, 0), (x+int(r.integers(-20, 20)), H), (235, 225, 200) if r.random() < .6 else (40, 30, 20), 1)
    for _ in range(r.integers(2, 8)):
        cv2.circle(out, (int(r.integers(0, W)), int(r.integers(0, H))), int(r.integers(1, 4)), (25, 18, 12), -1)
    M = np.float32([[1, 0, r.normal(0, 1.5)], [0, 1, r.normal(0, 2.0)]])
    return cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REFLECT)

def frame(fi):
    t = fi / FPS
    tq = math.floor(t*12)/12 if abs(t - IMPACT) > 0.25 else t
    if t < S2: img = map_scene(tq)
    elif t < T0 + 11.5: img = street(tq)
    else: img = intertitle(tq)
    out = film(img, t, fi)
    st = t - IMPACT
    if 0 <= st < .25:
        k = 1 - st/.25; out = np.clip(out.astype(np.float32) + 230*k, 0, 255).astype(np.uint8)
        out = np.roll(out, int(16*k), axis=0)
    def iris(o, r):
        m = ((xx-W/2)**2 + (yy-H/2)**2 <= r*r).astype(np.float32)[..., None]
        m = cv2.GaussianBlur(m, (0, 0), 6)[..., None] if m.ndim == 3 else m
        return (o*m).astype(np.uint8)
    full = math.hypot(W/2, H/2)
    if t < T0 + .6: out = iris(out, full*ease((t-T0)/.6))
    if S2-.25 < t < S2: out = iris(out, full*(1-ease((t-(S2-.25))/.25)))
    if S2 <= t < S2+.3: out = iris(out, full*ease((t-S2)/.3))
    if t > T1 - .45: out = iris(out, full*(1-ease((t-(T1-.45))/.45)))
    return cv2.cvtColor(out, cv2.COLOR_RGB2BGR)

if __name__ == "__main__":
    import sys
    if sys.argv[1] == "stills":
        for s in sys.argv[2].split(","):
            cv2.imwrite(f"v_{s}.jpg", frame(int(float(s)*FPS)))
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "vintage.mp4"], stdin=subprocess.PIPE)
        for fi in range(F0, F1): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait()
