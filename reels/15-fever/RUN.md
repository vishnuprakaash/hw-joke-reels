# Reel 15: "Fever" (toon look, data-driven)
Look approved by Vishnu on 2026-12-16. Lines and voices: voices.json. Acting, room, captions and sound effects: timeline.json.
The drawing code is shared with templates/toon-reel; the room picture comes from rooms/kitchen.png.

Easiest: GitHub > Actions > "Make reel" > Run workflow.

By hand (python3 with pillow numpy scipy edge-tts faster-whisper sherpa-onnx, plus ffmpeg):
1. Voices:  `python3 make_voices.py` (Gemini, needs GEMINI_API_KEY) or `python3 make_voices.py --engine edge`
2. Checks:  `python3 check_audio.py && python3 check_transcript.py && python3 check_speakers.py`
3. Fit picture timing to the voices:  `python3 retime.py dialogue_raw.wav`
4. Music + SFX + dialogue mix:        `python3 make_audio.py`
5. Full render:         `python3 render_parallel.py && python3 build_video.py --output 15-fever.mp4`

Voices already made: `dialogue_raw.wav` (Gemini 2.5 Flash TTS, Kore and Puck, several lines per request to save the daily quota).
To re-render without spending quota, skip step 1, or run the workflow with voices=uploaded.
After step 3, set the second caption card of line h1 back to 3.44 s (retime.py puts it at "I cook!", after the wrong pause).
