# Reel 03: "Whose sambar is better?" (B10 warm, code engine)
Look approved by Vishnu on 2026-12-13 (do not restyle). Lines and voices: voices.json. Script: script.md.

Easiest: GitHub > Actions > "Make reel" > Run workflow.

By hand (python3 with pillow numpy scipy edge-tts, plus ffmpeg):
1. Voices:  `python3 make_voices.py` (Gemini, needs GEMINI_API_KEY) or `python3 make_voices.py --engine edge` (free, no key)
   (or put an AI Studio WAV here as dialogue_raw.wav: the six lines separated by ~1 s pauses)
2. Fit picture timing to the voices:  `python3 retime.py dialogue_raw.wav`
3. Music + SFX + dialogue mix:        `python3 make_audio.py`
4. Preview first part:  `python3 render_parallel.py 0 8.5 preview.mp4 && python3 build_video.py --picture preview.mp4 --output preview_voiced.mp4`
5. Full render:         `python3 render_parallel.py && python3 build_video.py --output 03-whose-sambar.mp4`
