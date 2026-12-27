# Every surface in the game, worked out from numbers (nothing photographed). Run: python3 tools/bake_textures.py [name ...]
# A surface picture packs R = light/dark of the material (0.5 is neutral), G and B = the way the surface leans (normal x, y).
import numpy as np, sys, os
from scipy import ndimage as nd
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
def R(s): return np.random.default_rng(s)
def noise(h, w, s, fx, fy=None, p=1.0, seed=0):
    # tileable soft noise. fx, fy: how many features fit across and down
    fy = fy or fx; g = R(seed + 7).standard_normal((h, w)); F = np.fft.fft2(g); y = np.fft.fftfreq(h)[:, None] * h; x = np.fft.fftfreq(w)[None] * w
    r = np.sqrt((x / fx) ** 2 + (y / fy) ** 2); A = np.exp(-r * r * .5) if p == 1 else 1 / (1 + r ** 2) ** p; A[0, 0] = 0; n = np.fft.ifft2(F * A).real; return n / (n.std() + 1e-9) * s
def fbm(h, w, f, seed=0, asp=1, p=1.4): return noise(h, w, 1, f * asp, f, p, seed)
def nrm(H, k): # H in pixels of height, k strength
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * .5 * k; dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * .5 * k; l = np.sqrt(dx * dx + dy * dy + 1); return -dx / l, dy / l
def save(name, shade, H, k=1.0, size=None, q=90):
    nx, ny = nrm(H, k); a = np.stack([np.clip(shade, 0, 1), nx * .5 + .5, ny * .5 + .5], -1); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im = im.resize(size, Image.LANCZOS) if size else im; im.save(f'{OUT}/{name}.jpg', quality=q, subsampling=0); print(name, im.size, os.path.getsize(f'{OUT}/{name}.jpg') // 1024, 'KB', 'mean %.3f' % shade.mean())
def color(name, c, q=90, size=None): im = Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)); im = im.resize(size, Image.LANCZOS) if size else im; im.save(f'{OUT}/{name}.jpg', quality=q, subsampling=0); print(name, im.size, os.path.getsize(f'{OUT}/{name}.jpg') // 1024, 'KB')
def grid(h, w): return np.meshgrid(np.arange(w) / w, np.arange(h) / h)
def hx(s): s = s.lstrip('#'); return np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def weave(n, S, slub, seed, over=1, twill=0, wob=.12, fuzz=.10):
    # n yarns each way over S pixels; twill > 0 makes a twill of that length
    X, Y = grid(S, S); rs = R(seed); wx = noise(S, S, wob, 3, n * .5, 1, seed) + noise(S, S, wob * .6, 30, 30, 1, seed + 1); wy = noise(S, S, wob, n * .5, 3, 1, seed + 2) + noise(S, S, wob * .6, 30, 30, 1, seed + 3)
    u = X * n + wx; v = Y * n + wy; iu = np.floor(u).astype(int) % n; iv = np.floor(v).astype(int) % n; fu = u - np.floor(u) - .5; fv = v - np.floor(v) - .5
    tu = 1 + slub * rs.standard_normal(n); tv = 1 + slub * rs.standard_normal(n); lu = noise(S, S, slub * .9, n * .5, 5, 1, seed + 4); lv = noise(S, S, slub * .9, 5, n * .5, 1, seed + 5)
    ru = .47 * np.clip(tu[iu] + lu, .55, 1.35); rv = .47 * np.clip(tv[iv] + lv, .55, 1.35)
    if twill: k = (iu + iv) % twill; up = (k < twill / 2) * 2. - 1
    else: up = ((iu + iv) % 2) * 2. - 1
    au = np.sqrt(np.clip(1 - (fu / ru) ** 2, 0, 1)); av = np.sqrt(np.clip(1 - (fv / rv) ** 2, 0, 1)); hu = au * .6 + up * .42 * np.cos(np.pi * fv); hv = av * .6 - up * .42 * np.cos(np.pi * fu); hu[au <= 0] = -1; hv[av <= 0] = -1; H = np.maximum(hu, hv); top = hu > hv
    cu = rs.standard_normal(n) * .5; cv = rs.standard_normal(n) * .5; tone = np.where(top, cu[iu] + lu * 1.5, cv[iv] + lv * 1.5); f = noise(S, S, 1, S * .22, S * .22, 1, seed + 6); return H, np.clip(H, -.4, 1), tone, f, top
def do_linen():
    S = 768; H, d, t, f, _ = weave(96, S, .16, 11); sh = .5 + (d - .55) * .26 + t * .045 + f * .022 + fbm(S, S, 3, 12) * .018; save('linen', sh, H + f * .1, 1.7)
def do_canvas():
    S = 512; H, d, t, f, _ = weave(80, S, .05, 21, wob=.05); save('canvas', .5 + (d - .55) * .22 + t * .02 + f * .015, H, 1.5)
def do_herring():
    # wool herringbone: twill that turns every 12 yarns
    S = 768; n = 96; X, Y = grid(S, S); wx = noise(S, S, .10, 40, 40, 1, 31); u = X * n + wx; v = Y * n + noise(S, S, .10, 40, 40, 1, 32); iu = np.floor(u).astype(int) % n; iv = np.floor(v).astype(int) % n; z = iu % 24; z = np.where(z < 12, z, 23 - z); k = (z + iv) % 4; a = (k < 2); fu = u - np.floor(u) - .5; fv = v - np.floor(v) - .5; H = np.where(a, np.cos(fu * np.pi) * .9, np.cos(fv * np.pi) * .55); f = noise(S, S, 1, S * .2, S * .2, 1, 33); rs = R(34); save('herring', .5 + np.where(a, .13, -.13) + (H - .55) * .14 + f * .035 + rs.standard_normal(n)[iu] * .02, nd.gaussian_filter(H + f * .16, .7, mode='wrap'), 1.5)
def do_boucle():
    # loops of yarn thrown at random
    S = 768; H = np.zeros((S, S)); T = np.zeros((S, S)); rs = R(41); yy, xx = np.mgrid[-22:23, -22:23]
    for i in range(5200):
        cx, cy = rs.integers(0, S, 2); r = rs.uniform(6, 13); w = rs.uniform(2.6, 4.2); a = rs.uniform(0, 6.28); e = rs.uniform(.6, 1); c, s = np.cos(a), np.sin(a); X = (xx * c + yy * s); Y = (-xx * s + yy * c) / e; d = np.abs(np.hypot(X, Y) - r); an = np.arctan2(Y, X); g = np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)); tw = .10 * np.sin(an * r * 1.1 + d * .9); h = (g + tw * (g > 0)) * (.65 + .35 * np.sin(an + a)) + i / 5200 * .55; h[g <= 0] = -1; iy = (cy + yy) % S; ix = (cx + xx) % S; o = H[iy, ix]; m = h > o; o[m] = h[m]; H[iy, ix] = o; t = T[iy, ix]; t[m] = (g[m] - .5) * .2 + rs.normal() * .035; T[iy, ix] = t
    lo = nd.gaussian_filter(H, 10, mode='wrap'); save('boucle', .5 + (H - lo) * .30 + T, nd.gaussian_filter(H, .8, mode='wrap') * 3, 1.0)
def do_velvet():
    S = 512; f = noise(S, S, 1, S * .3, S * .22, 1, 51); m = fbm(S, S, 5, 52); m2 = noise(S, S, 1, 9, 3, 1, 53); save('velvet', .5 + f * .035 + m * .05 + m2 * .03, f * .22 + m * 6, .55)
def do_leather():
    S = 768; rs = R(61); n = 2600; P = rs.random((n, 2)) * S; from_ = np.concatenate([P + [a * S, b * S] for a in (-1, 0, 1) for b in (-1, 0, 1)]); from scipy.spatial import cKDTree; Y, X = np.mgrid[0:S, 0:S]; X = X + noise(S, S, 3, 40, 40, 1, 62); Y = Y + noise(S, S, 3, 40, 40, 1, 63); d, _ = cKDTree(from_).query(np.stack([X.ravel(), Y.ravel()], 1), 2, workers=4); e = (d[:, 1] - d[:, 0]).reshape(S, S); H = np.clip(e / 5, 0, 1) ** .6 * 2 + noise(S, S, .12, S * .2, None, 1, 64); w = fbm(S, S, 3, 65); save('leather', .5 + (np.clip(e / 5, 0, 1) - .7) * .10 + w * .06 + noise(S, S, .012, S * .2, None, 1, 66), nd.gaussian_filter(H, .8, mode='wrap'), .5)
def do_knit():
    # stocking stitch: columns of little plaits
    S = 768; n, m = 20, 26; X, Y = grid(S, S); u = X * n + noise(S, S, .03, 8, 8, 1, 71); v = Y * m + noise(S, S, .05, 8, 8, 1, 72); fu = u - np.floor(u); s = np.where(fu < .5, fu * 2, 2 - fu * 2); q = v + (s) * .85; fq = q - np.floor(q) - .5; a = np.clip(1 - ((s - .5) / .56) ** 2, 0, 1); b = np.clip(1 - (fq / .52) ** 2, 0, 1); H = np.sqrt(a * b); st = np.sin((q * 3 + s * 5) * 6.283 + noise(S, S, .8, 60, 60, 1, 73)); f = noise(S, S, 1, S * .22, None, 1, 74); save('knit', .5 + (H - .62) * .36 + st * .025 * H + f * .025, nd.gaussian_filter(H * 11 + st * .5 * H + f * .3, 1, mode='wrap'), .62)
def woodsheet(h, w, seed, rings=9, knots=0):
    # long grain runs along x
    Y, X = np.mgrid[0:h, 0:w]; y = Y / h; x = X / w; bend = noise(h, w, .10, 1.6, 2.2, 1, seed) + noise(h, w, .018, 5, 9, 1, seed + 1); c = R(seed).uniform(.25, .75); q = (y - c + bend * .55); arch = np.sqrt(q * q * 1.0 + (.12 + .10 * np.sin(x * 6.283 + seed)) ** 2) ; r = arch * rings * 3.2 + noise(h, w, .10, 7, 40, 1, seed + 2); f = r - np.floor(r); ring = ss(0, .72, f) * (1 - ss(.86, 1, f)); fib = noise(h, w, 1, 9, h * .32, 1, seed + 3); fib2 = noise(h, w, 1, 26, h * .42, 1, seed + 4); pore = np.clip(noise(h, w, 1, 22, h * .45, 1, seed + 5) - 1.35, 0, 3) * (1.2 - ring); fig = noise(h, w, 1, 14, 5, 1, seed + 6); return ring, fib, fib2, pore, fig
def do_wood():
    h, w = 640, 1280; g, a, b, p, fig = woodsheet(h, w, 81, 6); t = .56 - (g - .5) * .20 + a * .030 + b * .025 - p * .16 + fig * .018; save('wood', t, -p * 1.1 + a * .12 - g * .35, .8)
def planks(name, rows, cols, seed, gap, S=(1024, 1024), lum=.075, wear=0., rough=1.):
    h, w = S; T = np.zeros(S); H = np.zeros(S); rs = R(seed); ph = h // rows; sheets = [woodsheet(384, 2048, seed + 10 * i, rs.uniform(4, 9)) for i in range(4)]
    for r in range(rows):
        cuts = np.sort((rs.random() + np.arange(cols) / cols + rs.uniform(-.09, .09, cols)) % 1 * w).astype(int)
        for i in range(cols):
            a = cuts[i]; b = cuts[(i + 1) % cols]; L = (b - a) % w or w; g, f1, f2, p, fig = sheets[rs.integers(4)]; oy = rs.integers(0, 384 - 110 - 1); ox = rs.integers(0, 2048 - L) if L < 2048 else 0; sy = np.linspace(oy, oy + 110, ph).astype(int); sl = np.ix_(sy, np.arange(ox, ox + L)); fl = rs.random() < .5; q = lambda A: A[sl][:, ::-1] if fl else A[sl]
            t = .53 - (q(g) - .5) * .17 + q(f1) * .024 + q(f2) * .022 - q(p) * .13 + q(fig) * .02 + rs.normal() * lum; hh = -q(p) * .9 * rough + q(f1) * .16 * rough - q(g) * .3 * rough; yy = np.minimum(np.arange(ph), ph - 1 - np.arange(ph))[:, None]; xx = np.minimum(np.arange(L), L - 1 - np.arange(L))[None]; d = np.minimum(yy, xx).astype(float); bev = np.clip(d / gap, 0, 1); hh = hh + (np.sqrt(bev) - 1) * 2.4 + rs.normal() * .4; t = t * (.42 + .58 * ss(0, gap * .75, d)) ; ix = (a + np.arange(L)) % w; T[r * ph:(r + 1) * ph][:, ix] = t; H[r * ph:(r + 1) * ph][:, ix] = hh
    if wear: m = ss(.2, 1.5, fbm(h, w, 5, seed + 99, .6)) * wear; T = T + m * .16; T += noise(h, w, .02, 40, 90, 1, seed + 98)
    save(name, T, H, .85)
def do_planks(): planks('planks', 7, 2, 91, 3)
def do_oldplanks(): planks('oldplanks', 9, 3, 92, 4, lum=.10, wear=1, rough=1.4)
def do_parquet():
    # herringbone blocks, laid out on a slanted grid so the picture repeats
    S = 1024; L = 4; n = 16; c = S / n; g, a, b, p, fig = woodsheet(640, 2048, 95, 7); Y, X = np.mgrid[0:S, 0:S]; ix = (X / c); iy = (Y / c); i = np.floor(ix).astype(int); j = np.floor(iy).astype(int); k = (i - j) % (2 * L); hor = k < L; st = np.where(hor, i - k, i); sj = np.where(hor, j, j - (2 * L - 1 - k)); u = np.where(hor, ix - st, iy - sj) / L; v = np.where(hor, iy - j, ix - i); idn = (st % n) * 37 + (sj % n) * 101 + hor * 7; rs = R(96); rt = rs.random((4096, 3)); r = rt[idn % 4096]; sy = (r[..., 0] * 560 + v * 70).astype(int) % 640; sx = (r[..., 1] * 1600 + u * 300).astype(int) % 2048; q = lambda A: A[sy, sx]; d = np.minimum(np.minimum(u, 1 - u) * L, np.minimum(v, 1 - v)) * c; t = (.53 - (q(g) - .5) * .16 + q(a) * .025 + q(b) * .02 - q(p) * .12 + (r[..., 2] - .5) * .20 + np.where(hor, .018, -.018)); bev = np.clip(d / 3, 0, 1); save('parquet', t * (.45 + .55 * ss(0, 2.2, d)), -q(p) * .8 + q(a) * .14 + (np.sqrt(bev) - 1) * 2.2, .85)
def do_paint():
    # roller stipple and the slow waves of an old plaster wall
    S = 768; a = noise(S, S, 1, S * .11, S * .08, 1, 101); b = noise(S, S, 1, S * .05, None, 1, 102); m = fbm(S, S, 3, 103); save('paint', .5 + a * .006 + m * .010, a * .20 + b * .30 + m * 3.2, .34, q=88)
def do_plaster():
    S = 768; rs = R(105); H = fbm(S, S, 4, 106) * 2.5; T = fbm(S, S, 3, 107) * .05; yy, xx = np.mgrid[0:S, 0:S]
    for i in range(260): cx, cy = rs.random(2) * S; a = rs.uniform(0, 3.14); L = rs.uniform(60, 190); w = rs.uniform(26, 60); dx = (xx - cx + S / 2) % S - S / 2; dy = (yy - cy + S / 2) % S - S / 2; u = dx * np.cos(a) + dy * np.sin(a); v = -dx * np.sin(a) + dy * np.cos(a) + u * u / 900 * rs.uniform(-1, 1); m = np.exp(-(u / L) ** 4) * ss(w, w * .55, np.abs(v)); T += m * rs.normal() * .022; H += m * rs.normal() * .55 + np.exp(-((np.abs(v) - w * .8) / 2.2) ** 2) * np.exp(-(u / L) ** 4) * .5
    save('plaster', .5 + T + noise(S, S, .007, S * .16, None, 1, 108), H + noise(S, S, .16, S * .16, None, 1, 109), .5)
def tiles(name, nx, ny, seed, off=.0, gap=5, S=1024, lum=.09, bow=2.4, wob=1.2):
    rs = R(seed); Y, X = np.mgrid[0:S, 0:S]; v = Y / S * ny + noise(S, S, .012 * wob, 12, 12, 1, seed + 3); j = np.floor(v).astype(int); u = X / S * nx + (j % 2) * off + noise(S, S, .012 * wob, 12, 12, 1, seed + 4); i = np.floor(u).astype(int) % nx; j = j % ny; fu = u - np.floor(u); fv = v - np.floor(v); px, py = S / nx, S / ny; d = np.minimum(np.minimum(fu, 1 - fu) * px, np.minimum(fv, 1 - fv) * py); r = rs.normal(size=(ny, nx, 4)); q = r[j, i]; m = fbm(S, S, 9, seed + 1); glaze = np.clip(d / 26, 0, 1); body = ss(gap * .5, gap * .5 + 2, d); H = body * (np.sqrt(np.clip(d / 14, 0, 1)) * bow + q[..., 1] * .5 + (fu - .5) * q[..., 2] * 2.6 + (fv - .5) * q[..., 3] * 2.6) + m * .8 * body; T = .5 + q[..., 0] * lum * .6 + m * .035 + (glaze - .8) * .10; T = np.where(body > .5, T, .0) ; T = T * body; save(name, T, nd.gaussian_filter(H, .8, mode='wrap'), .9)
def do_zellige(): tiles('zellige', 6, 6, 111, wob=.45)
def do_subway(): tiles('subway', 4, 8, 112, .5, 4, lum=.05, bow=2.0, wob=.22)
def do_flower():
    # an encaustic floor tile: a soft eight petal flower. R shade, plus a separate mask
    S = 1024; n = 4; X, Y = grid(S, S); u = (X * n) % 1 - .5; v = (Y * n) % 1 - .5; r = np.hypot(u, v); a = np.arctan2(v, u); pet = r < .30 * (.62 + .38 * np.abs(np.cos(a * 4))) ; core = r < .075; cr = np.hypot(np.abs(u) - .5, np.abs(v) - .5); cor = cr < .20; leaf = (np.abs(np.sin(a * 2)) > .93) & (r > .30) & (r < .47); ring = np.abs(cr - .25) < .014; M = (pet & ~core) | cor & (cr > .07) | leaf | ring; M = nd.gaussian_filter(M.astype(float), 1.2, mode='wrap'); d = np.minimum(.5 - np.abs(u), .5 - np.abs(v)) * S / n; m = fbm(S, S, 12, 114); sp = noise(S, S, 1, S * .2, None, 1, 115); T = (.5 + m * .035 + sp * .015) * (.6 + .4 * ss(1, 3.5, d)); rs = R(3).normal(size=(n, n)); T += rs[(Y * n).astype(int) % n, (X * n).astype(int) % n] * .02; H = np.sqrt(np.clip(d / 5, 0, 1)) * 1.4 + sp * .12; nx, ny = nrm(H, .8); color('flower', np.stack([T, nx * .5 + .5, ny * .5 + .5], -1)); Image.fromarray((M * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f'{OUT}/flower_m.png', optimize=True)
def do_brick():
    tiles('brick', 4, 12, 121, .5, 11, lum=.12, bow=3, wob=1.1)
def do_cane():
    # rattan cane webbing with holes: R shade, alpha in a second picture
    S = 512; n = 8; X, Y = grid(S, S); u = X * n; v = Y * n; H = np.full((S, S), -1.); T = np.zeros((S, S)); A = np.zeros((S, S))
    def strand(c, w, z, amp, along, per):
        nonlocal H, T, A; f = c - np.floor(c) - .5; g = np.sqrt(np.clip(1 - (f / w) ** 2, 0, 1)); h = g * .5 + z + amp * np.cos(along * np.pi * per); m = (g > 0) & (h > H); H[m] = h[m]; T[m] = (.46 + g * .12 + .02 * np.sin(f * 90))[m]; A[g > 0] = 1
    for o in (-.13, .13): strand(u + o, .085, .1, .28, v, 2); strand(v + o, .085, .1, -.28, u, 2)
    strand((u + v) + .5, .15, .3, .12, (u - v), 1); strand((u - v) + .5, .15, .22, -.12, (u + v), 1)
    H2 = np.where(A > 0, H, 0); nx, ny = nrm(nd.gaussian_filter(H2, 1, mode='wrap') * 5, .6); T = np.where(A > 0, T, .45) + noise(S, S, .02, 60, 60, 1, 131); a = np.stack([T, nx * .5 + .5, ny * .5 + .5, nd.gaussian_filter(A, .7, mode='wrap')], -1); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/cane.png'); print('cane', os.path.getsize(f'{OUT}/cane.png') // 1024)
def do_wicker():
    S = 512; n, m = 12, 24; X, Y = grid(S, S); u = X * n; v = Y * m + noise(S, S, .06, 6, 20, 1, 133); iv = np.floor(v).astype(int); fv = v - np.floor(v) - .5; ph = (iv % 2) * np.pi; g = np.sqrt(np.clip(1 - (fv / .49) ** 2, 0, 1)); H = g * .8 + .55 * np.cos(u * np.pi * 1 + ph); rs = R(134); f = noise(S, S, 1, 20, S * .3, 1, 135); save('wicker', .5 + (H - .55) * .20 + rs.standard_normal(m)[iv % m] * .035 + f * .025, nd.gaussian_filter(H * 5 + f * .2, .8, mode='wrap'), .8)
def do_jute():
    # braided cord rug
    S = 768; n, m = 16, 40; X, Y = grid(S, S); u = X * n + noise(S, S, .03, 9, 9, 1, 141); v = Y * m; fu = u - np.floor(u); s = np.abs(fu - .5) * 2; q = v + np.where(fu < .5, s, -s + 1) * 1.2; fq = q - np.floor(q) - .5; H = np.sqrt(np.clip(1 - (fq / .5) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((s - .5) / .58) ** 2, 0, 1)); f = noise(S, S, 1, S * .3, 30, 1, 142); f2 = noise(S, S, 1, 30, S * .3, 1, 143); rs = R(144); t = rs.standard_normal(4096)[(np.floor(q).astype(int) % m) * 16 + np.floor(u).astype(int) % n]; save('jute', .5 + (H - .6) * .30 + (f + f2) * .022 + t * .035, nd.gaussian_filter(H * 7 + (f + f2) * .35, .8, mode='wrap'), .75)
def do_pile():
    # cut wool pile
    S = 768; a = noise(S, S, 1, S * .12, None, 1, 151); b = noise(S, S, 1, S * .05, None, 1, 152); m = fbm(S, S, 6, 153); lo = np.clip(a * .5 + b * .5, -2, 2); save('pile', .5 + lo * .060 + m * .03, lo * 1.6 + m * 2, .6)
def do_carpet():
    S = 512; a = noise(S, S, 1, S * .16, None, 1, 156); m = fbm(S, S, 3, 157); st = ss(.7, 2, fbm(S, S, 2.4, 158)); save('carpet', .5 + a * .05 + m * .07 - st * .13, a * 1.0 + m * 2, .6)
def do_ceramic():
    S = 512; m = fbm(S, S, 4, 161); sp = np.clip(noise(S, S, 1, S * .10, None, 1, 162) - 2.0, 0, 1) ; save('ceramic', .5 + m * .035 - sp * .5 + noise(S, S, .006, 60, None, 1, 163), m * 3 + noise(S, S, .5, 14, 5, 1, 164), .4)
def do_sand():
    S = 768; rs = R(171); f = noise(S, S, 1, S * .25, None, 1, 172); r = np.sin((grid(S, S)[1] * 14 + noise(S, S, .55, 3, 4, 1, 173)) * 6.283); m = fbm(S, S, 4, 174); save('sand', .5 + f * .05 + m * .05 + r * .025, f * .35 + r * 3.2 + m * 5, .5)
def do_stripe():
    # ticking stripe mask over the canvas weave: white where the second colour goes
    S = 512; x = np.arange(S) / S; M = np.zeros(S)
    for c, w in [(.125, .030), (.075, .007), (.175, .007), (.625, .030), (.575, .007), (.675, .007), (.375, .014)]: M = np.maximum(M, ss(w + .004, w - .001, np.abs(x - c)))
    H, d, t, f, top = weave(96, S, .05, 181, wob=.05); A = np.tile(M, (S, 1)) * np.where(top, 1, .55); Image.fromarray((A * 255).astype(np.uint8)).save(f'{OUT}/stripe_m.png')
def do_check():
    # the old plaid on the sofa that was here before: R, G, B are three masks
    S = 512; x = np.arange(S) / S; b = lambda L: np.max([ss(w + .003, w - .003, np.abs(x - c)) for c, w in L], 0); a = b([(.25, .16)]); c = b([(.75, .035), (.62, .012), (.88, .012)]); d = b([(.25, .012), (.5, .008), (.0, .008), (1., .008)]); f = lambda q: np.clip((np.tile(q, (S, 1)) + np.tile(q, (S, 1)).T) * .5, 0, 1); color('plaid_m', np.stack([f(a), f(c), f(d)], -1), 90)
def do_oldpaper():
    # tired floral wallpaper from the before room: R ground tone, G leaf mask, B flower mask
    S = 1024; rs = R(191); yy, xx = np.mgrid[0:S, 0:S]; L = np.zeros((S, S)); F = np.zeros((S, S)); wrap = lambda d: (d + S / 2) % S - S / 2
    def leaf(M, cx, cy, a, l, w): dx = wrap(xx - cx); dy = wrap(yy - cy); u = (dx * np.cos(a) + dy * np.sin(a)) / l; v = (-dx * np.sin(a) + dy * np.cos(a)) / w; q = np.clip(1 - np.abs(u * 2 - 1), 0, 1); m = ss(1.05, .9, np.abs(v) / (np.sin(np.clip(u, 0, 1) * np.pi) ** .8 + 1e-3)) * (u > 0) * (u < 1); vein = 1 - .5 * np.exp(-(v / .08) ** 2); return np.maximum(M, m * vein)
    for gx in range(2):
        for gy in range(2):
            for k in (0, 1):
                cx = (gx + .25 + k * .5) * S / 2; cy = (gy + .25 + k * .5) * S / 2
                for t in range(9): L = leaf(L, cx, cy, rs.uniform(0, 6.28), rs.uniform(90, 170), rs.uniform(13, 24))
                for ring, (r, n) in enumerate([(56, 9), (38, 7), (20, 5)]):
                    for i in range(n): F = leaf(F * (1), cx, cy, i * 6.283 / n + ring * .4, r, r * .30)
    st = fbm(S, S, 3, 192); color('oldpaper', np.stack([.5 + st * .06 + noise(S, S, .012, 200, None, 1, 193), L * (1 - F), F], -1), 86, (768, 768))
def do_folds():
    # how a loose linen cover creases: long soft ridges pulled from the seams, laid over any cloth
    S = 512; H = fbm(S, S, 3, 201) * 2.5; rs = R(202); yy, xx = np.mgrid[0:S, 0:S]; wx = noise(S, S, 9, 5, 5, 1, 203); wy = noise(S, S, 9, 5, 5, 1, 204)
    for i in range(70): cx, cy = rs.random(2) * S; a = rs.normal(1.57 if i % 3 else .3, .5); L = rs.uniform(40, 130); w = rs.uniform(5, 15); dx = (xx + wx - cx + S / 2) % S - S / 2; dy = (yy + wy - cy + S / 2) % S - S / 2; u = dx * np.cos(a) + dy * np.sin(a); v = -dx * np.sin(a) + dy * np.cos(a) + u * u / 700 * rs.uniform(-1, 1); H += np.exp(-(u / L) ** 2) * (np.exp(-(v / w) ** 2) - .5 * np.exp(-(v / w / 2.2) ** 2)) * rs.uniform(1.5, 4)
    save('folds', .5 + (H - nd.gaussian_filter(H, 24, mode='wrap')) * .012, H, .5)
# ---- rugs: R, G, B are three yarns over the ground color
def rugsave(n, a): color(n, nd.gaussian_filter(np.stack(a, -1), (.7, .7, 0)), 88)
def do_rug_medallion(): # an old, sun faded carpet: borders, a field of small flowers and a soft medallion
    h, w = 688, 1024; Y, X = np.mgrid[0:h, 0:w]; u = (X - w / 2) / 372; v = (Y - h / 2) / 372; jit = noise(h, w, .004, 40, 40, 1, 301); u = u + jit; v = v + noise(h, w, .004, 40, 40, 1, 302); e = np.minimum(w / 372 / 2 - np.abs(u), h / 372 / 2 - np.abs(v)); M = np.zeros((h, w, 3)); band = lambda a, b: (e > a) & (e < b); M[..., 0] = band(0, .035) | band(.235, .262); M[..., 1] = band(.055, .235) * 1.; fl = lambda cu, cv, r, k, ro: (np.hypot(u - cu, v - cv) < r * (.62 + .38 * np.cos(k * (np.arctan2(v - cv, u - cu)) + ro)))
    for i in range(-9, 10):
        for s in (1, -1):
            for (cu, cv) in (((i * .145), s * (h / 744 - .145)),): M[fl(cu, cv, .052, 5, i), 0] = 1; M[fl(cu, cv, .052, 5, i), 1] = 0; M[fl(cu, cv, .018, 1, 0), 2] = 1
    for i in range(-5, 6):
        for s in (1, -1): cu, cv = s * (w / 744 - .145), i * .145; M[fl(cu, cv, .052, 5, i), 0] = 1; M[fl(cu, cv, .052, 5, i), 1] = 0; M[fl(cu, cv, .018, 1, 0), 2] = 1
    f = e > .262; r = np.hypot(u * .72, v); a = np.arctan2(v, u * .72); med = r * (1 + .10 * np.cos(a * 8)); M[f & (med < .40), 0] = 1; M[f & (med < .37), 0] = 0; M[f & (med < .37), 1] = 1; M[f & (med < .25), 1] = 0; M[f & (med < .25), 2] = .8; M[f & (med < .225), 2] = 0; M[f & (med < .13) & (med > .10), 0] = 1; M[f & (med < .06), 1] = 1
    rs = R(303)
    for i in range(170): 
        cu, cv = rs.uniform(-1.05, 1.05), rs.uniform(-.62, .62); q = f & (med > .47); k = rs.integers(3); m = fl(cu, cv, rs.uniform(.022, .04), rs.integers(4, 7), rs.uniform(0, 6)) & q; M[m] = 0; M[m, k] = 1
    fade = np.clip(.62 + fbm(h, w, 4, 304) * .22 + noise(h, w, .14, 6, h * .3, 1, 305) + noise(h, w, .10, 120, 120, 1, 306), .10, 1)[..., None]; M = M * fade; rugsave('rug_medallion', [M[..., 0], M[..., 1], M[..., 2]])
def do_rug_diamond(): # ivory wool with a loose hand drawn diamond line
    h, w = 688, 1024; Y, X = np.mgrid[0:h, 0:w]; u = X / 128 + noise(h, w, .035, 5, 5, 1, 311) + noise(h, w, .012, 40, 40, 1, 312); v = Y / 172 + noise(h, w, .035, 5, 5, 1, 313) + noise(h, w, .012, 40, 40, 1, 314); d = np.minimum(np.abs((u + v) % 1 - .5), np.abs((u - v) % 1 - .5)); m = ss(.040, .018, d) * np.clip(.85 + noise(h, w, .2, 60, 60, 1, 315), 0, 1); c = np.hypot((u + v) % 1 - .0, 0); rugsave('rug_diamond', [m, m * 0, m * 0])
def do_rug_stripe(): # woven bands of uneven width
    h, w = 688, 1024; x = np.arange(w) / w; rs = R(321); M = np.zeros((w, 3)); p = .03
    while p < .97: q = rs.uniform(.008, .045); k = rs.integers(4); M[(x > p) & (x < p + q), :] = np.eye(4)[k][:3]; p += q + rs.uniform(.006, .05)
    A = np.tile(M, (h, 1, 1)); wob = noise(h, w, 2.0, 6, 30, 1, 322); ix = np.clip(np.arange(w)[None] + wob, 0, w - 1).astype(int); A = np.take_along_axis(A, ix[..., None].repeat(3, 2), 1); A = A * np.clip(.86 + noise(h, w, .14, 8, h * .3, 1, 323), 0, 1)[..., None]; rugsave('rug_stripe', [A[..., k] for k in range(3)])
# ---- pictures for the walls, painted stroke by stroke
class Canvas_:
    def __init__(s, w, h, ground, seed): s.w, s.h = w, h; s.a = np.ones((h, w, 3)) * hx(ground); s.g = R(seed); s.z = np.zeros((h, w)); s.br = noise(256, 256, 1, 6, 90, 1, seed + 50)
    def stroke(s, x, y, L, W, ang, col, op=.85):
        n = int(max(L, W)) + 2; x0, x1, y0, y1 = int(max(0, x - n)), int(min(s.w, x + n)), int(max(0, y - n)), int(min(s.h, y + n))
        if x1 <= x0 or y1 <= y0: return
        Y, X = np.mgrid[y0:y1, x0:x1]; dx, dy = X - x, Y - y; c, q = np.cos(ang), np.sin(ang); u = dx * c + dy * q; v = -dx * q + dy * c + u * u / L * .10 * s.bend; t = np.abs(u) / (L / 2); r = np.abs(v) / (W / 2); b = s.br[(np.abs(v * 9).astype(int) + int(x)) % 256, (np.abs(u * .6).astype(int) + int(y)) % 256]; m = ss(1, .82, r + b * .10) * ss(1, .75, t + b * .16) * op * np.clip(.92 + b * .16, 0, 1); C = np.clip(hx(col) if isinstance(col, str) else col, 0, 1) + s.g.normal(size=3) * .012 + b[..., None] * .018; A = s.a[y0:y1, x0:x1]; s.a[y0:y1, x0:x1] = A * (1 - m[..., None]) + C * m[..., None]; s.z[y0:y1, x0:x1] = s.z[y0:y1, x0:x1] * (1 - m) + m * (b * .5 + 1)
    bend = 0
    def band(s, y0, y1, cols, n, L, W, ang=0, op=.8, x0=0, x1=None): # strokes that run from one color to the next going down
        x1 = x1 or s.w; C = [hx(c) for c in cols]
        for i in range(n): t = s.g.random(); k = t * (len(C) - 1); j = min(int(k), len(C) - 2); c = C[j] + (C[j + 1] - C[j]) * (k - j) + s.g.normal(size=3) * .02; s.bend = s.g.normal() * .4; s.stroke(s.g.uniform(x0, x1), y0 + (y1 - y0) * t, L * s.g.uniform(.5, 1.4), W * s.g.uniform(.6, 1.4), ang + s.g.normal() * .10, c, op)
    def save(s, n): nx, ny = nrm(nd.gaussian_filter(s.z, .8), .9); L = np.clip(1 + (-nx * .5 - ny * .7) * .55, .7, 1.3)[..., None]; w = noise(s.h, s.w, .010, s.w * .22, s.h * .22, 1, 77)[..., None]; color(n, s.a * L + w, 90)
def do_art_tide(): # low tide, early
    c = Canvas_(1024, 640, '#d8cdbb', 401); c.band(-10, 300, ['#8fa9b6', '#b4c3c6', '#dcd8cc', '#efdcc2'], 520, 210, 34); c.band(60, 230, ['#f3ece0', '#e6dcd0'], 70, 240, 26, -.08, .6); c.band(288, 360, ['#5f8590', '#7ea0a3', '#a9bfb8'], 260, 200, 12, 0, .85); c.band(352, 470, ['#c6d0c4', '#d9d2bf', '#b7c4bd', '#e3d6bd'], 300, 230, 16, .02, .8); c.band(455, 660, ['#d8c6a3', '#cbb48c', '#b99f77'], 420, 220, 30, .06, .85)
    for i in range(60): c.stroke(c.g.uniform(100, 900), c.g.uniform(372, 470), c.g.uniform(60, 260), c.g.uniform(3, 7), c.g.normal() * .03, '#f6f1e6', .8)
    for i in range(150): x = c.g.uniform(700, 1040); c.stroke(x, 560 - (x - 700) * .22 + c.g.normal() * 22, c.g.uniform(50, 120), 4, -1.35 + c.g.normal() * .3, ['#7f8258', '#a19a63', '#5f6a4a', '#c9b878'][c.g.integers(4)], .85)
    c.save('art_tide')
def do_art_storm(): # weather coming in over the sound
    c = Canvas_(1024, 640, '#5c6b74', 402); c.band(-10, 360, ['#3e4f5c', '#5a6f7a', '#8b9a9c', '#d9c3a2'], 560, 220, 42); c.bend = .5
    for i in range(60): c.stroke(c.g.uniform(0, 1024), c.g.uniform(40, 210), c.g.uniform(120, 300), c.g.uniform(30, 60), c.g.normal() * .2, ['#46586a', '#6d7f88', '#33434f'][c.g.integers(3)], .5)
    c.band(350, 660, ['#c9b590', '#5f7f84', '#3d5d66', '#2d4852'], 480, 210, 18, 0, .85)
    for i in range(80): c.stroke(c.g.uniform(0, 1024), 380 + 260 * c.g.random() ** 1.4, c.g.uniform(30, 150), c.g.uniform(3, 7), c.g.normal() * .05, '#dfe2d8', .7)
    c.save('art_storm')
def do_art_field(): # a path through pink grass
    c = Canvas_(1024, 640, '#d9c0ae', 403); c.band(-10, 260, ['#a9bccb', '#cdd0cd', '#f0d9c6', '#eec3ab'], 460, 210, 36); c.band(245, 320, ['#6f8577', '#8c9a7e', '#a9a37b'], 220, 120, 20, 0, .85)
    for i in range(1500): t = c.g.random() ** .7; y = 300 + 350 * t; c.stroke(c.g.uniform(0, 1024), y, 30 + 90 * t, 3 + 6 * t, -1.45 + c.g.normal() * .28, ['#c98a86', '#d9a79a', '#b9a06f', '#e3bfa8', '#8f8a5c', '#a96f74'][c.g.integers(6)], .85)
    for i in range(130): t = c.g.random(); c.stroke(480 + 90 * np.sin(t * 2.2) + c.g.normal() * (8 + 60 * t), 310 + 340 * t, 40 + 60 * t, 8 + 16 * t, .1, '#e8d8bd', .8)
    c.save('art_field')
def washes(name, seed, ground, shapes): # flat cut shapes with watercolor edges
    w, h = 640, 860; a = np.ones((h, w, 3)) * hx(ground); Y, X = np.mgrid[0:h, 0:w]; j1 = noise(h, w, 5, 6, 8, 1, seed) + noise(h, w, 1.6, 40, 50, 1, seed + 1)
    for k, (f, col, op) in enumerate(shapes): d = f(X + j1, Y + np.roll(j1, 77, 0)); g = fbm(h, w, 5, seed + 10 + k) * .06 + noise(h, w, .03, 120, 160, 1, seed + 20 + k); m = ss(1.5, -1.5, d) * (op + g + .20 * np.exp(-(d / 7) ** 2) * (d < 0)); a = a * (1 - np.clip(m, 0, 1)[..., None]) + a * hx(col) ** .9 * np.clip(m, 0, 1)[..., None] if op < .8 else a * (1 - np.clip(m, 0, 1)[..., None]) + hx(col) * np.clip(m, 0, 1)[..., None]
    a += noise(h, w, .010, 200, 260, 1, seed + 40)[..., None]; color(name, a, 90)
def do_art_arches(): arch = lambda cx, by, rw, rh: (lambda X, Y: np.where(Y < by - rh + rw, np.hypot(X - cx, Y - (by - rh + rw)) - rw, np.maximum(np.abs(X - cx) - rw, Y - by))); washes('art_arches', 411, '#f3ecdf', [(arch(330, 720, 230, 560), '#c9a68e', .9), (arch(330, 720, 165, 470), '#e6d3be', .9), (arch(330, 720, 104, 380), '#7f9a93', .9), (lambda X, Y: np.hypot(X - 470, Y - 190) - 62, '#d79f7a', .88)])
def do_art_stones(): el = lambda cx, cy, a, b, r: (lambda X, Y: (np.hypot(((X - cx) * np.cos(r) + (Y - cy) * np.sin(r)) / a, (-(X - cx) * np.sin(r) + (Y - cy) * np.cos(r)) / b) - 1) * min(a, b)); washes('art_stones', 412, '#f1ece2', [(el(320, 690, 210, 78, .03), '#8f9c9e', .92), (el(335, 560, 165, 62, -.06), '#c7b49b', .92), (el(312, 452, 128, 52, .05), '#5f7680', .92), (el(328, 362, 92, 44, -.08), '#d9c6b0', .92), (el(320, 288, 58, 33, .1), '#a7b3a6', .92)])
def sprig(name, seed, ground, ink, kind): # a pressed plant, drawn in washes of green
    from PIL import ImageDraw; w, h = 640, 860; K = 3; im = Image.new('RGB', (w * K, h * K), ground); d = ImageDraw.Draw(im, 'RGBA'); g = R(seed)
    def lf(x, y, a, l, wd, col, cv=.35):
        P = []; 
        for s in (1, -1):
            for t in (np.linspace(0, 1, 14) if s > 0 else np.linspace(1, 0, 14)): q = np.sin(np.pi * t ** .8) ** .9 * wd / 2 * s; b = a + cv * t; P.append(((x + np.cos(b) * l * t - np.sin(b) * q) * K, (y + np.sin(b) * l * t + np.cos(b) * q) * K))
        d.polygon(P, fill=col); d.line([(x * K, y * K), ((x + np.cos(a + cv) * l * .92) * K, (y + np.sin(a + cv) * l * .92) * K)], fill=(255, 255, 245, 90), width=3)
    base = tuple(int(v * 255) for v in hx(ink)); pts = [(320 + 34 * np.sin(t * 2.4), 770 - 640 * t) for t in np.linspace(0, 1, 60)]; d.line([(x * K, y * K) for x, y in pts], fill=base + (235,), width=9)
    for i in range(6, 60, 1 if kind else 3):
        x, y = pts[i]; t = i / 60
        for s in (1, -1): dl = g.normal() * 15; c = tuple(int(np.clip(v + dl + g.normal() * 4, 0, 255)) for v in base) + (int(g.uniform(150, 225)),); a = -np.pi / 2 + s * (1.05 - .5 * t); L = (170 * np.sin(np.pi * (t * .86 + .12)) ** .8 if kind else 120 * (1.1 - t * .6)); lf(x, y, a, L * g.uniform(.9, 1.08), (13 if kind else 46 * (1.1 - t * .5)), c, -s * .3)
    a = np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.; a = a + fbm(h, w, 5, seed)[..., None] * .012 + noise(h, w, .010, 200, 260, 1, seed + 3)[..., None]; color(name, a, 90)
def do_art_fern(): sprig('art_fern', 421, '#f2ecdf', '#5d7355', 1)
def do_art_olive(): sprig('art_olive', 422, '#f4efe4', '#7d8a68', 0)
D = {k[3:]: v for k, v in globals().items() if k.startswith('do_')}
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k in (sys.argv[1:] or D): D[k]()
