"""Every acted line of a story, with a name made from its content: a line is only recorded again when its words or its direction change."""
import glob, hashlib, json
def key(who, text, act): return f'{who}-' + hashlib.sha1(f'{who}|{text}|{act}'.encode()).hexdigest()[:10]
def lines(folder):
    out = {}
    for p in sorted(glob.glob(f'{folder}/ep*.json')):
        for s in json.load(open(p))['shots']:
            for l in s.get('lines') or ([dict(s, who=s.get('who') or s.get('call'))] if s.get('say') else []):
                if l.get('act'): t = l.get('speak') or l['say']; out[key(l['who'], t, l['act'])] = dict(who=l['who'], text=t, act=l['act'], how=l.get('how') or s.get('how'))
    return out
