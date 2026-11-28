"""Timing test for the H Agents API: 3 parallel checkout runs on a public demo shop.

Setup:  needs Python 3.10+:  uv venv -p 3.12 && uv pip install hai-agents pydantic
Run:    HAI_API_KEY=... python smoke_test.py      (set HAI_REGION=EU for an EU-platform key)
Answers the gating question: does one round of 3 parallel runs finish in ~45 s?
"""
import os
import pathlib
import time

# Load KEY=value lines from ./.env without adding a dependency.
_env = pathlib.Path(__file__).with_name(".env")
if _env.exists():
    for _line in _env.read_text().splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip("'\""))
from concurrent.futures import ThreadPoolExecutor

from hai_agents import Client, HaiAgentsEnvironment
from pydantic import BaseModel


class Verdict(BaseModel):
    reached_checkout_overview: bool
    failing_step: str | None
    what_i_saw: str


TASK = (
    "Go to https://www.saucedemo.com, log in as {user} with password secret_sauce, "
    "add the Sauce Labs Backpack to the cart, open the cart, click Checkout, fill in "
    "name Test User and postcode E1 6AN, and continue to the order overview. "
    "Stop there; do not click Finish. Report whether you reached the overview."
)
# standard_user is the control; the other two are the site's deliberately broken accounts.
USERS = ["standard_user", "problem_user", "error_user"]

# The hackathon signup is platform.us.hcompany.ai, but the SDK defaults to EU.
client = Client(environment=HaiAgentsEnvironment[os.getenv("HAI_REGION", "US")])  # reads HAI_API_KEY


def run(user):
    t0 = time.time()
    r = client.run_session(
        agent="h/web-surfer-flash",
        messages=TASK.format(user=user),
        answer_schema=Verdict,
        max_time_s=180,
    )
    return user, time.time() - t0, r.status, r.answer


t0 = time.time()
with ThreadPoolExecutor(3) as pool:
    for user, secs, status, answer in pool.map(run, USERS):
        print(f"{user:15} {secs:5.0f}s  {status}  {answer}")
total = time.time() - t0
print(f"round of 3 in parallel: {total:.0f}s")
assert total < 180, "too slow even for the fallback plan"
