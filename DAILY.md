# Daily reel recipe (used by the 4 PM scheduled run)

1. Explore: add at least 5 fresh ideas to `ideas.md` (status `new`). Use the idea sources in `SCORING.md`,
   check that none repeat anything in `done-log.md` or `ideas.md`.
   **Comedy gate (Vishnu's rule: audit before you build):** run every new idea through the gate in `SCORING.md`
   (punchline, guess test, one-step test, victim test, not a stock joke). Mark it `pass` or `fail` with a short reason,
   and give passing ideas the comedy score (Su, P, F, R, S, out of 25). Re-sort the table: passing ideas first, by score.
   Pick: a `!` idea first, otherwise the highest-scoring `pass` idea with status `new` (Su 4+ and P 4+) whose angle
   differs from yesterday's reel in `done-log.md`. Never build a `fail` idea, however relatable.
   Double meaning is rare (Vishnu, 2026-12-15): pick a "Double meaning" idea only if none of the last 7 reels in
   `done-log.md` was one. When exploring, at most 1 of the day's new ideas may be a double meaning.
2. Copy the newest reel folder to `reels/NN-short-name` (NN = next number). Keep the look exactly:
   B10 warm living room, faceless white figures, wife in saree with hair bun, husband on the sofa,
   speaker-coloured captions (wife pink, husband gold). Do not restyle.
3. Write `script.md` (4 to 6 short lines, 15 to 25 seconds, punchline in the last few words of the last line).
   Then do the **script audit** in `SCORING.md` step 3. If the script fails twice, mark the idea `cut` and go back to step 1's pick.
   Write the punchline and the 3 "expected endings" from the guess test at the top of `script.md`.
4. Write `voices.json` (lines, speakers, acting notes for Gemini, edge rate/pitch). Every acting note must ask for
   "a brisk natural pace, no long pauses" (notes like "slowly" or "with a pause" made reel 03 run 41 s), because the free
   Gemini quota only covers one full run a day.
   Sounds: write them the way voices say them, never with stretched letters. Use "Hmm", "Hm", "Haha", "Phew", "Ooh",
   "Umm". Never "Hmmmm", "Mmm" or "Tsk": the voices spell them out as letters ("H-M-M-M-M" went out in reel 04).
   edge-tts can't say "Ugh" or "Uh" (it says "Oh"/"Ah"); avoid them or reword. make_voices.py also rewrites risky spellings. Add an `ending` entry that voices
   the end card (usually the wife, flat and cold), the same way as reel 01.
5. Write `timeline.json`: one entry per line in the same order, caption cards with the key word highlighted,
   plus an `ending` card. Times can be rough; retime.py refits them to the real voices.
6. Update `animation/scene.py` acting: the cue names must match the new line ids. Reuse poses and props;
   add a small prop only if the joke needs it.
7. Check locally: fake voices with sine bursts, run `retime.py`, then
   `python3 animation/render.py --contact 0.5,3,6,9,12,15,18,21 --output /tmp/contact.jpg` and look at it.
8. Set the idea's status to `done` in `ideas.md`, add a row to `done-log.md` (with the comedy score and the gate notes), commit and push to main.
9. Run the Actions workflow `make-reel.yml` with reel=NN-short-name, voices=gemini, preview_only=false.
   Then put the run link in the done-log row and push again.
   It falls back to free edge-tts voices automatically if the Gemini free quota is used up.
10. Page handle: @yes.dear.toons. Write the post caption to `caption.txt` in the reel folder before pushing
    (the workflow posts the video to Telegram with it), and include it in the final summary: a post caption
    (one funny line, a question that invites comments, 5 to 8 hashtags). Every reel carries the small @yes.dear.toons
    watermark top-left: keep build_video.py from the newest reel folder unchanged.
11. Voice audit (Vishnu, 2026-12-16): the workflow transcribes every voiced line with Whisper (`check_transcript.py`)
    and FAILS before rendering if a line isn't spoken as written (wrong word, letters spelled out). A failed run posts
    nothing to Telegram. Read the failing line in the log, reword it (see the Sounds rule in step 4), push and re-run once.
    Keep `check_audio.py` and `check_transcript.py` in every new reel folder (copied from the newest one).
