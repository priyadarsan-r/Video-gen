# Short anime dramas, made and posted by GitHub

Every folder in `series/` is one story. GitHub Actions turns its short scripts into finished vertical videos (1080x1920) and posts one a day to Instagram. Characters, places, voices, sounds and phone screens come from the code and free tools. No paid services.

## What happens by itself
1. **Make whole series** starts when a new script lands in `series/`. It makes every episode in advance and keeps the videos in a draft release (see **Releases**; only the owner can see drafts).
2. **Post daily episode** posts the next finished episode at the time in `schedule.json`, straight to Instagram, and writes it down in `posted.json`. It never skips an episode.

## Settings
- `schedule.json`: `on` starts or stops the daily post, `time` and `zone` set when (runs start between 05:23 and 15:07 UTC, so a very different time also needs new `cron` lines in `post-daily.yml`), `queue` is the order of the stories.
- Secret `INSTAGRAM_TOKEN` (Settings, Secrets and variables, Actions). To test it, run **Post daily episode** with `check`. The token renews itself every week and is kept locked in `.instagram-token.enc`.

## Make one video on a computer
Needs Python 3.13, Node 22 and Google Chrome: `npm ci && pip install -r requirements.txt && ./make.sh series/wrong-number/ep02.json`

## Where things are
- `SCRIPTS.md`: how to write a story
- `cast.json`, `rooms.json`: characters and places
- `src/compile.py`: checks a script and times it to the spoken lines
- `src/acting.mjs`, `web/stage.js`: moves, faces and hands; `src/edit.py`: rooms, light, effects, captions; `src/audio.py`: sounds
- `src/store.py`, `src/post.py`: keeping and posting finished episodes

## Licences
Characters: `assets/characters/CREDITS.md` and `assets/film/CREDITS.md`. Voices: Kokoro (Apache 2.0). three.js and three-vrm: MIT. Inter and Caveat fonts: SIL OFL.
