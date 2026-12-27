# Marian: a real adult shaped from the CC0 MakeHuman base (tools/human/LICENSE.txt), posed, dressed in cloth that was dropped on her, with painted skin and brushed hair.
# python3 tools/person.py  (MH=path to a makehuman checkout, MPFB=path to an mpfb2 checkout). Writes assets/marian.json and assets/marian_skin.jpg
import numpy as np, json, os, sys, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import *; from bake_textures import noise, fbm, hx, nrm; from PIL import Image; from scipy.spatial import cKDTree
MH = os.path.expanduser(os.environ.get('MH', '~/dl/mh')) + '/makehuman/data/'; MP = os.path.expanduser(os.environ.get('MPFB', '~/dl/mpfb2-x')) + '/src/mpfb/data/textures/'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
V = []; VT = []; F = {}; g = None
for l in open(MH + '3dobjs/base.obj'):
    p = l.split()
    if not p: continue
    if p[0] == 'v': V.append([float(x) for x in p[1:4]])
    elif p[0] == 'vt': VT.append([float(x) for x in p[1:3]])
    elif p[0] == 'g': g = p[1]
    elif p[0] == 'f': F.setdefault(g, []).append([[int(q) - 1 for q in x.split('/')[:2]] for x in p[1:]])
V = np.array(V); VT = np.array(VT); F = {k: np.array(v) for k, v in F.items()}; N0 = len(V)
def target(f): d = np.zeros((N0, 3)); [d.__setitem__(int(q[0]), [float(x) for x in q[1:4]]) for q in (l.split() for l in open(MH + 'targets/' + f + '.target') if l[0] not in '#\n') if len(q) == 4]; return d
MIX = {'macrodetails/caucasian-female-old': .72, 'macrodetails/caucasian-female-young': .28, 'macrodetails/universal-female-old-averagemuscle-averageweight': .72, 'macrodetails/universal-female-young-averagemuscle-averageweight': .28, 'macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions': .35, 'macrodetails/proportions/female-old-averagemuscle-averageweight-idealproportions': .30, 'expression/units/caucasian/mouth-corner-puller': .10}
B = V.copy()
for k, w in MIX.items():
    if os.path.exists(MH + 'targets/' + k + '.target'): B += target(k) * w
    else: print('no', k)
face = lambda n: target('expression/units/caucasian/' + n)
MORPH = {'blink': face('eye-left-closure') + face('eye-right-closure'), 'smile': face('mouth-corner-puller') * .85 + face('mouth-part-later') * .03 + (face('eye-left-slit') + face('eye-right-slit')) * .28 + face('nose-left-elevation') * .15 + face('nose-right-elevation') * .15, 'open': face('mouth-open') * .55, 'brow': (face('eyebrows-left-up') + face('eyebrows-right-up')) * .8 + (face('eyebrows-left-inner-up') + face('eyebrows-right-inner-up')) * .5, 'think': (face('eyebrows-left-inner-up') + face('eyebrows-right-inner-up')) * .5 + face('mouth-compression') * .6}
S = .1; feet = B[np.unique(F['body'][:, :, 0]), 1].min(); B = (B - [0, feet, 0]) * S; MORPH = {k: v * S for k, v in MORPH.items()}
sk = json.load(open(MH + 'rigs/default.mhskel')); wj = json.load(open(MH + 'rigs/default_weights.mhw'))['weights']; J = lambda n: B[sk['joints'][n]].mean(0); bones = sk['bones']; names = list(bones); head_ = {n: J(bones[n]['head']) for n in names}; tail_ = {n: J(bones[n]['tail']) for n in names}; par = {n: bones[n]['parent'] for n in names}
print('height %.2f' % B[np.unique(F['body'][:, :, 0]), 1].max(), 'eyes', B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0).round(3))
W = {n: np.array(v) for n, v in wj.items()}; tot = np.zeros(N0)
for v in W.values(): np.add.at(tot, v[:, 0].astype(int), v[:, 1])
def rotbetween(a, b): a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; s = np.linalg.norm(v); return np.eye(3) if s < 1e-8 else rmat(v / s, np.arctan2(s, c))
CURL = -1; NECKUP = 0.012
class Pose:
    def __init__(s): s.M = {n: np.eye(4) for n in names}
    def kids(s, n): out = [n]; i = 0; 
    def under(s, n): return [m for m in names if s.isunder(m, n)]
    def isunder(s, m, n):
        while m: 
            if m == n: return True
            m = par[m]
        return False
    def at(s, n, end='head'): p = (head_ if end == 'head' else tail_)[n]; return (s.M[n] @ np.r_[p, 1])[:3]
    def turn(s, n, R, pivot=None): 
        c = s.at(n) if pivot is None else pivot; T = np.eye(4); T[:3, :3] = R; T[:3, 3] = c - R @ c
        for m in s.under(n): s.M[m] = T @ s.M[m]
    def aim(s, n, to, end): s.turn(n, rotbetween(s.at(*end) - s.at(n), np.asarray(to, float) - s.at(n)))
    def twist(s, n, a, end): s.turn(n, rmat(s.at(*end) - s.at(n), a))
    def arm(s, sd, wrist, pole, palm, finger): # shoulder, elbow and wrist from where the hand should be
        u, l, h = 'upperarm01.' + sd, 'lowerarm01.' + sd, 'wrist.' + sd; a = s.at(u); w = np.asarray(wrist, float); L1 = np.linalg.norm(head_[l] - head_[u]); L2 = np.linalg.norm(head_[h] - head_[l]); d = min(np.linalg.norm(w - a), (L1 + L2) * .995); x = (w - a) / np.linalg.norm(w - a); c = (L1 ** 2 + d ** 2 - L2 ** 2) / (2 * L1 * d); q = np.asarray(pole, float); q = q - x * (q @ x); q /= np.linalg.norm(q); e = a + x * L1 * c + q * L1 * np.sqrt(max(0, 1 - c * c)); s.aim(u, e, (l,)); s.aim(l, a + x * d, (h,)); fb = 'finger3-1.' + sd; s.aim(h, s.at(h) + np.asarray(finger, float), (fb,)); f = s.at(fb) - s.at(h); f /= np.linalg.norm(f); ac = s.at('finger2-1.' + sd) - s.at('finger5-1.' + sd); n = np.cross(ac, f) * (-1 if sd == 'L' else 1); n -= f * (n @ f); n /= np.linalg.norm(n); t = np.asarray(palm, float); t = t - f * (t @ f); t /= np.linalg.norm(t); an = np.arctan2(np.cross(n, t) @ f, n @ t); s.turn('lowerarm02.' + sd, rmat(s.at(h) - s.at('lowerarm02.' + sd), an * .5)); s.turn(h, rmat(f, an * .5))
    def curl(s, sd, a, spread=0, thumb=0):
        for i in range(2, 6):
            ax = s.at('finger2-1.' + sd) - s.at('finger5-1.' + sd); ax /= np.linalg.norm(ax)
            for j in (1, 2, 3): s.turn(f'finger{i}-{j}.{sd}', rmat(ax * (-1 if sd == 'L' else 1) * CURL, a * (1 + (i - 2) * .10) * (.8 if j == 1 else 1)))
        if thumb: ax = s.at('finger1-2.' + sd) - s.at('finger1-1.' + sd); ac = np.cross(ax, s.at('finger3-1.' + sd) - s.at('wrist.' + sd)); s.turn('finger1-1.' + sd, rmat(ac, thumb))
    def close(s, sd, k=.85): # fingers side by side, the way a resting hand holds them
        r = s.at('finger3-2.' + sd) - s.at('finger3-1.' + sd); r /= np.linalg.norm(r); n = np.cross(s.at('finger2-1.' + sd) - s.at('finger5-1.' + sd), s.at('finger3-1.' + sd) - s.at('wrist.' + sd)); n /= np.linalg.norm(n)
        for i in (2, 4, 5):
            d = s.at(f'finger{i}-2.{sd}') - s.at(f'finger{i}-1.{sd}'); a = d - n * (d @ n); b = r - n * (r @ n); a /= np.linalg.norm(a); b /= np.linalg.norm(b); an = np.arctan2(np.cross(a, b) @ n, a @ b); s.turn(f'finger{i}-1.{sd}', rmat(n, an * k))
        t = s.at('finger1-3.' + sd) - s.at('finger1-1.' + sd); to = s.at('finger2-1.' + sd) - s.at('finger1-1.' + sd); t /= np.linalg.norm(t); to /= np.linalg.norm(to); ax = np.cross(t, to); an = np.arctan2(np.linalg.norm(ax), t @ to); s.turn('finger1-1.' + sd, rmat(ax / (np.linalg.norm(ax) + 1e-9), an * .42))
    def skin(s, P): 
        Q = np.zeros((len(P), 4)); H = np.c_[P, np.ones(len(P))]
        for n, w in W.items(): i = w[:, 0].astype(int); Q[i] += (H[i] @ s.M[n].T) * w[:, 1:2]
        bad = tot < 1e-6; Q[~bad] /= tot[~bad, None]; Q[bad] = H[bad]; return Q[:, :3]
    def dirs(s, D): 
        Q = np.zeros_like(D)
        for n, w in W.items(): i = w[:, 0].astype(int); Q[i] += (D[i] @ s.M[n][:3, :3].T) * w[:, 1:2]
        return Q / np.maximum(tot, 1e-6)[:, None]
def legs(p): p.turn('upperleg01.L', rmat('z', -.075)); p.turn('upperleg01.R', rmat('z', .060)); p.turn('foot.L', rmat('z', .075)); p.turn('foot.R', rmat('z', -.060)); p.turn('upperleg01.R', rmat('x', -.05)); p.turn('lowerleg01.R', rmat('x', .09)); p.turn('foot.R', rmat('x', -.04))
def pose_stand(): # weight on one leg, hands loosely folded in front
    p = Pose(); p.turn('spine04', rmat('x', .02)); legs(p); p.turn('neck01', rmat('x', .04)); p.turn('head', rmat('z', .045)); p.turn('head', rmat('y', -.10))
    for s, k in (('L', 1), ('R', -1)): p.turn('shoulder01.' + s, rmat('z', -k * .13))
    p.arm('L', (.060, .965, .205), (.55, -.4, -.75), (-.35, .15, -.92), (-.86, -.18, .10)); p.arm('R', (-.060, .985, .232), (-.55, -.4, -.75), (.35, .10, -.92), (.86, -.22, .02)); [(p.close(s), p.curl(s, k, thumb=.0)) for s, k in (('L', .34), ('R', .40))]; return p
def pose_joy(): # one hand to her heart, the other easy at her side
    p = Pose(); legs(p); [p.turn('shoulder01.' + s, rmat('z', -k * .12)) for s, k in (('L', 1), ('R', -1))]; p.turn('spine03', rmat('x', -.03)); p.turn('neck01', rmat('x', -.03)); p.turn('head', rmat('z', -.07)); p.turn('head', rmat('x', -.05)); p.arm('R', (-.085, 1.205, .175), (-.8, -.55, -.35), (.10, .10, -1), (.80, .50, -.10)); p.close('R'); p.curl('R', .20); p.arm('L', (.275, .84, .06), (.35, .1, -.9), (-1, 0, .1), (.02, -1, .16)); p.close('L', .7); p.curl('L', .36); return p
tri = lambda q: np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def sub(P, Q, extra): # split every quad in four, smoothly in between
    n = len(P); E = {}; add = []; ex = [[] for _ in extra]; 
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in E: E[k] = n + len(add); add.append((P[a] + P[b]) / 2); [x.append((e[a] + e[b]) / 2) for x, e in zip(ex, extra)]
        return E[k]
    out = []
    for q in Q: m = [mid(q[i], q[(i + 1) % 4]) for i in range(4)]; c = n + len(add); add.append(P[q].mean(0)); [x.append(e[q].mean(0)) for x, e in zip(ex, extra)]; out += [[q[i], m[i], c, m[(i - 1) % 4]] for i in range(4)]
    return np.concatenate([P, add]), np.array(out), [np.concatenate([e, x]) for e, x in zip(extra, ex)]
def compact(Q): u, inv = np.unique(Q, return_inverse=True); return u, inv.reshape(Q.shape)
wsum = lambda keys: sum((np.bincount(W[n][:, 0].astype(int), W[n][:, 1], N0) for n in names if n in W and any(n.startswith(k) for k in keys)), np.zeros(N0)) / np.maximum(tot, 1e-6)
arm_ = wsum(['upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal']); fore = wsum(['lowerarm02', 'wrist', 'finger', 'metacarpal']); fore1 = wsum(['lowerarm01']); leg = wsum(['upperleg', 'lowerleg', 'foot', 'toe']); headw = wsum(['head', 'jaw', 'neck03', 'neck02', 'oculi', 'oris', 'levator', 'risorius', 'temporalis', 'orbicularis', 'special', 'tongue', 'eye']); hipy = head_['upperleg01.L'][1]; neckb = head_['neck01']
def edgeloops(T): # open edges as rings of point numbers
    cnt = {}
    for a, b in np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]): k = (min(a, b), max(a, b)); cnt[k] = cnt.get(k, 0) + 1
    nx = {a: b for a, b in np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]) if cnt[(min(a, b), max(a, b))] == 1}; out = []
    while nx:
        a, b = nx.popitem(); L = [a]
        while b in nx: L.append(b); b = nx.pop(b)
        if len(L) > 8: out.append(np.array(L))
    return out
def garment(p, kind, body, btree, bN):
    Q = F['helper-tights'][:, :, 0]; c = B[Q].mean(1); a = arm_[Q].mean(1); f = fore[Q].mean(1); f1 = fore1[Q].mean(1); lg = leg[Q].mean(1); front = ss(-.02, .06, c[:, 2])
    if kind == 'shirt': keep = ((a > .5) & (f < .22)) | ((a <= .5) & (c[:, 1] > hipy - .035) & (c[:, 1] < neckb[1] + NECKUP + .030 - .098 * ss(-.03, .075, c[:, 2] - neckb[2]) + .5 * np.maximum(np.abs(c[:, 0]) - .072, 0)))
    else: keep = (a < .4) & (c[:, 1] < hipy + .10) & (c[:, 1] > .105)
    Q = Q[keep]; u, q = compact(Q); P0 = p.skin(B)[u]; rest = B[u]; P0, q, (rest, aw, lw) = sub(P0, q, [rest, arm_[u][:, None], leg[u][:, None]]); aw = aw[:, 0]; lw = lw[:, 0]; T = tri(q); LP = edgeloops(T)
    for L in LP:
        for _ in range(14): P0[L] = P0[L] * .5 + (P0[np.roll(L, 1)] + P0[np.roll(L, -1)]) * .25
    m = M(P0, T); N = normals(m, 9); y = rest[:, 1]
    if kind == 'shirt': lo = ss(1.26, .92, y) * (aw < .5); off = .0065 + .017 * lo + .0045 * ss(.35, .9, aw); slack = 1.012; hold = np.where(aw > .5, .22, .012 + .5 * ss(neckb[1] - .16, neckb[1] - .06, y))
    else: off = .007 + .024 * ss(.80, .25, y) + .016 * ss(.30, .12, y); slack = 1.02; hold = .015 + .6 * ss(hipy, hipy + .07, y)
    X = P0 + N * off[:, None]
    for L in LP: # hems pulled level, a little lower at the back
        if kind == 'shirt' and rest[L, 1].mean() < hipy + .05: X[L, 1] = hipy - .045 - .018 * ss(.05, -.08, X[L, 2]); hold[L] = .05
        if kind == 'pants' and rest[L, 1].mean() < .3: X[L] = X[L].mean(0) + (X[L] - X[L].mean(0)) * 1.03; X[L, 1] = .070 - .012 * ss(.04, -.06, X[L, 2] - X[L, 2].mean()); hold[L] = .2
    def hit(Qx): d, i = btree.query(Qx, workers=4); n = bN[i]; h = ((Qx - body[i]) * n).sum(1); push = np.clip(.0050 - h, 0, .03) * (d < .05); return Qx + n * push[:, None]
    X = cloth(X, T, rest=X, grav=.00016, it=90, hit=hit, wrinkle=.0007, seed=4 if kind == 'shirt' else 5, bendk=.05, damp=.86, sub=5, slackv=slack, hold=hold[:, None]); m = M(X, T); th = np.arctan2(rest[:, 0], rest[:, 2]); m.U = np.where((aw > .5)[:, None], np.stack([rest[:, 2] * 1.6, np.abs(rest[:, 0]) - rest[:, 1]], -1), np.stack([th * .17, rest[:, 1]], -1)); m.loops = LP; return m
def person(pose, seed):
    P = pose.skin(B); Q = F['body'][:, :, 0]; T = tri(Q); bm = M(P, T); N = normals(bm, 9); u = np.unique(Q); tree = cKDTree(P[u]); parts = {}
    pants = garment(pose, 'pants', P[u], tree, N[u]); pN = normals(pants, 9); BP = np.concatenate([P[u], pants.P + pN * .002]); BN = np.concatenate([N[u], pN]); shirt = garment(pose, 'shirt', BP, cKDTree(BP), BN)
    for m, nm in ((shirt, 'shirt'), (pants, 'pants')): parts[nm] = join([m] + [tube(resample(m.P[l], min(70, len(l))), .0030 if m.P[l, 1].mean() < neckb[1] - .1 else .0046, 6, closed=True, raw=True) for l in m.loops])
    # soft slip-on shoes, built round each foot slice by slice
    fp = P[u][(B[u][:, 1] < .075)]; L = []
    for sd in (1, -1):
        q = fp[fp[:, 0] * sd > 0]; ax = q[q[:, 2] > np.quantile(q[:, 2], .85)].mean(0) - q[q[:, 2] < np.quantile(q[:, 2], .15)].mean(0); yaw = np.arctan2(ax[0], ax[2]); R_ = rmat('y', -yaw); c0 = q.mean(0) * [1, 0, 1]; w = (q - c0) @ R_.T; z0, z1 = w[:, 2].min() - .004, w[:, 2].max() + .006; S = []
        for t in np.linspace(0, 1, 26):
            z = z0 + (z1 - z0) * t; k = w[np.abs(w[:, 2] - np.clip(z, z0 + .012, z1 - .018)) < .010]; xa, xb = np.quantile(k[:, 0], .01) - .004, np.quantile(k[:, 0], .99) + .004; top = min(np.quantile(k[:, 1], .985) + .006, .060 - .012 * ss(.35, .75, t)); e = np.sqrt(np.clip(1 - np.clip((abs(t - .5) * 2 - .82) / .18, 0, 1) ** 2, 0, 1)); mx = (xa + xb) / 2; hw = (xb - xa) / 2 * max(e, .05); a = np.linspace(0, 2 * pi, 30, endpoint=False); cx, sy = np.cos(a), np.sin(a); y = np.where(sy > 0, .012 + (top - .012) * (.35 + .65 * e) * np.abs(sy) ** .8, .012 - .012 * np.abs(sy) ** .35); S.append(np.stack([mx + hw * np.sign(cx) * np.abs(cx) ** .8, y, np.full(30, z)], -1))
        S = np.array(S); 
        for _ in range(2): S[1:-1] = S[1:-1] * .5 + (S[:-2] + S[2:]) * .25
        m = loft(S, cap=True); m.P = m.P @ R_ + c0; L.append(outward(m))
    parts['shoe'] = join(L)
    # what shows of her: head and neck, hands and wrists, ankles
    c = B[Q].mean(1); show = (c[:, 1] > neckb[1] - .19) & (arm_[Q].mean(1) < .5) | (fore[Q].mean(1) > .15) | ((c[:, 1] < .14) & (c[:, 1] > .060)); hd = (c[:, 1] > neckb[1] - .19) & (arm_[Q].mean(1) < .5)
    return P, N, hd, show & ~hd, parts, shirt

def headparts(pose, P): # eyes, lashes, teeth, hair, brows, glasses
    H = pose.M['head']; tf = lambda X: X @ H[:3, :3].T + H[:3, 3]; out = {}
    eyes = []
    for s in 'lr': v = np.unique(F[f'helper-{s}-eye'][:, :, 0]); q = B[v]; c = (q.max(0) + q.min(0)) / 2; r = (q[:, 0].max() - q[:, 0].min()) / 2; eyes.append((c, r))
    out['eyes'] = eyes; la = join([M(B, tri(F[k][:, :, 0]), VT[:0] if 0 else None) for k in F if 'eyelashes' in k]); 
    return out, tf
HC = None
def hair(seed=3): # brushed on in the head's own space (before the pose), then carried by the head
    g = rng(seed); Q = F['body'][:, :, 0]; c = B[Q].mean(1); eye = B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0); top = B[np.unique(Q), 1].max(); hs = (top - eye[1]) / .118; e = eye; y = (c[:, 1] - e[1]) / hs; z = (c[:, 2]) / hs; ez = e[2] / hs
    line = np.interp(z, [-.09, -.055, -.02, .012, .040, .070, .105, .14], [-.085, -.075, -.055, -.012, .010, .040, .066, .076]) # how low hair grows, from the nape round to the forehead
    hd = (headw[Q].mean(1) > .5); scalp = hd & (y > line) & (c[:, 1] > e[1] - .10 * hs); T = tri(Q[scalp]); bm = M(B, tri(Q[hd])); N = normals(bm, 9); used = np.unique(Q[hd]); keep = used[(headw[used] > .3)]; tree = cKDTree(B[keep]); A_ = np.linalg.norm(np.cross(B[T[:, 1]] - B[T[:, 0]], B[T[:, 2]] - B[T[:, 0]]), axis=1); n = 3300; pickd = g.choice(len(T), n, p=A_ / A_.sum()); r = g.random((n, 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]; tt = T[pickd]; root = B[tt[:, 0]] + (B[tt[:, 1]] - B[tt[:, 0]]) * r[:, :1] + (B[tt[:, 2]] - B[tt[:, 0]]) * r[:, 1:]; rn = N[tt].mean(1); rn /= np.linalg.norm(rn, axis=1, keepdims=True)
    part = .026 * hs; side = np.where(root[:, 0] > part, 1., -1.); K = 9; clump = np.sin(root[:, 0] * 210 + root[:, 1] * 90) + np.sin(root[:, 2] * 170 - root[:, 1] * 60); fr = ss(.03, .10, root[:, 2]); jaw = e[1] - .118 * hs; Lk = np.zeros((n, K, 3)); Nk = np.zeros((n, K, 3)); p = root + rn * .001; d = rn * .55 + np.stack([side * .75, np.full(n, .10), -.35 * fr - .12], -1); d /= np.linalg.norm(d, axis=1, keepdims=True); lay = g.uniform(.003, .015, n) * (.8 + .35 * ss(e[1] + .02, e[1] + .10, root[:, 1])); low = (root[:, 1] - jaw); Ls = np.clip(low * 1.02 + .035 + np.abs(root[:, 0] - part) * .45 + .05, .075, .34)
    for i in range(K):
        Lk[:, i] = p; dd, j = tree.query(p, workers=4); q = B[keep][j]; nn = N[keep][j]; h = ((p - q) * nn).sum(1); Nk[:, i] = nn; st = Ls / (K - 1); t = i / (K - 1); grav = np.stack([side * (.10 - .10 * t), np.full(n, -1.), np.where(root[:, 2] > .02, -.42 * (1 - t), -.10)], -1); 
        curl = np.stack([-side * .55 * ss(.72, 1, t), np.zeros(n), .25 * ss(.7, 1, t) * np.sign(p[:, 2])], -1); w = .16 * np.sin(t * 9 + clump * 1.3)[:, None] * np.cross(nn, d); d = d * .62 + grav * (.20 + .30 * t) + curl * .4 + w + g.normal(size=(n, 3)) * .015; d = d - nn * np.minimum((d * nn).sum(1), 0)[:, None] * (dd < .035)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * st[:, None]; dd, j = tree.query(p, workers=4); q = B[keep][j]; nn = N[keep][j]; h = ((p - q) * nn).sum(1); want = lay * (.45 + .55 * ss(0, .3, t)); near = dd < .06; p = p + nn * (np.clip(want - h, -.004, .02) * near)[:, None]
    nb = cKDTree(np.c_[root, side * .5]).query(np.c_[root, side * .5], k=14, workers=4)[1]; off = Lk - root[:, None]; sm = off[nb].mean(1); mix = .60 * ss(0, .5, np.linspace(0, 1, K))[None, :, None]; Lk = root[:, None] + off * (1 - mix) + sm * mix # locks that fall together
    cut = e[1] - .112 * hs + .020 * ss(.02, -.06, Lk[:, -1, 2]) + g.normal(size=n) * .0050
    for i in range(n): # brushed to one length, no stray wisps
        X = Lk[i]; b = np.where(X[:, 1] < cut[i])[0]; u = np.linspace(0, 1, K); m = 1.
        if len(b) and b[0] > 0: j = b[0]; m = (j - 1 + (X[j - 1, 1] - cut[i]) / max(X[j - 1, 1] - X[j, 1], 1e-6)) / (K - 1)
        Lk[i] = np.stack([np.interp(u * m, u, X[:, a]) for a in range(3)], -1); Nk[i] = np.stack([np.interp(u * m, u, Nk[i][:, a]) for a in range(3)], -1); lim = .092 * hs * np.sqrt(np.clip(1 - np.clip((Lk[i][:, 1] - e[1] - .012 * hs) / (.128 * hs), 0, .97) ** 2, .05, 1)) * (1 - .30 * np.clip((e[1] - .012 * hs - Lk[i][:, 1]) / (.105 * hs), 0, 1) ** 1.5) + .006 * np.sin(clump[i] * 2); ex = np.abs(Lk[i][:, 0]) - lim; Lk[i][:, 0] -= np.sign(Lk[i][:, 0]) * np.maximum(ex, 0) * .85
    PP = []; NN = []; TT = []; FF = []; SH = []; UU = []
    for i in range(n):
        X = Lk[i]; T_ = np.gradient(X, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9; nn = Nk[i]; b = np.cross(T_, nn); b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9; nn = np.cross(b, T_); t = np.linspace(0, 1, K); wd = (g.uniform(.0017, .0031) * (1 - .72 * t ** 3) * (.55 + .45 * ss(0, .12, t)))[:, None]; o = len(PP) * 2 * K; PP.append(np.stack([X - b * wd, X + b * wd], 1).reshape(-1, 3)); NN.append(np.stack([nn - b * .55, nn + b * .55], 1).reshape(-1, 3)); TT.append(np.stack([T_, T_], 1).reshape(-1, 3)); FF.append(quads(K, 2) + o); s0 = g.normal() * .10 + .05 * clump[i]; SH.append(np.repeat(np.clip(.5 + s0, 0, 1), 2 * K)); UU.append(np.stack([np.tile([0., 1.], K) + i * 1.7, np.repeat(t, 2)], -1))
    return [np.concatenate(q) for q in (PP, NN, TT, FF, SH, UU)] + [scalp]
def cyl(P, c): # face-first picture coordinates for the head
    th = np.arctan2(P[:, 0] - c[0], P[:, 2] - c[2]); s = np.sign(th) * (np.abs(th) / pi) ** .78; return np.stack([.5 + .5 * s, (P[:, 1] - c[1] + .17) / .33], -1)
def paint(size=1024): # her skin, worked out point by point from where it lies on the face
    Q = F['body']; q = Q[:, :, 0]; hd = (B[q].mean(1)[:, 1] > neckb[1] - .20) & (arm_[q].mean(1) < .5); q = q[hd]; ov = Q[:, :, 1][hd]; c = A(0, 1.0, 0) * neckb + [0, .07, .045]; T = np.concatenate([np.arange(len(q) * 4).reshape(-1, 4)[:, [0, 1, 2]], np.arange(len(q) * 4).reshape(-1, 4)[:, [0, 2, 3]]]); P = B[q].reshape(-1, 3); UV = cyl(P, c).reshape(-1, 4, 2); wrap = np.ptp(UV[..., 0], axis=1) > .5; UV[wrap] = np.where(UV[wrap][..., :1] < .5, UV[wrap] + [1, 0], UV[wrap]); UV = UV.reshape(-1, 2); OV = VT[ov].reshape(-1, 2); X = np.full((size, size, 3), np.nan); O = np.zeros((size, size, 2)); W_ = np.zeros((size, size)); depth = np.full((size, size), -9.)
    for t in T:
        a = UV[t] * size; x0, y0 = np.floor(a.min(0)).astype(int) - 1; x1, y1 = np.ceil(a.max(0)).astype(int) + 1
        if x1 - x0 > 300 or y1 - y0 > 300: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(max(0, y0), min(size - 1, y1) + 1)); d = np.linalg.det(np.array([a[1] - a[0], a[2] - a[0]]))
        if abs(d) < 1e-9: continue
        px, py = xs + .5 - a[0][0], ys + .5 - a[0][1]; u = (px * (a[2] - a[0])[1] - py * (a[2] - a[0])[0]) / d; v = (py * (a[1] - a[0])[0] - px * (a[1] - a[0])[1]) / d; m = (u > -.06) & (v > -.06) & (u + v < 1.06)
        if not m.any(): continue
        w = np.stack([1 - u - v, u, v], -1)[m]; pp = w @ P[t]; rad = np.hypot(pp[:, 0], pp[:, 2] - c[2]); ix, iy = xs[m] % size, ys[m]; ok = rad > depth[iy, ix] - .0005; ix, iy = ix[ok], iy[ok]; X[iy, ix] = pp[ok]; O[iy, ix] = (w @ OV[t])[ok]; depth[iy, ix] = np.maximum(depth[iy, ix], rad[ok])
    bad = np.isnan(X[..., 0]); idx = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); X = X[idx[0], idx[1]]; O = O[idx[0], idx[1]]; mask = lambda n: nd.map_coordinates(np.asarray(Image.open(MP + f'mpfb_{n}.jpg').convert('L')) / 255., [(1 - O[..., 1]) * 2047, O[..., 0] * 2047], order=1)
    e = B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0); mo = B[np.unique(F['helper-upper-teeth'][:, :, 0])].mean(0); x, y, z = X[..., 0], X[..., 1], X[..., 2]; ax = np.abs(x); G = lambda px, py, sx, sy=None: np.exp(-((ax - px) / sx) ** 2 - ((y - py) / (sy or sx)) ** 2); fr = ss(.03, .09, z); n1 = fbm(size, size, 9, 501); n2 = fbm(size, size, 34, 502); n3 = noise(size, size, 1, size * .16, None, 1, 503); col = np.ones((size, size, 3)) * hx('#e2bba0'); mixc = lambda C, h, k: C * (1 - np.clip(k, 0, 1)[..., None]) + hx(h) * np.clip(k, 0, 1)[..., None]
    col = mixc(col, '#c98a72', .30 * ss(-.3, 1.4, n1)); col = mixc(col, '#e6c2a4', .28 * ss(.2, 1.5, -n1)); col = mixc(col, '#d0806c', fr * (.36 * G(.045, e[1] - .040, .024, .022) + .34 * G(0, e[1] - .043, .012, .012) + .16 * G(0, mo[1] - .042, .02, .012))); col = mixc(col, '#b87f6c', .30 * fr * G(e[0], e[1] - .012, .020, .010)); col = mixc(col, '#caa083', .30 * fr * G(0, e[1] + .06, .06, .02)); col = mixc(col, '#b9785f', mask('ears') * .28); sp = ss(1.35, 1.9, fbm(size, size, 60, 505)) * ss(-.8, .8, n1); col = mixc(col, '#a9755a', sp * .30 * fr); col = mixc(col, '#c08a74', .22 * ss(.8, 1.8, n2)); col = col * (1 + n3[..., None] * .012)
    lips = mask('lips'); col = mixc(col, '#c07c70', ss(.25, .75, lips) * .62); col = col * (1 - (.10 * np.clip(noise(size, size, 1, 150, 12, 1, 506), 0, 2) * ss(.4, .8, lips))[..., None])
    seam = np.exp(-((y - (mo[1] - .0075)) / .0011) ** 2) * (ax < .024) * fr * 0; col = mixc(col, '#6e342e', seam); lid = mask('eyelids'); col = mixc(col, '#b98a78', lid * .45)
    # lines that come with years: beside the eyes, across the brow, from nose to mouth
    def line(pts, w, k): 
        p = smooth(np.array(pts), 8); d = np.min([np.hypot((ax - a) * 1.0, y - b) for a, b in p], 0); return np.exp(-(d / w) ** 2) * k * fr
    wr = sum(line([(e[0] + .019, e[1] + a), (e[0] + .026, e[1] + a * 1.8), (e[0] + .033, e[1] + a * 2.8)], .0008, .5) for a in (-.004, .0005, .0045)); wr = wr + line([(.013, e[1] - .047), (.022, e[1] - .056), (.029, e[1] - .069)], .0012, .6) + sum(line([(0, e[1] + h), (.02, e[1] + h + .0015), (.042, e[1] + h - .001)], .0008, .28) for h in (.043, .052, .062)) + line([(e[0] - .012, e[1] - .013), (e[0], e[1] - .0165), (e[0] + .013, e[1] - .013)], .0010, .45); col = mixc(col, '#a3705a', np.clip(wr, 0, 1) * .55)
    # brows, hair by hair
    g = rng(9); br = np.zeros((size, size)); 
    for i in range(150):
        t = g.random(); bx = e[0] - .017 + .044 * t; by = e[1] + .0165 + .0072 * np.sin(np.clip(t * 1.25, 0, 1.6)) - .0065 * ss(.6, 1, t) * 1.2; off = g.normal() * .0019 * (1.25 - .7 * t); an = 1.15 - 1.15 * t ** .6 + g.normal() * .16; L = g.uniform(.0050, .0078); dx, dy = ax - (bx - np.sin(an) * off), y - (by + off); u = dx * np.cos(an) + dy * np.sin(an); v = -dx * np.sin(an) + dy * np.cos(an) + u * u * 14; br = np.maximum(br, np.exp(-(v / .00034) ** 2) * ss(0, .0006, u) * ss(L, L * .45, u) * g.uniform(.5, 1)) if False else np.maximum(br, (np.abs(v) < .0011) * np.exp(-(v / .00036) ** 2) * (u > 0) * np.clip((L - u) / L * 1.6, 0, 1) * g.uniform(.45, .95))
    col = mixc(col, '#6b5a4e', br * fr * .85); lash = lambda s_: 0
    gy = np.where(y < neckb[1] + .01, 1, 0); col = mixc(col, '#cf9f84', .25 * gy)
    H = n3 * .5 + n2 * .35 - np.clip(wr, 0, 1) * 5 + lips * noise(size, size, 1.3, 150, 12, 1, 506) + br * .8; nx, ny = nrm(H, .55); ro = np.clip(.52 + n2 * .03 - .13 * lips - .09 * G(0, e[1] - .03, .014, .03) * fr - .06 * G(0, e[1] + .05, .05, .02) * fr, .25, .8)
    im = lambda a: Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)); im(col).save(OUT + '/marian_skin.jpg', quality=91, subsampling=0); im(np.stack([ro, nx * .5 + .5, -ny * .5 + .5], -1)).save(OUT + '/marian_skin_n.jpg', quality=90, subsampling=0); return c
from scipy import ndimage as nd
def pack(): # everything into one file
    buf = bytearray(); idx = {'parts': {}, 'info': {}}
    def put(a): 
        while len(buf) % 4: buf.append(0)
        o = len(buf); buf.extend(a.tobytes()); return o
    def mesh(name, P, N, U, F_, ao, extra={}, morph=None):
        P = np.asarray(P, float); lo, hi = P.min(0), P.max(0); ul, uh = U.min(0), U.max(0); q = {'n': len(P), 'lo': lo.round(6).tolist(), 'd': (hi - lo).round(6).tolist(), 'ul': ul.round(5).tolist(), 'ud': np.maximum(uh - ul, 1e-6).round(5).tolist()}; q['p'] = put(np.round((P - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype(np.uint16)); q['u'] = put(np.round((U - ul) / np.maximum(uh - ul, 1e-9) * 65535).astype(np.uint16)); N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); q['a'] = put(np.concatenate([np.round(N * 127), np.round(np.clip(ao, 0, 1)[:, None] * 254 - 127)], 1).astype(np.int8)); q['m'] = int(F_.size); q['w'] = 2 if len(P) < 65536 else 4; q['i'] = put(F_.astype(np.uint16 if q['w'] == 2 else np.uint32)); q['x'] = {}
        for k, v in extra.items(): q['x'][k] = put(np.concatenate([np.round(np.clip(v, -1, 1) * 127), np.zeros((len(v), 4 - v.shape[1]))], 1).astype(np.int8))
        if morph: 
            q['morph'] = {}
            for k, v in morph.items(): s = float(np.abs(v).max()) or 1e-6; q['morph'][k] = [put(np.concatenate([np.round(v / s * 127), np.zeros((len(v), 1))], 1).astype(np.int8)), s]
        idx['parts'][name] = q
    c = paint(); HP, HN, HT, HF, HS, HU, scalp = hair(); Q = F['body']; q3 = Q[:, :, 0]
    for nm, pose in (('stand', pose_stand()), ('joy', pose_joy())):
        P, N, hd, sh, parts, shirt = person(pose, 1); H = pose.M['head']; R_ = H[:3, :3]; tf = lambda X: X @ R_.T + H[:3, 3]
        ms = {k: m for k, m in parts.items()}; T = q3[hd]; ids, inv = np.unique(T, return_inverse=True); inv = inv.reshape(T.shape); hp, hq, (hu0, hw_, *mo) = P[ids], inv, (B[ids], headw[ids][:, None]) + tuple(pose.dirs(MORPH[k])[ids] for k in MORPH); hp2, hq2, ex = hp, hq, [hu0, hw_] + mo
        hm = M(hp2, tri(hq2)); base = ex[0]; uv = cyl(base, c); hn = normals(hm, 9); # cut the seam at the back
        Ft = hm.F; w_ = np.ptp(uv[Ft][..., 0], axis=1) > .5; ext = []; uv2 = [uv]; base_n = len(hp2); mp = {}
        Ft = Ft.copy()
        for t in np.where(w_)[0]:
            for k in range(3):
                v = Ft[t, k]
                if uv[v, 0] < .5: 
                    if v not in mp: mp[v] = base_n + len(ext); ext.append(v)
                    Ft[t, k] = mp[v]
        ext = np.array(ext, int); al = np.r_[np.arange(base_n), ext]; uv = np.concatenate([uv, uv[ext] + [1, 0]]); hm = M(hp2[al], Ft, uv); hn = hn[al]; mo2 = {k: ex[2 + i][al] for i, k in enumerate(MORPH)}; hw = ex[1][al]
        # normals change as the face moves
        mn = {}
        for k in ('smile', 'open'): m2 = M(hp2 + ex[2 + list(MORPH).index(k)], tri(hq2)); mn[k] = (normals(m2, 9) - normals(M(hp2, tri(hq2)), 9))[al]
        T2 = q3[sh]; i2, v2 = np.unique(T2, return_inverse=True); hand = M(P[i2], tri(v2.reshape(T2.shape)), np.stack([P[i2][:, 0], P[i2][:, 1]], -1)); all_ = [hm, hand] + list(ms.values())
        for m in all_: m.N = normals(m, 9)
        hm.N = hn; hair_m = M(tf(HP), HF, HU); hair_m.N = HN @ R_.T; ao = shade(all_ + [hair_m], rays=64, far=.22, floor=False)
        sc = np.zeros(len(hp2)); hc = (base[:, 1] > 0); 
        # hair color on the scalp, so no skin shines through
        y = base; e = B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0); topy = B[np.unique(q3), 1].max(); hs = (topy - e[1]) / .118; line = np.interp(y[:, 2] / hs, [-.09, -.055, -.02, .012, .040, .070, .105, .14], [-.085, -.075, -.055, -.012, .010, .040, .066, .076]); sc = ss(-.002, .006, (y[:, 1] - e[1]) / hs - line)[al] * (hw[:, 0] > .3)
        mesh(nm + '/head', hm.P, hm.N, uv, hm.F, np.maximum(ao[0], .25), {'w': np.stack([hw[:, 0], sc], -1), 'ns': mn['smile'], 'no': mn['open']}, mo2); mesh(nm + '/hand', hand.P, hand.N, hand.U, hand.F, ao[1])
        for (k, m), a in zip(ms.items(), ao[2:]): mesh(nm + '/' + k, m.P, m.N, m.U, m.F, a)
        mesh(nm + '/hair', hair_m.P, hair_m.N, HU, hair_m.F, np.maximum(ao[-1], .2), {'t': np.c_[HT @ R_.T, HS * 2 - 1]})
        # teeth and tongue ride with the jaw
        tk = ['helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue']; L = []; mm = []; co = []
        for j, k in enumerate(tk): i3, v3 = np.unique(F[k][:, :, 0], return_inverse=True); L.append(M(P[i3], tri(v3.reshape(F[k][:, :, 0].shape)))); mm.append(pose.dirs(MORPH['open'])[i3]); co.append(np.full(len(i3), j * .5))
        tm = join(L); mesh(nm + '/teeth', tm.P, normals(tm, 1.2), np.c_[np.concatenate(co), tm.P[:, 1]], tm.F, np.full(len(tm.P), .8), {}, {'open': np.concatenate(mm)})
        ls = [k for k in F if 'eyelashes' in k]; L = []; bl = []
        for k in ls: i3, v3 = np.unique(F[k][:, :, 0], return_inverse=True); vt = {}; [vt.__setitem__(a, b) for a, b in F[k].reshape(-1, 2)]; uvv = np.array([VT[vt[i]] for i in i3]); uvv = (uvv - uvv.min(0)) / np.ptp(uvv, axis=0); low = P[i3][:, 1].mean() < P[np.unique(F['helper-l-eye'][:, :, 0])][:, 1].mean(); uvv[:, 0] = uvv[:, 0] * .9 + (2 if low else 0); L.append(M(P[i3], tri(v3.reshape(F[k][:, :, 0].shape)), uvv)); bl.append(pose.dirs(MORPH['blink'])[i3])
        lm = join(L); mesh(nm + '/lash', lm.P, normals(lm, 9), lm.U, lm.F, np.ones(len(lm.P)), {}, {'blink': np.concatenate(bl)})
        ey = []
        for s in 'lr': v = np.unique(F[f'helper-{s}-eye'][:, :, 0]); b = B[v]; cc = (b.max(0) + b.min(0)) / 2; ey.append(np.r_[tf(cc[None])[0], (np.ptp(b[:, 0])) / 2].round(5).tolist())
        neck = pose.at('neck02'); idx['info'][nm] = {'eyes': ey, 'neck': neck.round(4).tolist(), 'fwd': (R_ @ A(0, 0, 1)).round(4).tolist(), 'up': (R_ @ A(0, 1, 0)).round(4).tolist()}
        # round wire glasses
        E = [A(*q[:3]) for q in ey]; f_ = R_ @ A(0, 0, 1); u_ = R_ @ A(0, 1, 0); r_ = R_ @ A(1, 0, 0); L = []; lens = []
        for q, sd in ((E[0], 1), (E[1], -1)):
            cen = q + f_ * .0295 - u_ * .003 + r_ * sd * .0015; ring = np.array([cen + r_ * np.cos(a) * .0225 + u_ * np.sin(a) * .0205 - f_ * (.0045 * (sd * np.cos(a)) ** 2 if sd * np.cos(a) > 0 else 0) for a in np.linspace(0, 2 * pi, 44, endpoint=False)]); L.append(tube(ring, .00085, 6, closed=True, raw=True)); hinge = cen + r_ * sd * .0235 + u_ * .006 - f_ * .003; ear = P[np.unique(q3)]; L.append(tube([hinge, hinge + r_ * sd * .006 - f_ * .008, q + r_ * sd * .044 - f_ * .045 + u_ * .006, q + r_ * sd * .0455 - f_ * .085 + u_ * .003, q + r_ * sd * .0435 - f_ * .102 - u_ * .014], .0009, 6)); lens.append(M(np.r_[ring, [cen]], [[i, (i + 1) % 44, 44] for i in range(44)]))
        a, b = E[0] + f_ * .0295 - r_ * .021 + u_ * .001, E[1] + f_ * .0295 + r_ * .021 + u_ * .001; L.append(tube([a, (a * .5 + b * .5) + u_ * .0035 + f_ * .001, b], .0009, 6)); gm = join(L); mesh(nm + '/specs', gm.P, normals(gm, 1), gm.P[:, :2], gm.F, np.ones(len(gm.P))); le = join(lens); mesh(nm + '/lens', le.P, normals(le, 9), le.P[:, :2], le.F, np.ones(len(le.P)))
    json.dump({**idx, 'data': base64.b64encode(bytes(buf)).decode()}, open(OUT + '/marian.json', 'w'), separators=(',', ':')); print({k: v['m'] // 3 for k, v in idx['parts'].items()}, os.path.getsize(OUT + '/marian.json') // 1024, 'KB')
if __name__ == '__main__': pack()
