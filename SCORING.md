# Comedy gate and score

Vishnu's rule (2026-12-15): **audit the comedy before you build.** A familiar situation is not a joke.
Reel 03 "Whose sambar is better?" scored 32/35 on the old viral rubric (it rewarded relatable, shareable,
easy-to-animate situations) but was not funny: viewers could guess the ending, and the twist needed three
steps of logic. So every idea, and then every finished script, must pass this gate before anything is built.

## Step 1. The gate (pass or fail)

Write these down for the idea (in the done-log row's "Gate" notes for the one you build):

1. **Punchline:** the exact last line, in one sentence. The laugh must sit in its last few words.
2. **Guess test:** from the setup alone, write the 3 endings a viewer would most likely expect.
   If the punchline is one of them, or close to one, it FAILS.
3. **One-step test:** a viewer gets the laugh in one step of thought, in under a second, without
   needing to notice a small prop or work out who was insulted. If it needs two or more steps, it FAILS.
4. **Victim test:** it is clear who the joke is on, and nothing after the punchline contradicts it
   (in sambar, he escaped with a clever line and was then punished anyway). If muddled, it FAILS.
5. **Not a stock joke:** if it is a well-known forward or meme ("saved as Bank", "you never listen" / "what?",
   "I'm fine"), it FAILS unless it has a fresh twist on top.

6. **Simple at one listen** (Vishnu, 2026-12-24: "Listener should understand without much complexity"): a first-time
   listener, hearing it once and not reading captions, gets both the setup and the punchline. It FAILS if any of these is not true:
   - One situation, said plainly in the first line. No riddle to solve, no back story to guess. The story may move once
     in time or place ("3 nights later"), with a card on screen that says so.
   - At most 10 words per spoken line. The whole reel is at most about 75 words, in up to 12 short lines.
   - Everyday words only: no jargon, and no technical rule the listener must know for the punchline to work.
   - The punchline lands from the line just before it. A callback to an earlier line may make it richer, but nobody
     should need to remember it to laugh.
   - You can retell the whole joke in one or two short sentences.

7. **Depth** (Vishnu, 2026-12-27: "Being easy to understand does not mean shallow"): simple words, but something true
   underneath. It FAILS if any of these is missing:
   - **A specific truth:** one precise thing couples do or feel, written as one sentence that starts "In a marriage, ...".
     "Wives shop a lot" is a cliche; "the question that irritates you every night is the one you miss when she's away" is a truth.
   - **A build-up of 2 or 3 beats:** each beat changes something (a position taken, then tested, then turned around).
     Setup plus one comeback is a one-line gag, not a reel.
   - **A layered or revealing punchline:** the laugh is instant, and it also shows something about them (who really needs
     whom, what they were hiding, that the other one was right all along).
   - **The next-day test:** take the last line away. Is there still a small story worth telling? If nothing is left, it is a gag.
   Depth comes from the situation, never from harder words, extra facts or a longer explanation (test 6 still applies).

8. **Relatable** (Vishnu, 2026-12-27: how much viewers connect the situation to their own life is crucial for a reel's success):
   most married couples in India instantly think "this is us". It FAILS if any of these is not true:
   - **Lived it:** the situation, or the habit behind it, happens in most homes, in an ordinary week or every season. An
     imagined question is fine if the habit it reveals is everyday (reel 18: lost in a crowd is imagined, bargaining is not).
   - **First line:** viewers recognise the situation or the feeling from the first line, before any joke.
   - **Both sides:** a wife can say "he does this" and a husband can say "she does this", or both see themselves in it.
   - **Tag test:** you can finish "Tag the one who always ..." with a real, specific habit from the reel.
   Relatable is needed but never enough: a familiar situation with a guessable ending still fails test 2 (sambar, reel 03).

**Length:** aim for 30 to 40 seconds, never over 60 (Vishnu, 2026-12-27). Longer only to give the build-up its beats, never
to pad: a 25-second reel that passes test 7 is fine. `retime.py` stops the build above 60 seconds.

An idea that ends on "silence", "wrong answer" or "she glares" is a situation, not a joke: it fails test 2.

## Step 2. Comedy score (only for ideas that pass), each 1 to 5, total out of 30

| Code | Factor | 5 means |
| --- | --- | --- |
| Su | Surprise | Nobody sees the punchline coming, yet it feels inevitable afterwards |
| P | One-step punch | The laugh is instant, carried by the last 2 to 4 words |
| F | Fresh detail | A specific detail viewers haven't seen in a hundred couple reels (a number, a brand, a very Indian specific) |
| R | Relatable | Almost every Indian married couple has lived it, this month (4 = most couples; 3 = some couples) |
| S | Share/tag | Viewers will send it: "this is literally us", "tag your husband" |
| D | Depth | A precise truth about marriage, built over 2 or 3 beats, and the punchline reveals something about them |

An idea needs **Su 4+, P 4+, R 4+ and D 4+** to be built. Ties: higher R, then D, then Su.
An idea that passes tests 1 to 6 and 8 but has D 3 or less is marked `thin`: keep it, and deepen it before it can be built
(what is the truth under it? what is the beat before, and the beat after?). Then score it again.
Score honestly and coldly: when in doubt, round down. Most ideas should fail; that is the point.

## Step 3. Script audit (after writing script.md, before voices or rendering)

Re-run the gate on the written script, reading it as a stranger who sees only the lines before the punchline:
- Is the punchline still a surprise, still the very last words, still one step?
- Is it simple at one listen (gate test 6)? Count the words per line and check every point again on the final lines.
- Is it deep enough (gate test 7)? Name the truth, the beats and what the punchline reveals. A one-line gag FAILS here.
- Is it relatable (gate test 8)? Write the "Tag the one who always ..." line in script.md; if you can't, it FAILS.
- Can every line be cut shorter? Cut any line the punchline doesn't need (8 to 12 short lines for a 30 to 40 second reel).
- Is there a second ending after the punchline (an end card that restates or contradicts it)? The end card
  may only add a short tag that makes it funnier; otherwise make it text only or drop it.
If the script fails, rewrite it once. If it still fails, drop the idea (status `cut`) and take the next one.

## Other rules
- Double meaning is rare: at most one reel in any 7 days, and at most 1 new double-meaning idea per day
  (Vishnu, 2026-12-15). Double meanings must resolve clean (safe for YouTube Shorts, Instagram, family audience).
- Don't use the same angle two days in a row (see done-log.md). Angles: Logical vs emotional, Home fights,
  Married-life truths, Role swap, Then vs now, Phone/WhatsApp life, Misheard words, Festival/season, Me vs my wife, Expectation vs reality, Money/EMI,
  Food, Travel, Health/fitness, Tech gap, Cricket vs serials, Work from home, Sleep/bedroom, Memory, Chores/maid,
  Shopping, Social media, Inner voice (says vs thinks), Old age (same fights at 70), Wholesome middle-class love,
  plus new ones. In-laws, kids, neighbours and the doctor need side characters (paused until Vishnu restarts that work).
- **Me vs my wife** (Vishnu, 2026-12-20): one scenario, how each of them behaves, told by the husband ("Me: ... My wife: ...").
  A list of differences is an observation, not a joke: it only passes if it ends on a twist (her habit turns out to serve
  him, or the comparison turns back on him). Built with the normal template: caption cards headed "ME" / "MY WIFE", his
  line then hers, then the twist as the last line.
- Once real view counts are in done-log.md, check the gate's calls against them and adjust.

Where to look for fresh ideas: festivals and the season coming up (New Year, Pongal, Valentine's Day, IPL, exams,
weddings), Indian household staples (pressure cooker, maid's leave, in-laws' visit, EMI, kids' homework),
phone/WhatsApp life, cricket, food, shopping sales, travel, role swaps, "then vs now", misheard words.
