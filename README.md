# HW Joke reels (@yes.dear.toons)

Faceless husband-and-wife joke Shorts/Reels, drawn with code (warm living-room stick figures)
and voiced for free. Every reel is a folder in `reels/`.

## Make a reel (no installs needed)

1. Open the **Actions** tab, pick **Make reel**, press **Run workflow**.
2. Choose the reel folder (for example `01-whats-the-date`) and the voices:
   - `gemini`: Gemini voices (wife Kore, husband Puck). Needs the `GEMINI_API_KEY` secret below.
   - `edge`: free Microsoft Indian English voices. No key needed.
   - `uploaded`: uses a `dialogue_raw.wav` you made in Google AI Studio and added to the reel folder.
3. Wait about 8 to 10 minutes. Open the finished run and download the video under **Artifacts**.

Tick **preview_only** to make just the first 8.5 seconds when you only want to check the voices.

## One-time setup: add your Gemini key (stays secret)

1. Get a free key at https://aistudio.google.com/apikey
2. In this repo: **Settings > Secrets and variables > Actions > New repository secret**
3. Name: `GEMINI_API_KEY`, Secret: paste the key, press **Add secret**.

Never paste the key into a file in this repo or into a chat.

## Inside a reel folder

| File | What it is |
| --- | --- |
| `script.md` | The joke, written for people |
| `voices.json` | Each spoken line, who says it, and how |
| `timeline.json` | Caption cards and timing (refitted to the real voices on every run) |
| `animation/` | The drawing and acting code for this joke |
| `make_voices.py`, `retime.py`, `make_audio.py`, `render_parallel.py`, `build_video.py` | The pipeline steps, see `RUN.md` |

A new joke gets a new folder: copy an existing one, then change the script, the lines,
the caption cards and the acting in `animation/scene.py`.

## Free minutes

Private repos get 2,000 free GitHub Actions minutes a month (about 200 full reels).
Public repos get unlimited free minutes.
