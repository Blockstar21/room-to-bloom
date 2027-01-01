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
MIX = {'macrodetails/caucasian-female-old': .72, 'macrodetails/caucasian-female-young': .28, 'macrodetails/universal-female-old-averagemuscle-averageweight': .72, 'macrodetails/universal-female-young-averagemuscle-averageweight': .28, 'macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions': .35, 'macrodetails/proportions/female-old-averagemuscle-averageweight-idealproportions': .30, 'expression/units/caucasian/mouth-corner-puller': .20, 'expression/units/caucasian/eye-left-opened-up': .30, 'expression/units/caucasian/eye-right-opened-up': .30, 'expression/units/caucasian/eyebrows-left-up': .22, 'expression/units/caucasian/eyebrows-right-up': .22, 'expression/units/caucasian/eyebrows-left-extern-up': .10, 'expression/units/caucasian/eyebrows-right-extern-up': .10}
if os.environ.get('YOUNGER'): MIX = {k: (w if 'expression' in k else .74 if 'female-young' in k and 'ideal' not in k else .26 if 'female-old' in k and 'ideal' not in k else w) for k, w in MIX.items()}  # the player's own hands
B = V.copy()
for k, w in MIX.items():
    if os.path.exists(MH + 'targets/' + k + '.target'): B += target(k) * w
    else: print('no', k)
face = lambda n: target('expression/units/caucasian/' + n)
MORPH = {'blink': face('eye-left-closure') + face('eye-right-closure'), 'smile': face('mouth-corner-puller') * .92 + face('mouth-upward-retraction') * .16 + face('mouth-part-later') * .10 + (face('eye-left-slit') + face('eye-right-slit')) * .20 + face('nose-left-elevation') * .22 + face('nose-right-elevation') * .22, 'open': face('mouth-open') * .55, 'brow': (face('eyebrows-left-up') + face('eyebrows-right-up')) * .8 + (face('eyebrows-left-inner-up') + face('eyebrows-right-inner-up')) * .5, 'think': (face('eyebrows-left-inner-up') + face('eyebrows-right-inner-up')) * .5 + face('mouth-compression') * .6}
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
def pose_stand(g=0): # weight on one leg, hands loosely folded in front
    p = Pose(); p.turn('spine04', rmat('x', .02)); legs(p); p.turn('neck01', rmat('x', .04)); p.turn('head', rmat('z', .045)); p.turn('head', rmat('y', -.10))
    for s, k in (('L', 1), ('R', -1)): p.turn('shoulder01.' + s, rmat('z', -k * .13))
    p.arm('L', (.060 + .050 * g, .965 + .050 * g, .205 + .030 * g), (.55, -.4, -.75), (-.35, .15, -.92), (-.86, -.18, .10)); p.arm('R', (-.060 - .056 * g, .985 + .060 * g, .232 + .022 * g), (-.55, -.4, -.75), (.35, .10, -.92), (.86, -.22, .02)); [(p.close(s), p.curl(s, k, thumb=.06)) for s, k in (('L', .46), ('R', .54))]; return p
def pose_joy(g=0): # one hand to her heart, the other easy at her side
    p = Pose(); legs(p); [p.turn('shoulder01.' + s, rmat('z', -k * .12)) for s, k in (('L', 1), ('R', -1))]; p.turn('spine03', rmat('x', -.03)); p.turn('neck01', rmat('x', -.03)); p.turn('head', rmat('z', -.07)); p.turn('head', rmat('x', -.05)); p.arm('R', (-.085 + .004 * g, 1.205 - .022 * g, .175 + .014 * g), (-.8, -.55, -.35), (.10, .10, -1), (.80, .50, -.10)); p.close('R'); p.curl('R', .20); p.arm('L', (.275 + .004 * g, .84 + .030 * g, .06 + .070 * g), (.35, .1, -.9), (-1, 0, .1), (.02, -1, .16)); p.close('L', .7); p.curl('L', .36); return p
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
    if kind == 'shirt': lo = ss(1.26, .92, y) * (aw < .5); off = .0055 + .016 * lo + .0040 * ss(.45, .9, aw); slack = 1.012; hold = np.where(aw > .5, .22, .012 + .5 * ss(neckb[1] - .16, neckb[1] - .06, y))
    else: off = .007 + .017 * ss(.80, .30, y) + .009 * ss(.30, .12, y); slack = 1.02; hold = .015 + .6 * ss(hipy, hipy + .07, y)
    X = P0 + N * off[:, None]
    for L in LP: # hems pulled level, a little lower at the back
        if kind == 'shirt' and rest[L, 1].mean() < hipy + .05: X[L, 1] = hipy - .045 - .018 * ss(.05, -.08, X[L, 2]); hold[L] = .05
        if kind == 'pants' and rest[L, 1].mean() < .3: X[L] = X[L].mean(0) + (X[L] - X[L].mean(0)) * 1.03; X[L, 1] = .070 - .012 * ss(.04, -.06, X[L, 2] - X[L, 2].mean()); hold[L] = .2
    def hit(Qx): d, i = btree.query(Qx, workers=4); n = bN[i]; h = ((Qx - body[i]) * n).sum(1); push = np.clip(.0050 - h, 0, .03) * (d < .05); return Qx + n * push[:, None]
    X = cloth(X, T, rest=X, grav=.00016, it=90, hit=hit, wrinkle=.0007, seed=4 if kind == 'shirt' else 5, bendk=.05, damp=.86, sub=5, slackv=slack, hold=hold[:, None]); 
    import scipy.sparse as sp_
    E_ = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); nv = len(X); A_ = sp_.coo_matrix((np.ones(len(E_) * 2), (np.r_[E_[:, 0], E_[:, 1]], np.r_[E_[:, 1], E_[:, 0]])), (nv, nv)).tocsr(); A_ = sp_.diags(1 / np.maximum(np.asarray(A_.sum(1)).ravel(), 1)) @ A_; isl = np.zeros(nv, bool); [isl.__setitem__(l, True) for l in LP]
    for it in range(8 if kind == 'pants' else 5):  # the weave of the net goes, the drape stays
        for k_ in (.55, -.57): D_ = A_ @ X - X; D_[isl] = 0; X = X + D_ * k_
    nn = normals(M(X, T), 9); yy = rest[:, 1]; an = np.arctan2(rest[:, 0] - np.sign(rest[:, 0]) * .09 * (kind == 'pants'), rest[:, 2])
    if kind == 'pants': kn = head_['lowerleg01.L'][1]; fold = .0032 * np.sin(yy * 150 + np.sin(an * 2 + np.sign(rest[:, 0])) * 2.2) * np.exp(-((yy - kn + .01) / .05) ** 2) * ss(.6, -.6, np.cos(an)) + .0036 * np.sin(yy * 175 + np.sin(an + .6 * np.sign(rest[:, 0])) * 2.6) * np.exp(-((yy - .135) / .045) ** 2) + .0022 * np.sin(an * 3 + yy * 9) * ss(.7, .3, yy)
    else: el = np.linalg.norm(rest - np.where(rest[:, :1] > 0, 1, -1) * 0 - np.where(rest[:, :1] > 0, head_['lowerarm01.L'], head_['lowerarm01.R']), axis=1); fold = .0030 * np.sin(np.linalg.norm(rest - np.where(rest[:, :1] > 0, head_['upperarm01.L'], head_['upperarm01.R']), axis=1) * 190 + np.sin(rest[:, 1] * 60) * 1.4) * np.exp(-(el / .055) ** 2) * (aw > .5) + .0030 * np.sin(an * 7 + np.sin(yy * 14) * 1.5) * ss(1.12, .96, yy) * (aw < .5) + .0022 * np.sin((np.abs(rest[:, 0]) * .8 + yy) * 95) * np.exp(-((np.abs(rest[:, 0]) - .15) / .035) ** 2 - ((yy - 1.27) / .06) ** 2)
    if kind == 'pants':
        fold = fold + .0030 * np.exp(-(an / .13) ** 2) * ss(.10, .2, yy) * ss(hipy, hipy - .15, yy)
        for sd in (1, -1):
            k_ = (rest[:, 0] * sd > 0) & (yy < kn + .10); cy = np.linspace(yy.min() - .001, kn + .101, 14); bi = np.clip(np.digitize(yy, cy), 1, 13) * k_; ax_ = np.array([X[bi == b][:, [0, 2]].mean(0) if (bi == b).any() else [np.nan, np.nan] for b in range(1, 14)]); md = (cy[1:] + cy[:-1]) / 2; okb = ~np.isnan(ax_[:, 0]); c_ = np.stack([np.interp(yy[k_], md[okb], nd.gaussian_filter1d(ax_[okb][:, a], 1.5)) for a in range(2)], -1); v_ = X[k_][:, [0, 2]] - c_; r_ = np.linalg.norm(v_, axis=1); rk = np.median(r_[np.abs(yy[k_] - kn - .03) < .04]); th_ = np.arctan2(v_[:, 0], v_[:, 1]); tgt = rk * (1.02 - .06 * ss(kn, .1, yy[k_])) * (1 + .05 * np.cos(2 * th_)); w_ = ss(kn + .10, kn - .10, yy[k_]); X[np.where(k_)[0][:, None], [0, 2]] = c_ + v_ / r_[:, None] * (r_ * (1 - w_) + (.25 * r_ + .75 * tgt) * w_)[:, None]
    fold[isl] = 0; X = X + nn * fold[:, None]
    if kind == 'pants':
        for L in LP:
            if rest[L, 1].mean() < .3:
                for _ in range(6): X[L] = X[L] * .5 + (X[np.roll(L, 1)] + X[np.roll(L, -1)]) * .25
    if kind == 'shirt':
        for L in LP:
            if rest[L, 1].mean() > neckb[1] - .1:
                dl, _ = cKDTree(rest[L]).query(rest); wl = ss(.065, .004, dl) * (aw < .6); _, ib = btree.query(X, workers=4); X = X * (1 - wl[:, None]) + (X - bN[ib] * (((X - body[ib]) * bN[ib]).sum(1) - .0052)[:, None]) * wl[:, None]
                for _ in range(4): X[L] = X[L] * .5 + (X[np.roll(L, 1)] + X[np.roll(L, -1)]) * .25
                _, ib = btree.query(X[L], workers=4); X[L] = X[L] - bN[ib] * (((X[L] - body[ib]) * bN[ib]).sum(1) - .0045)[:, None]
    X = hit(X); m = M(X, T); th = an if kind == 'pants' else np.arctan2(rest[:, 0], rest[:, 2]); rad_ = np.full(nv, .075) if kind == 'pants' else np.clip(np.hypot(rest[:, 0], rest[:, 2]), .05, .17); m.U = np.where((aw > .5)[:, None], np.stack([rest[:, 2] * 1.6, np.abs(rest[:, 0]) - rest[:, 1]], -1), np.stack([th * rad_, rest[:, 1]], -1)); m.loops = LP; m.aw = aw; m.sd = np.sign(rest[:, 0]); w_ = (np.ptp(th[T], axis=1) > pi) & (aw[T].max(1) <= .5); add = np.unique(T[w_][m.U[T[w_], 0] < 0]); mp = np.zeros(nv, int); mp[add] = nv + np.arange(len(add)); T = T.copy(); Tw = T[w_]; T[w_] = np.where(m.U[Tw, 0] < 0, mp[Tw], Tw); m.P = np.concatenate([m.P, m.P[add]]); m.U = np.concatenate([m.U, m.U[add] + np.stack([2 * pi * rad_[add], 0 * add], -1)]); m.F = T; m.aw = np.r_[aw, aw[add]]; m.sd = np.r_[m.sd, m.sd[add]]; return m
def keepaw(m, L): j = join([m] + L); j.aw = m.aw; j.sd = m.sd; return j
def person(pose, seed):
    P = pose.skin(B); Q = F['body'][:, :, 0]; T = tri(Q); bm = M(P, T); N = normals(bm, 9); u = np.unique(Q); tree = cKDTree(P[u]); parts = {}
    pants = garment(pose, 'pants', P[u], tree, N[u]); pN = normals(pants, 9); BP = np.concatenate([P[u], pants.P + pN * .002]); BN = np.concatenate([N[u], pN]); shirt = garment(pose, 'shirt', BP, cKDTree(BP), BN)
    for m, nm in ((shirt, 'shirt'), (pants, 'pants')): parts[nm] = keepaw(m, [tube(resample(m.P[l], min(70, len(l))), .0030 if m.P[l, 1].mean() < neckb[1] - .1 else .0040, 8, closed=True, raw=True) for l in m.loops])
    # soft slip-on shoes, built round each foot slice by slice
    fp = P[u][(B[u][:, 1] < .075)]; L = []
    for sd in (1, -1):
        q = fp[fp[:, 0] * sd > 0]; ax = q[q[:, 2] > np.quantile(q[:, 2], .85)].mean(0) - q[q[:, 2] < np.quantile(q[:, 2], .15)].mean(0); yaw = np.arctan2(ax[0], ax[2]); R_ = rmat('y', -yaw); c0 = q.mean(0) * [1, 0, 1]; w = (q - c0) @ R_.T; z0, z1 = w[:, 2].min() - .004, w[:, 2].max() + .006; S = []
        for t in (1 - np.cos(np.linspace(0, pi, 46))) / 2:
            z = z0 + (z1 - z0) * t; k = w[np.abs(w[:, 2] - np.clip(z, z0 + .012, z1 - .018)) < .010]; xa, xb = np.quantile(k[:, 0], .01) - .004, np.quantile(k[:, 0], .99) + .004; top = min(np.quantile(k[:, 1], .985) + .006, .060 - .012 * ss(.35, .75, t)); e = np.sqrt(np.clip(1 - np.clip((abs(t - .5) * 2 - .82) / .18, 0, 1) ** 2, 0, 1)); mx = (xa + xb) / 2; hw = (xb - xa) / 2 * max(e, .05); a = np.linspace(0, 2 * pi, 44, endpoint=False); cx, sy = np.cos(a), np.sin(a); y = np.where(sy > 0, .012 + (top - .012) * (.35 + .65 * e) * np.abs(sy) ** .8, .012 - .012 * np.abs(sy) ** .35); S.append(np.stack([mx + hw * np.sign(cx) * np.abs(cx) ** .8, y, np.full(44, z)], -1))
        S = np.array(S); 
        for _ in range(7): S[1:-1] = S[1:-1] * .5 + (S[:-2] + S[2:]) * .25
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
HLZ = [-.09, -.055, -.02, .012, .040, .070, .105, .14]; HLY = [-.085, -.075, -.055, -.012, .010, .040, .066, .076]  # how low hair grows, from the nape round to the forehead
def hair(seed=3, n=4200, K=9, wide=1.12):  # brushed on in the head's own space (before the pose), then carried by the head
    g = rng(seed); Q = F['body'][:, :, 0]; c = B[Q].mean(1); e = B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0); top = B[np.unique(Q), 1].max(); hs = (top - e[1]) / .118; y = (c[:, 1] - e[1]) / hs; z = c[:, 2] / hs; line = np.interp(z, HLZ, HLY)
    hd = headw[Q].mean(1) > .5; scalp = hd & (y > line - .002) & (c[:, 1] > e[1] - .10 * hs); T = tri(Q[scalp]); bm = M(B, tri(Q[hd])); N = normals(bm, 9); used = np.unique(Q[hd]); keep = used[headw[used] > .3]; tree = cKDTree(B[keep]); KP, KN = B[keep], N[keep]; A_ = np.linalg.norm(np.cross(B[T[:, 1]] - B[T[:, 0]], B[T[:, 2]] - B[T[:, 0]]), axis=1); r = g.random((n, 2)); fl = r.sum(1) > 1; r[fl] = 1 - r[fl]
    px = .024 * hs; tc = B[T].mean(1); dp = np.abs(tc[:, 0] - px) / hs; wgt = A_ * (1 + 4. * np.exp(-(dp / .018) ** 2) * (tc[:, 1] > e[1] + .05 * hs) + 1.4 * (tc[:, 2] > .07 * hs)); tt = T[g.choice(len(T), n, p=wgt / wgt.sum())]; root = B[tt[:, 0]] + (B[tt[:, 1]] - B[tt[:, 0]]) * r[:, :1] + (B[tt[:, 2]] - B[tt[:, 0]]) * r[:, 1:]; rn = N[tt].mean(1); rn /= np.linalg.norm(rn, axis=1, keepdims=True)
    side = np.where(root[:, 0] > px + g.normal(size=n) * .0015, 1., -1.); up = np.clip((root[:, 1] - e[1]) / (.118 * hs), -1, 1); fr = ss(.055, .10, root[:, 2] / hs); ht = np.clip((root[:, 1] - (e[1] - .09 * hs)) / (.21 * hs), 0, 1)  # the higher the root, the further out it lies, so every root is covered by the hair above it
    lay = (.0022 + .0125 * ht ** 1.5) * (1 + g.normal(size=n) * .10) + .0012 * g.random(n); Lk = np.zeros((n, K, 3)); Nk = np.zeros((n, K, 3)); jaw = e[1] - .118 * hs; Ls = np.clip((root[:, 1] - jaw) * 1.05 + np.abs(root[:, 0] - px) * .2 + .06, .07, .36); flow = np.sin(root[:, 2] * 46 + side * 1.3) * .5 + np.sin(root[:, 2] * 21 + 2) * .5; steps = 4; M_ = (K - 1) * steps
    bang = (root[:, 2] / hs > .062) & (root[:, 0] < px + .034 * hs) & (root[:, 0] > px - .050 * hs) & (g.random(n) < .62); sw = np.where(side < 0, 1., .55); lay = np.where(bang, .0035 + .0065 * g.random(n), lay); Ls = np.where(bang, (.085 + .05 * g.random(n)) * hs, Ls)
    p = root.copy(); d = rn * .45 + np.stack([side * .80, np.full(n, .12), np.where(fr > .01, .30 * fr, -.12) - .22 * (1 - fr)], -1); d /= np.linalg.norm(d, axis=1, keepdims=True); Lk[:, 0] = p; Nk[:, 0] = rn
    for i in range(1, M_ + 1):
        t = i / M_; dd, j = tree.query(p, workers=4); nn = KN[j]; h = ((p - KP[j]) * nn).sum(1); back = np.where(root[:, 2] / hs > .03, -.50 * ss(.15, .6, t) * (1 - .5 * t), -.08); gv = np.stack([side * np.where(bang, 1.05 * (1 - .55 * t), .10 * (1 - t)), np.where(bang, -.85, -1.), np.where(bang, .30 * (1 - 2.2 * t), back)], -1); cu = np.stack([-side * .9 * ss(.70, 1, t), np.zeros(n), -.30 * ss(.7, 1, t) * np.sign(p[:, 2] - .02)], -1)
        d = d * .90 + gv * (.050 + .085 * t) + cu * .10 + np.cross(nn, d) * (flow * .035 * np.sin(t * 7))[:, None]; near = dd < .07; d = d - nn * np.minimum((d * nn).sum(1), 0)[:, None] * (near * (h < lay * 1.25))[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * (Ls / M_)[:, None]; dd, j = tree.query(p, workers=4); nn = KN[j]; h = ((p - KP[j]) * nn).sum(1); want = .0004 + lay * ss(0, .22, t); p = p + nn * (np.clip(want - h, -.0015, .02) * (dd < .07))[:, None]
        if i % steps == 0: Lk[:, i // steps] = p; Nk[:, i // steps] = nn
    key = np.c_[root, side * .5]; nb = cKDTree(key).query(key, k=min(26, n // 20), workers=4)[1]; off = Lk - root[:, None]; sm = off[nb].mean(1); mix = .72 * ss(0, .45, np.linspace(0, 1, K))[None, :, None]; Lk = root[:, None] + off * (1 - mix) + sm * mix  # locks that fall together
    az = np.abs(Lk[:, -1, 0]) / hs; cut = e[1] - .108 * hs + .020 * ss(.02, -.06, Lk[:, -1, 2]) + g.normal(size=n) * .0035; cut = np.where(bang, e[1] + (.016 + .016 * g.random(n)) * hs - .030 * hs * ss(.040, .075, az), cut); face = ~bang & (root[:, 2] / hs > .045) & (g.random(n) < .5); cut = np.where(face, cut + .030 * hs * g.random(n), cut); u = np.linspace(0, 1, K)
    for i in range(n):  # brushed to one length
        X = Lk[i]; b = np.where(X[:, 1] < cut[i])[0]; m = 1.
        if len(b) and b[0] > 0: j = b[0]; m = (j - 1 + (X[j - 1, 1] - cut[i]) / max(X[j - 1, 1] - X[j, 1], 1e-6)) / (K - 1)
        Lk[i] = np.stack([np.interp(u * m, u, X[:, a]) for a in range(3)], -1); Nk[i] = np.stack([np.interp(u * m, u, Nk[i][:, a]) for a in range(3)], -1)
    lim = .091 * hs * np.sqrt(np.clip(1 - np.clip((Lk[..., 1] - e[1] - .012 * hs) / (.128 * hs), 0, .97) ** 2, .05, 1)) * (1 - .34 * np.clip((e[1] - .004 * hs - Lk[..., 1]) / (.105 * hs), 0, 1) ** 1.5) + (lay * .5)[:, None]; ex = np.abs(Lk[..., 0]) - lim; Lk[..., 0] -= np.sign(Lk[..., 0]) * np.maximum(ex, 0) * .9
    zc = e[2] - .100 * hs; rv = np.stack([Lk[..., 0], Lk[..., 2] - zc], -1); dn = np.clip((e[1] + .070 * hs - Lk[..., 1]) / (.185 * hs), 0, 1); bk = ss(.055 * hs, -.045 * hs, Lk[..., 2] - zc); k_ = 1 - .36 * dn ** 1.7 * bk; Lk[..., 0] = rv[..., 0] * (1 - (1 - k_) * .55); Lk[..., 2] = zc + rv[..., 1] * k_
    T_ = np.gradient(Lk, axis=1); T_ /= np.linalg.norm(T_, axis=2, keepdims=True) + 1e-9; cen = A(0, e[1] + .02 * hs, e[2] - .085 * hs); outw = Lk - cen; outw[..., 1] *= .35; outw /= np.linalg.norm(outw, axis=2, keepdims=True) + 1e-9; nn = Nk * .5 + outw; nn /= np.linalg.norm(nn, axis=2, keepdims=True); b = np.cross(T_, nn); b /= np.linalg.norm(b, axis=2, keepdims=True) + 1e-9; nn = np.cross(b, T_); wd = (g.uniform(.0013, .0024, n)[:, None] * wide * (1 - .80 * u ** 4) * (.20 + .80 * ss(0, .22, u)))[..., None]; tw = g.normal(size=(n, 1, 1)) * .22; b2 = b * np.cos(tw) + nn * np.sin(tw); n2 = nn * np.cos(tw) - b * np.sin(tw)
    PP = np.stack([Lk - b2 * wd, Lk + b2 * wd], 2).reshape(-1, 3); NN = np.stack([n2 - b2 * .5, n2 + b2 * .5], 2).reshape(-1, 3); TT = np.repeat(T_[:, :, None], 2, 2).reshape(-1, 3); q = quads(K, 2); FF = (q[None] + (np.arange(n) * 2 * K)[:, None, None]).reshape(-1, 3); lock = np.sin(root[:, 2] * 140 + root[:, 0] * 90 + side) * .07; SH = np.repeat(np.clip(.5 + g.normal(size=n) * .11 + lock + .10 * (ht - .5), 0, 1), 2 * K); UU = np.stack([np.tile([0., 1.], n * K) + np.repeat(np.arange(n), 2 * K) % 97 * 1.7, np.tile(np.repeat(u, 2), n)], -1)
    return [PP, NN, TT, FF, SH, UU, scalp]
HS = (B[np.unique(F['body'][:, :, 0]), 1].max() - B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0)[1]) / .118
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
    col = mixc(col, '#d09a80', .26 * ss(-.3, 1.4, n1)); col = mixc(col, '#e6c2a4', .28 * ss(.2, 1.5, -n1)); col = mixc(col, '#d0806c', fr * (.36 * G(.045, e[1] - .040, .024, .022) + .34 * G(0, e[1] - .043, .012, .012) + .16 * G(0, mo[1] - .042, .02, .012))); col = mixc(col, '#b87f6c', .30 * fr * G(e[0], e[1] - .012, .020, .010)); col = mixc(col, '#caa083', .30 * fr * G(0, e[1] + .06, .06, .02)); col = mixc(col, '#b9785f', mask('ears') * .10); sp = ss(1.35, 1.9, fbm(size, size, 60, 505)) * ss(-.8, .8, n1); col = mixc(col, '#a9755a', sp * .13 * fr); col = mixc(col, '#c9987f', .16 * ss(.8, 1.8, n2)); col = col * (1 + n3[..., None] * .012)
    lips = mask('lips'); col = mixc(col, '#c4756c', ss(.25, .75, lips) * .66); col = col * (1 - (.035 * np.clip(noise(size, size, 1, 150, 12, 1, 506), 0, 2) * ss(.4, .8, lips))[..., None])
    seam = np.exp(-((y - (mo[1] - .0075)) / .0011) ** 2) * (ax < .024) * fr * 0; col = mixc(col, '#6e342e', seam); lid = mask('eyelids'); col = mixc(col, '#b98a78', lid * .45)
    # lines that come with years: beside the eyes, across the brow, from nose to mouth
    def line(pts, w, k): 
        p = smooth(np.array(pts), 8); d = np.min([np.hypot((ax - a) * 1.0, y - b) for a, b in p], 0); return np.exp(-(d / w) ** 2) * k * fr
    wr = sum(line([(e[0] + .019, e[1] + a), (e[0] + .026, e[1] + a * 1.8), (e[0] + .033, e[1] + a * 2.8)], .0008, .5) for a in (-.004, .0005, .0045)); wr = wr + line([(.013, e[1] - .047), (.022, e[1] - .056), (.029, e[1] - .069)], .0012, .6) + sum(line([(0, e[1] + h), (.02, e[1] + h + .0015), (.042, e[1] + h - .001)], .0008, .28) for h in (.043, .052, .062)) + line([(e[0] - .012, e[1] - .013), (e[0], e[1] - .0165), (e[0] + .013, e[1] - .013)], .0010, .45); col = mixc(col, '#a3705a', np.clip(wr, 0, 1) * .38)
    # brows, hair by hair
    g = rng(9); br = np.zeros((size, size)); 
    for i in range(150):
        t = g.random(); bx = e[0] - .017 + .044 * t; by = e[1] + .0165 + .0072 * np.sin(np.clip(t * 1.25, 0, 1.6)) - .0065 * ss(.6, 1, t) * 1.2; off = g.normal() * .0019 * (1.25 - .7 * t); an = 1.15 - 1.15 * t ** .6 + g.normal() * .16; L = g.uniform(.0050, .0078); dx, dy = ax - (bx - np.sin(an) * off), y - (by + off); u = dx * np.cos(an) + dy * np.sin(an); v = -dx * np.sin(an) + dy * np.cos(an) + u * u * 14; br = np.maximum(br, np.exp(-(v / .00034) ** 2) * ss(0, .0006, u) * ss(L, L * .45, u) * g.uniform(.5, 1)) if False else np.maximum(br, (np.abs(v) < .0011) * np.exp(-(v / .00036) ** 2) * (u > 0) * np.clip((L - u) / L * 1.6, 0, 1) * g.uniform(.45, .95))
    col = mixc(col, '#857468', br * fr * .80); lash = lambda s_: 0
    gy = np.where(y < neckb[1] + .01, 1, 0); col = mixc(col, '#cf9f84', .25 * gy)
    lz = np.interp(z / HS, HLZ, HLY); edge = (y - e[1]) / HS - lz + .006 * n2.clip(-1.5, 1.5) * .5 + .003 * np.sin(np.arctan2(x, z) * 190 + n1 * 3); hk = ss(-.010, .012, edge) * (np.hypot(x, z - .02) > .0) * (y > e[1] - .09 * HS); col = mixc(col, '#a89d92', hk * .85)
    H = n3 * .5 + n2 * .35 - np.clip(wr, 0, 1) * 3.2 + lips * .35 * noise(size, size, 1.3, 150, 12, 1, 506) + br * .8; nx, ny = nrm(H, .55); ro = np.clip(.52 + n2 * .03 - .13 * lips - .09 * G(0, e[1] - .03, .014, .03) * fr - .06 * G(0, e[1] + .05, .05, .02) * fr, .25, .8)
    im = lambda a: Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)); im(col).save(OUT + '/marian_skin.jpg', quality=91, subsampling=0); im(np.stack([ro, nx * .5 + .5, -ny * .5 + .5], -1)).save(OUT + '/marian_skin_n.jpg', quality=90, subsampling=0); return c
from scipy import ndimage as nd
# ---- hands: one skin picture, worked out from where each point lies on the hand, so it fits any pose, either side and any skin tone
HDL = lambda n: head_[n + '.L']; HTL = lambda n: tail_[n + '.L']
def vnoise(X, f, seed): v = nd.gaussian_filter(rng(seed).normal(size=(48, 48, 48)), .8, mode='wrap'); v /= v.std(); return nd.map_coordinates(v, [(X[..., a] * f) % 48 for a in range(3)], order=1, mode='grid-wrap')
def handuv(ov, left): # the hand lies in its own square; the wrist's strip sits in the empty corner
    o = ov.copy(); far = o[..., 1].mean(-1) > .5
    if not left: o[..., 0] = np.where(far[..., None], .7725 - o[..., 0], 1.1246 - o[..., 0])
    a = np.stack([(o[..., 0] - .566) / .204, o[..., 1] / .204], -1); b = np.stack([.02 + (o[..., 1] - .775) / .095 * .40, .99 - (o[..., 0] - .700) / .070 * .22], -1); return np.where(far[..., None, None], b, a)
def paint_hand(size=1024):
    Q = F['body']; q = Q[:, :, 0]; k = (fore[q].mean(1) > .12) & (B[q].mean(1)[:, 0] > 0); q = q[k]; uv = handuv(VT[Q[k][:, :, 1]], True); X = np.full((size, size, 3), np.nan); nail = np.zeros((size, size)); nm = np.asarray(Image.open(MP + 'mpfb_fingernails.jpg').convert('L')) / 255.; ov = VT[Q[k][:, :, 1]]
    for c4, u4, o4 in zip(B[q], uv, ov):
        for t in ((0, 1, 2), (0, 2, 3)):
            a = u4[list(t)] * size; x0, y0 = np.floor(a.min(0)).astype(int) - 1; x1, y1 = np.ceil(a.max(0)).astype(int) + 1; xs, ys = np.meshgrid(np.arange(max(0, x0), min(size - 1, x1) + 1), np.arange(max(0, y0), min(size - 1, y1) + 1)); dt = np.linalg.det(np.array([a[1] - a[0], a[2] - a[0]]))
            if abs(dt) < 1e-9 or not xs.size: continue
            px, py = xs + .5 - a[0][0], ys + .5 - a[0][1]; u = (px * (a[2] - a[0])[1] - py * (a[2] - a[0])[0]) / dt; v = (py * (a[1] - a[0])[0] - px * (a[1] - a[0])[1]) / dt; m = (u > -.02) & (v > -.02) & (u + v < 1.02)
            if not m.any(): continue
            w = np.stack([1 - u - v, u, v], -1)[m]; X[ys[m], xs[m]] = w @ c4[list(t)]; o = w @ o4[list(t)]; nail[ys[m], xs[m]] = nd.map_coordinates(nm, [(1 - o[:, 1]) * 2047, o[:, 0] * 2047], order=1)
    idx = nd.distance_transform_edt(np.isnan(X[..., 0]), return_distances=False, return_indices=True); X = X[idx[0], idx[1]]; nail = nail[idx[0], idx[1]]
    wr = HDL('wrist'); kn = {i: HDL(f'finger{i}-1') for i in range(1, 6)}; up = np.cross(kn[2] - kn[5], kn[3] - wr); up /= np.linalg.norm(up); tc = X
    H = np.zeros((size, size)); red = np.zeros((size, size)); lite = np.zeros((size, size)); best = np.full((size, size), 9.); dors = np.zeros((size, size)); W_ = np.zeros((size, size))
    for i in range(1, 6): # creases over and under each joint
        J_ = [HDL(f'finger{i}-1'), HDL(f'finger{i}-2'), HDL(f'finger{i}-3'), HTL(f'finger{i}-3')]; fu = up if i > 1 else np.cross(J_[1] - J_[0], np.cross(up, J_[1] - J_[0]) * .2 + (kn[2] - kn[1]) * -.9); fu = fu / np.linalg.norm(fu)
        for s in range(3):
            a, b = J_[s], J_[s + 1]; L = np.linalg.norm(b - a); ax = (b - a) / L; t = ((X - a) @ ax); near = a + np.clip(t, 0, L)[..., None] * ax; d = np.linalg.norm(X - near, axis=-1); m = d < best - .0004; rad = (X - near) / (d[..., None] + 1e-9); dd = rad @ fu; best = np.where(m, d, best); dors = np.where(m, dd, dors); inf = (d < .0135) & (t > -.012) & (t < L + .014)
            for j, (at, am) in enumerate(((0, 1. if s else 0), (L, 1. if s < 2 else 0))):
                if not am: continue
                x = t - at; wob = .0007 * np.sin(np.arctan2(rad @ np.cross(ax, fu), dd) * 3 + i); bell = np.exp(-(x / .0052) ** 2) * ss(-.05, .55, dd); H -= inf * m * .000085 * bell * (.5 + .5 * np.cos((x + wob) / .00165 * 2 * pi)) * 1.6; H -= inf * m * .00016 * ss(.1, -.5, dd) * (np.exp(-((x + wob) / .0006) ** 2) + .6 * np.exp(-((x + wob - .0026) / .0006) ** 2)); red += inf * m * .42 * np.exp(-(x / .0075) ** 2) * ss(-.3, .5, dd)
        tip = J_[3]; red += .55 * np.exp(-(np.linalg.norm(X - tip, axis=-1) / .011) ** 2)
    onhand = ss(.0, .5, ((X - wr) @ up) / .012 + .2); back = (best > .0125) * ss(-.002, .006, (X - (wr + np.clip(((X - wr) @ (kn[3] - wr)) / ((kn[3] - wr) @ (kn[3] - wr)), 0, 1)[..., None] * (kn[3] - wr))) @ up)
    for i in range(2, 6): # knuckles and the cords that run back from them
        a, b = kn[i], wr + (kn[i] - kn[3]) * .22 + (wr - kn[3]) * .05; ax = a - b; L = np.linalg.norm(ax); ax = ax / L; t = np.clip((X - b) @ ax, 0, L); off = X - b - t[..., None] * ax; lat = off - (off @ up)[..., None] * up; l = np.linalg.norm(lat, axis=-1); H += back * .00028 * np.exp(-(l / .0022) ** 2) * ss(L * .25, L * .6, t) * ss(L * 1.01, L * .93, t); red += .38 * ss(0, .5, back + .3) * np.exp(-(np.linalg.norm(X - a - up * .008, axis=-1) / .010) ** 2)
    g = rng(4)
    for i, (k0, k1, sw) in enumerate(((4, 5, .006), (3, 4, -.007), (2, 3, .006), (4, 3, .010))): # veins
        a = (kn[k0] + kn[k1]) / 2 + (wr - kn[3]) * .10; b = wr + (kn[k0] - kn[3]) * .35 + (wr - kn[3]) * .15; sd_ = np.cross(up, a - b); sd_ /= np.linalg.norm(sd_); ax = (a - b); L = np.linalg.norm(ax); ax = ax / L; t = (X - b) @ ax; lat = (X - b) @ sd_ - sw * np.sin(np.clip(t / L, 0, 1) * pi) - .0016 * np.sin(t * 210 + i * 2); v = back * np.exp(-(lat / .0016) ** 2) * ss(-.004, .008, t) * ss(L + .002, L - .012, t); H += .00020 * v; lite -= .045 * v; red -= .22 * v
    n1 = vnoise(X, 320, 31); n2 = vnoise(X, 1100, 32); n3 = vnoise(X, 90, 33); cell = np.abs(vnoise(X, 820, 34)) + np.abs(vnoise(X, 900, 35)); nl = ss(.25, .7, nail); H += (.000018 * np.minimum(cell, 1.6) + .000010 * n2) * (1 - nl); H += .00012 * nl; cut = ss(.05, .35, nail) * ss(.75, .4, nail); lite += .035 * n3 + .018 * n1 - .10 * cut * 1.2; red += .10 * n1.clip(-1, 1) + .16 * n3.clip(-1, 1) + .25 * cut; lite += .05 * ss(.1, -.6, dors) * (best < .0135)
    nx, ny = nrm(H / .00019, 1.0); ro = np.clip(.50 + .03 * n1 - .24 * nl, .2, .8); im = lambda a: Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)); im(np.stack([.5 + lite, np.clip(.25 + red * .6, 0, 1), nl], -1)).save(OUT + '/hand_skin.jpg', quality=90, subsampling=0); im(np.stack([ro, nx * .5 + .5, -ny * .5 + .5], -1)).save(OUT + '/hand_skin_n.jpg', quality=90, subsampling=0)
def handmesh(P, sel): # points split where the picture is cut
    Q = F['body'][sel]; q = Q[:, :, 0]; left = P[q].mean(1)[:, 0] * 0 + B[q].mean(1)[:, 0] > 0; uv = np.where(left[:, None, None], handuv(VT[Q[:, :, 1]], True), handuv(VT[Q[:, :, 1]], False)); low = B[q].mean(1)[:, 1] < .3; uv[low] = [.3, .9]; key = np.round(np.c_[q.reshape(-1, 1), uv.reshape(-1, 2) * 1e5]).astype(np.int64); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return q.reshape(-1)[ix], tri(inv.reshape(q.shape)), uv.reshape(-1, 2)[ix]
def follow(m, P, DG, ub): # cloth goes where the body under it goes: sleeves with their arm, the rest with the chest
    out = np.zeros_like(m.P); n0 = len(m.aw)
    for sl, sd in ((1, 1), (1, -1), (0, 0)):
        bs = ub[(arm_[ub] > .35) & (np.sign(B[ub][:, 0]) == sd)] if sl else ub[arm_[ub] < .65]; k = np.zeros(len(m.P), bool); k[:n0] = ((m.aw > .5) & (m.sd == sd)) if sl else (m.aw <= .5); d, i = cKDTree(P[bs]).query(m.P[k], k=10, workers=4); w = 1 / (d + .004) ** 2; out[k] = (DG[bs][i] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    if len(m.P) > n0: _, i = cKDTree(m.P[:n0]).query(m.P[n0:]); out[n0:] = out[:n0][i]
    e = np.concatenate([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]]); _, ix, wv = np.unique(np.round(m.P * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); wv = wv.ravel(); o = out[ix]; e = wv[e]; n = len(o); dg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)
    for k in range(10): # no thread goes its own way
        av = np.zeros((n, 3)); np.add.at(av, e[:, 0], o[e[:, 1]]); np.add.at(av, e[:, 1], o[e[:, 0]]); av /= dg[:, None]; far = np.linalg.norm(av - o, axis=1) > .004; o = np.where(far[:, None] & (k < 6), av, o * .75 + av * .25)
    return o[wv]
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
    c = paint(); paint_hand(); HP, HN, HT, HF, HS, HU, scalp = hair(); Q = F['body']; q3 = Q[:, :, 0]
    HL = hair(8, 1300, 7, 2.1)
    for nm, pose, pose2 in (('stand', pose_stand(), pose_stand(1)), ('joy', pose_joy(), pose_joy(1))):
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
        hi, hF, hU = handmesh(P, sh); hand = M(P[hi], hF, hU); all_ = [hm, hand] + list(ms.values())
        for m in all_: m.N = normals(m, 9)
        hm.N = hn; hair_m = M(tf(HP), HF, HU); hair_m.N = HN @ R_.T; ao = shade(all_ + [hair_m], rays=64, far=.22, floor=False)
        sc = np.zeros(len(hp2)); hc = (base[:, 1] > 0); 
        # hair color on the scalp, so no skin shines through
        y = base; e = B[np.unique(F['helper-l-eye'][:, :, 0])].mean(0); topy = B[np.unique(q3), 1].max(); hs = (topy - e[1]) / .118; line = np.interp(y[:, 2] / hs, [-.09, -.055, -.02, .012, .040, .070, .105, .14], [-.085, -.075, -.055, -.012, .010, .040, .066, .076]); sc = ss(-.002, .006, (y[:, 1] - e[1]) / hs - line)[al] * (hw[:, 0] > .3)
        mesh(nm + '/head', hm.P, hm.N, uv, hm.F, np.maximum(ao[0], .25), {'w': np.stack([hw[:, 0], sc], -1), 'ns': mn['smile'], 'no': mn['open']}, mo2); DG = pose2.skin(B) - P; mesh(nm + '/hand', hand.P, hand.N, hand.U, hand.F, ao[1], {}, {'g': DG[hi]}); ub = np.unique(q3)
        for (k, m), a in zip(ms.items(), ao[2:]): mesh(nm + '/' + k, m.P, m.N, m.U, m.F, *[{'pants': .58, 'shirt': .30}.get(k, .1) + (1 - {'pants': .58, 'shirt': .30}.get(k, .1)) * a, {}] + ([{'g': follow(m, P, DG, ub)}] if k == 'shirt' else [{}]))
        if nm == 'stand':
            mesh('hair', HP, HN, HU, HF, np.maximum(ao[-1], .2), {'t': np.c_[HT, HS * 2 - 1]}); a_ = cKDTree(HP).query(HL[0])[1]; mesh('hairlo', HL[0], HL[1], HL[5], HL[3], np.maximum(ao[-1], .2)[a_], {'t': np.c_[HL[2], HL[4] * 2 - 1]})
        # teeth and tongue ride with the jaw
        tk = ['helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue']; L = []; mm = []; co = []
        for j, k in enumerate(tk): i3, v3 = np.unique(F[k][:, :, 0], return_inverse=True); L.append(M(P[i3], tri(v3.reshape(F[k][:, :, 0].shape)))); mm.append(pose.dirs(MORPH['open'])[i3] * (1 if j < 2 else .9)); b_ = B[i3]; tc_ = (b_.max(0) + b_.min(0)) / 2; L[-1].P = L[-1].P - R_ @ (A(0, .0050, -.0008), A(0, .0045, 0), A(0, .0085, .010))[j]; co.append(np.stack([j + .01 + .98 * (.5 + np.arctan2(b_[:, 0], b_[:, 2] - b_[:, 2].min() + .004) / pi), (b_[:, 1] - b_[:, 1].min()) / np.ptp(b_[:, 1])], -1))
        tm = join(L); mesh(nm + '/teeth', tm.P, normals(tm, 1.2), np.concatenate(co), tm.F, np.full(len(tm.P), .8), {}, {'open': np.concatenate(mm)})
        ls = [k for k in F if 'eyelashes' in k]; L = []; bl = []
        for k in ls: i3, v3 = np.unique(F[k][:, :, 0], return_inverse=True); vt = {}; [vt.__setitem__(a, b) for a, b in F[k].reshape(-1, 2)]; uvv = np.array([VT[vt[i]] for i in i3]); uvv = (uvv - uvv.min(0)) / np.ptp(uvv, axis=0); low = P[i3][:, 1].mean() < P[np.unique(F['helper-l-eye'][:, :, 0])][:, 1].mean(); uvv[:, 0] = uvv[:, 0] * .9 + (2 if low else 0); L.append(M(P[i3], tri(v3.reshape(F[k][:, :, 0].shape)), uvv)); bl.append(pose.dirs(MORPH['blink'])[i3])
        lm = join(L); mesh(nm + '/lash', lm.P, normals(lm, 9), lm.U, lm.F, np.ones(len(lm.P)), {}, {'blink': np.concatenate(bl)})
        ey = []
        for s in 'lr': v = np.unique(F[f'helper-{s}-eye'][:, :, 0]); b = B[v]; cc = (b.max(0) + b.min(0)) / 2; ey.append(np.r_[tf(cc[None])[0], (np.ptp(b[:, 0])) / 2].round(5).tolist())
        neck = pose.at('neck02'); idx['info'][nm] = {'eyes': ey, 'neck': neck.round(4).tolist(), 'fwd': (R_ @ A(0, 0, 1)).round(4).tolist(), 'up': (R_ @ A(0, 1, 0)).round(4).tolist(), 'hm': np.c_[R_, H[:3, 3]].round(6).tolist()}
        # round wire glasses
        E = [A(*q[:3]) for q in ey]; f_ = R_ @ A(0, 0, 1); u_ = R_ @ A(0, 1, 0); r_ = R_ @ A(1, 0, 0); L = []; lens = []
        for q, sd in ((E[0], 1), (E[1], -1)):
            cen = q + f_ * .0295 - u_ * .003 + r_ * sd * .0015; ring = np.array([cen + r_ * np.cos(a) * .0238 + u_ * np.sin(a) * .0216 - f_ * (.0045 * (sd * np.cos(a)) ** 2 if sd * np.cos(a) > 0 else 0) for a in np.linspace(0, 2 * pi, 44, endpoint=False)]); L.append(tube(ring, .00155, 8, closed=True, raw=True)); hinge = cen + r_ * sd * .0250 + u_ * .006 - f_ * .003; ear = P[np.unique(q3)]; L.append(tube([hinge, hinge + r_ * sd * .006 - f_ * .008, q + r_ * sd * .044 - f_ * .045 + u_ * .006, q + r_ * sd * .0455 - f_ * .085 + u_ * .003, q + r_ * sd * .0435 - f_ * .102 - u_ * .014], .0014, 8)); lens.append(M(np.r_[ring, [cen]], [[i, (i + 1) % 44, 44] for i in range(44)]))
        a, b = E[0] + f_ * .0295 - r_ * .0222 + u_ * .001, E[1] + f_ * .0295 + r_ * .0222 + u_ * .001; L.append(tube([a, (a * .5 + b * .5) + u_ * .0035 + f_ * .001, b], .0014, 8)); gm = join(L); mesh(nm + '/specs', gm.P, normals(gm, 1), gm.P[:, :2], gm.F, np.ones(len(gm.P))); le = join(lens); mesh(nm + '/lens', le.P, normals(le, 9), le.P[:, :2], le.F, np.ones(len(le.P)))
    json.dump({**idx, 'data': base64.b64encode(bytes(buf)).decode()}, open(OUT + '/marian.json', 'w'), separators=(',', ':')); print({k: v['m'] // 3 for k, v in idx['parts'].items()}, os.path.getsize(OUT + '/marian.json') // 1024, 'KB')
if __name__ == '__main__': pack()
