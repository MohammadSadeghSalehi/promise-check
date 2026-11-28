# Promise Check

**Your help centre is a test suite of every journey your customers take. Nobody runs it. Promise Check runs it after every release.**

Every help article is a promise: "Go to Account, click Cancel subscription." Products ship weekly and articles don't keep up, so customers follow dead instructions, get stuck, and open a ticket. Sometimes the journey isn't just mis-documented but actually broken, and nobody finds out until complaints arrive.

Promise Check hands each help article to an [H Company](https://hcompany.ai) computer-use agent, which follows it word for word on the live product, like a customer would. Each article gets one of three verdicts:

| Verdict | What happens next |
|---|---|
| **Promise kept** | Nothing to do |
| **Article is stale** (a button was renamed or moved) | The agent finds the new route, completes it, and writes a verified correction. A human approves it, the help centre updates, and a re-check turns it green |
| **Journey is broken** (the goal can't be reached) | A proposed incident with the failing step, a screenshot and the agent's replay, flagged with "customer tickets so far: 0". A human declares it, and an ElevenLabs voice announces the alert |

## Why it needs a computer-use agent

A help article is prose written for a person looking at a screen. No test script exists for it, and no selector maps to "click Cancel subscription". The agent reads the instruction, looks at the real interface, and acts, which is exactly what the customer does.

The agent runs in two passes. The **literal pass** follows the published wording and stops at the first mismatch, even if a similar button exists, so a capable agent can't quietly work around a stale article. The **explore pass** then tries to reach the goal by any route. Together they separate "the docs are wrong" (fix the article) from "the product is broken" (raise an incident).

## Demo

`Brewbox` is a sandbox coffee-subscription app with its own help centre. A judge scans the QR code on the dashboard and secretly ships a release: renaming Cancel, moving the address form, or shipping a bug in Pause. Three agents then sweep the three articles in parallel, and the run-history panel scores every sweep against the release that was actually shipped.

## Run it

```bash
uv venv -p 3.12 && uv pip install hai-agents pydantic httpx
cloudflared tunnel --url http://localhost:8000     # the H cloud browser needs a public URL
```

Create `.env`:

```
HAI_API_KEY=...
HAI_REGION=EU
ELEVENLABS_KEY=...          # optional, for the spoken alert
PUBLIC_URL=https://<your-tunnel>.trycloudflare.com
```

```bash
.venv/bin/python app.py
```

Open http://localhost:8000.

## Files

- `app.py`: the sandbox app, help centre, release page, agent sweep and API, in one server using the Python standard library plus the `hai-agents` SDK
- `dashboard.html`: the live dashboard
- `articles.json`: the help centre (`articles.original.json` is the reset copy)

Built in a day at the H Company Computer Use Agents Hackathon, London, 28 November 2026.
