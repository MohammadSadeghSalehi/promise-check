"""Promise Check: one server for the sandbox app, its help centre, the judge's release page,
the H agent sweep and the dashboard.

Run:  .venv/bin/python app.py      (reads .env; PUBLIC_URL must be the tunnel URL)
"""
import html
import json
import os
import pathlib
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
if not ARTICLES_ORIGINAL.exists():
    shutil.copy(ARTICLES, ARTICLES_ORIGINAL)

client = Client(environment=HaiAgentsEnvironment[os.getenv("HAI_REGION", "EU")])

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


def prompt_for(slug, art):
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(art["steps"], 1))
    return f"""You are auditing a help-centre article against the live product. The article is a promise to customers.

Article: "{art['title']}"
Goal of the article: {art['goal']}
Steps exactly as published:
{steps}

PHASE 1, LITERAL. Go to {PUBLIC_URL}/app and follow the published steps exactly as written, one at a time. Do not improvise, search, or look for alternatives. At every step, check that the screen matches the article's words: the same menu names, button labels and the success message. Stop Phase 1 at the first step where the screen does not match the words exactly, or where an error appears. A label that is different, moved, or missing counts as a mismatch even if something similar exists.

PHASE 2, ONLY IF PHASE 1 STOPPED. Go back to {PUBLIC_URL}/app and try to achieve the goal by any route inside the app (never the /help pages). Use at most about 8 actions. If you reach the goal, write the corrected customer-facing steps using the exact labels you clicked, in the same style as the article. If an error stops you on every route, the goal is not achieved.

Answer:
- promise_kept: true only if every published step matched exactly and the success message appeared.
- failed_step: the number of the first published step that did not match (null if kept).
- expected_text: what the article says at that step.
- what_is_there_instead: what the screen actually showed there.
- goal_achieved: whether the goal was reached in either phase.
- corrected_steps: the working steps if Phase 2 reached the goal, otherwise an empty list."""


def run_article(sweep_id, slug, art):
    card = sweep["articles"][slug]
    try:
        handle = client.start_session(
            agent="h/web-surfer-flash",
            messages=prompt_for(slug, art),
            answer_schema=Verdict,
            max_time_s=float(os.getenv("MAX_TIME_S", "150")),
        )
        try:
            replay = handle.get().agent_view_url
        except Exception:
            replay = None
        with lock:
            card.update(status="running", session_id=handle.id, replay_url=replay)
        for ev in handle.stream():
            data = getattr(ev, "data", None)
            d = data.dict() if hasattr(data, "dict") else (data or {})
            kind = d.get("kind")
            with lock:
                if sweep["id"] != sweep_id:
                    return
                if kind == "observation_event" and d.get("image"):
                    card["shot"] = d["image"].get("source")
                    card["page"] = (d.get("metadata") or {}).get("title")
                elif kind == "policy_event":
                    thought = (d.get("reasoning_content") or d.get("content") or "").strip()
                    if thought:
                        card["thought"] = thought[:300]
                    card["steps_taken"] = card.get("steps_taken", 0) + 1
        result = handle.wait_for_completion()
        v = result.answer if isinstance(result.answer, Verdict) else None
        with lock:
            if v is None:
                card.update(status="error", error=result.error or f"no verdict ({result.status})")
            else:
                outcome = "kept" if v.promise_kept else ("stale" if v.goal_achieved and v.corrected_steps else "broken")
                card.update(status="done", outcome=outcome, verdict=v.model_dump())
    except Exception as e:  # a dead session must not take the sweep down
        with lock:
            card.update(status="error", error=f"{type(e).__name__}: {e}"[:300])
    finally:
        finish_if_done(sweep_id)


def finish_if_done(sweep_id):
    with lock:
        if sweep["id"] != sweep_id or any(c["status"] in ("queued", "running") for c in sweep["articles"].values()):
            return
        if sweep.get("recorded"):
            return
        sweep["recorded"] = True
        rows = {}
        for slug, c in sweep["articles"].items():
            flag, bad = EXPECTED[slug]
            want = bad if sweep["release"][flag] else "kept"
            rows[slug] = {"want": want, "got": c.get("outcome", "error"), "secs": round(time.time() - sweep["started"])}
        runs = load_runs()
        runs.append({"id": sweep_id, "at": time.strftime("%H:%M:%S"), "release": sweep["release"], "articles": rows})
        RUNS.write_text(json.dumps(runs, indent=1))


def start_sweep():
    arts = load_articles()
    sweep_id = str(time.time())
    with lock:
        sweep.update(id=sweep_id, started=time.time(), release=dict(release), recorded=False,
                     articles={s: {"status": "queued", "title": a["title"], "steps": a["steps"]} for s, a in arts.items()})
    for slug, art in arts.items():
        threading.Thread(target=run_article, args=(sweep_id, slug, art), daemon=True).start()


# ---------------------------------------------------------------- ElevenLabs alert
_tts_cache = {}


def tts(text):
    key = os.getenv("ELEVENLABS_KEY") or os.getenv("ELEVENLABS_API_KEY")
    if not key:
        return None
    if text not in _tts_cache:
        voice = os.getenv("ELEVENLABS_VOICE", "JBFqnCBsd6RMkjVDRZzb")
        r = httpx.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                       headers={"xi-api-key": key}, json={"text": text, "model_id": "eleven_turbo_v2_5"}, timeout=30)
        r.raise_for_status()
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
        return page("Paused", f"<div class=ok>Your subscription is paused for {html.escape(q.get('weeks', ['2 weeks'])[0])}.</div>")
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


RELEASE_PAGE = """<!doctype html><title>Ship a release</title><meta name=viewport content="width=device-width,initial-scale=1">
<style>body{font:18px system-ui;margin:0;padding:20px;background:#111;color:#eee}label{display:block;background:#222;border-radius:10px;padding:16px;margin:12px 0}
input{transform:scale(1.5);margin-right:12px}button{width:100%;padding:18px;font-size:20px;border:0;border-radius:10px;background:#5b8cff;color:#fff}</style>
<h2>Ship a release to Brewbox</h2><p>Tick any changes. Nobody on stage can see what you pick.</p><form method=post action=/release>__BOXES__<button>Ship release</button></form>"""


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

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self.send((ROOT / "dashboard.html").read_text().replace("__PUBLIC_URL__", PUBLIC_URL))
        if u.path.startswith("/app"):
            out = app_route(u.path, q)
            return self.send(out) if out else self.send("not found", code=404)
        if u.path.startswith("/help"):
            out = help_route(u.path)
            return self.send(out) if out else self.send("not found", code=404)
        if u.path == "/release":
            boxes = "".join(f"<label><input type=checkbox name={k}>{html.escape(v)}</label>" for k, v in RELEASE_LABELS.items())
            return self.send(RELEASE_PAGE.replace("__BOXES__", boxes))
        if u.path == "/api/state":
            with lock:
                return self.send(json.dumps({"release": release, "sweep": sweep, "runs": load_runs()[-12:],
                                             "articles": load_articles()}), "application/json")
        if u.path == "/shot":
            src = q.get("src", [""])[0]
            if not src.startswith("https://agp."):  # only proxy H screenshots, with our key
                return self.send("bad src", code=400)
            r = httpx.get(src, headers={"Authorization": "Bearer " + os.environ["HAI_API_KEY"]}, follow_redirects=True, timeout=20)
            return self.send(r.content, r.headers.get("content-type", "image/png"), r.status_code)
        if u.path == "/tts":
            audio = tts(q.get("text", [""])[0][:300])
            return self.send(audio, "audio/mpeg") if audio else self.send("no ElevenLabs key", code=503)
        self.send("not found", code=404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode()) if n else {}
        if u.path == "/release":
            with lock:
                for k in release:
                    release[k] = k in form
            start_sweep()
            return self.send("<meta name=viewport content='width=device-width'><h2 style='font:22px system-ui;padding:20px'>Shipped. Watch the screen.</h2>")
        if u.path == "/api/sweep":
            start_sweep()
            return self.send("{}", "application/json")
        if u.path == "/api/reset":
            shutil.copy(ARTICLES_ORIGINAL, ARTICLES)
            with lock:
                for k in release:
                    release[k] = False
                sweep.update(id=None, articles={})
            return self.send("{}", "application/json")
        if u.path == "/api/approve":
            slug = form.get("slug", [""])[0]
            with lock:
                card = sweep["articles"].get(slug, {})
                steps = (card.get("verdict") or {}).get("corrected_steps")
            if not steps:
                return self.send('{"error":"no correction"}', "application/json", 400)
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
