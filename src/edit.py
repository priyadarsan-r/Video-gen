"""Puts the rendered layers together: camera sway, moving messages, lightning, dust in the light, grain, captions, sound.
usage: edit.py out.mp4 [--scale 1] [--from 0 --to 60] [--stills t,t,t] [--share k/n | --join n]
With --share it only draws picture share k of n; --join n puts the shares together and adds the sound."""
import argparse, glob, json, math, os, subprocess, sys
from multiprocessing import Pool
import cv2, numpy as np, shutil
FF = shutil.which('ffmpeg') or __import__('imageio_ffmpeg').get_ffmpeg_exe()
A = argparse.ArgumentParser(); A.add_argument('out'); A.add_argument('--scale', type=float, default=1); A.add_argument('--from', dest='a', type=float, default=0); A.add_argument('--to', dest='b', type=float, default=0); A.add_argument('--stills'); A.add_argument('--share'); A.add_argument('--join', type=int); a = A.parse_args()
cv2.setNumThreads(1); W, H = int(1080 * a.scale) // 2 * 2, int(1920 * a.scale) // 2 * 2; FPS = 24; F, S = 'build/f', 'build/scr'
EP = json.load(open('build/ep.json')); VO = json.load(open('build/voices.json')); ROOMS = 'assets/rooms'; PLACE = json.load(open('rooms.json')); CAST = json.load(open('cast.json'))
SH = {x['id']: x for x in EP['shots']}; SHOTS = [(x['start'], x['id']) for x in EP['shots']]; [x.update(dur=e - x['start']) for x, e in zip(EP['shots'], [y['start'] for y in EP['shots'][1:]] + [EP['duration']])]; SH = {**SH, **{f"{x['id']}_{'ab'[k]}": {**x, **q, 'room': q.get('room', x.get('room'))} for x in EP['shots'] if x['type'] == 'split' for k, q in enumerate(x['split'])}, **{x['id'] + '_self': {'type': 'person', 'room': x['selfroom'], 'dark': x.get('dark')} for x in EP['shots'] if x['type'] == 'call' and 'selfroom' in x}}
FILM = EP.get('look') == 'film'      # cartoon-film look: soft real rooms and light; otherwise painted anime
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
    if k not in C and FILM:
        im = cv2.bilateralFilter(img(p)[..., :3], 5, .06, 3); h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); h[..., 1] = (h[..., 1] * 1.10).clip(0, 1); h[..., 2] = h[..., 2] ** .92; C[k] = cv2.cvtColor(h, cv2.COLOR_HSV2BGR).clip(0, 1)
    if k not in C:
        im = (img(p)[..., :3] * 255).astype(np.uint8); s = cv2.resize(im, (540, 960), interpolation=cv2.INTER_AREA); s = cv2.pyrMeanShiftFiltering(s, 9, 16); s = cv2.edgePreservingFilter(s, flags=1, sigma_s=22, sigma_r=.28); im = cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC); h = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2HSV); h[..., 1] = (h[..., 1] * 1.12).clip(0, 1); h[..., 2] = (h[..., 2] ** .86 * 1.06).clip(0, 1); C[k] = cv2.cvtColor(h, cv2.COLOR_HSV2BGR).clip(0, 1)
    return C[k]
#            tint of the scene (b, g, r)      light on the edge (b, g, r)     its side
WARM, COOL, DAY = ((1.03, 1.03, 1.06), (.35, .62, 1.0), 1), ((1.06, .98, .95), (1.0, .72, .45), 1), ((1.0, .99, .98), (1.0, .95, .85), 1)
MOOD = dict(m1=COOL, m2=COOL, chat0=COOL, call=DAY, call2=DAY, hall1=((.80, .82, .95), (.30, .60, 1.0), -1), hall2=((.72, .74, .86), (.30, .55, 1.0), -1))
GLOOM = dict(cold=(.20, .60), m5=(.16, .56), m7=(.16, .52), m11=(.12, .62))
def mood(shot):
    s = SH.get(shot, {}); q = PLACE.get(s.get('room'), {})
    if EP.get('legacy') or s.get('type') == 'hall': return MOOD.get(shot, MOOD['hall1'] if s.get('type') == 'hall' else WARM)
    t, r = q.get('tint', WARM[0]), q.get('rim', WARM[1])
    return ([a * b for a, b in zip(t, (.72, .50, .42))], (1.0, .70, .40), 1) if s.get('dark') else (t, r, 1)
def light(f, shot):
    """Sets the drawing into the scene: colour of the room, darker towards the bottom, a bright line on one side."""
    if FILM: t = mood(shot)[0]; a = f[..., 3:]; g = np.linspace(1.02, .90, H, dtype=np.float32)[:, None, None]; return np.dstack([(f[..., :3] * np.float32(t) * g).clip(0, 1), a])
    k = ('light', shot, id(f)); t, r, sd = mood(shot); a = f[..., 3]; g = np.linspace(1.03, .88 if shot[:4] != 'call' else .95, H, dtype=np.float32)[:, None, None]; c = f[..., :3] * np.float32(t) * g; d = int(9 * W / 1080); sh = cv2.warpAffine(a, np.float32([[1, 0, -sd * d], [0, 1, d * .5]]), (W, H)); rim = cv2.GaussianBlur((a - sh).clip(0, 1), (0, 0), 1.4 * W / 1080)[..., None] * a[..., None]; 
    gm = SH.get(shot, {}).get('gloom') or (GLOOM.get(shot) if EP.get('legacy') else None)
    if gm: y0, y1 = gm; q = 1 - ((np.arange(H, dtype=np.float32) / H - y0) / (y1 - y0)).clip(0, 1)[:, None, None]; c = c * (1 - q * np.float32([.10, .24, .30]))     # the blue shadow of dread over her forehead
    return np.dstack([(c + rim * np.float32(r) * .55).clip(0, 1), a])
def cam(im, z=1, x=0, y=0, r=0, at=(.5, .5)):
    """zoom about a point, then shift (fractions of the width) and roll (degrees)"""
    M = cv2.getRotationMatrix2D((at[0] * W, at[1] * H), r, z); M[0, 2] += x * W; M[1, 2] += y * W; return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def over(b, f): return b * (1 - f[..., 3:]) + f[..., :3]
def lay(b, p, o=1): return over(b, img(p, alpha=True) * o) if o > 0 else b
def screen(kind, t):
    """Her hand and phone, with the live message on the glass."""
    f, q = acted(kind, t); g = int(t * FPS); at = SH[kind].get('at', 0); bg = room(kind, q['cam'], t, 1.5, 9) * .55
    if SH[kind]['type'] != 'ringing' and t > at + .36: p = sorted(glob.glob(f'{S}/{kind}_*.png'))[-1]
    else:
        while not os.path.exists(p := f'{S}/{kind}_{g:03d}.png'): g -= 1
    ui = img(p, (840, 1787)); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [840, 0], [840, 1787], [0, 1787]]), np.float32([[x * W, y * H] for x, y in q['quad']])); u = cv2.warpPerspective(cv2.GaussianBlur(ui, (0, 0), .5 / a.scale), M, (W, H), flags=cv2.INTER_AREA); m = np.zeros((H, W), np.float32); r = 56; mk = np.zeros((1787, 840), np.float32); cv2.rectangle(mk, (r, 0), (840 - r, 1787), 1, -1); cv2.rectangle(mk, (0, r), (840, 1787 - r), 1, -1); [cv2.circle(mk, c, r, 1, -1, cv2.LINE_AA) for c in ((r, r), (839 - r, r), (r, 1786 - r), (839 - r, 1786 - r))]; m = cv2.warpPerspective(mk, M, (W, H), flags=cv2.INTER_AREA)[..., None]
    gl = cv2.resize(cv2.GaussianBlur(cv2.resize(m[..., 0], (W // 8, H // 8)), (0, 0), W / 8 * .09), (W, H))[..., None]; im = over(bg + gl * np.float32([.30, .20, .10]), f); return im * (1 - m) + u * m
def room(shot, c, t, z0=1.12, soft=0):
    """The painted room behind the actor. It follows the camera of the drawing, but moves less because it is farther away."""
    soft = soft or (7 if FILM else 0); q = SH.get(shot, {}); s = q.get('set') or PLACE[q.get('room') or 'home'].get('plate', q.get('room') or 'home'); P = PLACE.get(q.get('room') or 'home'); dk = bool(q.get('dark')); k = ('room', s, soft, dk); 
    if k not in C: p = paint(f'{ROOMS}/{s}/plate.png') * ((P.get('film', {}).get('gain', P['gain']) if FILM else P['gain']) if not q.get('set') else 1.35 if s in ('s07', 's10', 's11') else 1.1); p = p * np.float32([.34, .20, .15]) + np.float32([.030, .014, .010]) if dk else p; C[k] = cv2.GaussianBlur(p, (0, 0), soft * W / 1080) if soft else p
    pl = C[k]
    if s == 's15' and shot == 'm10': pl = lockpatch(pl, t)
    if s in ('s03', 's05'): pl = rain(pl, t)
    if P.get('sweep') and not q.get('set'): x = (t * .9 % 1.7) - .35; pl = pl + np.exp(-((XX - x) / .16) ** 2)[..., None] * np.float32([.10, .20, .30]) * .55
    fl = 1 + .045 * wob(t * 7, 3); D, yw, r, tx = c; return cam(pl * np.float32([1, fl, fl]), z0 * (1 + .30 * (2.0 / max(D, .8) - 1)) if not soft or FILM and z0 < 1.4 else z0, .0035 * yw + .006 * wob(t * 1.3, 1), .007 * wob(t * 1.2, 4), r, (.5, .42))
XX = np.tile(np.linspace(0, 1, W, dtype=np.float32), (H, 1)); RN = np.random.default_rng(9).random((90, 4))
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
def on(name, t):
    if FILM: return False
    o = SH[name].get('focus') or (FOCUS.get(name) if EP.get('legacy') else None); return bool(o) and o[0] <= t < o[1]
YY = np.tile(np.arange(H, dtype=np.float32)[:, None], (1, W))
def torch(im, t):
    """No power: only a phone light that wanders over the face."""
    x, y = .5 + .05 * wob(t * 1.4, 2), .40 + .03 * wob(t * 1.2, 6); d = ((XX - x) / .44) ** 2 + ((YY / H - y) / .30) ** 2; return im * (.50 + 1.25 * np.exp(-d))[..., None]
def police(im, t):
    k = .5 + .5 * math.sin(t * 9); im = im * .82 if FILM else im; a = np.exp(-(XX / .55) ** 2)[..., None]; b = np.exp(-((1 - XX) / .55) ** 2)[..., None]; return im * 1.06 + a * np.float32([.08, .03, .55]) * k * (.30 if FILM else .42) + b * np.float32([.70, .16, .05]) * (1 - k) * (.27 if FILM else .42)
def doorgap(im, t, h):
    """Seen through a door held by its chain: the door on the left, the frame on the right."""
    if 'gap' not in C:
        d = paint(f'{ROOMS}/s15/plate.png') * .80; g = np.zeros((H, W, 4), np.float32); a, b = int(.23 * W), int(.80 * W); src = cv2.resize(d[int(.1 * H):int(.9 * H), int(.12 * W):int(.40 * W)], (a, H)); g[:, :a, :3] = src * np.linspace(1.0, .55, a, dtype=np.float32)[None, :, None]; g[:, :a, 3] = 1; e = int(.035 * W); g[:, a:a + e, :3] = np.float32([.07, .08, .30]); g[:, a:a + e, 3] = 1
        j = np.float32([.50, .62, .70]); g[:, b:, :3] = j * np.linspace(.62, .95, W - b, dtype=np.float32)[None, :, None]; g[:, b:, 3] = 1; g[:, b:b + int(.012 * W), :3] *= .45
        C['gap'] = cv2.GaussianBlur(g, (0, 0), 3 * W / 1080)
    im = over(im, cam(C['gap'], 1.06, h['x'] * 1.6, h['y'] * 1.6, h['r'])); y0 = .665 * H; ch = np.zeros((H, W, 4), np.float32); n = 13
    for i in range(n): k = (i + .5) / n; x = (.17 + .70 * k) * W + h['x'] * 1.6 * W; y = y0 + (.075 * H) * (4 * k * (1 - k)) * (1 + .05 * wob(t * 3, 1)) + h['y'] * W + .10 * W * (.5 - k); an = 20 * (1 - 2 * k) + (75 if i % 2 else 0) * .25; ax = (int(.034 * W), int((.017 if i % 2 == 0 else .007) * W)); [cv2.ellipse(ch, (int(x), int(y)), ax, an, 0, 360, c, max(2, int(w_ * W / 1080)), cv2.LINE_AA) for c, w_ in (((.05, .07, .10, 1), 17), ((.38, .62, .80, 1), 10), ((.75, .92, 1, 1), 3))]
    return over(im, ch)
def shot(name, t, T):
    s = SH[name]; ty = s['type']; H_ = dict(x=.007 * wob(t * 1.2, 2), y=.008 * wob(t * 1.1, 5), r=.5 * wob(t * .9, 8))
    if ty in ('chat', 'ringing'): at = s.get('at', 0); bz = ty == 'ringing' or at < t < at + .35; return cam(screen(name, t), 1.22, H_['x'] + (.004 * math.sin(t * 260) if bz else 0), H_['y'], H_['r'], (.47, .5))
    if ty == 'photo': im = paint(f'{ROOMS}/photo.png'); return cam(im ** 1.1 * .92 * (1 + .06 * wob(t * 7)), 1.04 + .22 * sm(t / 1.5), H_['x'], H_['y'], -2 + 3 * t / 1.5, (.5, .42))
    if ty == 'hall':
        k = sm((t - s['dark']) / .35) if 'dark' in s else 0; A_, B_ = paint(f'{ROOMS}/hall_feet.png'), paint(f'{ROOMS}/hall_empty.png'); f, _ = acted(name, t); z = 1.04 + (.22 * t / 1.9 if 'dark' not in s else .30 * sm(t / 4)); im = cam((A_ * (1 - k) + B_ * k) * (1.12 + .05 * wob(t * 6)), z + .20, H_['x'] - .13, H_['y'], H_['r'], (.5, .62)); return over(im, f)
    if ty == 'latch': f, _ = acted(name, t); j = max(0, 1 - abs(t - 1.62) * 6) * .012; im = cam(paint(f'{ROOMS}/latch.png'), 1.06 + .06 * t, H_['x'] + j, H_['y'], H_['r'], (.41, .48)); return over(im, f)
    if ty == 'lock': n = sorted(glob.glob(f'{ROOMS}/lock/*.png')); return cam(paint(n[min(len(n) - 1, int(t / 1.75 * len(n)))]), 1.04 + .30 * sm(t / 1.8), H_['x'], H_['y'], H_['r'] * 2 + 2 * t, (.5, .5))
    if ty in ('call', 'call2'):
        f, q = acted(name, t); w_ = dict(x=.014 * wob(t * 1.9, 2), y=.016 * wob(t * 1.7, 5), r=1.4 * wob(t * 1.3, 8))
        if s.get('room', 'airport') == 'airport': n = sorted(glob.glob(f'{ROOMS}/airport/*.png')); g = (t + (4 if ty == 'call2' else 0) + s.get('sec', 0)) * 6; g = g % (2 * len(n) - 2); g = min(g, 2 * len(n) - 2 - g); i = int(min(g, len(n) - 2)); bg = img(n[i]) * (1 - g + i) + img(n[i + 1]) * (g - i); bg = cv2.GaussianBlur(cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), .9 * W / 1080); bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC)
        else: bg = room(name, q['cam'], t, 1.0)
        im = over(cam(bg, 1.15, w_['x'] * .6, w_['y'] * .6, w_['r'] + q['cam'][2]), cam(f, 1.05, **w_).clip(0, 1)); im = focus(im, t, 0) if on(name, t) else im; im = lay(im, f'{S}/ui_{name}_{min(15, int(t) + 1)}.png')
        if ty == 'call2': me, mr = ('m9', 1.0 + t), 'm9'
        elif 'self' in s: me, mr = (name + '_self', t), name + '_self'
        else: me, mr = ('inset', t), 'm9'
        f, q = acted(*me); p = over(room(mr, q['cam'], t), f); w, h, x, y = int(.27 * W), int(.27 * W * 1.42), int(.69 * W), int(.10 * H); y0 = int(.10 * H); p = cv2.resize(p[y0:y0 + int(W * 1.42)], (w, h), interpolation=cv2.INTER_AREA); m = np.zeros((h, w), np.uint8); r = int(.03 * W); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1); [cv2.circle(m, c, r, 255, -1, cv2.LINE_AA) for c in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1))]; m = (m / 255.)[..., None]; im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - m) + p * m; return im
    if ty == 'split':   # two people face to face, as two slanted comic panels
        P = []
        for k, sd in enumerate('ab'): f, q = acted(f'{name}_{sd}', t); P.append(cam(over(room(f'{name}_{sd}', q['cam'], t), f), 1.0, H_['x'], (-.36 if k == 0 else .36) + H_['y'] + (1 - sm(t / .22)) * (-.5 if k == 0 else .5), 0))
        e = (.50 + .055 * (1 - 2 * XX)) * H - YY; g = 5 * W / 1080; m = ((e / 1.5) + .5).clip(0, 1)[..., None]; line = (1 - (np.abs(e) - g).clip(0, 2) / 2)[..., None]; return (P[0] * m + P[1] * (1 - m)) * (1 - line) + line
    if ty == 'still': L = s['dur']; k = t / max(L, 1); k = k if s['push'] > 0 else 1 - k; return cam(img(f"assets/inserts/{s['pic']}.jpg")[..., :3] * (1 + .03 * wob(t * 7)), 1.05 + .13 * abs(s['push']) * k, H_['x'] * .8, H_['y'] * .8, H_['r'] * .8, (.5, .46))
    if ty == 'note': return cam(img(f'{S}/{name}.png'), 1.06 + .10 * sm(t / 2.2), H_['x'], H_['y'] + .12 * (1 - sm(t / .25)), H_['r'] + 1.5 * t, (.5, .46))
    if ty == 'end': m = s['msgAt']; return cam(lay(lay(lay(np.zeros((H, W, 3), np.float32), f'{S}/end_a.png', sm(t / .15)), f'{S}/end_b.png', sm((t - m) / .15)), f'{S}/end_c.png', sm((t - m - .35) / .25)), 1 + .07 * t / 3 + .05 * math.exp(-max(0, t - m) * 9) * (t > m), .006 * math.exp(-max(0, t - m) * 7) * math.sin(t * 90) * (t > m))
    f, q = acted(name, t); im = room(name, q['cam'], t); im = focus(im * .75, t, 0) if on(name, t) else im; im = over(im, f); im = doorgap(im, t, H_) if s.get('gap') else im; im = torch(im, t) if s.get('dark') else im; return police(im, t) if s.get('police') else im
R = np.random.default_rng(5); DU = R.random((70, 6)); GR = [cv2.GaussianBlur(R.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * 1.7 for _ in range(6)]
VX, VY = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32)); VG = (1 - .26 * (VX ** 2 * .6 + VY ** 2 * .7).clip(0, 1.3) ** 1.4)[..., None]
def finish(im, name, t, T):
    if SH[name]['type'] != 'end':
        sml = cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA); gl = cv2.resize(cv2.GaussianBlur((sml - .5).clip(0, 1), (0, 0), W / 8 * .03), (W, H)); im = im + gl * .35     # light spreading in the hazy air
        if SH[name]['type'] in ('person', 'photo', 'still', 'hall', 'latch', 'lock', 'split'):   # dust, seen only where light passes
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
