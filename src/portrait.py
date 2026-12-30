"""Appa's studio photograph (used inside the frame and as his chat picture) and Arjun's contact picture."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sets import *
who, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); start(); h = CAST[who](); z = h.J['eye.L'].z; bg = simple('bg', (.20, .27, .30) if who == 'appa' else (.42, .50, .55), .9); box('bg', (4, .05, 4), (0, .9, z), bg, 0)
light('AREA', (-.9, -1.3, z + .6), 26, (1, .93, .84), .8, (0, 0, z - .05)); light('AREA', (1.2, -1.0, z + .1), 7, (.9, .95, 1), 1, (0, 0, z)); light('AREA', (.5, .8, z + .7), 14, (1, .95, .9), .4, (0, 0, z)); light('AREA', (0, .2, z - .3), 6, (1, 1, 1), .4, (0, .9, z))
if who == 'appa':
    m = simple('gfr', (.02, .012, .01), .3); e = h.J['eye.L']; y = e.y - .034
    for s in (1, -1): tube('rim', [(s * abs(e.x) + .0235 * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), y + .003 * abs(math.cos(a)), z - .004 + .0185 * math.copysign(abs(math.sin(a)) ** .75, math.sin(a))) for a in np.linspace(0, 6.283, 29)[:-1]], .0014, m, True); tube('arm', [(s * (abs(e.x) + .0225), y + .002, z + .002), (s * .076, y + .02, z + .003), (s * .080, h.J['head'].y - .005, z + .002)], .0012, m)
    tube('bridge', [(-.0085, y, z), (0, y - .003, z + .004), (.0085, y, z)], .0013, m)
h.face(mouthSmile=.42 if who == 'arjun' else .22, eyeSquint=.25, browInnerUp=.1, jawOpen=.0); h.gaze(0, 0); camera((0.02, -1.25, z - .02), (0, 0, z - .075 if who == 'appa' else z - .04), 70 if who == 'appa' else 82, (0, h.J['eye.L'].y - .03, z), 4); setup(600, 800, n, .2); still(out)
