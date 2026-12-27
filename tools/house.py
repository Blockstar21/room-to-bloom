# The whole house: every room's shell, and everything that is fixed to it (doors, knobs, cabinets, sinks, tubs, switches). Each fixture can come in several shapes; js/fix.js swaps them.
from shape import *; from pieces import *; from rooms import CASE, BASE, CROWN, run, out_z, place, reveal, bar, sash, archwin, archpath, dedup, outline, straight, fireplace, TH
SPLIT = {'n': 1, 's': -1, 'e': 1, 'w': -1} # which way a wall's own x runs in the room
def spot(wall, u, y, z, W, D, rz=0): # a place on a wall (u is the wall's own x) as x, y, z, turn, roll in the room
    p = {'n': (u, y, -D / 2 + z, 0), 's': (-u, y, D / 2 - z, pi), 'e': (W / 2 - z, y, u, -pi / 2), 'w': (-W / 2 + z, y, -u, pi / 2)}[wall]; return [round(float(v), 4) for v in p] + ([round(rz, 4)] if rz else [])
def win_(w, y0, h, kind, parts=1, cols=2, rows=2): # casing and sill, the window's own frame, the glass
    P = [(-w / 2, y0), (w / 2, y0), (w / 2, y0 + h), (-w / 2, y0 + h), (-w / 2, y0)]; floor_ = y0 < .05; T = [run([(-w / 2, y0), (-w / 2, y0 + h), (w / 2, y0 + h), (w / 2, y0)], CASE)] if kind != 'light' else []; S = [reveal(P)]; gl = []
    if not floor_ and kind != 'light': T += [rbox(w + .27, .030, .215, .010, [4, 1, 1]).move(0, y0 - .012, -.035), run([(-w / 2 - .09, y0 - .115), (w / 2 + .09, y0 - .115)], CASE)]
    pw = w / parts
    for i in range(parts):
        x = -w / 2 + pw * (i + .5)
        if kind == 'sash':
            for a, b, z in ((y0 + h / 2 - .015, h / 2 + .015, -.135), (y0 + .015, h / 2 + .012, -.095)): l, g = sash(pw - (.05 if parts > 1 else .03), b, x, a, cols, rows, z); S += l; gl += g
        elif kind == 'french':
            l, g = sash(pw - .008, h - .02, x, y0 + .01, cols, rows, -.09, .085); S += l + [bar((x - pw / 2 + .04, y0 + .13), (x + pw / 2 - .04, y0 + .13), .26, .040, -.09)]; gl += g
        else: l, g = sash(pw - (.05 if parts > 1 else .02), h - .02, x, y0 + .01, cols, rows, -.10, .045); S += l; gl += g
        if i and kind != 'french': S.append(rbox(.075, h, .12, .014, 1, 3).uv(turn=True).move(-w / 2 + pw * i, y0 + h / 2, -.09))
    return join(T) if T else None, join(S), join(gl)
def skylight(w, d, H): # a deep, square hole in the ceiling with a glazed top
    q = .34; L = []
    for a, b in (((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))):
        a, b = A(*a), A(*b); l = np.linalg.norm(b - a); m = M([(a[0], H, a[1]), (b[0], H, b[1]), (a[0], H + q, a[1]), (b[0], H + q, b[1])], [[0, 1, 2], [2, 1, 3]], [(0, 0), (l, 0), (0, q), (l, q)]); n = normals(m, 3)[0]; c = -(a + b) / 2; L.append(m if n[0] * c[0] + n[2] * c[1] > 0 else m.flip())
    fr = [rbox(w + .16, .024, .085, .008, [4, 1, 1]).move(0, H - .010, s * (d / 2 + .036)) for s in (1, -1)] + [rbox(.085, .024, d + .02, .008, [1, 1, 4]).uv(turn=True).move(s * (w / 2 + .036), H - .010, 0) for s in (1, -1)]; bars = [rbox(w, .05, .045, .008, [4, 1, 1]).move(0, H + q - .02, z) for z in ([0] if d < 1.2 else [-d / 6, d / 6])] + [rbox(.045, .05, d, .008, [1, 1, 4]).move(0, H + q - .02, 0)]; g = M([(-w / 2, H + q, -d / 2), (w / 2, H + q, -d / 2), (-w / 2, H + q, d / 2), (w / 2, H + q, d / 2)], [[0, 1, 2], [2, 1, 3]], [(0, 0), (1, 0), (0, 1), (1, 1)]); return join(fr), join(L + bars), g
def groove(w, h, step=.07, z=.0, gw=.007, gd=.005): # tongue and groove boards, standing, facing +z, from 0 up
    n = max(1, round(w / step)); xs = []; zs = []
    for i in range(n): a = -w / 2 + w * i / n; b = -w / 2 + w * (i + 1) / n; xs += [a + .0005, a + gw * .5, a + gw, b - .0006]; zs += [z - gd, z - gd * .55, z, z]
    xs, zs = np.array(xs), np.array(zs); S = np.stack([np.stack([xs, np.full(len(xs), y), zs], -1) for y in np.linspace(0, h, 3)]); m = loft(S, cap=False, closed=False, turn=True); return m if normals(m, 3)[:, 2].sum() > 0 else m.flip()
RAIL = np.array([(0, 0), (0, .012), (.012, .014), (.022, .026), (.040, .030), (.050, .028), (.054, .020), (.054, 0)])
def wains(style, W, D, H, wins, doors, hw=.98, skip={}): # panelling round the lower wall
    L = []
    for wl, l in (('n', W), ('s', W), ('e', D), ('w', D)):
        ob = [(SPLIT[wl] * d[1] - d[2] / 2 - .088, SPLIT[wl] * d[1] + d[2] / 2 + .088, 0) for d in doors if d[0] == wl] + [(SPLIT[wl] * o['at'] - o['w'] / 2 - .10, SPLIT[wl] * o['at'] + o['w'] / 2 + .10, max(0, o['y'] - .135)) for o in wins if o['wall'] == wl and o['y'] < hw + .1] + [(a, b, 0) for a, b in skip.get(wl, [])]; x = -l / 2
        seg = []
        for a, b, h in sorted(ob):
            if a - x > .05: seg.append((x, a, hw))
            if h > .3: seg.append((max(a, -l / 2), min(b, l / 2), min(hw, h)))
            x = max(x, b)
        if l / 2 - x > .05: seg.append((x, l / 2, hw))
        for a, b, h in seg:
            w = b - a; c = (a + b) / 2; q = []; full = h == hw; top = h - (.05 if full else 0)
            if style == 'bead': q.append(groove(w, top - .10, .076, .013).move(c, .10, 0))
            else:
                g = grid(2, 2, w, top - .10).move(c, .10, .007); q.append(g); n = max(1, round(w / (.46 if style == 'batten' else .62))); sw = .062 if style == 'batten' else .085; r = lambda ww, hh, x_, y_, t=.017: rbox(ww, hh, t, .003, 1, 2).move(x_, y_, t / 2)
                q += [r(sw, top - .12, a + sw / 2 + (w - sw) * i / n, (top + .12) / 2).uv(turn=True) for i in range(n + 1)] + [r(w, .085, c, top - .042, .018), r(w, .07, c, .165, .018)]
                if style == 'panel': 
                    for i in range(n):
                        pw = (w - sw) / n - sw - .036; ph = top - .27 - .036
                        if pw > .08 and ph > .1: q.append(rbox(pw, ph, .014, .0065, 1, 2).move(a + sw / 2 + (w - sw) * (i + .5) / n, .20 + (top - .285) / 2, .010))
            if full: q.append(straight(a, b, h - .05, RAIL, 1))
            L.append(place(join(q), wl, 0, W, D))
    return {'parts': {'wood': join(L)}}
def shell(W, D, H, wins, doors, sky=[], crown=True, base=True, gaps={}, casing=True):
    trim, sa, gl, op, dr = [], [], [], [], []; g = {k: list(v) for k, v in gaps.items()}
    for o in wins:
        wl, at, w, y, h = o['wall'], o['at'], o['w'], o['y'], o['h']; k = o.get('kind', 'sash')
        if k in ('arch', 'archdoor'): s, q = archwin(w, y, h, k == 'archdoor', 2 if k == 'archdoor' else 1); t = None
        elif k == 'bay': t = s = q = None
        else: t, s, q = win_(w, y, h, k, o.get('parts', 1), o.get('cols', 2), o.get('rows', 2))
        if t: trim.append(place(t, wl, at, W, D))
        if s: sa.append(place(s, wl, at, W, D)); gl.append(place(q, wl, at, W, D))
        op.append({'wall': wl, 'at': at, 'w': w, 'y': y, 'h': h, 'kind': k, 'path': outline('arch' if 'arch' in k else 'sash', w, y, h)})
        if y < .1: g.setdefault(wl, []).append((SPLIT[wl] * at - w / 2 - .088, SPLIT[wl] * at + w / 2 + .088))
    for x, z, w, d in sky: t, s, q = skylight(w, d, H); trim.append(t.move(x, 0, z)); sa.append(s.move(x, 0, z)); gl.append(q.move(x, 0, z)); op.append({'wall': 'c', 'x': x, 'z': z, 'w': w, 'd': d, 'kind': 'sky'})
    for wl, at, w, h, to in doors:
        if casing: trim.append(place(run([(-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0)], CASE), wl, at, W, D))
        g.setdefault(wl, []).append((SPLIT[wl] * at - w / 2 - .088, SPLIT[wl] * at + w / 2 + .088)); dr.append({'wall': wl, 'at': at, 'w': w, 'h': h, 'to': to})
    L = []
    for w, l in (('n', W), ('s', W), ('e', D), ('w', D)):
        x = -l / 2
        if base:
            for a, b in sorted(g.get(w, [])) + [(l / 2, l / 2)]:
                if a - x > .02: L.append(place(straight(x, a, 0, BASE, 1), w, 0, W, D))
                x = max(x, b)
        if crown: L.append(place(straight(-l / 2, l / 2, H, CROWN, -1), w, 0, W, D))
    trim += L; P = {}
    if trim: P['trim'] = join(trim)
    if sa: P['sash'] = join(sa); P['glass'] = join(gl)
    return {'parts': P, 'dim': [W, H, D], 'open': op, 'doors': dr, 'solid': [], 'box': []}
def beams(W, D, H, n, along='z', w=.13, h=.14):
    if along == 'z': m = join([rbox(w, h, D, .014, [1, 1, 8], 3).move(-W / 2 + W * (i + .5) / n, H - h / 2 + .002, 0) for i in range(n)]); m.U = m.U[:, ::-1]; b = [[-W / 2 + W * (i + .5) / n, H - h / 2, 0, w / 2, h / 2, D / 2] for i in range(n)]
    else: m = join([rbox(W, h, w, .014, [8, 1, 1], 3).move(0, H - h / 2 + .002, -D / 2 + D * (i + .5) / n) for i in range(n)]); b = [[0, H - h / 2, -D / 2 + D * (i + .5) / n, W / 2, h / 2, w / 2] for i in range(n)]
    return {'parts': {'wood': m}, 'box': b}
# ---- doors: a leaf in its own frame, the wall's face at z 0, hinged on the left, .84 by 2.04
def leaf_(w, h, style):
    z = -.022; s = .11; t = .040; V = lambda x, ww=s: rbox(ww, h - .01, t, .006, 1, 2).uv(turn=True).move(x, h / 2, z); R = lambda y, b, ww=None: rbox(ww or w - .04, b, t - .001, .006, [6, 1, 1], 2).move(0, y, z); P = {}; fill_ = lambda y0, y1, x0=-w / 2 + s - .01, x1=w / 2 - s + .01, d=.014, off=-.008: rbox(x1 - x0, y1 - y0, d, .002, [8, 12, 1], 1).uv(turn=True).move((x0 + x1) / 2, (y0 + y1) / 2, z + off)
    rais = lambda x0, x1, y0, y1: rbox(x1 - x0 - .05, y1 - y0 - .05, .024, .010, 1, 3).uv(turn=True).move((x0 + x1) / 2, (y0 + y1) / 2, z)
    if style == 'panel': c = w / 2 - s; L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), V(0, .10), R(.11, .22), R(.98, .16), R(h - .06, .11), fill_(.1, h - .1)] + [rais(a, b, y0, y1) for a, b in ((-c, -.05), (.05, c)) for y0, y1 in ((.22, .90), (1.06, h - .115))]
    elif style == 'shaker': L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), R(.11, .22), R(.98, .12), R(h - .06, .11), fill_(.1, h - .1)]
    elif style == 'five': L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), R(.10, .20)] + [R(.20 + (h - .32) * (i + 1) / 5 + .0, .085) for i in range(4)] + [R(h - .06, .11), fill_(.1, h - .1)]
    elif style == 'plank': L = [rbox((w - .012) / 6 - .004, h - .012, .034, .006, 1, 2).uv(turn=True).move(-w / 2 + .006 + (w - .012) * (i + .5) / 6, h / 2, z) for i in range(6)] + [rbox(w - .10, .13, .022, .005, [6, 1, 1]).move(0, y, z + .026) for y in (.30, h - .30)]
    elif style == 'glass':
        L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), R(.13, .26), R(h - .06, .11)] + [rbox(.022, h - .36, .034, .005, 1, 1).move(x, h / 2 + .07, z) for x in (0,)] + [rbox(w - .2, .022, .034, .005, 1, 1).move(0, .26 + (h - .37) * (i + 1) / 5, z) for i in range(4)]; P['frost'] = fill_(.24, h - .1, d=.006, off=0)
    P['wood'] = join(L); return P
def do_dr_panel(): return {'parts': leaf_(.84, 2.04, 'panel')}
def do_dr_shaker(): return {'parts': leaf_(.84, 2.04, 'shaker')}
def do_dr_five(): return {'parts': leaf_(.84, 2.04, 'five')}
def do_dr_plank(): return {'parts': leaf_(.84, 2.04, 'plank')}
def do_dr_glass(): return {'parts': leaf_(.84, 2.04, 'glass')}
def front_(kind): # the front door, .96 by 2.10
    w, h, s, z = .96, 2.10, .13, -.024; t = .046; V = lambda x, ww=s: rbox(ww, h - .01, t, .007, 1, 2).uv(turn=True).move(x, h / 2, z); R = lambda y, b: rbox(w - .04, b, t - .001, .007, [6, 1, 1], 2).move(0, y, z); P = {}; c = w / 2 - s
    if kind == 'half': L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), R(.13, .26), R(1.0, .16), R(h - .075, .14)] + [rbox(c * 2 + .02, .68, .014, .002, 1, 1).move(0, .59, z - .010)] + [rbox(c - .07, .56, .028, .012, 1, 3).uv(turn=True).move(q * (c / 2 + .01), .59, z) for q in (1, -1)] + [rbox(.10, .68, t - .002, .006, 1, 2).uv(turn=True).move(0, .59, z)] + [rbox(.022, .9, .034, .005, 1, 1).move(x, 1.52, z) for x in (-c / 3, c / 3)] + [rbox(c * 2, .022, .034, .005, 1, 1).move(0, y, z) for y in (1.37, 1.66)]; P['frost'] = rbox(c * 2 + .02, .92, .006, .001, 1, 1).move(0, 1.52, z)
    elif kind == 'craft': L = [V(w / 2 - s / 2 - .002), V(-w / 2 + s / 2 + .002), R(.13, .26), R(1.46, .13), R(h - .075, .14), rbox(w - .06, .05, .085, .010, [6, 1, 1]).move(0, 1.50, z + .03)] + [rbox(.09, 1.25, t - .002, .006, 1, 2).uv(turn=True).move(x, .8, z) for x in (-c / 3, c / 3)] + [rbox(c * 2 + .02, 1.28, .014, .002, 1, 1).move(0, .82, z - .008)] + [rbox(.026, .5, .034, .005, 1, 1).move(x, 1.76, z) for x in (-c / 3, c / 3)]; P['frost'] = rbox(c * 2 + .02, .46, .006, .001, 1, 1).move(0, 1.75, z)
    else: L = [rbox((w - .012) / 5 - .004, h - .012, .040, .007, 1, 2).uv(turn=True).move(-w / 2 + .006 + (w - .012) * (i + .5) / 5, h / 2, z) for i in range(5)] + [tube([(.17 * np.cos(q), 1.62 + .17 * np.sin(q), z + .024) for q in np.linspace(0, 2 * pi, 40, endpoint=False)], .016, 10, closed=True, raw=True)]; P['frost'] = slab(oval(.31, .31, 40), .006, .002).rot('x', pi / 2).move(0, 1.62, z + .021)
    P['wood'] = join(L); return P
def do_df_half(): return {'parts': front_('half')}
def do_df_craft(): return {'parts': front_('craft')}
def do_df_round(): return {'parts': front_('round')}
# ---- things for the hand: knobs, levers, pulls, hooks, plates. The surface they sit on is z 0
rose_ = lambda r=.028: lathe([(.0004, 0), (r * .95, 0), (r, .004), (r * .88, .008), (.0004, .009)], 28).rot('x', pi / 2)
def do_kn_round(): return {'parts': {'metal': join([rose_(), knob(.026).move(0, 0, .010)])}}
def do_kn_lever(): return {'parts': {'metal': join([rose_(.026), tube([(0, 0, .004), (0, 0, .045), (-.012, 0, .055), (-.06, .002, .056), (-.115, -.003, .054)], [.010, .010, .0095, .008, .0085], 12)])}}
def do_kn_glass(): return {'parts': {'metal': join([rose_(.027), lathe([(.0004, .006), (.011, .006), (.010, .022), (.0004, .022)], 16).rot('x', pi / 2)]), 'crystal': lathe([(.0004, .018), (.014, .020), (.0255, .032), (.027, .040), (.022, .052), (.010, .058), (.0004, .059)], 12).rot('x', pi / 2)}}
def do_kn_porcelain(): return {'parts': {'metal': rose_(.027), 'ceramic': lathe(smooth([(.0004, .006), (.011, .008), (.011, .020), (.025, .032), (.026, .044), (.016, .056), (.0004, .059)], 5), 32).rot('x', pi / 2)}}
def do_pl_bar(): return {'parts': {'metal': join([tube([(-.075, 0, .030), (.075, 0, .030)], .0055, 12, n=2)] + [tube([(s * .055, 0, 0), (s * .055, 0, .030)], .0045, 10, n=2) for s in (1, -1)])}}
def do_pl_arch(): return {'parts': {'metal': join([tube([(-.064, 0, .0), (-.060, 0, .018), (-.035, 0, .030), (0, 0, .034), (.035, 0, .030), (.060, 0, .018), (.064, 0, 0)], [.0065, .005, .0048, .0055, .0048, .005, .0065], 12)] + [lathe([(.0004, 0), (.011, 0), (.011, .003), (.0004, .004)], 18).rot('x', pi / 2).move(s * .064, 0, 0) for s in (1, -1)])}}
def do_pl_cup(): # a bin pull
    a = np.linspace(0, pi, 19); S = []
    for k in np.linspace(0, 1, 8): r = .044; q = k * pi / 2; S.append(np.stack([np.cos(a) * r * np.cos(q * .96), -.012 + np.sin(a) * .030 * np.cos(q * .96) + 0 * a, np.sin(q) * .026 * np.sin(a) ** .4 + .001], -1))
    m = loft(np.array(S), cap=False, closed=False); N = normals(m, 3); m = m if N[:, 2].sum() > 0 else m.flip(); b = m.copy().flip(); b.P = b.P - A(0, 0, .0016); return {'parts': {'metal': join([m, b, rbox(.092, .010, .004, .0018).move(0, .016, .002), tube([(-.044, -.012, .002), (.044, -.012, .002)], .0022, 6, n=2)])}}
def do_pl_knob(): return {'parts': {'metal': join([lathe([(.0004, 0), (.010, 0), (.010, .002), (.0004, .003)], 18).rot('x', pi / 2), knob(.0155)])}}
def do_pl_crystal(): return {'parts': {'metal': lathe([(.0004, 0), (.010, 0), (.008, .010), (.0004, .012)], 16).rot('x', pi / 2), 'crystal': lathe([(.0004, .008), (.009, .009), (.017, .018), (.017, .022), (.010, .030), (.0004, .031)], 10).rot('x', pi / 2)}}
def do_pl_leather(): return {'parts': {'leather': join([rbox(.022, .085, .003, .0014, [1, 6, 1], 2).bend(lambda P: np.stack([P[:, 0], P[:, 1] - .02, P[:, 2] + .004 + .013 * np.clip(1 - (P[:, 1] / .0425) ** 2, 0, 1)], -1))]), 'metal': lathe([(.0004, 0), (.006, 0), (.006, .003), (.0004, .004)], 14).rot('x', pi / 2).move(0, .014, .012)}}
def plate_(kind):
    p = rbox(.074, .118, .006, .0028, 1, 3).move(0, 0, .003); sc = [lathe([(.0004, 0), (.0035, 0), (.003, .0014), (.0004, .0018)], 10).rot('x', pi / 2).move(0, y, .006) for y in ((.030, -.030) if kind == 'toggle' else (.048, -.048))]
    if kind == 'toggle': b = join([rbox(.012, .026, .003, .001).move(0, 0, .0065), rbox(.0085, .018, .013, .003, 1, 2).rot('x', -.5).move(0, .003, .011)])
    elif kind == 'rocker': b = join([rbox(.033, .066, .005, .002, 1, 2).rot('x', .05).move(0, 0, .0066)])
    elif kind == 'button': b = join([lathe([(.0004, 0), (.008, 0), (.0078, .005), (.0004, .006)], 18).rot('x', pi / 2).move(0, y, .005) for y in (.014, -.014)])
    else: b = join([rbox(.033, .030, .004, .010, 1, 4).move(0, y, .0062) for y in (.0195, -.0195)] + [rbox(.0022, .008, .002, .0004, 1, 1).move(x, y + .003, .0078).tint((.25, .24, .22)) for y in (.0195, -.0195) for x in (-.006, .006)])
    return {'parts': {'metal': join([p] + sc), 'button': b}}
def do_sw_toggle(): return plate_('toggle')
def do_sw_rocker(): return plate_('rocker')
def do_sw_button(): return plate_('button')
def do_ou_plain(): return plate_('outlet')
def do_ve_grille(): return {'parts': {'metal': join([rbox(.30, .012, .008, .003, 1, 2).move(0, s * .069, .004) for s in (1, -1)] + [rbox(.012, .15, .008, .003, 1, 2).move(s * .144, 0, .004) for s in (1, -1)] + [rbox(.276, .0045, .006, .0015, 1, 1).rot('x', .5).move(0, -.058 + i * .0116, .004) for i in range(11)])}, 'box': []}
# ---- window dressing, one metre tall and wide: stretched to fit
def do_roman(): # a flat folded shade
    S = []; n = 5; ys = []; zs = []
    for i in range(n): y0 = -i / n * .52; ys += [y0, y0 - .52 / n * .92, y0 - .52 / n * 1.18, y0 - .52 / n * 1.0]; zs += [.0, .006, .022, .012]
    ys += [-.53, -.60]; zs += [.012, .016]; ys, zs = np.array(ys), np.array(zs) + .006; S = np.stack([np.stack([np.full(len(ys), x), ys, zs], -1) for x in np.linspace(-.5, .5, 9)]); L = np.r_[0, np.cumsum(np.hypot(np.diff(ys), np.diff(zs)))]; U = np.stack(np.broadcast_arrays(np.linspace(-.5, .5, 9)[:, None], L[None]), -1); m = M(S.reshape(-1, 3), quads(9, len(ys)), U.reshape(-1, 2)); m = m if normals(m, 3)[:, 2].sum() > 0 else m.flip(); return {'parts': {'cloth': join([m, m.copy().flip()])}}
def do_blind(): return {'parts': {'slat': join([rbox(1.0, .003, .036, .0013, 1, 1).rot('x', .55).move(0, -.03 - i * .0305, .03) for i in range(32)] + [rbox(1.0, .034, .045, .006, 1, 2).move(0, -.012, .028), rbox(1.0, .016, .04, .005, 1, 2).move(0, -1.0, .03)] + [tube([(x, -.02, .049), (x, -1.0, .049)], .0011, 4, n=2) for x in (-.36, .36)])}}
def do_finial_ball(): return {'parts': {'metal': lathe(smooth([(.0004, 0), (.013, 0), (.010, .008), (.024, .022), (.024, .034), (.013, .046), (.0004, .048)], 4), 24).rot('z', -pi / 2)}}
# ---- faucets
def cross_(r=.022): return join([tube([(-r, 0, 0), (r, 0, 0)], [.0042, .0032, .0042], 10, n=4), tube([(0, 0, -r), (0, 0, r)], [.0042, .0032, .0042], 10, n=4)] + [lathe(smooth([(.0004, -.004), (.0048, -.002), (.0048, .002), (.0004, .004)], 3), 10).move(*p) for p in ((r, 0, 0), (-r, 0, 0), (0, 0, r), (0, 0, -r))] + [lathe(smooth([(.0004, -.012), (.008, -.012), (.007, 0), (.008, .006), (.0004, .010)], 4), 16)])
foot_ = lambda r=.024, h=.012: lathe(smooth([(.0004, 0), (r, 0), (r, h * .4), (r * .7, h), (.0004, h)], 4), 28)
def do_fa_arc(): return {'parts': {'metal': join([foot_(.027), tube([(0, 0, 0), (0, .18, 0), (0, .27, .012), (0, .335, .065), (0, .345, .125), (0, .31, .180), (0, .25, .195)], [.016, .0135, .0125, .012, .012, .0125, .0135], 16, n=8), lathe([(.0004, 0), (.0155, 0), (.0155, .055), (.0004, .056)], 20).move(0, .195, .196), tube([(.012, .075, 0), (.045, .080, 0), (.052, .10, -.002), (.066, .165, -.012)], [.009, .008, .0065, .0075], 12)])}}
def do_fa_bridge(): return {'parts': {'metal': join([foot_(.025).move(s * .10, 0, 0) for s in (1, -1)] + [tube([(s * .10, 0, 0), (s * .10, .075, 0)], .0105, 14, n=3) for s in (1, -1)] + [cross_(.034).move(s * .10, .098, 0) for s in (1, -1)] + [tube([(-.10, .052, 0), (.10, .052, 0)], .009, 14, n=3), tube([(0, .052, 0), (0, .20, 0), (0, .285, .03), (0, .30, .10), (0, .27, .165), (0, .225, .175)], [.013, .011, .0105, .0105, .011, .012], 16, n=8), lathe(smooth([(.0004, 0), (.014, .002), (.014, .02), (.0004, .024)], 3), 18).move(0, .205, .176)])}}
def do_fa_low(): return {'parts': {'metal': join([foot_(.03, .016), lathe(smooth([(.0004, 0), (.022, 0), (.021, .10), (.016, .115), (.0004, .118)], 4), 24), tube([(0, .075, 0), (0, .105, .08), (0, .11, .17), (0, .095, .205)], [.016, .0135, .012, .012], 14), tube([(0, .112, 0), (0, .135, -.01), (0, .165, .045)], [.010, .008, .0065], 10)])}}
def do_bf_arc(): return {'parts': {'metal': join([foot_(.022), tube([(0, 0, 0), (0, .10, 0), (0, .16, .025), (0, .165, .075), (0, .135, .10)], [.013, .011, .0105, .0105, .0115], 14, n=8)] + [join([foot_(.02), lathe(smooth([(.0004, 0), (.013, 0), (.011, .03), (.0004, .034)], 3), 16), tube([(0, .032, 0), (s * .022, .038, 0), (s * .055, .040, .004)], [.008, .006, .007], 10)]).move(s * .10, 0, 0) for s in (1, -1)])}}
def do_bf_cross(): return {'parts': {'metal': join([foot_(.022), tube([(0, 0, 0), (0, .085, 0), (0, .115, .03), (0, .11, .09), (0, .085, .105)], [.015, .012, .0115, .011, .012], 14, n=8), lathe(smooth([(.0004, 0), (.007, .002), (.009, .012), (.0004, .022)], 4), 14).move(0, .105, .006)] + [join([foot_(.021), lathe(smooth([(.0004, 0), (.012, 0), (.009, .03), (.0004, .034)], 3), 16), cross_(.027).move(0, .046, 0)]).move(s * .10, 0, 0) for s in (1, -1)])}}
def do_bf_low(): return {'parts': {'metal': join([rbox(.046, .11, .040, .010, 1, 4).move(0, .055, 0), rbox(.034, .018, .13, .007, 1, 3).rot('x', .06).move(0, .098, .062), rbox(.030, .010, .075, .004, 1, 3).rot('x', -.22).move(0, .124, .012)])}}
def do_tf_floor(): return {'parts': {'metal': join([foot_(.045, .012), tube([(0, 0, 0), (0, .70, 0), (0, .95, .0), (0, 1.03, .05), (0, 1.03, .16), (0, .985, .20)], [.014, .0135, .013, .013, .013, .0145], 16, n=8), tube([(-.055, .72, 0), (.055, .72, 0)], .012, 14, n=3)] + [cross_(.026).rot('z', pi / 2).move(s * .072, .72, 0) for s in (1, -1)] + [tube([(.03, .72, .012), (.05, .66, .03), (.052, .50, .032), (.045, .62, .03)], .005, 8), lathe(smooth([(.0004, 0), (.009, 0), (.011, .09), (.021, .12), (.021, .132), (.0004, .135)], 4), 18).rot('x', .35).move(.05, .74, .03)])}}
def do_tf_square(): return {'parts': {'metal': join([rbox(.11, .010, .11, .004, 1, 3).move(0, .005, 0), rbox(.036, .96, .036, .008, [1, 4, 1], 3).move(0, .48, 0), rbox(.036, .022, .21, .007, 1, 3).move(0, .955, .09), rbox(.020, .05, .06, .006, 1, 3).move(.03, .74, 0), tube([(-.03, .70, 0), (-.055, .74, 0), (-.05, .60, .01)], .005, 8), rbox(.022, .17, .022, .006, 1, 3).move(-.05, .80, .01)])}}
def do_sh_rain(): return {'parts': {'metal': join([rose_(.03), tube([(0, 0, 0), (0, .02, .12), (0, .005, .30), (0, -.03, .33)], .009, 12), lathe([(.0004, .012), (.012, .012), (.02, .006), (.11, .004), (.112, -.004), (.0004, -.006)][::-1], 40).move(0, -.045, .33), rose_(.05).move(0, -1.0, 0), tube([(0, -1.0, .01), (0, -1.0, .03)], .014, 14, n=2), tube([(0, -1.0, .03), (.05, -.985, .034)], [.007, .008], 10, n=3)])}}
def do_sh_classic(): return {'parts': {'metal': join([rose_(.03), tube([(0, 0, 0), (0, .06, .08), (0, .04, .17), (0, -.01, .20)], .008, 12), lathe(smooth([(.0004, 0), (.010, 0), (.014, .03), (.050, .065), (.052, .075), (.0004, .076)], 4), 32).rot('x', pi - .3).move(0, 0, .19), rose_(.06).move(0, -1.0, 0), cross_(.036).rot('x', pi / 2).move(0, -1.0, .045), tube([(0, -1.0, 0), (0, -1.0, .045)], .011, 12, n=2)])}}
# ---- cabinet fronts
def fr_(w, h, style): # one door or drawer front, its middle at 0, facing +z
    if style == 'flat': return rbox(w, h, .020, .0035, 1, 2).uv(turn=h > w).move(0, 0, .010)
    if h < .17: return join([rbox(w, h, .020, .0035, 1, 2).move(0, 0, .010)] + ([rbox(w - .05, h - .05, .010, .004, 1, 2).move(0, 0, .018)] if style == 'bead' else []))
    f, p = front(w, h, .020, .058 if style != 'glass' else .046, .003, 'wood'); L = [f.move(0, 0, .010)]
    if style == 'bead': L.append(groove(w - .110, h - .110, .045, .008, .005, .004).move(0, -h / 2 + .055, 0))
    elif style == 'shaker': L.append(rbox(w - .106, h - .106, .006, .001, [4, 5, 1], 1).uv(turn=True).move(0, 0, .006))
    return join(L)
def cab(units, style, depth, W, D, wall): # units: (u0, u1, y0, y1, kind). kinds: door (l or r hinge), pair, drawer, glass pair, blank. Returns wood, glass, and where the pulls go
    L = []; G = []; P = []; g = .0025
    for u0, u1, y0, y1, k in units:
        w = u1 - u0; c = (u0 + u1) / 2; m = (y0 + y1) / 2; st = style; up = y0 > 1.2
        if k == 'pair':
            for s in (-1, 1): L.append(fr_(w / 2 - g * 1.5, y1 - y0 - g * 2, st).move(c + s * w / 4, m, depth)); P.append((c + s * .032, (y0 + .10) if up else (y1 - .10), depth + .020, pi / 2, up)); 
            if st == 'glass': G += [rbox(w / 2 - .09, y1 - y0 - .09, .004, .001, 1, 1).move(c + s * w / 4, m, depth + .008) for s in (-1, 1)] + []
        elif k in 'lr': L.append(fr_(w - g * 2, y1 - y0 - g * 2, st).move(c, m, depth)); P.append(((u1 - .032) if k == 'l' else (u0 + .032), (y0 + .10) if up else (y1 - .10), depth + .020, pi / 2, up)); G += [rbox(w - .09, y1 - y0 - .09, .004, .001, 1, 1).move(c, m, depth + .008)] if st == 'glass' else []
        elif k == 'drawer': L.append(fr_(w - g * 2, y1 - y0 - g * 2, 'shaker' if st == 'glass' else st).move(c, m, depth)); P += [(c + o, m, depth + (.028 if style == 'bead' and y1 - y0 < .17 else .020 if y1 - y0 < .17 or style == 'flat' else .006), 0, up) for o in ((-w / 4, w / 4) if w > .7 else (0,))]
        elif k == 'blank': L.append(rbox(w, y1 - y0, .020, .003, 1, 1).move(c, m, depth + .008))
    pl = [spot(wall, u, y, z, W, D, rz) + ([] if rz else [0]) + ['up' if up else ''] for u, y, z, rz, up in P]; return [place(m, wall, 0, W, D) for m in L], [place(m, wall, 0, W, D) for m in G], pl
def carcass(u0, u1, y0, y1, depth, wall, W, D, open_=False, shelves=0): # the box behind the fronts
    w = u1 - u0; c = (u0 + u1) / 2; t = .018; L = []
    if open_: L = [rbox(t, y1 - y0, depth, .003, [1, 3, 1], 1).uv(turn=True).move(u0 + t / 2, (y0 + y1) / 2, depth / 2), rbox(t, y1 - y0, depth, .003, [1, 3, 1], 1).uv(turn=True).move(u1 - t / 2, (y0 + y1) / 2, depth / 2), rbox(w, y1 - y0, .010, .002, [3, 3, 1], 1).move(c, (y0 + y1) / 2, .006)] + [rbox(w - .01, .020, depth - .012, .004, [4, 1, 1], 2).move(c, y, depth / 2) for y in [y0 + .010, y1 - .010] + [y0 + (y1 - y0) * (i + 1) / (shelves + 1) for i in range(shelves)]]
    else: L = [rbox(w, y1 - y0, depth, .004, [3, 3, 2], 1).uv(turn=True).move(c, (y0 + y1) / 2, depth / 2)]
    return [place(m, wall, 0, W, D) for m in L]
toe = lambda u0, u1, depth, wall, W, D: place(rbox(u1 - u0 - .02, .105, .02, .003, [4, 1, 1], 1).move((u0 + u1) / 2, .052, depth - .075), wall, 0, W, D)
ledge = lambda u0, u1, z0, z1, wall, W, D, t=.034, y=.90, r=.008: place(rbox(u1 - u0, t, z1 - z0, r, [6, 1, 3], 3).move((u0 + u1) / 2, y + t / 2, (z0 + z1) / 2), wall, 0, W, D)
def flatuv(m, k=1): N = normals(m, .5); a = np.abs(N).argmax(1); U = m.P[:, [0, 2]].copy(); U[a == 0] = m.P[a == 0][:, [2, 1]]; U[a == 2] = m.P[a == 2][:, [0, 1]]; m.U = U * k; return m # stone runs through a counter without a seam
def wallrect(u0, u1, y0, y1, wall, W, D, t=.008): m = rbox(u1 - u0, y1 - y0, t, .0015, [max(1, int((u1 - u0) * 3)), max(1, int((y1 - y0) * 3)), 1], 1).move((u0 + u1) / 2, (y0 + y1) / 2, t / 2); m.U = np.stack([m.P[:, 0] + m.P[:, 2], m.P[:, 1]], -1); return place(m, wall, 0, W, D)
def boxof(wall, u0, u1, y0, y1, z0, z1, W, D): x, y, z, r = spot(wall, (u0 + u1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, W, D)[:4]; a, b = (u1 - u0) / 2, (z1 - z0) / 2; return [x, y, z] + ([a, (y1 - y0) / 2, b] if wall in 'ns' else [b, (y1 - y0) / 2, a])
def topof(wall, u0, u1, y, z0, z1, W, D, gap=0): b = boxof(wall, u0, u1, y, y, z0, z1, W, D); return [b[0], y, b[2], b[3], b[5]] + ([gap] if gap else [])
def solidof(wall, u0, u1, z1, W, D): b = boxof(wall, u0, u1, 0, 1, 0, z1, W, D); return [b[0], b[2], b[3], b[5]]
# ---- the big white things
def range_(): # .76 wide, its back at z 0
    w, d = .76, .64; en = [rbox(w, .80, d - .03, .010, [2, 2, 2], 3).move(0, .50, d / 2 - .015), rbox(w - .012, .105, .035, .010, 1, 3).move(0, .845, d - .012), rbox(w - .03, .50, .040, .014, 1, 4).move(0, .515, d + .004), rbox(w - .03, .145, .036, .014, 1, 4).move(0, .175, d + .002), rbox(w, .050, .05, .010, 1, 3).move(0, .945, .026)]; ir = [rbox(w - .01, .016, d - .04, .006, 1, 2).move(0, .906, d / 2)]
    for x in (-.19, .19):
        for z in (.17, .44): ir += [lathe(smooth([(.0004, 0), (.05, 0), (.052, .008), (.036, .014), (.0004, .015)], 3), 24).move(x, .914, z)]
        for z in (.05, .305, .575): ir.append(rbox(.34, .012, .012, .004, 1, 2).move(x, .938, z))
        for dx in (-.165, -.055, .055, .165): ir.append(rbox(.011, .012, .53, .004, 1, 2).move(x + dx, .938, .312))
        ir += [rbox(.012, .022, .012, .003, 1, 1).move(x + a, .925, z) for a in (-.16, .16) for z in (.055, .57)]
    mt = [tube([(-.31, 0, .045), (.31, 0, .045)], .0095, 14, n=2).move(0, .725, d + .02), tube([(-.31, 0, .045), (.31, 0, .045)], .0085, 14, n=2).move(0, .222, d + .02)] + [tube([(s * .28, y, d + .015), (s * .28, y, d + .065)], .0065, 10, n=2) for s in (1, -1) for y in (.725, .222)]
    for i in range(6): x = -.30 + i * .12; mt += [lathe(smooth([(.0004, 0), (.024, 0), (.024, .006), (.018, .010), (.017, .032), (.0004, .036)], 3), 24).rot('x', pi / 2).move(x, .845, d + .004)]
    gl = rbox(.46, .27, .004, .0018, 1, 2).move(0, .50, d + .025); return {'parts': {'enamel': join(en), 'iron': join(ir), 'metal': join(mt), 'dark': gl}, 'box': [[0, .46, d / 2, w / 2, .46, d / 2]], 'top': [[0, .945, d / 2, .30, .20]]}
def do_range(): return range_()
def hood_(kind): # its back at z 0, its lower edge at y 0, one metre up to the ceiling
    if kind == 'curve': K = [(0, .82, .50), (.05, .82, .50), (.075, .80, .485), (.20, .69, .42), (.40, .52, .345), (.65, .42, .305), (1.05, .40, .30)]
    elif kind == 'taper': K = [(0, .82, .50), (.12, .82, .50), (.121, .80, .485), (.55, .50, .34), (.551, .46, .31), (1.05, .46, .31)]
    else: K = [(0, .82, .50), (.16, .82, .50), (.161, .78, .46), (1.05, .78, .46)]
    ks = np.array(K); ys = np.array([k[0] for k in K]) if kind != 'curve' else np.linspace(0, 1.05, 22); w = np.interp(ys, ks[:, 0], ks[:, 1]); d = np.interp(ys, ks[:, 0], ks[:, 2]); S = [np.stack([o[:, 0], np.full(len(o), y), o[:, 1] + dd / 2], -1) for y, ww, dd in zip(ys, w, d) for o in (resample(poly_round(ww, dd, .018, 4), 72),)]; m = fixout(loft(np.array(S), cap=True)); m = flatuv(m); band = [tube(np.stack([o[:, 0], np.full(len(o), y), o[:, 1] + .25], -1), .010, 8, closed=True, raw=True) for y in ((.012, .10) if kind == 'curve' else (.012, .12)) for o in (resample(poly_round(.832, .512, .022, 4), 72),)]; un = rbox(.72, .02, .40, .004).move(0, .004, .25); return {'parts': {'body': m, 'band': join(band), 'metal': un}, 'box': [[0, .1, .25, .40, .1, .25], [0, .6, .16, .22, .45, .15]]}
def do_ho_curve(): return hood_('curve')
def do_ho_taper(): return hood_('taper')
def do_ho_square(): return hood_('square')
def fridge_(kind): # .90 wide, its back at z 0
    w, h, d = .895, 1.93, .66; body = [rbox(w, h - .02, d - .03, .008, [2, 4, 2], 2).move(0, h / 2 + .01, d / 2 - .015)]; g = .004; fw = (w - g) / 2; H = []; bar_ = lambda x, y0, y1: join([tube([(x, y0, d + .085), (x, y1, d + .085)], .0105, 14, n=2)] + [tube([(x, y, d + .04), (x, y, d + .085)], .007, 10, n=2) for y in (y0 + .05, y1 - .05)])
    if kind == 'french': body += [rbox(fw - g, 1.18, .055, .012, [1, 3, 1], 4).move(s * (fw / 2 + g / 2), 1.345, d + .010) for s in (1, -1)] + [rbox(w - g, .33, .055, .012, 1, 4).move(0, .585, d + .010), rbox(w - g, .33, .055, .012, 1, 4).move(0, .247, d + .010)]; H = [bar_(s * .042, .86, 1.58) for s in (1, -1)] + [join([tube([(-.32, y, d + .085), (.32, y, d + .085)], .0105, 14, n=2)] + [tube([(s * .27, y, d + .04), (s * .27, y, d + .085)], .007, 10, n=2) for s in (1, -1)]) for y in (.70, .362)]
    else: # soft, round shouldered, one door over another
        o = resample(poly_round(w, h - .06, .13, 9), 90); m = slab(o, .10, .035, 6).rot('x', pi / 2); body = [rbox(w, h - .06, d - .06, .06, [2, 4, 2], 6).move(0, h / 2 + .01, d / 2 - .03), fixout(m).move(0, h / 2 + .01, d + .0), rbox(w - .02, .008, .012, .003, 1, 2).move(0, 1.36, d + .052).tint((.4, .4, .4))]; H = [tube([(-.36, y0, d + .05), (-.365, y0 + .02, d + .09), (-.365, y1 - .02, d + .09), (-.36, y1, d + .05)], [.012, .013, .013, .012], 14) for y0, y1 in ((1.46, 1.72), (.98, 1.28))]
    return {'parts': {'enamel': join(body), 'metal': join(H)}, 'box': [[0, h / 2, d / 2, w / 2, h / 2, d / 2 + .02]], 'top': [[0, h - .015 if kind == 'french' else h - .02, d / 2, .36, .22]]}
def do_fg_french(): return fridge_('french')
def do_fg_round(): return fridge_('round')
def basin_(a, b, h, y): # a sunk oval bowl hanging from height y
    K = [(1.0, 0), (.985, -.10), (.94, -.45), (.80, -.80), (.50, -.97), (.08, -1.0)]; k = smooth(K, 5); S = [np.stack([o[:, 0], np.full(len(o), y + q[1] * h), o[:, 1]], -1) for q in k for o in (oval(a * 2 * max(q[0], .02), b * 2 * max(q[0], .02), 56, 2.3),)]; m = loft(np.array(S), cap='end'); N = normals(m, 3); m = m if N[:, 1].sum() > 0 else m.flip(); return m
def holed(w, d, t, holes, y, r=.006, n=112): # a slab with one oval hole: (cx, cz, a, b)
    L = []; 
    if len(holes) == 1: parts = [(0, w, holes[0])]
    else: parts = [((-w / 4 if h[0] < 0 else w / 4), w / 2, h) for h in holes]
    for cx, ww, (hx_, hz, a, b) in parts:
        o = resample(poly_round(ww, d, .004, 2), n) + [cx, 0]; i = oval(a * 2, b * 2, 400, 2.3) + [hx_, hz]; ang = np.arctan2(o[:, 1] - hz, o[:, 0] - hx_); ai = np.arctan2(i[:, 1] - hz, i[:, 0] - hx_); j = [np.abs(np.angle(np.exp(1j * (ai - q)))).argmin() for q in ang]; i = i[j]; row = lambda p, yy: np.stack([p[:, 0], np.full(n, yy), p[:, 1]], -1); c = A(hx_, hz); L.append(loft(np.array([row(o, y), row(o, y + t - r), row(inset(o, r), y + t), row(i * .5 + inset(o, r) * .5, y + t), row(c + (i - c) * 1.012, y + t), row(i, y + t - .006), row(i, y)]), cap=False))
    m = join([q if normals(q, 3)[:, 1].sum() > 0 else q.flip() for q in L]); return flatuv(m)
def toilet_(kind): # its back at z 0
    pr = [(0, .115, .30, .30), (.03, .115, .295, .30), (.10, .105, .27, .30), (.20, .115, .30, .32), (.30, .165, .40, .37), (.38, .185, .46, .40), (.400, .186, .465, .40)] if kind == 'two' else [(0, .170, .56, .33), (.02, .172, .565, .33), (.20, .176, .60, .345), (.33, .184, .64, .36), (.400, .186, .655, .365)]
    k = smooth([(a, b, c, e) for a, b, c, e in pr], 4); S = [np.stack([o[:, 0], np.full(len(o), max(q[0], 0)), o[:, 1] + q[3] + .02], -1) for q in k for o in (oval(q[1] * 2, q[2], 56, 2.5),)]; bowl = fixout(loft(np.array(S), cap=True)); c = bowl
    egg = lambda s=1.0: oval(.37 * s, .46 * s, 64, 2.25); seat = [slab(egg(1.0), .018, .008, 4).move(0, .411, .43), slab(egg(1.01), .016, .0075, 4, .004).move(0, .430, .43)]
    tank = [rbox(.40, .345, .17, .035, [2, 2, 1], 6).move(0, .575, .10), rbox(.425, .034, .195, .014, [2, 1, 1], 5).move(0, .762, .10)] if kind == 'two' else [rbox(.37, .30, .16, .045, [2, 2, 1], 7).move(0, .54, .095), rbox(.372, .022, .165, .010, 1, 4).move(0, .70, .095)]
    lev = join([lathe([(.0004, 0), (.013, 0), (.012, .008), (.0004, .010)], 18).rot('x', pi / 2).move(-.145, .69, .185), tube([(-.145, .69, .195), (-.10, .682, .205), (-.075, .678, .203)], [.0055, .005, .007], 10)]) if kind == 'two' else lathe([(.0004, 0), (.024, 0), (.022, .006), (.0004, .007)], 24).move(0, .711, .095)
    return {'parts': {'ceramic': join([c] + tank), 'seat': join(seat), 'metal': lev}, 'box': [[0, .20, .40, .16, .20, .20], [0, .56, .10, .19, .21, .09]], 'top': [[0, .779 if kind == 'two' else .711, .10, .16, .05]]}
def do_to_two(): return toilet_('two')
def do_to_one(): return toilet_('one')
def tub_(kind): # long way along z, middle at 0
    L, W = 1.66, .78; n = 88; o = lambda k, l, w, y, lift=0: (lambda q: np.stack([q[:, 0], np.full(n, y) + lift * np.abs(q[:, 1] / (L / 2)) ** 3, q[:, 1]], -1))(oval(w, l, n, 2.5))
    if kind == 'oval': out = [o(0, 1.36, .56, .012), o(0, 1.40, .60, .04), o(0, 1.50, .67, .25), o(0, 1.60, .74, .46), o(0, L, W, .575), o(0, L + .004, W + .004, .588)]; inn = [o(0, L - .03, W - .03, .592), o(0, L - .06, W - .06, .575), o(0, 1.46, .62, .42), o(0, 1.32, .52, .20), o(0, 1.14, .42, .13), o(0, .60, .20, .118)]
    else: out = [o(0, .9, .30, .165), o(0, 1.16, .44, .175), o(0, 1.34, .56, .25), o(0, 1.46, .65, .42), o(0, 1.54, .70, .56, .05), o(0, L, W, .60, .07), o(0, L + .02, W + .02, .615, .07)]; inn = [o(0, L - .02, W - .02, .625, .07), o(0, 1.55, .69, .595, .06), o(0, 1.44, .62, .45), o(0, 1.30, .52, .28), o(0, 1.10, .40, .205), o(0, .60, .20, .195)]
    ex = fixout(loft(np.array(smoothrows(out)), cap='start')); im = loft(np.array(smoothrows([out[-1]] + inn)), cap='end'); N = normals(im, 3); im = im if (N * (A(0, .75, 0) - im.P)).sum() > 0 else im.flip(); N = normals(ex, 3); ex = ex if (N * (ex.P - A(0, .62, 0))).sum() > 0 else ex.flip(); im.asis = ex.asis = 1; P = {'skin': ex, 'ceramic': im}; b = [[0, .30, 0, .30, .30, .70]]
    if kind == 'claw': P['metal'] = join([tube([(sx * .20, .20, sz * .50), (sx * .27, .15, sz * .56), (sx * .285, .07, sz * .60), (sx * .30, .022, sz * .63)], [.030, .026, .016, .024], 14) for sx in (1, -1) for sz in (1, -1)] + [lathe(smooth([(.0004, 0), (.022, .001), (.028, .016), (.020, .034), (.0004, .040)], 4), 18).move(sx * .302, 0, sz * .635) for sx in (1, -1) for sz in (1, -1)]); b = [[0, .42, 0, .32, .18, .72]]
    return {'parts': P, 'box': b, 'top': [[0, .592 if kind == 'oval' else .625, .0, .39, .05, 'rim']][:0]}
def smoothrows(R): R = np.array(R); n, m = R.shape[:2]; return smooth(R.reshape(n, -1), 4).reshape(-1, m, 3)
def do_tu_oval(): return tub_('oval')
def do_tu_claw(): return tub_('claw')
def washer_(kind): # .60 wide, back at z 0
    w, h, d = .595, .855, .60; en = [rbox(w, h, d, .022, [2, 3, 2], 5).move(0, h / 2 + .006, d / 2), rbox(w - .02, .105, .012, .005, 1, 3).move(0, h - .065, d + .004)]; r = .19; ring = fixside(lathe(smooth([(r * .70, .014), (r * .74, .034), (r * .92, .040), (r, .026), (r + .008, .0)], 5), 64, turn=False).rot('x', pi / 2)).move(0, .43, d); gl = fixside(lathe(smooth([(.0004, -.005), (r * .4, .002), (r * .72, .016)], 5), 48).rot('x', pi / 2)).move(0, .43, d); hd = tube([(r * .86, .47, d + .035), (r * .98, .43, d + .052), (r * .86, .39, d + .035)], .008, 10); k = lathe(smooth([(.0004, 0), (.030, 0), (.030, .012), (.024, .022), (.0004, .024)], 4), 36).rot('x', pi / 2).move(.0 if kind == 'w' else .14, h - .065, d + .010); sc = rbox(.11, .036, .003, .0014, 1, 2).move(.19 if kind == 'w' else -.02, h - .065, d + .0105); dr = rbox(.15, .062, .008, .003, 1, 2).move(-.19, h - .065, d + .009); return {'parts': {'enamel': join(en + [dr]), 'metal': join([ring, hd, k]), 'dark': join([gl, sc])}, 'box': [[0, h / 2, d / 2, w / 2, h / 2, d / 2]], 'top': [[0, h + .006, d / 2, .24, .22]]}
def do_wa_wash(): return washer_('w')
def do_wa_dry(): return washer_('d')
# ==== the rooms
FX = {} # fixture pieces that belong to one room, by name
R = {}
def room(name, **k): R[name] = k
KN = ['kn_round', 'kn_lever', 'kn_glass', 'kn_porcelain']; DR = ['dr_panel', 'dr_shaker', 'dr_five', 'dr_plank', 'dr_glass']; PL = ['pl_knob', 'pl_bar', 'pl_arch', 'pl_cup', 'pl_crystal', 'pl_leather']; FA = ['fa_bridge', 'fa_arc', 'fa_low']; BF = ['bf_cross', 'bf_arc', 'bf_low']; SW = ['sw_toggle', 'sw_rocker', 'sw_button']
def fixes(name, W, D, H, doors, plates=[], outs=[], extra=[], dstyles=DR): # doors, their knobs, the switches and sockets of a room
    L = []
    for i, (wl, at, w, h, to) in enumerate(doors): L.append({'k': 'door%d' % i, 'kind': 'door', 'to': to, 'styles': dstyles if to != 'porch' else ['df_half', 'df_craft', 'df_round'], 'at': [spot(wl, SPLIT[wl] * at, 0, 0, W, D)]})
    if doors: L.append({'k': 'knobs', 'kind': 'knobs', 'styles': KN, 'at': [spot(wl, SPLIT[wl] * at + w / 2 - .062, 1.0, -.002, W, D) for wl, at, w, h, to in doors]})
    if plates: L.append({'k': 'switches', 'kind': 'switches', 'styles': SW, 'at': [spot(wl, u, 1.12, 0, W, D) for wl, u in plates]})
    if outs: L.append({'k': 'outlets', 'kind': 'outlets', 'styles': ['ou_plain'], 'at': [spot(wl, u, .32 if y is None else y, 0 if y is None else .008, W, D) for wl, u, y in [(*o, None)[:3] for o in outs]]})
    return L + extra
def own(name, key, styles): # register a room's own pieces: {style: piece dict}
    for s, f in styles.items(): FX[f'{name}_{key}_{s}'] = f
    return [f'{name}_{key}_{s}' for s in styles]
d_ = lambda wl, at, to, w=.84, h=2.04: (wl, at, w, h, to)
o_ = lambda wl, at, w, y, h, **k: dict(wall=wl, at=at, w=w, y=y, h=h, **k)
def wainfix(name, W, D, H, wins, doors, hw=.98, skip={}): return {'k': 'wains', 'kind': 'wains', 'styles': ['none'] + own(name, 'wains', {s: (lambda s=s: wains(s, W, D, H, wins, doors, hw, skip)) for s in ('bead', 'batten', 'panel')}), 'at': [[0, 0, 0, 0]]}
def beamfix(name, W, D, H, n, along='z'): return {'k': 'beams', 'kind': 'beams', 'styles': ['none'] + own(name, 'beams', {'plain': lambda: beams(W, D, H, n, along)}), 'at': [[0, 0, 0, 0]]}
def simple(name, W, D, H, wins, doors, plates, outs, sky=[], bm=3, extra=[], **k): room(name, shell=lambda: shell(W, D, H, wins, doors, sky), fix=fixes(name, W, D, H, doors, plates, outs, extra + [wainfix(name, W, D, H, wins, doors), beamfix(name, W, D, H, bm)]), **k)
# ---- entry
simple('entry', 4.0, 5.0, 2.75, [o_('s', -.78, .34, .10, 2.0, kind='light', cols=1, rows=5), o_('s', .78, .34, .10, 2.0, kind='light', cols=1, rows=5), o_('s', 0, 1.9, 2.20, .36, kind='light', cols=6, rows=1)], [d_('w', .6, 'living'), d_('n', -.6, 'dining'), d_('n', 1.4, 'bedroom'), d_('e', -1.3, 'guestbath'), d_('e', 1.6, 'guest'), ('s', 0, .96, 2.10, 'porch')], [('s', -1.22), ('n', -1.22), ('w', -.02)], [('w', 1.6), ('e', 0.1)], sky=[(0, -.3, 1.3, 1.5)], bm=4)
# ---- living
def fire(): f = fireplace(2.75); return {s: place(m, 'w', 0, 6.2, 5.0) for s, m in f.items()}
def do_fire(): q = fire(); W = 6.2; return {'parts': {'aswall': q['breast'], 'brick': q['brick'], 'tile': q['tile'], 'wood': q['trim'], 'birch': q['birch'], 'iron': q['iron']}, 'box': [[-W / 2 + .16, .86, -.59, .16, .86, .19], [-W / 2 + .16, .86, .59, .16, .86, .19], [-W / 2 + .16, 1.735, 0, .16, 1.035, .78], [-W / 2 + .30, 1.255, 0, .125, .03, .84], [-W / 2 + .42, .018, 0, .23, .018, .78]], 'top': [[-W / 2 + .30, 1.282, 0, .07, .72]]}
FX['living_fire_mantel'] = do_fire
simple('living', 6.2, 5.0, 2.75, [o_('s', -.6, 2.4, .56, 1.68, parts=3), o_('s', 1.95, 1.0, .56, 1.68), o_('w', -1.62, .84, .56, 1.68), o_('w', 1.62, .84, .56, 1.68)], [d_('n', .8, 'kitchen'), d_('e', .6, 'entry')], [('n', .18), ('e', -.02)], [('n', -1.6), ('e', 1.7), ('n', 2.2)], extra=[{'k': 'fire', 'kind': 'fire', 'styles': ['living_fire_mantel'], 'at': [[0, 0, 0, 0]]}])
R['living']['breast'] = 'w'; R['living']['solid'] = [[-6.2 / 2 + .19, 0, .19, .84]]
# ---- dining
simple('dining', 4.2, 4.4, 2.75, [o_('n', 0, 1.80, .02, 2.28, kind='french', parts=2, cols=2, rows=5)], [d_('w', 1.2, 'kitchen'), d_('s', .7, 'entry')], [('w', -.56), ('s', -1.32)], [('e', 1.0), ('w', 1.2)], bm=3, garden='n')
# ---- kitchen
def kitchen():
    W, D, H = 4.8, 4.4, 2.70; wins = [o_('n', -.5, 1.60, 1.12, 1.16, parts=2)]; doors = [d_('e', 1.2, 'dining'), d_('s', 1.5, 'living'), d_('w', 1.4, 'laundry')]; n = 'kitchen'; d = .60
    lowN = [(-1.78, -1.02, .70, .88, 'drawer'), (-1.78, -1.02, .12, .695, 'pair'), (-.98, -.02, .12, .60, 'pair'), (.02, .62, .12, .88, 'drawer'), (.66, 1.48, .70, .88, 'drawer'), (.66, 1.48, .42, .695, 'drawer'), (.66, 1.48, .12, .415, 'drawer')]; lowW = [(1.16, 1.76, .70, .88, 'drawer'), (1.16, 1.76, .12, .695, 'r'), (-.42, .34, .70, .88, 'drawer'), (-.42, .34, .42, .695, 'drawer'), (-.42, .34, .12, .415, 'drawer')]; upN = [(-2.05, -1.44, 1.42, 2.34, 'l'), (.44, 1.02, 1.42, 2.34, 'l'), (1.02, 1.48, 1.42, 2.34, 'r'), (1.50, 2.38, 2.00, 2.34, 'pair')]; upW = [(1.20, 1.85, 1.42, 2.34, 'r'), (-.42, .32, 1.42, 2.34, 'pair')]
    pulls = cab(lowN, 'shaker', d, W, D, 'n')[2] + cab(lowW, 'shaker', d, W, D, 'w')[2] + cab(upN[:3], 'shaker', .33, W, D, 'n')[2] + cab(upN[3:], 'shaker', .62, W, D, 'n')[2] + cab(upW, 'shaker', .33, W, D, 'w')[2]
    def low(st): return {'parts': {'front': join(cab(lowN, st, d, W, D, 'n')[0] + cab(lowW, st, d, W, D, 'w')[0] + carcass(-2.38, 1.49, .10, .66, d, 'n', W, D) + carcass(-2.38, -1.0, .60, .895, d, 'n', W, D) + carcass(0, 1.49, .60, .895, d, 'n', W, D) + carcass(1.15, 2.18, .10, .895, d, 'w', W, D) + carcass(-.43, .35, .10, .895, d, 'w', W, D) + [toe(-1.8, 1.5, d, 'n', W, D), toe(1.15, 1.8, d, 'w', W, D), toe(-.43, .35, d, 'w', W, D)] + [place(rbox(.02, 1.95, .66, .004, 1, 1).uv(turn=True).move(1.495, .975, .33), 'n', 0, W, D)])}, 'box': [boxof('n', -2.4, 1.5, 0, .93, 0, .62, W, D), boxof('w', 1.15, 2.2, 0, .93, 0, .62, W, D), boxof('w', -.43, .35, 0, .93, 0, .62, W, D)]}
    def up(st):
        o = st in ('glass', 'shelves'); L = []; G = []; T = []; bx = [boxof('n', -2.4, -1.43, 1.42, 2.36, 0, .33, W, D), boxof('n', .43, 1.49, 1.42, 2.36, 0, .33, W, D), boxof('w', -.43, .33, 1.42, 2.36, 0, .33, W, D), boxof('w', 1.19, 2.2, 1.42, 2.36, 0, .33, W, D)]
        U = [('n', -2.39, -1.43), ('n', .43, 1.49), ('w', 1.19, 2.19), ('w', -.43, .33)]
        for wl, a, b in U:
            if st == 'shelves':
                for y in (1.46, 1.86): L.append(place(rbox(b - a, .036, .27, .008, [5, 1, 2], 3).move((a + b) / 2, y, .135), wl, 0, W, D)); T.append(topof(wl, a + .05, b - .05, y + .018, .04, .24, W, D)); L += [place(tube([(x, y - .018, .20), (x, y - .06, .17), (x, y - .13, .06), (x, y - .15, .012)], .009, 9), wl, 0, W, D) for x in ((a + .18, b - .18))]
            else:
                L += carcass(a, b, 1.42, 2.36, .33, wl, W, D, o, 2)
                if o: T += [topof(wl, a + .06, b - .06, y, .05, .27, W, D) for y in (1.44, 1.743, 2.057)]
        if st == 'shelves': bx = [boxof(wl, a, b, y - .018, y + .018, 0, .27, W, D) for wl, a, b in U for y in (1.46, 1.86)]
        else:
            a, g, _ = cab(upN[:3], st, .33, W, D, 'n'); L += a; G += g; a, g, _ = cab(upW, st, .33, W, D, 'w'); L += a; G += g; CR = np.array([(0, 0), (0, .012), (.03, .03), (.05, .05), (.06, .052), (.075, .05), (.075, 0)]); L += [place(straight(a, b, 2.36, CR, 1).move(0, 0, .335), wl, 0, W, D) for wl, a, b in U] + [place(rbox(b - a + .10, .012, .40, .004, 1, 1).move((a + b) / 2, 2.432, .19), wl, 0, W, D) for wl, a, b in U]
        a, g, _ = cab(upN[3:], 'shaker' if st in ('glass', 'shelves') else st, .62, W, D, 'n'); L += a + carcass(1.49, 2.39, 1.985, 2.36, .62, 'n', W, D); bx.append(boxof('n', 1.49, 2.4, 1.98, 2.36, 0, .62, W, D)); P = {'front': join(L)}
        if G: P['glass'] = join(G)
        return {'parts': P, 'box': bx, 'top': T}
    def counter(): m = join([ledge(-2.4, -.94, 0, .645, 'n', W, D), ledge(-.06, 1.50, 0, .645, 'n', W, D), ledge(-.95, -.05, 0, .115, 'n', W, D), ledge(1.145, 1.56, .0, .645, 'w', W, D), ledge(-.44, .355, 0, .645, 'w', W, D)]); return {'parts': {'stone': flatuv(m)}, 'top': [topof('n', -1.7, -1.0, .934, .08, .56, W, D), topof('n', 0.0, 1.44, .934, .08, .56, W, D), topof('w', 1.22, 2.1, .934, .08, .56, W, D), topof('w', -.38, .30, .934, .08, .56, W, D), topof('n', -.9, -.1, 1.124, -.07, .04, W, D)]}
    def splash(): return {'parts': {'tile': join([wallrect(-2.4, -1.40, .934, 1.42, 'n', W, D), wallrect(-1.40, .40, .934, .99, 'n', W, D), wallrect(.40, 1.50, .934, 1.42, 'n', W, D), wallrect(1.15, 2.2, .934, 1.42, 'w', W, D), wallrect(.35, 1.15, .90, 1.68, 'w', W, D), wallrect(-.43, .35, .934, 1.42, 'w', W, D)])}}
    def sink(fl):
        w, h, dd = .86, .27, .52; o = resample(poly_round(w, dd, .03, 5), 96); i = resample(poly_round(w - .07, dd - .075, .05, 6), 96); row = lambda p, y: np.stack([p[:, 0], np.full(96, y), p[:, 1]], -1); f = lambda p, y: (lambda q: (q.__setitem__((slice(None), 2), q[:, 2] + .006 * np.cos(q[:, 0] * 2 * pi / .043) * (q[:, 2] > dd / 2 - .01) * (0.02 < y + .27 < .23)), q)[1])(row(p, y)) if fl else row(p, y)
        S = [f(o, y) for y in np.linspace(-h, -.012, 9)] + [row(inset(o, .004), -.003), row(inset(o, .010), 0), row(inset(i, -.006), 0), row(i, -.006), row(i, -.10), row(inset(i, .012), -.20), row(inset(i, .05), -.235), row(inset(i, .20), -.24)]; m = loft(np.array(S), cap=True); m = fixout(m); dr = lathe([(.0004, .003), (.03, .003), (.034, .0), (.036, -.002)][::-1], 24).move(0, -.237, 0); return {'parts': {'ceramic': place(m.move(-.5, .930, .395), 'n', 0, W, D), 'metal': place(dr.move(-.5, .930, .395), 'n', 0, W, D)}}
    ix, iz = .35, .30; iw = 1.62
    iu = [(-.79, -.02, .70, .88, 'drawer'), (-.79, -.02, .12, .695, 'pair'), (.02, .79, .70, .88, 'drawer'), (.02, .79, .42, .695, 'drawer'), (.02, .79, .12, .415, 'drawer')]
    def turnto(m): return m.rot('y', pi).move(ix, 0, iz - .28) # its drawers face the sink
    def isl(st):
        L = [fr_(a_[1] - a_[0] - .005, a_[3] - a_[2] - .005, st) .move((a_[0] + a_[1]) / 2, (a_[2] + a_[3]) / 2, 0) for a_ in [u for u in iu if u[4] != 'pair']] + [fr_(.38, .57, st).move(-.405 + s * .1925, .4075, 0) for s in (1, -1)]; body = [rbox(iw, .795, .58, .004, [4, 3, 2], 1).uv(turn=True).move(0, .4975, -.29), rbox(iw - .1, .10, .46, .003, 1, 1).move(0, .05, -.29)]; back = [fr_(.52, .74, st).rot('y', pi).move((i - 1) * .535, .50, -.58) for i in range(3)] + [fr_(.54, .74, st).rot('y', s * pi / 2).move(s * iw / 2, .50, -.29) for s in (1, -1)]; return {'parts': {'front': join([turnto(m) for m in L + body + back])}, 'box': [[ix, .45, iz, iw / 2, .45, .30]]}
    def itop(): m = slab(poly_round(1.80, .98, .012, 3), .040, .010, 4).move(ix, .92, iz + .12); return {'parts': {'stone': flatuv(m)}, 'box': [[ix, .92, iz + .12, .90, .02, .49]], 'top': [[ix, .94, iz + .12, .82, .41]]}
    ipl = []
    for a, b, y0, y1, k in iu:
        c = (a + b) / 2; m = (y0 + y1) / 2; z = .020 if y1 - y0 < .2 else .006
        for u, y, rz, zz in ([(c + s * .032, y1 - .10, pi / 2, .020) for s in (1, -1)] if k == 'pair' else [(c + s * .19, m, 0, z) for s in (1, -1)]): ipl.append([round(ix - u, 4), round(y, 4), round(iz - .28 - zz, 4), round(pi, 4), round(rz, 4), ''])
    ex = [{'k': 'lowers', 'kind': 'cabs', 'name': 'Lower cabinets', 'styles': own(n, 'low', {s: (lambda s=s: low(s)) for s in ('shaker', 'bead', 'flat')}), 'at': [[0, 0, 0, 0]]}, {'k': 'uppers', 'kind': 'cabs', 'name': 'Upper cabinets', 'styles': own(n, 'up', {s: (lambda s=s: up(s)) for s in ('shaker', 'bead', 'flat', 'glass', 'shelves')}), 'at': [[0, 0, 0, 0]]}, {'k': 'island', 'kind': 'cabs', 'name': 'Island', 'styles': own(n, 'isl', {s: (lambda s=s: isl(s)) for s in ('shaker', 'bead', 'flat')}), 'at': [[0, 0, 0, 0]]}, {'k': 'pulls', 'kind': 'pulls', 'styles': PL, 'at': pulls + ipl, 'up': 'uppers'}, {'k': 'counter', 'kind': 'counter', 'name': 'Counters', 'styles': own(n, 'ctr', {'slab': counter}), 'at': [[0, 0, 0, 0]]}, {'k': 'itop', 'kind': 'counter', 'name': 'Island top', 'styles': own(n, 'itop', {'slab': itop}), 'at': [[0, 0, 0, 0]]}, {'k': 'splash', 'kind': 'splash', 'styles': own(n, 'spl', {'flat': splash}), 'at': [[0, 0, 0, 0]]}, {'k': 'sink', 'kind': 'sink', 'styles': own(n, 'sink', {'apron': lambda: sink(0), 'fluted': lambda: sink(1)}), 'at': [[0, 0, 0, 0]]}, {'k': 'faucet', 'kind': 'faucet', 'styles': FA, 'at': [spot('n', -.5, .934, .062, W, D)]}, {'k': 'range', 'kind': 'range', 'styles': ['range'], 'at': [spot('w', .75, 0, .012, W, D)]}, {'k': 'hood', 'kind': 'hood', 'styles': ['ho_curve', 'ho_taper', 'ho_square'], 'at': [spot('w', .75, 1.68, 0, W, D)]}, {'k': 'fridge', 'kind': 'fridge', 'styles': ['fg_french', 'fg_round'], 'at': [spot('n', 1.945, 0, .01, W, D)]}]
    room(n, shell=lambda: shell(W, D, H, wins, doors, gaps={'n': [(-2.4, 2.4)], 'w': [(-.45, 2.2)]}), fix=fixes(n, W, D, H, doors, [('e', .56), ('s', -.86)], [('n', -1.15, 1.18), ('n', .9, 1.18), ('w', .1, 1.18), ('e', -1.0)], ex + [beamfix(n, W, D, H, 3)]), solid=[solidof('n', -2.4, 2.4, .68, W, D), solidof('w', -.44, 2.2, .68, W, D), [ix, iz + .06, .82, .36]])
kitchen()
# ---- a vanity: cabinet, top with sunk basins, for a wall frame
def open_top(m, y): return M(m.P, m.F[~(m.P[m.F][:, :, 1] > y).all(1)], m.U) # nothing lies over the basins
def vanity(n, W, D, wl, uc, w, d, bas, key=''): # uc: middle on the wall. bas: basins, offsets
    u0, u1 = uc - w / 2, uc + w / 2; U = [(u0 + .01, uc - .16, .20, .80, 'pair'), (uc - .155, uc + .155, .62, .80, 'drawer'), (uc - .155, uc + .155, .41, .615, 'drawer'), (uc - .155, uc + .155, .20, .405, 'drawer'), (uc + .16, u1 - .01, .20, .80, 'pair')] if w > 1.1 else [(u0 + .01, u1 - .01, .62, .80, 'drawer'), (u0 + .01, u1 - .01, .20, .615, 'pair')]; pl = cab(U, 'shaker', d - .03, W, D, wl)[2]
    def body(st):
        if st == 'console': m = [tube([(x, .0, z), (x, .80, z)], .0125, 14, n=3) for x in (u0 + .03, u1 - .03) for z in (.05, d - .04)] + [tube([(u0 + .03, y, z), (u1 - .03, y, z)], .009, 12, n=3) for y in (.24, .77) for z in (.05, d - .04)] + [tube([(x, y, .05), (x, y, d - .04)], .009, 12, n=3) for y in (.24, .77) for x in (u0 + .03, u1 - .03)] + [lathe(smooth([(.0004, 0), (.020, .001), (.020, .012), (.013, .020), (.0004, .021)], 3), 18).move(x, 0, z) for x in (u0 + .03, u1 - .03) for z in (.05, d - .04)]; sh = rbox(w - .07, .020, d - .11, .006, [5, 1, 2], 2).move(uc, .25, d / 2); return {'parts': {'metal': place(join(m), wl, 0, W, D), 'front': place(sh, wl, 0, W, D)}, 'box': [boxof(wl, u0, u1, .24, .26, 0, d, W, D)], 'top': [topof(wl, u0 + .08, u1 - .08, .26, .08, d - .08, W, D)]}
        L = cab(U, st, d - .03, W, D, wl)[0] + carcass(u0, u1, .18, .81, d - .03, wl, W, D) + [place(turned(.18, .024, 0).move(x, 0, z), wl, 0, W, D) for x in (u0 + .04, u1 - .04) for z in (.05, d - .07)]; L = [open_top(join(L), .802)]; return {'parts': {'front': join(L)}, 'box': [boxof(wl, u0, u1, .18, .82, 0, d, W, D)]}
    a, b = (.205, .150); top = lambda: (lambda m: {'parts': {'stone': place(flatuv(m), wl, 0, W, D)}, 'box': [boxof(wl, u0, u1, .81, .84, 0, d, W, D)], 'top': [topof(wl, u0 + .04, bas[0] + uc - a - .02, .842, .07, d - .06, W, D), topof(wl, bas[-1] + uc + a + .02, u1 - .04, .842, .07, d - .06, W, D)] + ([topof(wl, uc - .08, uc + .08, .842, .07, d - .06, W, D)] if len(bas) > 1 else [])})(join([holed(w + .03, d + .015, .030, [(q, .02, a, b) for q in bas], .812).move(uc, 0, d / 2 + .005), rbox(w + .03, .09, .018, .004, [5, 1, 1], 2).move(uc, .885, .010)]))
    bowl = lambda: {'parts': {'ceramic': place(join([basin_(a + .006, b + .006, .14, .814).move(uc + q, 0, d / 2 + .025) for q in bas]), wl, 0, W, D), 'metal': place(join([lathe([(.0004, .004), (.018, .003), (.021, 0)][::-1], 20).move(uc + q, .678, d / 2 + .025) for q in bas]), wl, 0, W, D)}}
    return [{'k': 'vanity' + key, 'kind': 'cabs', 'name': 'Vanity', 'styles': own(n, 'van', {s: (lambda s=s: body(s)) for s in ('shaker', 'bead', 'flat', 'console')}), 'at': [[0, 0, 0, 0]]}, {'k': 'vtop', 'kind': 'counter', 'name': 'Vanity top', 'styles': own(n, 'vtop', {'slab': top}), 'at': [[0, 0, 0, 0]]}, {'k': 'basin', 'kind': 'sink', 'name': 'Basin' if len(bas) == 1 else 'Basins', 'styles': own(n, 'bas', {'oval': bowl}), 'at': [[0, 0, 0, 0]]}, {'k': 'faucet', 'kind': 'faucet', 'styles': BF, 'at': [spot(wl, uc + q, .842, .085, W, D) for q in bas]}, {'k': 'pulls', 'kind': 'pulls', 'styles': PL, 'at': pl, 'up': '', 'hide': ['vanity' + key, 'console']}], solidof(wl, u0, u1, d, W, D)
def tilewalls(L): return {'parts': {'tile': join(L)}}
# ---- main bath
def bath():
    n = 'bath'; W, D, H = 3.4, 3.0, 2.6; wins = [o_('e', -.05, 1.30, .96, 1.22, parts=2)]; doors = [d_('n', -.6, 'bedroom')]; ex, so = vanity(n, W, D, 'w', .42, 1.42, .54, [-.36, .36]) # w wall: own x runs against z
    zs = .50; xs = -W / 2 + 1.05; ht = 2.2
    def show(): pan = [rbox(1.05, .05, 1.0, .012, [4, 1, 4], 3).move(-W / 2 + .525, .025, D / 2 - .5)]; t = [wallrect(-D / 2, -zs, .05, ht, 'w', W, D), wallrect(W / 2 - 1.05, W / 2, .05, ht, 's', W, D)]; dr = lathe([(.0004, .002), (.05, .002), (.052, 0)][::-1], 28).move(-W / 2 + .5, .051, 1.0); return {'parts': {'tile': join(t), 'pan': flatuv(join(pan)), 'metal': dr}}
    def glass_(k): 
        G = [rbox(.010, 1.98, 1.0, .002, 1, 1).move(xs, 1.05, D / 2 - .5)] if k != 'half' else [rbox(.010, 1.98, .60, .002, 1, 1).move(xs, 1.05, D / 2 - .30)]; F = []
        if k == 'framed': F = [tube([(xs, .06, z), (xs, 2.05, z)], .011, 8, n=2) for z in (D / 2 - 1.0, D / 2 - .5, D / 2 - .012)] + [tube([(xs, y, D / 2 - 1.0), (xs, y, D / 2)], .011, 8, n=2) for y in (.06, .72, 1.38, 2.05)]
        else: F = [tube([(xs, 2.05, D / 2 - (1.0 if k != 'half' else .60)), (xs, 2.05, D / 2)], .009, 10, n=2), tube([(xs, .06, D / 2 - (1.0 if k != 'half' else .60)), (xs, .06, D / 2)], .008, 8, n=2), tube([(xs + .045, .9, D / 2 - .86 if k != 'half' else D / 2 - .5), (xs + .045, 1.3, D / 2 - .86 if k != 'half' else D / 2 - .5)], .008, 10, n=2)]
        return {'parts': {'glass': join(G), 'metal': join(F)}, 'box': []}
    ex += [{'k': 'tub', 'kind': 'tub', 'styles': ['tu_oval', 'tu_claw'], 'at': [[W / 2 - .52, 0, -.05, 0]]}, {'k': 'filler', 'kind': 'faucet', 'name': 'Tub filler', 'styles': ['tf_floor', 'tf_square'], 'at': [[W / 2 - 1.03, 0, .42, pi / 2]]}, {'k': 'shower', 'kind': 'shower', 'name': 'Shower tile', 'styles': own(n, 'shw', {'tile': show}), 'at': [[0, 0, 0, 0]]}, {'k': 'sglass', 'kind': 'sglass', 'styles': own(n, 'sgl', {'clear': lambda: glass_('clear'), 'framed': lambda: glass_('framed'), 'half': lambda: glass_('half')}), 'at': [[0, 0, 0, 0]]}, {'k': 'shead', 'kind': 'faucet', 'name': 'Shower head', 'styles': ['sh_rain', 'sh_classic'], 'at': [spot('s', W / 2 - .52, 2.02, .008, W, D)]}, {'k': 'toilet', 'kind': 'toilet', 'styles': ['to_two', 'to_one'], 'at': [spot('s', .22, 0, .005, W, D)]}]; sk = {'w': [(-1.5, -.48)], 's': [(.63, 1.7)]}
    room(n, shell=lambda: shell(W, D, H, wins, doors, gaps=sk), fix=fixes(n, W, D, H, doors, [('n', -.02)], [('w', -.40, 1.12)], ex + [wainfix(n, W, D, H, wins, doors, .98, sk), beamfix(n, W, D, H, 2)]), solid=[so, [W / 2 - .52, -.05, .42, .84], [-W / 2 + .52, D / 2 - .5, .54, .52], [-.22, D / 2 - .33, .22, .33]])
bath()
def guestbath():
    n = 'guestbath'; W, D, H = 2.4, 2.8, 2.6; wins = []; doors = [d_('w', -.2, 'entry')]; ex, so = vanity(n, W, D, 'n', .15, .80, .50, [0]); zt = D / 2 - .76
    def surr(): return tilewalls([wallrect(-D / 2 + .0, -zt, .50, 2.2, 'w', W, D), wallrect(zt, D / 2, .50, 2.2, 'e', W, D), wallrect(-W / 2, W / 2, .50, 2.2, 's', W, D)])
    def tub(k):
        o = resample(poly_round(W, .76, .01, 2), 112); i = resample(poly_round(W - .62, .56, .16, 8), 112); row = lambda p, y: np.stack([p[:, 0], np.full(112, y), p[:, 1]], -1); top = loft(np.array([row(o, .500), row(o, .515), row(inset(o, .006), .520), row(inset(i, -.02), .520), row(i, .508), row(inset(i, .03), .35), row(inset(i, .07), .20), row(inset(i, .13), .16)]), cap='end'); N = normals(top, 3); top = top if N[:, 1].sum() > 0 else top.flip(); ap = [rbox(W, .50, .02, .004, [5, 2, 1], 2).move(0, .25, -.37)] if k == 'plain' else [groove(W, .44, .08, 0).rot('y', pi).move(0, .04, -.368), rbox(W, .06, .03, .006, [5, 1, 1], 2).move(0, .47, -.372), rbox(W, .09, .03, .006, [5, 1, 1], 2).move(0, .045, -.372)]; return {'parts': {'ceramic': top.move(0, 0, D / 2 - .38), 'skin': join(ap).move(0, 0, D / 2 - .38)}, 'box': [[0, .25, D / 2 - .38, W / 2, .25, .38]], 'top': [[0, .52, D / 2 - .705, W / 2 - .1, .02]]}
    def cur(): c = curtain(1.0, 1.86, seed=9); c2 = c.copy().flip(); return {'parts': {'cloth': join([c, c2]).move(W / 2 - .60, 2.10, zt - .035), 'metal': join([tube([(-W / 2, 2.13, zt - .035), (W / 2, 2.13, zt - .035)], .0115, 12, n=3)] + [rose_(.026).rot('y', s * pi / 2).move(-s * W / 2, 2.13, zt - .035) for s in (1, -1)] + [tube([(.0, .022 * np.cos(q), .022 * np.sin(q)) for q in np.linspace(0, 2 * pi, 14, endpoint=False)], .0018, 5, closed=True, raw=True).move(W / 2 - 1.06 + i * .092, 2.118, zt - .035) for i in range(11)])}, 'box': []}
    ex += [{'k': 'tub', 'kind': 'tub', 'styles': own(n, 'tub', {'plain': lambda: tub('plain'), 'bead': lambda: tub('bead')}), 'at': [[0, 0, 0, 0]]}, {'k': 'shower', 'kind': 'shower', 'name': 'Shower tile', 'styles': own(n, 'sur', {'tile': surr}), 'at': [[0, 0, 0, 0]]}, {'k': 'scurtain', 'kind': 'scurtain', 'styles': own(n, 'cur', {'long': cur}) + ['none'], 'at': [[0, 0, 0, 0]]}, {'k': 'shead', 'kind': 'faucet', 'name': 'Shower head', 'styles': ['sh_classic', 'sh_rain'], 'at': [spot('w', -D / 2 + .38, 2.02, .008, W, D)]}, {'k': 'toilet', 'kind': 'toilet', 'styles': ['to_two', 'to_one'], 'at': [spot('e', -.10, 0, .005, W, D)]}]; sk = {'w': [(-1.4, -.63)], 'e': [(.63, 1.4)], 's': [(-1.2, 1.2)]}
    room(n, shell=lambda: shell(W, D, H, wins, doors, sky=[(0, -.35, .9, 1.0)], gaps=sk), fix=fixes(n, W, D, H, doors, [('w', .78)], [('n', .72, 1.12)], ex + [wainfix(n, W, D, H, wins, doors, .98, sk), beamfix(n, W, D, H, 2)]), solid=[so, [0, D / 2 - .38, W / 2, .40], [W / 2 - .33, -.10, .33, .22]])
guestbath()
# ---- bedrooms
simple('bedroom', 5.8, 4.4, 2.75, [o_('n', -1.75, 1.05, .56, 1.68), o_('n', 1.75, 1.05, .56, 1.68), o_('e', 0, 1.70, .56, 1.68, parts=2)], [d_('s', -2.3, 'entry'), d_('s', 1.8, 'bath')], [('s', 1.68), ('s', -1.18)], [('n', -.95), ('n', .95), ('w', 0.4), ('e', 1.5)], bm=4)
simple('guest', 4.4, 3.8, 2.70, [o_('s', 0, 1.70, .60, 1.60, parts=2), o_('e', .3, 1.0, .60, 1.60)], [d_('w', -.8, 'entry')], [('w', .20)], [('n', -1.0), ('n', 1.0), ('e', -1.3)], bm=3)
# ---- laundry
def laundry():
    n = 'laundry'; W, D, H = 2.8, 2.8, 2.6; wins = [o_('w', .35, 1.05, 1.08, 1.14)]; doors = [d_('e', .4, 'kitchen')]; d = .62; low = [(.02, .80, .12, .62, 'pair')]; ups = [(-1.38, -.72, 1.46, 2.22, 'pair'), (-.72, -.06, 1.46, 2.22, 'pair'), (.62, 1.38, 1.46, 2.22, 'pair')]; tall = [(.82, 1.38, .12, .88, 'l')]; pl = cab(low + tall, 'shaker', d - .02, W, D, 'n')[2] + cab(ups, 'shaker', .33, W, D, 'n')[2]
    def lo(st): return {'parts': {'front': join(cab(low + tall, st, d - .02, W, D, 'n')[0] + carcass(0, 1.39, .10, .66, d - .02, 'n', W, D) + carcass(.81, 1.39, .6, .895, d - .02, 'n', W, D) + carcass(0, .06, .6, .895, d - .02, 'n', W, D) + carcass(-1.395, -1.375, 0, .895, d - .02, 'n', W, D) + [toe(0, 1.39, d - .02, 'n', W, D)])}, 'box': [boxof('n', 0, 1.4, 0, .93, 0, .62, W, D)]}
    def up(st):
        L = []; G = []; T = []; U = [(-1.39, -.05), (.61, 1.39)]; bx = [boxof('n', a, b, 1.46, 2.24, 0, .33, W, D) for a, b in U]
        for a, b in U:
            if st == 'shelves': L += [place(rbox(b - a, .034, .28, .008, [4, 1, 2], 3).move((a + b) / 2, y, .14), 'n', 0, W, D) for y in (1.50, 1.90)] + [place(tube([(x, y - .017, .20), (x, y - .06, .17), (x, y - .13, .06), (x, y - .15, .012)], .009, 9), 'n', 0, W, D) for x in (a + .14, b - .14) for y in (1.5, 1.9)]; T += [topof('n', a + .05, b - .05, y + .017, .04, .25, W, D) for y in (1.5, 1.9)]
            else:
                L += carcass(a, b, 1.46, 2.24, .33, 'n', W, D, st == 'glass', 1)
                if st == 'glass': T += [topof('n', a + .05, b - .05, y, .05, .27, W, D) for y in (1.48, 1.86)]
        if st == 'shelves': bx = [boxof('n', a, b, y - .017, y + .017, 0, .28, W, D) for a, b in U for y in (1.5, 1.9)]
        else: a, g, _ = cab(ups, st, .33, W, D, 'n'); L += a; G += g
        L += [place(tube([(-.04, 1.72, .16), (.60, 1.72, .16)], .011, 12, n=3), 'n', 0, W, D)]; P = {'front': join(L)}
        if G: P['glass'] = join(G)
        return {'parts': P, 'box': bx, 'top': T}
    def ctr(): m = join([ledge(-1.4, .08, 0, .645, 'n', W, D), ledge(.74, 1.4, 0, .645, 'n', W, D), ledge(.06, .76, 0, .115, 'n', W, D)]); return {'parts': {'stone': flatuv(m)}, 'top': [topof('n', -1.34, .02, .934, .08, .56, W, D), topof('n', .80, 1.34, .934, .08, .56, W, D)], 'box': [boxof('n', -1.4, 1.4, .90, .93, 0, .64, W, D)]}
    def snk(): w, h, dd = .66, .30, .52; o = resample(poly_round(w, dd, .03, 5), 96); i = resample(poly_round(w - .07, dd - .075, .05, 6), 96); row = lambda p, y: np.stack([p[:, 0], np.full(96, y), p[:, 1]], -1); S = [row(o, y) for y in np.linspace(-h, -.012, 5)] + [row(inset(o, .004), -.003), row(inset(o, .010), 0), row(inset(i, -.006), 0), row(i, -.006), row(i, -.12), row(inset(i, .012), -.23), row(inset(i, .05), -.265), row(inset(i, .18), -.27)]; m = fixout(loft(np.array(S), cap=True)); return {'parts': {'ceramic': place(m.move(.41, .930, .385), 'n', 0, W, D), 'metal': place(lathe([(.0004, .003), (.03, .003), (.036, -.002)][::-1], 24).move(.41, .663, .385), 'n', 0, W, D)}}
    def spl(): return tilewalls([wallrect(-1.4, 1.4, .934, 1.46, 'n', W, D)])
    ex = [{'k': 'lowers', 'kind': 'cabs', 'name': 'Lower cabinets', 'styles': own(n, 'low', {s: (lambda s=s: lo(s)) for s in ('shaker', 'bead', 'flat')}), 'at': [[0, 0, 0, 0]]}, {'k': 'uppers', 'kind': 'cabs', 'name': 'Upper cabinets', 'styles': own(n, 'up', {s: (lambda s=s: up(s)) for s in ('shaker', 'bead', 'flat', 'glass', 'shelves')}), 'at': [[0, 0, 0, 0]]}, {'k': 'pulls', 'kind': 'pulls', 'styles': PL, 'at': pl, 'up': 'uppers'}, {'k': 'counter', 'kind': 'counter', 'name': 'Counter', 'styles': own(n, 'ctr', {'slab': ctr}), 'at': [[0, 0, 0, 0]]}, {'k': 'splash', 'kind': 'splash', 'styles': own(n, 'spl', {'flat': spl}), 'at': [[0, 0, 0, 0]]}, {'k': 'sink', 'kind': 'sink', 'styles': own(n, 'sink', {'apron': snk}), 'at': [[0, 0, 0, 0]]}, {'k': 'faucet', 'kind': 'faucet', 'styles': FA, 'at': [spot('n', .41, .934, .060, W, D)]}, {'k': 'washer', 'kind': 'washer', 'name': 'Washer', 'styles': ['wa_wash'], 'at': [spot('n', -1.06, 0, .02, W, D)]}, {'k': 'dryer', 'kind': 'washer', 'name': 'Dryer', 'styles': ['wa_dry'], 'at': [spot('n', -.40, 0, .02, W, D)]}]
    room(n, shell=lambda: shell(W, D, H, wins, doors, gaps={'n': [(-1.4, 1.4)]}), fix=fixes(n, W, D, H, doors, [('e', -.24)], [('n', -.30, 1.14), ('s', .5)], ex + [wainfix(n, W, D, H, wins, doors, .98, {'n': [(-1.4, 1.4)], 'w': [(.76, 1.4)], 'e': [(-1.4, -.76)]}), beamfix(n, W, D, H, 2)]), solid=[solidof('n', -1.4, 1.4, .67, W, D)])
laundry()
# ---- porch: a roof on posts. The house is on the far side (n) and the right (e)
def porch():
    n = 'porch'; W, D, H = 7.0, 2.6, 2.70; wins = [dict(wall='s', at=0, w=W - .02, y=.0, h=H - .30, kind='bay'), dict(wall='w', at=0, w=D - .02, y=0, h=H - .30, kind='bay')]; doors = [('n', 1.5, .96, 2.10, 'entry'), ('s', .2, 1.3, 2.2, 'garden')]; PX = [-3.36, -1.15, 1.15, 3.36]
    def sh():
        d = shell(W, D, H, wins, doors[:1], crown=False, base=False); a, b, c = win_(1.0, .56, 1.68, 'sash'); T = [d['parts']['trim'], place(a, 'n', -1.6, W, D)] + [rbox(W + .1, .30, .14, .010, [6, 1, 1], 2).move(0, H - .15, D / 2 - .06), rbox(.14, .30, D, .010, [1, 1, 3], 2).move(-W / 2 + .06, H - .15, 0)] + [place(straight(-l / 2, l / 2, H, CROWN, -1), wl, 0, W, D) for wl, l in (('n', W), ('e', D))]; S = [place(b, 'n', -1.6, W, D)]; dk = place(grid(2, 2, 1.0, 1.68).move(0, .56, -.12), 'n', -1.6, W, D); lights = [place(m, 'n', 1.5 + s * .78, W, D) for s in (1, -1) for m in win_(.34, .10, 2.0, 'light', 1, 1, 5)[1:2]]; dk2 = [place(grid(2, 2, .34, 2.0).move(0, .10, -.11), 'n', 1.5 + s * .78, W, D) for s in (1, -1)]
        S += lights; d['parts'] = {'trim': join(T), 'sash': join(S), 'dark': join([dk] + dk2)}; d['open'] += [{'wall': 'n', 'at': -1.6, 'w': 1.0, 'y': .56, 'h': 1.68, 'kind': 'blind_', 'path': outline('sash', 1.0, .56, 1.68)}] + [{'wall': 'n', 'at': 1.5 + s * .78, 'w': .34, 'y': .10, 'h': 2.0, 'kind': 'blind_', 'path': outline('sash', .34, .10, 2.0)} for s in (1, -1)]; return d
    spots = [(x, D / 2 - .06) for x in PX] + [(-W / 2 + .06 + .08, -D / 2 + .10)]
    def post(k):
        h = H - .30; L = []
        if k == 'square': L = [rbox(.14, h, .14, .010, [1, 6, 1], 2).uv(turn=True).move(0, h / 2, 0), rbox(.20, .16, .20, .010, 1, 2).move(0, .08, 0), rbox(.19, .05, .19, .012, 1, 2).move(0, h - .025, 0), rbox(.17, .03, .17, .010, 1, 2).move(0, h - .10, 0)] + [rbox(.09, h - .5, .150, .006, 1, 2).uv(turn=True).move(0, h / 2 + .04, 0), rbox(.150, h - .5, .09, .006, 1, 2).uv(turn=True).move(0, h / 2 + .04, 0)]
        elif k == 'round': L = [lathe(smooth([(.0004, .08), (.105, .08), (.112, .10), (.105, .125), (.090, .14), (.088, .9), (.074, h - .16), (.076, h - .13), (.092, h - .10), (.098, h - .06), (.0004, h - .06)], 5), 40), rbox(.25, .08, .25, .008, 1, 2).move(0, .04, 0), rbox(.23, .06, .23, .008, 1, 2).move(0, h - .03, 0)]
        else: L = [loft(np.array([np.stack([o[:, 0], np.full(len(o), y), o[:, 1]], -1) for y, w in ((.86, .22), (h - .06, .13)) for o in (resample(poly_round(w, w, .01, 3), 40),)]), cap=True, turn=True), rbox(.21, .06, .21, .010, 1, 2).move(0, h - .03, 0), rbox(.38, .06, .38, .014, 1, 3).move(0, .85, 0)]; return {'parts': {'wood': join([fixout(q) if i == 0 else q for i, q in enumerate(L)]), 'brick': (lambda m: (setattr(m, 'U', np.stack([m.P[:, 0] + m.P[:, 2], m.P[:, 1]], -1)), m)[1])(rbox(.32, .82, .32, .010, [3, 6, 3], 2).move(0, .41, 0))}, 'box': [[0, .42, 0, .16, .42, .16], [0, 1.6, 0, .09, .8, .09]]}
        return {'parts': {'wood': join(L)}, 'box': [[0, h / 2, 0, .07, h / 2, .07]]}
    def rail(k):
        L = []; seg = [((PX[0] + .10, D / 2 - .06), (PX[1] - .10, D / 2 - .06)), ((PX[2] + .10, D / 2 - .06), (PX[3] - .10, D / 2 - .06)), ((-W / 2 + .14, -D / 2 + .2), (-W / 2 + .14, D / 2 - .16))]
        for a, b in seg:
            a, b = A(*a), A(*b); l = np.linalg.norm(b - a); q = [rbox(l, .045, .085, .014, [4, 1, 1], 3).move(0, .90, 0), rbox(l, .05, .045, .008, [4, 1, 1], 2).move(0, .84, 0), rbox(l, .05, .045, .008, [4, 1, 1], 2).move(0, .12, 0)]
            if k == 'baluster': n_ = int(l / .115); q += [turned(.70, .017, 2, 12).move(-l / 2 + l * (i + .5) / n_, .135, 0) for i in range(n_)]
            elif k == 'cross': n_ = max(1, round(l / .85)); w = l / n_; an = np.arctan2(.68, w - .05); ll = np.hypot(.68, w - .05); q += [rbox(ll, .038, .030, .006, [4, 1, 1], 2).rot('z', s * an).move(-l / 2 + w * (i + .5), .48, 0) for i in range(n_) for s in (1, -1)] + [rbox(.045, .70, .04, .006, 1, 2).uv(turn=True).move(-l / 2 + w * i, .48, 0) for i in range(1, n_)]
            else: q += [tube([(-l / 2, y, 0), (l / 2, y, 0)], .004, 8, n=2) for y in np.linspace(.22, .76, 7)]
            m = join(q); th = np.arctan2(-(b - a)[1], (b - a)[0]); L.append(m.rot('y', th).move((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))
        return {'parts': {'wood': join(L)}, 'box': [[(PX[0] + PX[1]) / 2, .88, D / 2 - .06, .95, .05, .04], [(PX[2] + PX[3]) / 2, .88, D / 2 - .06, .95, .05, .04]]}
    def steps(): return {'parts': {'wood': join([rbox(2.0, .05, .32, .012, [5, 1, 1], 3).move(0, -.02 - i * .17, D / 2 + .10 + i * .28) for i in range(3)])}}
    ex = [{'k': 'posts', 'kind': 'posts', 'styles': own(n, 'post', {'square': lambda: post('square'), 'round': lambda: post('round'), 'craft': lambda: post('craft')}), 'at': [[x, 0, z, 0] for x, z in spots]}, {'k': 'rail', 'kind': 'rail', 'styles': own(n, 'rail', {'baluster': lambda: rail('baluster'), 'cross': lambda: rail('cross'), 'cable': lambda: rail('cable')}) + ['none'], 'at': [[0, 0, 0, 0]]}, {'k': 'steps', 'kind': 'steps', 'styles': own(n, 'steps', {'wood': steps}), 'at': [[0, 0, 0, 0]]}]
    f = [q for q in fixes(n, W, D, H, doors[:1], [], [('n', -.4)], ex)]
    for q in f:
        if q['k'] == 'door0': q['styles'] = ['df_half', 'df_craft', 'df_round']
    room(n, shell=sh, fix=f, solid=[], go=[{'to': 'garden', 'x': 0, 'z': D / 2}])
porch()
# ---- garden: four walls and the sky
def garden():
    n = 'garden'; W, D, H = 8.4, 6.4, 2.1; doors = [('e', 1.0, .84, 2.04, 'studio')]; wins = [dict(wall='s', at=-1.3, w=1.80, y=.02, h=2.02, kind='blind_')]
    def sh():
        d = shell(W, D, H, [], doors, crown=False, base=False, casing=True); a, b, c = win_(1.80, .02, 2.02, 'french', 2, 2, 5); d['parts']['trim'] = join([d['parts']['trim'], place(a, 's', -1.3, W, D)] + [rbox(W + .3, .06, .28, .016, [8, 1, 1], 3).move(0, H + .02, -D / 2 - .10), rbox(.28, .06, D + .3, .016, [1, 1, 6], 3).move(W / 2 + .10, H + .02, 0), rbox(.28, .06, D + .3, .016, [1, 1, 6], 3).move(-W / 2 - .10, H + .02, 0)]); d['parts']['sash'] = place(b, 's', -1.3, W, D); d['parts']['dark'] = place(grid(2, 2, 1.80, 2.02).move(0, .02, -.11), 's', -1.3, W, D)
        fac = M([(-W / 2 - 1.5, H - .001, D / 2), (W / 2 + 1.5, H - .001, D / 2), (-W / 2 - 1.5, 3.0, D / 2), (W / 2 + 1.5, 3.0, D / 2)], [[0, 1, 2], [2, 1, 3]], [(-W / 2 - 1.5, H), (W / 2 + 1.5, H), (-W / 2 - 1.5, 3.0), (W / 2 + 1.5, 3.0)]); fac = fac if normals(fac, 3)[0, 2] < 0 else fac.flip(); d['parts']['aswalls'] = fac
        d['parts']['trim'] = join([d['parts']['trim'], rbox(W + 3.4, .16, .03, .006, [10, 1, 1], 2).move(0, 3.06, D / 2 - .38), rbox(W + 3.4, .02, .42, .006, [10, 1, 2], 2).move(0, 2.99, D / 2 - .18), tube([(-W / 2 - 1.7, 3.08, D / 2 - .44), (W / 2 + 1.7, 3.08, D / 2 - .44)], .05, 14, n=2)]); rf = []
        for i in range(12): y = 3.10 + i * .115; z = D / 2 - .40 + i * .20; rf.append(rbox(W + 3.4, .016, .26, .006, [24, 1, 1], 1).rot('x', .52).move(0, y, z))
        d['parts']['roof'] = join(rf); d['open'] = [{'wall': 'c', 'x': 0, 'z': 0, 'w': W, 'd': D, 'kind': 'all'}, {'wall': 's', 'at': -1.3, 'w': 1.80, 'y': .02, 'h': 2.02, 'kind': 'blind_', 'path': outline('sash', 1.80, .02, 2.02)}]; return d
    def bed(k): # planting along the far wall and the left
        g = rng(71); lv = []; pt = []; st = []; run_ = [(-W / 2 + .5 + i * .42, -D / 2 + .36 + .10 * np.sin(i * 1.7)) for i in range(19)] + [(-W / 2 + .36 + .1 * np.sin(i), -D / 2 + 1.0 + i * .44) for i in range(9)]
        for j, (x, z) in enumerate(run_):
            if k == 'box': kinds = 'ball'
            elif k == 'cottage': kinds = ['rose', 'lav', 'ball', 'daisy', 'lav'][j % 5]
            else: kinds = ['grass', 'grass', 'lav'][j % 3]
            if kinds == 'ball':
                r = g.uniform(.20, .27); n_ = 150
                for i in range(n_): q = 1 - 2 * (i + .5) / n_; a = i * 2.39996; dd = A(np.sqrt(1 - q * q) * np.cos(a), q, np.sqrt(1 - q * q) * np.sin(a)); f = g.uniform(.75, 1.15); 
                for i in range(n_):
                    q = 1 - 2 * (i + .5) / n_; a = i * 2.39996; dd = A(np.sqrt(1 - q * q) * np.cos(a), q, np.sqrt(1 - q * q) * np.sin(a)); f = g.uniform(.7, 1.15); 
                    if dd[1] < -.75: continue
                    t1 = np.cross(dd, g.normal(size=3)); t1 /= np.linalg.norm(t1); lv.append(aim2(leaf(.094, .062, .3, .1, 2, 1, c0=(.17 * f, .28 * f, .12 * f), c1=(.27 * f, .41 * f, .17 * f)), A(x, r * .92, z) + dd * r * g.uniform(.82, 1.0), t1 + dd * .5, dd))
            elif kinds == 'grass':
                for i in range(32): a = g.uniform(0, 6.28); L_ = g.uniform(.45, .85); e = g.uniform(.95, 1.45); f = g.uniform(.8, 1.15); lv.append(aim(leaf(L_, .014, .9, .1, 4, 1, c0=(.34 * f, .42 * f, .20 * f), c1=(.66 * f, .62 * f, .36 * f)), (x + g.normal() * .04, .02, z + g.normal() * .04), A(np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)), g.uniform(-.4, .4)))
            else:
                hgt = {'rose': .62, 'lav': .46, 'daisy': .42}[kinds]
                for i in range(52): a = g.uniform(0, 6.28); r = g.uniform(.03, .20); y = g.uniform(.04, hgt * .75); f = g.uniform(.75, 1.15); c0, c1 = ((.20, .33, .15), (.32, .46, .21)) if kinds != 'lav' else ((.38, .45, .34), (.52, .58, .45)); lv.append(aim(leaf(g.uniform(.05, .09) if kinds != 'lav' else .10, .040 if kinds != 'lav' else .009, .4, .2, 3, 1, c0=tuple(np.array(c0) * f), c1=tuple(np.array(c1) * f)), (x + r * np.cos(a), y, z + r * np.sin(a)), A(np.cos(a), g.uniform(.2, 1.6), np.sin(a)), g.uniform(-1, 1)))
                for i in range({'rose': 9, 'lav': 24, 'daisy': 15}[kinds]):
                    a = g.uniform(0, 6.28); r = g.uniform(.02, .22); y = hgt * g.uniform(.75, 1.1); c = A(x + r * np.cos(a), y, z + r * np.sin(a)); st.append(tube([(x + r * .3 * np.cos(a), .02, z + r * .3 * np.sin(a)), (x + r * .7 * np.cos(a), y * .6, z + r * .7 * np.sin(a)), c], .0022, 4, cap=False, n=3))
                    if kinds == 'lav':
                        for q in range(12): t = q / 11; b = q * 2.4; f = g.uniform(.85, 1.1); pt.append(aim(leaf(.018, .011, .2, .2, 2, 1, c0=(.86 * f, .84 * f, .88 * f), c1=(1, .98, 1)), c + A(np.cos(b) * .006, -.05 + t * .10, np.sin(b) * .006), A(np.cos(b), .8, np.sin(b))))
                    elif kinds == 'rose':
                        up = A(np.cos(a) * .35, 1, np.sin(a) * .35); up /= np.linalg.norm(up)
                        for ring, (nn, sz, el) in enumerate(((6, .042, .35), (5, .034, .8), (4, .024, 1.2))):
                            for q in range(nn): b = q * 2 * pi / nn + ring * .6; t1 = np.cross(up, [1, .1, .2]); t1 /= np.linalg.norm(t1); t2 = np.cross(up, t1); o = t1 * np.cos(b) + t2 * np.sin(b); f = g.uniform(.86, 1.0) - ring * .05; pt.append(aim2(leaf(sz, sz * 1.1, -.7, .1, 3, 1, c0=(.82 * f, .80 * f, .80 * f), c1=(f, f, f)), c, o * np.cos(el) + up * np.sin(el), up * np.cos(el) - o * np.sin(el)))
                    else:
                        for q in range(11): b = q * 2 * pi / 11; pt.append(aim2(leaf(.030, .010, .1, .05, 2, 1, c0=(.9, .9, .88), c1=(1, 1, 1)), c, A(np.cos(b), .12, np.sin(b)), A(0, 1, 0)))
                        pt.append(lathe(smooth([(.0004, .004), (.007, .002), (.008, -.002)], 3), 10).move(*c).tint((.98, .80, .35)))
        P = {'leaf': join(lv), 'mulch': join([rbox(W - .1, .06, .72, .028, [30, 1, 4], 4).move(0, .02, -D / 2 + .36), rbox(.72, .06, 4.6, .028, [4, 1, 22], 4).move(-W / 2 + .36, .02, -.25)])}
        if pt: P['petal'] = join(pt)
        if st: P['bark'] = join(st)
        return {'parts': P, 'box': [[0, .22, -D / 2 + .34, W / 2 - .2, .22, .24], [-W / 2 + .34, .22, -.2, .24, .22, 2.2]]}
    ex = [{'k': 'beds', 'kind': 'beds', 'styles': own(n, 'bed', {'cottage': lambda: bed('cottage'), 'box': lambda: bed('box'), 'grass': lambda: bed('grass')}) + ['none'], 'at': [[0, 0, 0, 0]]}]
    f = fixes(n, W, D, H, doors, [], [], ex); room(n, shell=sh, fix=f, solid=[[0, -D / 2 + .36, W / 2, .40], [-W / 2 + .36, -.25, .40, 2.3]], go=[{'to': 'dining', 'wall': 's', 'at': -1.3, 'w': 1.8}])
garden()
# ---- the garden studio, the same room as before with its parts taken apart
simple('studio', 6.6, 5.4, 3.05, [o_('n', x, 1.12, .42, 2.12, kind='arch') for x in (-1.95, 0, 1.95)] + [o_('e', .2, 1.86, .0, 2.56, kind='archdoor')], [d_('w', 1.75, 'garden')], [('w', -1.12)], [('n', 1.0), ('w', .3)], bm=4)
R['studio']['fix'][-1]['styles'] = R['studio']['fix'][-1]['styles'][1:] + ['none']
def meta(name): r = R[name]; f = [{k: v for k, v in q.items()} for q in r['fix']]; return {'fix': f, 'solid': r.get('solid', []), 'go': r.get('go', []), **({'breast': r['breast']} if 'breast' in r else {})}
