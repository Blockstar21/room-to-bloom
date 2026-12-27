# Makes assets/models.json. python3 tools/bake_models.py [piece ...] remakes those (or all), then packs everything.
import sys, os, json, base64, pickle, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pieces as W, rooms as RM; from shape import normals, shade, M, outward; from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.environ.get('CACHE', os.path.expanduser('~/rtb-cache')); os.makedirs(CACHE, exist_ok=True)
SRC = {k[3:]: v for m in (W, RM) for k, v in vars(m).items() if k.startswith('do_') and k != 'do_pears'}; ALL = list(SRC); ROOM = {'cottage', 'studio'}
WALL = {'art_wide', 'art_tall', 'art_small', 'mirror', 'shelf', 'sconce', 'pendant', 'old_lamp', 'pillow', 'lumbar', 'throw', 'curtain', 'sheer'}
def one(k):
    try: return one_(k)
    except Exception as e: import traceback; return k, 'FAILED', traceback.format_exc()[-700:]
def one_(k):
    t = time.time(); d = SRC[k](); P = {s: m for s, m in d['parts'].items() if m is not None}; ms = list(P.values())
    for s, m in P.items():
        if s not in ('leaf', 'petal', 'shade', 'sheer', 'glass', 'breast', 'brick', 'paper', 'art', 'mirror', 'trim', 'aswall', 'aswalls', 'sash', 'dark', 'cloth_', 'tile', 'mulch') and not (k in ROOM) and not getattr(m, 'asis', 0): outward(m)
    for m in ms: m.N = normals(m, .75)
    ao = shade([m for m in ms], floor=k not in WALL and k not in ROOM, far=.25 if k in ROOM else .55, rays=48 if sum(len(m.P) for m in ms) > 25000 else 72); out = {s: dict(P=m.P, N=m.N, U=m.U, C=m.C, F=m.F, A=np.ones(len(a)) if s in ('paper', 'art', 'glass', 'mirror', 'flame', 'bulb') else a) for (s, m), a in zip(P.items(), ao)}; d['parts'] = out; pickle.dump(d, open(f'{CACHE}/{k}.pkl', 'wb')); return k, sum(len(m.F) for m in ms), sum(len(m.P) for m in ms), round(time.time() - t, 1)
def pack():
    buf = bytearray(); idx = {}
    def put(a): 
        while len(buf) % 4: buf.append(0)
        o = len(buf); buf.extend(a.tobytes()); return o
    for k in ALL:
        d = pickle.load(open(f'{CACHE}/{k}.pkl', 'rb')); e = {'box': [[round(float(v), 3) for v in b] for b in d.get('box', [])], 'parts': {}}
        for q in ('top', 'lamp', 'size', 'dim', 'open', 'doors', 'solid', 'hang'): 
            if q in d: e[q] = d[q]
        allP = np.concatenate([p['P'] for p in d['parts'].values()]); e['lo'] = allP.min(0).round(4).tolist(); e['hi'] = allP.max(0).round(4).tolist()
        for s, p in d['parts'].items():
            key = np.concatenate([np.round(p['P'], 5), np.round(p['N'], 2), np.round(p['U'], 4)] + ([np.round(p['C'], 2)] if p['C'] is not None else []), 1); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); F = inv[p['F']]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; P, N, U, Ao = p['P'][ix], p['N'][ix], p['U'][ix], p['A'][ix]; lo, hi = P.min(0), P.max(0); ul, uh = U.min(0), U.max(0); q = {'n': len(P), 'lo': lo.round(6).tolist(), 'd': (hi - lo).round(6).tolist(), 'ul': ul.round(5).tolist(), 'ud': (uh - ul).round(5).tolist()}; q['p'] = put(np.round((P - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype(np.uint16)); q['u'] = put(np.round((U - ul) / np.maximum(uh - ul, 1e-9) * 65535).astype(np.uint16)); n4 = np.concatenate([np.round(N * 127), np.round(np.clip(Ao, 0, 1)[:, None] * 254 - 127)], 1).astype(np.int8); q['a'] = put(n4)
            if p['C'] is not None: q['c'] = put(np.concatenate([np.round(np.clip(p['C'][ix], 0, 1) * 255), np.full((len(ix), 1), 255)], 1).astype(np.uint8))
            q['m'] = int(F.size); q['i'] = put(F.astype(np.uint16 if len(P) < 65536 else np.uint32)); q['w'] = 2 if len(P) < 65536 else 4; e['parts'][s] = q
        idx[k] = e
    # the numbers go in as text pieces of a megabyte or so, so any web host will serve them
    json.dump({'pieces': idx, 'data': base64.b64encode(bytes(buf)).decode()}, open(CACHE + '/models-full.json', 'w'), separators=(',', ':')); print('packed', len(idx), 'pieces', os.path.getsize(CACHE + '/models-full.json') // 1024, 'KB', sum(sum(q['m'] for q in e['parts'].values()) // 3 for e in idx.values()), 'triangles')
if __name__ == '__main__':
    w = [a for a in sys.argv[1:]] or ALL
    with Pool(4) as p:
        for r in p.imap_unordered(one, w): print(*r)
    if all(os.path.exists(f'{CACHE}/{k}.pkl') for k in ALL): pack()
    import subprocess; subprocess.run(['node', HERE + '/slim.mjs'], env={**os.environ, 'FULL': CACHE + '/models-full.json'})
