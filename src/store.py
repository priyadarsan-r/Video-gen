"""Finished episodes wait in a draft release per series, which only the owner of the repository can see.
store.py todo [--again]            lists the scripts without a finished video, for GitHub Actions
store.py keep script.json ep.mp4   stores a finished video"""
import glob, hashlib, json, os, pathlib, subprocess, sys, time
REPO = os.environ.get('GITHUB_REPOSITORY', '')
def gh(*a, ok=False):
    r = subprocess.run(['gh', 'api', *a], capture_output=True, text=True)
    if r.returncode and not ok: raise SystemExit(f'GitHub said: {r.stderr.strip()[:300]}')
    return json.loads(r.stdout) if r.stdout.strip() and not r.returncode else None
def key(p): return pathlib.Path(p).stem + '-' + hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()[:8] + '.mp4'     # a changed script gets a new name, so it is made again
def drafts():
    out, n = {}, 1
    while True:
        R = gh(f'repos/{REPO}/releases?per_page=100&page={n}')
        for r in R:
            if r['draft'] and r['name'].startswith('Ready: '): out.setdefault(r['name'][7:], r)
        if len(R) < 100: return out
        n += 1
def assets(r): return gh(f'repos/{REPO}/releases/{r["id"]}/assets?per_page=100')
def scripts(): return sorted(glob.glob('series/*/ep*.json'))
def todo(again):
    D = drafts(); done = {s: {x['name'] for x in assets(r)} for s, r in D.items()}; posted = {(x['series'], x['episode']) for x in json.load(open('posted.json'))['posts']}; T = []
    for p in scripts():
        s, e = pathlib.Path(p).parent.name, pathlib.Path(p).stem
        if (s, e) in posted or (key(p) in done.get(s, ()) and not again): continue
        film = json.load(open(p)).get('look') == 'film'; T.append(dict(file=p, name=f'{s}-{e}', machines=json.dumps(list(range(1, 17 if film else 7)))))      # the film look takes longer to draw, so it gets more machines
        if s not in D: D[s] = gh('-X', 'POST', f'repos/{REPO}/releases', '-f', f'tag_name=ready-{s}', '-f', f'name=Ready: {s}', '-F', 'draft=true', '-f', 'body=Finished episodes waiting for their day. Only the owner of this repository can see this page.')     # made here once, because many episodes finish at the same time
    print(json.dumps(T))
def upload(release, path, name):
    r = subprocess.run(['gh', 'api', '-X', 'POST', '-H', 'Content-Type: video/mp4', f'https://uploads.github.com/repos/{REPO}/releases/{release["id"]}/assets?name={name}', '--input', path], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'Upload failed: {r.stderr.strip()[:300]} {r.stdout[:300]}')
    return json.loads(r.stdout)
def keep(p, mp4):
    s, e = pathlib.Path(p).parent.name, pathlib.Path(p).stem; r = drafts()[s]
    for x in assets(r):
        if x['name'].startswith(e + '-'): gh('-X', 'DELETE', f'repos/{REPO}/releases/assets/{x["id"]}')
    print('stored', upload(r, mp4, key(p))['name'])
if __name__ == '__main__': todo('--again' in sys.argv) if sys.argv[1] == 'todo' else keep(*sys.argv[2:4])
