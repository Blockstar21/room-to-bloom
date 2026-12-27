# Everything she can put in a room. Each piece returns {'parts': {slot: mesh}, 'box': [solid boxes for the light, cx cy cz hx hy hz], ...}
from shape import *
def turned(h, r=.026, kind=0, seg=20): # a turned leg, foot at 0
    P = {0: [(.012, 0), (.60, .004), (.72, .03), (.66, .10), (.80, .14), (1.0, .17), (.80, .20), (.62, .24), (.72, .42), (.95, .70), (1.0, .82), (.74, .86), (1.05, .90), (1.05, .93), (.8, .95), (1.15, 1)], 1: [(.012, 0), (.50, .003), (.56, .02), (.70, .4), (.92, .8), (1.0, 1)], 2: [(.012, 0), (.55, .01), (.75, .04), (.55, .09), (.60, .12), (1.05, .30), (1.18, .45), (.95, .62), (.60, .74), (.90, .78), (.90, .81), (.60, .84), (1.0, .90), (1.1, 1)]}[kind]
    p = smooth([(a * r, b * h) for a, b in P], 4); return lathe(np.maximum(p, [0.0005, 0]), seg)
def legs4(w, d, h, r, kind=0, splay=0): return join([turned(h, r, kind).rot('z', sx * splay, (0, h, 0)).rot('x', -sz * splay, (0, h, 0)).move(sx * w / 2, 0, sz * d / 2) for sx in (1, -1) for sz in (1, -1)])
def boxrim(m, dims, up=1, k=3, r=.0042): # piping along the top (or bottom) edge of a stuffed box
    a, b, c = [d + 1 + 2 * k for d in dims]; o = 2 * (b * c) + (0 if up > 0 else a * c); g = m.P[o:o + a * c].reshape(c, a, 3); p = np.concatenate([g[0, :-1], g[:-1, -1], g[-1, ::-1][:-1], g[::-1, 0][:-1]]); return tube(p, r, 6, closed=True, raw=True)
def cushion(w, h, d, r=.05, full=1.10, slack=1.035, seed=1, dims=(16, 3, 16), sides=True, pipe=True, flatten=True, it=130):
    m = rbox(w, h, d, r, list(dims)); e = .0005
    def hit(Q):
        if sides: Q[:, 0] = np.clip(Q[:, 0], -w / 2 - .003, w / 2 + .003)
        if flatten: Q[:, 1] = np.maximum(Q[:, 1], -h / 2)
        return Q
    s = stuffed(m, full, slack=slack, seed=seed, hit=hit, it=it); return join([s] + ([boxrim(s, dims, 1), boxrim(s, dims, -1)] if pipe else []))
def extrude(outline, t, r=.02, k=4, puff=.006, pipe=0, ax='x'): # an outline drawn in (z, y), pushed out across x
    p = np.asarray(outline, float); m = slab(p, t, r, k, puff); q = [m]
    if pipe: o = fill(inset(p, r * .25), .02); q += [tube(np.stack([o[:, 0], np.full(len(o), s * (t / 2 - r * .25)), o[:, 1]], -1), pipe, 6, closed=True, raw=True) for s in (1, -1)]
    m = join(q); P = m.P; m.P = np.stack([P[:, 1], P[:, 2], P[:, 0]], -1); return m
def sofa(seats=3, sw=.62, arm='roll', seed=1, D=.94, legs=0):
    total = seats * sw + .30; cl = []; hs = .345; parts = {}
    if arm == 'roll':
        cl.append(rbox(total - .10, .215, D - .12, .03, [10, 2, 6]).move(0, .235, -.01))
        c = A(-.030, .575); r = .098; a = np.linspace(-.42, pi + .30, 22); arc = np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], -1); prof = np.concatenate([[(.066, .13), (.068, .30), (.066, .46)], arc, [(-.108, .44), (-.100, .28), (-.096, .13)]]); prof = fill(prof, .03)
        for s in (1, -1):
            q = extrude(np.stack([-prof[:, 0], prof[:, 1]], -1), D - .10, .022, 4, .007, .0042); q.P = np.stack([q.P[:, 2] * s, q.P[:, 1], q.P[:, 0]], -1); q = q.flip() if s < 0 else q; q = fixout(q); cl.append(q.move(s * (total / 2 - .085), 0, .0))
        b = fill(np.array([(-.27, .20), (-.30, .45), (-.335, .70), (-.35, .80), (-.375, .845), (-.42, .855), (-.455, .835), (-.465, .79), (-.455, .60), (-.44, .20)]), .035); cl.append(extrude(b, total - .16, .03, 4, .004, .0042))
        lg = legs4(total - .20, D - .22, .135, .026, 0)
    else: # slim, soft track arms
        cl.append(rbox(total - .04, .20, D - .06, .035, [10, 2, 6]).move(0, .24, 0))
        for s in (1, -1): m = rbox(.115, .43, D - .02, .045, [2, 6, 10]); m = stuffed(m, 1.05, slack=1.012, seed=seed + 7, it=60); cl.append(m.move(s * (total / 2 - .075), .375, .0))
        m = stuffed(rbox(total - .20, .50, .15, .06, [16, 6, 2]), 1.05, slack=1.01, seed=seed + 9, it=60); cl.append(m.rot('x', -.16).move(0, .51, -.375)); lg = legs4(total - .22, D - .22, .145, .019, 1, .10)
    fz = .055 if arm == 'roll' else .06
    for i in range(seats): x = (i - (seats - 1) / 2) * sw; cl.append(cushion(sw - .004, .165, .70, .045, 1.10, seed=seed + i).move(x, hs + .0825 + .002, fz + .02))
    for i in range(seats):
        x = (i - (seats - 1) / 2) * sw; m = cushion(sw - .012, .43, .17, .07, 1.12, 1.03, seed=seed + 20 + i, dims=(14, 12, 5), pipe=True, flatten=False); m.P[:, 1] -= .012 * np.exp(-(m.P[:, 0] / .14) ** 2) * ss(.05, .2, m.P[:, 1]); cl.append(m.rot('x', -.21).move(x, hs + .165 + .205, -.205))
    return {'parts': {'cloth': join(cl), 'wood': lg}, 'box': [[0, .24, 0, total / 2 - .05, .10, D / 2 - .06], [0, .43, .07, total / 2 - .16, .085, .35], [0, .60, -.31, total / 2 - .08, .24, .13]] + [[s * (total / 2 - .085), .40, 0, .085, .27, D / 2 - .05] for s in (1, -1)]}
def fixout(m): # make a closed shape face outwards
    P = m.P; v = np.einsum('ij,ij', P[m.F[:, 0]], np.cross(P[m.F[:, 1]], P[m.F[:, 2]])); return m if v > 0 else m.flip()
def do_sofa(): return sofa(3, .63, 'roll', 1)
def do_loveseat(): return sofa(2, .66, 'roll', 4)
def do_lowsofa(): return sofa(3, .68, 'slim', 11, D=.96)
def do_armchair(): return sofa(1, .60, 'roll', 31, D=.90)
def do_barrel(): # a round, hugging chair
    n = 44; a = np.linspace(-2.05, 2.05, n); H = .38 + .10 * np.cos(np.clip(np.abs(a) / 2.05, 0, 1) * pi) ; rows = []
    for t, h in zip(a, H):
        rx, rz = .315, .315; c = A(rx * np.sin(t), 0, -rz * np.cos(t)); o = A(np.sin(t), 0, -np.cos(t)); lean = .075; e = ss(2.06, 1.78, abs(t)); w = .070 * (.35 + .65 * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1))); pr = resample(poly_round(w * 2, h, w * .96, 7), 40); y = pr[:, 1] + h / 2; bul = 1 + .05 * np.sin(y / h * pi); rows.append(c + (pr[:, :1] * bul[:, None] + (y / h)[:, None] * lean) * o + np.stack([y * 0, y + .27, y * 0], -1))
    back = loft(np.array(rows), cap=True, puff=.012, turn=True); base = lathe(smooth([(.02, .10), (.30, .10), (.335, .115), (.35, .16), (.352, .24), (.34, .30), (.30, .315), (.02, .315)], 4), 56); seat = lathe(smooth([(.004, 0), (.18, 0), (.262, .012), (.288, .05), (.290, .085), (.272, .125), (.215, .145), (.11, .158), (.004, .162)], 5), 60); P = seat.P; th = np.arctan2(P[:, 0], P[:, 2]); rr = np.hypot(P[:, 0], P[:, 2]); P[:, 1] += .006 * np.sin(th * 3 + 1) * (rr / .29) ** 2 * ss(.02, .1, P[:, 1]); P[:, 2] *= 1.05; seat.move(0, .305, .035); sw = lathe(smooth([(.012, 0), (.24, .001), (.262, .012), (.255, .03), (.20, .045), (.14, .06), (.13, .11)], 4), 56)
    return {'parts': {'cloth': join([back, base, seat]), 'wood': sw}, 'box': [[0, .22, 0, .30, .12, .30], [0, .39, .04, .25, .08, .27], [0, .52, -.33, .27, .24, .07], [.34, .47, -.02, .07, .18, .26], [-.34, .47, -.02, .07, .18, .26]]}
def do_rattan(): # a lounge chair bent from cane, with loose cushions
    T = []; W = .33
    def pair(p, r=.0145): p = np.array(p, float); return [tube(p * [s, 1, 1], r, 9) for s in (1, -1)]
    T += pair([(.31, .015, .36), (.325, .22, .375), (.345, .47, .33), (.36, .60, .16), (.355, .625, -.08), (.33, .66, -.26), (.27, .80, -.40), (.14, .895, -.455), (0, .915, -.465)]); T += pair([(.30, .012, -.36), (.315, .30, -.29), (.335, .55, -.20), (.352, .622, -.07)]); T += [tube([(-.33, .33, .345), (0, .325, .385), (.33, .33, .345)], .0145, 9), tube([(-.31, .30, -.27), (0, .29, -.32), (.31, .30, -.27)], .0145, 9), tube([(-.31, .13, .365), (0, .16, .38), (.31, .13, .365)], .010, 8)]; T += pair([(.33, .33, .345), (.335, .325, .05), (.31, .30, -.27)]); T += pair([(.305, .10, -.345), (.32, .13, 0), (.312, .10, .362)], .010)
    seat = [tube([(x, .325 + .004 * np.sin(i), .36 - abs(x) * .08), (x * .97, .315, .03), (x * .92, .293, -.30)], .0062, 6) for i, x in enumerate(np.linspace(-.30, .30, 22))]
    for i, u in enumerate(np.linspace(-1, 1, 25)): # the back, a fan of thin canes
        top = lambda q: A(.335 * np.sin(q * 1.45), .915 - .25 * (1 - np.cos(q * 1.35)) ** 1.0, -.465 + .16 * (1 - np.cos(q * 1.4))); a = A(u * .27, .30, -.29 + .02 * u * u); b = top(u * .92); m = (a + b) / 2 + A(u * .02, 0, -.035 * (1 - u * u)); T.append(tube([a, m, b], .0055, 6))
    for y, k in ((.52, .30), (.68, .318)): T.append(tube([(k * np.sin(q), y + .02 * np.cos(q), -.30 - (y - .3) * .28 - .035 * np.cos(q * 1.2) + .02) for q in np.linspace(-1.25, 1.25, 9)], .0062, 6))
    wraps = [lathe([(.004, 0), (.0185, .001), (.0195, .012), (.0185, .024), (.004, .025)], 12).move(s * x, y, z) for s in (1, -1) for x, y, z in ((.33, .32, .345), (.352, .605, -.07), (.31, .29, -.27))]
    c = cushion(.56, .10, .58, .045, 1.14, 1.04, 41, (15, 2, 15), sides=False).rot('x', -.05).move(0, .385, .035); b = cushion(.50, .44, .13, .055, 1.16, 1.05, 42, (13, 12, 2), sides=False, flatten=False).rot('x', -.30).move(0, .625, -.295)
    return {'parts': {'cane': join(T + seat + wraps), 'cloth': join([c, b])}, 'box': [[0, .37, .03, .30, .07, .30], [0, .64, -.32, .27, .24, .07], [.345, .58, 0, .02, .05, .30], [-.345, .58, 0, .02, .05, .30]]}
def do_ottoman():
    p = smooth([(.005, .10), (.20, .10), (.265, .108), (.285, .14), (.29, .24), (.286, .36), (.268, .405), (.20, .432), (.10, .442), (.005, .445)], 5); m = lathe(p, 72); th = np.arctan2(m.P[:, 0], m.P[:, 2]); r = np.hypot(m.P[:, 0], m.P[:, 2]); pl = ss(.11, .15, m.P[:, 1]) * ss(.41, .34, m.P[:, 1]); k = 1 + .010 * np.cos(th * 36) * pl; m.P[:, 0] *= k; m.P[:, 2] *= k; pi1 = tube([(.279 * np.cos(q), .375, .279 * np.sin(q)) for q in np.linspace(0, 2 * pi, 60, endpoint=False)], .005, 6, closed=True, raw=True); return {'parts': {'cloth': join([m, pi1]), 'wood': legs4(.30, .30, .105, .021, 1, .12)}, 'box': [[0, .27, 0, .24, .17, .24]]}
# ---- tables and cupboards
def do_coffee(): # an oval top on turned legs with a woven shelf
    top = slab(oval(1.18, .66, 96, 2.5), .032, .013, 4).move(0, .405, 0); ap = loft(np.array([np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], -1) for q, y in ((oval(1.02, .50, 80, 2.7), .325), (oval(1.02, .50, 80, 2.7), .392))]), cap=False); lg = legs4(.86, .37, .392, .028, 0); sh = slab(oval(.92, .42, 72, 2.7), .018, .008).move(0, .115, 0); return {'parts': {'wood': join([top, ap, lg]), 'cane': sh}, 'top': [[0, .421, 0, .50, .26]], 'box': [[0, .40, 0, .54, .025, .28], [0, .115, 0, .42, .01, .18]] + [[a * .43, .2, b * .185, .025, .2, .025] for a in (1, -1) for b in (1, -1)]}
def do_roundtable(): # a stone drum of a table, fluted
    n = 28; m = lathe(smooth([(.02, .0), (.33, .0), (.345, .012), (.345, .05), (.345, .20), (.345, .31), (.34, .328), (.02, .33)], 5), 168); th = np.arctan2(m.P[:, 0], m.P[:, 2]); k = 1 - .020 * np.abs(np.sin(th * n / 2)) ** .7 * ss(.0, .02, m.P[:, 1]) * ss(.33, .31, m.P[:, 1]) * (np.hypot(m.P[:, 0], m.P[:, 2]) > .3); m.P[:, 0] *= k; m.P[:, 2] *= k; k2 = 1.0; top = slab(oval(.86, .86, 90), .036, .016, 5).move(0, .348, 0); return {'parts': {'stone': join([m, top])}, 'top': [[0, .366, 0, .37, .37]], 'box': [[0, .165, 0, .27, .165, .27], [0, .345, 0, .38, .02, .38]]}
def do_side(): # a small round table on one turned stem and three feet
    top = slab(oval(.46, .46, 64), .024, .010, 4).move(0, .56, 0); lip = tube([(.215 * np.cos(q), .574, .215 * np.sin(q)) for q in np.linspace(0, 2 * pi, 56, endpoint=False)], .006, 7, closed=True, raw=True); st = lathe(smooth([(.005, .15), (.024, .155), (.034, .20), (.030, .24), (.017, .29), (.020, .36), (.030, .43), (.034, .47), (.020, .49), (.032, .51), (.055, .535), (.06, .55), (.005, .551)], 5), 24); ft = [tube([(0, .20, 0), (.07, .185, 0), (.14, .10, 0), (.19, .022, 0), (.215, .012, 0)], [.019, .018, .015, .013, .015], 10).rot('y', q) for q in (.5, .5 + 2.094, .5 + 4.189)]; return {'parts': {'wood': join([top, lip, st] + ft)}, 'top': [[0, .574, 0, .18, .18]], 'box': [[0, .56, 0, .20, .012, .20], [0, .33, 0, .03, .22, .03]]}
def do_drum(): # woven drum side table
    m = lathe(smooth([(.01, 0), (.19, 0), (.205, .01), (.225, .12), (.232, .25), (.222, .38), (.205, .465), (.01, .466)], 6), 60, turn=False); top = slab(oval(.45, .45, 64), .022, .009).move(0, .478, 0); return {'parts': {'wicker': m, 'wood': top}, 'top': [[0, .489, 0, .18, .18]], 'box': [[0, .24, 0, .19, .24, .19]]}
def knob(r=.012): return lathe(smooth([(.0004, -.004), (r * .5, -.004), (r * .45, r * .6), (r, r * 1.3), (r * .85, r * 1.9), (.0004, r * 2.05)], 4), 16).rot('x', pi / 2)
def front(w, h, t=.016, fr=.05, r=.004, panel='wood'): # a cupboard door with a frame. Returns frame, panel
    F = [rbox(fr, h, t, r).move(s * (w - fr) / 2, 0, 0).uv(turn=True) for s in (1, -1)] + [rbox(w - 2 * fr + .004, fr, t, r).move(0, s * (h - fr) / 2, 0) for s in (1, -1)]; return join(F), rbox(w - 2 * fr + .01, h - 2 * fr + .01, .004, .001, [8, 10, 1], 1).move(0, 0, -.002)
def do_sideboard(): # long low cupboard with cane doors
    W, H, D = 1.52, .62, .42; w = [rbox(W, .026, D, .010, [6, 1, 2]).move(0, .17 + H - .013, 0), rbox(W - .02, .022, D - .02, .006).move(0, .18, 0)] + [rbox(.024, H - .03, D - .02, .008).uv(turn=True).move(s * (W / 2 - .016), .17 + H / 2 - .01, 0) for s in (1, -1)] + [rbox(W - .06, H - .05, .012, .003).move(0, .17 + H / 2, -D / 2 + .02)]; cane = []; dw = (W - .056) / 4
    for i in range(4): x = (i - 1.5) * dw; f, p = front(dw - .006, H - .062); z = D / 2 - .013; w.append(f.move(x, .17 + H / 2 - .006, z)); cane.append(p.move(x, .17 + H / 2 - .006, z)); 
    kn = [knob(.010).move((i - 1.5) * dw + (dw / 2 - .032) * (1 if i % 2 == 0 else -1), .17 + H / 2, D / 2 - .006) for i in range(4)]; return {'parts': {'wood': join(w + [legs4(W - .16, D - .12, .175, .020, 1, .09)]), 'canepanel': join(cane), 'metal': join(kn)}, 'top': [[0, .79, 0, W / 2 - .06, .15]], 'box': [[0, .48, 0, W / 2, .31, D / 2]]}
def do_console(): # a narrow table for behind a sofa or under a mirror
    W, D, H = 1.20, .34, .80; top = slab(poly_round(W, D, .05), .026, .010).move(0, H - .013, 0); ap = [rbox(W - .13, .085, .018, .004, [12, 3, 1]).move(0, H - .068, s * (D / 2 - .045)) for s in (1, -1)] + [rbox(D - .13, .085, .018, .004, [4, 3, 1]).rot('y', pi / 2).move(s * (W / 2 - .06), H - .068, 0) for s in (1, -1)]; sh = slab(poly_round(W - .09, D - .06, .03), .020, .007).move(0, .17, 0); return {'parts': {'wood': join([top, sh] + ap + [legs4(W - .12, D - .09, H - .026, .023, 2)]), 'metal': join([knob(.010).move(x, H - .068, D / 2 - .034) for x in (-.25, .25)])}, 'top': [[0, H, 0, W / 2 - .06, .12], [0, .18, 0, W / 2 - .12, .10]], 'box': [[0, H - .04, 0, W / 2, .04, D / 2], [0, .17, 0, W / 2 - .05, .012, D / 2 - .03]]}
def book(h, d, t, c, seed=0, flat=False): # a cloth bound book standing on its end, spine to +z
    g = rng(seed); cov = []; b = .0028
    for s in (1, -1): cov.append(rbox(b, h, d, .0012, 1, 1).move(s * (t / 2 - b / 2), h / 2, 0))
    a = np.linspace(-pi / 2, pi / 2, 7); sp = np.stack([np.sin(a) * t / 2, np.cos(a) * t * .28 + d / 2 - .001], -1); S = np.stack([np.stack([sp[:, 0], np.full(7, y), sp[:, 1]], -1) for y in (0, .004, h * .16, h * .16 + .003, h * .17 + .004, h * .82, h * .83, h - .004, h)]); S[[0, -1], :, 2] -= .002; o = loft(S, cap=False, closed=False); cov.append(o); o2 = o.copy().flip(); cov.append(o2); m = join(cov).tint(c); band = None; pg = rbox(t - 2 * b + .0005, h - .010, d - .008, .001, 1, 1).move(0, h / 2, -.001).tint((.93, .90, .82)); return m, pg
BOOKC = ['#7d8f86', '#c9b99a', '#e6ddca', '#4f6470', '#a9b8b4', '#b98a6e', '#d8d2c4', '#8b9aa3', '#5c5148', '#cfa58e', '#e9e3d6', '#6f8273', '#b7a98f', '#3f4d52', '#c4ccc6']
hexc = lambda s: tuple((int(s[i:i + 2], 16) / 255) for i in (1, 3, 5))
def bookrow(w, hmax, seed, fill_=1): # books along x from 0, spines to +z
    g = rng(seed); x = 0; L = []; 
    while x < w * fill_:
        t = g.uniform(.014, .040); h = min(hmax, g.uniform(.19, .29)); d = g.uniform(.135, .19)
        if x + t > w: break
        c, p = book(h, d, t, hexc(BOOKC[g.integers(len(BOOKC))]), int(g.integers(999))); z = -d / 2 + g.uniform(-.006, .004); L += [q.move(x + t / 2, 0, z) for q in (c, p)]; x += t + .0012
    # the last one leans
    c, p = book(.22, .16, .022, hexc(BOOKC[g.integers(len(BOOKC))])); lean = -.22; L += [q.rot('z', -lean, (.011, 0, 0)).move(x + .012, 0.002, -.08) for q in (c, p)]; return join(L)
def do_bookcase():
    W, H, D = .98, 1.96, .33; w = [rbox(.026, H - .06, D, .007).uv(turn=True).move(s * (W / 2 - .013), H / 2, 0) for s in (1, -1)]; ys = [.10, .50, .86, 1.21, 1.55, H - .055]; w += [rbox(W - .05, .024, D - .012, .006).move(0, y, 0) for y in ys]; w += [rbox(W - .04, H - .10, .012, .003).uv(turn=True).move(0, H / 2, -D / 2 + .012)]; cor = [rbox(W + .02 + i * .022, .020, D + .012 + i * .012, .009).move(0, H - .038 + i * .019, i * .006) for i in range(3)]; w += cor + [rbox(W + .01, .07, D + .008, .012).move(0, .045, .004)]
    b = []; o = []; z = D / 2 - .035; b.append(bookrow(.40, .30, 3).move(-W / 2 + .035, ys[1] + .012, z)); b.append(bookrow(.52, .28, 5).move(-.06, ys[2] + .012, z)); b.append(bookrow(.30, .27, 8).move(-W / 2 + .035, ys[3] + .012, z)); b.append(bookrow(.40, .26, 12).move(.0, ys[4] + .012, z)); 
    for k, (bh, bd, bt) in enumerate(((.27, .20, .035), (.25, .185, .028), (.23, .17, .022))): c, p = book(bh, bd, bt, hexc(BOOKC[(k * 4 + 1) % 15])); yy = ys[3] + .012 + (0, .035, .063)[k]; b += [q.rot('z', pi / 2).move(.30 + bh / 2, yy + bt / 2, .0) for q in (c, p)]
    o.append(vase_(.075, .20, 1).move(.27, ys[1] + .012, .02)); o.append(vase_(.055, .15, 2).move(-.36, ys[2] + .012, .02)); o.append(vase_(.05, .11, 0).move(-.28, ys[4] + .012, .02)); bk = [basket_(.40, .24, .27).move(s * .235, ys[0] + .012, .0) for s in (1, -1)]
    return {'parts': {'wood': join(w), 'books': join(b), 'ceramic': join(o), 'wicker': join(bk)}, 'top': [[0, H, 0, W / 2 - .1, .10]], 'box': [[0, H / 2, -.12, W / 2, H / 2, .04]] + [[0, y, 0, W / 2, .012, D / 2] for y in ys] + [[s * (W / 2 - .013), H / 2, 0, .013, H / 2, D / 2] for s in (1, -1)] + [[-.05, ys[i] + .13, .03, .3, .11, .08] for i in (1, 2, 3, 4)] + [[0, ys[0] + .13, 0, .42, .12, .13]]}
def vase_(r, h, kind=0, seg=36):
    P = [[(.02, 0), (.60, .004), (.72, .03), (1.0, .32), (1.0, .50), (.70, .78), (.42, .90), (.46, .97), (.50, 1), (.44, .995), (.36, .90), (.30, .80)], [(.02, 0), (.48, .004), (.56, .02), (.92, .40), (.98, .62), (.80, .84), (.62, .94), (.66, 1), (.60, .995), (.52, .90)], [(.02, 0), (.70, .004), (.86, .04), (1.0, .22), (.80, .46), (.38, .64), (.30, .80), (.34, .96), (.42, 1), (.36, .99), (.24, .82)]][kind]; return lathe(smooth([(a * r, b * h) for a, b in P], 5), seg)
def basket_(w, h, d, belly=.06): # a rounded woven basket with a rolled rim and handles
    S = []; ys = np.linspace(0, 1, 9)
    for y in ys: k = 1 - .16 * (1 - y) ** 2 + belly * np.sin(y * pi); o = oval(w * k * .96, d * k * .96, 64, 3.6); S.append(np.stack([o[:, 0], np.full(64, y * h), o[:, 1]], -1))
    a = np.array(S); inn = a[::-1] * [.955, 1, .94]; inn[:, :, 1] = np.maximum(inn[:, :, 1], .012); m = loft(np.concatenate([a, inn]), cap=True); r = a[-1]; ri = tube(r, .0095, 8, closed=True, raw=True); hd = [tube([(s * (w * .46), h * .97, -.055), (s * (w * .475), h + .045, -.04), (s * (w * .478), h + .06, 0), (s * (w * .475), h + .045, .04), (s * (w * .46), h * .97, .055)], .0075, 7) for s in (1, -1)]; return join([m, ri] + hd)
def do_basket(): 
    b = basket_(.44, .32, .40, .08); g = grid(46, 46, .9, .9); P = g.P; P[:, 1] -= .45; P = np.stack([P[:, 0], .50 + 0 * P[:, 1], P[:, 1]], -1)
    def hit(Q): r = np.hypot(Q[:, 0] / .205, Q[:, 2] / .185); inside = r < 1; fl = .20 + .05 * np.cos(Q[:, 0] * 9) ; Q[:, 1] = np.where(r < .93, np.maximum(Q[:, 1], fl), np.where(r < 1.14, np.maximum(Q[:, 1], .335), np.maximum(Q[:, 1], .01))); out = (r >= 1.02) & (Q[:, 1] < .325); ang = np.arctan2(Q[:, 2] / .185, Q[:, 0] / .205); sq = (np.abs(np.cos(ang)) ** 3.6 + np.abs(np.sin(ang)) ** 3.6) ** (-1 / 3.6); k = np.where(out, np.maximum(1, 1.16 * sq / np.maximum(r, .01)), 1); Q[:, 0] *= k; Q[:, 2] *= k; return Q
    P[:, 0] = P[:, 0] * .62 + .20; P[:, 2] *= .55; g.P = P; Q = cloth(P, g.F, grav=.0012, it=170, hit=hit, wrinkle=.002, bendk=.05, damp=.9, sub=5); g.P = Q; g2 = g.copy().flip(); g2.P = g2.P - normals(g) * .006; return {'parts': {'wicker': b, 'throw': join([g, g2])}, 'box': [[0, .17, 0, .19, .16, .17]]}
# ---- light
def pleated(r0, r1, h, n=60, amp=.0032, seg=5): # a pleated linen shade
    a = np.linspace(0, 2 * pi, n * 4, endpoint=False); S = []
    for t in np.linspace(0, 1, seg): r = r0 + (r1 - r0) * t; q = r + amp * np.cos(a * n); S.append(np.stack([q * np.cos(a), np.full(len(a), t * h), q * np.sin(a)], -1))
    return loft(np.array(S), cap=False)
def drumshade(r0, r1, h, n=72): a = np.linspace(0, 2 * pi, n, endpoint=False); return loft(np.array([np.stack([(r0 + (r1 - r0) * t) * np.cos(a), np.full(n, t * h), (r0 + (r1 - r0) * t) * np.sin(a)], -1) for t in np.linspace(0, 1, 5)]), cap=False)
def shaderim(r, y): return tube([(r * np.cos(q), y, r * np.sin(q)) for q in np.linspace(0, 2 * pi, 60, endpoint=False)], .0028, 6, closed=True, raw=True)
def bulb(y): return lathe(smooth([(.0004, 0), (.013, .001), (.013, .022), (.026, .055), (.030, .078), (.021, .102), (.0004, .110)], 4), 20).move(0, y, 0)
def do_lamp_gourd(): # a glazed gourd with a linen shade
    b = lathe(smooth([(.004, 0), (.062, 0), (.066, .012), (.055, .022), (.085, .06), (.112, .115), (.102, .172), (.060, .212), (.048, .232), (.062, .262), (.066, .288), (.046, .318), (.022, .332), (.016, .345), (.004, .346)], 6), 48); mt = join([tube([(0, .34, 0), (0, .42, 0)], .006, 8), lathe([(.0004, .600), (.007, .601), (.010, .612), (.006, .622), (.0004, .625)], 14), lathe(smooth([(.004, -.001), (.075, 0), (.078, .006), (.070, .012), (.004, .012)], 4), 40).move(0, -.0, 0)]); s = pleated(.205, .135, .235).move(0, .365, 0); return {'parts': {'ceramic': b.move(0, .008, 0), 'metal': mt, 'shade': join([s]), 'shaderim': join([shaderim(.205, .365), shaderim(.135, .600)]), 'bulb': bulb(.42)}, 'lamp': [0, .475, 0, .15, .11], 'box': [[0, .17, 0, .075, .16, .075]]}
def do_lamp_column(): # a slim turned wood column with a drum shade
    b = lathe(smooth([(.004, 0), (.072, 0), (.080, .008), (.078, .024), (.05, .034), (.03, .05), (.024, .08), (.034, .11), (.024, .14), (.020, .24), (.026, .33), (.036, .37), (.020, .40), (.004, .402)], 5), 36); return {'parts': {'wood': b, 'metal': join([tube([(0, .40, 0), (0, .47, 0)], .006, 8), lathe([(.0004, .655), (.007, .656), (.009, .668), (.0004, .678)], 14)]), 'shade': drumshade(.185, .150, .245).move(0, .41, 0), 'shaderim': join([shaderim(.185, .41), shaderim(.150, .655)]), 'bulb': bulb(.46)}, 'lamp': [0, .53, 0, .14, .115], 'box': [[0, .2, 0, .045, .2, .045]]}
def do_reading(): # a slim brass floor lamp that leans over a chair
    b = lathe(smooth([(.004, 0), (.122, 0), (.128, .006), (.122, .016), (.05, .022), (.014, .03), (.011, .05), (.004, .051)], 4), 44); st = tube([(0, .03, 0), (0, .60, 0), (0, 1.12, 0), (.012, 1.33, 0), (.09, 1.455, 0), (.20, 1.47, 0), (.285, 1.41, 0)], .0072, 10); jt = [lathe(smooth([(.0004, -.012), (.012, -.010), (.014, 0), (.012, .010), (.0004, .012)], 4), 16).move(0, .78, 0)]; dome = lathe(smooth([(.018, .085), (.024, .083), (.040, .070), (.070, .040), (.088, 0), (.086, 0), (.067, .037), (.038, .064), (.004, .070)], 4), 44).rot('z', .30).move(.300, 1.315, 0); return {'parts': {'metal': join([b, st, dome] + jt), 'bulb': bulb(0).scale(.8, -.8, .8).move(.300, 1.385, 0).rot('z', .30, (.30, 1.35, 0))}, 'lamp': [.308, 1.30, 0, .06, .03, 1], 'box': [[0, .01, 0, .11, .01, .11]]}
def do_tripod(): # three oak legs and a wide linen drum
    lg = [tube([(0.02, 1.13, 0), (.13, .56, 0), (.245, .012, 0)], [.013, .017, .012], 10).rot('y', q) for q in (.3, .3 + 2.094, .3 + 4.189)]; hub = lathe(smooth([(.004, 1.09), (.036, 1.092), (.040, 1.115), (.036, 1.14), (.01, 1.15), (.008, 1.19), (.0004, 1.19)], 4), 24); s = drumshade(.235, .205, .30).move(0, 1.17, 0); return {'parts': {'wood': join(lg), 'metal': join([hub, tube([(0, 1.18, 0), (0, 1.25, 0)], .006, 8)]), 'shade': s, 'shaderim': join([shaderim(.235, 1.17), shaderim(.205, 1.47)]), 'bulb': bulb(1.24)}, 'lamp': [0, 1.32, 0, .18, .14], 'box': [[0, .55, 0, .06, .5, .06]]}
def do_pendant(): # a woven bell that hangs from the ceiling. Top at y 0
    p = smooth([(.03, -.60), (.10, -.605), (.20, -.645), (.262, -.74), (.285, -.86)], 6); n = 48; W = []
    for i in range(n): q = i / n * 2 * pi; W.append(tube(np.stack([p[:, 0] * np.cos(q), p[:, 1], p[:, 0] * np.sin(q)], -1), .0021, 4, raw=True, cap=False))
    L = arcl(p); 
    for j, v in enumerate(np.linspace(.03, 1, 25)): r = np.interp(v * L[-1], L, p[:, 0]); y = np.interp(v * L[-1], L, p[:, 1]); a = np.linspace(0, 2 * pi, 96, endpoint=False); w = .0030 * np.cos(a * n / 2 + (j % 2) * pi); W.append(tube(np.stack([(r + w) * np.cos(a), np.full(96, y), (r + w) * np.sin(a)], -1), .0042 if j < 24 else .007, 5, closed=True, raw=True))
    mt = join([tube([(0, -.02, 0), (0, -.60, 0)], .0022, 6), lathe(smooth([(.0004, -.028), (.02, -.026), (.05, -.012), (.055, 0)], 4), 28), lathe(smooth([(.0004, -.66), (.018, -.655), (.022, -.62), (.018, -.585), (.0004, -.58)], 4), 20)]); return {'parts': {'cane': join(W), 'metal': mt, 'bulb': bulb(0).scale(1.25, -1.25, 1.25).move(0, -.65, 0)}, 'lamp': [0, -.77, 0, .15, .08], 'box': []}
def do_sconce(): # wall light. The wall is at z 0, facing +z
    pl = lathe(smooth([(.0004, 0), (.050, .0), (.055, .006), (.048, .014), (.02, .018), (.0004, .019)], 4), 32).rot('x', pi / 2); arm = tube([(0, 0, .012), (0, -.01, .06), (0, -.005, .105), (0, .045, .125), (0, .075, .125)], .0062, 9); cup = lathe(smooth([(.0004, .07), (.018, .071), (.022, .085), (.014, .095), (.0004, .096)], 4), 18).move(0, 0, .125); return {'parts': {'metal': join([pl, arm, cup]), 'shade': pleated(.095, .062, .135, 40, .002).move(0, .085, .125), 'shaderim': join([shaderim(.095, .085).move(0, 0, .125), shaderim(.062, .220).move(0, 0, .125)]), 'bulb': bulb(0).scale(.7).move(0, .10, .125)}, 'lamp': [0, .15, .125, .07, .06], 'box': []}
def do_candles(): # three wax candles in glass, on a tray
    W = []; G = []; Fl = []
    for x, z, r, h in ((-.075, .02, .036, .115), (.055, -.045, .040, .165), (.06, .062, .031, .08)): W.append(lathe(smooth([(.0004, .012), (r - .002, .012), (r, .018), (r, h - .008), (r - .004, h), (r * .7, h - .006), (.0004, h - .009)], 3), 28).move(x, 0, z)); R = r + .022; H = h + .09; G.append(lathe(smooth([(.0004, .010), (R - .004, .010), (R, .016), (R + .003, H * .5), (R, H), (R - .0025, H), (R - .0005, H * .5), (R - .004, .02), (.0004, .014)], 4), 36).move(x, 0, z)); Fl.append(lathe(smooth([(.0002, 0), (.0042, .006), (.0052, .013), (.0030, .025), (.0002, .036)], 4), 10).move(x, h - .002, z))
    t = slab(oval(.36, .26, 64, 2.4), .012, .005).move(0, .006, 0); return {'parts': {'wood': t, 'wax': join(W), 'glass': join(G), 'flame': join(Fl)}, 'lamp': [0, .16, 0, .05, .04, 2], 'box': [[0, .06, 0, .10, .06, .08]]}
# ---- soft things
def do_pillow(): m = pillow(.50, .50, 34, seed=3, chop=.02); return {'parts': {'cloth': join([m, rim(m, .5, .5, 34)])}, 'box': []}
def do_lumbar(): m = pillow(.60, .36, 34, seed=8, full=.17, chop=.006); return {'parts': {'cloth': join([m, rim(m, .6, .36, 34, .0035)])}, 'box': []}
def do_throw(): # hangs over the arm of the sofa. Laid out for an arm along z whose top is a roll of radius .1 at the origin
    nw, nl, r = 44, 90, .108; path = [[-.40, -.040], [-.25, -.040], [-.165, -.040], [-.120, -.022], [-.110, .005]] + [[-r * np.cos(a), r * np.sin(a)] for a in np.linspace(.12, pi - .12, 12)] + [[.112, -.02], [.116, -.12], [.120, -.24], [.123, -.36], [.125, -.44]]; path = smooth(np.array(path, float), 6); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; t = np.linspace(0, d[-1], nl); C = np.stack([np.interp(t, d, path[:, 0]), np.interp(t, d, path[:, 1])], -1); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); Nn = np.stack([-T_[:, 1], T_[:, 0]], -1); u = np.linspace(-1, 1, nw); P = []
    for i in range(nl):
        k = i / (nl - 1); fre = max(ss(.18, 0, k), ss(.58, 1, k)); fold = .5 + .5 * np.sin(u * 8.2 + .9 * np.sin(k * 3.1) + 1.1) + .35 * np.sin(u * 17 + 2 * k); amp = .005 + .020 * fre; w = .235 * (1 - .10 * ss(.35, 1, k) + .06 * ss(.25, 0, k)); o = amp * fold + .003; z = u * w + .012 * np.sin(k * 5) + .10 * (k - .5) * .35; P.append(np.stack([C[i, 0] + Nn[i, 0] * o, C[i, 1] + Nn[i, 1] * o + .012 * fre * u * np.sin(k * 2), z], -1))
    P = np.array(P); g = M(P.reshape(-1, 3), quads(nl, nw), np.stack([np.tile(u * .27, nl), np.repeat(t, nw)], -1)); N = normals(g); sg = 1 if N[(nl // 2) * nw + nw // 2, 1] > 0 else -1
    if sg < 0: g = g.flip(); N = normals(g)
    a = g.copy(); b = g.copy().flip(); a.P = a.P + N * .005; fr = []
    for row in (0, nl - 1):
        E = (a.P[row * nw:(row + 1) * nw] + b.P[row * nw:(row + 1) * nw]) / 2; r_ = rng(row)
        for i in range(nw - 1):
            for q in (0, .5): p = E[i] * (1 - q) + E[i + 1] * q; d_ = A(-1, 0, 0) if row == 0 else A(0, -1, 0); j = r_.normal(size=3) * .004; j[1] = abs(j[1]) if row == 0 else j[1]; fr.append(tube([p, p + d_ * .03 + j, p + d_ * .06 + j * 2.2], .0017, 4, cap=False, n=3))
    return {'parts': {'throw': join([a, b] + fr)}, 'box': []}
def curtain(w=1.0, h=2.3, closed=False, seed=1): # hangs from y 0 down, centred on x 0, gathered to width w
    nx, ny = 150, 26; g = rng(seed); n = 7; u = np.linspace(0, 1, nx); v = np.linspace(0, 1, ny); wob = np.cumsum(g.uniform(.7, 1.3, n * 2 + 1)); wob = (wob - wob[0]) / (wob[-1] - wob[0]); ph = np.interp(u, wob, np.arange(n * 2 + 1)) * pi; am = np.interp(u, np.linspace(0, 1, 9), g.uniform(.75, 1.2, 9)); rows = []
    for t in v:
        k = .030 + .024 * ss(0, .5, t); sh = np.interp(u, np.linspace(0, 1, 8), g.normal(size=8) * 0) ; wav = np.sin(ph + .30 * np.sin(t * 2.2 + u * 5)) ; wav = np.sign(wav) * np.abs(wav) ** .8; x = (u - .5) * w * (1 + .05 * ss(0, 1, t)) + .012 * np.sin(ph * 2 + .6) * (1 + .6 * t); z = wav * k * am * (1 - .35 * np.exp(-t * 18)) + .010 * np.sin(u * 9 + t * 3) * t; y = -t * h + .004 * np.sin(ph) * (t > .97); rows.append(np.stack([x, np.full(nx, y) if np.isscalar(y) else y, z], -1))
    S = np.array(rows); d = np.linalg.norm(np.diff(S[-1], axis=0), axis=1); ul = np.concatenate([[0], np.cumsum(d)]); U = np.stack(np.broadcast_arrays(ul[None], (v * h)[:, None]), -1); f = quads(ny, nx); hem = None; return M(S.reshape(-1, 3), f, U.reshape(-1, 2))
def do_curtain(): return {'parts': {'cloth': curtain(.40, 1.0, seed=2)}, 'box': []} # one metre tall: stretched to fit the window
def do_sheer(): return {'parts': {'sheer': curtain(.40, 1.0, seed=6)}, 'box': []}
# ---- things on tables
def do_books(): L = []; y = 0
def _stack(): 
    L = []; y = 0; g = rng(4)
    for i, (h, d, t, c) in enumerate(((.31, .24, .032, '#e4dccb'), (.28, .215, .026, '#7f948f'), (.245, .18, .022, '#cda48c'))): a, p = book(h, d, t, hexc(c)); L += [q.rot('z', pi / 2).move(h / 2, y + t / 2, 0).rot('y', g.normal() * .16 + .2) for q in (a, p)]; y += t + .0006
    return join(L)
def do_books(): return {'parts': {'books': _stack()}, 'top': [[0, .082, 0, .06, .06]], 'box': [[0, .04, 0, .13, .04, .09]]}
def do_bowl(): return {'parts': {'ceramic': lathe(smooth([(.004, 0), (.055, 0), (.058, .008), (.052, .014), (.09, .03), (.15, .075), (.168, .092), (.170, .096), (.164, .095), (.140, .076), (.085, .036), (.004, .026)], 5), 56)}, 'box': [[0, .05, 0, .11, .035, .11]]}
def do_pears(): return do_bowl()
def leaf(l, w, bendy=.3, fold=.25, n=6, m=2, tip=1.0, wave=0, c0=(.30, .42, .20), c1=(.42, .55, .28)): # lies along +x from 0
    t = np.linspace(0, 1, n + 1); s = np.linspace(-1, 1, 2 * m + 1); T, Sx = np.meshgrid(t, s, indexing='ij'); W = w / 2 * np.sin(np.clip(T, 0, 1) ** .8 * pi) ** .8 * (1 - .15 * T); W[0] = w * .02; W[-1] = .0004; a = -bendy * T; x = l * np.sin(bendy * T) / bendy; y = -l * (1 - np.cos(bendy * T)) / bendy; P = np.stack([x, y + np.abs(Sx) * W * fold + wave * np.sin(T * 14 + Sx * 2) * np.abs(Sx), Sx * W], -1); C = np.array(c0) + (np.array(c1) - c0) * (.35 + .65 * T[..., None]) * (1 - .25 * np.abs(Sx[..., None])) + (np.abs(Sx[..., None]) < .1) * .06; return M(P.reshape(-1, 3), quads(n + 1, 2 * m + 1)[:, ::-1], np.stack([T * l, Sx * W], -1).reshape(-1, 2), C.reshape(-1, 3)).flip()
def aim(m, at, d, roll=0): # stand a leaf at a point, along a direction
    d = np.asarray(d, float); d = d / np.linalg.norm(d); up = A(0, 1, 0) if abs(d[1]) < .97 else A(1, 0, 0); z = np.cross(d, up); z /= np.linalg.norm(z); y = np.cross(z, d); c, s = np.cos(roll), np.sin(roll); y, z = y * c + z * s, z * c - y * s; m.P = m.P @ np.stack([d, y, z]) + at; return m
def pot_(r, h, kind=0): p = [[(.02, 0), (.70, .0), (.76, .02), (.92, .60), (1.0, .95), (1.02, 1), (.96, 1), (.90, .92), (.88, .86), (.02, .85)], [(.02, 0), (.66, .0), (.80, .06), (1.02, .40), (1.0, .72), (.88, .96), (.90, 1), (.84, 1), (.80, .90), (.02, .86)]][kind]; return lathe(smooth([(a * r, b * h) for a, b in p], 4), 48)
def soil(r, y): m = lathe([(.0004, y + .006), (r * .5, y + .004), (r, y)], 24); m = m.flip(); n = np.cross(m.P[m.F[0, 1]] - m.P[m.F[0, 0]], m.P[m.F[0, 2]] - m.P[m.F[0, 0]]); return (m if n[1] > 0 else m.flip())
def do_figtree(): # a tall fiddle leaf fig
    g = rng(7); st = []; lv = []
    for k, (bx, bz, top, ln) in enumerate(((.0, .0, 1.72, .10), (.03, .02, 1.42, -.16), (-.03, .01, 1.15, .06))):
        p = np.array([(bx, .30, bz), (bx + ln * .15, .62, bz + .02), (bx + ln * .5, (.62 + top) / 2, bz - .03 * (k - 1)), (bx + ln, top, bz + .05 * (k - 1))]); st.append(tube(p, [.013, .011, .009, .005], 8)); c = smooth(p, 10); N = [22, 17, 13][k]
        for i in range(N): t = (.30 if k == 0 else .25) + (1 - (.30 if k == 0 else .25)) * i / (N - 1); q = c[int(t * (len(c) - 1))]; a = i * 2.4 + k; el = .25 + .85 * t ** 3 + g.normal() * .12; d = A(np.cos(a) * np.cos(el), np.sin(el), np.sin(a) * np.cos(el)); l = g.uniform(.20, .30) * (1 - .30 * t ** 4); s = tube([q, q + d * .022, q + d * .05 + [0, .004, 0]], .0024, 5, cap=False, n=3); st.append(s); f = g.uniform(.85, 1.12); lv.append(aim(leaf(l, l * .66, g.uniform(.4, .9), .16, 7, 3, wave=.006, c0=(.17 * f, .29 * f, .11 * f), c1=(.27 * f, .42 * f, .17 * f)), q + d * .045, d, g.normal() * .25))
    return {'parts': {'bark': join(st), 'leaf': join(lv), 'ceramic': pot_(.19, .34, 0), 'soil': soil(.166, .295)}, 'box': [[0, .17, 0, .15, .17, .15], [0, 1.25, 0, .20, .36, .20]]}
def do_olive(): # a small olive tree in a basket
    g = rng(17); st = [tube([(0, .28, 0), (.02, .55, .01), (-.02, .82, 0), (.015, 1.02, .01)], [.018, .016, .014, .010], 9)]; lv = []
    for k in range(30):
        a = k * 2.4; y0 = .80 + .26 * (k / 30); d = A(np.cos(a), g.uniform(.3, 1.3), np.sin(a)); d /= np.linalg.norm(d); L = g.uniform(.25, .46); s = A(0, y0, 0); p = np.array([s, s + d * L * .5 + [0, .02, 0], s + d * L + A(0, .02 - .05 * g.random(), 0)]); st.append(tube(p, [.0055, .0036, .0016], 5, cap=False)); c = smooth(p, 9)
        for i in range(4, len(c)):
            for sd in (1, -1): t = c[min(i, len(c) - 1)] - c[i - 1]; t /= np.linalg.norm(t); sidev = np.cross(t, g.normal(size=3)); sidev /= np.linalg.norm(sidev); dd = t * .75 + sidev * sd; f = g.uniform(.85, 1.15); lv.append(aim(leaf(g.uniform(.042, .062), .0135, .25, .1, 3, 1, c0=(.33 * f, .39 * f, .27 * f), c1=(.50 * f, .56 * f, .42 * f)), c[i], dd, g.uniform(-1, 1)))
    return {'parts': {'bark': join(st), 'leaf': join(lv), 'wicker': basket_(.36, .30, .36, .07), 'soil': soil(.15, .262)}, 'box': [[0, .15, 0, .15, .15, .15], [0, 1.12, 0, .22, .26, .22]]}
def do_palm(): # a kentia palm
    g = rng(27); st = []; lv = []
    for k in range(11):
        a = k * 2.4; L = g.uniform(.50, .74); el = g.uniform(1.05, 1.38); d = A(np.cos(a) * np.cos(el), np.sin(el), np.sin(a) * np.cos(el)); o = A(np.cos(a), 0, np.sin(a)); p = np.array([o * .02 + [0, .25, 0], o * .05 + d * L * .45 + [0, .25, 0], o * .10 + d * L * .85 + [0, .25, 0], o * (.24 + L * .25) + d * L * 1.03 + [0, .20, 0], o * (.40 + L * .36) + d * L * 1.02 + [0, .06, 0]]); st.append(tube(p, [.008, .006, .005, .0035, .0014], 6, cap=False)); c = smooth(p, 9); n = len(c)
        for i in range(int(n * .44), n): 
            t = c[min(i + 1, n - 1)] - c[max(i - 1, 0)]; t /= np.linalg.norm(t); sd = np.cross(t, [0, 1, 0]); sd /= np.linalg.norm(sd) + 1e-6; q = (i / n - .44) / .56; l = .20 * np.sin(np.clip(q * .9 + .12, 0, 1) * pi) ** .6 + .035
            for s in (1, -1): f = g.uniform(.85, 1.15); lv.append(aim(leaf(l, .019, .75, .25, 5, 1, c0=(.20 * f, .33 * f, .13 * f), c1=(.34 * f, .48 * f, .20 * f)), c[i], t * .85 + sd * s * .8 + A(0, .12, 0), s * .5))
    return {'parts': {'bark': join(st), 'leaf': join(lv), 'ceramic': pot_(.175, .30, 1), 'soil': soil(.14, .262)}, 'box': [[0, .15, 0, .14, .15, .14], [0, 1.05, 0, .26, .30, .26]]}
def do_fern(): # a full little fern for a table or shelf
    g = rng(37); lv = []; st = []
    for k in range(34):
        a = k * 2.4; L = g.uniform(.16, .28); el = g.uniform(.5, 1.35); o = A(np.cos(a), 0, np.sin(a)); p = np.array([A(0, .10, 0) + o * .015, A(0, .10, 0) + o * L * .35 * np.cos(el) + [0, L * .62 * np.sin(el), 0], A(0, .10, 0) + o * L * (.35 * np.cos(el) + .35) + [0, L * .70 * np.sin(el), 0], A(0, .10, 0) + o * L * (.35 * np.cos(el) + .66) + [0, L * .45 * np.sin(el) - .02, 0]]); c = smooth(p, 6); n = len(c); st.append(tube(p, .0011, 4, cap=False, n=4)); f = g.uniform(.85, 1.2)
        for i in range(2, n): t = c[min(i + 1, n - 1)] - c[i - 1]; t /= np.linalg.norm(t); sd = np.cross(t, [0, 1, 0]); sd /= np.linalg.norm(sd) + 1e-6; l = .046 * np.sin(np.clip(i / n * 1.02, .05, .98) * pi) ** .5 * (L / .24); lv += [aim(leaf(l, .012, .4, .1, 2, 1, c0=(.22 * f, .37 * f, .12 * f), c1=(.38 * f, .54 * f, .22 * f)), c[i], t * .35 + sd * s, 0) for s in (1, -1)]
    return {'parts': {'leaf': join(lv), 'bark': join(st), 'ceramic': pot_(.075, .115, 1), 'soil': soil(.058, .10)}, 'box': [[0, .06, 0, .06, .06, .06], [0, .20, 0, .10, .07, .10]]}
def do_hydrangea(): # five heads of hydrangea in a round vase
    g = rng(47); fl = []; lv = []; st = []
    for k, (x, y, z, r) in enumerate(((0, .300, 0, .070), (.080, .258, .03, .062), (-.072, .262, .042, .064), (.01, .250, .086, .058), (-.02, .256, -.080, .060))):
        c = A(x, y, z); st.append(tube([(x * .15, .10, z * .15), (x * .5, .2, z * .5), c], .0032, 5, cap=False)); n = 74; base = np.array([(.62, .70, .86), (.72, .72, .88), (.56, .68, .84), (.76, .78, .90), (.66, .74, .87)][k])
        for i in range(n):
            q = 1 - 2 * (i + .5) / n; a = i * 2.39996; d = A(np.sqrt(1 - q * q) * np.cos(a), q, np.sqrt(1 - q * q) * np.sin(a)); 
            if d[1] < -.6: continue
            p = c + d * r * g.uniform(.86, 1.04); t1 = np.cross(d, [.3, 1, .2]); t1 /= np.linalg.norm(t1); t2 = np.cross(d, t1); ro = g.uniform(0, 1.6); cc = np.clip(base * g.uniform(.88, 1.08) + g.normal(size=3) * .02, 0, 1)
            for j in range(4): e = ro + j * pi / 2; u = t1 * np.cos(e) + t2 * np.sin(e); s = g.uniform(.0145, .018); m = leaf(s, s * .95, -.5, .06, 2, 1, c0=tuple(cc * .86), c1=tuple(cc)); fl.append(aim2(m, p, u, d))
    for k in range(7): a = k * .9 + .3; d = A(np.cos(a), .10, np.sin(a)); lv.append(aim(leaf(.11, .07, .8, .15, 5, 2, c0=(.20, .34, .14), c1=(.30, .46, .20)), A(np.cos(a) * .03, .20, np.sin(a) * .03), d, 0))
    return {'parts': {'petal': join(fl), 'leaf': join(lv), 'bark': join(st), 'ceramic': vase_(.085, .19, 0)}, 'box': [[0, .09, 0, .06, .09, .06], [0, .28, 0, .10, .06, .10]]}
def aim2(m, at, d, n): d = d / np.linalg.norm(d); n = n - d * (n @ d); n /= np.linalg.norm(n); z = np.cross(d, n); m.P = m.P @ np.stack([d, n, z]) + at; return m
def do_branches(): # tall eucalyptus in a slim vase
    g = rng(57); st = []; lv = []
    for k in range(8):
        a = k * 2.4; L = g.uniform(.36, .58); s = g.uniform(.14, .42); o = A(np.cos(a), 0, np.sin(a)); p = np.array([(0, .16, 0), o * s * L * .4 + [0, .22 + L * .45, 0], o * s * L * 1.1 + [0, .20 + L * .92, 0]]); st.append(tube(p, [.0032, .0024, .0010], 5, cap=False)); c = smooth(p, 9)
        for i in range(5, len(c), 1):
            t = c[min(i + 1, len(c) - 1)] - c[i - 1]; t /= np.linalg.norm(t); sd = np.cross(t, g.normal(size=3)); sd /= np.linalg.norm(sd); q = i / len(c); f = g.uniform(.88, 1.1); lv += [aim(leaf(.050 * (1.15 - q * .6), .040 * (1.15 - q * .6), .2, .05, 3, 2, c0=(.42 * f, .52 * f, .46 * f), c1=(.56 * f, .65 * f, .58 * f)), c[i], sd * z + t * .5, g.uniform(-.8, .8)) for z in (1, -1)]
    return {'parts': {'leaf': join(lv), 'bark': join(st), 'ceramic': vase_(.062, .235, 2)}, 'box': [[0, .1, 0, .05, .1, .05], [0, .55, 0, .13, .16, .13]]}
# ---- walls. The wall is at z 0, facing +z, the middle of the piece at 0
def frame_(w, h, fw=.028, t=.026): # w, h outside. A mitred, gently moulded frame, a mount, the picture and glass
    pr = np.array([(0, 0), (0, t * .7), (fw * .15, t), (fw * .45, t * 1.02), (fw * .7, t * .82), (fw * .92, t * .62), (fw, t * .5), (fw, 0)]); pr = fill(pr, .01, False) if False else pr; L = []
    for a, b, ro in ((w, h, 0), (h, w, 1), (w, h, 2), (h, w, 3)): S = np.stack([np.stack([np.array([s * (a / 2 - q) for q in pr[:, 0]]), -b / 2 + pr[:, 0], pr[:, 1]], -1) for s in np.linspace(-1, 1, 7)]); L.append(fixside(loft(S, cap=False, closed=False, turn=True)).rot('z', ro * pi / 2))
    return join(L)
def fixside(m): N = normals(m, 3); return m if (N[:, 2]).sum() > 0 else m.flip()
def pic(w, h, z): g = grid(5, 5, w, h).move(0, -h / 2, z); g.U = np.stack([g.P[:, 0] / w + .5, g.P[:, 1] / h + .5], -1); return fixside(g)
def art(w, h, mount, fw=.024): iw, ih = w - 2 * fw + .006, h - 2 * fw + .006; r = {'wood': frame_(w, h, fw), 'paper': pic(iw, ih, .010), 'art': pic(iw - 2 * mount, ih - 2 * mount, .0125)}; bv = []; a, b = iw - 2 * mount, ih - 2 * mount; r['paper'] = join([r['paper']]); return {'parts': r, 'size': [w, h], 'box': []}
def do_art_wide(): return art(1.30, .86, .075)
def do_art_tall(): return art(.62, .82, .085, .020)
def do_art_small(): return art(.42, .52, .065, .018)
def do_mirror(): # a round mirror in a thick bent rim
    r = .41; f = lathe(smooth([(r - .034, .004), (r - .036, .020), (r - .022, .034), (r - .004, .030), (r + .002, .012), (r, .0)], 5), 96, turn=False).rot('x', pi / 2); f = fixside(f); g = slab(oval((r - .03) * 2, (r - .03) * 2, 72), .006, .002).rot('x', pi / 2).move(0, 0, .010); g.F = g.F[normalsF(g)[:, 2] > .5]; return {'parts': {'wood': f, 'mirror': g}, 'size': [r * 2, r * 2], 'box': []}
def normalsF(m): n = np.cross(m.P[m.F[:, 1]] - m.P[m.F[:, 0]], m.P[m.F[:, 2]] - m.P[m.F[:, 0]]); return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-20)
def do_shelf(): # a floating shelf
    s = rbox(.90, .034, .20, .009, [6, 1, 2]).move(0, 0, .10); b = [tube([(x, -.016, .01), (x, -.10, .012), (x, -.105, .03), (x, -.045, .14), (x, -.018, .165)], .0052, 7) for x in (-.33, .33)]; return {'parts': {'wood': s, 'metal': join(b)}, 'size': [.9, .16], 'top': [[0, .017, .10, .40, .06]], 'box': [[0, 0, .10, .45, .017, .10]]}
# ---- rugs: a thick, slightly uneven sheet with a bound edge and fringe
def rug(w, d, shape='rect', fringe=True, seed=1, t=.011):
    g = rng(seed)
    if shape == 'round': m = slab(oval(w, w, 120), t, .005, 3); return {'parts': {'rug': m.move(0, t / 2 + .001, 0)}, 'box': []}
    nx, nz = int(w / .06), int(d / .06); m = rbox(w, t, d, .005, [nx, 1, nz], 2).move(0, t / 2 + .001, 0); P = m.P; P[:, 0] += .004 * np.sin(P[:, 2] * 3.1 + 1) * (np.abs(P[:, 0]) > w / 2 - .05); P[:, 2] += .003 * np.sin(P[:, 0] * 4.3) * (np.abs(P[:, 2]) > d / 2 - .05); m.U = np.stack([P[:, 0] / w + .5, .5 - P[:, 2] / d], -1); r = {'rug': m}
    if fringe:
        L = []; n = int(d / .017)
        for s in (1, -1):
            for i in range(n): z = -d / 2 + .008 + (d - .016) * i / (n - 1); a = g.normal() * .18; x = s * w / 2; L.append(tube([(x - s * .004, .007, z), (x + s * .02, .006, z + a * .02), (x + s * .055, .0035, z + a * .06)], [.0030, .0026, .0014], 4, cap=False, n=2))
        r['fringe'] = join(L)
    return {'parts': r, 'box': []}
def do_rug_large(): return rug(2.75, 1.85, seed=1)
def do_rug_small(): return rug(1.85, 1.22, seed=2)
def do_rug_round(): return rug(1.90, 1.90, 'round')
# ---- what was there before
def do_old_sofa(): # sagging, over-stuffed, with worn arms
    r = sofa(2, .70, 'slim', 71, D=.98); m = r['parts']['cloth']; P = m.P; s = np.exp(-((np.abs(P[:, 0]) - .33) / .22) ** 2) * ss(.36, .46, P[:, 1]) * ss(-.2, 0, P[:, 2]); P[:, 1] -= .038 * s; P[:, 1] += .012 * np.sin(P[:, 0] * 7 + 1) * ss(.6, .7, P[:, 1]); return r
def do_old_lamp(): # brass and yellowed glass from the ceiling. Top at y 0
    b = join([lathe(smooth([(.0004, -.03), (.03, -.028), (.062, -.012), (.068, 0)], 4), 32), tube([(0, -.02, 0), (0, -.30, 0)], .006, 8), lathe(smooth([(.0004, -.42), (.012, -.415), (.03, -.38), (.018, -.34), (.028, -.30), (.0004, -.29)], 4), 24)] + [tube([(0, -.36, 0), (.09, -.41, 0), (.17, -.38, 0), (.19, -.33, 0)], .0062, 8).rot('y', q) for q in (0, 1.257, 2.513, 3.770, 5.027)]); g = join([lathe(smooth([(.018, -.335), (.034, -.325), (.052, -.285), (.056, -.25), (.074, -.215), (.072, -.215), (.052, -.25), (.048, -.285), (.020, -.325)], 4), 28).move(.19, 0, 0).rot('y', q) for q in (0, 1.257, 2.513, 3.770, 5.027)]); return {'parts': {'metal': b, 'shade': g}, 'lamp': [0, -.28, 0, .20, .05], 'box': []}
def do_carton(): # a moving box with its flaps open, softened at the edges
    W, H, D = .46, .34, .36; w = [rbox(W, H, .005, .002).move(0, H / 2, s * D / 2) for s in (1, -1)] + [rbox(.005, H, D, .002).move(s * W / 2, H / 2, 0) for s in (1, -1)] + [rbox(W, .005, D, .002).move(0, .004, 0)]; fl = [rbox(W - .01, .16, .004, .0015).move(0, .08, 0).rot('x', s * 1.95).move(0, H, s * D / 2) for s in (1, -1)] + [rbox(.004, .16, D - .01, .0015).move(0, .08, 0).rot('z', -s * 2.2).move(s * W / 2, H, 0) for s in (1, -1)]; m = join(w + fl); m.P += .003 * np.sin(m.P[:, ::-1] * 17); return {'parts': {'card': m, 'books': bookrow(.32, .27, 21).rot('x', 0).move(-.18, .03, .06)}, 'box': [[0, H / 2, 0, W / 2, H / 2, D / 2]]}
