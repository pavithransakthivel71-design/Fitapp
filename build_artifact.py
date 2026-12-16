"""
Build the Claude-artifact edition of IronFuel into ./artifact/.

The artifact uses the same page as the local app, with the storage and AI layer swapped:
- data is saved to the viewer's private area of the artifact database (data/users/<id>/...),
  which only that person can read;
- AI calls go through the artifact `sample` capability, on the viewer's own Claude plan,
  with the same task prompts and expert skills the local server uses.

    python build_artifact.py
"""
import json
import re
import shutil
from pathlib import Path

import server  # reuses GUARD, SKILLS, USES, skill docs (does not start the server)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifact"
OUT.mkdir(exist_ok=True)

html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def swap(old, new, count=1):
    global html
    if html.count(old) != count:
        raise SystemExit(f"Build marker not found exactly {count}x: {old[:60]!r}")
    html = html.replace(old, new)


skd = {
    "guard": server.GUARD,
    "skills": {
        k: {"task": v["task"], "json": v["json"], "uses": server.USES.get(k, []), "image": k in server.IMAGE_SKILLS}
        for k, v in server.SKILLS.items()
    },
    "docs": {d.parent.name: server.skill_doc(d.parent.name)[1] for d in sorted(server.SKILLS_DIR.glob("*/SKILL.md"))},
    "list": [{"name": s["name"], "description": s["description"], "used_by": s["used_by"]} for s in server.installed_skills()],
}
skd_json = json.dumps(skd, ensure_ascii=False).replace("<", "\\u003c")

# head: no local manifest/icon; search description; skills data
swap('<link rel="manifest" href="/manifest.webmanifest">\n<link rel="icon" href="/icon.svg">\n', "")
swap(
    "<title>IronFuel</title>\n",
    "<title>IronFuel</title>\n"
    '<meta name="claude:search" content="A personal gym, diet and health tracker with an AI coach. Log meals from a food '
    "database or by photo, scan nutrition labels, run workouts with a rest timer, track fasting, habits, water, sleep, "
    'steps, weight and body measurements, and get AI plans, recipes and progress reviews. Dark navy and orange mobile app '
    'style, like a calorie counter and workout log.">\n',
)
swap("<script>\n{", f'<script type="application/json" id="skillData">{skd_json}</script>\n<script>\n{{')

# storage and AI layer
start = html.index("/* ---------- storage & AI ---------- */")
end = html.index("async function withBusy")
html = html[:start] + (ROOT / "artifact_layer.js").read_text(encoding="utf-8") + "\n" + html[end:]

# texts that only made sense for the local server
swap(
    "<b>Claude CLI login isn't working.</b> In PowerShell run <code>claude auth status</code>; if loggedIn is false run "
    "<code>claude auth login</code>, then restart the server.",
    "<b>Claude isn't available for AI right now.</b> Reload the page and choose Allow when Claude asks, or try again later.",
)
swap("function banners(){\n let h='';\n", "function banners(){\n let h=storeNote();\n")
swap(
    r"const PRIV_WHERE='on this PC in fitapp\\data\\state.json';",
    "const PRIV_WHERE='privately in your Claude account, in this app\\'s own database, with a copy on each device you use';",
)
html, n = re.subn(
    r"export\(\)\{.*?2000\)\}",
    "async export(){const j=JSON.stringify(S,null,1),fn='ironfuel-backup-'+dkey()+'.json';"
    "try{const d=await window.claude?.use?.('downloads');if(d){await d.save({filename:fn,data:j});toast('Backup saved');return}}"
    "catch(e){if(e?.code==='declined')return toast('Backup cancelled')}"
    "try{await navigator.clipboard.writeText(j);toast('Saving files is not available here, so the backup was copied. Paste it into a note to keep it.')}"
    "catch{toast('Could not save or copy the backup here. Try on a computer.')}}",
    html,
    flags=re.S,
)
if n != 1:
    raise SystemExit("export() not found")
swap("go(t){tab=V[t]?t:'today';if(location.hash.slice(1)!==tab)history.replaceState(null,'','#'+tab);",
     "go(t){tab=V[t]?t:'today';try{if(location.hash.slice(1)!==tab)history.replaceState(null,'','#'+tab)}catch{}")

# phone Claude app: the camera can't be opened directly from an artifact, so let the
# phone offer its own "Take photo / Photo library" chooser through a plain file input
swap(' capture="environment"', "", count=2)
swap(
    "Shown as notifications while IronFuel is open in a browser tab.",
    "Shown inside IronFuel while it is open, on your phone or PC. The Claude app can't send phone notifications.",
)

(OUT / "index.html").write_text(html, encoding="utf-8")
shutil.copy(ROOT / "static" / "foods.json", OUT / "foods.json")
print(f"Built {OUT / 'index.html'} ({len(html) // 1024} KB) and foods.json")
