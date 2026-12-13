#!/usr/bin/env python3
"""Make the two voices line by line -> dialogue_raw.wav.

usage: make_voices.py [--engine gemini|edge]
  gemini (default): free Gemini Flash TTS, needs GEMINI_API_KEY in the environment (never commit it).
  edge:             free Microsoft edge-tts voices, no key needed (pip install edge-tts).
The lines, voices and acting notes live in voices.json next to this file. Each line
is made separately so the joke timing is fully controlled afterwards by retime.py.
"""
import argparse, base64, json, os, subprocess, sys, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
MODELS = ['gemini-3.8-flash-tts', 'gemini-3.1-flash-tts-preview', 'gemini-2.5-flash-preview-tts']
CFG = json.loads((ROOT/'voices.json').read_text())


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
        raise RuntimeError(f'HTTP {e.code}: {e.read()[:300].decode(errors="replace")}') from None
    return base64.b64decode(part['data'])


def edge(line, raw):
    voice = CFG['edge_voices'][line['speaker']]
    subprocess.run([sys.executable, '-m', 'edge_tts', '--voice', voice, '--text', line['text'],
                    f"--rate={line.get('edge_rate', '+0%')}", f"--pitch={line.get('edge_pitch', '+0Hz')}",
                    '--write-media', str(raw)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', choices=['gemini', 'edge'], default='gemini')
    a = ap.parse_args()
    if a.engine == 'gemini' and not os.environ.get('GEMINI_API_KEY'):
        raise SystemExit('GEMINI_API_KEY is not set (add it as a repository secret), or use --engine edge')
    out = ROOT/'audio'/'voice_lines'; out.mkdir(parents=True, exist_ok=True)
    model = None
    files = []
    for i, line in enumerate(CFG['lines']):
        who = line['speaker']
        raw = out/f'{i+1}_{who}.bin'
        if a.engine == 'edge':
            edge(line, raw); data = raw.read_bytes(); model = 'edge-tts'
        else:
            for m in ([model] if model else MODELS):
                try:
                    data = gemini(m, CFG['gemini_voices'][who], f"{line['style']}: {line['text']}"); model = m; break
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
                        '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                               'silenceremove=start_periods=1:start_threshold=-45dB,areverse', str(wav)], check=True)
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
    print('dialogue_raw.wav ready via', model)


if __name__ == '__main__':
    main()
