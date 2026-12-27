# Reel 24: "Four hundred photos" (toon look, data-driven)
Lines and voices: voices.json. Acting, room, captions and sound effects: timeline.json. Room picture: rooms/living.png.

Voices already made: `dialogue_raw.wav` (Gemini TTS, Kore and Puck). To re-render without spending quota, run the workflow
with voices=uploaded, or by hand (python3 with pillow numpy scipy sherpa-onnx, plus ffmpeg):
1. Voice check:  `python3 check_speakers.py`
2. Timing:       `python3 retime.py dialogue_raw.wav`
3. Sound:        `python3 make_audio.py`
4. Full render:  `python3 render_parallel.py && python3 build_video.py --output 24-four-hundred-photos.mp4`
To make new voices first: `python3 make_voices.py` (Gemini, needs GEMINI_API_KEY).
