"""Turns a short script (series/<name>/epNN.json) into a timed episode, build/ep.json.
usage: compile.py script.json plan    checks the script and lists the lines to speak
       compile.py script.json time    after the voices are made: sets every cut to the real length of the lines
       compile.py --check script.json ...   only checks"""
import hashlib, json, pathlib, re, sys
CAST, ROOMS = json.load(open('cast.json')), json.load(open('rooms.json'))
MOVES = re.findall(r"^  (\w+): \{ ref: ([\d.]+)|(?<=\}, )(\w+): \{ ref: ([\d.]+)", re.search(r"export const MOVES = \{(.*?)\n/\*\*", open('src/acting.mjs').read(), re.S)[1], re.M)
FILM = {p.stem for p in pathlib.Path('assets/film').glob('*.json')}
MOVES = {a or c: float(b or d) for a, b, c, d in MOVES}
HOW = dict(normal=(1, None), whisper=(.90, 'whisper'), loud=(1.10, None), slow=(.86, None), door=(.94, 'door'), door_dark=(.82, 'door_dark'), call=(1, 'call'), call_loud=(1.12, 'call'))
FOCUS = dict(scream=(0, 9), shock=(.25, 1.1), panic=(.35, 9), horror=(.45, 1.5), shout=(.1, 9), recoil=(.05, .5)); GLOOM = dict(panic=(.20, .60), horror=(.16, .56), recoil=(.16, .52), scream=(.12, .62), dread=(.16, .56))
SFX = 'hit boom buzz message thunder doorbell heartbeat ringtone airport riser creak lock knock steps siren tick powerdown piano traffic whoosh'.split(); CAMS = 'close wide left right low high tilt far'.split()
INSERT = dict(feet=('hall', 1.9), feetgone=('hall', 2.8), latch=('latch', 2.2), lock=('lock', 1.8), photo=('photo', 1.6))
STILL = {p.stem: ('still', 1.7) for p in pathlib.Path('assets/inserts').glob('*.jpg')}; INSERT.update(STILL)      # close-ups of objects: any picture in assets/inserts
FACES = re.findall(r"(\w+): \{(?! ref)", re.search(r"const FACE = \{(.*?)\};\n", open('web/stage.js').read(), re.S)[1])
def lines(s, who):
    L = s.get('lines') or ([{'who': who, 'say': s['say'], 'how': s.get('how'), **({'speak': s['speak']} if s.get('speak') else {}), **({'act': s['act']} if s.get('act') else {}), **({'label': s['label']} if s.get('label') else {})}] if s.get('say') else [])
    return [dict(l, who=l.get('who', who), how=l.get('how') or s.get('how') or ('call' if s.get('call') and l.get('who', who) == s['call'] else 'normal')) for l in L]
def check(p):
    d = json.load(open(p)); bad = []; no = lambda i, m: bad.append(f'{p}: shot {i + 1}: {m}')
    for k in ('series', 'title', 'lead', 'caption', 'shots'):
        if not d.get(k): bad.append(f'{p}: "{k}" is missing')
    if bad: return d, bad
    S = d['shots']; prev = None
    for i, s in enumerate(S):
        kinds = [k for k in ('who', 'chat', 'ring', 'call', 'split', 'insert', 'note', 'end') if k in s and not (k == 'who' and any(q in s for q in ('chat', 'ring', 'insert')))]
        if len(kinds) != 1: no(i, f'needs exactly one kind, has {kinds}'); continue
        people = [(s.get('who'), s.get('move'), s.get('room'))] if kinds[0] == 'who' else [(s['call'], s.get('move'), s.get('room', 'airport')), (s.get('self', d['lead']), s.get('selfmove'), s.get('selfroom', 'home'))] if kinds[0] == 'call' else [(q.get('who'), q.get('move'), q.get('room', s.get('room'))) for q in s['split']] if kinds[0] == 'split' else []
        for w, m, r in people:
            if w not in CAST: no(i, f'unknown character {w}')
            if d.get('look') == 'film' and w not in FILM: no(i, f'{w} has no film character yet')
            if m not in MOVES: no(i, f'unknown move {m}')
            if r not in ROOMS: no(i, f'unknown room {r}')
        for l in lines(s, s.get('who') or s.get('call')):
            if l['who'] not in CAST: no(i, f'unknown speaker {l["who"]}')
            if l['how'] not in HOW: no(i, f'unknown way of speaking {l["how"]}')
            if len(l['say'].split()) > 14: no(i, f'line is too long: {l["say"]}')
        for c in ([s['cam']] if isinstance(s.get('cam'), str) else s.get('cam') or []):
            if c not in CAMS: no(i, f'unknown camera {c}')
        for f in s.get('fx', []):
            if f.split('@')[0] not in SFX: no(i, f'unknown sound {f}')
        if 'insert' in s and s['insert'] not in INSERT: no(i, f'unknown insert {s["insert"]}')
        if 'chat' in s and len(s.get('msg', '')) not in range(1, 61): no(i, 'message must have 1 to 60 letters')
        if 'note' in s and len(s['note']) > 70: no(i, 'note is too long')
        if s.get('hook') and len(s['hook']) > 44: no(i, 'hook is too long')
        k = (kinds[0], s.get('who'), s.get('move'))
        if k == prev and kinds[0] == 'who': no(i, 'same person and move twice in a row')
        prev = k
    if not S[0].get('hook') or S[0].get('say') or S[0].get('lines'): bad.append(f'{p}: the first shot must be silent and have a hook')
    if 'end' not in S[-1]: bad.append(f'{p}: the last shot must be an end card')
    if not 14 <= len(S) <= 32 and not d.get('demo'): bad.append(f'{p}: {len(S)} shots, should be 14 to 32')
    if sum('hook' in s for s in S) not in (3, 4, 5) and not d.get('demo'): bad.append(f'{p}: needs 3 to 5 hooks')
    return d, bad
def build(p, V):
    d, bad = check(p)
    if bad: raise SystemExit('\n'.join(bad))
    t, S, L, X, H, FL, voices, pics, n, calls = 0, [], [], [], [], [], {}, set(), 0, 0; last = {}; lead = d['lead']; time = d.get('time', '11:58'); N = len(d['shots'])
    def pic(name): k = name.lower(); ok = k in CAST; ok and pics.add(k); return k if ok else None
    for i, s in enumerate(d['shots']):
        sid = f's{i + 1:02d}'; o = {k: v for k, v in s.items() if k in ('hook', 'cam', 'phone', 'face', 'room', 'dark', 'police', 'gap', 'tears')}; q = dict(id=sid, start=round(t, 3), **{k: v for k, v in o.items() if k != 'hook'}); fx = []
        ls = lines(s, s.get('who') or s.get('call')); at = float(s.get('wait', .18)); mine = []
        for l in ls:
            key = f'{l["who"]}.{l["how"]}'; c, h = CAST[l['who']], HOW[l['how']]; voices[key] = dict(voice=c['voice'], speed=round(c.get('speed', 1) * h[0], 3), fx=h[1]); n += 1; lid = f'l{n:02d}'; seen = l['who'] in (s.get('who'), s.get('call'), *[x['who'] for x in s.get('split', [])]); e = dict(id=lid, who=key, how=l['how'], shot=sid, speaker=l['who'], text=l['say'], t=round(t + at, 3))
            if l.get('speak'): e['say'] = l['speak']
            if l.get('act'):      # a recorded, acted take of exactly this line (tools/voices); without one the built-in voice speaks
                k = pathlib.Path('assets/voices') / (l['who'] + '-' + hashlib.sha1(f"{l['who']}|{l.get('speak') or l['say']}|{l['act']}".encode()).hexdigest()[:10] + '.flac')
                if k.exists(): e['take'] = str(k)
                else: print(f'WARNING {p}: no recording for: {l["say"]}')
            if l.get('label') or not seen or 'call' in s or 'split' in s: e['label'] = l.get('label') or l['who'].capitalize()
            if e.get('label') == lead.capitalize(): e.pop('label')
            if 'split' in s: e['y'] = 1640; e['shot'] = f'{sid}_{"ab"[int(l.get("side", next(k for k, x in enumerate(s["split"]) if x["who"] == l["who"])))]}'
            mine.append(e); at += (V[lid]['spoken'] if V else .4 * len(l['say'].split())) + float(l.get('pause', .16))
        speech = at + .22 if ls else 0
        if 'chat' in s: q.update(type='chat', who=s.get('who', lead), name=s['chat'], pic=pic(s['chat']), time=s.get('time', time), pm=s.get('pm', ' PM'), seen=s.get('seen', 'online'), old=s.get('old', []), msg=s['msg'], at=.25); time = q['time']; dur = max(1.6, .8 + .27 * len(s['msg'].split())); fx = ['buzz@0', 'message@.28', 'hit@.3']
        elif 'ring' in s: q.update(type='ringing', who=s.get('who', lead), name=s['ring'], pic=pic(s['ring']), sub='Incoming video call', time=time); dur = 1.3; fx = [f'ringtone@0:{dur}']
        elif 'call' in s: q.update(type='call', who=s['call'], name=s.get('name', s['call'].capitalize()), move=s['move'], room=s.get('room', 'airport'), self=s.get('self', lead), selfmove=s['selfmove'], selfroom=s.get('selfroom', 'home'), sec=calls); dur = max(1.5, speech); calls += int(dur) + 2; fx = [f'airport@0:{round(dur, 2)}'] if q['room'] == 'airport' else []
        elif 'split' in s: q.update(type='split', split=s['split'], room=s.get('room')); dur = max(2.0, speech)
        elif 'insert' in s:
            ty, dur = INSERT[s['insert']]; q.update(type=ty, who=s.get('who', lead)); dur = max(dur, speech)
            if ty == 'still': q['pic'] = s['insert']; q['push'] = s.get('push', 1)
            if s['insert'] == 'feetgone': q['dark'] = 1.0; fx = ['creak@1.0', 'heartbeat@.1:2.3']
            if s['insert'] == 'lock': fx = ['creak@.05', 'lock@1.55']
        elif 'note' in s: q.update(type='note', note=s['note'], by=s.get('by')); dur = max(1.9, .8 + .27 * len(s['note'].split())); fx = ['whoosh@0']
        elif 'end' in s:
            m = 1.0; q.update(type='end', q=s['end'], msg=s.get('msg', ''), pic=pic(s.get('from', '')), sub=s.get('sub', 'Next part tomorrow'), msgAt=m if s.get('msg') else .5, **{'from': s.get('from', '')}); dur = 3.1 if s.get('msg') else 2.4; fx = ['boom@0'] + (['message@1.05', 'hit@1.1'] if s.get('msg') else [])
        else: q.update(type='person', who=s['who'], move=s['move']); dur = max(MOVES[s['move']] * 1.0 if not ls else 1.3, speech); m = s['move']; q['focus'] = s.get('focus', FOCUS.get(m)); q['gloom'] = GLOOM.get(m)
        if q['type'] in ('chat', 'ringing'): q.update({k: v for k, v in last.items() if v and k not in q})      # the phone is seen where she stands
        elif s.get('who') == lead: last = dict(room=s.get('room'), dark=s.get('dark'))
        elif 'call' in s and s.get('self', lead) == lead: last = dict(room=q['selfroom'])
        dur = max(dur, float(s.get('min', 0))); dur = max(1, round(dur * 24)) / 24
        for f in fx + s.get('fx', []):
            name, _, r = f.partition('@'); a, _, ln = r.partition(':'); e = dict(t=round(t + float(a or 0), 3), name=name)
            if name in ('heartbeat', 'ringtone', 'airport', 'riser', 'siren', 'tick', 'traffic', 'piano', 'steps'): e['dur'] = float(ln or max(1.3, dur))
            X.append(e); name == 'thunder' and FL.extend((e['t'], round(e['t'] + .2, 3)))
        if s.get('hook'): H.append(dict(t=round(t, 3) if i == 0 else round(t + .08, 3), d=round(min(2.2, dur - .1) if i else dur, 3), y=1540 if i == 0 else 1230 if 'call' in s else 950 if 'split' in s else 340, text=s['hook']))
        S.append(q); L += mine; t += dur
    if not any(x['name'] == 'riser' for x in X) and len(S) > 3: a = S[-3]['start']; X.append(dict(t=a, name='riser', dur=round(S[-1]['start'] - a, 2)))
    if not 32 <= t <= 80: print(f'WARNING {p}: {t:.0f} seconds long')
    return dict(id=pathlib.Path(p).stem, look=d.get('look', 'anime'), series=d['series'].upper(), title=d['title'], duration=round(t, 3), fps=24, bed=d.get('bed', 'rain'), voices=voices, lines=L, hooks=H, sfx=sorted(X, key=lambda x: x['t']), flashes=FL, shots=S, portraits=sorted(pics))
def main():
    if sys.argv[1] == '--check':
        bad = [b for p in sys.argv[2:] if 'legacy' not in json.load(open(p)) for b in check(p)[1]]; print('\n'.join(bad) or f'{len(sys.argv) - 2} scripts are fine'); sys.exit(bool(bad))
    p, phase = sys.argv[1:3]; d = json.load(open(p)); pathlib.Path('build').mkdir(exist_ok=True)
    e = d if d.get('legacy') else build(p, json.load(open('build/voices.json')) if phase == 'time' else None); json.dump(e, open('build/ep.json', 'w'), indent=1); print(e['id'], e['duration'], 'seconds', len(e['shots']), 'shots')
if __name__ == '__main__': main()
