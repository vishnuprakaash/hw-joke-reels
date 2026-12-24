#!/usr/bin/env python3
"""Make the two voices line by line -> dialogue_raw.wav.

usage: make_voices.py [--engine gemini|edge]
  gemini (default): free Gemini Flash TTS, needs GEMINI_API_KEY in the environment (never commit it).
  edge:             free Microsoft edge-tts voices, no key needed (pip install edge-tts).
The lines, voices and acting notes live in voices.json next to this file. Each line
is made separately so the joke timing is fully controlled afterwards by retime.py.
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
# 3.1 first: gemini-3.8-flash-tts reads the 'Say ...:' acting note aloud
MODELS = ['gemini-3.1-flash-tts-preview', 'gemini-3.8-flash-tts', 'gemini-2.5-flash-preview-tts']
CFG = json.loads((ROOT/'voices.json').read_text())


class RateLimited(RuntimeError):
    pass


def gemini_retry(model, voice, text, tries=8):
    """The free tier allows only a few TTS requests a minute: wait and retry on HTTP 429."""
    for n in range(tries):
        try:
            return gemini(model, voice, text)
        except RateLimited as e:
            m = re.search(r'retry in ([0-9.]+)s|"retryDelay": "([0-9.]+)s"', str(e))
            wait = float(next(g for g in m.groups() if g)) + 2 if m else 25
            if 'PerDay' in str(e) or n == tries-1:
                raise
            print(f'rate limited, waiting {wait:.0f}s', file=sys.stderr); time.sleep(wait)


def gemini(model, voice, text):
    body = {'contents': [{'role': 'user', 'parts': [{'text': text}]}],
            'generationConfig': {'responseModalities': ['AUDIO'],
                                 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}
    req = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
        data=json.dumps(body).encode(), method='POST',
        headers={'x-goog-api-key': os.environ['GEMINI_API_KEY'], 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            part = json.load(r)['candidates'][0]['content']['parts'][0]['inlineData']
    except urllib.error.HTTPError as e:  # show Google's reason (never the key)
        msg = e.read().decode(errors='replace')
        raise (RateLimited if e.code == 429 else RuntimeError)(f'HTTP {e.code}: {msg[:1500]}') from None
    return base64.b64decode(part['data'])


# Sounds TTS voices read out as letters (measured 2026-12-16, edge-tts Neerja/Prabhat + Whisper):
# "Hmmmm" -> "H-M-M-M-M", "Tsk" -> "T-S-K". Spell sounds the way the voices say them.
SAFE_SOUNDS = [
    (r'\b[Hh]m{3,}\b', 'Hmm'),     # Hmmm/Hmmmm -> Hmm
    (r'\b[Mm]{3,}\b', 'Hmm'),      # Mmm -> Hmm (edge says "um")
    (r'\b[Tt]sk+\b', 'Tch'),       # Tsk -> spelled T-S-K
    (r'\b[Hh]a ha ha\b', 'Hahaha'),
]


def speakable(text):
    import re
    for pat, rep in SAFE_SOUNDS:
        text = re.sub(pat, rep, text)
    return text


def edge(line, raw):
    voice = CFG['edge_voices'][line['speaker']]
    subprocess.run([sys.executable, '-m', 'edge_tts', '--voice', voice, '--text', speakable(line['text']),
                    f"--rate={line.get('edge_rate', '+0%')}", f"--pitch={line.get('edge_pitch', '+0Hz')}",
                    '--write-media', str(raw)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', choices=['gemini', 'edge'], default='gemini')
    ap.add_argument('--fallback-edge', action='store_true', help='if Gemini fails (quota), use edge-tts instead')
    a = ap.parse_args()
    if a.engine == 'gemini' and a.fallback_edge:
        try:
            return make(argparse.Namespace(engine='gemini'))
        except (SystemExit, Exception) as e:
            print('Gemini voices failed, falling back to edge-tts:', e, file=sys.stderr)
            a.engine = 'edge'
    make(a)


def make(a):
    if a.engine == 'gemini' and not os.environ.get('GEMINI_API_KEY'):
        raise SystemExit('GEMINI_API_KEY is not set (add it as a repository secret), or use --engine edge')
    out = ROOT/'audio'/'voice_lines'; out.mkdir(parents=True, exist_ok=True)
    model = None
    files = []
    # the end card can be voiced too (voices.json "ending"); it is made last and placed by retime.py
    for i, line in enumerate(CFG['lines']+([CFG['ending']] if CFG.get('ending') else [])):
        who = line['speaker']
        raw = out/f'{i+1}_{who}.bin'
        if a.engine == 'edge':
            edge(line, raw); data = raw.read_bytes(); model = 'edge-tts'
        else:
            for m in ([model] if model else MODELS):
                try:
                    data = gemini_retry(m, CFG['gemini_voices'][who], f"{line['style']}: {speakable(line['text'])}"); model = m; break
                except Exception as e:  # try the next model name
                    print('model', m, 'failed:', e, file=sys.stderr)
            else:
                raise SystemExit('no Gemini TTS model worked')
            raw.write_bytes(data)
        wav = out/f'{i+1}_{who}.wav'
        # Gemini returns raw 24 kHz PCM; edge-tts returns mp3 (ffmpeg detects it)
        raw_pcm = a.engine == 'gemini' and data[:4] != b'RIFF'
        inp = ['-f', 's16le', '-ar', '24000', '-ac', '1', '-i', str(raw)] if raw_pcm else ['-i', str(raw)]
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *inp, '-ar', '48000', '-ac', '1',
                        '-af', 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,'
                               'silenceremove=start_periods=1:start_threshold=-50dB,areverse,'
                               'loudnorm=I=-18:TP=-2:LRA=11,aresample=48000', str(wav)], check=True)
        files.append(wav); print('line', i+1, who, 'ok via', model)
    # join with 1.2 s gaps so retime.py can find the lines
    gap = ROOT/'audio'/'gap.wav'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i',
                    'anullsrc=r=48000:cl=mono', '-t', '1.2', str(gap)], check=True)
    seq = []
    for f in files: seq += [f, gap]
    lst = ROOT/'audio'/'join.txt'; lst.write_text(''.join(f"file '{f}'\n" for f in seq))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                    str(ROOT/'dialogue_raw.wav')], check=True)
    spans, t = [], 0.
    for f in files:
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                                 capture_output=True, text=True, check=True).stdout)
        spans.append([round(t, 4), round(t+d, 4)]); t += d+1.2
    (ROOT/'dialogue_raw.lines.json').write_text(json.dumps(spans)+'\n')
    (ROOT/'audio'/'engine.txt').write_text(a.engine+'\n')  # check_speakers.py needs to know
    print('dialogue_raw.wav ready via', model)


if __name__ == '__main__':
    main()
