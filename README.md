# Wrong Number (animated)

Makes Episode 1 as a vertical 1080x1920, 60-second video. Mia, Leo and Dad are Blender Studio's free film characters, acted by the code. The rooms, voices and sounds are generated with free tools. No API keys or paid services.

## Make the video on GitHub
Open **Actions**, choose **Make episode video**, press **Run workflow**. It takes about 10 minutes: 19 machines draw at the same time and 10 edit. When it finishes, open the run and download `wrong-number-ep01` under **Artifacts**.

## Make the video on a computer
Needs Python 3.13, Node 22, ffmpeg and Google Chrome.

    npm ci && pip install -r requirements.txt && ./make.sh

It takes about an hour on a 4-core processor. If it stops, run it again: finished frames are kept in `build/f`.

## Where things are
- `episodes/ep01.json`: lines, hooks (the yellow on-screen questions), captions, phone messages, sound effects and their times
- `src/actors.py`: the characters and their expressions, blinks and speech
- `assets/characters/`: the character files and their credits
- `src/sets.py`: the room, hallway, door, lock and phone
- `src/shots.py`: cameras, light and acting for each shot
- `src/edit.py`: puts the layers together; `python3 src/edit.py test --scale .5 --stills 5,20` saves single moments

## The animated-film look
- Professional film characters with full face controls: `Actor` in `actors.py`
- Warm lamps against cool night light, oak floor, painted door, candle: `sets.py`
- Path-traced light, camera focus and handheld movement: `setup()`, `camera()` in `sets.py`, `cam()` in `edit.py`

## Why it is quick
Faces are drawn 12 times a second at 8 light samples, cleaned by a denoiser, and the edit makes the frames between. Rooms are drawn once. `src/jobs.py` balances the work over 19 machines, then 10 machines edit 6 seconds each.

## Credit to put in every post
> Characters: Rain Rig and Snow Rig (CC) Blender Foundation | studio.blender.org (CC BY 4.0, changed)

## Licences
Characters: CC BY 4.0, see `assets/characters/CREDITS.md`. Voices: Kokoro (Apache 2.0) through kokoro-onnx (MIT). Blender's Python module (GPL). Font: Inter (OFL).
