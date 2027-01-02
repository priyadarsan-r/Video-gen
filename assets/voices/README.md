# Recorded lines
One file for each spoken line, named by `tools/voices/lines.py` from who says it, the words and the acting direction. Change any of these and the line needs a new recording.

Made once, not on every video: `act.py` performs each line from its direction (Qwen3-TTS VoiceDesign, Apache 2.0, voices described in `voices.json`, no real person copied), `match.py` gives each character one steady voice (Chatterbox, MIT), and `pick.py` keeps the best take. A line with no file here is spoken by the older voice.
