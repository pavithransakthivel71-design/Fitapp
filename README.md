# IronFuel

A local gym, health and diet app. It runs on your own PC at `http://127.0.0.1:8765`, keeps your data on that PC, and uses the Claude Code CLI on the same PC for its AI features. That means it uses your own Claude login, with no API key.

## Look and feel

- **Your thali (Today).** A steel thali whose three katoris fill as you eat: protein (dal), carbs (rice) and fat (ghee). Calories left sit in the middle. A katori that overflows gets a red rim.
- **Your day so far.** A sun path from 5 am to 11 pm with your meal times, where you are now, and the fasting window when a fast is running.
- **The run chase.** Each day is an over of six balls, one for each part of the day score: food, protein, water, steps, sleep and move. Goal hit = 4, halfway = 1, beating your 4-week best for protein, water or steps = 6. Each week is a chase against a target that starts at 100 and goes up by 5 after every week you win. Tap **See your innings** for the ball-by-ball week, weeks won–lost, best over and sixes.
- **Portions as pictures.** Katori, ladle, large bowl, glass and roti sizes are drawn to scale, and the food sheet shows how the portion fills your protein katori before you add it.
- Colours: marigold, plum, kumkum red and indigo. Type: Yatra One headings and Hind text, both with Devanagari. Light and dark themes.

## Measuring food by weight

When you add a food you can measure it by **Portion**, **Grams** or **Ounces** (for drinks: ml or fl oz). Every food in the list has a serving weight. 231 foods state it in their serving size. For the other 183 (things like "1 samosa" or "1 plate") it is a typical estimate, and the app says "About 1 serving = …" so you know. The app remembers the last way you measured.

## Features

- **Today:** calories-left ring and macro bars, a week navigator for viewing or editing past days, a daily health score (calories, protein, water, steps, sleep, activity), intermittent fasting timer (12:12 to 18:6) with streaks, daily habit checklist with streaks, water, sleep and steps against your goals.
- **Food:** a diary split into Breakfast, Lunch, Snacks and Dinner. Search a built-in database of about 160 Indian and everyday foods with serving sizes, or use favourites and recent foods. Claude can also count a described meal, a meal photo, or a scanned nutrition label (with a good / okay / limit verdict and better options). AI recipe ideas from what you have, a recipe book, and AI day meal plans with a grocery list.
- **Train:** AI-generated weekly plans, or an empty workout built as you go (weights, bodyweight or timed exercises), a live logger with a rest timer, AI form tips, personal records, a 1RM calculator, cardio logging (walk, run, cycle, swim, yoga and more, with estimated calories), and a history you can correct or delete.
- **Fixing mistakes:** tap any logged food to change its portion, macros or meal, delete with Undo, copy yesterday's meal into today, keep your own foods in My foods, log or delete weigh-ins for any date.
- **Coach:** 7- and 30-day progress reports, an AI weekly review or monthly report, and a chat coach that knows your profile and recent logs.
- **Me:** targets (BMR, TDEE, macros, water), steps and sleep goals, weight trend chart, body measurements (waist-to-height and waist-to-hip ratios), habit editor, reminders (water, meals, weigh-in, shown while the app is open), backup and restore.

## Expert skills

`skills/` holds three Claude Code skills. Each AI feature loads the ones it needs into its prompt.

| Skill | Used by |
|---|---|
| `nutrition-coach` | food estimate, meal photo, label scan, recipes, meal plan, weekly review, coach |
| `strength-coach` | workout plan, form tips, coach |
| `health-recovery` | weekly review, coach |

To use them in any Claude Code session as `/nutrition-coach` and the others, copy them to your user skills folder:

```powershell
Copy-Item -Recurse skills\* "$env:USERPROFILE\.claude\skills\"
```

## Requirements

- Python 3.10 or later (standard library only, nothing to `pip install`)
- [Claude Code](https://docs.claude.com/en/docs/claude-code) CLI, signed in: `claude auth login`. Check with `claude auth status`.

## Run

```powershell
python server.py
```

Or double-click `start.bat`. Then open http://127.0.0.1:8765.

**On your phone (same Wi-Fi):** run `python server.py --lan` and open the link it prints. The link carries a private access key.

Set `IRONFUEL_PORT` to use a different port.

## Hosting: local only

IronFuel is built to run on your own PC. Do not deploy it to Vercel, Netlify, GitHub Pages or any other web host:

- The AI features run the Claude Code CLI with the Claude login of the PC the server runs on. A web host has neither.
- Data is saved by `server.py` to a local file. Static and serverless hosts don't run this server or keep its files.
- A hosted URL is public, so your health data and Claude account would be open to anyone with the link.

To use it on your phone, run `python server.py --lan` on your PC and connect over the same Wi-Fi.

## Private Claude artifact edition

The same app also runs as a private Claude artifact, visible only to its owner. Open it in Claude on the web, desktop or phone:

- AI features run on the owner's own Claude plan through the artifact (Claude asks once to allow it).
- Data is saved to the owner's private area of the artifact's database, not shared with anyone.
- Phone and PC stay in step while both are open: each section and each day is saved separately, changes from the other device appear live, and if both change the same day at once their meals, workouts and cardio are merged.
- Nothing is trimmed: the whole coach chat (50 messages per document), every weigh-in and every habit tick are kept.
- Each device also keeps its latest copy. If the account data fails to load, that copy is shown, and changes made meanwhile are merged into the account the next time it loads.
- Download backup saves a `.json` file (on iPhone through the share sheet; it falls back to copying the text where saving files isn't available). Restore accepts a backup file or pasted backup text from either edition.

To update it after changing the app:

```
python build_artifact.py
```

This writes `artifact/index.html` and `artifact/foods.json` from `static/` plus `artifact_layer.js` (the storage and AI layer for the artifact) and the skills. Then republish those two files to the existing artifact.

## Setup, privacy and safety

- New users see a setup screen with a privacy notice (what is kept, where, what goes to Claude, their choices) and must be 18 or over and agree before logging or using AI. The date of agreement is saved.
- "See a demo" shows sample data in view-only mode: nothing is saved, AI is off, and leaving it brings back the real log.
- Me, Your data and privacy: download a backup, restore, read the notice again, or delete all data (which withdraws consent and also clears the copy on the device).
- Indian cut-offs: BMI overweight from 23 and obese from 25; waist 90 cm for men and 80 cm for women.
- Protein is 1.6 g/kg (1.2 g/kg at maintenance) of a reference weight: the person's weight at BMI 23 when they are heavier than that.
- No calorie deficit for anyone under 18, pregnant or breastfeeding. Listed medical conditions add a "check with your doctor" note, and the AI follows the same rules (no crash diets, steroids, fat burners or medication advice; urgent symptoms point to 112).

## Data

Everything is stored in `data/state.json`, which git ignores. Use **Me → Backup** to download a copy. Only what an AI feature needs (your profile, targets and last 7 days of logs, or a meal photo) is sent to Claude.

## Disclaimer

General fitness and nutrition guidance, not medical advice. See a doctor or registered dietitian for medical conditions, pregnancy, injuries or eating concerns.

## Made for India

- **Food database:** 414 foods from every region (North, South, Bengali, Gujarati, Maharashtrian, North-East), plus vrat foods and thalis. Values are estimates for a typical home serving, not copied from the IFCT tables. `tools/enrich_foods.py` rebuilds `static/foods.json`.
- **Portions:** katori, small katori, large bowl, ladle and serving spoon; small, medium or large roti; glass, tumbler and cup; cup or plate of rice.
- **Diet types:** vegetarian, eggetarian, Jain (no onion, garlic or root vegetables), sattvic, vegan and non-vegetarian. Search shows only foods that fit, with a "Show all foods" switch.
- **Health modes (Me screen):** diabetes-friendly (carbs about 50%, protein at least 20%, after ICMR-INDIAB 2023), PCOS (carbs about 40%, protein 25%) and thyroid. They show a carb budget per meal and lower-GI swaps. They turn on when you type the condition and can be turned off.
- **Festival fasts:** Navratri, Ekadashi, Shravan Somvar, Karva Chauth and Ramadan, each with suitable foods, safety notes and a timer where it applies.
- **Voice:** a mic in Describe and Coach (Hindi or English). It works in Chrome and the Claude desktop app. In the Claude phone apps, use the keyboard mic instead.
- **Read-aloud workout cues:** speaks when rest is over and names the next set.
- **Language:** Hindi menus. Claude answers in Hindi, Tamil, Telugu, Bengali or Marathi.
- **Budget meal plans** in rupees per day, with seasonal produce for your region.
- **Ready-made programmes:** home starter (no equipment), home fat-loss circuit, and yoga and mobility.
- **Also:** tiffin templates (save a meal and log it again in one tap), "ordered in or eaten out" estimates, and a Hot day switch that adds 500 ml to the water goal.

## Family profiles

Add up to 8 adults (18 or over) in Me → Family. Each person has their own profile, targets, logs, plans, measurements and coach chat, and the AI only sees the person you are viewing. Each device remembers whose profile it shows.

- **Claude artifact:** the main profile keeps its documents as before. A member's documents are named `m-<id>-…`, and the list of people is the `family` document.
- **This PC:** the main profile stays in `data/state.json`. Members are in `data/people/<id>.json`, and the list is in `data/family.json`.
- **Removing someone** deletes all of their data. Download a backup from their profile first if they might want it.

## Stats

**Today → All stats**, or **Me → See all your stats**, covers the last 7, 30 or 90 days:

- **Nutrition:** days on target (±10%), protein per kg and per main meal, carb/protein/fat split against your target, top 5 calorie sources, and how often you eat out or have fried food, sweets or sugary chai. It flags carb-heavy eating.
- **Meal timing:** dinners after 9 pm, eating window, and fasting hours.
- **Body:** 7-day average weight, rate per week, projected goal date (set a goal weight in your profile), a plateau alert, and waist-to-height.
- **Training:** weekly sets per muscle, estimated 1-rep max, cardio minutes against WHO's 150 a week, and a weekly streak.
- **Lifestyle:** steps, sleep and how regular it is, water and habit completion, and the health score trend.
- **App health:** kept in your own data only and never sent anywhere. Covers AI estimates kept as is, time to log a meal, save failures, Claude usage-limit hits, and searches that found nothing.

Other changes:

- Carbs are capped at 55% of calories by default (40% for PCOS, 50% for diabetes).
- Height can be typed as 5'8, 5.8 or 173.
- Food search understands spelling variants (dosai, idly, chapathi, dahi, chaas, biriyani, panner and more).
- Cricket and badminton are now cardio options.
- Pop-ups appear above the tab bar, so they no longer cover the calories number.

## Problem log

While you use IronFuel, problems are logged so they can be fixed:

- **Automatic:** app errors, failed saves, account data that didn't load, and failed Claude requests. Repeats of the same problem are grouped with a count. The first error in a minute shows a pop-up with **Add a note**.
- **Your own:** tap **Report a problem** at the bottom of any screen. Pick what kind (didn't work, wrong number, looks wrong, idea), then type or speak what happened. The screen you were on is recorded.
- **Where it's kept:** in the Claude edition, one `issues` document in your account, shared by all family profiles and synced across devices. Problems logged while offline are kept on the device and added later. In the PC edition, it's `data/issues.json` (never committed).
- **What's in it:** time, kind, message, your note, screen, app version and device type (for example "Android · 375×812"). Never food, weight or health data.
- **Me → Problem log** lists open problems. From there you can **Copy**, **Download**, or **Mark all fixed** (fixed ones stay in the log, hidden). To get them fixed, ask Claude Code to check your problem log.
