"""Acts the lines with Qwen3-TTS VoiceDesign (Apache 2.0): the voice and the feeling are described in words, no real person is copied.
act.py <story folder> <out> <share k/n> <takes>      act.py ref <out> <who> <takes>   records the sample that fixes a character's voice"""
import json, os, sys, time, torch, soundfile as sf; sys.path.insert(0, os.path.dirname(__file__)); from lines import lines
from qwen_tts import Qwen3TTSModel
a, out, b, takes = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(out, exist_ok=True); P = json.load(open('voices.json')); torch.set_num_threads(os.cpu_count())
m = Qwen3TTSModel.from_pretrained(os.environ.get('VOICE_MODEL', 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'), device_map='cpu', dtype=torch.bfloat16)
if a == 'ref': J = {f'ref-{b}': dict(who=b, text=P[b]['sample'], act='Speaks softly and sincerely to someone close.')}
else: k, n = map(int, b.split('/')); L = lines(a); J = {q: L[q] for q in list(L)[k - 1::n]}
for q, l in J.items():
    if os.path.exists(f'{out}/{q}.{takes - 1}.wav'): continue
    torch.manual_seed(100); T = time.time(); ins = f"{P[l['who']]['persona']} {l['act']} Realistic film acting with natural breaths and pauses, not a narrator, not an announcer."; W, sr = m.generate_voice_design(text=[l['text']] * takes, language=['English'] * takes, instruct=[ins] * takes, max_new_tokens=300 if a == 'ref' else 130)
    for t, w in enumerate(W): sf.write(f'{out}/{q}.{t}.wav', w, sr)
    print(q, [round(len(w) / sr, 2) for w in W], 's of sound in', round(time.time() - T), 's |', l['text'], flush=True)
