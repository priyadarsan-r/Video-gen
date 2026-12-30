"""Render jobs that are not finished yet, one per line: "<threads> <shots.py arguments>".
usage: jobs.py k n   prints share k of n.  Shares are balanced by the measured cost of each job (processor seconds)."""
import os, sys
FPS, STEP = 24, 2     # every second frame is drawn (12 a second); the edit makes the ones between
W, S = 648, 8         # width and samples of the acting layers
J = []
def add(cost, threads, args, last):
    if not all(os.path.exists(f'build/f/{q}.png') for q in last): J.append((cost, threads, args))
def still(k, out, last, cost, extra=''): add(cost, 4, f'{k} build/f/{out} --w 720 --n 16 {extra}'.strip(), [f'{out}/{last}'])
def frames(k, out, dur, cost, chunk, opts, step=STEP, only=None):
    fr = only or list(range(0, round(dur * FPS), step))
    for i in range(0, len(fr), chunk): q = fr[i:i + chunk]; add(12 + cost * len(q), 1, f'{k} build/f/{out} {q[0]} {q[-1] + 1} {q[1] - q[0] if len(q) > 1 else 1} {opts}', [f'{out}/{f:04d}' for f in q])
still('photo', 'photo', 'photo', 330); still('table', 'table', 'table_1', 560); still('inhand', 'inhand', 'white', 430)
for k, c in dict(feet=480, empty=370).items(): still('hallway', 'hallway', f'hall_{k}', c, f'--layer {k}')
for k, c in dict(s03=230, s05=290, s07=460, s10=480, s11=440, s15=390).items(): still(k, k + '_set', 'lock_11' if k == 's15' else 'plate', c, '--layer set')
o, few = f'--w {W} --n {S}', f'--w {W} --n 2'     # the lock is still and plain, so two samples are enough
for k, d, c in (('s03', 3.6, 20), ('s05', 3.0, 24), ('s07', 5.2, 18), ('s10', 3.0, 27), ('s11', 4.0, 21), ('s15', 3.2, 15)): frames(k, k, d, c, 3, o)
frames('call', 'call', 4.8, 19, 3, o); frames('latch', 'latch', 4.0, 24, 3, few); frames('latch', 'latch', 0, 34, 2, few, only=[83, 85, 87, 89]); frames('lock', 'lock', 2.1, 25, 3, few)
frames('call', 'call_set', 4.8, 12, 5, '--w 324 --n 8 --layer set', 4)
if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2]); share = [[[0] * 4, []] for _ in range(n)]     # each machine has four workers
    for c, t, args in sorted(J, key=lambda j: (-j[1], -j[0])):
        s = min(share, key=lambda s: min(s[0])); s[1].append((c, t, args))
        if t == 4: s[0] = [w + c / 4 for w in s[0]]
        else: s[0][s[0].index(min(s[0]))] += c
    if '-v' in sys.argv: print([round(max(s[0])) for s in share], file=sys.stderr)
    for c, t, args in share[k - 1][1]: print(t, args)
