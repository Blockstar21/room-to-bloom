# The workshop: rounded, turned, bent, woven and stuffed shapes, and cloth that really falls. y is up, metres, the front of a piece faces +z.
import numpy as np
from scipy.spatial import cKDTree
pi = np.pi
def A(*a): return np.array(a, float)
def rng(s): return np.random.default_rng(s)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class M:  # points, triangles, picture coordinates (in metres), color
    def __init__(s, P, F, U=None, C=None): s.P = np.asarray(P, float).reshape(-1, 3); s.F = np.asarray(F, int).reshape(-1, 3); s.U = np.zeros((len(s.P), 2)) if U is None else np.asarray(U, float).reshape(-1, 2); s.C = None if C is None else np.broadcast_to(np.asarray(C, float), (len(s.P), 3)).copy()
    def copy(s): return M(s.P.copy(), s.F.copy(), s.U.copy(), None if s.C is None else s.C.copy())
    def move(s, x=0, y=0, z=0): s.P = s.P + [x, y, z]; return s
    def scale(s, x, y=None, z=None): y = x if y is None else y; z = x if z is None else z; s.P = s.P * [x, y, z]; s.F = s.F[:, ::-1] if x * y * z < 0 else s.F; return s
    def rot(s, ax, a, at=(0, 0, 0)): s.P = (s.P - at) @ rmat(ax, a).T + at; return s
    def bend(s, f): s.P = f(s.P.copy()); return s
    def tint(s, c): s.C = np.broadcast_to(np.asarray(c, float), (len(s.P), 3)).copy(); return s
    def uv(s, k=1, kv=None, turn=False, off=(0, 0)): U = s.U[:, ::-1] if turn else s.U; s.U = U * [k, k if kv is None else kv] + off; return s
    def flip(s): s.F = s.F[:, ::-1]; return s
def join(L):
    L = [m for m in L if m is not None]; n = 0; F = []
    for m in L: F.append(m.F + n); n += len(m.P)
    C = None
    if any(m.C is not None for m in L): C = np.concatenate([np.ones((len(m.P), 3)) if m.C is None else m.C for m in L])
    return M(np.concatenate([m.P for m in L]), np.concatenate(F), np.concatenate([m.U for m in L]), C)
def rmat(ax, a):
    c, s = np.cos(a), np.sin(a)
    if isinstance(ax, str): return {'x': A([1, 0, 0], [0, c, -s], [0, s, c]), 'y': A([c, 0, s], [0, 1, 0], [-s, 0, c]), 'z': A([c, -s, 0], [s, c, 0], [0, 0, 1])}[ax]
    x, y, z = np.asarray(ax, float) / np.linalg.norm(ax); C = 1 - c; return A([c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C])
def quads(n, m, cu=False, cv=False):  # n rows, m columns; closed round either way
    i = np.arange(n if cu else n - 1)[:, None]; j = np.arange(m if cv else m - 1)[None]; a = i * m + j; b = i * m + (j + 1) % m; c = ((i + 1) % n) * m + j; d = ((i + 1) % n) * m + (j + 1) % m; return np.stack([np.stack(np.broadcast_arrays(a, c, b), -1), np.stack(np.broadcast_arrays(b, c, d), -1)], -2).reshape(-1, 3)
def weld(P, F, e=1e-5): k = np.round(P / e).astype(np.int64); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); return ix, inv, inv[F]
def normals(m, crease=None):  # smooth, and shared between points in the same place
    a, b, c = (m.P[m.F[:, i]] for i in range(3)); fn = np.cross(b - a, c - a); ix, inv, _ = weld(m.P, m.F, 1e-5); N = np.zeros((len(ix), 3))
    for i in range(3): np.add.at(N, inv[m.F[:, i]], fn)
    N = N[inv]; own = np.zeros_like(m.P)
    for i in range(3): np.add.at(own, m.F[:, i], fn)
    l = lambda v: v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-20); N = l(N); own = l(own); sharp = (N * own).sum(1) < np.cos(crease if crease else .9); N[sharp] = own[sharp]; return N
# ---- solids
def axis_pts(h, r, n, k=3): b = np.linspace(0, r, k + 1); i = np.linspace(-(h - r), h - r, n + 1); return np.concatenate([-h + b[:-1], i, h - r + b[1:]])
def rbox(w, h, d, r=.01, n=1, k=3, at=(0, 0, 0)):
    H = A(w, h, d) / 2; r = min(r, H.min() * .999); P = []; F = []; U = []; o = 0; n = [n] * 3 if np.isscalar(n) else n
    for ax in range(3):
        u, v = [(2, 1), (0, 2), (0, 1)][ax]; au = axis_pts(H[u], r, n[u], k); av = axis_pts(H[v], r, n[v], k)
        for sg in (1, -1):
            g, q = np.meshgrid(au, av); X = np.zeros(g.shape + (3,)); X[..., u] = g; X[..., v] = q; X[..., ax] = sg * H[ax]; c = np.clip(X, -(H - r), H - r); e = X - c; l = np.linalg.norm(e, axis=-1, keepdims=True); X = c + e / np.maximum(l, 1e-9) * r; f = quads(len(av), len(au)); ok = np.cross(X.reshape(-1, 3)[f[len(f) // 2, 1]] - X.reshape(-1, 3)[f[len(f) // 2, 0]], X.reshape(-1, 3)[f[len(f) // 2, 2]] - X.reshape(-1, 3)[f[len(f) // 2, 0]])[ax] * sg > 0; f = f if ok else f[:, ::-1]
            P.append(X.reshape(-1, 3)); F.append(f + o); U.append(np.stack([g * (1 if ax != 0 else 1), q], -1).reshape(-1, 2) + [ax * .37 + sg * .11, ax * .21]); o += X.shape[0] * X.shape[1]
    return M(np.concatenate(P) + at, np.concatenate(F), np.concatenate(U))
def arcl(P, closed=False): d = np.linalg.norm(np.diff(P, axis=0), axis=1); return np.concatenate([[0], np.cumsum(d)])
def loft(S, cap=True, closed=True, turn=False, puff=0, uscale=1):  # S: rows of rings [rows, around, 3]
    S = np.asarray(S, float); n, m = S.shape[:2]
    if closed: S = np.concatenate([S, S[:, :1]], 1); m += 1
    per = np.linalg.norm(np.diff(S, axis=1), axis=2); big = per.sum(1).argmax(); u = np.concatenate([[0], np.cumsum(per[big])]); v = arcl(S.mean(1)); v = v if v[-1] > .02 else arcl(S[:, 0]); U = np.stack(np.broadcast_arrays(u[None] * uscale, v[:, None]), -1); out = [M(S.reshape(-1, 3), quads(n, m), (U[..., ::-1] if turn else U).reshape(-1, 2))]
    if cap and closed:
        for e, fl in ((0, True), (n - 1, False)):
            if cap == 'end' and e == 0 or cap == 'start' and e: continue
            R = S[e, :-1]; c = R.mean(0); k = 4; t = np.linspace(1, 0, k + 1)[:-1]; nn = np.cross(R[1] - R[0], R[len(R) // 3] - R[0]); X = np.stack([c + (R - c) * q for q in t]); nd = S[e].mean(0) - S[1 if e == 0 else n - 2].mean(0); nd = nd / (np.linalg.norm(nd) + 1e-9); X += (nd[None, None] * puff * (1 - t[:, None, None] ** 2)); P = np.concatenate([X.reshape(-1, 3), [c + nd * puff]]); q = len(R); f = quads(k, q, False, True); last = (k - 1) * q; f = np.concatenate([f, np.stack([last + np.arange(q), np.full(q, k * q), last + (np.arange(q) + 1) % q], -1)]); a = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]).sum(0); f = f if a @ nd > 0 else f[:, ::-1]; e1 = R[len(R) // 4] - c; e1 = e1 - nd * (e1 @ nd); e1 /= np.linalg.norm(e1) + 1e-9; e2 = np.cross(nd, e1); out.append(M(P, f, np.stack([(P - c) @ e1, (P - c) @ e2], -1)))
    m0 = out[0]; # the outside should face out
    c = S[:, :].mean((0, 1)); q = m0.F[len(m0.F) // 2]; row = q[0] // m; cc = S[row].mean(0); nn = np.cross(m0.P[q[1]] - m0.P[q[0]], m0.P[q[2]] - m0.P[q[0]])
    if closed and nn @ (m0.P[q].mean(0) - cc) < 0: m0.flip()
    return join(out)
def lathe(prof, seg=40, sx=1, sz=1, cap=True, turn=True): # prof: [[radius, height], ...] from the bottom up
    p = np.asarray(prof, float); a = np.linspace(0, 2 * pi, seg, endpoint=False); S = np.stack([p[:, :1] * np.cos(a) * sx, np.repeat(p[:, 1:], seg, 1), -p[:, :1] * np.sin(a) * sz], -1); L = arcl(np.c_[p, p[:, 0] * 0]); S2 = np.concatenate([S, S[:, :1]], 1); rm = p[:, 0].max(); u = np.broadcast_to(np.linspace(0, 2 * pi * rm, seg + 1)[None], (len(p), seg + 1)); v = np.broadcast_to(L[:, None], u.shape); U = np.stack([v, u] if turn else [u, v], -1); return M(S2.reshape(-1, 3), quads(len(p), seg + 1)[:, ::-1], U.reshape(-1, 2)).flip()
def smooth(pts, n=8, closed=False): # a curve through points
    P = np.asarray(pts, float); k = len(P); out = []
    idx = lambda i: P[i % k] if closed else P[min(max(i, 0), k - 1)]
    for i in range(k if closed else k - 1):
        a, b, c, d = idx(i - 1), idx(i), idx(i + 1), idx(i + 2); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.concatenate(out + ([] if closed else [P[-1:]]))
def tube(path, r, seg=10, closed=False, flat=1, cap=True, twist=0, n=6, raw=False):
    P = np.asarray(path, float) if raw else smooth(path, n, closed); k = len(P); T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; u = np.cross(T[0], [0, 1, .013]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .05 else A(1, 0, 0); N = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u) + 1e-12; N.append(u)
    N = np.array(N); B = np.cross(T, N); r = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)) if not callable(r) else r(np.linspace(0, 1, k)); a = np.linspace(0, 2 * pi, seg, endpoint=False); a = a[None] + twist * np.linspace(0, 1, k)[:, None]; S = P[:, None] + r[:, None, None] * (np.cos(a)[..., None] * N[:, None] + np.sin(a)[..., None] * B[:, None] * flat)
    if closed: S = np.concatenate([S, S[:1]])
    if cap and not closed: # rounded ends
        e = lambda i, s: [P[i] + (S[i] - P[i]) * np.cos(q) + T[i] * s * r[i] * np.sin(q) * .9 for q in (.6, 1.15)]
        S = np.concatenate([np.array(e(0, -1)[::-1]), S, np.array(e(k - 1, 1))])
    return loft(S, cap=cap and not closed, turn=True)
def poly_round(w, h, r, n=6): # a rounded rectangle, as points
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, pi / 2), (-w / 2 + r, -h / 2 + r, pi), (w / 2 - r, -h / 2 + r, 1.5 * pi)): a = a0 + np.linspace(0, pi / 2, n + 1); out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], -1))
    return dedupe(np.concatenate(out))
def dedupe(p): return p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-6]
def fill(p, k=.02, closed=True): # more points along long edges
    out = []; n = len(p)
    for i in range(n): a, b = p[i], p[(i + 1) % n]; m = max(1, int(np.ceil(np.linalg.norm(b - a) / k))); out += [a + (b - a) * j / m for j in range(m)]
    return np.array(out)
def resample(p, n): # the same outline with n evenly spaced points
    q = np.concatenate([p, p[:1]]); L = arcl(q); t = np.linspace(0, L[-1], n, endpoint=False); return np.stack([np.interp(t, L, q[:, k]) for k in range(p.shape[1])], -1)
def inset(p, d): # move a closed outline inwards
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; n = np.stack([t[:, 1], -t[:, 0]], -1); area = .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); return p - n * d * np.sign(area)
def slab(outline, t, r=.01, k=4, puff=0): # a thick outline lying flat (x, z), its edge rounded top and bottom; the middle at y 0
    p = np.asarray(outline, float); r = min(r, t / 2 * .999); q = np.linspace(0, pi / 2, k + 1); rows = [(r - r * np.sin(a), -t / 2 + r - r * np.cos(a)) for a in q] + [(r - r * np.cos(a), t / 2 - r + r * np.sin(a)) for a in q]; S = [np.stack([o[:, 0], np.full(len(o), y), o[:, 1]], -1) for o, y in ((inset(p, d), y) for d, y in rows)]; m = loft(np.array(S), cap=False, turn=False); U = m.U; m.U = np.stack([U[:, 0], U[:, 1]], -1); caps = []
    for o, y, up in ((S[0], -t / 2, -1), (S[-1], t / 2, 1)):
        c = o.mean(0); kk = 5; tt = np.linspace(1, 0, kk + 1)[:-1]; X = np.stack([c + (o - c) * v + [0, puff * up * (1 - v ** 2), 0] for v in tt]); P = np.concatenate([X.reshape(-1, 3), [c + [0, puff * up, 0]]]); n = len(o); f = quads(kk, n, False, True); l = (kk - 1) * n; f = np.concatenate([f, np.stack([l + np.arange(n), np.full(n, kk * n), l + (np.arange(n) + 1) % n], -1)]); nn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])[:, 1].sum(); caps.append(M(P, f if nn * up > 0 else f[:, ::-1], P[:, [0, 2]]))
    return join([m] + caps)
def oval(w, d, n=72, p=2.0): a = np.linspace(0, 2 * pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); return np.stack([np.sign(c) * np.abs(c) ** (2 / p) * w / 2, np.sign(s) * np.abs(s) ** (2 / p) * d / 2], -1)
def grid(nx, ny, w=1, h=1): # a flat sheet, x across, y up
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(0, h, ny)); return M(np.stack([x, y, x * 0], -1).reshape(-1, 3), quads(ny, nx)[:, ::-1], np.stack([x, y], -1).reshape(-1, 2)).flip()
# ---- cloth: springs that remember their length, air inside, weight, and things in the way
def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); return np.unique(e, axis=0)
def cloth(P, F, rest=None, air=0., grav=0., it=300, hit=None, pin=None, stiff=1., damp=.88, bendk=.12, wrinkle=0., seed=0, hold=None, sub=5, vol=None, slackv=1.):
    P = P.copy(); E = edges(F); L = np.linalg.norm((rest if rest is not None else P)[E[:, 0]] - (rest if rest is not None else P)[E[:, 1]], axis=1); n = len(P)
    L = L * slackv
    # bending: points opposite each other over an edge
    d = {}; opp = []
    for t in F:
        for k in range(3):
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; q = (min(a, b), max(a, b))
            if q in d: opp.append((d[q], c))
            else: d[q] = c
    O = np.array(opp); R0 = rest if rest is not None else P; LO = np.linalg.norm(R0[O[:, 0]] - R0[O[:, 1]], axis=1); val = np.bincount(np.concatenate([E.ravel()]), minlength=n)[:, None] + 0.; valo = np.maximum(np.bincount(O.ravel(), minlength=n)[:, None], 1.); V = np.zeros_like(P); g = rng(seed); P += g.normal(size=P.shape) * wrinkle; w = np.ones((n, 1));
    if pin is not None: w[pin] = 0
    P0 = P.copy()
    def acc(ix, v): return np.stack([np.bincount(ix, v[:, k], n) for k in range(3)], -1)
    for i in range(it):
        f = np.zeros_like(P); f[:, 1] -= grav
        if air: a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; fn = np.cross(b - a, c - a); N = sum(acc(F[:, k], fn) for k in range(3)); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; f += N * air * (1. if vol is None else float(np.clip((vol / max(1e-9, np.einsum('ij,ij', a, np.cross(b, c)) / 6) - 1) * 4, -1, 1)))
        V = (V + f) * damp; Q = P + V * w
        for _ in range(sub):
            dv = Q[E[:, 1]] - Q[E[:, 0]]; l = np.linalg.norm(dv, axis=1); k = ((l - L) / (l + 1e-12) * .5 * np.where(l > L, stiff, stiff * .55))[:, None] * dv; Q += (acc(E[:, 0], k) - acc(E[:, 1], k)) / val * 1.7 * w
            if bendk: dv = Q[O[:, 1]] - Q[O[:, 0]]; l = np.linalg.norm(dv, axis=1); k = ((l - LO) / (l + 1e-12) * .5 * bendk)[:, None] * dv; Q += (acc(O[:, 0], k) - acc(O[:, 1], k)) / valo * w
            if hit: Q = hit(Q)
        if hold is not None: Q = Q + (P0 - Q) * hold
        V = Q - P; P = Q
    return P
def stuffed(m, full=1.12, puff=.0008, slack=1.03, it=150, hit=None, seed=1, wr=.0008, bendk=.1, grav=0, squash=None): # a sewn shape blown up from inside, a little too big for itself, so it creases at the seams
    ix, inv, F = weld(m.P, m.F); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; P = m.P[ix]; v0 = np.einsum('ij,ij', P[F[:, 0]], np.cross(P[F[:, 1]], P[F[:, 2]])) / 6; m2 = m.copy(); m2.P = cloth(P, F, rest=P * slack, vol=v0 * full, air=puff, it=it, hit=hit, wrinkle=wr, seed=seed, bendk=bendk, grav=grav)[inv]; return m2
def pillow(w=.5, h=.5, n=34, puff=.0008, full=.155, it=200, seed=3, slack=1.0, chop=0): # two squares sewn round the edge and stuffed; stands in x, y with its middle at 0
    x = np.linspace(-1, 1, n); X, Y = np.meshgrid(x, x); e = (1 - X ** 2) * (1 - Y ** 2); f = np.stack([X * w / 2, Y * h / 2, e * .012], -1).reshape(-1, 3); b = f * [1, 1, -1]; q = quads(n, n); U = np.stack([X * w / 2, Y * h / 2], -1).reshape(-1, 2); m = M(np.concatenate([f, b]), np.concatenate([q[:, ::-1], q + n * n]), np.concatenate([U, U + [.7, .3]])); a = np.cross(m.P[m.F[0, 1]] - m.P[m.F[0, 0]], m.P[m.F[0, 2]] - m.P[m.F[0, 0]]); m = m if a[2] > 0 else m.flip(); R0 = np.concatenate([np.stack([X * w / 2, Y * h / 2, X * 0], -1).reshape(-1, 3)] * 2) * slack
    ix, inv, F = weld(m.P, m.F); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; P = cloth(m.P[ix], F, rest=R0[ix], air=puff, vol=w * h * full * .52, it=it, wrinkle=.0006, seed=seed, bendk=.05)
    if chop: P[:, 1] -= chop * np.exp(-(P[:, 0] / (w * .16)) ** 2) * ss(0, h * .55, P[:, 1])
    m.P = P[inv]; return m
def rim(m, w, h, n, r=.0045, seg=6): # the piping round a pillow, following its edge
    k = n; g = m.P[:n * n].reshape(n, n, 3); p = np.concatenate([g[0, :-1], g[:-1, -1], g[-1, ::-1][:-1], g[::-1, 0][:-1]]); return tube(p, r, seg, closed=True, raw=True)
def outward(m): # every closed lump in a mesh faces out
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    ix, inv, F = weld(m.P, m.F, 2e-5); n = len(ix); g = coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)); _, lab = connected_components(g, False); fl = lab[F[:, 0]]; P = m.P[ix]; cnt = np.bincount(lab, minlength=lab.max() + 1); cen = np.stack([np.bincount(lab, P[:, k]) for k in range(3)], -1) / cnt[:, None]; Q = [P[F[:, k]] - cen[fl] for k in range(3)]; vol = np.bincount(fl, np.einsum('ij,ij->i', Q[0], np.cross(Q[1], Q[2])), minlength=len(cnt)); E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); el = np.concatenate([fl] * 3); key = E[:, 0].astype(np.int64) * n + E[:, 1]; u, iv, c = np.unique(key, return_inverse=True, return_counts=True); rim = np.bincount(el, (c[iv.ravel()] == 1), minlength=len(cnt)) / np.maximum(1, np.bincount(el, minlength=len(cnt))); bad = (vol < 0) & (rim < .06); f = bad[fl]; m.F = m.F.copy(); m.F[f] = m.F[f][:, ::-1]; return m
# ---- shade that the piece throws on itself
def shade(meshes, rays=72, far=.55, floor=True, seed=5):
    import trimesh
    V = np.concatenate([m.P for m in meshes]); o = 0; F = []
    for m in meshes: F.append(m.F + o); o += len(m.P)
    F = np.concatenate(F); 
    if floor: s = 3; b = len(V); V = np.concatenate([V, A([-s, -.001, -s], [s, -.001, -s], [s, -.001, s], [-s, -.001, s])]); F = np.concatenate([F, [[b, b + 2, b + 1], [b, b + 3, b + 2]]])
    T = trimesh.Trimesh(V, F, process=False); g = rng(seed); u = (np.arange(rays) + .5) / rays; ph = np.arange(rays) * 2.39996; r = np.sqrt(u); D = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - u)], -1); out = []
    for m in meshes:
        N = m.N; t = np.where(np.abs(N[:, 1:2]) < .9, [[0., 1, 0]], [[1., 0, 0]]); X = np.cross(t, N); X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-12; Y = np.cross(N, X); a = g.random(len(N)) * 6.283; ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; X, Y = X * ca + Y * sa, Y * ca - X * sa; W = (D[None, :, :1] * X[:, None] + D[None, :, 1:2] * Y[:, None] + D[None, :, 2:] * N[:, None]).reshape(-1, 3); O = (m.P + N * .0022)[:, None].repeat(rays, 1).reshape(-1, 3); loc, ir, _ = T.ray.intersects_location(O, W, multiple_hits=False); d = np.full(len(O), 9.); d[ir] = np.linalg.norm(loc - O[ir], axis=1); v = np.clip(d / far, 0, 1) ** .6; ao = v.reshape(-1, rays).mean(1)
        # points in one place share one shade; then a light smoothing over the triangles
        ix, inv, WF = weld(m.P, m.F); s = np.bincount(inv, ao) / np.bincount(inv); E = edges(WF); E = E[E[:, 0] != E[:, 1]]
        for _ in range(2): c = np.bincount(E.ravel(), minlength=len(s)) + 2.; s = (s * 2 + np.bincount(E[:, 0], s[E[:, 1]], len(s)) + np.bincount(E[:, 1], s[E[:, 0]], len(s))) / c
        out.append(s[inv])
    return out
