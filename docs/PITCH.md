# Promise Check: live pitch (3:00) and Q&A

## Before you go on (17:00)

- Laptop: `localhost:8000/live` open full screen, Brewbox reset, **Turn on alert sound** pressed (amber goes off).
- Render: open `https://promise-check.onrender.com/live?key=…` once and press **Pause guest runs** right before you walk on, so judges on the live link can't take your agents. Check it still says paused (a sleeping Render server restarts with the pause off). Press it again straight after the pitch: while it's on, judges trying the link are blocked.
- Phone ready with the QR page as a backup, and the 58-second film one click away if the demo stalls.
- Read the live score off the Reliability panel (currently 36 of 36 across 12 releases) and use that number.

## 0:00 Start the release first (15 s)

Before I say anything else, could one of you scan this code and secretly break our product? Rename a button, move a form or ship a bug, and don't tell me which.

*(Judge ships. Three cards go live. Talk over them.)*

## 0:15 The problem (25 s)

Every help article is a promise: "Go to Account, click Cancel subscription." Then a release moves the button and nobody updates the article. Customers follow instructions that no longer work, get stuck, and open a ticket.

Your help centre already describes every journey your customers take, step by step. Nobody tests it. We do.

## 0:40 Show the computer use (25 s)

Those are three H agents, each following one help article word for word on the live product. *(Point at a cursor.)* That cursor sits where the agent last clicked, straight from H's action stream. No script, no selector: the article was written for a person looking at a screen, so the agent reads the screen.

It follows the words literally first, then explores. Comparing the two tells us whether the docs are wrong or the product is broken.

## 1:05 Real sites, while the agents finish (30 s)

*(Scroll to Found on real help centres.)* We also ran it read-only on real help centres. At Next, whose help centre runs on Zendesk, at National Express and at SNCF Connect, the article tells you to press a button that now says something else. Here's the published step and the agent's drafted fix, marked draft and never sent. One National Rail article and one Deutsche Bahn article checked out as correct.

*(Scroll back up.)*

## 1:35 Verdicts and the human in the loop (45 s)

*(The answer key reveals.)* There's your secret release, and here's what the agents found.

- **Amber:** "Step 2 says click Cancel subscription, and it isn't there." The agent found the new route under Manage plan and drafted the corrected article. *(Press Approve.)* Published.
- **Red:** "Customers can't pause their subscription." The words are fine; the feature fails. *(Press Declare incident; the voice alert plays.)* Nothing is published and nothing is declared until a person clicks.

Spoken guides work the same way: ElevenLabs transcribes them, and re-records the narration once you approve the fix.

**If a card is still running:** "Two are in; the third is retrying." Talk through the two that are in, then come back to it.

## 2:15 Close and vision (35 s)

Across 12 secret releases it got 36 of 36 verdicts right, scored automatically against a hidden answer key. *(Use the live number.)*

Here is where it goes: continuous testing for customer instructions. Every company with a help centre and a release cycle pays for stale docs in support tickets. Today the check is a person clicking through articles by hand. Help articles are prose with no selectors, so only an agent that uses the product can test them. Next, it runs on every deploy.

Your help centre is already your test suite. Promise Check runs it. The link is live: ship a release yourself tonight.

*(Spare 10 s for a slow run or a fumbled QR scan.)*

---

## Q&A

**"Why does this need computer use? Why not diff the article against the page?"**
All three real findings are renamed labels, but each one sat behind actions, such as choosing a product and size or filling in a journey search, and only acting shows that Pause returns an error. Help articles are prose for humans; no selector maps to "click Cancel subscription".

**"You planted the bugs."**
In the sandbox, yes, and the judge picked which. That's why we also ran it on real help centres, where nobody planted the Next, National Express or SNCF findings.

**"How big are the real findings?"**
Small. Each is a button that changed its name. They show that drift happens on real help centres and that the agent finds it in about two minutes per article.

**"How do you avoid false alarms?"**
In the sandbox it is 36 of 36 with one retry allowed per article. On real sites about four in ten raw verdicts were wrong or untrustworthy, mostly because the cloud browser's location changed what the sites showed, so every verdict is a proposal a person approves. Bot walls come back as "blocked", never "broken".

**"How fast is it?"**
Usually about 70 seconds for three articles in parallel (53 to 142 s across our runs), because each article runs in its own H session.

**"What about pages behind a login?"**
H's Agents API supports saved browser profiles and credential vaults, so a staging account would work. We haven't built that yet; today we kept to public pages.

**"Is it safe to point at a real site?"**
On real sites the agent is told never to sign in, buy, submit personal data or click a final confirm, and to reject non-essential cookies. When a site shows a captcha, it stops and reports "blocked".

**"Isn't this just regression testing?"**
Regression tests cover the flows engineers chose to script. Help articles describe the flows customers actually use, in their own words, and support teams add new ones every week. Promise Check turns that material into coverage without anyone writing a test.

**"Isn't this just a feature for Zendesk?"**
Zendesk stores the article but can't see your product. The truth sits between the help centre, the release pipeline and the incident tool, and the buyer is whoever owns the release, so this sits beside CI, not inside one vendor's help desk.

**"Where do the sponsors fit?"**
H Company's agents do the checking. ElevenLabs transcribes spoken guides, re-records fixes and voices the alert. Next's help centre, where we found drift, runs on Zendesk; a Zendesk app that writes corrections back as drafts and an incident.io integration that opens the incident are the next steps. Today we propose; a person declares.

**"What's next?"**
CI for customer-facing promises. A deploy webhook runs the sweep on staging and a broken promise fails the build. It covers every format (articles, video, audio, chatbot answers) in every language, writes fixes back as Zendesk drafts and opens incidents in incident.io. Login-protected journeys come through H's saved browser profiles. Every company with a help centre and a release cycle is a customer, and support tickets caused by stale docs are the cost it removes.
