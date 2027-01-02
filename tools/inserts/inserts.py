"""Close-ups of objects: python inserts.py <out folder> <name> ..."""
import sys; from sets import *
S = lambda n, c, r=.6, **k: simple(n, c, r, **k); R = rnd(7)
def table():
    box('tb', (2.4, 1.6, .05), (0, .2, -.025), wood('tw', (.34, .17, .08), (.12, .05, .02)), .01); box('bg', (5, .1, 3), (0, 2.6, 1), S('bg', (.30, .22, .20), .9), 0)
    for i in range(12): o = card('d', *(2 * [R.uniform(.05, .11)]), emit('d%d' % i, [(1, .62, .30), (1, .8, .55)][i % 2], 4)); o.location = (R.uniform(-1.2, 1.2), 2.4, R.uniform(.3, 1.4))
    light('AREA', (-.7, .2, .9), 11, (1, .80, .56), .5, (0, 0, .03)); light('AREA', (.7, .7, .7), 7, (.62, .74, 1), .5, (0, 0, .04))
china = lambda: paint_('china', (.82, .78, .72), .12)
def cup(level=.055, tea=(.30, .09, .015), dregs=False):
    c = china(); lathe('sauc', [(.001, .004), (.030, .004), (.034, .002), (.070, .012), (.078, .017), (.076, .019), (.066, .014), (.034, .006), (.001, .006)], c, 96)
    at(lathe('cup', [(.001, .002), (.022, .002), (.024, .006), (.030, .014), (.040, .032), (.0455, .060), (.0475, .068), (.0462, .0685), (.0435, .060), (.038, .033), (.027, .016), (.001, .011)], c, 96), (0, 0, .006)); gd = metal('gold', (.95, .62, .24), .2)
    at(lathe('rim', [(.0478, .0665), (.0482, .0685), (.0470, .0692), (.0460, .0684)], gd, 96), (0, 0, .006)); at(lathe('rim2', [(.0775, .0160), (.0788, .0172), (.0770, .0192)], gd, 96), (0, 0, 0))
    tube('hd', [(.043, 0, .066), (.062, 0, .068), (.072, 0, .055), (.064, 0, .036), (.040, 0, .030)], .0038, c, res=10)
    if level: t = S('tea', tea, .04); r = .030 + .0165 * (level / .062); at(lathe('tea', [(r, level + .0062), (r - .001, level + .0055), (.001, level + .0055)], t, 96))
    if dregs: at(lathe('dr', [(.0245, .0228), (.014, .0190), (.001, .0184)], S('dr', (.16, .06, .015), .25), 64)); [at(ball('lf', R.uniform(.0008, .0016), S('lf', (.05, .025, .01), .6), 8), (R.uniform(-.014, .014), R.uniform(-.014, .014), .0205)) for _ in range(14)]
def grains(pts, sz, col=(.95, .95, .97)):
    m = S('pw', col, .8); m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*col, 1); m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .25
    V = []; F = []; q = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]); f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for p, s in zip(pts, sz): k = len(V); V += list(q * s + p); F += [tuple(k + i for i in t) for t in f]
    mesh('pw', np.array(V), F, mat=m, smooth=False)
def spoon(tip, back): d = np.array(back, float) - tip; g = metal('sil', (.86, .87, .90), .16); tube('sp', [tuple(np.array(tip) + d * t + np.array([0, 0, .006 * math.sin(t * 3.1)])) for t in np.linspace(.06, 1, 9)], .0021, g, res=8); o = ball('bo', .0115, g, 32); at(o, tuple(tip), (0, 0, math.atan2(d[1], d[0])), (1.35, 1, .32))
def powder():
    table(); cup(.055); tip = np.array([-.016, -.006, .122]); spoon(tip, (-.15, -.05, .19)); n = 2600; t = R.random(n) ** .8; x = tip[0] + .010 + R.normal(0, 1, n) * (.0018 + .0065 * t); y = tip[1] + R.normal(0, 1, n) * (.0018 + .006 * t); grains(np.stack([x, y, .119 - .056 * t], 1), R.uniform(.00022, .0006, n)); m = 2200; a = R.uniform(0, 6.28, m); r = abs(R.normal(0, .0095, m)); grains(np.stack([-.005 + r * np.cos(a), -.006 + r * np.sin(a), np.full(m, .0616)], 1), R.uniform(.0003, .0008, m)); k = 900; h = R.random(k); a = R.uniform(0, 6.28, k); grains(np.stack([tip[0] + .012 * np.sqrt(h) * np.cos(a), tip[1] + .009 * np.sqrt(h) * np.sin(a), tip[2] + .004 * (1 - h)], 1), R.uniform(.0004, .0009, k))
    camera((.05, -.34, .235), (-.004, 0, .070), 50, (0, -.01, .07), 4.0)
def teacup(): table(); cup(.055); at(box('bk', (.11, .07, .012), (-.16, .09, .006), S('bk', (.45, .07, .09), .5), .003)); camera((.06, -.38, .22), (0, 0, .045), 50, (0, -.03, .06), 3.2)
def empty(): table(); cup(0, dregs=True); camera((.04, -.27, .285), (0, 0, .035), 50, (0, 0, .03), 4.0)
def plantpot():
    table(); pot = S('pot', (.55, .24, .13), .75); at(lathe('pt', [(.001, 0), (.052, 0), (.070, .100), (.078, .100), (.080, .124), (.072, .124), (.068, .104), (.001, .104)], pot, 72)); so = S('so', (.055, .032, .02), .55); at(lathe('soil', [(.0685, .108), (.05, .112), (.001, .114)], so, 48)); [at(ball('cl', R.uniform(.002, .006), so, 10), (R.uniform(-.045, .045), R.uniform(-.045, .045), .112)) for _ in range(70)]; lf = S('lf', (.07, .26, .08), .38)
    for i in range(16): a = i * 2.4; h = R.uniform(.10, .19); k = R.uniform(.05, .11); tube('sm', [(.012 * math.cos(a), .012 * math.sin(a) + .02, .11), (k * .5 * math.cos(a), k * .5 * math.sin(a) + .02, .11 + h * .7), (k * math.cos(a), k * math.sin(a) + .02, .11 + h)], .0013, lf); o = ball('le', .030, lf, 20); at(o, (k * 1.2 * math.cos(a), k * 1.2 * math.sin(a) + .02, .11 + h), (.5, .3, a), (1.15, .62, .07))
    wet = S('wet', (.16, .05, .01), .03); at(lathe('pud', [(.030, .1155), (.020, .1175), (.001, .1178)], wet, 40), (.020, -.032, 0)); [at(box('st', (.004, .05, .014), (.02 * i, -.30, .05), pot)) for i in range(0)]; at(ball('rn', .004, wet, 12), (.030, -.076, .118)); tube('dr', [(.028, -.0745, .121), (.029, -.0805, .110), (.029, -.0760, .085), (.029, -.0715, .060)], .0022, wet); camera((.05, -.50, .30), (.006, 0, .125), 50, (.02, -.04, .115), 4.0)
def clock(h, m):
    box('wl', (3, .1, 3), (0, .1, 0), plaster('wp', (.34, .30, .27)), 0); wd = wood('cw', (.28, .13, .06), (.09, .04, .015)); ink = S('ink', (.03, .025, .02), .5); o = lathe('fr', [(.150, 0), (.176, .004), (.184, .020), (.176, .036), (.160, .038), (.152, .026), (.150, .012)], wd, 128); at(o, (0, .05, 0), (math.pi / 2, 0, 0)); f = lathe('fc', [(.155, .010), (.001, .010)], paint_('fc', (.84, .78, .66), .35), 96); at(f, (0, .05, 0), (math.pi / 2, 0, 0))
    for i in range(60): a = i * math.pi / 30; L = .020 if i % 5 == 0 else .008; box('t', (.0055 if i % 5 == 0 else .0018, .002, L), ((.140 - L / 2) * math.sin(a), .038, (.140 - L / 2) * math.cos(a)), ink, 0, (0, a, 0))
    for a, L, w, y in (((h % 12 + m / 60) * math.pi / 6, .078, .009, .034), (m * math.pi / 30, .118, .006, .031)): box('hd', (w, .002, L + .02), ((L / 2 - .01) * math.sin(a), y, (L / 2 - .01) * math.cos(a)), ink, .001, (0, a, 0))
    at(ball('pn', .008, metal('bp'), 24), (0, .030, 0)); light('AREA', (-.8, -1.0, .9), 24, (1, .78, .52), .5, (0, 0, 0)); light('AREA', (.9, -.8, -.2), 7, (.5, .65, 1), .7, (0, 0, 0)); camera((.05, -1.05, -.04), (0, 0, 0), 62, (0, .035, 0), 5.6)
def clock48(): clock(11, 48)
def clock52(): clock(11, 52)
def clock59(): clock(11, 59)
def clock12(): clock(12, 0)
def pinned(name, file, w, h, x, z, r):
    m = D.materials.get(name) or picture(name, os.path.abspath(file), .5); n = 14; g = np.linspace(-.5, .5, n); cu = R.uniform(.010, .022); V = np.array([(u * w, -.004 - cu * max(0, -v * 2) ** 2 * (.6 + .8 * abs(u)) , v * h) for v in g for u in g]); F = [(j * n + k, j * n + k + 1, (j + 1) * n + k + 1, (j + 1) * n + k) for j in range(n - 1) for k in range(n - 1)]; uv = [(k / (n - 1), j / (n - 1)) for j in range(n) for k in range(n)]; o = mesh(name, V, F, uv, F, m); at(o, (x, -.004, z), (0, r, 0)); q = ball('pin', .007, S('pin', [(.65, .05, .05), (.08, .22, .5), (.75, .55, .08)][int(R.integers(3))], .25), 16); at(q, (x + math.sin(r) * h * .44, -.014, z + math.cos(r) * h * .44)); return o
def wall():
    br = [S('br%d' % i, c, .85) for i, c in enumerate(((.23, .115, .08), (.19, .10, .075), (.26, .14, .10), (.15, .09, .075)))]; box('bk', (4, .05, 3.4), (0, .05, 0), S('mo', (.20, .19, .175), .95), 0)
    [box('b', (.225, .03, .088), (-1.5 + c * .24 + (r % 2) * .12, .018 - R.uniform(0, .006), -1.5 + r * .10), br[int(R.integers(4))], .006) for r in range(31) for c in range(14)]
    light('AREA', (-.5, -1.2, .8), 26, (1, .80, .54), .35, (0, 0, 0)); light('AREA', (1.0, -1.0, -.4), 6, (.45, .6, 1), .8, (0, 0, 0))
def photos(skip=()):
    P = [(-.30, .46), (-.02, .49), (.27, .45), (-.36, .17), (.37, .18), (-.35, -.13), (.36, -.12), (-.33, -.43), (-.05, -.46), (.24, -.44), (-.20, .76), (.13, .78)]; [pinned('p%02d' % i, 'tex/ph%02d.png' % i, .22, .266, x + R.uniform(-.01, .01), z, R.uniform(-.10, .10)) for i, (x, z) in enumerate(P)]; pinned('poster', 'tex/poster.png', .42, .56, 0, .02, .02)
def photowall(): wall(); photos(); camera((.06, -2.05, .05), (0, 0, .03), 50, (0, -.01, 0), 4.0)
def poster(): wall(); photos(); camera((-.03, -.92, .0), (0, 0, .03), 50, (0, -.01, .03), 4.0)
def birthdays(): wall(); [pinned('p%02d' % i, 'tex/ph%02d.png' % i, .22, .266, x, z, r) for i, (x, z, r) in enumerate([(-.13, .30, -.06), (.13, .31, .05), (-.14, .01, .04), (.125, .015, -.05), (-.125, -.28, .05), (.14, -.285, -.04)])] ; camera((.06, -1.12, -.02), (0, 0, .01), 50, (0, -.01, 0), 4.0)
def cake():
    table(); ic = S('icing', (.90, .80, .72), .42); ch = S('choco', (.13, .045, .02), .22); be = S('berry', (.55, .03, .05), .2); at(lathe('pl', [(.001, .004), (.05, .004), (.105, .012), (.110, .016), (.100, .016), (.001, .010)], china(), 96)); at(lathe('ck', [(.078, .010), (.080, .016), (.080, .070), (.076, .077), (.001, .078)], ic, 96)); at(lathe('top', [(.0812, .066), (.0815, .074), (.076, .0800), (.001, .0805)], ch, 96))
    for i in range(26): a = i * 2 * math.pi / 26; L = R.uniform(.012, .034); tube('dp', [(.0800 * math.cos(a), .0800 * math.sin(a), z) for z in (.074, .070, .070 - L * .6, .070 - L)], .0062, ch, res=8); at(ball('de', .0066, ch, 14), (.0800 * math.cos(a), .0800 * math.sin(a), .070 - L))
    for i in range(10):
        a = i * 2 * math.pi / 10
        for z, r in ((.083, .0115), (.090, .0085), (.096, .005)): at(ball('cr', r, ic, 20), (.058 * math.cos(a), .058 * math.sin(a), z), None, (1, 1, .7))
        at(ball('be', .0072, be, 18), (.058 * math.cos(a), .058 * math.sin(a), .104))
    at(lathe('cn', [(.0038, 0), (.0038, .052), (.0030, .0535), (.001, .053)], S('wax', (.35, .60, .80), .4), 24), (0, 0, .080)); tube('wk', [(0, 0, .132), (.0004, 0, .139)], .0006, ch); fl = at(ball('fl', .0055, emit('flame', (1, .50, .12), 26), 24), (.0003, 0, .148), None, (.72, .72, 1.75)); at(ball('fi', .003, emit('fin', (1, .85, .5), 60), 16), (.0003, -.003, .145), None, (.7, .7, 1.5)); light('POINT', (0, -.012, .150), .9, (1, .55, .22), .006)
    camera((.05, -.52, .25), (0, 0, .078), 50, (0, -.05, .09), 4.0)
for n in sys.argv[2:]: start(); globals()[n](); setup(720, 1280, 40, .5, 4); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.06, .055, .055, 1); still(f'{sys.argv[1]}/{n}.png'); print('ok', n, flush=True)
