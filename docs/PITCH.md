# Promise Check: pitch script (2:30)

Stage setup: dashboard open at `localhost:8000`, sound on, guest runs paused on Render (press Pause guest runs on the Render dashboard at 17:00, resume after), QR code on screen, and a recorded run one click away in case the phone or the tunnel fails. The release goes in at 0:00, and everything you say up to about 1:30 is spoken while the agents work.

## 0:00 Start the release before anything else

Before I say anything else, could one of you scan this code and secretly break our product? Rename a button, move a form or ship a bug, and don't tell me which.

*(Judge ships the release. Three agent cards start.)*

## 0:15 The problem, while the agents work

Every help article is a promise: "Go to Account, click Cancel subscription." Then a release moves the button and nobody updates the article. Your help centre already describes every journey your customers take, step by step. Nobody tests it after a release. We do.

Those are three H agents, each reading one help article and following it word for word on the live product. That cursor is not an animation. It sits where the agent last clicked, labelled with the element it chose, straight from H's action stream. There's no script and no selector, because a help article is written for a person looking at a screen, and that's how the agent reads it.

## 0:55 Amber and red (narrate whichever appear)

Amber: "Step 2 says click Cancel subscription, and it isn't there." The agent found the button under Manage plan and wrote the corrected article. I press Approve, and the help centre updates.

Red: "Customers cannot pause." The words are fine; the feature fails. It proposes an incident with the screenshot and the replay. *(Voice alert plays.)* Customer tickets so far: zero.

## 1:30 Voice and video (two sentences)

The same instructions are also spoken: in video tutorials, and in the recorded answers your support line plays. ElevenLabs transcribes them, the same H agent checks them on the product, and once you approve the fix, ElevenLabs re-records the narration, which is then transcribed and tested again.

## 1:40 Real sites

We also ran it read-only on public help articles from UK and European companies. National Rail and Deutsche Bahn were spot on. At Next on Zendesk, National Express and SNCF Connect, the article tells you to press a button that now says something else. They're on the dashboard in the same form as the sandbox: the published step and the agent's drafted fix, marked draft and not sent. When the agent got a verdict wrong, a person caught it in review, and when a site blocks bots it says blocked, not broken.

## 2:10 Close

Across 12 secret releases it got 36 of 36 verdicts right, scored automatically against a hidden answer key. *(Read the live number off the Reliability panel after the last rehearsal, misses included.)* The link is live: ship a release yourself tonight. Nothing is published and no incident is declared until a person clicks. Your help centre is already your test suite. Promise Check runs it.

---

## Likely questions

**"Your real findings are label renames. Why not just diff the article text against the page?"**
A diff can spot a renamed label on a page you already know. Only an agent acting through the journey can tell whether step three is reachable, where the button moved to, and whether Pause actually paused.

**"You planted the bugs."**
In the sandbox, yes, and the judge picked which. That's why we also ran it on real sites, where nobody planted the Next or National Express findings.

**"How big are the real findings?"**
Small. Each is a button that changed its name; Next's article even has "Store Stock Checker" as a heading, so a careful reader would get there. They show that drift happens on real help centres, and that the agent finds it in about two minutes per article.

**"How do you avoid false alarms?"**
A session that errors or returns an inconsistent answer is retried once, and bot walls come back as "blocked". On real sites a person reads every verdict before it goes anywhere; in the sandbox every verdict is scored against the answer key. The 36 of 36 includes that one automatic retry. On National Rail the agent once called the journey planner broken because the results had opened in a new tab. We caught it in review and told the agent to check every tab.

**"What about pages behind a login?"**
H's Agents API has saved browser profiles and credential vaults, so a staging account would work. We haven't built that yet; today we kept to public pages.

**"Isn't this just regression testing?"**
Regression tests cover the flows engineers chose to script. Help articles describe the flows customers actually use, in their own words, and support teams add new ones every week.

**"Where does ElevenLabs come in?"**
Three places. Scribe turns a narrated guide into steps the agent can test on the live product. After a person approves the fix, text to speech re-records the corrected narration in the same ElevenLabs voice, and the new audio is transcribed and tested again, so the loop closes on the audio itself. And a spoken alert fires when a journey is broken. In the sandbox, a narrated video guide and a recorded support-line answer were both caught going stale; we approved the fix for the video guide, re-recorded it, and it re-checked green. We haven't connected a live ElevenLabs voice agent or real call recordings yet, and the video's picture isn't re-rendered, only its narration.

**"How long does it take?"**
About 70 to 100 seconds for three articles in parallel, so it fits after each deploy.

**"What's next?"**
A webhook from the deploy pipeline, a Zendesk app that writes corrections back as drafts, and an incident.io integration that opens the incident directly.
