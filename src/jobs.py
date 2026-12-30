"""Render jobs that are not finished yet, one command per line. Rough pass first (6 fps), then the frames between (12 fps)."""
import os
W, S = 648, 12
LAST = dict(table='table_1', photo='photo', hallway='hall_empty', inhand='white', s15_set='lock_11')   # the file each still job writes last
def q(shot, out, rest, frames=None):
    want = [f'{f:04d}' for f in range(*frames)] if frames else [LAST.get(out, 'plate')]
    if not all(os.path.exists(f'build/f/{out}/{w}.png') for w in want): print(shot, f'build/f/{out}', *(frames or ()), *rest.split())
def layer(k, a, b, c): q(k, k, f'--w {W} --n {S}', (a, b, c))
if __name__ == '__main__':
    for k in ('table', 'photo', 'hallway', 'inhand'): q(k, k, '--w 864 --n 32')
    for k in ('s03', 's05', 's07', 's10', 's11', 's15'): q(k, k + '_set', '--w 864 --n 32 --layer set')
    D = dict(s03=3.6, s05=3.0, s07=5.2, s10=3.0, s11=4.0, s15=3.2, latch=4.0, lock=2.1, call=4.8)
    layer('latch', 83, 87, 2); layer('latch', 87, 91, 2)   # the hand snaps back here: every frame is needed
    for off in (0, 2):
        for k, d in D.items():
            n = round(d * 24)
            for a in range(0, n, 48): layer(k, a + off, min(a + 48, n), 4)
        q('call', 'call_set', '--w 324 --n 10 --layer set', (off, 115, 4))
