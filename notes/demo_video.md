# Demo video script (1:50)

**The final video is silent and captioned, and follows this script in shortened form** (94 seconds):
https://github.com/user-attachments/assets/d2b66c1a-51c0-4a64-a796-866786e30f2b

Use the live site or a local copy, light mode, browser at 1366x768 or larger. No F1
footage, logos or team radio.

**Before recording:** open two tabs, so there's no loading on camera.
- **Tab 1:** the replay page with `?race=202502&cut=50` (Chinese GP 2025, 50% cut)
- **Tab 2:** "Was it a good lap to stop?" as it opens (Bahrain GP 2023, NOR, lap 37)

| Time | Show | Say |
|---|---|---|
| **0:00-0:15** What it is | **Tab 1, top of the page.** Point at the two notes. | "Pitwall takes a real Formula 1 race, plays the rest of it a thousand times, and shows where each car could have finished. Two warnings: it's not confirmed on 2025, and it's hindsight, not a forecast." |
| **0:15-0:40** Reading a replay | **Tab 1: Chinese GP 2025, 50% cut.** Point at "lap 28 of 56", then the PIA row: dark bar, light bar, diamond. | "This is the 2025 Chinese Grand Prix, a race the simulator never saw while I built it. It takes over at lap 28 of 56, and it's given the real pit stops and safety cars. The dark bar is the 50% range, the light bar is the 80% range, and the diamond is the real result." |
| **0:40-0:55** A miss | **Same chart, bottom row.** Point at the cross on TSU. | "Fifteen of these sixteen drivers finished inside their 80% range. Tsunoda didn't: the range was 8th to 15th, and the real result was 16th. Misses stay on the page, marked with a cross." |
| **0:55-1:10** A stop with no clear best | **Tab 2: Bahrain GP 2023.** Driver **VER**, stop on lap **36**. Point at "No clear best" and the three assumptions. | "Was it a good lap to stop? For Verstappen's lap 36 stop in Bahrain in 2023, there's no clear best. Earlier laps win only under some tyre assumptions, so it says that instead of picking one." |
| **1:10-1:20** A stop it won't answer | **Tab 2:** turn on **Show all 1,117 stops**. Driver **HAM**, stop on lap **30**. Point at "Can't answer". | "And for Hamilton's lap 30 stop, it won't answer. Another car was within three seconds, and the simulator hasn't passed its check on track position." |
| **1:20-1:42** The 2025 result | **The 2025 results**, top of the page. Point at INCONCLUSIVE, then "What did hold up". | "I froze everything and scored it once, on sixteen races from 2025. The result is inconclusive. Its 80% ranges for finish gaps held 86.8% of real gaps, just over my 86% limit. It did beat a single replay: about 30% less error on positions, and 29% on finish gaps." |
| **1:42-1:50** Close | **Method and limits**, top of the page. | "Every limit and failed check is listed here, and the code is on GitHub." |

**Notes**
- **Don't explain why Tsunoda finished 16th.** The simulator doesn't know, and nothing here checks it.
- **30% and 29% are the only spoken numbers not printed on the page.** They come from the scores in "What did hold up": 0.0735
  against 0.1047, and 8.9 s against 12.6 s.
- **Never say** the simulator is "validated", "passed" or "predicts" a race.
- If you run over, cut the Hamilton row first. Keep the miss and the 2025 result.
