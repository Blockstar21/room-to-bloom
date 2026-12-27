# Makes assets/house/*.json: one pack for each room, one of shared fixtures, one of things to put in the rooms. python3 tools/bake_house.py [room|common|things|piece ...]
import sys, os, json, pickle, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bake_models as B, house as H; from multiprocessing import Pool
try: import things as TH
except ImportError: TH = None
HERE = os.path.dirname(os.path.abspath(__file__)); S = {k[3:]: v for k, v in vars(H).items() if k.startswith('do_') and v.__module__ == 'house' and k != 'do_fire'}
PACK = {'common': sorted(S)}; SRC = dict(S)
for r in H.R: SRC['r_' + r] = H.R[r]['shell']; PACK[r] = ['r_' + r] + [k for k in H.FX if k.startswith(r + '_')]
SRC.update(H.FX)
if TH: T = {k[3:]: v for k, v in vars(TH).items() if k.startswith('do_') and v.__module__ == 'things'}; SRC.update(T); PACK['things'] = sorted(T); B.WALL |= set(getattr(TH, 'NOFLOOR', []))
B.SRC = SRC; B.ROOM |= {k for k in SRC if k.startswith('r_') or k.split('_')[0] in H.R}; B.WALL |= {k for k in S if not k.startswith(('to_', 'tu_', 'range', 'fg_', 'wa_', 'tf_'))}
def f(k): return B.one(k)
if __name__ == '__main__':
    a = sys.argv[1:] or list(PACK); w = []; 
    for q in a: w += PACK.get(q, [q])
    with Pool(4) as p:
        for r in p.imap_unordered(f, w):
            if r[1] == 'FAILED': print(*r)
            elif os.environ.get('V'): print(*r)
    for pk in [p for p in PACK if any(q == p or q in PACK[p] for q in a)]:
        if not all(os.path.exists(f'{B.CACHE}/{k}.pkl') for k in PACK[pk]): print('not packed', pk, [k for k in PACK[pk] if not os.path.exists(f'{B.CACHE}/{k}.pkl')]); continue
        B.ALL = PACK[pk]; B.pack(); j = json.load(open(B.CACHE + '/models-full.json'))
        if pk in H.R: j['pieces']['r_' + pk].update(H.meta(pk))
        json.dump(j, open(f'{B.CACHE}/full_{pk}.json', 'w')); subprocess.run(['node', HERE + '/slim.mjs'] , env={**os.environ, 'FULL': f'{B.CACHE}/full_{pk}.json', 'OUTF': f'house/{pk}.json'})
