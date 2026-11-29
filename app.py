"""Promise Check: one server for the sandbox app, its help centre, the judge's release page,
the H agent sweep and the dashboard.

Run:  .venv/bin/python app.py      (reads .env; PUBLIC_URL must be the tunnel URL)
"""
import html
import json
import os
import pathlib
import re
import shutil
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
from pydantic import BaseModel

ROOT = pathlib.Path(__file__).parent
for _line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:
    if "=" in _line and not _line.lstrip().startswith("#"):
        _k, _v = _line.split("=", 1)
        os.environ.setdefault(_k.strip(), _v.strip().strip("'\""))

from hai_agents import Client, HaiAgentsEnvironment  # noqa: E402  (after .env so the key is set)

PORT = int(os.getenv("PORT", "8000"))
PUBLIC_URL = os.getenv("PUBLIC_URL", f"http://localhost:{PORT}").rstrip("/")
ARTICLES = ROOT / "articles.json"
ARTICLES_ORIGINAL = ROOT / "articles.original.json"
RUNS = ROOT / "runs.json"
REAL_ARTICLES = ROOT / "real_articles.json"  # published articles from real public sites, checked read-only
REAL_RUNS = ROOT / "real_runs.json"
GUIDES = ROOT / "guides.json"  # narrated how-to guides: ElevenLabs transcribes them, the agent checks them
GUIDES_ORIGINAL = ROOT / "guides.original.json"
if not ARTICLES_ORIGINAL.exists():
    shutil.copy(ARTICLES, ARTICLES_ORIGINAL)

# No key: the site still serves, and live runs are switched off (see live_runs).
client = Client(environment=HaiAgentsEnvironment[os.getenv("HAI_REGION", "EU")]) if os.getenv("HAI_API_KEY") else None

# ---------------------------------------------------------------- state
lock = threading.Lock()
release = {"rename_cancel": False, "move_address": False, "break_pause": False}
RELEASE_LABELS = {
    "rename_cancel": "Rename 'Cancel subscription' to 'End membership' and move it under Manage plan",
    "move_address": "Move 'Change delivery address' from Account to Settings",
    "break_pause": "Ship a bug: the Pause button errors",
}
# Which article each change should affect, and how; used to score every sweep.
EXPECTED = {
    "how-to-cancel": ("rename_cancel", "stale"),
    "change-address": ("move_address", "stale"),
    "how-to-pause": ("break_pause", "broken"),
}
sweep = {"id": None, "started": None, "articles": {}}  # slug -> live card state
guests = {"paused": False}  # presenter can pause guest runs on this server, e.g. during the on-stage demo


def load_articles():
    return json.loads(ARTICLES.read_text())


def load_runs():
    return json.loads(RUNS.read_text()) if RUNS.exists() else []


# ---------------------------------------------------------------- the H agent
class Verdict(BaseModel):
    promise_kept: bool
    failed_step: int | None
    expected_text: str | None
    what_is_there_instead: str | None
    goal_achieved: bool
    corrected_steps: list[str]
    site_blocked: bool = False  # a captcha or access-denied wall: says nothing about the article


REAL_SITE_RULES = """
THIS IS A REAL COMPANY'S PUBLIC WEBSITE. Never sign in, create an account, buy, add payment details, submit a form with personal data, or click a final confirm/submit/send button. If a step would do one of those, treat reaching the page with that button as completing the step. If a cookie banner appears, choose the option that rejects non-essential cookies. If the site blocks you (captcha, access denied), stop and say so in what_is_there_instead with goal_achieved false.
"""


TRANSCRIPT_NOTE = """
These steps are an ElevenLabs speech-to-text transcript of a narrated video guide, audio guide or support-line answer. Ignore capitalisation, punctuation and filler words such as greetings; match the words the narrator says against the screen.
"""


def prompt_for(slug, art):
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(art["steps"], 1))
    real = "start_url" in art
    if art.get("audio"):
        steps = TRANSCRIPT_NOTE + steps
    start = art["start_url"] if real else f"{PUBLIC_URL}/app"
    scope = "on this website, without using its help pages" if real else "inside the app (never the /help pages)"
    return f"""You are auditing a help-centre article against the live product. The article is a promise to customers.
{REAL_SITE_RULES if real else ""}
Article: "{art['title']}"
Goal of the article: {art['goal']}
Steps exactly as published:
{steps}

When you type into a search or station box that shows suggestions, click the matching suggestion instead of pressing Enter. If a click opens a new tab, check every tab for the expected result before deciding a step failed.

PHASE 1, LITERAL. Go to {start} and follow the published steps exactly as written, one at a time. Do not improvise, search, or look for alternatives. At every step, check that the screen matches the article's words: the same menu names, button labels and the success message. Stop Phase 1 at the first step where the screen does not match the words exactly, or where an error appears. A label that is different, moved, or missing counts as a mismatch even if something similar exists.

IF PHASE 1 STOPPED ON AN ERROR MESSAGE after clicking the button the article names: retry that one click once. If the error appears again, stop: the goal is not achieved. Do not explore further.

PHASE 2, ONLY IF PHASE 1 STOPPED ON A LABEL OR LOCATION MISMATCH. Continue from the current page and reach the goal by any route {scope}, in at most 5 actions. If you reach the goal, write the corrected customer-facing steps using the exact labels you clicked, in the same style as the article. If you cannot reach it, the goal is not achieved.

Answer:
- promise_kept: true only if every published step matched exactly and the success message appeared.
- failed_step: the number of the first published step that did not match (null if kept).
- expected_text: what the article says at that step.
- what_is_there_instead: what the screen actually showed there.
- goal_achieved: whether the goal was reached in either phase.
- corrected_steps: the working steps if Phase 2 reached the goal, otherwise an empty list.
- site_blocked: true only if a captcha, "access denied" or bot-check page stopped you. Never try to solve or get around it."""


def run_article(sweep_id, slug, art):
    for attempt in (1, 2):  # one retry: a dead session or an incoherent verdict must not become a wrong answer
        run_once(sweep_id, slug, art, attempt)
        with lock:
            card = sweep["articles"].get(slug, {})
            if sweep["id"] != sweep_id or card.get("status") != "error":
                break
    finish_if_done(sweep_id)


def run_once(sweep_id, slug, art, attempt):
    card = sweep["articles"][slug]
    with lock:
        card.update(status="running", attempt=attempt, error=None, shot=None, thoughts=[], steps_taken=0)
        card.setdefault("t0", time.time())  # kept across the retry, so the time shown is the customer-facing total
    handle = None
    try:
        handle = client.start_session(
            agent="h/web-surfer-flash",
            messages=prompt_for(slug, art),
            answer_schema=Verdict,
            max_time_s=float(os.getenv("MAX_TIME_S", "240")),
            max_steps=int(os.getenv("MAX_STEPS", "16")),
        )
        try:
            replay = handle.get().agent_view_url
        except Exception:
            replay = None
        with lock:
            card.update(status="running", session_id=handle.id, replay_url=replay)
        for ev in handle.stream():
            data = getattr(ev, "data", None)
            d = data.model_dump() if hasattr(data, "model_dump") else (data or {})
            kind = d.get("kind")
            with lock:
                stale_sweep = sweep["id"] != sweep_id
            if stale_sweep:
                cancel(handle)
                return
            with lock:
                if kind == "observation_event" and d.get("image"):
                    card["shot"] = d["image"].get("source")
                    card["page"] = (d.get("metadata") or {}).get("title")
                elif kind == "policy_event":
                    for req in d.get("tool_reqs") or []:
                        a = req.get("args") or {}
                        if isinstance(a.get("x"), (int, float)) and isinstance(a.get("y"), (int, float)):
                            card["act"] = {"x": a["x"], "y": a["y"], "what": str(a.get("element") or req.get("tool_name") or "")[:80],
                                           "n": card.get("steps_taken", 0) + 1}
                    thought = (d.get("reasoning_content") or d.get("content") or "").strip()
                    if thought:
                        card["thoughts"] = (card.get("thoughts") or [])[-3:] + [thought[:240]]
                    card["steps_taken"] = card.get("steps_taken", 0) + 1
        result = handle.wait_for_completion()
        v = result.answer if isinstance(result.answer, Verdict) else None
        if v:  # the agent sometimes numbers its steps; the help centre's list numbers them already
            v.corrected_steps = [re.sub(r"^\s*\d+[.)]\s*", "", x) for x in v.corrected_steps]
        with lock:
            if v is None:
                card.update(status="error", error=result.error or f"no verdict ({result.status})")
            elif v.site_blocked:
                card.update(status="done", outcome="blocked", verdict=v.model_dump(), secs=round(time.time() - card["t0"]))
            elif not v.promise_kept and v.goal_achieved and not v.corrected_steps:
                card.update(status="error", error="agent reached the goal but returned no corrected steps")
            else:
                outcome = "kept" if v.promise_kept else ("stale" if v.goal_achieved else "broken")
                card.update(status="done", outcome=outcome, verdict=v.model_dump(), secs=round(time.time() - card["t0"]))
    except Exception as e:  # a dead session must not take the sweep down
        cancel(handle)  # free the slot: the plan allows 3 sessions at once, so an orphan would queue the retry
        with lock:
            card.update(status="error", error=f"{type(e).__name__}: {e}"[:300])


def cancel(handle):
    if handle is None:
        return
    try:
        handle.cancel()
    except Exception as e:  # already finished, or the network is down: nothing more to do
        print("cancel failed:", e)


def finish_if_done(sweep_id):
    with lock:
        if sweep["id"] != sweep_id or any(c["status"] in ("queued", "running") for c in sweep["articles"].values()):
            return
        if sweep.get("recorded"):
            return
        sweep["recorded"] = True
        if sweep.get("set") == "voice":  # a separate showcase: keep the sandbox score to the three articles
            return
        if sweep.get("set") == "real":  # real sites have no planted answer: keep a dated log, not a score
            log = json.loads(REAL_RUNS.read_text()) if REAL_RUNS.exists() else []
            for slug, c in sweep["articles"].items():
                log.append({"checked": time.strftime("%Y-%m-%d %H:%M"), "slug": slug, "company": c.get("company"),
                            "article_url": c.get("article_url"), "outcome": c.get("outcome", "error"),
                            "verdict": c.get("verdict"), "replay_url": c.get("replay_url"), "error": c.get("error")})
            REAL_RUNS.write_text(json.dumps(log, indent=1))
            return
        rows = {}
        original = json.loads(ARTICLES_ORIGINAL.read_text())
        for slug, c in sweep["articles"].items():
            flag, bad = EXPECTED[slug]
            # An approved correction makes the article true again for a renamed button, so expect "kept".
            corrected = c["steps"] != original[slug]["steps"] and bad == "stale"
            want = bad if sweep["release"][flag] and not corrected else "kept"
            rows[slug] = {"want": want, "got": c.get("outcome", "error"), "secs": c.get("secs", round(time.time() - sweep["started"]))}
        runs = load_runs()
        runs.append({"id": sweep_id, "at": time.strftime("%H:%M:%S"), "release": sweep["release"], "articles": rows})
        RUNS.write_text(json.dumps(runs, indent=1))


def busy():
    """A sweep is in flight (the age cap covers a hung stream)."""
    return any(c["status"] in ("queued", "running") for c in sweep["articles"].values()) and time.time() - (sweep["started"] or 0) < 300


def start_recheck(slug):
    """Re-run one article inside the current sweep, e.g. right after a correction was approved."""
    art = (load_guides() if sweep.get("set") == "voice" else load_articles())[slug]
    with lock:
        sweep["articles"][slug] = {"status": "queued", "title": art["title"], "steps": art["steps"], "recheck": True,
                                   "audio": art.get("audio")}
    threading.Thread(target=run_article, args=(sweep["id"], slug, art), daemon=True).start()


def eleven_key():
    return os.getenv("ELEVENLABS_KEY") or os.getenv("ELEVENLABS_API_KEY")


def transcribe(path):
    """ElevenLabs Scribe: narrated guide -> one step per sentence."""
    r = httpx.post("https://api.elevenlabs.io/v1/speech-to-text", headers={"xi-api-key": eleven_key()},
                   data={"model_id": "scribe_v1"}, files={"file": open(ROOT / path, "rb")}, timeout=120)
    r.raise_for_status()
    text = r.json()["text"]
    return [s.strip() + "." for s in text.replace("?", ".").replace("!", ".").split(".") if s.strip()]


def record_guide(steps, out_path, voice=None):
    """ElevenLabs TTS: re-record the narrated guide from approved corrected steps."""
    script = " ".join(steps)  # the agent's corrected steps already keep the narrator's own opening
    voice = voice or os.getenv("ELEVENLABS_VOICE", "JBFqnCBsd6RMkjVDRZzb")  # keep each guide's own narrator
    r = httpx.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}", headers={"xi-api-key": eleven_key()},
                   json={"text": script, "model_id": "eleven_turbo_v2_5"}, timeout=60)
    r.raise_for_status()
    (ROOT / out_path).write_bytes(r.content)


def load_guides():
    guides = json.loads(GUIDES.read_text())
    for g in guides.values():  # transcripts are what the agent checks; recompute whenever the audio changes
        if g.get("transcribed_from") != g["audio"]:
            g["steps"], g["transcribed_from"] = transcribe(g["audio"]), g["audio"]
    GUIDES.write_text(json.dumps(guides, indent=2))
    return guides


def start_sweep(which="demo"):
    arts = {"real": lambda: json.loads(REAL_ARTICLES.read_text()), "voice": load_guides}.get(which, load_articles)()
    sweep_id = str(time.time())
    with lock:
        sweep.update(id=sweep_id, started=time.time(), release=dict(release), recorded=False, set=which,
                     articles={s: {"status": "queued", "title": a["title"], "steps": a["steps"], "audio": a.get("audio"),
                                   "company": a.get("company"), "article_url": a.get("article_url")} for s, a in arts.items()})
    for slug, art in arts.items():
        threading.Thread(target=run_article, args=(sweep_id, slug, art), daemon=True).start()


# ---------------------------------------------------------------- ElevenLabs alert
_tts_cache = {}
_shot_cache = {}  # shortcut: unbounded, fine for a day of demo runs; add an LRU before running this for weeks


def tts(text):
    key = os.getenv("ELEVENLABS_KEY") or os.getenv("ELEVENLABS_API_KEY")
    # Only our own alert sentence: the tunnel is public and this spends ElevenLabs credits.
    if not key or not text.startswith("Promise Check alert."):
        return None
    if text not in _tts_cache:
        voice = os.getenv("ELEVENLABS_VOICE", "JBFqnCBsd6RMkjVDRZzb")
        try:
            r = httpx.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                           headers={"xi-api-key": key}, json={"text": text, "model_id": "eleven_turbo_v2_5"}, timeout=30)
            r.raise_for_status()
        except httpx.HTTPError as e:
            print("ElevenLabs failed:", e)
            return None
        _tts_cache[text] = r.content
    return _tts_cache[text]


# ---------------------------------------------------------------- sandbox app (Brewbox)
STYLE = """<meta name=viewport content="width=device-width,initial-scale=1"><style>
body{font:16px system-ui,sans-serif;margin:0;background:#faf7f2;color:#222}
nav{background:#3b2a20;padding:12px 16px}nav a{color:#fff;margin-right:18px;text-decoration:none;font-weight:600}
main{max-width:640px;margin:24px auto;padding:0 16px}.card{background:#fff;border:1px solid #e5ddd2;border-radius:10px;padding:18px;margin:14px 0}
button,.btn{background:#7a4b2a;color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:15px;cursor:pointer;text-decoration:none;display:inline-block;margin:4px 6px 4px 0}
.ok{background:#e6f4ea;border:1px solid #9cd3aa;padding:12px;border-radius:8px}.err{background:#fde8e8;border:1px solid #f1a5a5;padding:12px;border-radius:8px}
input,select{font-size:15px;padding:8px;border:1px solid #ccc;border-radius:6px}</style>"""


def page(title, body):
    return f"<!doctype html><title>{title} · Brewbox</title>{STYLE}<nav><a href=/app>Brewbox</a><a href=/app/account>Account</a><a href=/app/settings>Settings</a><a href=/help>Help</a></nav><main>{body}</main>"


def address_card():
    return "<div class=card><h3>Delivery address</h3><p>12 Rivington St, EC2A 3DU</p><a class=btn href=/app/address>Change delivery address</a></div>"


def app_route(path, q):
    r = release
    if path == "/app":
        return page("Home", "<h1>Good morning, Sam</h1><div class=card>Your next bag of <b>Weekly Beans</b> ships Monday.</div>")
    if path == "/app/account":
        buttons = "<a class=btn href=/app/pause>Pause subscription</a>"
        buttons += "<a class=btn href=/app/account/plan>Manage plan</a>" if r["rename_cancel"] else "<a class=btn href=/app/cancel>Cancel subscription</a>"
        body = f"<h1>Account</h1><div class=card><h3>Subscription</h3><p>Weekly Beans · £9/week · Active</p>{buttons}</div>"
        return page("Account", body + ("" if r["move_address"] else address_card()))
    if path == "/app/account/plan":
        return page("Manage plan", "<h1>Manage plan</h1><div class=card><p>Weekly Beans · £9/week</p><a class=btn href=/app/cancel?v=2>End membership</a></div>")
    if path == "/app/settings":
        body = "<h1>Settings</h1><div class=card><h3>Notifications</h3><label><input type=checkbox checked> Email me before each delivery</label></div>"
        return page("Settings", body + (address_card() if r["move_address"] else ""))
    if path == "/app/pause":
        return page("Pause", "<h1>Pause subscription</h1><form action=/app/pause/done class=card><p>Pause for how long?</p><select name=weeks><option>1 week<option>2 weeks<option>4 weeks</select><p><button>Confirm pause</button></p></form>")
    if path == "/app/pause/done":
        if r["break_pause"]:
            return page("Error", "<h1>Pause subscription</h1><div class=err>Something went wrong (error 500). Your subscription has not been paused. Please try again later.</div>")
        return page("Paused", "<div class=ok>Your subscription is paused.</div>")
    if path == "/app/cancel":
        label = "Yes, end membership" if q.get("v") else "Yes, cancel"
        return page("Cancel", f"<h1>Are you sure?</h1><div class=card><p>You will lose your founding-member price.</p><a class=btn href=/app/cancel/done>{label}</a></div>")
    if path == "/app/cancel/done":
        return page("Cancelled", "<div class=ok>Your subscription has been cancelled.</div>")
    if path == "/app/address":
        return page("Address", "<h1>Change delivery address</h1><form action=/app/address/done class=card><label>Postcode <input name=postcode></label><p><button>Save address</button></p></form>")
    if path == "/app/address/done":
        return page("Saved", "<div class=ok>Address updated.</div>")
    return None


def help_route(path):
    arts = load_articles()
    if path == "/help":
        items = "".join(f"<li><a href=/help/{s}>{html.escape(a['title'])}</a></li>" for s, a in arts.items())
        return page("Help", f"<h1>Help centre</h1><ul class=card>{items}</ul>")
    slug = path.removeprefix("/help/")
    if slug in arts:
        a = arts[slug]
        steps = "".join(f"<li>{html.escape(s)}</li>" for s in a["steps"])
        return page(a["title"], f"<h1>{html.escape(a['title'])}</h1><ol class=card>{steps}</ol>")
    return None


PHONE_STYLE = """<meta name=viewport content="width=device-width,initial-scale=1"><style>
:root{--ink:#0B0A10;--text:#F3F0FA;--mute:#9C96AE;--lilac:#B8A6FF;--line:rgba(255,255,255,.08)}
*{box-sizing:border-box}html{background:#0B0A10}body{margin:0 auto;max-width:560px;min-height:100vh;padding:28px 16px;overflow-x:hidden;background:radial-gradient(120% 60% at 50% 0%,#221a3d 0%,var(--ink) 60%);color:var(--text);font:100%/1.5 system-ui,-apple-system,sans-serif}
h2{font-size:1.75rem;line-height:1.1;letter-spacing:-.02em;margin:0 0 .4rem}p{color:var(--mute);margin:0 0 1.2rem}
label{overflow-wrap:anywhere;display:flex;gap:14px;align-items:flex-start;background:rgba(255,255,255,.05);backdrop-filter:blur(20px) saturate(180%);border:1px solid var(--line);border-radius:16px;padding:16px;margin:10px 0;transition:transform 100ms ease-out}
label:active,button:active{transform:scale(.97)}input{width:22px;height:22px;accent-color:var(--lilac);flex:none;margin-top:2px}
button{width:100%;margin-top:14px;padding:17px;font:600 1.1rem system-ui;border:0;border-radius:16px;background:var(--lilac);color:#140f24;transition:transform 100ms ease-out}
.done{font-size:1.6rem;line-height:1.2;letter-spacing:-.02em;margin-top:24vh;text-align:center}.done p{font-size:1.05rem;letter-spacing:0;margin:1rem auto 0;max-width:30ch}.done a{display:inline-block;margin-top:1.1rem;color:var(--lilac);font-size:1rem}.done a.watch{margin-top:1.8rem;padding:14px 26px;border-radius:14px;background:var(--lilac);color:#140f24;font-weight:600;text-decoration:none}</style>"""
RELEASE_PAGE = PHONE_STYLE + """<title>Ship a release</title><h2>Ship a secret release to Brewbox</h2><p>Pick any changes, or none. The agents don't know what you chose.</p><form method=post action=/release>__BOXES__<button>Ship secret release</button></form>"""
RELEASE_DONE = PHONE_STYLE + """<title>Release</title><div class=done>__MSG__</div>"""
# Without an H key (the public copy after the hackathon) nobody's credits can be spent: point people to the repo instead.
NO_KEY_MSG = ("Live agent runs are switched off on this public copy, so it never spends anyone's credits. "
              "To run it, deploy it from the repo with your own H Company API key: github.com/MohammadSadeghSalehi/promise-check")
NO_KEY_PAGE = RELEASE_DONE.replace("__MSG__", "Live runs are switched off here.<p>This public copy doesn't run agents, so it never spends anyone's credits. "
              "Deploy it from the repo with your own H Company API key, or watch a real run in the demo video.</p>"
              "<a href=https://github.com/MohammadSadeghSalehi/promise-check class=watch>Get the code</a><br>"
              "<a href=https://github.com/MohammadSadeghSalehi/promise-check/blob/main/video/demo/promise-check-demo.mp4>Watch the 2-minute real run</a>")


def live_runs():
    return bool(os.getenv("HAI_API_KEY"))


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    def send(self, body, ctype="text/html; charset=utf-8", code=200):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass

    def send_file_range(self, f, ctype):
        """Serve a file with HTTP Range support, which browsers need to seek in video."""
        size = f.stat().st_size
        rng = self.headers.get("Range", "")
        start, end = 0, size - 1
        if rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            try:
                start = int(a) if a else max(0, size - int(b))
                end = min(int(b), size - 1) if a and b else end
            except ValueError:
                start, end = 0, size - 1
            if start > end or start >= size:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "max-age=3600")
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(f, "rb") as fh:  # stream in pieces so many viewers don't hold the whole film in memory
            fh.seek(start)
            left = end - start + 1
            while left > 0 and (chunk := fh.read(min(65536, left))):
                self.wfile.write(chunk)
                left -= len(chunk)

    def is_presenter(self):
        # Hosted: the presenter sends ADMIN_TOKEN. Laptop + tunnel: tunnel traffic is marked by Cloudflare's header.
        token = os.getenv("ADMIN_TOKEN")
        return (self.headers.get("X-Admin-Token") == token) if token else not self.headers.get("Cf-Connecting-Ip")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self.send((ROOT / "landing.html").read_bytes())
        if u.path in ("/live", "/live/"):
            return self.send((ROOT / "dashboard.html").read_text().replace("__PUBLIC_URL__", PUBLIC_URL))
        if u.path in ("/brand/h.svg", "/brand/elevenlabs.svg"):
            name = "h-logo-white.svg" if u.path.endswith("h.svg") else "elevenlabs-logo-white.svg"
            return self.send((ROOT / "assets" / "logos" / name).read_bytes(), "image/svg+xml")
        if u.path == "/api/stats":
            runs = load_runs()
            arts = [a for r in runs for a in r["articles"].values()]
            return self.send(json.dumps({"releases": len(runs), "total": len(arts), "right": sum(a["want"] == a["got"] for a in arts)}), "application/json")
        if u.path.startswith("/app"):
            out = app_route(u.path, q)
            return self.send(out) if out else self.send("not found", code=404)
        if u.path.startswith("/help"):
            out = help_route(u.path)
            return self.send(out) if out else self.send("not found", code=404)
        if u.path == "/release" and not live_runs():
            return self.send(NO_KEY_PAGE)
        if u.path == "/release":
            boxes ="".join(f"<label><input type=checkbox name={k}>{html.escape(v)}</label>" for k, v in RELEASE_LABELS.items())
            return self.send(RELEASE_PAGE.replace("__BOXES__", boxes))
        if u.path == "/api/state":
            with lock:
                arts = {"real": lambda: json.loads(REAL_ARTICLES.read_text()),
                        "voice": lambda: json.loads(GUIDES.read_text())}.get(sweep.get("set"), load_articles)()
                # The judge's release is the answer key: withhold it until the verdicts land.
                hide = busy()
                view = {**sweep, "release": {k: False for k in release}} if hide else sweep
                return self.send(json.dumps({"release": {k: False for k in release} if hide else release, "sweep": view, "runs": load_runs()[-12:],
                                             "articles": arts, "has_real": REAL_ARTICLES.exists(), "guests_paused": guests["paused"]}), "application/json")
        if u.path == "/shot":
            src = q.get("src", [""])[0]
            host = urllib.parse.urlparse(src).hostname or ""
            if not src.startswith("https://") or host not in ("agp.hcompany.ai", "agp.eu.hcompany.ai"):  # never send our key elsewhere
                return self.send("bad src", code=400)
            if src not in _shot_cache:
                r = httpx.get(src, headers={"Authorization": "Bearer " + os.environ["HAI_API_KEY"]}, follow_redirects=True, timeout=20)
                if r.status_code != 200:
                    return self.send("screenshot unavailable", code=502)
                _shot_cache[src] = (r.content, r.headers.get("content-type", "image/png"))
            body, ctype = _shot_cache[src]
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "max-age=3600")
            self.end_headers()
            return self.wfile.write(body)
        if u.path == "/api/whoami":
            return self.send(json.dumps({"presenter": self.is_presenter()}), "application/json")
        if u.path == "/api/findings":  # verified real-site findings, read-only evidence
            return self.send((ROOT / "evidence" / "findings.json").read_bytes(), "application/json")
        if u.path.startswith("/evidence/"):
            name = u.path.removeprefix("/evidence/")
            shots = {x for f in json.loads((ROOT / "evidence" / "findings.json").read_text()) for x in (f.get("shot"), f.get("full")) if x}
            if name not in shots:  # only the screenshots the findings cite
                return self.send("not found", code=404)
            return self.send((ROOT / "evidence" / name).read_bytes(), "image/jpeg")
        if u.path == "/logo.svg":
            return self.send((ROOT / "assets/logos/promise-check-mark.svg").read_bytes(), "image/svg+xml")
        if u.path in ("/film.mp4", "/film-poster.jpg"):
            f = ROOT / ("video/launch/promise-check-x-cut.mp4" if u.path == "/film.mp4" else "assets/x_post_1600.jpg")
            if not f.is_file():
                return self.send("not found", code=404)
            return self.send_file_range(f, "video/mp4" if u.path == "/film.mp4" else "image/jpeg")
        if u.path.startswith("/guides/"):
            name = u.path.removeprefix("/guides/")
            f = ROOT / "assets" / "guides" / name
            if "/" in name or not name.endswith((".mp3", ".mp4")) or not f.is_file():  # only our own guide recordings
                return self.send("not found", code=404)
            return self.send_file_range(f, "video/mp4" if name.endswith(".mp4") else "audio/mpeg")
        if u.path == "/tts":
            audio = tts(q.get("text", [""])[0][:300])
            return self.send(audio, "audio/mpeg") if audio else self.send("no ElevenLabs key", code=503)
        self.send("not found", code=404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode()) if n else {}
        # The room may ship a release; only the presenter may drive the dashboard. Hosted: the presenter sends
        # ADMIN_TOKEN. Laptop + tunnel: tunnel traffic also arrives from localhost, so Cloudflare's header marks it.
        # Open for the hackathon: guests may run the sandbox and the spoken guides, decide, re-check and reset.
        # Real-site checks stay presenter-only: they send agents to other companies' websites.
        guest_ok = (u.path == "/api/sweep" and form.get("set", ["demo"])[0] in ("demo", "voice")) or u.path == "/api/reset" or \
                   (u.path in ("/api/approve", "/api/reject", "/api/confirm", "/api/dismiss", "/api/recheck") and sweep.get("set", "demo") in ("demo", "voice"))
        if u.path.startswith("/api/") and not guest_ok and not self.is_presenter():
            return self.send('{"error":"presenter only"}', "application/json", 403)
        # Guest runs share the presenter's H agent quota, so the presenter can pause them while presenting.
        if guests["paused"] and not self.is_presenter() and (u.path == "/release" or (u.path in ("/api/sweep", "/api/reset", "/api/recheck") and guest_ok)):
            msg = "A live demo is running on stage. Try again in a few minutes."
            return self.send(RELEASE_DONE.replace("__MSG__", msg) if u.path == "/release" else json.dumps({"error": msg}),
                             "text/html; charset=utf-8" if u.path == "/release" else "application/json", 423)
        if u.path in ("/release", "/api/sweep", "/api/recheck") and not live_runs():
            return self.send(NO_KEY_PAGE if u.path == "/release" else json.dumps({"error": NO_KEY_MSG}),
                             "text/html; charset=utf-8" if u.path == "/release" else "application/json", 503)
        if u.path == "/api/guests":
            guests["paused"] = not guests["paused"]
            return self.send(json.dumps(guests), "application/json")
        if u.path in ("/release", "/api/sweep", "/api/reset") and busy():
            # Changing the app under running agents would corrupt their verdicts.
            msg = "Agents are mid-run. Try again in a minute."
            return self.send(RELEASE_DONE.replace("__MSG__", msg) if u.path == "/release" else json.dumps({"error": msg}),
                             "text/html; charset=utf-8" if u.path == "/release" else "application/json", 409)
        if u.path == "/release":
            with lock:
                for k in release:
                    release[k] = k in form
            start_sweep()
            return self.send(RELEASE_DONE.replace("__MSG__", "Release shipped.<p>Three agents are now reading Brewbox's help articles. They'll find what you changed in about a minute.</p><a href=/live class=watch>Watch it live</a><br><a href=/release>Ship another</a>"))
        if u.path == "/api/sweep":
            which = form.get("set", ["demo"])[0]
            if which == "voice" and not eleven_key():
                return self.send('{"error":"voice guides need ELEVENLABS_KEY"}', "application/json", 400)
            if which == "real" and not REAL_ARTICLES.exists():
                return self.send('{"error":"no real_articles.json"}', "application/json", 400)
            try:
                start_sweep(which)
            except httpx.HTTPError as e:  # transcription failed: say so instead of hanging the dashboard
                return self.send(json.dumps({"error": f"ElevenLabs transcription failed: {e}"}), "application/json", 502)
            return self.send("{}", "application/json")
        if u.path == "/api/recheck":
            slug = form.get("slug", [""])[0]
            if slug not in sweep["articles"] or sweep["articles"][slug]["status"] in ("queued", "running"):
                return self.send('{"error":"cannot recheck"}', "application/json", 400)
            start_recheck(slug)
            return self.send("{}", "application/json")
        if u.path == "/api/reset":
            shutil.copy(ARTICLES_ORIGINAL, ARTICLES)
            shutil.copy(GUIDES_ORIGINAL, GUIDES)
            with lock:
                for k in release:
                    release[k] = False
                sweep.update(id=None, articles={})
            return self.send("{}", "application/json")
        if u.path in ("/api/approve", "/api/confirm") and sweep.get("set") == "real":
            # We never publish to, or declare incidents for, someone else's product.
            return self.send('{"error":"real-site results are drafts only"}', "application/json", 400)
        if u.path == "/api/approve":
            slug = form.get("slug", [""])[0]
            with lock:
                card = sweep["articles"].get(slug, {})
                steps = (card.get("verdict") or {}).get("corrected_steps")
            if not steps:
                return self.send('{"error":"no correction"}', "application/json", 400)
            if sweep.get("set") == "voice":
                guides = json.loads(GUIDES.read_text())
                new_audio = f"assets/guides/{slug}.v{int(time.time())}.mp3"
                try:
                    record_guide(steps, new_audio, guides[slug].get("voice"))
                except httpx.HTTPError as e:
                    return self.send(json.dumps({"error": f"ElevenLabs failed: {e}"}), "application/json", 502)
                guides[slug]["audio"] = new_audio  # the next check re-transcribes this new recording
                GUIDES.write_text(json.dumps(guides, indent=2))
                with lock:
                    card.update(decision="approved", new_audio=new_audio)
                return self.send("{}", "application/json")
            arts = load_articles()
            arts[slug]["steps"] = steps
            ARTICLES.write_text(json.dumps(arts, indent=2))
            with lock:
                card["decision"] = "approved"
            return self.send("{}", "application/json")
        if u.path in ("/api/reject", "/api/confirm", "/api/dismiss"):
            slug = form.get("slug", [""])[0]
            with lock:
                if slug in sweep["articles"]:
                    sweep["articles"][slug]["decision"] = {"reject": "rejected", "confirm": "confirmed", "dismiss": "dismissed"}[u.path.rsplit("/", 1)[1]]
            return self.send("{}", "application/json")
        self.send("not found", code=404)


if __name__ == "__main__":
    print(f"Promise Check on http://localhost:{PORT}  (public: {PUBLIC_URL})")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
