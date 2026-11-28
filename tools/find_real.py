"""Ask H's research agent for real, archived help articles whose steps can be checked on today's public site.

Usage: .venv/bin/python tools/find_real.py  ->  writes assets/h_candidates.json
"""
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
for line in (ROOT / ".env").read_text().splitlines():
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("'\""))

from hai_agents import Client, HaiAgentsEnvironment  # noqa: E402
from pydantic import BaseModel  # noqa: E402


class Candidate(BaseModel):
    company: str
    title: str
    article_url: str          # the archived copy on web.archive.org, or the live article
    archived_date: str | None  # e.g. "2023-04-12" if from the Wayback Machine
    start_url: str            # the company's public site where the steps begin
    goal: str
    steps: list[str]          # numbered steps exactly as that version published them


class Shortlist(BaseModel):
    candidates: list[Candidate]


TASK = """Find up to 5 real help-centre articles from well-known consumer businesses (UK preferred) that tell customers how to do something on the company's PUBLIC website without logging in, buying, or submitting personal data. Examples: find store opening hours, use a store locator, find the returns policy, check delivery options, change site language or currency, find a size guide, plan a journey on a transport operator's site.

Prefer OLD versions: open the article on the Wayback Machine (web.archive.org) and take a copy from 2021-2024, because websites change and old instructions may no longer match. If no archived copy exists, use the current article.

Only include articles you actually opened and read in this session. Copy each step exactly as that version published it (3-6 steps). Give the archive URL you read as article_url and its date as archived_date (null if current). start_url is the company's live public page where the steps start."""

client = Client(environment=HaiAgentsEnvironment[os.getenv("HAI_REGION", "EU")])
result = client.run_session(agent="h/deep-search-pro", messages=TASK, answer_schema=Shortlist, max_time_s=900)
print(result.status, result.error or "")
if isinstance(result.answer, Shortlist):
    out = ROOT / "assets" / "h_candidates.json"
    out.write_text(json.dumps([c.model_dump() for c in result.answer.candidates], indent=2))
    print(out, len(result.answer.candidates), "candidates")
else:
    print("raw answer:", str(result.answer)[:2000])
