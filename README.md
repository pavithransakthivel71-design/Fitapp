# IronFuel

A local gym, health and diet app. It runs on your own PC at `http://127.0.0.1:8765`, keeps your data on that PC, and uses the Claude Code CLI on the same PC for its AI features. That means it uses your own Claude login, with no API key.

## Features

- **Today:** calories-left ring, protein, carbs, fat and water bars, a week strip, sleep and steps, and calories for the last 7 days.
- **Train:** AI-generated weekly plans, a live workout logger with a rest timer, AI form tips, personal records, a 1RM calculator and history.
- **Eat:** log a meal by describing it or snapping a photo (Claude counts calories and macros), or enter it manually. AI meal plans that hit your targets, with a grocery list.
- **Coach:** a chat coach that knows your profile and recent logs, and an AI weekly review with a score, wins, gaps and next steps.
- **Me:** targets (BMR, TDEE, macros, water), weight trend chart, profile, backup and restore.

## Expert skills

`skills/` holds three Claude Code skills. Each AI feature loads the ones it needs into its prompt.

| Skill | Used by |
|---|---|
| `nutrition-coach` | food estimate, meal photo, meal plan, weekly review, coach |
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

## Data

Everything is stored in `data/state.json`, which git ignores. Use **Me → Backup** to download a copy. Only what an AI feature needs (your profile, targets and last 7 days of logs, or a meal photo) is sent to Claude.

## Disclaimer

General fitness and nutrition guidance, not medical advice. See a doctor or registered dietitian for medical conditions, pregnancy, injuries or eating concerns.
