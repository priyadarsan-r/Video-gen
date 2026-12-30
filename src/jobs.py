"""Render jobs that are not finished yet, one per line: "<threads> <shots.py arguments>".
usage: jobs.py k n   prints share k of n.  Shares are balanced by the measured cost of each job (processor seconds)."""
import os, sys
FPS, STEP = 24, 2     # every second frame is drawn (12 a second); the edit makes the ones between
W, S = 648, 5         # width and samples of the acting layers
J = []
def add(cost, threads, args, last):
    if not all(os.path.exists(f'build/f/{q}.png') for q in last): J.append((cost, threads, args))
def still(k, out, last, cost, extra=''): add(cost, 4, f'{k} build/f/{out} --w 720 --n 20 {extra}'.strip(), [f'{out}/{last}'])
def frames(k, out, dur, cost, chunk, opts, step=STEP, only=None):
    fr = only or list(range(0, round(dur * FPS), step))
    for i in range(0, len(fr), chunk): q = fr[i:i + chunk]; add(12 + cost * len(q), 1, f'{k} build/f/{out} {q[0]} {q[-1] + 1} {q[1] - q[0] if len(q) > 1 else 1} {opts}', [f'{out}/{f:04d}' for f in q])
still('photo', 'photo', 'photo', 120); still('table', 'table', 'table_1', 200); still('inhand', 'inhand', 'white', 200)
for k in ('feet', 'empty'): still('hallway', 'hallway', f'hall_{k}', 330, f'--layer {k}')
for k in ('s03', 's05', 's07', 's10', 's11', 's15'): still(k, k + '_set', 'lock_11' if k == 's15' else 'plate', 260 if k == 's15' else 130, '--layer set')
o = f'--w {W} --n {S}'
for k, d in dict(s03=3.6, s05=3.0, s07=5.2, s10=3.0, s11=4.0, s15=3.2).items(): frames(k, k, d, 15, 6, o)
frames('call', 'call', 4.8, 13, 7, o); frames('latch', 'latch', 4.0, 32, 4, o); frames('latch', 'latch', 0, 32, 4, o, only=[83, 85, 87, 89]); frames('lock', 'lock', 2.1, 30, 4, o)
frames('call', 'call_set', 4.8, 3, 15, '--w 324 --n 8 --layer set', 4)
if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2]); share = [[0, []] for _ in range(n)]
    for j in sorted(J, key=lambda j: -j[0]): s = min(share, key=lambda s: s[0]); s[0] += j[0]; s[1].append(j)
    for c, t, args in sorted(share[k - 1][1], key=lambda j: (-j[1], -j[0])): print(t, args)
