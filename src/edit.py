"""Puts the rendered layers together: camera sway, moving messages, lightning, dust in the light, grain, captions, sound.
usage: edit.py out.mp4 [--scale 1] [--from 0 --to 60] [--stills t,t,t] [--share k/n | --join n]
With --share it only draws picture share k of n; --join n puts the shares together and adds the sound."""
import argparse, glob, json, math, os, subprocess, sys
from multiprocessing import Pool
import cv2, numpy as np, shutil
FF = shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()
A = argparse.ArgumentParser(); A.add_argument('out'); A.add_argument('--scale', type=float, default=1); A.add_argument('--from', dest='a', type=float, default=0); A.add_argument('--to', dest='b', type=float, default=0); A.add_argument('--stills'); A.add_argument('--share'); A.add_argument('--join', type=int); a = A.parse_args()
cv2.setNumThreads(1); W, H = int(1080 * a.scale) // 2 * 2, int(1920 * a.scale) // 2 * 2; FPS = 24; F, S = 'build/f', 'build/scr'
EP = json.load(open('episodes/ep01.json')); VO = json.load(open('build/voices.json')); ROOMS = 'assets/rooms'
SH = {x['id']: x for x in EP['shots']}; SHOTS = [(x['start'], x['id']) for x in EP['shots']]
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
INFO = {}
def acted(shot, t):
    """The drawing of a shot at any time, set into the light of the room, and where its camera was."""
    d = f'build/a/{shot}'
    if shot not in INFO: INFO[shot] = {int(k): v for f in glob.glob(f'{d}/info_*.json') for k, v in json.load(open(f)).items()}
    f = min(max(int(t * FPS + 1e-3), 0), max(INFO[shot])); return light(img(f'{d}/{f:04d}.png', alpha=True), shot), INFO[shot][f]
def paint(p):
    """Turns a rendered room into a painted anime background: flat brush patches, clean edges, richer colour."""
    k = ('paint', p)
    if k not in C:
        im = (img(p)[..., :3] * 255).astype(np.uint8); s = cv2.resize(im, (540, 960), interpolation=cv2.INTER_AREA); s = cv2.pyrMeanShiftFiltering(s, 9, 16); s = cv2.edgePreservingFilter(s, flags=1, sigma_s=22, sigma_r=.28); im = cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC); h = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2HSV); h[..., 1] = (h[..., 1] * 1.12).clip(0, 1); h[..., 2] = (h[..., 2] ** .86 * 1.06).clip(0, 1); C[k] = cv2.cvtColor(h, cv2.COLOR_HSV2BGR).clip(0, 1)
    return C[k]
#            tint of the scene (b, g, r)      light on the edge (b, g, r)     its side
WARM, COOL, DAY = ((1.03, 1.03, 1.06), (.35, .62, 1.0), 1), ((1.06, .98, .95), (1.0, .72, .45), 1), ((1.0, .99, .98), (1.0, .95, .85), 1)
MOOD = dict(m1=COOL, m2=COOL, chat0=COOL, call=DAY, call2=DAY, hall1=((.80, .82, .95), (.30, .60, 1.0), -1), hall2=((.72, .74, .86), (.30, .55, 1.0), -1))
GLOOM = dict(cold=(.20, .60), m5=(.16, .56), m7=(.16, .52), m11=(.12, .62))
def light(f, shot):
    """Sets the drawing into the scene: colour of the room, darker towards the bottom, a bright line on one side."""
    k = ('light', shot, id(f)); t, r, sd = MOOD.get(shot, WARM); a = f[..., 3]; g = np.linspace(1.03, .88 if shot[:4] != 'call' else .95, H, dtype=np.float32)[:, None, None]; c = f[..., :3] * np.float32(t) * g; d = int(9 * W / 1080); sh = cv2.warpAffine(a, np.float32([[1, 0, -sd * d], [0, 1, d * .5]]), (W, H)); rim = cv2.GaussianBlur((a - sh).clip(0, 1), (0, 0), 1.4 * W / 1080)[..., None] * a[..., None]; 
    if shot in GLOOM: y0, y1 = GLOOM[shot]; q = 1 - ((np.arange(H, dtype=np.float32) / H - y0) / (y1 - y0)).clip(0, 1)[:, None, None]; c = c * (1 - q * np.float32([.10, .24, .30]))     # the blue shadow of dread over her forehead
    return np.dstack([(c + rim * np.float32(r) * .55).clip(0, 1), a])
def cam(im, z=1, x=0, y=0, r=0, at=(.5, .5)):
    """zoom about a point, then shift (fractions of the width) and roll (degrees)"""
    M = cv2.getRotationMatrix2D((at[0] * W, at[1] * H), r, z); M[0, 2] += x * W; M[1, 2] += y * W; return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def over(b, f): return b * (1 - f[..., 3:]) + f[..., :3]
def lay(b, p, o=1): return over(b, img(p, alpha=True) * o) if o > 0 else b
def screen(kind, t):
    """Her hand and phone, with the live message on the glass."""
    f, q = acted(kind, t); g = int(t * FPS); at = SH[kind].get('at', 0); bg = room('m1' if kind == 'chat0' else 'm5', q['cam'], t, 1.5, 9) * .55
    if kind != 'ring' and t > at + .36: p = sorted(glob.glob(f'{S}/{kind}_*.png'))[-1]
    else:
        while not os.path.exists(p := f'{S}/{kind}_{g:03d}.png'): g -= 1
    ui = img(p, (840, 1787)); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [840, 0], [840, 1787], [0, 1787]]), np.float32([[x * W, y * H] for x, y in q['quad']])); u = cv2.warpPerspective(cv2.GaussianBlur(ui, (0, 0), .5 / a.scale), M, (W, H), flags=cv2.INTER_AREA); m = np.zeros((H, W), np.float32); r = 56; mk = np.zeros((1787, 840), np.float32); cv2.rectangle(mk, (r, 0), (840 - r, 1787), 1, -1); cv2.rectangle(mk, (0, r), (840, 1787 - r), 1, -1); [cv2.circle(mk, c, r, 1, -1, cv2.LINE_AA) for c in ((r, r), (839 - r, r), (r, 1786 - r), (839 - r, 1786 - r))]; m = cv2.warpPerspective(mk, M, (W, H), flags=cv2.INTER_AREA)[..., None]
    gl = cv2.resize(cv2.GaussianBlur(cv2.resize(m[..., 0], (W // 8, H // 8)), (0, 0), W / 8 * .09), (W, H))[..., None]; im = over(bg + gl * np.float32([.30, .20, .10]), f); return im * (1 - m) + u * m
def room(shot, c, t, z0=1.12, soft=0):
    """The painted room behind the actor. It follows the camera of the drawing, but moves less because it is farther away."""
    s = SH[shot].get('set', 's10'); k = ('room', s, soft); 
    if k not in C: p = paint(f'{ROOMS}/{s}/plate.png') * (1.35 if s in ('s07', 's10', 's11') else 1.1); C[k] = cv2.GaussianBlur(p, (0, 0), soft * W / 1080) if soft else p
    pl = C[k]
    if s == 's15' and shot == 'm10': pl = lockpatch(pl, t)
    if s in ('s03', 's05'): pl = rain(pl, t)
    fl = 1 + .045 * wob(t * 7, 3); D, yw, r, tx = c; return cam(pl * np.float32([1, fl, fl]), z0 * (1 + .30 * (2.0 / max(D, .8) - 1)) if not soft else z0, .0035 * yw + .006 * wob(t * 1.3, 1), .007 * wob(t * 1.2, 4), r, (.5, .42))
RN = np.random.default_rng(9).random((90, 4))
def rain(pl, t):
    m = np.zeros((H, W), np.float32)
    for x, y, v, l in RN: Y = (y + t * (1.5 + v)) % 1.15 - .1; X = .47 + x * .55 - .03 * Y; cv2.line(m, (int(X * W), int(Y * H)), (int((X - .004) * W), int((Y + .03 + .04 * l) * H)), .28 + .3 * v, max(1, int((1 + 2 * l) * W / 1080)), cv2.LINE_AA)
    m[int(.80 * H):] = 0; return pl + cv2.GaussianBlur(m, (0, 0), 1.2 * W / 1080)[..., None] * np.float32([.55, .48, .42])
def lockpatch(pl, t):
    v = sm((t - .9) / 1.7) * 11; i = int(min(v, 10)); fs = [img(f'{ROOMS}/s15/lock_{j:02d}.png') for j in (i, i + 1)]
    if 'pm' not in C: ys, xs = np.nonzero(fs[0].max(axis=2) > .08); e = max(3, int(24 * W / 1080)); q = np.zeros((H, W), np.float32); q[ys.min() + e:ys.max() - e, xs.min() + e:xs.max() - e] = 1; C['pm'] = cv2.GaussianBlur(q, (0, 0), e / 3)[..., None]
    m = C['pm']; return pl * (1 - m) + (fs[0] * (1 - (v - i)) + fs[1] * (v - i)) * m
FOCUS = dict(cold=(.35, 9), m1=(.75, 1.25), m5=(.45, 1.5), m7=(.05, .5), call2=(.1, 9), m10=(1.9, 2.6), m11=(0, 9))
def focus(im, t, dark):
    """Anime focus lines: thin wedges rushing in from the edges, redrawn every other frame."""
    n = int(t * FPS) // 2 % 5
    if ('fl', n) not in C:
        g = np.random.default_rng(40 + n); m = np.zeros((H, W), np.float32); c = np.array([.5 * W, .42 * H])
        for th in np.sort(g.random(110)) * 2 * math.pi: u = np.array([math.cos(th), math.sin(th)]); nn = np.array([-u[1], u[0]]); r0 = (.50 + .22 * g.random()) * W * (1 + .45 * abs(u[1])); w_ = (.004 + .012 * g.random()) * W; P = np.array([c + u * r0, c + u * 1.5 * H + nn * w_ * 3, c + u * 1.5 * H - nn * w_ * 3]); cv2.fillPoly(m, [(P * 16).astype(np.int32)], 1, cv2.LINE_AA, 4)
        C['fl', n] = m[..., None] * .62
    return im * (1 - C['fl', n]) + C['fl', n] * (np.float32([.10, .05, .07]) if dark else 1)
def shot(name, t, T):
    s = SH[name]; ty = s['type']; H_ = dict(x=.007 * wob(t * 1.2, 2), y=.008 * wob(t * 1.1, 5), r=.5 * wob(t * .9, 8))
    if ty in ('chat', 'ringing'): at = s.get('at', 0); bz = ty == 'ringing' or at < t < at + .35; return cam(screen(name, t), 1.22, H_['x'] + (.004 * math.sin(t * 260) if bz else 0), H_['y'], H_['r'], (.47, .5))
    if ty == 'photo': im = paint(f'{ROOMS}/photo.png'); return cam(im ** 1.1 * .92 * (1 + .06 * wob(t * 7)), 1.04 + .22 * sm(t / 1.5), H_['x'], H_['y'], -2 + 3 * t / 1.5, (.5, .42))
    if ty == 'hall':
        k = sm((t - s['dark']) / .35) if 'dark' in s else 0; A_, B_ = paint(f'{ROOMS}/hall_feet.png'), paint(f'{ROOMS}/hall_empty.png'); f, _ = acted(name, t); z = 1.04 + (.22 * t / 1.9 if 'dark' not in s else .30 * sm(t / 4)); im = cam((A_ * (1 - k) + B_ * k) * (1.12 + .05 * wob(t * 6)), z + .20, H_['x'] - .13, H_['y'], H_['r'], (.5, .62)); return over(im, f)
    if ty == 'latch': f, _ = acted(name, t); j = max(0, 1 - abs(t - 1.62) * 6) * .012; im = cam(paint(f'{ROOMS}/latch.png'), 1.06 + .06 * t, H_['x'] + j, H_['y'], H_['r'], (.41, .48)); return over(im, f)
    if ty == 'lock': n = sorted(glob.glob(f'{ROOMS}/lock/*.png')); return cam(paint(n[min(len(n) - 1, int(t / 1.75 * len(n)))]), 1.04 + .30 * sm(t / 1.8), H_['x'], H_['y'], H_['r'] * 2 + 2 * t, (.5, .5))
    if ty in ('call', 'call2'):
        f, q = acted(name, t); n = sorted(glob.glob(f'{ROOMS}/airport/*.png')); g = (t + (4 if ty == 'call2' else 0)) * 6; g = g % (2 * len(n) - 2); g = min(g, 2 * len(n) - 2 - g); i = int(min(g, len(n) - 2)); bg = img(n[i]) * (1 - g + i) + img(n[i + 1]) * (g - i); bg = cv2.GaussianBlur(cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), .9 * W / 1080); bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC); w_ = dict(x=.014 * wob(t * 1.9, 2), y=.016 * wob(t * 1.7, 5), r=1.4 * wob(t * 1.3, 8)); im = over(cam(bg, 1.15, w_['x'] * .6, w_['y'] * .6, w_['r'] + q['cam'][2]), cam(f, 1.05, **w_).clip(0, 1)); im = focus(im, t, 0) if name in FOCUS and t > FOCUS[name][0] else im; im = lay(im, f'{S}/ui_{min(6, int(T - SH["call"]["start"]) + 1)}.png' if ty == 'call' else f'{S}/ui_6.png')
        f, q = acted('inset', t) if ty == 'call' else acted('m9', 1.0 + t); p = over(room('m9', q['cam'], t), f); w, h, x, y = int(.27 * W), int(.27 * W * 1.42), int(.69 * W), int(.10 * H); y0 = int(.10 * H); p = cv2.resize(p[y0:y0 + int(W * 1.42)], (w, h), interpolation=cv2.INTER_AREA); m = np.zeros((h, w), np.uint8); r = int(.03 * W); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1); [cv2.circle(m, c, r, 255, -1, cv2.LINE_AA) for c in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1))]; m = (m / 255.)[..., None]; im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - m) + p * m; return im
    if ty == 'end': m = s['msgAt']; return cam(lay(lay(lay(np.zeros((H, W, 3), np.float32), f'{S}/end_a.png', sm(t / .15)), f'{S}/end_b.png', sm((t - m) / .15)), f'{S}/end_c.png', sm((t - m - .35) / .25)), 1 + .07 * t / 3 + .05 * math.exp(-max(0, t - m) * 9) * (t > m), .006 * math.exp(-max(0, t - m) * 7) * math.sin(t * 90) * (t > m))
    f, q = acted(name, t); im = room(name, q['cam'], t); o = FOCUS.get(name); on = o and o[0] <= t < o[1]; im = focus(im * .75, t, 0) if on else im; return over(im, f)
R = np.random.default_rng(5); DU = R.random((70, 6)); GR = [cv2.GaussianBlur(R.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * 1.7 for _ in range(6)]
VX, VY = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32)); VG = (1 - .26 * (VX ** 2 * .6 + VY ** 2 * .7).clip(0, 1.3) ** 1.4)[..., None]
def finish(im, name, t, T):
    if name != 'end':
        sml = cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA); gl = cv2.resize(cv2.GaussianBlur((sml - .5).clip(0, 1), (0, 0), W / 8 * .03), (W, H)); im = im + gl * .35     # light spreading in the hazy air
        if SH[name]['type'] in ('person', 'photo', 'hall', 'latch', 'lock'):   # dust, seen only where light passes
            lit = cv2.resize(cv2.GaussianBlur(sml, (0, 0), W / 8 * .10), (W, H)); D = np.zeros((H, W), np.float32)
            for x, y, z, p, q, b in DU:
                sp = .4 + z; X = (x + .012 * T * (q - .5) * 2 + .02 * math.sin(T * .5 * sp + p * 6.3)) % 1 * W; Y = (y - .010 * T * sp + .012 * math.sin(T * .7 + q * 6.3)) % 1 * H; r = (.8 + 5.5 * z ** 3) * W / 1080; o = (.35 + .65 * b) / (1 + z * z * 5) * (.6 + .4 * math.sin(T * 1.4 * sp + p * 20)); cv2.circle(D, (int(X * 16), int(Y * 16)), int(r * 16), float(o), -1, cv2.LINE_AA, 4)
            im = im + cv2.GaussianBlur(D, (0, 0), 1.1 * W / 1080)[..., None] * (lit * 1.5 + .015).clip(0, .6)
        for f in EP['flashes']:
            if 0 <= T - f < .35: k = math.exp(-(T - f) * 11); im = im * (1 + 1.5 * k * np.float32([1.25, 1, .8])) + .035 * k
        for e in EP['sfx']:
            if e['name'] == 'hit' and 0 <= T - e['t'] < .3: k = math.exp(-(T - e['t']) * 13); im = cam(im, 1 + .035 * k, .006 * k * math.sin(T * 90))
        im = im * VG
        im = im + (GR[int(T * FPS) % 6] * 0.005 * (1.1 - im.mean(axis=2).clip(0, 1)))[..., None]
    im = im.clip(0, 1)
    if T < SHOTS[1][0]: im = lay(im, f'{S}/title.png', sm((SHOTS[1][0] - T) * 8))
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
    i0, i1 = round(a.a * FPS), round((a.b or EP['duration']) * FPS); n = max(1, os.cpu_count() or 1); piece = lambda k: f'{a.out}.share{k}.mp4'; ls = a.out + '.txt'
    def join(parts, out, extra): open(ls, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts)); subprocess.run([FF, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', ls, *extra, out], check=True); [os.remove(p) for p in [*parts, ls]]
    sound = ['-ss', str(a.a), '-to', str(a.b or EP['duration']), '-i', 'build/audio.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart']
    if a.join: join([piece(k) for k in range(1, a.join + 1)], a.out, sound); sys.exit()
    if a.share: k, m = map(int, a.share.split('/')); i0, i1 = (round(i0 + (i1 - i0) * q / m) for q in (k - 1, k))
    cut = np.linspace(i0, i1, n * 3 + 1).round().astype(int)
    with Pool(n) as P: parts = P.map(part, [(int(cut[0]) * 100 + k, cut[k], cut[k + 1]) for k in range(n * 3)], 1)
    join(parts, piece(k), ['-c', 'copy']) if a.share else join(parts, a.out, sound)
