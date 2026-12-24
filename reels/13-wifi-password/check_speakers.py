"""Audit the voices before rendering: is every line spoken by the right person's voice?

Reel 13 went out with two husband lines that sounded like the wife: the right voice (Puck) was requested, but Gemini
delivered them in a high, female-sounding voice, and the other checks only look at words and loudness. This check fails
the build when
  1. the speakers in voices.json, timeline.json and script.md do not match line by line, or a voice is swapped, or
  2. a line sounds closer to the other person's voice than to its own (speaker embeddings, compared with the approved
     reference voices in speaker_refs.json). Lines made with edge-tts are checked by pitch instead, because the
     references are Gemini voices.

usage: python3 check_speakers.py [--report-only]
needs: pip install sherpa-onnx scipy   (a 26 MB voice model downloads on first use)
"""
import hashlib, json, re, sys, urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
SR = 16000
MARGIN = .10            # own voice must be at least this much closer than the other one
EDGE_SPLIT_HZ = 180     # edge-tts: husband below, wife above
EXPECTED = {'gemini_voices': {'husband': 'Puck', 'wife': 'Kore'},
            'edge_voices': {'husband': 'en-IN-PrabhatNeural', 'wife': 'en-IN-NeerjaNeural'}}
MODEL_URL = ('https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/'
             'wespeaker_en_voxceleb_resnet34.onnx')
MODEL_SHA = '6928c40c3b5c695352998c261cb6f2250c4e52a991e324c0f63c2e10fe7c31f8'


def model_path():
    p = Path.home()/'.cache'/'hw-joke-reels'/'speaker.onnx'
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(MODEL_URL, timeout=120) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != MODEL_SHA:
            raise SystemExit('speaker model download is damaged or has changed')
        p.write_bytes(data)
    return str(p)


def load(path):
    sr, x = wavfile.read(path)
    if x.ndim > 1: x = x.mean(1)
    x = x.astype(np.float64); x /= np.abs(x).max()+1e-9
    g = np.gcd(sr, SR)
    return resample_poly(x, SR//g, sr//g).astype(np.float32)


def embedder():
    import sherpa_onnx as so
    ex = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=model_path()))
    def embed(x):
        s = ex.create_stream(); s.accept_waveform(SR, x); s.input_finished()
        e = np.array(ex.compute(s)); return e/np.linalg.norm(e)
    return embed


def pitch(x):
    """median pitch in Hz of the voiced parts"""
    n = 1280; win = np.hanning(n); out = []; level = np.sqrt(np.mean(x**2))*.4
    norm = np.fft.irfft(np.abs(np.fft.rfft(win, 4096))**2)[:260]
    for i in range(0, len(x)-n, 160):
        w = x[i:i+n]
        if np.sqrt(np.mean(w**2)) < level: continue
        a = np.fft.irfft(np.abs(np.fft.rfft((w-w.mean())*win, 4096))**2)[:260]/norm; a /= a[0]
        lo, hi = SR//400, SR//70; top = a[lo:hi].max()
        if top < .6: continue
        peaks = [q for q in range(lo+1, hi-1) if a[q] >= .88*top and a[q] >= a[q-1] and a[q] >= a[q+1]]
        if peaks: out.append(SR/peaks[0])
    return float(np.median(out)) if out else 0.


def mapping_errors(cfg):
    bad = []
    who = [l['speaker'] for l in cfg['lines']]
    plan = [l['speaker'] for l in json.loads((ROOT/'timeline.json').read_text())['lines']]
    if who != plan: bad.append(f'speakers differ: voices.json {who}, timeline.json {plan}')
    script = [m.lower() for m in re.findall(r'^\d+\.\s+(HUSBAND|WIFE)\b', (ROOT/'script.md').read_text(), re.M)]
    if script and who != script: bad.append(f'speakers differ: voices.json {who}, script.md {script}')
    for engine, voices in EXPECTED.items():
        if cfg.get(engine) != voices: bad.append(f'{engine} is {cfg.get(engine)}, expected {voices}')
    return bad


def main():
    cfg = json.loads((ROOT/'voices.json').read_text())
    bad = mapping_errors(cfg)
    lines = cfg['lines']+([cfg['ending']] if cfg.get('ending') else [])
    engine_file = ROOT/'audio'/'engine.txt'      # written by make_voices.py
    edge = engine_file.exists() and engine_file.read_text().strip() == 'edge'
    # cut the lines from dialogue_raw.wav, the file the reel is really made from
    x = load(ROOT/'dialogue_raw.wav')
    spans_file = ROOT/'dialogue_raw.lines.json'
    if not spans_file.exists():
        raise SystemExit('dialogue_raw.lines.json is missing: cannot tell which line is whose')
    spans = json.loads(spans_file.read_text())
    if len(spans) not in (len(lines), len(cfg['lines'])):
        raise SystemExit(f'{len(spans)} recorded lines, {len(lines)} lines in voices.json')
    if not edge:
        embed = embedder()
        refs = {w: np.array(v) for w, v in json.loads((ROOT/'speaker_refs.json').read_text()).items()}
    for i, ((a, b), line) in enumerate(zip(spans, lines)):
        who = line['speaker']; other = 'wife' if who == 'husband' else 'husband'
        clip = x[round(a*SR):round(b*SR)]; hz = pitch(clip)
        if edge:
            ok = (hz < EDGE_SPLIT_HZ) == (who == 'husband'); note = ''
        else:
            e = embed(clip); own, oth = float(e@refs[who]), float(e@refs[other])
            ok = own-oth >= MARGIN; note = f'  like {who} {own:.2f}, like {other} {oth:.2f}'
        print(f"line {i+1} {who:7s} {hz:4.0f} Hz{note}  {'ok' if ok else '<-- WRONG VOICE'}  | {line['text']}")
        if not ok: bad.append(f"line {i+1} should be the {who} but does not sound like the {who}: {line['text']}")
    for b in bad: print('FAIL:', b)
    print('speaker check:', 'FAILED' if bad else 'ok')
    if bad and '--report-only' not in sys.argv: sys.exit(1)


if __name__ == '__main__':
    main()
