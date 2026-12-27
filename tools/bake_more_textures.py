# The house's extra surfaces: wallpapers, stone, tiles, garden floors, more pictures. python3 tools/bake_more_textures.py [name ...]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bake_textures import *; from bake_textures import Canvas_
from PIL import ImageDraw; from scipy.spatial import cKDTree
def mask(name, r, g=None, b=None, size=None, q=88): z = np.zeros_like(r); a = np.stack([r, z if g is None else g, z if b is None else b], -1); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im = im.resize(size, Image.LANCZOS) if size else im; im.save(f'{OUT}/{name}.jpg', quality=q, subsampling=0); print(name, im.size, os.path.getsize(f'{OUT}/{name}.jpg') // 1024, 'KB')
def do_marble(): # soft grey clouds and long wandering veins
    S = 1024; X, Y = grid(S, S); c = fbm(S, S, 3, 901) * .6 + fbm(S, S, 9, 902) * .25; v = np.zeros((S, S))
    for i, (f, w, a) in enumerate(((2, .020, .55), (3, .010, .34), (5, .006, .26))): n = fbm(S, S, f, 910 + i, 1.0, 1.15) + fbm(S, S, f * 5, 920 + i) * .12 + np.sin((X + Y * 2) * 6.283) * .5; d = np.abs(n - .15 * i) / (np.hypot(*np.gradient(n)) * S * .5 + .35); th = ss(-.6, 1.4, fbm(S, S, 4, 930 + i)); v = np.maximum(v, a * np.exp(-(d / (w * (1 + 2.2 * th))) ** 1.1) * (.35 + .65 * th))
    save('marble', .93 + c * .035 - v, c * 0 + noise(S, S, .05, 60, 60, 1, 940), .5, (768, 768))
def do_terrazzo(): # chips of stone, cut flat
    S = 1024; g = R(950); K = 2; L = [Image.new('L', (S * K, S * K), 0) for _ in range(3)]; D_ = [ImageDraw.Draw(l) for l in L]; P = []
    for i in range(5200):
        x, y = g.random(2) * S; r = g.choice([5, 9, 15, 24], p=[.42, .33, .18, .07]) * g.uniform(.7, 1.25)
        if P and min(((x - a + S / 2) % S - S / 2) ** 2 + ((y - b + S / 2) % S - S / 2) ** 2 - (r + c + 2) ** 2 for a, b, c in P[-900:]) < 0: continue
        P.append((x, y, r)); n = g.integers(5, 8); a = np.sort(g.random(n)) * 6.283; q = r * g.uniform(.75, 1.15, n); k = g.choice(3)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S): D_[k].polygon([((x + ox + np.cos(t) * u) * K, (y + oy + np.sin(t) * u) * K) for t, u in zip(a, q)], fill=int(g.uniform(150, 255)))
    mask('terrazzo_m', *[np.asarray(l.resize((S, S), Image.LANCZOS)) / 255. for l in L], size=(768, 768))
def tiles(name, D, id_, w, S, seed, lip=9., wav=.5, tone=.05): # D: distance in pixels to the nearest joint
    g = R(seed); t = g.standard_normal(4096)[id_ % 4096]; H = ss(w * .3, w + lip, D) * 5 + noise(S, S, wav, 7, 7, 1, seed + 1) + noise(S, S, wav * .3, 22, 22, 1, seed + 2); a = ss(w * .5, w * .95, D); save(name, np.where(D < w, .06 * D / w, .10 + a * (.40 + t * tone + noise(S, S, .012, 9, 9, 1, seed + 3))), H, .8)
def do_hex(): # six sided tile. 7 across, 4 rows of the pair
    S = 1024; n, m = 7, 4; X, Y = grid(S, S); u = X * n; v = Y * m; sx, sy = S / n, S / m; r3 = sy / 2; P = []
    for j in range(-1, m * 2 + 2):
        for i in range(-1, n + 2): P.append(((i + (j % 2) * .5) * sx, j * r3, (i % n) + (j % (2 * m)) * 31))
    P = np.array(P); q = cKDTree(P[:, :2]); d, k = q.query(np.stack([X.ravel() * S, Y.ravel() * S], 1), 2, workers=4); a, b = P[k[:, 0], :2], P[k[:, 1], :2]; x = np.stack([X.ravel() * S, Y.ravel() * S], 1); D = ((x - (a + b) / 2) * (a - b)).sum(1) / np.linalg.norm(a - b, axis=1); tiles('hex', D.reshape(S, S), P[k[:, 0], 2].astype(int).reshape(S, S), 3.6, S, 960)
def do_penny(): # little round tiles
    S = 1024; n, m = 14, 8; X, Y = grid(S, S); P = [((i + (j % 2) * .5) * S / n, j * S / m / 2, (i % n) + (j % (2 * m)) * 37) for j in range(-1, 2 * m + 2) for i in range(-1, n + 2)]; P = np.array(P); d, k = cKDTree(P[:, :2]).query(np.stack([X.ravel() * S, Y.ravel() * S], 1), 1, workers=4); r = S / n * .462; tiles('penny', np.clip(r - d, 0, 99).reshape(S, S) + 1.5, P[k, 2].astype(int).reshape(S, S), 4.5, S, 970, 14.)
def do_stack(): # slim upright tiles in a straight stack
    S = 1024; n, m = 12, 4; X, Y = grid(S, S); u, v = X * n, Y * m; fu, fv = np.abs(u - np.floor(u) - .5), np.abs(v - np.floor(v) - .5); D = np.minimum((.5 - fu) * S / n, (.5 - fv) * S / m); tiles('stack', D, (np.floor(u) + np.floor(v) * 41).astype(int), 2.6, S, 980, 7.)
def do_square(): # big square floor tiles, and which of them take the second color
    S = 1024; n = 4; X, Y = grid(S, S); u, v = X * n, Y * n; fu, fv = np.abs(u - np.floor(u) - .5), np.abs(v - np.floor(v) - .5); D = np.minimum((.5 - fu), (.5 - fv)) * S / n; tiles('square', D, (np.floor(u) + np.floor(v) * 41).astype(int), 2.4, S, 990, 5., .7, .035); mask('checker_m', ((np.floor(u) + np.floor(v)) % 2) * ss(1.6, 3., D), size=(512, 512))
def do_flag(): # garden flagstones
    S = 1024; g = R(1000); P = g.random((26, 2)) * S; 
    for _ in range(6): Q = np.concatenate([P + [a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); G_ = np.stack(np.meshgrid(np.arange(0, S, 8), np.arange(0, S, 8)), -1).reshape(-1, 2); k = cKDTree(Q).query(G_)[1]; off = k // 26; bs = np.array([[a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); P = np.stack([(G_[k % 26 == i] - bs[off[k % 26 == i]]).mean(0) if (k % 26 == i).any() else P[i] for i in range(26)])
    Q = np.concatenate([P + [a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); X, Y = np.meshgrid(np.arange(S), np.arange(S)); x = np.stack([(X + noise(S, S, 5, 8, 8, 1, 1001)).ravel(), (Y + noise(S, S, 5, 8, 8, 1, 1002)).ravel()], 1); d, k = cKDTree(Q).query(x, 2, workers=4); a, b = Q[k[:, 0]], Q[k[:, 1]]; D = (((x - (a + b) / 2) * (a - b)).sum(1) / np.linalg.norm(a - b, axis=1)).reshape(S, S); t = g.standard_normal(26)[(k[:, 0] % 26)].reshape(S, S); s = fbm(S, S, 6, 1003); s2 = fbm(S, S, 24, 1004); save('flag', np.where(D < 9, .02 + .008 * D + noise(S, S, .01, 90, 90, 1, 5), .14 + ss(9, 13, D) * (.36 + t * .075 + s * .06 + s2 * .035)), ss(6, 17, D) * 9 + s * 2.4 + s2 * 1.0, .75)
def do_lawn(): # mown grass from above
    S = 1024; g = R(1010); H = np.zeros((S, S)); T = np.zeros((S, S))
    for i in range(30000):
        x, y = g.random(2) * S; a = g.uniform(0, 6.283); L = g.uniform(9, 22); n = int(L); t = np.linspace(0, 1, n); px = (x + np.cos(a) * L * t + 3 * t * t * np.sin(a * 3)).astype(int) % S; py = (y + np.sin(a) * L * t).astype(int) % S; h = i / 30000 + t * .25
        for ox, oy in ((0, 0), (1, 0), (0, 1)): qx, qy = (px + ox) % S, (py + oy) % S; o = h > H[qy, qx]; H[qy[o], qx[o]] = h[o]; T[qy[o], qx[o]] = (.28 + .42 * i / 30000 + g.normal() * .07 + t[o] * .12)
    save('lawn', np.clip(T + fbm(S, S, 4, 1011) * .04, 0, 1), nd.gaussian_filter(H, .7, mode='wrap') * 5, .8)
def do_gravel():
    S = 768; g = R(1020); P = g.random((2600, 2)) * S; Q = np.concatenate([P + [a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); X, Y = np.meshgrid(np.arange(S), np.arange(S)); d, k = cKDTree(Q).query(np.stack([X.ravel(), Y.ravel()], 1), 2, workers=4); e = np.clip((d[:, 1] - d[:, 0]) / 7, 0, 1).reshape(S, S); t = g.standard_normal(2600)[k[:, 0] % 2600].reshape(S, S); save('gravel', .12 + e ** .6 * (.40 + t * .10), np.sqrt(e) * 6 + noise(S, S, .3, 90, 90, 1, 1021), .9)
def do_deck():
    S = 1024; n = 7; X, Y = grid(S, S); v = Y * n; i = np.floor(v).astype(int); f = v - i; g = R(1030); T = np.zeros((S, S)); H = np.zeros((S, S)); sh = [woodsheet(384, 2048, 1031 + k * 7, 6 + k) for k in range(3)]
    for r in range(n): rows = np.where(i[:, 0] == r)[0]; a, f1, f2, p, fig = sh[r % 3]; oy = int(g.integers(0, 220)); ox = int(g.integers(0, 1000)); sl = np.ix_(oy + np.linspace(0, 140, len(rows)).astype(int), np.arange(ox, ox + S)); T[rows] = .52 - (a[sl] - .5) * .16 + f1[sl] * .05 + f2[sl] * .03 - p[sl] * .12 + g.normal() * .05; H[rows] = f1[sl] * .5 - p[sl] - a[sl] * .5
    e = np.minimum(f, 1 - f) * S / n; k = ss(2, 5, e); save('deck', np.where(k < .3, .05, T * (.5 + .5 * k)), H * .9 + ss(1, 9, e) * 6, .7)
# ---- wallpapers: which paint goes where, in three colors
class Paper:
    def __init__(s, S=1024, K=2): s.S = S; s.K = K; s.L = [Image.new('L', (S * K, S * K), 0) for _ in range(3)]; s.D = [ImageDraw.Draw(l) for l in s.L]
    def poly(s, P, c, v=255): 
        P = np.asarray(P, float); a = P.min(0); b = P.max(0)
        for ox in (-s.S, 0, s.S):
            for oy in (-s.S, 0, s.S):
                if b[0] + ox < 0 or a[0] + ox > s.S or b[1] + oy < 0 or a[1] + oy > s.S: continue
                q = [((x + ox) * s.K, (y + oy) * s.K) for x, y in P]
                for j in range(3): s.D[j].polygon(q, fill=v if j == c else 0)
    def line(s, P, w, c, v=255): P = np.asarray(P, float); d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], -1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; w = np.broadcast_to(np.asarray(w, float) / 2, len(P))[:, None]; s.poly(np.r_[P + n * w, (P - n * w)[::-1]], c, v)
    def leaf(s, x, y, a, l, w, c, v=255, cv=.3, vein=True):
        t = np.linspace(0, 1, 16); b = a + cv * t; mx, my = x + np.cos(b) * l * t, y + np.sin(b) * l * t; q = np.sin(np.pi * t ** .75) ** .9 * w / 2; s.poly(np.r_[np.c_[mx - np.sin(b) * q, my + np.cos(b) * q], np.c_[mx + np.sin(b) * q, my - np.cos(b) * q][::-1]], c, v)
        if vein: s.line(np.c_[mx, my][1:14], 1.3, 9)
    def flower(s, x, y, r, n, c, a=0, v=255, cc=1, wd=.8): 
        for i in range(n): b = a + i * 2 * np.pi / n; t = np.linspace(0, 1, 14); q = np.sin(np.pi * t ** 1.5) ** .75 * r * wd / 2; s.poly(np.r_[np.c_[x + np.cos(b) * r * t - np.sin(b) * q, y + np.sin(b) * r * t + np.cos(b) * q], np.c_[x + np.cos(b) * r * t + np.sin(b) * q, y + np.sin(b) * r * t - np.cos(b) * q][::-1]], c, v if i % 2 else int(v * .86))
        th = np.linspace(0, 6.283, 18); s.poly(np.c_[x + np.cos(th) * r * .22, y + np.sin(th) * r * .22], cc)
    def save(s, name, seed, worn=.10): a = [np.asarray(l.resize((s.S, s.S), Image.LANCZOS)) / 255. for l in s.L]; f = 1 - worn * np.clip(fbm(s.S, s.S, 30, seed) * .5 + .4, 0, 1.2); mask(name, *[q * f for q in a])
def do_wp_vine(): # leafy stems climbing in a slow wave
    p = Paper(); g = R(1101)
    for k in range(3):
        t = np.linspace(0, 1, 160); x0 = 1024 * (k + .5) / 3; ph = k * 2.1; X = x0 + 62 * np.sin(t * 6.283 + ph) + 18 * np.sin(t * 12.566 + ph); Y = 1024 * t; p.line(np.c_[X, Y], 5, 1)
        for i in range(4, 156, 6): s = 1 if (i // 6) % 2 else -1; a = np.arctan2(Y[i + 1] - Y[i - 1], X[i + 1] - X[i - 1]) + np.pi; L = g.uniform(62, 92); p.leaf(X[i], Y[i], a + s * 1.0, L, L * .46, 0, int(g.uniform(200, 255)), s * -.35)
        for i in range(16, 150, 27): s = 1 if (i // 27) % 2 else -1; a = np.arctan2(Y[i + 1] - Y[i - 1], X[i + 1] - X[i - 1]) + np.pi; q = np.linspace(0, 1, 12); bx, by = X[i] + np.cos(a + s * (1.4 - .5 * q)) * 88 * q, Y[i] + np.sin(a + s * (1.4 - .5 * q)) * 88 * q; p.line(np.c_[bx, by], 3, 1); p.flower(bx[-1], by[-1], 24, 5, 2, g.uniform(0, 6), cc=1)
    p.save('wp_vine_m', 1102)
def do_wp_ditsy(): # a scatter of small flowers
    p = Paper(); g = R(1111); P = []
    while len(P) < 74:
        q = g.random(2) * 1024
        if all(np.hypot(*((q - o + 512) % 1024 - 512)) > 104 for o in P) or g.random() < .0015: P.append(q)
    for i, (x, y) in enumerate(P):
        a = g.uniform(0, 6.283); r = [30, 23, 17][i % 3]; q = np.linspace(0, 1, 10); L = r * 2.1; p.line(np.c_[x + np.cos(a + q * .7) * L * q, y + np.sin(a + q * .7) * L * q], 3, 1)
        for k in (.4, .7): p.leaf(x + np.cos(a + k * .7) * L * k, y + np.sin(a + k * .7) * L * k, a + (1 if k < .5 else -1), 24, 11, 1, 235, .2, False)
        p.flower(x, y, r, 5 if i % 2 else 6, 0 if i % 3 else 2, a, cc=1)
    p.save('wp_ditsy_m', 1112)
def do_wp_branch(): # blossom boughs, wide apart
    p = Paper(); g = R(1121)
    def bough(P, w, d): 
        P = np.array(P); t = np.linspace(0, 1, len(P)); p.line(P, w * (1 - .75 * t), 1, 235)
        for i in range(3, len(P) - 1, 4): 
            a = np.arctan2(*(P[i] - P[i - 1])[::-1]); s = 1 if g.random() < .5 else -1
            if d and g.random() < .36: L = g.uniform(110, 220); q = np.linspace(0, 1, 18); b = a + s * (.9 - .7 * q); bough(np.c_[P[i, 0] + np.cumsum(np.cos(b)) * L / 18, P[i, 1] + np.cumsum(np.sin(b)) * L / 18], w * .5, d - 1)
            k = g.random()
            if k < .42: p.leaf(*P[i], a + s * g.uniform(.6, 1.2), g.uniform(34, 56), 17, 0, int(g.uniform(190, 255)), -s * .3)
            elif k < .72: c = P[i] + A2(a + s * 1.3) * 20; p.flower(*c, g.uniform(19, 28), 5, 2, g.uniform(0, 6), cc=1, wd=1.0)
            else: c = P[i] + A2(a + s * 1.2) * 15; th = np.linspace(0, 6.283, 14); p.poly(np.c_[c[0] + np.cos(th) * 7, c[1] + np.sin(th) * 9], 2)
    A2 = lambda a: np.array([np.cos(a), np.sin(a)])
    for x, y, a in ((60, 1010, -1.2), (560, 760, -1.95), (330, 420, -.75), (880, 330, -1.8), (700, 1000, -.9), (120, 560, -1.3), (1000, 700, -2.2)): q = np.linspace(0, 1, 60); b = a + .8 * np.sin(q * 5 + x) * .7; bough(np.c_[x + np.cumsum(np.cos(b)) * 9.2, y + np.cumsum(np.sin(b)) * 9.2], 13, 2)
    p.save('wp_branch_m', 1122)
def do_wp_block(): # a hand block print of fans and buds
    p = Paper(); n = 5; s = 1024 / n
    for j in range(n * 2):
        for i in range(n):
            x, y = (i + (j % 2) * .5) * s, (j + .9) * s / 2
            for k in range(7): a = -np.pi / 2 + (k - 3) * .40; p.leaf(x, y, a, s * .40, s * .105, 0 if k % 2 else 2, 245, 0, False)
            th = np.linspace(0, 6.283, 20); p.poly(np.c_[x + np.cos(th) * s * .052, y + np.sin(th) * s * .052], 1); [p.leaf(x, y + 4, np.pi / 2 + q, s * .17, s * .07, 1, 235, 0, False) for q in (-.7, 0, .7)]
    p.save('wp_block_m', 1132, .22)
def do_wp_trellis():
    p = Paper(); n = 5; s = 1024 / n; q = np.linspace(0, 1, 40)
    for i in range(n):
        for j in range(n):
            x, y = i * s, j * s
            for sg in (1, -1): p.line(np.c_[x + sg * s * .5 * (.5 - .5 * np.cos(q * np.pi)) + sg * 5 * np.sin(q * 6.283), y + q * s * .5], 7, 0); p.line(np.c_[x + sg * s * .5 * (.5 + .5 * np.cos(q * np.pi)) - sg * 5 * np.sin(q * 6.283), y + s * .5 + q * s * .5], 7, 0)
    for i in range(n):
        for j in range(n): p.flower(i * s, j * s, 19, 4, 2, np.pi / 4, cc=1); p.flower((i + .5) * s, (j + .5) * s, 19, 4, 2, 0, cc=1); p.flower(i * s, (j + .5) * s, 15, 6, 1, 0, 200, 2)
    p.save('wp_trellis_m', 1142)
def do_wp_fern(): # upright fronds
    p = Paper(); g = R(1151); n = 4
    for i in range(n):
        for j in range(2):
            x, y = (i + .5) * 1024 / n + (8 if j else -8), (j + (i % 2) * .5 + .95) * 512; L = 440; t = np.linspace(0, 1, 40); X, Y = x + 26 * np.sin(t * 2.4 + i) * (1 if i % 2 else -1), y - L * t; p.line(np.c_[X, Y], 4.5 * (1.1 - t), 1)
            for k in range(2, 39, 2): t0 = k / 40; [p.leaf(X[k], Y[k], -np.pi / 2 + s * (1.15 - .45 * t0), 112 * np.sin(np.pi * (t0 * .84 + .12)) ** .85, 12, 0 if j == i % 2 else 2, 245, -s * .3, False) for s in (1, -1)]
    p.save('wp_fern_m', 1152)
def do_wp_brush(): # loose painted strokes
    S = 1024; g = R(1161); a = np.zeros((S, S)); b = np.zeros((S, S)); Y, X = np.mgrid[0:S, 0:S]
    for j in range(8):
        for i in range(9): x, y = (i + (j % 2) * .5) * S / 9 + g.normal() * 7, (j + .5) * S / 8 + g.normal() * 7; dx = (X - x + S / 2) % S - S / 2; dy = (Y - y + S / 2) % S - S / 2; r = g.normal() * .15; u = dx * np.cos(r) + dy * np.sin(r); v = -dx * np.sin(r) + dy * np.cos(r); L, W = 48, 11; w = W * (1 - .35 * (v / L)); m = ss(1.1, .85, np.abs(v) / L) * ss(1.15, .9, np.abs(u) / w); br = .55 + .45 * ss(-.8, .4, noise(S, S, 1, 260, 7, 1, 1170 + j) - np.clip(v / L, 0, 1) * 1.2); t = m * br; (a if (i + j) % 3 else b)[...] = np.maximum(a if (i + j) % 3 else b, t)
    mask('wp_brush_m', a, b * 0, b)
def do_gingham(): S = 512; n = 8; X, Y = grid(S, S); f = lambda v: ((np.floor(v * n * 2) % 2)); a = f(X); b = f(Y); w = .92 + .08 * np.sign(np.sin((X + Y) * S * .8)); mask('gingham_m', np.clip((a + b) * .5, 0, 1) * w)
def do_dots(): S = 512; X, Y = grid(S, S); n = 6; d = np.minimum(np.hypot((X * n) % 1 - .5, (Y * n) % 1 - .5), np.hypot((X * n + .5) % 1 - .5, (Y * n + .5) % 1 - .5)); mask('dots_m', ss(.165, .145, d))
# ---- pictures for the walls
def do_art_peonies(): # a loose bunch in a jug
    c = Canvas_(640, 860, '#cfc9ba', 1201); c.band(-10, 870, ['#d9d2c3', '#c9c4b4', '#d6ccba'], 420, 200, 48, .2, .7); c.band(640, 870, ['#b99b7c', '#c9ad8d', '#a98a6d'], 260, 200, 30, 0, .85)
    for i in range(240): t = c.g.random(); c.stroke(320 + c.g.normal() * 52, 560 + 190 * t, 70, 16, 1.5 + c.g.normal() * .1, ['#7f97a0', '#9fb2b6', '#c9d2d0', '#6b838d'][int(np.clip((c.g.normal() * .6 + 1.4), 0, 3))], .8)
    for i in range(260): a = c.g.uniform(0, 6.283); q = np.sqrt(c.g.random()); c.stroke(320 + np.cos(a) * 215 * q, 350 + np.sin(a) * 200 * q, 70, 15, a + c.g.normal() * .4, ['#5f7650', '#7c8f62', '#46603f', '#93a278'][c.g.integers(4)], .85)
    for x, y, r, P in ((235, 300, 92, 0), (395, 260, 84, 1), (330, 420, 98, 0), (180, 430, 66, 2), (470, 400, 74, 1), (320, 170, 58, 2), (440, 520, 48, 0)):
        L = [['#e7b3ae', '#d98f8f', '#f3d4cc', '#c97779'], ['#f1e4d8', '#e3cfc3', '#fbf5ec', '#d3b7ab'], ['#d77f7c', '#bf6468', '#eaa9a2', '#a94f57']][P]
        for i in range(150): t = i / 150; a = c.g.uniform(0, 6.283); q = r * (1 - t) ** .6; c.stroke(x + np.cos(a) * q, y + np.sin(a) * q * .85, 40 - 20 * t, 15 - 5 * t, a + 1.57 + c.g.normal() * .3, L[c.g.integers(4)], .9)
    c.save('art_peonies')
def do_art_dusk(): # blue hills, one after another
    c = Canvas_(1024, 640, '#e3c3ae', 1211); c.band(-10, 300, ['#8fa3b8', '#c3b9bd', '#ecc9ae', '#f2d9b6'], 480, 220, 36)
    for k, col in enumerate((['#a9b1be', '#b9bcc4'], ['#8496a8', '#94a3b1'], ['#5f7788', '#70899a'], ['#3f5866', '#4d6673'], ['#2c4049', '#3a5058'])): y = 270 + k * 72; [c.stroke(x, y + 34 * np.sin(x * .006 + k * 1.7) + 16 * np.sin(x * .017 + k) + c.g.uniform(0, 90 + k * 30), c.g.uniform(60, 150), 20, c.g.normal() * .10 + .10 * np.cos(x * .006 + k * 1.7), col[c.g.integers(2)], .92) for x in c.g.uniform(0, 1024, 420)]
    c.save('art_dusk')
def do_art_lemons(): 
    el = lambda cx, cy, a, b, r: (lambda X, Y: (np.hypot(((X - cx) * np.cos(r) + (Y - cy) * np.sin(r)) / a, (-(X - cx) * np.sin(r) + (Y - cy) * np.cos(r)) / b) - 1) * min(a, b)); lem = lambda cx, cy, s, r: (lambda X, Y: np.minimum(el(cx, cy, 92 * s, 70 * s, r)(X, Y), el(cx + np.cos(r) * 90 * s, cy + np.sin(r) * 90 * s, 22 * s, 16 * s, r)(X, Y))); washes('art_lemons', 1221, '#f5f0e4', [(el(170, 210, 118, 34, -.6), '#8a9f6b', .9), (el(480, 250, 122, 36, .5), '#7c945f', .9), (el(150, 560, 110, 32, .5), '#8a9f6b', .9), (el(505, 640, 116, 34, -.5), '#75905c', .9), (lem(300, 300, 1.25, .5), '#eccb5c', .92), (lem(400, 520, 1.15, -.6), '#f0d26c', .92), (lem(240, 670, 1.0, .2), '#e6c04c', .92)])
def do_art_moon(): c = lambda cx, cy, r: (lambda X, Y: np.hypot(X - cx, Y - cy) - r); w = lambda y, a, f, p: (lambda X, Y: (y + a * np.sin(X * f + p)) - Y); washes('art_moon', 1231, '#ece4d6', [(c(330, 300, 168), '#d8a98c', .9), (w(470, 26, .012, 0), '#8fa5a6', .9), (w(560, 30, .010, 2), '#5d7c84', .92), (w(660, 22, .014, 4), '#3b5862', .93), (w(760, 18, .012, 1), '#2b424b', .94)])
def do_art_poppies():
    c = Canvas_(1024, 640, '#c9d3d3', 1241); c.band(-10, 240, ['#a9c0cc', '#c9d5d6', '#e6e2d3'], 420, 200, 34); c.band(225, 300, ['#6c8a78', '#88a084'], 200, 120, 20, 0, .85)
    for i in range(1400): t = c.g.random() ** .7; c.stroke(c.g.uniform(0, 1024), 285 + 365 * t, 26 + 80 * t, 3 + 6 * t, -1.5 + c.g.normal() * .3, ['#8a9a5e', '#6f8552', '#a9ad72', '#5b7347', '#c3b77f'][c.g.integers(5)], .85)
    for i in range(330): t = c.g.random() ** .8; r = 4 + 22 * t; x, y = c.g.uniform(0, 1024), 290 + 330 * t; [c.stroke(x + c.g.normal() * r * .4, y + c.g.normal() * r * .3, r * 1.5, r * .8, c.g.uniform(-.5, .5), ['#d9573f', '#c4432f', '#e87f5c'][c.g.integers(3)], .92) for _ in range(3)]
    c.save('art_poppies')
D = {k[3:]: v for k, v in globals().items() if k.startswith('do_') and v.__module__ == '__main__'}
if __name__ == '__main__':
    for k in (sys.argv[1:] or D): 
        try: D[k]()
        except Exception as e: import traceback; print('FAILED', k); traceback.print_exc()
