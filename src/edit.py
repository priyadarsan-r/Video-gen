"""Puts the rendered layers together: camera sway, moving messages, lightning, dust in the light, grain, captions, sound.
usage: edit.py out.mp4 [--scale 1] [--from 0 --to 60] [--stills t,t,t] [--share k/n | --join n]
With --share it only draws picture share k of n; --join n puts the shares together and adds the sound."""
import argparse, glob, json, math, os, subprocess, sys
from multiprocessing import Pool
import cv2, numpy as np, shutil
FF = shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()
A = argparse.ArgumentParser(); A.add_argument('out'); A.add_argument('--scale', type=float, default=1); A.add_argument('--from', dest='a', type=float, default=0); A.add_argument('--to', dest='b', type=float, default=60); A.add_argument('--stills'); A.add_argument('--share'); A.add_argument('--join', type=int); a = A.parse_args()
cv2.setNumThreads(1); W, H = int(1080 * a.scale) // 2 * 2, int(1920 * a.scale) // 2 * 2; FPS = 24; F, S = 'build/f', 'build/scr'
EP = json.load(open('episodes/ep01.json')); VO = json.load(open('build/voices.json')); QUAD = json.load(open('build/screen.json')) if not a.join else 0
SHOTS = [(0, 'cold'), (1.9, 'chat0'), (5, 's03'), (8.6, 'photo'), (12, 's05'), (15, 'hall1'), (19.8, 's07'), (25, 'latch'), (29, 'chat1'), (32, 's10'), (35, 's11'), (39, 'hall2'), (45, 'ring'), (47.2, 'call'), (52, 's15'), (55.2, 'lock'), (57.3, 'end')]
sm = lambda k: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, k)))
wob = lambda t, s=0: (math.sin(t * 1.1 + s) + .6 * math.sin(t * 2.3 + s * 2.1 + 1) + .35 * math.sin(t * 4.1 + s * 3.7 + 2)) / 1.95
C = {}
def img(p, size=None, alpha=False):
    k = (p, size)
    if k not in C:
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if im is None: raise SystemExit(f'missing {p}')
        if im.dtype == np.uint16: im = (im / 257).astype(np.uint8)
        im = im.astype(np.float32) / 255
        if im.shape[2] == 4 and alpha: im[..., :3] *= im[..., 3:]
        if im.shape[2] == 4 and not alpha: im = im[..., :3]
        while len(C) > 20: C.pop(next(iter(C)))     # oldest first; keeps each worker under about 1 GB
        C[k] = cv2.resize(im, size or (W, H), interpolation=cv2.INTER_CUBIC if im.shape[1] < W else cv2.INTER_AREA).clip(0, 1)
    return C[k]
NUM = {}
def moving(shot, t, alpha=False):
    """A rendered layer at any time: the two nearest frames, moved along the motion between them."""
    if shot not in NUM: NUM[shot] = sorted(int(os.path.basename(f)[:4]) for f in glob.glob(f'{F}/{shot}/????.png'))
    n = NUM[shot]; f = t * FPS; lo = max([i for i in n if i <= f + 1e-3] or [n[0]]); hi = min([i for i in n if i >= f - 1e-3] or [n[-1]]); P = lambda i: f'{F}/{shot}/{i:04d}.png'; A_ = img(P(lo), alpha=alpha)
    if lo == hi: return A_
    k = (f - lo) / (hi - lo); B = img(P(hi), alpha=alpha); q = ('flow', shot, lo, hi)
    if q not in C:
        g = [cv2.cvtColor((cv2.resize(x[..., :3], (324, 576), interpolation=cv2.INTER_AREA) ** .7 * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY) for x in (A_, B)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); C[q] = [cv2.resize(cv2.GaussianBlur(d.calc(g[i], g[1 - i], None), (0, 0), 1.5), (W, H)) * (W / 324) for i in (0, 1)]
    ab, ba = C[q]; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); w = lambda im, fl, m: cv2.remap(im, X - fl[..., 0] * m, Y - fl[..., 1] * m, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return w(A_, ab, k) * (1 - k) + w(B, ba, 1 - k) * k
def cam(im, z=1, x=0, y=0, r=0, at=(.5, .5)):
    """zoom about a point, then shift (fractions of the width) and roll (degrees)"""
    M = cv2.getRotationMatrix2D((at[0] * W, at[1] * H), r, z); M[0, 2] += x * W; M[1, 2] += y * W; return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def over(b, f): return b * (1 - f[..., 3:]) + f[..., :3]
def lay(b, p, o=1): return over(b, img(p, alpha=True) * o) if o > 0 else b
def screen(kind, u):
    """The hand and phone, with the live message warped on to the glass."""
    base = img(f'{F}/inhand/scr_{"call" if kind == "ring" else "chat"}.png'); dk = img(f'{F}/inhand/dark.png'); m = cv2.GaussianBlur(((img(f'{F}/inhand/white.png').min(axis=2) - .82) / .15).clip(0, 1), (0, 0), 1.0 * W / 1080)[..., None]
    f = int(u * FPS); at = EP['shots'][1 if kind == 'chat0' else 8].get('at', 0)
    while not os.path.exists(p := f'{S}/{kind}_{f:03d}.png'): f -= 1
    if kind != 'ring' and u > at + .36: p = sorted(glob.glob(f'{S}/{kind}_*.png'))[-1]
    ui = img(p, (840, 1787)); g = 1 if kind == 'ring' else .55 + .45 * sm((u - at) * 6)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [840, 0], [840, 1787], [0, 1787]]), np.float32([[x * W, (1 - y) * H] for x, y in QUAD])); ui = cv2.warpPerspective(cv2.GaussianBlur(ui, (0, 0), .45 / a.scale), M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    return (dk * (1 - g) + base * g) * (1 - m) + (ui * .93 + dk * .5) * m
def lockpatch(pl, t):
    v = sm((t - 1.4) / 1.8) * 11; i = int(min(v, 10)); fs = [img(f'{F}/s15_set/lock_{j:02d}.png') for j in (i, i + 1)]
    if 'pm' not in C: ys, xs = np.nonzero(fs[0].max(axis=2) > .08); e = max(3, int(24 * W / 1080)); q = np.zeros((H, W), np.float32); q[ys.min() + e:ys.max() - e, xs.min() + e:xs.max() - e] = 1; C['pm'] = cv2.GaussianBlur(q, (0, 0), e / 3)[..., None]
    m = C['pm']; return pl * (1 - m) + (fs[0] * (1 - (v - i)) + fs[1] * (v - i)) * m
def close(s, t, z0, z1, d, lift=0, at=(.5, .42)):
    z = z0 + (z1 - z0) * sm(t / d); x, y, r = .006 * wob(t * 1.3, 1), .007 * wob(t * 1.2, 4), .35 * wob(t, 7); pl = img(f'{F}/{s}_set/plate.png')
    if s == 's15': pl = lockpatch(pl, t)
    fl = 1 + .035 * wob(t * 7, 3); pl = pl * np.float32([1, fl, fl]); k = .7 if s != 's15' else 1   # the far wall moves less than the face
    return over(cam(pl, 1 + (z - 1) * k, x * k, y * k, r, at), cam(moving(s, t, True), z, x, y, r, at).clip(0, 1))
def shot(name, t, T):
    H_ = dict(x=.007 * wob(t * 1.2, 2), y=.008 * wob(t * 1.1, 5), r=.4 * wob(t * .9, 8))
    if name == 'cold': return close('s10', .92 + t, 1.0, 1.42, 3)     # opens on her fear, pushing in
    if name in ('chat0', 'chat1', 'ring'): at = {'chat0': .6, 'chat1': .35, 'ring': 0}[name]; bz = name == 'ring' or at < t < at + .35; return cam(screen(name, t), 1.05 + .06 * sm(t / 3), H_['x'] * 1.3 + (.003 * math.sin(t * 260) if bz else 0), H_['y'] * 1.3, H_['r'] * 1.5, (.47, .5))
    if name == 'photo':
        im = img(f'{F}/photo/photo.png')
        return cam(im ** 1.1 * .92 * (1 + .04 * wob(t * 7)), 1.04 + .12 * sm(t / 3.4), **H_, at=(.5, .42))
    if name == 'hall1': return cam(img(f'{F}/hallway/hall_feet.png') * (1 + .02 * wob(t * 6)), 1.04 + .07 * t / 4.8, **H_, at=(.5, .52))
    if name == 'hall2': k = sm((t - 1.6) / .6); return cam(img(f'{F}/hallway/hall_feet.png') * (1 - k) + img(f'{F}/hallway/hall_empty.png') * k, 1.10 + .30 * sm(t / 6), **H_, at=(.5, .60)) * (1 + .02 * wob(t * 6))
    if name in ('latch', 'lock'): return cam(moving(name, t), 1.04 + .05 * t / 4, **H_)
    if name == 'call':
        bg = cv2.GaussianBlur(moving('call_set', t), (0, 0), 5 * W / 1080); s = dict(x=.012 * wob(t * 1.6, 2), y=.014 * wob(t * 1.5, 5), r=.9 * wob(t * 1.1, 8)); im = over(cam(bg, 1.06, s['x'] * .6, s['y'] * .6, s['r']), cam(moving('call', t, True), 1.06, **s).clip(0, 1)); im = lay(im, f'{S}/ui_{min(6, int(t) + 1)}.png')
        q = 1.3 + abs((t * .55) % 3.0 - 1.5); q = min(q, 2.9); p = close('s10', q, 1.02, 1.02, 3); w, h, x, y = int(.25 * W), int(.25 * W * 1.42), int(.71 * W), int(.10 * H); p = cv2.resize(p[int(.08 * H):int(.08 * H) + int(W * 1.42)], (w, h), interpolation=cv2.INTER_AREA); m = np.zeros((h, w), np.uint8); r = int(.03 * W); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1); [cv2.circle(m, c, r, 255, -1, cv2.LINE_AA) for c in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1))]; m = (m / 255.)[..., None]; im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - m) + p * m; return im
    if name == 'end': m = EP['shots'][-1]['msgAt']; return lay(lay(lay(np.zeros((H, W, 3), np.float32), f'{S}/end_a.png', sm(t / .3)), f'{S}/end_b.png', sm((t - m) / .15)), f'{S}/end_c.png', sm((t - m - .35) / .25))
    z = dict(s03=(1.03, 1.13, 3.6), s05=(1.04, 1.10, 3), s07=(1.03, 1.10, 5.2), s10=(1.03, 1.15, 3), s11=(1.03, 1.10, 4), s15=(1.03, 1.08, 3.2))[name]; return close(name, t, *z)
R = np.random.default_rng(5); DU = R.random((70, 6)); GR = [cv2.GaussianBlur(R.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * 1.7 for _ in range(6)]
VX, VY = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32)); VG = (1 - .26 * (VX ** 2 * .6 + VY ** 2 * .7).clip(0, 1.3) ** 1.4)[..., None]
def finish(im, name, t, T):
    if name != 'end':
        sml = cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA); gl = cv2.resize(cv2.GaussianBlur((sml - .5).clip(0, 1), (0, 0), W / 8 * .03), (W, H)); im = im + gl * .35     # light spreading in the hazy air
        if name not in ('chat0', 'chat1', 'ring', 'call'):   # dust, seen only where light passes
            lit = cv2.resize(cv2.GaussianBlur(sml, (0, 0), W / 8 * .10), (W, H)); D = np.zeros((H, W), np.float32)
            for x, y, z, p, q, b in DU:
                sp = .4 + z; X = (x + .012 * T * (q - .5) * 2 + .02 * math.sin(T * .5 * sp + p * 6.3)) % 1 * W; Y = (y - .010 * T * sp + .012 * math.sin(T * .7 + q * 6.3)) % 1 * H; r = (.8 + 5.5 * z ** 3) * W / 1080; o = (.35 + .65 * b) / (1 + z * z * 5) * (.6 + .4 * math.sin(T * 1.4 * sp + p * 20)); cv2.circle(D, (int(X * 16), int(Y * 16)), int(r * 16), float(o), -1, cv2.LINE_AA, 4)
            im = im + cv2.GaussianBlur(D, (0, 0), 1.1 * W / 1080)[..., None] * (lit * 1.5 + .015).clip(0, .6)
        for f in EP['flashes']:
            if 0 <= T - f < .35: k = math.exp(-(T - f) * 11); im = im * (1 + 1.5 * k * np.float32([1.25, 1, .8])) + .035 * k
        for e in EP['sfx']:
            if e['name'] == 'hit' and 0 <= T - e['t'] < .3: k = math.exp(-(T - e['t']) * 13); im = cam(im, 1 + .035 * k, .006 * k * math.sin(T * 90))
        im = im * VG
        im = im + (GR[int(T * FPS) % 6] * .014 * (1.1 - im.mean(axis=2).clip(0, 1)))[..., None]
    im = im.clip(0, 1)
    if T < 1.9: im = lay(im, f'{S}/title.png', sm((1.9 - T) * 6))
    for i, h in enumerate(EP['hooks']):
        if h['t'] <= T < h['t'] + h['d']: u = T - h['t']; im = lay(im, f'{S}/hook_{i}.png', (1 if h['t'] == 0 else sm(u * 8)) * sm((h['d'] - u) * 8))
    for l in EP['lines']:
        if l['t'] - .05 <= T <= l['t'] + VO[l['id']]['spoken'] + .3 and T < next((s for s, _ in SHOTS if s > l['t'] and s >= l['t'] + VO[l['id']]['spoken']), 99): im = lay(im, f'{S}/cap_{l["id"]}.png')
    return (im.clip(0, 1) * 255 + .5).astype(np.uint8)
def frame(i): T = i / FPS; s, n = [x for x in SHOTS if x[0] <= T + 1e-6][-1]; return finish(shot(n, T - s, T), n, T - s, T)
def part(j):
    n, i0, i1 = j; o = f'{a.out}.part{n:02d}.mp4'; p = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'faster', '-crf', '22', '-maxrate', '5M', '-bufsize', '8M', '-profile:v', 'high', '-level', '4.1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-threads', '1', o], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); assert p.wait() == 0; return o
if __name__ == '__main__':
    if a.stills:
        for t in a.stills.split(','): cv2.imwrite(f'{a.out}_{float(t):05.2f}.jpg', frame(round(float(t) * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 90])
        sys.exit()
    i0, i1 = round(a.a * FPS), round(a.b * FPS); n = max(1, os.cpu_count() or 1); piece = lambda k: f'{a.out}.share{k}.mp4'; ls = a.out + '.txt'
    def join(parts, out, extra): open(ls, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts)); subprocess.run([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', ls, *extra, out], check=True); [os.remove(p) for p in [*parts, ls]]
    sound = ['-ss', str(a.a), '-to', str(a.b), '-i', 'build/audio.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart']
    if a.join: join([piece(k) for k in range(1, a.join + 1)], a.out, sound); sys.exit()
    if a.share: k, m = map(int, a.share.split('/')); i0, i1 = (round(i0 + (i1 - i0) * q / m) for q in (k - 1, k))
    cut = np.linspace(i0, i1, n * 3 + 1).round().astype(int)
    with Pool(n) as P: parts = P.map(part, [(int(cut[0]) * 100 + k, cut[k], cut[k + 1]) for k in range(n * 3)], 1)
    join(parts, piece(k), ['-c', 'copy']) if a.share else join(parts, a.out, sound)
