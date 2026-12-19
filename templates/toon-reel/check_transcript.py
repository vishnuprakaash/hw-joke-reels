"""Audit the voices before rendering: transcribe every voiced line with Whisper and compare it
with the script in voices.json. A line that is spoken wrong (e.g. "Hmm" read out as the
letters "H M M") fails the build, so it never reaches Telegram.

usage: python3 check_transcript.py [--report-only]
needs: pip install faster-whisper   (the model downloads on first use)
"""
import difflib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# sounds Whisper may write in different ways: map them all to one token
SOUNDS = [
    (r'^h+m+$|^hm+$|^hum$', 'hmm'),
    (r'^u+h+$|^u+m+$|^e+r+m*$|^a+h+$|^m{3,}$', 'uh'),
    (r'^u+g+h+$|^a+r*g+h+$|^a+a+g*h+$', 'ugh'),
    (r'^(ha)+h?$|^he(he)+$', 'haha'),
    (r'^o+h+$|^o+o+h*$|^oo+$', 'oh'),
    (r'^p+h+e+w+$|^phew$', 'phew'),
    (r'^hu+h+$', 'huh'),
]
NUM = {'0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven',
       '8': 'eight', '9': 'nine'}


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def say(n):
    """4000 -> 'four thousand', 2026 -> 'two thousand twenty six' (Whisper writes digits)"""
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n//10]+('' if n % 10 == 0 else ' '+ONES[n % 10])
    if n < 1000: return ONES[n//100]+' hundred'+('' if n % 100 == 0 else ' '+say(n % 100))
    if n < 1000000: return say(n//1000)+' thousand'+('' if n % 1000 == 0 else ' '+say(n % 1000))
    return str(n)


def words(text):
    text = ' '+text.lower().replace('-', ' ').replace('’', "'")
    text = re.sub(r"\ba (hundred|thousand)", r"one \1", text)
    text = re.sub(r"(\d),(\d)", r"\1\2", text)
    text = re.sub(r"\d+", lambda m: ' '+say(m.group())+' ', text).replace(' and ', ' ')
    out = []
    for w in re.findall(r"[a-z0-9']+", text):
        w = w.strip("'")
        for pat, tok in SOUNDS:
            if re.match(pat, w):
                w = tok; break
        out.append(w)
    return out


def spelled_letters(raw, script=''):
    """True if the transcript has letters read out one by one: 'H M M', 'H-M-M', 'H.M.M.', or an
    all-caps sound like 'HMMM' that the script did not write in capitals"""
    acronyms = re.findall(r"\b[A-Z]{2,}\b", script)  # e.g. EMI, written in capitals to be spelled out
    near = lambda w: any(len(a) == len(w) and sum(x == y for x, y in zip(a, w)) >= len(w)-1 for a in acronyms)
    for a in acronyms:  # an acronym read letter by letter (E-M-I, E.M.I.) is what the script asked for
        raw = re.sub(r"\b" + r"[\s.\-]*".join(a) + r"\b\.?", a, raw, flags=re.I)
    caps = [w for w in re.findall(r"\b[A-Z]{3,}\b", raw) if w not in script and not near(w)]
    return bool(caps) or bool(re.search(r"\b[a-zA-Z]([\s.\-]+[a-zA-Z]\b){2,}", raw)) or bool(re.search(r"\b[A-Z]{2,}[\-.][A-Z]", raw))


def load16k(f):
    """wav -> mono float32 at 16 kHz (avoids faster-whisper's own decoder)"""
    import numpy as np
    from math import gcd
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    sr, x = wavfile.read(f)
    if x.dtype.kind == 'i':
        x = x.astype(np.float32)/np.iinfo(x.dtype).max
    x = x.astype(np.float32)
    if x.ndim > 1:
        x = x.mean(axis=1)
    g = gcd(sr, 16000)
    return resample_poly(x, 16000//g, sr//g).astype(np.float32)


def main():
    from faster_whisper import WhisperModel
    model = WhisperModel('small.en', device='cpu', compute_type='int8')
    cfg = json.loads((ROOT/'voices.json').read_text())
    lines = cfg['lines']+([cfg['ending']] if cfg.get('ending') else [])
    bad = 0
    for i, line in enumerate(lines):
        f = ROOT/'audio'/'voice_lines'/f"{i+1}_{line['speaker']}.wav"
        if not f.exists():
            continue
        segs, _ = model.transcribe(load16k(f), language='en', beam_size=5, condition_on_previous_text=False,
                                   initial_prompt='Hmm. Ugh. Uh. Haha. Phew. Ooh.')
        heard = ' '.join(s.text.strip() for s in segs)
        want_text = line.get('script', line['text'])
        want, got = words(want_text), words(heard)
        want = [w for w in want if w != 'and']; got = [w for w in got if w != 'and']
        # numbers: compare digits and words loosely
        ratio = difflib.SequenceMatcher(None, want, got).ratio()
        spelled = spelled_letters(heard, want_text)
        # every sound in the script (hmm, haha, phew...) must be heard as a sound, not dropped or turned into a word
        sound_toks = {t for _, t in SOUNDS}
        missing = max(0, sum(w in sound_toks for w in want)-sum(w in sound_toks for w in got))
        ok = ratio >= .6 and not spelled and not missing
        bad += not ok
        print(f"line {i+1} {line['speaker']:7s} {'ok  ' if ok else 'FAIL'} match {ratio:.2f}{'  SPELLED OUT' if spelled else ''}{'  SOUND NOT HEARD' if missing else ''}"
              f"\n    script: {want_text}\n    heard:  {heard}")
    print('transcript check:', f'FAIL, {bad} line(s) spoken wrong' if bad else 'ok')
    if bad and '--report-only' not in sys.argv:
        sys.exit(1)


if __name__ == '__main__':
    main()
