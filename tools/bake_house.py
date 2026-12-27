# Makes assets/house/*.json: one pack for each room, one of shared fixtures, one of things to put in the rooms. python3 tools/bake_house.py [room|common|things|piece ...]
import sys, os, json, pickle, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bake_models as B, house as H; from multiprocessing import Pool
try: import things as TH
except ImportError: TH = None
HERE = os.path.dirname(os.path.abspath(__file__)); S = {k[3:]: v for k, v in vars(H).items() if k.startswith('do_') and v.__module__ == 'house' and k != 'do_fire'}
PACK = {'common': sorted(S)}; SRC = dict(S)
for r in H.R:
    if 'shell' in H.R[r]: SRC['r_' + r] = H.R[r]['shell']
    PACK[r] = (['r_' + r] if 'shell' in H.R[r] else []) + [k for k in H.FX if k.startswith(r + '_')]
PACK['shell'] = [k for k in H.FX if k.startswith('shell_')]
open(HERE + '/../js/base.js', 'w').write('// The house as it was first built, and the windows to choose from. Written by tools/bake_house.py\nexport const BASE = ' + json.dumps(H.base(), separators=(',', ':')) + ';\n')
SRC.update(H.FX)
if TH: T = {k[3:]: v for k, v in vars(TH).items() if k.startswith('do_') and v.__module__ == 'things'}; SRC.update(T); PACK.update(TH.PACKS); assert sorted(sum(TH.PACKS.values(), [])) == sorted(T), set(sum(TH.PACKS.values(), [])) ^ set(T); open(HERE + '/../js/packs.js', 'w').write('// Which file holds which shape. Written by tools/bake_house.py\nexport const PACK = ' + json.dumps({p: k for k, v in TH.PACKS.items() for p in v}, separators=(',', ':')) + ';\n'); B.WALL |= set(getattr(TH, 'NOFLOOR', []))
B.SRC = SRC; B.ROOM |= {k for k in SRC if k.startswith('r_') or k.split('_')[0] in [*H.R, 'shell']}; B.WALL |= {k for k in S if not k.startswith(('to_', 'tu_', 'range', 'fg_', 'wa_', 'tf_'))}
def f(k): return B.one(k)
FLAT = ('wood', 'front', 'sash', 'trim', 'enamel', 'ceramic', 'skin', 'body', 'slat')
def open_faces(k): # wide flat faces keep their full light; only their edges stay in shade (a dark corner would smear across the whole panel)
    n = f'{B.CACHE}/{k}.pkl'; d = pickle.load(open(n, 'rb')); hit = False
    for s_, p in d['parts'].items():
        if s_ not in FLAT: continue
        a, b, c = (p['P'][p['F'][:, i]] for i in range(3)); cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1) / 2; fn = cr / (ar[:, None] * 2 + 1e-12); even = np.stack([(p['N'][p['F'][:, i]] * fn).sum(1) for i in range(3)], 1).min(1) > .992; q = np.zeros(len(p['P']), bool); q[p['F'][(ar > (.0003 if s_ in ('front', 'wood', 'trim') and k.split('_')[0] in [*H.R, 'shell'] else .0010)) & (even if s_ in ('ceramic', 'skin', 'enamel') else True)].ravel()] = True; lo = .92; A = np.where(q, np.maximum(p['A'], lo), p['A'])
        if s_ == 'sash': A = np.maximum(A, .62)
        if (A != p['A']).any(): p['A'] = A; hit = True
    if hit: pickle.dump(d, open(n, 'wb'))
if __name__ == '__main__':
    a = sys.argv[1:] or list(PACK); w = []; a = sum([list(TH.PACKS) if q == 'things' else [q] for q in a], [])
    
    for q in a: w += PACK.get(q, [q])
    if os.environ.get('PACKONLY'): w = []
    with Pool(4) as p:
        for r in p.imap_unordered(f, w):
            if r[1] == 'FAILED': print(*r)
            elif os.environ.get('V'): print(*r)
    for pk in [p for p in PACK if any(q == p or q in PACK[p] for q in a)]:
        if not all(os.path.exists(f'{B.CACHE}/{k}.pkl') for k in PACK[pk]): print('not packed', pk, [k for k in PACK[pk] if not os.path.exists(f'{B.CACHE}/{k}.pkl')]); continue
        [open_faces(k) for k in PACK[pk]]; B.ALL = PACK[pk]; B.pack(); j = json.load(open(B.CACHE + '/models-full.json'))
        json.dump(j, open(f'{B.CACHE}/full_{pk}.json', 'w')); subprocess.run(['node', HERE + '/slim.mjs'] , env={**os.environ, 'FULL': f'{B.CACHE}/full_{pk}.json', 'OUTF': f'house/{pk}.json'})
