# How to write a story

One folder per story: `series/<short-name>/ep01.json` to `ep07.json`. Check with `python3 src/compile.py --check series/<short-name>/*.json`. Look at `series/wrong-number/ep02.json` to `ep07.json` for examples.

**Episode:** `series`, `title` ("Episode 1"), `name`, `lead` (whose phone and inserts are shown), `caption` (post text with hashtags), `bed` (`rain`, `city` or `quiet`), `shots`.

**Rules that keep people watching**
- 18 to 25 shots, 40 to 60 seconds. The first shot is silent and has a hook. 3 to 5 hooks in all, spread out. The last shot is an `end` card with a question.
- Lines are short: up to 14 words, best under 8. Plain English, international names. A new turn every 10 seconds. Every episode ends on a cliffhanger, and the last episode answers the main question.
- Change face, place or camera in every shot. Never use the same move for the same person twice in a row.
- Keep it suitable for a general audience: no gore, nothing sexual, no real people or brands.

**One shot is one of these**
- A person: `{"who":"mia","room":"study","move":"whisper","say":"Hello?","how":"whisper"}`
- Message: `{"chat":"Dad","msg":"Don't open the door.","time":"11:52","old":[["Today","Earlier message"]]}`
- Incoming call: `{"ring":"Leo"}`
- Video call: `{"call":"leo","room":"taxi","move":"talk","say":"...","selfroom":"study","selfmove":"listen"}`
- Two people in slanted panels: `{"split":[{"who":"mia","room":"study","move":"angry"},{"who":"leo","room":"street","move":"cry"}],"lines":[{"who":"mia","say":"..."}]}`
- Handwritten note: `{"note":"...","by":"Dad"}`
- Object close-up: `{"insert":"poster"}`, any picture in `assets/inserts` (poster, photowall, birthdays, powder, teacup, empty, plantpot, cake, clock48, clock52, clock59, clock12); add `"who"` and `"say"` for a voice over it
- End card: `{"end":"Question?","from":"Dad","msg":"optional last message","sub":"Part 3 tomorrow"}`
- `{"insert":"photo|feet|feetgone|latch|lock"}` belong to Wrong Number (Dad's photo and the red door).

**Extras for a shot:** `hook` (yellow text, up to 44 letters), `cam` (close, wide, left, right, low, high, tilt, far; one or a list), `phone:1` (phone in hand), `dark:1` (no power), `police:1` (blue and red light), `gap:1` (seen through a chained door), `min` (seconds), `label` (name above the caption), `fx` (sounds, `"hit@0.5"` or `"piano@0:3"` for start and length).

**Moves:** panic read grieve startle relief horror question recoil hopeful dread lookback scream greet shout talk explain whisper plead angry laugh think smirk stare listen shock cry happycry nod gentle search run cough stand

**How to speak:** normal whisper loud slow door door_dark call call_loud

**Sounds:** hit boom buzz message thunder doorbell heartbeat ringtone airport riser creak lock knock steps siren tick powerdown piano traffic whoosh

**Characters:** see `cast.json`. **Places:** see `rooms.json`.
