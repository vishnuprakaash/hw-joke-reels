# Toon reel template (the page's look from 2026-12-16)

Big-head toon husband and wife (thick black outline, expressive eyes and brows, stick arms) drawn over a
realistic 3D room at night. Vishnu approved this look on 2026-12-16; every new reel uses it. Do not restyle.

New reel: `cp -r templates/toon-reel reels/NN-short-name`, then write only these files (no Python changes needed):
`script.md`, `voices.json`, `timeline.json`, `caption.txt`, `RUN.md`. Copy the shape of the newest toon reel
(first one: `reels/05-meme-forward`).

## timeline.json
- `room`: a picture in `rooms/` (`kitchen`, `living`, `bedroom`). Pick the one the story needs.
- `cast`: `{"husband": {"spot": "left"}, "wife": {"spot": "right"}}`. Spots: `left`, `right` (standing).
  `seat_left` / `seat_right` (sitting, smaller, camera zooms in) exist in `living` and `bedroom`; seat BOTH or neither.
- `opening`: acting before line 1. Each line's `acting` starts just before the line. `beats` change acting inside a line:
  `{"card": 1, ...}` (when caption card 1 appears), `{"after": 0.6, ...}` (seconds after the line starts),
  `{"at_end": 0.2, ...}` (after the line ends). `ending.acting` plays under the end card.
- Acting keys (any subset, the rest carry over):
  - `face`: neutral, happy, excited, smug, annoyed, angry, nervous, shocked, sad, deadpan, sweet, thinking, guilty, love
    (angry adds a vein, nervous/guilty add sweat, excited adds sparkles, sweet adds blush, love adds hearts)
  - `pose` (the body too, not only the arms): idle, hips, point, crossed, shrug, scratch, facepalm, phone, hands_up, explain,
    chin, raise, plead, oops, offer, call (phone at the ear), lean_in (hands on hips, into the partner's face), lean_back (recoil), turn_away (arms
    crossed, back half turned), slump, wave, stop (palm out), count (finger up, ticking off points), heart (hands on heart),
    victory (fist up)
  - `move` (one short move on top of the pose, once): nod, shake, jump, laugh, stomp
  - `walk`: "in" (up to the partner), "home" (own spot), "out" (off the screen on the own side), or an x in pixels. A walk
    takes about 0.5 to 1.5 s, and the pose set at the same time plays while walking. People never walk through each other.
    Standing spots only. In `opening`, `"enter": true` makes the person walk in as the reel begins.
  - `gesture`: false keeps the hands still while speaking (for a cold, flat line)
  - `prop` (in the hand nearer the partner): phone, ladle, cup, remote, paper, blank (empty sheet), cash, rose, spoon, laddu, or null
  - `look`: down, up, away, camera, or null (looks at the partner)
  - `marks`: list of sweat, vein, blush, tear, question, exclaim, sparkle, hearts, zzz ([] clears extra marks)
  - `exit`: true makes the person run out of the picture and stay gone (e.g. to check the door); `walk: "out"` is the calm version
- Mouths open and close with the real voice; blinking, breathing and the camera push before the punchline are automatic.
- An `idle` person talks with the hands during their own lines, and every pose gets small beats with the voice. The body also
  follows the face (shocked pulls back, sad sinks) and nobody stands frozen. All automatic.
- Give each reel 1 or 2 big body moments (a walk, a jump, a lean_in) and place the biggest on the reveal. Example beat:
  `{"at_end": 0.1, "wife": {"walk": "in", "face": "smug", "pose": "idle"}, "husband": {"pose": "oops", "move": "jump"}}`
- The joints, poses and motion live in `animation/skeleton.py`; a new pose is one line in `POSES` there.
- `sfx`: `{"line": "w2", "at": "end"|"start", "card": 1, "offset": 0.1, "kind": ...}`. Kinds: pluck, sting, rise,
  plink, thud, clink, whoosh, pop, cloth, whistle (pressure cooker), ring (phone). Music stops after the second-to-last line and
  a clock ticks through the silent beat; a comic button plays on the end card.
- Caption `cards` and `ending.lines` work exactly as in reels 01 to 04 (`[lead, highlight, tail]`).
- `board` (optional, from reel 09): a whiteboard on the wall for chart / "types of" jokes. Items (text, circle, line, arrow)
  appear on a caption card or at a line's start/end and draw on like a marker; see the docstring at the top of
  `animation/scene.py` and `reels/09-types-of-husbands/timeline.json`. Box [190, 480, 890, 990] fits between the captions
  and the heads; hide the board title with `"hide": {"ending": true}` so the end card can sit over it.

- `chat` (optional, from reel 10): a close-up of a phone message (picture + text + time) that pops up between the captions
  and the heads, with a `label` (e.g. "Forwarded many times") that can land later on the punchline. See the docstring in
  `animation/scene.py` and `reels/10-good-morning/timeline.json`.

- `luggage` (optional, from reel 11): suitcases and a backpack on the floor for travel jokes, each with an optional paper
  tag (e.g. "HIS") that pops on at the punchline. See the docstring in `animation/scene.py` and
  `reels/11-packing-for-goa/timeline.json`.

- `split` (optional, from reel 17): a phone call. A dark card ("3 nights later"), then the screen splits with each person
  alone in their own room. Needs a room with seats (`living`, `bedroom`) on both sides. See the docstring in
  `animation/scene.py` and `reels/17-did-you-lock-the-door/timeline.json`.
- `gap_before` on a line sets the silence before it in seconds (otherwise retime.py decides).

## Voices for longer reels
More than 7 lines: give each line a short `tag` in voices.json and add `batch_style` (see reel 17). make_voices.py then
records all of one person's lines in one Gemini request (2 requests a reel) and cuts them apart at the pauses.

## Local check (no Gemini quota spent)
`python3 fake_voices.py && python3 retime.py dialogue_raw.wav && python3 animation/render.py --contact 0.5,3,6,9,12,15,18 --output /tmp/contact.jpg`
Look at the contact sheet, then delete `dialogue_raw.wav`, `dialogue_raw.lines.json` and `audio/` before committing.

## Before rendering real voices
`python3 check_audio.py && python3 check_transcript.py && python3 check_speakers.py`. The last one (needs `pip install sherpa-onnx`)
compares every line with the approved husband and wife voices in `speaker_refs.json` and fails on a wrong or swapped voice.

## A new room
Only when a joke needs a place we don't have (e.g. a car, a balcony, a restaurant). In a cloud session:
`python3 -m venv /tmp/bv && /tmp/bv/bin/pip install bpy` (Blender as a Python module, free, Python 3.13), add a
`build_<name>()` function to `rooms/build_room.py` modelled on the others, register it in the dict near the bottom, and run
`/tmp/bv/bin/python rooms/build_room.py <name> 540 960 32 /tmp/prev.png` to preview, then
`/tmp/bv/bin/python rooms/build_room.py <name> 1080 1920 128 rooms/<name>.png` (about 5 minutes on 4 cores).
It also writes `rooms/<name>.json` (seat positions). Commit both.
