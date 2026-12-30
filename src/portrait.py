"""Dad's framed photograph (also his chat picture) and Leo's contact picture."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sets import *
who, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); start(); h = CAST[who](); z = h.J['eye.L'].z; bg = simple('bg', (.20, .27, .30) if who == 'dad' else (.42, .50, .55), .9); box('bg', (4, .05, 4), (0, .9, z), bg, 0)
light('AREA', (-.9, -1.3, z + .6), 26, (1, .93, .84), .8, (0, 0, z - .05)); light('AREA', (1.2, -1.0, z + .1), 7, (.9, .95, 1), 1, (0, 0, z)); light('AREA', (.5, .8, z + .7), 14, (1, .95, .9), .4, (0, 0, z)); light('AREA', (0, .2, z - .3), 6, (1, 1, 1), .4, (0, .9, z))
h.face(mouthSmile=.7 if who == 'leo' else 1.1, eyeSquint=.2, browInnerUp=0, browOuterUp=.3, cheekSquint=.3, jawOpen=.0); h.gaze(0, 0); camera((0.02, -1.55, z - .02), (0, 0, z - .075 if who == 'dad' else z - .04), 88, (0, h.J['eye.L'].y - .03, z), 4); setup(600, 800, n, .2); still(out)
