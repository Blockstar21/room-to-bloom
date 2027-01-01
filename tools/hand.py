# The player's hands in a headset: one left hand with its bones, a knitted sleeve, and the ways it can hold. The right hand is the left one mirrored.
# python3 tools/hand.py  (same MH and MPFB paths as person.py). Writes assets/hand.json. The skin picture is the one person.py paints.
import os, sys; os.environ['YOUNGER'] = '1'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from person import *; from scipy.optimize import least_squares
h_ = lambda n: head_[n + '.L']; t_ = lambda n: tail_[n + '.L']; w0 = h_('wrist'); z = -(h_('finger3-1') - w0); z /= np.linalg.norm(z); ac = h_('finger2-1') - h_('finger5-1'); y = np.cross(ac, -z); y /= np.linalg.norm(y)
up_ = B[np.unique(F['body'][:, :, 0])]; y = y - z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); R0 = np.stack([x, y, z]); loc = lambda P: (np.asarray(P) - w0) @ R0.T  # wrist at the middle, fingers along -z, the back of the hand up
BN = ['hand', 'fore'] + [f'f{i}{j}' for i in range(1, 6) for j in (1, 2, 3)]; PA = [-1, 0] + [0 if j == 1 else 1 + (i - 1) * 3 + j - 1 for i in range(1, 6) for j in (1, 2, 3)]; HD = np.array([[0, 0, 0], [0, 0, 0]] + [loc(h_(f'finger{i}-{j}')) for i in range(1, 6) for j in (1, 2, 3)]); TP = np.array([loc(t_(f'finger{i}-3')) for i in range(1, 6)])
nail = loc(h_('finger3-3')); print('back of hand is up:', x.round(2), 'thumb side', loc(h_('finger1-2')).round(3), 'elbow', loc(h_('lowerarm01')).round(3))
wt = np.zeros((N0, 17)); 
for n, v in W.items():
    if not n.endswith('.L'): continue
    i = v[:, 0].astype(int)
    if n.startswith('finger'): k = 2 + (int(n[6]) - 1) * 3 + int(n[8]) - 1
    elif n.startswith(('wrist', 'metacarpal')): k = 0
    elif n.startswith('lowerarm'): k = 1
    else: continue
    wt[i, k] += v[:, 1]
wt[wt.sum(1) < 1e-6, 1] = 1; wt /= np.maximum(wt.sum(1, keepdims=True), 1e-9)
def fk(q): # q: rotation matrices for every bone, turned in the hand's own axes
    M_ = np.zeros((17, 4, 4))
    for b in range(17): T = np.eye(4); T[:3, :3] = q[b]; T[:3, 3] = HD[b] - q[b] @ HD[b]; M_[b] = T if PA[b] < 0 else M_[PA[b]] @ T
    return M_
def bend(a): # [spread, bend, bend, bend] for each finger, thumb first
    q = np.repeat(np.eye(3)[None], 17, 0)
    for i in range(5):
        b = 2 + i * 3; d = HD[b + 1] - HD[b]; d /= np.linalg.norm(d)
        if i: ax = np.cross(d, [0, 1, 0]); ax /= np.linalg.norm(ax); q[b] = rmat('y', a[i][0]) @ rmat(ax, -a[i][1]); q[b + 1] = rmat(ax, -a[i][2]); q[b + 2] = rmat(ax, -a[i][3])
        else: n = np.cross(d, HD[5] - HD[b]); n /= np.linalg.norm(n); q[b] = rmat(d, a[0][4] if len(a[0]) > 4 else 0) @ rmat(n, a[0][0]) @ rmat(np.cross(n, d), a[0][1]); f = np.cross(HD[b + 2] - HD[b + 1], [0, 1, 0]) * .35 + n * .9; f /= np.linalg.norm(f); q[b + 1] = rmat(f, a[0][2]); q[b + 2] = rmat(f, a[0][3])
    return q
at = lambda M_, b, p: (M_[b] @ np.r_[p, 1])[:3]
def pads(M_): return [at(M_, 4 + i * 3, TP[i] * .62 + HD[4 + i * 3] * .38) for i in range(5)]
test = fk(bend([[0, 0, 0, 0]] + [[0, .6, .6, .4]] * 4)); print('a bent middle fingertip goes down:', at(test, 10, TP[2]).round(3), 'from', TP[2].round(3))
# the skin: palm side of every fingertip, measured, so the brush meets skin and not bone
Q_ = F['body']; q3 = Q_[:, :, 0]; sel = ((fore[q3].mean(1) > .30)) & (B[q3].mean(1)[:, 0] > 0); LB = loc(B)
def skin(M_, ids): p = np.c_[LB[ids], np.ones(len(ids))]; return np.einsum('vb,bij,vj->vi', wt[ids], M_, p)[:, :3]
ids_ = np.unique(q3[sel]); tipv = []
for i in range(5):
    a, b = HD[4 + i * 3], TP[i]; d = (b - a) / np.linalg.norm(b - a); v = ids_[(wt[ids_, 4 + i * 3] > .6)]; L_ = LB[v] - a; t = L_ @ d; r_ = L_ - t[:, None] * d; rad = np.linalg.norm(r_, axis=1); tipv.append((v, float(np.median(rad)))); print('finger', i + 1, 'radius', round(float(np.median(rad)), 4))
def unpack(p): return [[p[0], p[1], p[2], p[3], p[4]], [p[5], p[6], p[7], p[8]], [p[9], p[10], p[11], p[12]], [p[13], p[14], p[15], p[16]], [p[17], p[18], p[19], p[20]]]
ROLL = 1.35 # the palm turns in a little, as it does with a controller in it
RB = .0066 # how thick the brush is where it's held
def err(p): # held like a wand, as a controller is: the handle lies across the palm, the thumb on one side, the first finger along it, the others around it
    M_ = fk(bend(unpack(p))); o, d = p[21:24], p[24:27] / np.linalg.norm(p[24:27]); P_ = pads(M_); e = []
    def off(x): w = x - o; s = w @ d; return w - s * d, s
    V_ = [off(x) for x in P_]; U_ = [v / (np.linalg.norm(v) + 1e-9) for v, _ in V_]
    for k in range(4): e.append((np.linalg.norm(V_[k][0]) - (tipv[k][1] * .86 + RB)) * (900 if k < 2 else 500))
    w, s0 = off(at(M_, 5, HD[5])); uw = w / np.linalg.norm(w); e += [(U_[0] @ U_[1] + .5) * 2, (V_[0][1] - V_[1][1] + .012) * 120, (V_[2][1] - V_[1][1] + .024) * 120, (V_[3][1] - V_[2][1] + .019) * 120, (V_[4][1] - V_[3][1] + .018) * 60, V_[1][1] * 120] + list((d - A(*WAND)) * 12)
    e += [max(0, U_[k] @ uw + .2) * 3 for k in (2, 3)] + [(np.linalg.norm(w) - .0215) * 250]
    a_ = at(M_, 0, np.zeros(3)); S_ = [(a_, at(M_, 2 + i * 3, HD[2 + i * 3]), .0175 + RB * .9) for i in range(1, 5)] + [(at(M_, 2 + i * 3 + j, HD[2 + i * 3 + j]), at(M_, 3 + i * 3 + j, HD[3 + i * 3 + j]), (.0165 if i == 0 and j == 0 else .0095 if i else .011) + RB * .9 - .0012 * i) for i in range(5) for j in range(2)]
    for a_, b_, rr in S_:
        for f_ in (.15, .4, .6, .8, .97): x = a_ + (b_ - a_) * f_; w, s = off(x); e.append(max(0, rr - np.linalg.norm(w)) * 500 * (s > -.115))
    e += [(np.linalg.norm(p[24:27]) - 1) * 10]; tgt = A(.25, .25, .25, .30, .1, .02, .45, .65, .30, 0, .95, 1.15, .5, -.03, 1.1, 1.25, .6, -.08, 1.15, 1.25, .6); e += list((p[:21] - tgt) * ([.5] * 5 + [2, .6, .6, .8] * 2 + [3, .8, .8, .8] * 2)); lo = np.minimum(p[:21] - ([-.6, -.4, -.1, -.25, -.9] + [-.25, -.1, .1, 0] * 4), 0); hi_ = np.maximum(p[:21] - ([.7, .8, .8, .9, .7] + [.25, 1.35, 1.6, .8] * 4), 0); e += list(lo * 20) + list(hi_ * 12); return np.array(e)
WAND = .60, -.28, -.75
def solve():
    best = None
    for o0 in ([0, -.035, -.10], [.01, -.04, -.11], [.02, -.03, -.10], [-.005, -.045, -.10]):
        p0 = np.r_[.3, .3, .3, .3, .2, .02, .45, .65, .3, 0, .95, 1.15, .5, -.03, 1.1, 1.25, .6, -.08, 1.15, 1.25, .6, o0, WAND]; s = least_squares(err, p0, x_scale=np.r_[np.ones(21), np.full(3, .05), np.ones(3)]); print(o0, round(s.cost, 3)); best = s if best is None or s.cost < best.cost else best
    return best.x
def quat(R): w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2; return [(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w]
import math
def sleeve(): # a knitted cuff and sleeve, from just above the wrist back to the elbow
    ang = np.linspace(0, 2 * pi, 29); fv = LB[np.unique(q3[(wt[q3][..., 1].mean(1) > .6) & sel])]; el = loc(h_('lowerarm01')); ax = el / np.linalg.norm(el); ex = np.cross([0, 1, 0], ax); ex /= np.linalg.norm(ex); ey = np.cross(ax, ex); L_ = np.linalg.norm(el); rng = np.random.default_rng(4); s_ = fv @ ax; rows = []
    rad = lambda t: np.array([max([((fv[k] - ax * s_[k]) @ (ex * np.cos(a) + ey * np.sin(a))) for k in np.where(abs(s_ - min(t, s_.max() - .01)) < .012)[0]] + [.022]) for a in ang[:-1]])
    prof = [(.050, -.0005), (.046, .0022), (.0455, .0048), (.050, .0062), (.060, .0058), (.072, .0056), (.078, .0062), (.084, .0100), (.095, .0125)] + [(t, .0125 + .0035 * np.sin(t * 95) * np.exp(-((t - .12) / .06) ** 2)) for t in np.linspace(.105, L_ + .01, 16)] + [(L_ + .025, .006), (L_ + .036, -.008), (L_ + .042, -.026), (L_ + .044, -.05)]; cache_ = {}
    for t, o in prof: r = rad(t); r = nd.gaussian_filter1d(r, 1.6, mode='wrap'); r = np.maximum(r + o + (.0016 * np.sin(ang[:-1] * 3 + t * 60) * (t > .09)), .0006); r = np.r_[r, r[0]]; rows.append(ax * t + np.outer(r * np.cos(ang), ex) + np.outer(r * np.sin(ang), ey))
    n, m = len(rows), len(ang); P_ = np.array(rows).reshape(-1, 3); v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(rows), axis=0), axis=-1).mean(1))]; U = np.stack([np.tile(ang * .042, n), np.repeat(v, m)], -1); F_ = []
    for i in range(n - 1):
        for j in range(m - 1): a = i * m + j; F_ += [[a, a + 1, a + m], [a + 1, a + m + 1, a + m]]
    F_ = np.array(F_); c = P_[F_].mean(1); N_ = np.cross(P_[F_[:, 1]] - P_[F_[:, 0]], P_[F_[:, 2]] - P_[F_[:, 0]]); out = ((c - np.outer(c @ ax, ax)) * N_).sum(1)[m * 8:m * 30].sum(); F_ = F_ if out > 0 else F_[:, ::-1]; return M(P_, F_, U), m
def finer(P, F_, W_, U_): # one round of smoothing subdivision (Loop). points on the picture's seam are joined for the shape and kept apart for the picture
    key = np.round(P * 1e6).astype(np.int64); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); p = P[ix]; f = inv[F_]; n = len(p); E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); op = np.concatenate([f[:, 2], f[:, 0], f[:, 1]]); eu, ei = np.unique(E, axis=0, return_inverse=True); ei = ei.ravel(); cnt = np.bincount(ei); so = np.zeros((len(eu), 3)); np.add.at(so, ei, p[op]); mid = (p[eu[:, 0]] + p[eu[:, 1]]) / 2; inn = cnt == 2; ep = np.where(inn[:, None], (p[eu[:, 0]] + p[eu[:, 1]]) * 3 / 8 + so / 8, mid)
    nb = np.zeros((n, 3)); val = np.zeros(n); np.add.at(nb, eu[:, 0], p[eu[:, 1]]); np.add.at(nb, eu[:, 1], p[eu[:, 0]]); np.add.at(val, eu.ravel(), 1); edge = np.zeros(n, bool); edge[eu[~inn].ravel()] = 1; b = np.where(val == 3, 3 / 16, 3 / (8 * np.maximum(val, 1))); q = np.where(edge[:, None], p, p * (1 - val * b)[:, None] + nb * b[:, None])
    E2 = np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1); e2, i2 = np.unique(E2, axis=0, return_inverse=True); i2 = i2.ravel(); m = len(F_); look = {tuple(e): i for i, e in enumerate(eu)}; wh = np.array([look[tuple(sorted((inv[a], inv[b_])))] for a, b_ in e2]); N_ = len(P); P2 = np.concatenate([q[inv], ep[wh]]); W2 = np.concatenate([W_, (W_[e2[:, 0]] + W_[e2[:, 1]]) / 2]); U2 = np.concatenate([U_, (U_[e2[:, 0]] + U_[e2[:, 1]]) / 2]); a, b_, c = F_.T; x, y_, z_ = N_ + i2[:m], N_ + i2[m:2 * m], N_ + i2[2 * m:]; return P2, np.concatenate([np.stack(t, 1) for t in ((a, x, z_), (x, b_, y_), (z_, y_, c), (x, y_, z_))]), W2, U2
def welded(P, F_): # normals that ignore the picture's seam
    key = np.round(P * 1e6).astype(np.int64); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); return normals(M(P[ix], inv[F_]), 9)[inv]
def palm(N_, W_): # how much each point faces the way the palm does, each finger by its own bones
    up = np.zeros((17, 3)); up[:2] = [0, 1, 0]
    for i in range(5):
        for j in range(3):
            b = 2 + i * 3 + j; d = (HD[b + 1] if j < 2 else TP[i]) - HD[b]; d /= np.linalg.norm(d)
            if i: a = np.cross(d, [0, 1, 0]); u = np.cross(a, d)
            else: n_ = np.cross(HD[3] - HD[2], HD[5] - HD[2]); u = -np.cross(n_, d) * .8 + n_ / np.linalg.norm(n_) * 0; u = u if u @ (HD[5] - HD[2]) < 0 else -u
            up[b] = u / np.linalg.norm(u)
    return ss(.05, .62, -(N_ * (W_ @ up)).sum(1)) * (1 - W_[:, 1] * .8)
def bake():
    p = solve(); W_ = unpack(p); print('grip', p.round(2)); MG = fk(bend(W_)); o, d = p[21:24], p[24:27] / np.linalg.norm(p[24:27])
    # the brush in the hand: it lies along -z of its own group, so the hand is turned to meet it
    up = np.array([0, 1, 0]) - d * d[1]; up /= np.linalg.norm(up); up = rmat(d, ROLL) @ up; Bz = -d; Bx = np.cross(up, Bz); RBr = np.stack([Bx, up, Bz], 1); o = o + d * ((pads(MG)[1] - o) @ d)
    press = [list(a) for a in W_]; press[0][2] += .10; press[0][3] += .22; press[1][1] += .05; press[1][2] -= .10; press[1][3] += .30; press[2][3] += .12; open_ = [[-.05, .02, .08, .05, -.15], [.10, .18, .22, .12], [.03, .22, .28, .14], [-.05, .28, .32, .16], [-.14, .34, .34, .18]]; point = [[.2, .2, .2, .3, 0], [0, .08, .10, .05], [0, 1.1, 1.3, .6], [-.03, 1.15, 1.35, .6], [-.08, 1.2, 1.3, .6]]
    poses = {k: [[round(float(x), 5) for x in quat(r)] for r in bend(a)] for k, a in (('brush', W_), ('press', press), ('open', open_), ('point', point))}
    hi, hF, hU = handmesh(LB, sel); S, m = sleeve(); S.N = normals(S, 9); nn = S.N.reshape(-1, m, 3); nn[:, 0] = nn[:, -1] = (nn[:, 0] + nn[:, -1]); S.N = nn.reshape(-1, 3); S.N /= np.linalg.norm(S.N, axis=1, keepdims=True) + 1e-9
    sk = lambda P, w: np.einsum('vb,bij,vj->vi', w, MG, np.c_[P, np.ones(len(P))])[:, :3]; b64 = lambda a: base64.b64encode(a.tobytes()).decode(); r4 = lambda a: a.astype(np.float32)
    out = {'hd': HD.round(5).tolist(), 'pa': PA, 'poses': poses, 'brush': {'at': o.round(5).tolist(), 'r': quat(RBr)}, 'el': loc(h_('lowerarm01')).round(4).tolist()}
    lo = (LB[hi], hF, wt[hi], hU)
    for nm, (P_, F_, W4, U_) in (('hand', finer(*lo)), ('handlo', lo)):
        N_ = welded(P_, F_); g = M(sk(P_, W4), F_, U_); g.N = welded(g.P, F_); ao = shade([g, S], rays=96, far=.05, floor=False); w4 = np.argsort(-W4, 1)[:, :4]; ww = np.take_along_axis(W4, w4, 1); ww /= ww.sum(1, keepdims=True); i8 = lambda a: np.round(np.clip(a, -1, 1) * 127).astype(np.int8)
        out[nm] = {'p': b64(r4(P_)), 'n': b64(i8(np.c_[N_, palm(N_, W4)])), 'u': b64(r4(U_)), 'ao': b64(np.round((.25 + .75 * ao[0]) * 255).astype(np.uint8)), 'b': b64(w4.astype(np.uint8)), 'w': b64(np.round(ww * 255).astype(np.uint8)), 'i': b64(F_.astype(np.uint16))}; print(nm, len(F_))
    i8 = lambda a: np.round(np.clip(a, -1, 1) * 127).astype(np.int8); out['sleeve'] = {'p': b64(r4(S.P)), 'n': b64(i8(np.c_[S.N, S.N[:, :1] * 0])), 'u': b64(r4(S.U)), 'ao': b64(np.round((.35 + .65 * ao[1]) * 255).astype(np.uint8)), 'i': b64(S.F.astype(np.uint16))}
    json.dump(out, open(OUT + '/hand.json', 'w'), separators=(',', ':')); print('sleeve', len(S.F), os.path.getsize(OUT + '/hand.json') // 1024, 'KB', 'brush', o.round(3), d.round(2)); print('distance pads to brush', [round(float(np.linalg.norm(np.cross(x - o, d))), 4) for x in pads(MG)])
if __name__ == '__main__': bake()
