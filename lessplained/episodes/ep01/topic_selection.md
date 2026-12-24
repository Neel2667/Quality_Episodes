# Topic Selection & Duplicate Check — Lessplained Ep01

## 1. Live Duplicate Audit (Verified 2026-12-24)

### Live Google Sheet (`https://docs.google.com/spreadsheets/d/1ew81ivEAmElaWi7EygYbgsMmPWIvJ7UwQuFqtvVILso/export?format=csv&gid=0`)
- Observed rows: **1 row** in `Sheet1`:
  1. `The Lake That Killed 1,746 People Overnight | Globalwire` (Lake Nyos, Cameroon, 1986).
- **Reservation Note:** Sheet appears read-only via `fetch_page`; reservation logged locally in `run_manifest.md` and `lessplained/brand/TOPICS.json`.

### Live `@Lessplained` YouTube Channel Audit (`youtube.com/@Lessplained`, `/videos`, `/shorts`)
Observed 25 existing published videos/Shorts (all checked semantically for exact matches and close synonyms):
1. QWERTY keyboard (`1873 Truth`)
2. Childhood amnesia (`Why You Remember Nothing Before Age 3`)
3. Solar corona temperature (`The Sun's Air Is 300× Hotter`)
4. Conical train wheels (`Why 1,000 Tonnes of Train Never Leave the Rails`)
5. Antikythera mechanism (`The 2,000-Year-Old Shipwreck Computer`)
6. Taipei 101 tuned mass damper (`660-Tonne Golden/Steel Ball`)
7. Shazam audio fingerprinting (`3 Seconds Over Crowd Noise`)
8. Chocolate bar solar irradiance (`Measures Light`)
9. How clouds make rain
10. Color psychology (`How do colors influence our feelings?`)
11. How plants grow
12. Why we have seasons
13. How sounds travel through air
14. How babies learn to talk
15. Airplane window breather hole & square windows
16. Eiffel Tower thermal expansion (`+15 cm Every Summer`)
17. Why time feels faster as you age
18. Why manhole covers are never square
19. Ramen styles explained
20. Where your text message actually goes
21. How cats always land on their feet
22. Why we forget things over time
23. How ears keep you balanced
24. Maggot debridement therapy
25. Why people follow rules in a game

---

## 2. Candidate Brainstorm & 5-Factor Scoring (0–10 each, threshold >= 40/50)

*Banned generic textbook/Wikipedia topics excluded by policy.*

| # | Candidate Topic | Domain | 1. Familiarity | 2. Visual Paradox | 3. Human/Historical Story | 4. Mechanism Depth | 5. 3-Short Richness | Total (/50) | Duplicate Check | Decision |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: | :---: | --- | --- |
| 1 | **The 1962 Cave Experiment That Proved Your Body Clock Isn't 24 Hours (Michel Siffre)** | Human Biology / Chronobiology / Strange History | 10 | 10 | 10 | 10 | 9 | **49** | **Clear** (zero overlap with sheet or 25 channel videos) | **SELECTED** |
| 2 | **Why Astronauts' Fluids Boil at 19,000 Meters (The Armstrong Limit & 1966 Jim LeBlanc Vacuum Accident)** | Space Physics / Human Biology | 9 | 10 | 10 | 10 | 9 | **48** | Clear (distinct from airplane window hole/short) | Runner-up |
| 3 | **The 1919 Boston Molasses Flood That Rewrote American Building Codes** | Strange History / Engineering Physics | 9 | 10 | 10 | 9 | 9 | **47** | Clear | Runner-up |
| 4 | **Why 1904 NYC Subway Workers Got the Bends — And Why Rising Slower Made It Worse** | Hidden Engineering / Human Physiology | 8 | 9 | 10 | 9 | 9 | **45** | Clear | Runner-up |
| 5 | **The 1986 Cameroon Lake Gas Cloud That Killed 1,746 People Overnight** | Disaster / Geochemistry | 9 | 10 | 10 | 9 | 9 | *REJECTED* | **EXACT MATCH** on live Google Sheet (`The Lake That Killed 1,746 People Overnight`) | **REJECTED** |

---

## 3. Selected Topic & Curiosity Rationale

**Chosen Topic:** **Michel Siffre's 1962 Scarasson Cave Experiment & Why Your Internal Body Clock Isn't 24 Hours**

### Why It Scores 49/50 for `@Lessplained`
1. **Universal Familiarity (10/10):** Every viewer sleeps, hits snooze, feels groggy on Monday morning, or loses track of time on vacation. Zero niche barrier — instant personal stakes in 0.5 seconds.
2. **Instant Visual Paradox (10/10):** Frame 1 shows a lone scientist inside a freezing pitch-black glacier cave in 1962 holding a diary that reads **August 20**, while outside the rock wall the real calendar reads **September 14** — he lost **25 days** of reality (and **5 minutes** passed every time he tried to count **120 seconds**!).
3. **Concrete Human / Historical Story (10/10):** 23-year-old French geologist **Michel Siffre** descending 130 meters into **Scarasson Void** on **July 16, 1962**, living 63 days beside a freezing Alpine glacier with no watch and no calendar — followed by his **1972 NASA-backed 205-day Midnight Cave experiment** in Texas.
4. **Hidden Mechanism Depth (10/10):** Five escalating layers with a built-in Veritasium misconception flip:
   - *Ego Trap:* "Your body has a 24-hour clock." -> **Wrong!** In 1999, Harvard's Charles Czeisler proved in *Science* that the true intrinsic human clock averages **24.18 hours (~24h 11m)** — NOT 24.00 and NOT 25.00!
   - *Hidden Eye Sensor:* Discovered in 2002 by David Berson & Samer Hattar (*Science*): **melanopsin retinal ganglion cells** (~1–2% of eye cells) that don't see images at all — they only detect **~480 nm blue light** to reset your brain.
   - *Master Brain Pacemaker:* **Suprachiasmatic Nucleus (SCN)** — two tiny clusters of ~10,000 neurons each above your optic chiasm.
   - *Nobel-Winning Cell Gears:* **2017 Nobel Prize** (Hall, Rosbash, Young) — `PER` & `TIM`/`CRY` proteins rising at night and shutting off their own DNA every day inside nearly every organ.
   - *Real-World Breakage:* Why **200 lux** indoor room light cuts melatonin by **~71%** (Harvard/Brigham), why **>50% of totally blind people** drift on a non-24-hour cycle, why shift work carries a WHO/IARC **Group 2A** hazard warning, and why Monday morning feels like **social jet lag**.
5. **3-Short Angle Richness (9/10):**
   - `short_1` (**Shock Paradox**): The 23-year-old who lost 25 days in an ice cave (1962 Scarasson Void, seamless loop).
   - `short_2` (**Hidden Mechanism**): Your body clock isn't 24 hours — it's 24 hours and 11 minutes, anchored by blind-to-images blue-light sensors in your eyes!
   - `short_3` (**Extreme Scale / Historical Twist**): What happens when a human actually lives on a 36-hour day — from NASA's 1972 Texas cave to the 2017 Nobel Prize!
