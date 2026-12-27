# Reel 17: "Did you lock the door?" (toon look, data-driven)
Look approved by Vishnu on 2026-12-16. Lines and voices: voices.json. Acting, rooms, split screen, captions and sound effects: timeline.json.
The drawing code is shared with templates/toon-reel; the room pictures come from rooms/bedroom.png and rooms/living.png.

Voices already made: `dialogue_raw.wav` (Gemini 2.5 Flash TTS and 3.1 Flash TTS, Kore and Puck, best take of each line).
To re-render without spending quota, run the workflow with voices=uploaded, or by hand
(python3 with pillow numpy scipy sherpa-onnx, plus ffmpeg):
1. Voice check:  `python3 check_speakers.py`
2. Timing:       `python3 retime.py dialogue_raw.wav`
3. Sound:        `python3 make_audio.py`
4. Full render:  `python3 render_parallel.py && python3 build_video.py --output 17-did-you-lock-the-door.mp4`
To make new voices first: `python3 make_voices.py` (Gemini, needs GEMINI_API_KEY).
