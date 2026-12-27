# Daily reel recipe (used by the 4 PM scheduled run)

**Look (Vishnu, 2026-12-16): the B10 warm look is retired. "Same approved look" now means the toon look in
`templates/toon-reel` (reel 05 onwards). The newest reel folder to model on is the newest toon reel; never copy reels 01 to 04.**

0. Built ahead? If `done-log.md` already has a row dated today (a reel built in advance), do NOT build a second reel:
   only do step 1's exploring and scoring, commit, and say in the summary which reel is today's and its run link.
1. Explore: add at least 5 fresh ideas to `ideas.md` (status `new`). Use the idea sources in `SCORING.md`,
   check that none repeat anything in `done-log.md` or `ideas.md`.
   **Comedy gate (Vishnu's rule: audit before you build):** run every new idea through the gate in `SCORING.md`
   (punchline, guess test, one-step test, victim test, not a stock joke, simple at one listen, depth, relatable). Mark it `pass`, `thin` (passes, but Depth 3 or less) or `fail` with a short reason,
   and give passing ideas the comedy score (Su, P, F, R, S, D, out of 30). Re-sort the table: passing ideas first, by score.
   Pick: a `!` idea first, otherwise the highest-scoring `pass` idea with status `new` (Su 4+, P 4+, R 4+ and D 4+) whose angle
   differs from yesterday's reel in `done-log.md`. Never build a `fail` or `thin` idea, however relatable. If no idea has D 4+ and R 4+, deepen a `thin` one first.
   Double meaning is rare (Vishnu, 2026-12-15): pick a "Double meaning" idea only if none of the last 7 reels in
   `done-log.md` was one. When exploring, at most 1 of the day's new ideas may be a double meaning.
2. New look (Vishnu, 2026-12-16; every reel from now on): `cp -r templates/toon-reel reels/NN-short-name` (NN = next number).
   Big-head toon husband and wife over a realistic 3D room at night; read `templates/toon-reel/README.md`. Do not restyle,
   and do not copy reels 01 to 04 (old look). Pick the room the story needs from `rooms/` (kitchen, living, bedroom);
   make a new room only if the joke needs a place we don't have (README explains how).
3. Write `script.md` (8 to 12 short lines, at most 10 words each and about 75 in all, a build-up of 2 or 3 beats, punchline in the last few
   words of the last line). Length: aim for 30 to 40 seconds, never over 60 (Vishnu, 2026-12-27).
   Then do the **script audit** in `SCORING.md` step 3. If the script fails twice, mark the idea `cut` and go back to step 1's pick.
   Write the truth under the joke (one sentence), its beats, the punchline and the 3 "expected endings" from the guess test at the top of `script.md`.
4. Write `voices.json` (lines, speakers, acting notes for Gemini, edge rate/pitch). With more than 7 lines, also add a
   short `tag` to each line and a `batch_style` per person (shape: reel 17): all of one person's lines are then recorded
   in one request, so a long reel still fits the free quota. Every acting note must ask for
   "a brisk natural pace, no long pauses" (notes like "slowly" or "with a pause" made reel 03 run 41 s), because the free
   Gemini quota only covers one full run a day.
   Sounds: write them the way voices say them, never with stretched letters. Use "Hmm", "Hm", "Haha", "Phew", "Ooh",
   "Umm". Never "Hmmmm", "Mmm" or "Tsk": the voices spell them out as letters ("H-M-M-M-M" went out in reel 04).
   edge-tts can't say "Ugh" or "Uh" (it says "Oh"/"Ah"); avoid them or reword. make_voices.py also rewrites risky spellings. Add an `ending` entry that voices
   the end card (usually the wife, flat and cold), the same way as reel 01.
5. Write `timeline.json` (shape: the newest toon reel, first one `reels/05-meme-forward`): `room`, `cast`, `opening`,
   one entry per line in the same order with caption cards (key word highlighted) and `acting` (face, pose, prop, look, marks)
   for both people, `beats` for reactions inside a line (the listener's face on the key word sells the joke), an `ending`
   card with its own acting, and `sfx`. Times can be rough; retime.py refits them to the real voices.
   No Python changes: everything the picture does comes from timeline.json.
6. Make the acting tell the joke with no sound: the punchline's reaction face (shocked, deadpan to camera, smug...) and the
   pose change on the reveal matter more than anything else.
7. Check locally without spending Gemini quota: `python3 fake_voices.py && python3 retime.py dialogue_raw.wav && python3
   animation/render.py --contact 0.5,3,6,9,12,15,18,21 --output /tmp/contact.jpg`, look at it, then delete
   `dialogue_raw.wav`, `dialogue_raw.lines.json` and `audio/`.
8. Set the idea's status to `done` in `ideas.md`, add a row to `done-log.md` (with the comedy score and the gate notes), commit and push to main.
9. Run the Actions workflow `make-reel.yml` with reel=NN-short-name, voices=gemini, preview_only=false.
   Then put the run link in the done-log row and push again.
   It falls back to free edge-tts voices automatically if the Gemini free quota is used up.
10. Page handle: @yes.dear.toons. Write the post caption to `caption.txt` in the reel folder before pushing
    (the workflow posts the video to Telegram with it), and include it in the final summary: a post caption
    (one funny line, a question that invites comments, 5 to 8 hashtags). Every reel carries the small @yes.dear.toons
    watermark top-left: keep build_video.py from the template unchanged.
11. Voice audit (Vishnu, 2026-12-16): the workflow transcribes every voiced line with Whisper (`check_transcript.py`)
    and FAILS before rendering if a line isn't spoken as written (wrong word, letters spelled out). A failed run posts
    nothing to Telegram. Read the failing line in the log, reword it (see the Sounds rule in step 4), push and re-run once.
    `check_audio.py`, `check_transcript.py` and `check_speakers.py` come with the template; keep them.
    **Right voice for every line (Vishnu, 2026-12-24):** `check_speakers.py` fails the build if a line does not sound like its
    speaker (reel 13 went out with two husband lines in a woman-like voice). Run it on every reel, also when rendering in a
    Claude session, before `retime.py`. Never post a reel that fails it: re-record the line. Husband acting notes should say
    "in a low, relaxed male voice, never high or squeaky"; notes like "puzzled", "nervous" or "small" push Gemini's male voice up.
