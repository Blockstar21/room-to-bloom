# The two rooms: windows with real sashes, mouldings, the fireplace, the doors. Walls, floor and ceiling themselves are drawn by js/room.js from the same numbers.
from shape import *; from pieces import knob, fixout, front, extrude
TH = .17
CASE = np.array([(0, 0), (0, .010), (.006, .015), (.016, .016), (.060, .019), (.070, .026), (.082, .028), (.088, .022), (.088, 0)])
def run(path, prof, closed=False): # a moulding along a line drawn in the wall (x, y); prof: (away from the opening, out of the wall)
    p = np.asarray(path, float); n = len(p); L = []; dirs = [(p[(i + 1) % n] - p[i]) / np.linalg.norm(p[(i + 1) % n] - p[i]) for i in range(n if closed else n - 1)]; nor = lambda d: A(-d[1], d[0]); k = len(dirs)
    def miter(i):
        a = dirs[(i - 1) % k] if (closed or i > 0) else dirs[0]; b = dirs[i % k] if (closed or i < k) else dirs[-1]; m = nor(a) + nor(b); return m / max(.2, (m @ nor(b)))
    for i in range(k):
        a, b = p[i], p[(i + 1) % n]; ma, mb = miter(i), miter((i + 1) % n if closed else i + 1); S = np.stack([np.stack([q[0] + m[0] * prof[:, 0], q[1] + m[1] * prof[:, 0], prof[:, 1]], -1) for q, m in ((a, ma), (b, mb))]); L.append(out_z(loft(S, cap=False, closed=False, turn=True)))
    return join(L)
def out_z(m): # faces should look out of the wall or sideways, never into it
    N = normals(m, 3); return m if N[:, 2].sum() > 0 else m.flip()
def place(m, wall, at, W, D): # from the wall's own frame (x across, y up, z into the room) into the room
    if wall == 'n': return m.move(at, 0, -D / 2)
    if wall == 's': return m.rot('y', pi).move(at, 0, D / 2)
    if wall == 'e': return m.rot('y', -pi / 2).move(W / 2, 0, at)
    return m.rot('y', pi / 2).move(-W / 2, 0, at)
def reveal(path): # the inside of the hole through the wall
    p = np.asarray(path, float); S = np.stack([np.stack([p[:, 0], p[:, 1], np.full(len(p), z)], -1) for z in (.0, -TH)]); L = []
    for i in range(len(p) - 1): q = S[:, i:i + 2]; c = p.mean(0); m = loft(q.transpose(1, 0, 2), cap=False, closed=False); mid = m.P.mean(0); N = normals(m, 3)[0]; m = m if N[:2] @ (c - mid[:2]) > 0 else m.flip(); L.append(m)
    return join(L)
def bar(a, b, w=.020, d=.030, z=-.10): # a glazing bar with softened edges
    a, b = A(*a), A(*b); l = np.linalg.norm(b - a); m = rbox(w, l, d, .007, 1, 2).uv(turn=True).rot('z', -np.arctan2((b - a)[0], (b - a)[1])); return m.move((a + b)[0] / 2, (a + b)[1] / 2, z)
def sash(w, h, x, y, cols=2, rows=2, z=-.10, fr=.045): # one sash: frame and bars; returns wood, glass
    L = [bar((x + s * (w - fr) / 2, y), (x + s * (w - fr) / 2, y + h), fr, .038, z) for s in (1, -1)] + [bar((x - w / 2, y + q), (x + w / 2, y + q), fr, .038, z) for q in (fr / 2, h - fr / 2)]; L += [bar((x - w / 2 + w * i / cols, y), (x - w / 2 + w * i / cols, y + h), z=z) for i in range(1, cols)] + [bar((x - w / 2, y + h * i / rows), (x + w / 2, y + h * i / rows), z=z) for i in range(1, rows)]; g = grid(2, 2, w - fr, h - fr).move(x, y + fr / 2, z); return L, [g]
def window(w, y0, h, parts=1, cols=2): # a sash window (or several side by side) in the wall's frame, centred on x 0
    P = [(-w / 2, y0), (w / 2, y0), (w / 2, y0 + h), (-w / 2, y0 + h), (-w / 2, y0)]; wood = [reveal(P)]; gl = []; wood.append(run([(w / 2, y0 - .0), (w / 2, y0 + h), (-w / 2, y0 + h), (-w / 2, y0 - .0)][::-1], CASE)); 
    wood += [rbox(w + .27, .030, .215, .010, [4, 1, 1]).move(0, y0 - .012, -.035), run([(-w / 2 - .09, y0 - .115), (w / 2 + .09, y0 - .115)], CASE)]; pw = w / parts
    for i in range(parts):
        x = -w / 2 + pw * (i + .5); 
        for a, b, z in ((y0 + h / 2 - .015, h / 2 + .015, -.135), (y0 + .015, h / 2 + .012, -.095)): l, g = sash(pw - (.05 if parts > 1 else .03), b, x, a, cols, 2, z); wood += l; gl += g
        if i: wood.append(rbox(.075, h, .12, .014, 1, 3).uv(turn=True).move(-w / 2 + pw * i, y0 + h / 2, -.09))
    return join(wood), join(gl)
def archpath(w, y0, h, n=20): r = w / 2; a = np.linspace(0, pi, n + 1); return np.concatenate([[(-w / 2, y0)], [( w / 2, y0)][::-1] if False else [(w / 2, y0)], np.stack([r * np.cos(a), y0 + h - r + r * np.sin(a)], -1), [(-w / 2, y0)]])
def archwin(w, y0, h, door=False, leaves=1): # a round headed window or pair of glazed doors
    P = dedup(archpath(w, y0, h)); r = w / 2; wood = [reveal(np.concatenate([P, P[:1]]))]; gl = []; arc = P[1:] ; wood.append(run(np.concatenate([[(-w / 2, y0)], arc[::-1]])[::1] if False else arc[::-1] if False else np.concatenate([arc, [(-w / 2, y0)]])[::-1], CASE)); fr = .055; z = -.10
    inner = lambda d: np.array([((r - d) * np.cos(t), y0 + h - r + (r - d) * np.sin(t), z) for t in np.linspace(0, pi, 25)]); hoop = inner(fr / 2); S = []; 
    for q, t in zip(hoop, np.linspace(0, pi, 25)): n = A(np.cos(t), np.sin(t), 0); pr = poly_round(fr, .042, .009, 3); S.append(np.stack([q + n * a + A(0, 0, b) for a, b in pr]))
    wood.append(fixout(loft(np.array(S), cap=True, turn=True))); ys = y0 + h - r; base = fr * (2.6 if door else 1)
    wood += [bar((s * (r - fr / 2), y0), (s * (r - fr / 2), ys), fr, .042, z) for s in (1, -1)] + [bar((-r, y0 + base / 2), (r, y0 + base / 2), base, .042, z), bar((-r + .03, ys), (r - .03, ys), .045, .040, z)]; n = 4 if h < 2.3 else 5; wood += [bar((-r + .03, y0 + base + (ys - y0 - base) * i / n), (r - .03, y0 + base + (ys - y0 - base) * i / n), z=z) for i in range(1, n)]
    if leaves == 2: wood += [bar((s * fr / 2, y0), (s * fr / 2, ys), fr * .98, .044, z) for s in (1, -1)] + [bar((s * (r / 2 + .012), y0 + base), (s * (r / 2 + .012), ys), z=z) for s in (1, -1)]; 
    else: wood.append(bar((0, y0), (0, ys), z=z))
    wood += [bar(((r * .30) * np.cos(t), ys + (r * .30) * np.sin(t)), ((r - .03) * np.cos(t), ys + (r - .03) * np.sin(t)), z=z) for t in (pi / 4, pi / 2, 3 * pi / 4)]; wood.append(tube([(r * .30 * np.cos(t), ys + r * .30 * np.sin(t), z) for t in np.linspace(0, pi, 16)], .011, 8, raw=True))
    p = P; c = p.mean(0); G = M(np.c_[np.r_[p, [c]], np.full(len(p) + 1, z)], [[i, (i + 1) % len(p), len(p)] for i in range(len(p))], np.r_[p, [c]]); gl.append(G)
    if not door: wood += [rbox(w + .27, .030, .215, .010, [3, 1, 1]).move(0, y0 - .012, -.035), run([(-w / 2 - .09, y0 - .115), (w / 2 + .09, y0 - .115)], CASE)]
    return join(wood), join(gl)
def dedup(p): k = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]; p = p[k]; return p[:-1] if np.linalg.norm(p[0] - p[-1]) < 1e-6 else p
def door(w=.84, h=2.04): # a closed four panel door
    wood = [run([(-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0)], CASE)]; z = -.02; s = .11; L = [rbox(s, h - .01, .040, .006, 1, 2).uv(turn=True).move(q * (w - s) / 2, h / 2, z) for q in (1, -1)] + [rbox(s * .9, h - .1, .038, .006, 1, 2).uv(turn=True).move(0, h / 2, z)]; L += [rbox(w - .04, b, .039, .006, 1, 2).move(0, y, z) for y, b in ((.11, .22), (.98, .16), (h - .06, .11))]; L.append(rbox(w - .02, h - .02, .014, .002, [12, 24, 1], 1).move(0, h / 2, z - .006)); k = join([knob(.026).move(w / 2 - .055, 1.0, z + .024), lathe([(.0004, .0), (.026, .0), (.028, .004), (.024, .007), (.0004, .008)], 24).rot('x', pi / 2).move(w / 2 - .055, 1.0, z + .018)]); return join(wood + L), k
BASE = np.array([(0, 0), (0, .016), (.095, .016), (.110, .012), (.122, .013), (.132, .008), (.138, .006), (.140, 0)])
CROWN = np.array([(0, 0), (0, .012), (.012, .014), (.030, .030), (.052, .060), (.064, .068), (.066, .084), (.080, .086), (.080, 0)])
def skirt(W, D, H, gaps): # baseboards and crown. gaps: {wall: [(from, to)]}
    L = []; 
    for w, l in (('n', W), ('s', W), ('e', D), ('w', D)):
        x = -l / 2; cuts = sorted(gaps.get(w, [])) + [(l / 2, l / 2)]
        for a, b in cuts:
            if a - x > .02: L.append(place(straight(x, a, 0, BASE, 1), w, 0, W, D) if w in 'nw' or True else None)
            x = b
        L.append(place(straight(-l / 2, l / 2, H, CROWN, -1), w, 0, W, D))
    return join(L)
def straight(a, b, y, prof, up): S = np.stack([np.stack([np.full(len(prof), x), y + up * prof[:, 0], prof[:, 1]], -1) for x in np.linspace(a, b, max(2, int((b - a) / .5) + 1))]); return out_z(loft(S, cap=False, closed=False, turn=True))
def fireplace(H): # in the wall's frame. A chimney breast .32 deep with a tiled surround and a painted mantel
    B = .78; Dp = .32; o = .40; oh = .70; rr = .018; L = []
    arc = lambda cx, cz, a0, a1: [(cx + rr * np.cos(t), cz + rr * np.sin(t)) for t in np.linspace(a0, a1, 5)]
    full = np.array([(-B, 0)] + [(-B + rr - rr * np.cos(t), Dp - rr + rr * np.sin(t)) for t in np.linspace(0, pi / 2, 5)] + [(B - rr + rr * np.sin(t), Dp - rr + rr * np.cos(t)) for t in np.linspace(0, pi / 2, 5)] + [(B, 0)])
    def wallof(pl, y0, y1): S = np.stack([np.stack([pl[:, 0], np.full(len(pl), y), pl[:, 1]], -1) for y in np.linspace(y0, y1, 8)]); m = loft(S, cap=False, closed=False); N = normals(m, 3); q = m.P - A(0, 0, .0); return m if ((N * (q - A(0, 0, .1)) * [1, 0, 1]).sum() > 0) else m.flip()
    h = len(full) // 2; L += [wallof(full, oh, H), wallof(np.concatenate([full[:h], [(-o, Dp)]]), 0, oh), wallof(np.concatenate([[(o, Dp)], full[h:]]), 0, oh)]
    sof = lambda x0, x1, y, z0, z1, up: (lambda m: m if normals(m, 3)[0, 1] * up > 0 else m.flip())(M([(x0, y, z0), (x1, y, z0), (x0, y, z1), (x1, y, z1)], [[0, 1, 2], [2, 1, 3]], [(x0, z0), (x1, z0), (x0, z1), (x1, z1)])); br = []
    zb = -.16; bx = .27 # the back is narrower
    def panel(a, b, y0=0, y1=oh, nn=None): m = M([(a[0], y0, a[1]), (b[0], y0, b[1]), (a[0], y1, a[1]), (b[0], y1, b[1])], [[0, 1, 2], [2, 1, 3]], [(0, y0), (np.hypot(a[0] - b[0], a[1] - b[1]), y0), (0, y1), (np.hypot(a[0] - b[0], a[1] - b[1]), y1)]); N = normals(m, 3)[0]; return m if N @ A(*nn) > 0 else m.flip()
    br += [panel((-bx, zb), (bx, zb), nn=(0, 0, 1)), panel((-o, Dp), (-bx, zb), nn=(1, 0, .4)), panel((bx, zb), (o, Dp), nn=(-1, 0, .4)), sof(-o, o, oh, zb, Dp, -1), sof(-o, o, .035, zb, Dp, 1)]
    t = .014; T = [];
    for w, hh, x, y in ((.20, 1.0, -.50, .5), (.20, 1.0, .50, .5), (.802, .30, 0, .85)): m = rbox(w, hh, t, .003, 1, 2).move(x, y, Dp + t / 2); m.U = np.stack([m.P[:, 0] + m.P[:, 2], m.P[:, 1]], -1); T.append(m)
    he = slab(poly_round(1.56, .46, .02), .036, .010).move(0, .018, Dp + .14); T.append(he)
    W = [rbox(.155, 1.02, .055, .008, [1, 3, 1]).uv(turn=True).move(s * .675, .54, Dp + .027) for s in (1, -1)] + [rbox(.105, .74, .012, .005).uv(turn=True).move(s * .675, .56, Dp + .057) for s in (1, -1)] + [rbox(.175, .10, .070, .010).move(s * .675, .085, Dp + .033) for s in (1, -1)] + [rbox(1.505, .17, .062, .009, [12, 3, 1]).move(0, 1.105, Dp + .031), rbox(1.18, .075, .012, .005).move(0, 1.10, Dp + .064)]
    pr = np.array([(0, 0), (0, .066), (.010, .070), (.018, .084), (.034, .106), (.044, .112), (.046, .126), (.056, .128), (.056, 0)]); S = np.stack([np.stack([np.full(len(pr), x), 1.185 + pr[:, 0], Dp + pr[:, 1]], -1) for x in (-.755 - .0, .755)]); W.append(out_z(loft(S, cap=False, closed=False, turn=True))); W += [rbox(.012, .05, .115, .004).move(s * .757, 1.215, Dp + .055) for s in (1, -1)]; W.append(rbox(1.68, .040, .215, .013, [6, 1, 1]).move(0, 1.262, Dp + .09)); 
    logs = []; g = rng(3)
    for i, (x, y, z) in enumerate(((0, .085, .10), (.02, .085, -.02), (-.01, .172, .045), (.0, .25, .05))): q = np.linspace(-.24, .24, 7); r = (.045, .05, .045, .038)[i]; logs.append(tube(np.stack([q + x, y + g.normal(size=7) * .003, z + q * (.12 - .1 * i) + g.normal(size=7) * .003], -1), r, 16, raw=True, cap=True))
    iron = [tube([(s * .17, .045, .19), (s * .17, .06, .02), (s * .17, .05, -.09)], .008, 7) for s in (1, -1)] + [tube([(s * .17, .035, .19), (s * .17, .16, .20), (s * .17, .235, .20)], [.012, .008, .008], 8) for s in (1, -1)] + [lathe(smooth([(.0004, 0), (.014, .006), (.017, .016), (.010, .027), (.0004, .032)], 4), 14).move(s * .17, .232, .20) for s in (1, -1)]
    return {'breast': join(L), 'brick': join(br), 'tile': join(T), 'trim': join(W), 'birch': join(logs), 'iron': join(iron)}
def outline(kind, w, y0, h): return [[float(a), float(b)] for a, b in (dedup(archpath(w, y0, h, 24)) if kind == 'arch' else [(-w / 2, y0), (w / 2, y0), (w / 2, y0 + h), (-w / 2, y0 + h)])]
def do_cottage():
    W, D, H = 5.8, 4.8, 2.68; op = [('n', 0, 'sash', 2.70, .66, 1.56, 3, 2), ('e', -1.62, 'sash', .72, .66, 1.56, 1, 2), ('e', 1.62, 'sash', .72, .66, 1.56, 1, 2)]; trim = []; glass = []; o = []
    for w, at, kind, ww, y0, h, parts, cols in op: a, g = window(ww, y0, h, parts, cols); trim.append(place(a, w, at, W, D)); glass.append(place(g, w, at, W, D)); o.append({'wall': w, 'at': at, 'w': ww, 'y': y0, 'h': h, 'path': outline(kind, ww, y0, h)})
    d, k = door(); trim.append(place(d, 'w', 1.45, W, D)); k = place(k, 'w', 1.45, W, D); f = fireplace(H); f = {s: place(m, 'e', 0, W, D) for s, m in f.items()}; trim += [f.pop('trim'), skirt(W, D, H, {'e': [(-.78, .78)], 'w': [(-1.45 - .51, -1.45 + .51)]})]; beam = join([rbox(.13, .14, D, .014, [1, 1, 8], 3).move(x, H - .068, 0) for x in (-1.45, 0, 1.45)]); beam.U = beam.U[:, ::-1]; return {'parts': {'trim': join(trim), 'glass': join(glass), 'metal': k, 'beam': beam, **f}, 'box': [[W / 2 - .16, .86, -.59, .16, .86, .19], [W / 2 - .16, .86, .59, .16, .86, .19], [W / 2 - .16, 1.70, 0, .16, 1.0, .78], [W / 2 - .30, 1.255, 0, .125, .03, .84], [W / 2 - .42, .018, 0, .23, .018, .78]] + [[x, H - .07, 0, .065, .07, D / 2] for x in (-1.45, 0, 1.45)], 'dim': [W, H, D], 'open': o, 'doors': [{'wall': 'w', 'at': 1.45, 'w': 1.02}], 'top': [[W / 2 - .30, 1.282, 0, .07, .72]], 'solid': [[W / 2 - .19, 0, .19, .84]]}
def do_studio():
    W, D, H = 6.6, 5.4, 3.05; op = [('n', x, 'arch', 1.12, .42, 2.12) for x in (-1.95, 0, 1.95)] + [('e', .2, 'archdoor', 1.86, .0, 2.56)]; trim = []; glass = []; o = []
    for w, at, kind, ww, y0, h in op: a, g = archwin(ww, y0, h, kind == 'archdoor', 2 if kind == 'archdoor' else 1); trim.append(place(a, w, at, W, D)); glass.append(place(g, w, at, W, D)); o.append({'wall': w, 'at': at, 'w': ww, 'y': y0, 'h': h, 'path': outline('arch', ww, y0, h)})
    d, k = door(.86, 2.1); trim.append(place(d, 'w', 1.75, W, D)); k = place(k, 'w', 1.75, W, D); kn = join([tube([(s * .045, 1.02, -.075), (s * .045, 1.02, -.045), (s * .075, 1.02, -.040), (s * .15, 1.015, -.042)], .008, 8) for s in (1, -1)]); k = join([k, place(kn, 'e', .2, W, D)]); trim.append(skirt(W, D, H, {'e': [(.2 - 1.03, .2 + 1.03)], 'w': [(-1.75 - .52, -1.75 + .52)]})); beam = join([rbox(.16, .18, D, .018, [1, 1, 8], 3).move(x, H - .088, 0) for x in (-1.98, -.66, .66, 1.98)]); beam.U = beam.U[:, ::-1]; return {'parts': {'trim': join(trim), 'glass': join(glass), 'metal': k, 'beam': beam}, 'box': [[x, H - .09, 0, .08, .09, D / 2] for x in (-1.98, -.66, .66, 1.98)], 'dim': [W, H, D], 'open': o, 'doors': [{'wall': 'w', 'at': 1.75, 'w': 1.06}, {'wall': 'e', 'at': .2, 'w': 2.06}], 'solid': []}
