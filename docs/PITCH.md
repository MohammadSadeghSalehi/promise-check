# Promise Check: live pitch (3:00) and Q&A

## Before you go on (17:00)

- Laptop: `localhost:8000/live` open full screen, Brewbox reset, **Turn on alert sound** pressed (amber goes off).
- Render: open `https://promise-check.onrender.com/live?key=…` once and press **Pause guest runs**, so judges on the live link can't take your agents. Press it again after the pitch.
- Phone ready with the QR page as a backup, and the 58-second film one click away if the demo stalls.
- Read the live score off the Reliability panel (currently 36 of 36 across 12 releases) and use that number.

## 0:00 Start the release first (15 s)

Before I say anything else, could one of you scan this code and secretly break our product? Rename a button, move a form or ship a bug, and don't tell me which.

*(Judge ships. Three cards go live. Talk over them.)*

## 0:15 The problem (25 s)

Every help article is a promise: "Go to Account, click Cancel subscription." Then a release moves the button and nobody updates the article. Customers follow instructions that no longer work, get stuck, and open a ticket.

Your help centre already describes every journey your customers take, step by step. Nobody tests it after a release. We do.

## 0:40 Show the computer use (25 s)

Those are three H agents, each reading one help article and following it word for word on the live product. *(Point at a cursor.)* That cursor is not an animation. It sits where the agent last clicked, labelled with the element it chose, straight from H's action stream. There's no script and no selector: a help article is written for a person looking at a screen, so that's how the agent reads it.

It follows the words literally first, so it can't quietly work around a stale article. Only then does it explore, and comparing the two tells us whether the docs are wrong or the product is broken.

## 1:05 Verdicts and the human in the loop (40 s)

*(The answer key reveals.)* There's your secret release, and here's what the agents found.

- **Amber:** "Step 2 says click Cancel subscription, and it isn't there." The agent found the new route under Manage plan and drafted the corrected article. *(Press Approve.)* Published.
- **Red:** "Customers can't pause their subscription." The words are fine; the feature fails. *(Press Declare incident; the voice alert plays.)* Nothing is published and nothing is declared until a person clicks.

## 1:45 Spoken guides (15 s)

Video guides and support-line answers make the same promises out loud. ElevenLabs transcribes them, the same agent checks them, and once you approve the fix ElevenLabs re-records the narration and we test it again.

## 2:00 Real sites (30 s)

*(Scroll to Found on real help centres.)* We also ran it read-only on real help centres. National Rail and Deutsche Bahn were spot on. At Next, whose help centre runs on Zendesk, at National Express and at SNCF Connect, the article tells you to press a button that now says something else. Here's the published step and the agent's drafted fix, marked draft and never sent.

## 2:30 Close (25 s)

Across 12 secret releases it got 36 of 36 verdicts right, scored automatically against a hidden answer key. *(Use the live number.)*

Your help centre is already your test suite. Promise Check runs it. The link is live: ship a release yourself tonight.

---

## Q&A

**"Why does this need computer use? Why not diff the article against the page?"**
A diff can spot a renamed label on a page you already know. Only an agent acting through the journey can tell whether step three is reachable, where the button moved to, and whether Pause actually paused. Help articles are prose for humans; no selector maps to "click Cancel subscription".

**"You planted the bugs."**
In the sandbox, yes, and the judge picked which. That's why we also ran it on real help centres, where nobody planted the Next, National Express or SNCF findings.

**"How big are the real findings?"**
Small. Each is a button that changed its name. They show that drift happens on real help centres and that the agent finds it in about two minutes per article.

**"How do you avoid false alarms?"**
The literal pass and the explore pass have to disagree before anything is flagged, a failed session is retried once, and bot walls come back as "blocked", never "broken". On real sites a person reviewed every verdict. On National Rail the agent once called the journey planner broken because the results opened in a new tab; we caught it in review and taught it to check every tab. The 36 of 36 includes that one automatic retry.

**"How fast is it?"**
About 60 to 90 seconds for three articles in parallel, because each article runs in its own H session.

**"What about pages behind a login?"**
H's Agents API supports saved browser profiles and credential vaults, so a staging account would work. We haven't built that yet; today we kept to public pages.

**"Is it safe to point at a real site?"**
On real sites the agent is told never to sign in, buy, submit personal data or click a final confirm, and to reject non-essential cookies. When a site shows a captcha, it stops and reports "blocked".

**"Isn't this just regression testing?"**
Regression tests cover the flows engineers chose to script. Help articles describe the flows customers actually use, in their own words, and support teams add new ones every week. Promise Check turns that material into coverage without anyone writing a test.

**"Where do the sponsors fit?"**
H Company's agents do the checking. ElevenLabs transcribes spoken guides, re-records fixes and voices the alert. Next's help centre, where we found drift, runs on Zendesk; a Zendesk app that writes corrections back as drafts and an incident.io integration that opens the incident are the next steps. Today we propose; a person declares.

**"What's next?"**
A deploy webhook so it runs automatically after every release, Zendesk and incident.io integrations, and login-protected journeys through saved profiles.
