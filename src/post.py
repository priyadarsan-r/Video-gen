"""Posts the next finished episode to Instagram, straight from GitHub to Instagram's own API.
post.py daily   waits for the time in schedule.json, then posts, once a day
post.py post    posts the next episode now
post.py check   only tests the connection and shows what comes next"""
import datetime as dt, json, os, pathlib, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zoneinfo
import store
API = 'https://graph.instagram.com'; VER = 'v25.0'; ENC = pathlib.Path('.instagram-token.enc'); SECRET = ''.join(os.environ.get('INSTAGRAM_TOKEN', '').split()).strip('"\'<>').removeprefix('INSTAGRAM_TOKEN=').strip('"\'')
def kind(t):   # says what sort of value was saved, without showing any of it
    if t.startswith('IG'): return 'an Instagram token' + ('' if len(t) > 100 else ', but it looks cut off')
    if t.startswith('EAA'): return 'a Facebook token, not an Instagram one'
    if t.isdigit(): return 'a number, such as an app ID or account ID'
    if len(t) == 32 and all(c in '0123456789abcdef' for c in t): return 'an app secret, not a token'
    if t.startswith('http'): return 'a web address'
    if '@' in t: return 'an email address or username'
    return 'something shorter than a token' if len(t) < 60 else 'an unknown kind of text'
class Refused(Exception): pass
def ig(method, path, **q):
    d = urllib.parse.urlencode({**q, 'access_token': TOKEN}); url = f'{API}/{path}'
    try: r = urllib.request.urlopen(urllib.request.Request(url + ('?' + d if method == 'GET' else ''), data=d.encode() if method == 'POST' else None, method=method), timeout=90); return json.load(r)
    except urllib.error.HTTPError as e:
        try: m = json.load(e).get('error', {}); m = m.get('error_user_msg') or m.get('message') or str(e.code)
        except ValueError: m = str(e.code)
        raise Refused(m) from None
def crypt(data, on):   # the renewed token is kept in this repository, locked with the original secret
    r = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '600000', '-a', '-A', '-salt', '-pass', 'env:INSTAGRAM_TOKEN', *([] if on else ['-d'])], input=data.encode(), capture_output=True); return r.stdout.decode() if r.returncode == 0 else None
def token():
    global TOKEN; TOKEN = SECRET; made = None
    if SECRET.startswith('EAA'): return False      # Facebook tokens cannot be renewed from here
    if ENC.exists():
        made, locked = ENC.read_text().split('\n')[:2]; t = crypt(locked, False)
        if t and t.startswith('IG'): TOKEN = t; print(f'::add-mask::{t}')
        else: made = None      # the owner put in a new secret
    today = dt.date.today()
    if made is None or (today - dt.date.fromisoformat(made)).days >= 7:      # a token lives 60 days; renewing weekly keeps it alive for good
        try: t = ig('GET', 'refresh_access_token', grant_type='ig_refresh_token')['access_token']; print(f'::add-mask::{t}'); TOKEN = t; ENC.write_text(f'{today}\n{crypt(t, True)}\n'); return True
        except (Refused, KeyError) as e: print('Token was not renewed today:', e, '(a token must be a day old first)')
    return False
def upcoming(S, P):
    done = {(x['series'], x['episode']) for x in P['posts']}; D = store.drafts()
    for s in S['queue'] + sorted({pathlib.Path(p).parent.name for p in store.scripts()} - set(S['queue'])):
        have = None
        for p in [p for p in store.scripts() if pathlib.Path(p).parent.name == s]:
            e = pathlib.Path(p).stem
            if (s, e) in done: continue
            have = {x['name']: x for x in store.assets(D[s])} if s in D else {}
            if store.key(p) not in have: print(f'{s} {e} is not finished yet'); return None      # never skip an episode of a story
            return s, e, json.load(open(p)), have[store.key(p)]
    return None
def save(msg):
    g = lambda *a: subprocess.run(['git', *a], check=True)
    if not subprocess.run(['git', 'status', '--porcelain', 'posted.json', str(ENC)], capture_output=True, text=True).stdout.strip(): return
    g('config', 'user.name', 'github-actions[bot]'); g('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com'); g('add', 'posted.json', *([str(ENC)] if ENC.exists() else [])); g('commit', '-q', '-m', msg)
    for _ in range(4):
        if subprocess.run(['git', 'push', '-q']).returncode == 0: return
        g('pull', '-q', '--rebase'); time.sleep(5)
    raise SystemExit('Could not save which episode was posted')
def public(asset, name):
    """Instagram fetches the video from a web address, so today's episode, and only that, becomes public."""
    f = pathlib.Path('/tmp') / name
    with open(f, 'wb') as o: subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', f'repos/{store.REPO}/releases/assets/{asset["id"]}'], stdout=o, check=True)
    assert f.stat().st_size == asset['size'], 'the video was not downloaded completely'
    r = store.gh(f'repos/{store.REPO}/releases/tags/today', ok=True) or store.gh('-X', 'POST', f'repos/{store.REPO}/releases', '-f', 'tag_name=today', '-f', 'name=Episode of the day', '-F', 'prerelease=true', '-f', 'body=The episode that is being posted.')
    for x in store.assets(r): store.gh('-X', 'DELETE', f'repos/{store.REPO}/releases/assets/{x["id"]}')
    yield store.upload(r, str(f), name)['browser_download_url']
    g = lambda *a: subprocess.run(['git', '-C', '/tmp/live', *a], check=True, capture_output=True); pathlib.Path('/tmp/live').mkdir(exist_ok=True); g('init', '-q', '-b', 'live-video'); (pathlib.Path('/tmp/live') / name).write_bytes(f.read_bytes())      # second way: a branch that always holds one file
    g('add', '-A'); g('-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit', '-q', '-m', 'Episode of the day'); g('push', '-q', '-f', f'https://x-access-token:{os.environ["GH_TOKEN"]}@github.com/{store.REPO}.git', 'live-video'); time.sleep(20); yield f'https://raw.githubusercontent.com/{store.REPO}/live-video/{name}'
def publish(me, urls, caption):
    why = ''
    for url in urls:
        q = dict(media_type='REELS', video_url=url, caption=caption, share_to_feed='true')
        try: c = ig('POST', f'{VER}/{me}/media', **q, is_ai_generated='true')['id']
        except Refused as e:
            if 'is_ai_generated' not in str(e): why = str(e); print('Instagram refused:', e); continue
            c = ig('POST', f'{VER}/{me}/media', **{**q, 'caption': caption + '\n\nAnimated and voiced with AI tools.'})['id']
        for _ in range(40):
            time.sleep(15); s = ig('GET', f'{VER}/{c}', fields='status_code,status')
            if s['status_code'] != 'IN_PROGRESS': break
        if s['status_code'] != 'FINISHED': why = s.get('status', s['status_code']); print('Instagram could not read the video:', why); continue
        try: return ig('POST', f'{VER}/{me}/media_publish', creation_id=c)['id']
        except (Refused, OSError) as e:      # the answer can get lost although the post went out: ask before trying again
            time.sleep(20)
            if ig('GET', f'{VER}/{c}', fields='status_code')['status_code'] == 'PUBLISHED': return 'posted'
            raise SystemExit(f'Instagram did not publish it: {e}')
    raise SystemExit(f'Instagram did not take the video: {why}')
def whoami():
    global API, TOKEN
    try:
        if not SECRET.startswith('EAA'): return ig('GET', f'{VER}/me', fields='user_id,username,account_type')
        me = ''.join(os.environ.get('INSTAGRAM_ACCOUNT_ID', '').split())      # a Facebook token works too, but it has to be told which Instagram account to use
        if not me.isdigit(): raise SystemExit('::error::This is a Facebook token, so INSTAGRAM_ACCOUNT_ID is needed as a second secret: the number of the Instagram account, usually starting with 1784.')
        API, TOKEN = 'https://graph.facebook.com', SECRET; u = ig('GET', f'{VER}/{me}', fields='username')['username']; print('Account:', u[:3] + '*' * max(0, len(u) - 3)); return dict(user_id=me)
    except Refused as e: raise SystemExit(f'::error::Instagram did not accept the saved token: {e}. What is saved looks like {kind(SECRET)}.')
EARLY, LATE = 5.5, 1.5      # hours: how long before the set time a run may wait for it, and how long after it a post may still go out
def wait(S, now):
    """GitHub can start a run hours late, even after midnight. So the clock decides, not the start: post at the set time or not at all."""
    h, m = map(int, S['time'].split(':')); w = (now().replace(hour=h, minute=m, second=0, microsecond=0) - now()).total_seconds()
    if w > EARLY * 3600 or w < -LATE * 3600: print(f'It is {now():%H:%M}, too far from {S["time"]}, so nothing is posted'); return False
    mine = int(os.environ.get('GITHUB_RUN_ID', 0)); first = lambda: not [r for r in store.gh(f'repos/{store.REPO}/actions/workflows/post-daily.yml/runs?status=in_progress')['workflow_runs'] if r['id'] < mine]      # of several runs at once, only the oldest stays
    if not first(): print('Another run is waiting or posting already'); return False
    if w > 0:
        print(f'Waiting {w / 60:.0f} minutes, until {S["time"]}', flush=True); time.sleep(w)
        if not first(): print('An older run is posting'); return False
    subprocess.run(['git', 'pull', '-q', '--ff-only'], check=True)
    return True
def main(do):
    load = lambda: (json.load(open('schedule.json')), json.load(open('posted.json'))); S, P = load(); now = lambda: dt.datetime.now(zoneinfo.ZoneInfo(S['zone'])); today = str(now().date()); over = lambda: any(x.get('slot', x['date']) == today for x in P['posts'])
    if do == 'daily' and S['on'] and not over():
        if not wait(S, now): return
        S, P = load()      # settings may have changed while waiting
    if do == 'daily' and not S['on']: print('Daily posting is switched off in schedule.json'); return
    if do == 'daily' and over(): print('Today is done already'); return
    n = upcoming(S, P); print('Next:', f'{n[0]} {n[1]}, {n[2].get("name", n[2]["title"])}' if n else 'nothing is ready')
    if not SECRET:
        print('::warning::INSTAGRAM_TOKEN is missing, so nothing was posted. Add it in Settings, Secrets and variables, Actions.'); sys.exit(do != 'daily')
    fresh = token(); me = whoami(); print('Connected to Instagram as a', me.get('account_type', 'professional'), 'account')
    if do == 'check' and P['posts'] and P['posts'][-1]['id'].isdigit():
        try: x = ig('GET', f'{VER}/{P["posts"][-1]["id"]}', fields='permalink,media_product_type,timestamp'); print('Last post:', x.get('permalink'), x.get('media_product_type'), x.get('timestamp'))
        except Refused as e: print('Last post could not be read:', e)
    if do == 'check': fresh and save('Renew the Instagram token'); return
    if not n: fresh and save('Renew the Instagram token'); raise SystemExit('There is no finished episode to post')
    s, e, d, a = n; i = publish(me['user_id'], public(a, f'{s}-{e}-{today}.mp4'), d['caption']); P['posts'].append(dict(series=s, episode=e, date=today, id=i)); json.dump(P, open('posted.json', 'w'), indent=1); save(f'Posted {s} {e}'); print('Posted', s, e)
if __name__ == '__main__': main(sys.argv[1])
