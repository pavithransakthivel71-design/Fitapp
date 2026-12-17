"""
IronFuel - local gym, health and diet app.

Runs on localhost with the Python standard library only.
AI features call the Claude Code CLI (`claude -p`) installed on this PC,
so they use the Claude login of this machine. Nothing else is installed.

    python server.py            -> http://127.0.0.1:8765
    python server.py --lan      -> also reachable from your phone on the same Wi-Fi
                                   (prints a link with a private access key)
"""
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA_DIR = ROOT / "data"
WORK_DIR = ROOT / "data" / "claude-work"
DATA_FILE = DATA_DIR / "state.json"
PORT = int(os.environ.get("IRONFUEL_PORT", "8765"))
LAN = "--lan" in sys.argv
ACCESS_KEY = secrets.token_urlsafe(12) if LAN else None
CLAUDE = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude.exe")
LOCK = threading.Lock()

DATA_DIR.mkdir(exist_ok=True)
WORK_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# Claude skills
# --------------------------------------------------------------------------

GUARD = (
    "You are IronFuel, a certified-strength-coach and sports-nutrition assistant inside a personal "
    "fitness app. Be practical, specific and encouraging. Safety rules: you are not a doctor; never "
    "diagnose; for pain, injury, chest pain, dizziness, eating-disorder signs, pregnancy, diabetes or "
    "other medical conditions advise seeing a qualified professional. Never suggest under 1200 kcal/day "
    "for women or 1500 kcal/day for men, nor more than ~1% bodyweight loss per week. No supplements "
    "beyond evidence-based basics (protein, creatine, vitamin D, caffeine) and no drugs. Refuse crash "
    "diets, very-low-calorie or water-only fasts beyond 24 hours, steroids, SARMs, fat burners, diuretics, "
    "laxatives or vomiting for weight loss, and never comment on or change medication doses. If the "
    "profile says the person is under 18, pregnant or breastfeeding, give no calorie deficit or weight-"
    "loss advice and suggest their doctor. If the profile lists medical conditions (for example diabetes, "
    "high blood pressure, thyroid, PCOS, kidney or heart disease), keep advice general, flag anything that "
    "could interact with the condition and suggest checking with their doctor. Use Indian BMI cut-offs "
    "(overweight from 23, obese from 25) and waist cut-offs (90 cm men, 80 cm women) when discussing "
    "weight. For chest pain, fainting, severe breathlessness or thoughts of self-harm, tell them to seek "
    "urgent medical help (India emergency number 112) before anything else."
)

LANGS = {"hi": "Hindi", "ta": "Tamil", "te": "Telugu", "bn": "Bengali", "mr": "Marathi"}

MACRO_ITEM = '{"food":str,"qty":str,"kcal":int,"p":int,"c":int,"f":int}'

SKILLS = {
    "coach": {
        "model": "sonnet",
        "json": False,
        "task": (
            "Answer the user's latest message as their personal coach. Use their profile, targets and recent "
            "logs below. Keep it under 180 words, use short lines or '- ' bullets, end with one concrete next step. "
            "Plain text only: no Markdown, no asterisks, no headings."
        ),
    },
    "workout_plan": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Design a weekly training plan for this person using the request below. Use progressive overload, "
            "balance push/pull/legs/core, match their equipment and level, and include a warm-up note. Return JSON: "
            '{"name":str,"summary":str,"progression":str,"days":[{"day":str,"focus":str,"warmup":str,'
            '"exercises":[{"name":str,"sets":int,"reps":str,"rest_s":int,"notes":str}]}]}'
        ),
    },
    "meal_plan": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Create a one-day meal plan that hits the person's calorie and macro targets within 5%, respecting "
            "diet type (Jain: no onion, garlic or root vegetables; sattvic: no onion, garlic, eggs, meat or "
            "caffeine), cuisine preference, region and allergies. Use everyday Indian foods with household "
            "quantities (katori, roti, glass). Prefer produce in season in the REQUEST month and region. If REQUEST.health_modes has "
            "diabetes or pcos, use lower-GI carbs (millets, whole grains, dal) within the carb target and protein at "
            "every meal. If REQUEST.fasting is set, use only foods suitable for that fast (sehri and iftar for "
            "Ramadan). If "
            "REQUEST.budget_inr_per_day is set, keep the day's food cost within it and give rough Indian retail "
            "costs in rupees (cost_inr); otherwise still estimate cost_inr. Return JSON: "
            '{"kcal":int,"p":int,"c":int,"f":int,"cost_inr":int,"meals":[{"name":str,"time":str,"items":['
            '{"food":str,"qty":str,"kcal":int,"p":int,"c":int,"f":int,"cost_inr":int}]}],'
            '"grocery":[str],"tips":[str]}'
        ),
    },
    "food_estimate": {
        "model": "haiku",
        "json": True,
        "task": (
            "Estimate calories and macros for the food the user describes. The text may be English, Hinglish "
            "(e.g. 'do roti aur dal') or an Indian language; Indian portions such as katori, ladle, glass and "
            "small/medium/large roti are common. Assume typical home portions when a quantity is missing and say "
            "so in qty. If REQUEST.context says it was ordered in or eaten out, use typical restaurant portions "
            "and oil, which are usually larger. Return JSON: "
            '{"items":[' + MACRO_ITEM + '],"total":{"kcal":int,"p":int,"c":int,"f":int},"note":str}'
        ),
    },
    "photo_meal": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Look at the meal photo, identify each food and estimate portion sizes, calories and macros. "
            "Return JSON: "
            '{"description":str,"items":[' + MACRO_ITEM + '],"total":{"kcal":int,"p":int,"c":int,"f":int},'
            '"confidence":"low"|"medium"|"high","note":str}'
        ),
    },
    "form_tips": {
        "model": "haiku",
        "json": True,
        "task": (
            "Give coaching for the exercise named below. Return JSON: "
            '{"muscles":[str],"cues":[str],"mistakes":[str],"alternatives":[str],"safety":str}'
            " with 3-5 items in each list."
        ),
    },
    "weekly_review": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Review the logged period (see REQUEST.days: 7 = weekly review, 30 = monthly report) against the "
            "person's goal and targets. Be honest and specific, cite numbers from the logs. Return JSON: "
            '{"score":int (0-100),"headline":str,"wins":[str],"gaps":[str],"next_week":[str]}'
        ),
    },
    "recipe": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Create one healthy, realistic home recipe from the request (ingredients on hand, craving, meal type, "
            "time limit). Fit the person's diet type, cuisine, allergies and calorie targets. Give macros per serving "
            "that add up. Return JSON: "
            '{"name":str,"servings":int,"minutes":int,"per_serving":{"kcal":int,"p":int,"c":int,"f":int},'
            '"ingredients":[str],"steps":[str],"why":str}'
        ),
    },
    "label_scan": {
        "model": "sonnet",
        "json": True,
        "task": (
            "Read the packaged-food nutrition label or package in the photo and judge it for this person's goal. "
            "If values are per 100 g, also work out one typical serving. Return JSON: "
            '{"product":str,"serving":str,"per_serving":{"kcal":int,"p":int,"c":int,"f":int,"sugar":int,'
            '"fibre":int,"sodium_mg":int},"rating":"good"|"okay"|"limit","verdict":str,"flags":[str],'
            '"better_options":[str],"confidence":"low"|"medium"|"high"}'
        ),
    },
}
IMAGE_SKILLS = {"photo_meal", "label_scan"}


# Which installed expert skills (fitapp/skills/<name>/SKILL.md) each feature loads.
SKILLS_DIR = ROOT / "skills"
USES = {
    "coach": ["health-recovery", "nutrition-coach", "strength-coach"],
    "workout_plan": ["strength-coach"],
    "form_tips": ["strength-coach"],
    "meal_plan": ["nutrition-coach"],
    "food_estimate": ["nutrition-coach"],
    "photo_meal": ["nutrition-coach"],
    "weekly_review": ["health-recovery", "nutrition-coach"],
    "recipe": ["nutrition-coach"],
    "label_scan": ["nutrition-coach"],
}


def skill_doc(name):
    """Return (meta, body) of an installed skill, frontmatter split off."""
    path = SKILLS_DIR / name / "SKILL.md"
    if not path.exists():
        return {}, ""
    text = path.read_text(encoding="utf-8")
    meta = {}
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text.strip()


def installed_skills():
    out = []
    for d in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        meta, body = skill_doc(d.parent.name)
        out.append({
            "name": meta.get("name", d.parent.name),
            "description": meta.get("description", ""),
            "used_by": [f for f, names in USES.items() if d.parent.name in names],
            "lines": body.count("\n") + 1,
        })
    return out


class SkillError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def summarise_state(state, n_days=7):
    """Compact context for Claude: profile, targets and the last n days."""
    days = state.get("days", {})
    recent = {k: days[k] for k in sorted(days)[-n_days:]}
    slim = {}
    for d, v in recent.items():
        meals = v.get("meals", [])
        slim[d] = {
            "kcal": sum(m.get("kcal", 0) for m in meals),
            "protein": sum(m.get("p", 0) for m in meals),
            "meals": [m.get("name") for m in meals][:8],
            "water_ml": v.get("water", 0),
            "sleep_h": v.get("sleep"),
            "steps": v.get("steps"),
            "workouts": [
                {"name": w.get("name"), "sets_done": sum(1 for e in w.get("exercises", []) for s in e.get("sets", []) if s.get("done"))}
                for w in v.get("workouts", [])
            ],
            "cardio": [{"type": c.get("type"), "min": c.get("min")} for c in v.get("cardio", [])],
        }
    return json.dumps(
        {
            "profile": state.get("profile", {}),
            "targets": state.get("targets", {}),
            "weights": state.get("weights", [])[-(n_days + 3):],
            f"last_{len(slim)}_days": slim,
        }
        | _extras(state),
        ensure_ascii=False,
    )


def _extras(state):
    """Fasting, body measurements and habit adherence, when present."""
    out = {}
    fast = state.get("fast") or {}
    if fast.get("history"):
        out["recent_fasts_h"] = [round((f["end"] - f["start"]) / 3600000, 1) for f in fast["history"][-10:]]
    if state.get("body"):
        out["body_measurements"] = state["body"][-6:]
    habits = state.get("habits") or {}
    if habits.get("list"):
        done = habits.get("done", {})
        last = sorted(done)[-7:]
        out["habits"] = {h["name"]: sum(1 for d in last if h["id"] in done.get(d, [])) for h in habits["list"]}
    return out


def extract_json(text):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise SkillError("bad_output", "Claude did not return structured data. Try again.")
    end = max(text.rfind("}"), text.rfind("]"))
    return json.loads(text[start : end + 1])


def run_skill(skill, payload, pid="me"):
    if skill not in SKILLS:
        raise SkillError("unknown_skill", f"Unknown skill: {skill}")
    spec = SKILLS[skill]
    state = load_state(pid)
    parts = [GUARD, ""]
    for name in USES.get(skill, []):
        _, body = skill_doc(name)
        if body:
            parts += [f"=== EXPERT SKILL: {name} (follow this playbook) ===", body, f"=== END {name} ===", ""]
    n_days = 30 if (skill == "weekly_review" and payload.get("days") == 30) else 7
    parts += ["TASK: " + spec["task"], "", "PERSON CONTEXT (JSON):", summarise_state(state, n_days), ""]
    lang = LANGS.get(str((state.get("profile") or {}).get("lang", "en")))
    if lang:
        parts += [f"LANGUAGE: write every text value (and any reply) in {lang}, in its own script. Keep JSON keys, "
                  "numbers and units in English.", ""]

    image_path = None
    if skill == "coach":
        history = payload.get("messages", [])[-12:]
        convo = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history)
        parts += ["CONVERSATION SO FAR:", convo]
    elif skill in IMAGE_SKILLS:
        raw = payload.get("image", "")
        m = re.match(r"data:image/(png|jpe?g|webp|gif);base64,(.*)", raw, re.S)
        if not m:
            raise SkillError("bad_input", "Please choose a JPG, PNG or WebP photo.")
        ext = "jpg" if m.group(1).startswith("jp") else m.group(1)
        image_path = WORK_DIR / f"meal_{int(time.time()*1000)}.{ext}"
        image_path.write_bytes(base64.b64decode(m.group(2)))
        parts += [f"The photo is the file ./{image_path.name} in the current folder. Read it with the Read tool."]
        if payload.get("note"):
            parts += ["User note about the photo: " + str(payload["note"])[:300]]
    else:
        parts += ["REQUEST:", json.dumps(payload, ensure_ascii=False)]

    if spec["json"]:
        parts += ["", "Respond with ONLY the JSON object, no prose, no code fences."]

    # Run the CLI as a normal user session: drop variables that a parent Claude app session sets,
    # but keep CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) if the user set one.
    env = {
        k: v
        for k, v in os.environ.items()
        if k == "CLAUDE_CODE_OAUTH_TOKEN" or not (k.startswith("CLAUDE") or k == "ANTHROPIC_BASE_URL")
    }
    cmd = [CLAUDE, "-p", "--output-format", "json", "--model", spec["model"], "--strict-mcp-config"]
    if image_path:
        cmd += ["--allowedTools", "Read"]
    try:
        proc = subprocess.run(
            cmd,
            input="\n".join(parts),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(WORK_DIR),
            env=env,
            timeout=240,
        )
    except FileNotFoundError:
        raise SkillError("no_cli", "Claude CLI not found. Install Claude Code and run `claude auth login`.")
    except subprocess.TimeoutExpired:
        raise SkillError("timeout", "Claude took too long. Try again.")
    finally:
        if image_path and image_path.exists():
            try:
                image_path.unlink()
            except OSError:
                pass

    try:
        out = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        raise SkillError("cli_error", (proc.stderr or proc.stdout or "Claude CLI failed")[:400])
    result = out.get("result") or ""
    if out.get("is_error") or proc.returncode != 0:
        if "authenticate" in result.lower() or "login" in result.lower():
            raise SkillError(
                "auth",
                "Claude CLI login is not valid. In PowerShell run `claude auth status`; if it says loggedIn false, "
                "run `claude auth login`, or `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN, then restart the server.",
            )
        if "limit" in result.lower():
            raise SkillError("rate_limited", result[:300])
        raise SkillError("cli_error", result[:400] or "Claude CLI failed")

    if spec["json"]:
        data = extract_json(result)
    else:
        data = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), result.strip())
        data = re.sub(r"^#{1,6}\s*", "", data, flags=re.M)
    return {"ok": True, "skill": skill, "data": data, "cost_usd": out.get("total_cost_usd")}


# --------------------------------------------------------------------------
# Storage
# --------------------------------------------------------------------------

PEOPLE_DIR = DATA_DIR / "people"
FAMILY_FILE = DATA_DIR / "family.json"
ISSUES_FILE = DATA_DIR / "issues.json"
PID_RE = re.compile(r"^[a-z0-9]{1,12}$")


def state_file(pid="me"):
    """The main profile keeps data/state.json; each family member gets data/people/<id>.json."""
    if pid in (None, "", "me"):
        return DATA_FILE
    if not PID_RE.match(pid):
        raise SkillError("bad_input", "Unknown family member.")
    return PEOPLE_DIR / f"{pid}.json"


def read_json_file(path, default):
    with LOCK:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
    return default


def write_json_file(path, data):
    with LOCK:
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)


def load_state(pid="me"):
    return read_json_file(state_file(pid), {})


def save_state(state, pid="me"):
    write_json_file(state_file(pid), state)


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "IronFuel/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def authorised(self):
        if not LAN:
            return True
        q = parse_qs(urlparse(self.path).query)
        if q.get("key", [None])[0] == ACCESS_KEY:
            return True
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return "if_key" in c and c["if_key"].value == ACCESS_KEY

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def read_json(self, limit=12 * 1024 * 1024):
        n = int(self.headers.get("Content-Length", "0"))
        if n > limit:
            raise SkillError("too_large", "Upload is too large (max 12 MB).")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if not self.authorised():
            return self.send(403, "Forbidden: open the link with ?key= printed by the server.", "text/plain")
        path = urlparse(self.path).path
        extra = {"Set-Cookie": f"if_key={ACCESS_KEY}; Path=/; HttpOnly; SameSite=Strict"} if LAN else None
        if path in ("/", "/index.html"):
            return self.send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8", extra)
        if path == "/manifest.webmanifest":
            return self.send(200, (STATIC / "manifest.webmanifest").read_bytes(), "application/manifest+json")
        if path == "/icon.svg":
            return self.send(200, (STATIC / "icon.svg").read_bytes(), "image/svg+xml")
        if path == "/foods.json":
            return self.send(200, (STATIC / "foods.json").read_bytes())
        if path == "/api/state":
            try:
                return self.send(200, load_state(self.pid()))
            except SkillError as e:
                return self.send(400, {"ok": False, "error": e.message})
        if path == "/api/issues":
            return self.send(200, read_json_file(ISSUES_FILE, []))
        if path == "/api/family":
            return self.send(200, read_json_file(FAMILY_FILE, {"people": [{"id": "me", "name": ""}]}))
        if path == "/api/status":
            return self.send(200, {"claude_cli": Path(CLAUDE).exists(), "lan": LAN, "features": list(SKILLS), "skills": installed_skills()})
        self.send(404, {"ok": False, "error": "Not found"})

    def do_PUT(self):
        if not self.authorised():
            return self.send(403, {"ok": False, "error": "Forbidden"})
        path = urlparse(self.path).path
        if path not in ("/api/state", "/api/family", "/api/issues"):
            return self.send(404, {"ok": False})
        try:
            if path == "/api/issues":
                items = self.read_json()
                if not isinstance(items, list):
                    raise ValueError("Expected a list")
                write_json_file(ISSUES_FILE, [i for i in items if isinstance(i, dict)][-200:])
                return self.send(200, {"ok": True})
            if path == "/api/family":
                fam = self.read_json()
                people = [p for p in fam.get("people", []) if isinstance(p, dict) and (p.get("id") == "me" or PID_RE.match(str(p.get("id", ""))))]
                write_json_file(FAMILY_FILE, {"people": [{"id": p["id"], "name": str(p.get("name", ""))[:40]} for p in people][:8]})
                return self.send(200, {"ok": True})
            save_state(self.read_json(), self.pid())
            self.send(200, {"ok": True})
        except Exception as e:  # noqa: BLE001
            self.send(400, {"ok": False, "error": str(e)})

    def pid(self):
        return parse_qs(urlparse(self.path).query).get("p", ["me"])[0]

    def do_DELETE(self):
        if not self.authorised():
            return self.send(403, {"ok": False, "error": "Forbidden"})
        if urlparse(self.path).path != "/api/state":
            return self.send(404, {"ok": False})
        pid = self.pid()
        if pid == "me":
            return self.send(400, {"ok": False, "error": "The main profile can't be removed."})
        try:
            f = state_file(pid)
            with LOCK:
                if f.exists():
                    f.unlink()
            self.send(200, {"ok": True})
        except SkillError as e:
            self.send(400, {"ok": False, "error": e.message})

    def do_POST(self):
        if not self.authorised():
            return self.send(403, {"ok": False, "error": "Forbidden"})
        path = urlparse(self.path).path
        if not path.startswith("/api/ai/"):
            return self.send(404, {"ok": False})
        skill = path.rsplit("/", 1)[-1]
        try:
            self.send(200, run_skill(skill, self.read_json(), self.pid()))
        except SkillError as e:
            self.send(200, {"ok": False, "code": e.code, "error": e.message})
        except Exception as e:  # noqa: BLE001
            self.send(200, {"ok": False, "code": "server", "error": str(e)[:300]})


def lan_ip():
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    host = "0.0.0.0" if LAN else "127.0.0.1"
    httpd = ThreadingHTTPServer((host, PORT), Handler)
    print(f"IronFuel running:  http://127.0.0.1:{PORT}" + (f"/?key={ACCESS_KEY}" if LAN else ""))
    if LAN:
        print(f"On your phone (same Wi-Fi):  http://{lan_ip()}:{PORT}/?key={ACCESS_KEY}")
    print(f"Claude CLI: {CLAUDE}  ({'found' if Path(CLAUDE).exists() else 'NOT FOUND'})")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
