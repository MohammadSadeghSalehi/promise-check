<p align="center">
  <img src="assets/logos/promise-check-mark.svg" width="96" alt="Promise Check logo">
</p>

<h1 align="center">Promise Check</h1>

<p align="center"><b>Your help centre is a test suite nobody runs. Promise Check runs it.</b></p>

<p align="center"><i>Multimodal docs QA for CI: computer-use agents test your help articles, video guides and phone scripts against the live product, and flag what a release broke.</i></p>

<table align="center"><tr>
  <td><img src="docs/medal-2nd.png" width="96" alt="Silver medal for second place"></td>
  <td><b>🥈 2nd place</b><br><a href="https://www.encodeclub.com/my-programmes/hcompany-computer-use-agents-hackathon-london">H Company Computer Use Agents Hackathon</a><br>London, 28 November 2026 · <a href="https://showcase.hcompany.ai/p/gh-mohammadsadeghsalehi-promise-check/">our showcase entry</a></td>
</tr></table>

<p align="center">
  <img alt="2nd place, H Company hackathon London" src="https://img.shields.io/badge/%F0%9F%A5%88%202nd%20place-H%20Company%20hackathon%2C%20London-C0C0C8?style=flat-square">
  <a href="https://promise-check.onrender.com"><img alt="Live demo" src="https://img.shields.io/badge/live%20demo-promise--check.onrender.com-B8A6FF?style=flat-square"></a>
  <a href="video/demo/promise-check-demo.mp4"><img alt="Demo: a real run" src="https://img.shields.io/badge/demo-real%20run%2C%202%3A00-FFB020?style=flat-square"></a>
  <a href="video/launch/promise-check-launch.mp4"><img alt="Launch film" src="https://img.shields.io/badge/launch%20film-58%20s-D4FF3A?style=flat-square"></a>
  <a href="https://hcompany.ai/agents-api"><img alt="Built on H Company Agents API" src="https://img.shields.io/badge/built%20on-H%20Company%20Agents%20API-F3F0FA?style=flat-square"></a>
  <a href="https://elevenlabs.io"><img alt="Voice by ElevenLabs" src="https://img.shields.io/badge/voice-ElevenLabs-F3F0FA?style=flat-square"></a>
</p>

<p align="center"><img src="docs/hero.jpg" width="820" alt="A help article says 'Account › Cancel subscription'; the agent finds 'Account › Manage plan › End membership' in the live product and drafts the corrected article"></p>

Every help article is a promise: *"Go to Account, click Cancel subscription."* Then a release renames the button, and the customer following that article gets stuck.

Promise Check hands each help article to an [H Company](https://hcompany.ai) computer-use agent, which follows it word for word on the running product, the way a customer would.

<p align="center"><img src="docs/demo.gif" width="820" alt="The dashboard after a release: one article kept, one stale with a drafted fix, one broken journey with a proposed incident"></p>

| Verdict | What happens next |
|---|---|
| 🟢 **Promise kept** | Nothing to do. |
| 🟠 **Article is stale** (a button was renamed or moved) | The agent finds the new route, completes it, and drafts a correction. A person approves it, the help centre updates, and a re-check proves it. |
| 🔴 **Journey is broken** (the goal can't be reached) | It proposes an incident with the failing step, a screenshot and the agent's replay. A person declares it, and an ElevenLabs voice alert plays. |
| ⚪ **Blocked** (captcha or access denied) | No verdict. The agent never tries to get past bot checks. |

Nothing is published and no incident is declared until a person clicks.

## How it works

```mermaid
flowchart LR
    R[Release ships] --> A[Help articles<br/>and narrated guides]
    A -->|ElevenLabs speech-to-text<br/>for video and audio| S[Published steps]
    S --> L[Literal pass<br/>H agent follows each step word for word]
    L -->|every step matches| K[Promise kept]
    L -->|first mismatch| E[Explore pass<br/>find the goal by any route]
    E -->|goal reached| F[Draft fix<br/>person approves → re-check]
    E -->|goal unreachable| I[Propose incident<br/>person declares → voice alert]
```

The **literal pass** stops at the first mismatch, even if a similar button exists, so a capable agent can't quietly work around a stale article. The **explore pass** then tries to reach the goal by any route. Comparing the two separates *the docs are wrong* from *the product is broken*.

A help article is prose written for a person looking at a screen. There's no selector for "click Cancel subscription" and no test script behind it, which is why this needs an agent that reads the screen.

<p align="center"><img src="docs/agents-running.jpg" width="820" alt="Three H agents mid-run: each browser view shows a cursor at the exact spot the agent last clicked, labelled with the element it chose"></p>

## The demo

**Brewbox** is a sandbox coffee-subscription app with its own help centre. A judge scans a QR code and secretly ships a release from their phone: rename the Cancel button, move the address form, or ship a bug in Pause. Three agents then check the three articles in parallel. The answer key stays hidden until the verdicts land, and every sweep is scored against it.

**Sandbox record:** 36 of 36 verdicts correct across 12 secret releases, scored automatically against each release's hidden answer key (one automatic retry allowed per article).

**Try it yourself:** the [hosted copy](https://promise-check.onrender.com) shows the product, the dashboard and the real-site findings, but live agent runs are switched off there now that the hackathon is over, so it spends no one's credits. Watch the [2-minute real run](video/demo/promise-check-demo.mp4), or [run it yourself](#run-it) with your own H Company API key: press **Ship a release**, tick any changes, watch three agents work, then press **Approve** or **Declare**.

With no `HAI_API_KEY` set, the server still starts and serves everything, and any attempt to run agents points visitors to this repo.

<p align="center"><img src="docs/dashboard.jpg" width="820" alt="Promise Check dashboard with verdict bands, the hidden-then-revealed answer key, and the published versus fixed steps"></p>

### Narrated guides

Video guides and recorded support-line answers make the same promises out loud. ElevenLabs Scribe transcribes them, the same agent checks them, and once a person approves the fix, ElevenLabs re-records the narration, which is then transcribed and checked again. (Sandbox demo: a Brewbox video guide and a support-line answer.)

## Real help centres

We also ran it read-only on published articles from real companies: no sign-in, no purchases, non-essential cookies rejected. Every finding below was checked by a person against the agent's screenshot.

<p align="center"><img src="docs/real-sites.jpg" width="820" alt="Three real findings: Next, National Express and SNCF Connect, each showing the article's wording struck through and the live button label"></p>

| Company | The article says | The live site shows |
|---|---|---|
| [Next](https://zendesk.next.co.uk/hc/en-gb/articles/4407489456657-What-are-my-delivery-options) (Zendesk help centre) | Click "Stock Check & Reserve" | **STORE STOCK CHECKER** |
| [National Express](https://faq.nationalexpress.com/s/article/How-do-I-use-the-journey-planner-1581438958098) | Click "Find My Journey" | **Search** |
| [SNCF Connect](https://www.sncf-connect.com/en-en/help/buy-book-train-ticket-online) | Click on "View prices" | **See prices** |

These are small wording drifts, not outages. National Rail and Deutsche Bahn articles checked out as correct. Where the agent got a verdict wrong, or a site blocked it, that's recorded too: see [evidence/FINDINGS.md](evidence/FINDINGS.md).

## Where it goes: multimodal docs QA in CI

Every deploy already runs unit tests, but nothing tests the instructions customers actually follow. Promise Check becomes a CI step for them: **automatic, agentic, multimodal QA for docs and user guides.**

```mermaid
flowchart LR
    D[Deploy to staging] --> W[Webhook]
    W --> P[Promise Check sweep<br/>articles · video guides · phone scripts<br/>chatbot answers · every language]
    P -->|all promises kept| G[✅ Build passes]
    P -->|article stale| Z[Fix drafted in Zendesk<br/>person approves]
    P -->|journey broken| X[❌ Build fails<br/>incident opened in incident.io]
```

| Today (working, in this repo) | Next (the CI product) |
|---|---|
| Sweep runs when someone ships a release | A deploy webhook runs it on every staging build |
| Help articles, video guides and a support-line answer | Every format, including chatbot answers, in every locale |
| A person approves fixes in the dashboard | Fixes land as Zendesk drafts; a broken promise fails the build like a failing test |
| Public pages only | Login-protected journeys through H's saved browser profiles |

A help article is prose for a person looking at a screen, with no selectors, so only an agent that uses the product can test it. That makes the help centre a test suite that already exists and that nobody runs.

## Run it

```bash
uv venv -p 3.12 && uv pip install -r requirements.txt
cloudflared tunnel --url http://localhost:8000     # the H cloud browser needs a public URL
```

Create `.env`:

```
HAI_API_KEY=...                 # H Company Agents API
HAI_REGION=EU
ELEVENLABS_KEY=...              # voice alert, transcription and re-recording
ADMIN_TOKEN=...                 # protects the dashboard buttons on a public URL
PUBLIC_URL=https://<your-tunnel>.trycloudflare.com
```

```bash
.venv/bin/python app.py
```

Open `http://localhost:8000/` for the landing page, or `http://localhost:8000/live?key=<ADMIN_TOKEN>` once for the presenter dashboard (the browser remembers the key). The judges' release page is `/release`.

**Deploy:** the `Dockerfile` runs unchanged on any container host. The live demo runs on Render's free plan.

## What's inside

| Path | What it is |
|---|---|
| `app.py` | One server: the Brewbox sandbox, its help centre, the release page, the agent sweep (H `hai-agents` SDK), ElevenLabs calls and the API |
| `dashboard.html` | The live dashboard |
| `articles.json`, `guides.json` | The help centre and narrated guides (`*.original.json` are the reset copies) |
| `evidence/` | Real-site findings, screenshots and the full log of what was and wasn't trusted |
| `video/launch/` | The launch film: `film.html` renders every frame from code, plus the voice-over, score and render scripts |
| `docs/` | Pitch script, submission text and the X post |

## Sponsors

<p align="center">
  <a href="https://hcompany.ai"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/h-logo-white.svg">
    <img src="assets/logos/h-logo-dark.svg" height="44" alt="H Company">
  </picture></a>
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://elevenlabs.io"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/elevenlabs-logo-white.svg">
    <img src="assets/logos/elevenlabs-logo-dark.svg" height="28" alt="ElevenLabs">
  </picture></a>
</p>

Built with [H Company](https://hcompany.ai)'s computer-use agents and [ElevenLabs](https://elevenlabs.io) voice, at the [H Company Computer Use Agents Hackathon](https://www.encodeclub.com/my-programmes/hcompany-computer-use-agents-hackathon-london) in London ([our entry](https://showcase.hcompany.ai/p/gh-mohammadsadeghsalehi-promise-check/)).

## Built with

- [H Company Agents API](https://hcompany.ai/agents-api): Holo computer-use agents in a cloud browser, with structured verdicts and live screenshots
- [ElevenLabs](https://elevenlabs.io): Scribe speech-to-text, text-to-speech for re-recorded guides and alerts, and the film's voice and score
- Built in a day at the [H Company Computer Use Agents Hackathon](https://www.encodeclub.com/my-programmes/hcompany-computer-use-agents-hackathon-london), London, 28 November 2026, where it won **2nd place**
