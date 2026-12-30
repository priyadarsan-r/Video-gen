# Wrong Number (anime)

Makes Episode 1 as a vertical 1080x1920 video of about 50 seconds. Characters, voices, sounds and phone screens are drawn and recorded by the code with free tools. No API keys or paid services.

## Make the video on GitHub
Open **Actions**, choose **Make episode video**, press **Run workflow** and pick this branch. When it finishes, open the run and download `wrong-number-ep01` under **Artifacts**.

## Make the video on a computer
Needs Python 3.13, Node 22, ffmpeg and Google Chrome.

    npm ci && pip install -r requirements.txt && ./make.sh

## Where things are
- `episodes/ep01.json`: shots and their times, spoken lines, captions, hooks, phone messages, sounds
- `src/acting.mjs`: what each character does in each shot: face, hands, head, body, eyes, tears, camera
- `web/stage.js`: named faces (`FACE`) and hand positions (`HAND`), arm movement, tears, sweat, phone, anime outlines
- `src/edit.py`: rooms, rain, focus lines, light, captions; `python3 src/edit.py test --scale .5 --stills 5,20` saves single moments
- `src/peek.mjs`: quick poses, for example `node src/peek.mjs out/look m2:0.5,2`
- `assets/rooms`: the painted rooms' source pictures, made with Blender code on the earlier branches

## Licences
Characters: `assets/characters/CREDITS.md`. Voices: Kokoro (Apache 2.0). three.js and three-vrm: MIT. Inter font: SIL OFL.
