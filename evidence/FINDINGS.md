# Real-site checks (read-only), 28 November 2026

Promise Check followed real, currently published help articles on the companies' public websites. It never signed in, bought, reserved or submitted anything, and it rejected non-essential cookies.

## Next: "What are my delivery options?" (Next's help centre runs on Zendesk)

- **Verdict: stale wording.**
- **Article:** https://zendesk.next.co.uk/hc/en-gb/articles/4407489456657-What-are-my-delivery-options. Its stock-check steps say: "Click 'Stock Check & Reserve'", then "Enter your postcode and click 'Find Stock'".
- **Live site:** on a product page (Chocolate Brown Shower Resistant Hooded Long Padded Puffer Coat, size 10), the button reads **STORE STOCK CHECKER**. See `next_08.png`.
- **Agent's suggested correction (draft only, not sent to Next):** "Click 'STORE STOCK CHECKER'", then "Enter your postcode and click 'FIND STOCK'".
- **Scale:** small. The article's own section heading is "Store Stock Checker", so a careful reader would still find the button. It is a real mismatch between the published instruction and the product, found in about 2 minutes.
- **Verified by:** the agent's screenshot (`next_08.png`) and a separate fetch of the live article confirming the "Stock Check & Reserve" wording.
- **Agent replay:** https://platform.hcompany.ai/agents/sessions/94d4779a-9d2e-4082-802e-1a6534e94b60

## National Rail: "How to use live departures and arrivals"

- **Verdict: promise kept.** All five steps matched.

## National Rail: "How to use the journey planner"

- **Agent verdict: broken. Human review: not broken. There is a real, smaller finding.**
- **Run 1:** the agent pressed Enter in the destination box and landed on Booking.com. Fix: the prompt now says to pick from suggestion lists.
- **Run 2 (after the fix):** the agent picked both stations from the suggestions and clicked "Get times and prices". The tab it was on went to a Booking.com hotel search, and a second tab opened. The agent didn't check the second tab and wrongly reported the journey as broken. Fix: the prompt now says to check every tab.
- **What is real** (screenshot `nr_07.png`): the Plan a Journey form has a **"Find hotels: Booking.com" box that is ticked by default**. With it ticked, clicking "Get times and prices" turns the page you're on into a Booking.com hotel search, and the train results open elsewhere. The help article's six steps never mention this box.
- **Fair wording:** "The published steps don't mention a pre-ticked Booking.com option that changes what you see when you search." Do **not** say the journey planner is broken.
- **Agent replays:** run 1 https://platform.hcompany.ai/agents/sessions/72f17d6f-938d-46b5-ae40-c6ae45ed6778 · run 2 https://platform.hcompany.ai/agents/sessions/7375deb6-1cd9-4bdc-8075-60f0967e9776

## Lesson for the pitch

On real sites, the agent's raw verdict needs a human read before it's quoted. That's why Promise Check proposes, and a person approves or declares.

## National Express: "How do I use the journey planner?" (current article)

- **Verdict: stale wording, confirmed.**
- **Article:** https://faq.nationalexpress.com/s/article/How-do-I-use-the-journey-planner-1581438958098. Its last step says: "Click 'Find My Journey' to continue". This page only renders with JavaScript; the wording was read by H's research agent (`h/deep-search-pro`) in a real browser. A plain fetch couldn't load it.
- **Live site:** the homepage journey planner's button reads **"Search"**. See `natex_10.png`. The search itself worked and reached the results page.
- **Agent's suggested correction (draft only):** "Click 'Search' to continue".
- **Time:** 100 seconds for the whole article.
- **Agent replay:** https://platform.hcompany.ai/agents/sessions/dc7c49f1-f327-4d82-8b89-28fc39444868

## Sainsbury's: "Store locations, facilities and services" (the version archived on 24 March 2023)

- **Verdict: the 2023 instructions no longer match today's site.** This is a history finding, not a claim about Sainsbury's current help centre.
- **Archived article:** https://web.archive.org/web/20230324140658/https://help.sainsburys.co.uk/help/terms-and-conditions/store-locator-general. It says to click the store name, then "Click on 'More information' to view further store information."
- **Live site today:** the store page shows the address, opening hours and phone number directly, with "Get directions and map". There is no "More information" button. See `sains_05.png`.
- **Fair wording:** "Instructions customers read in 2023 would not work today; the page has since been redesigned." Today the page arguably needs fewer steps.
- **Agent replay:** https://platform.hcompany.ai/agents/sessions/f3e388fa-bfb6-4790-882e-13d81a27fb32

## Holland & Barrett: "How do I check stock in store?"

- **Verdict: stale wording, minor.** The article says "Click on 'Store availability'"; the button reads "Check store availability". It still contains the article's words, so customers would find it. List it, don't headline it.
- **Agent replay:** https://platform.hcompany.ai/agents/sessions/edc89cad-2636-4fe7-90f7-1865c4d2186d

## Blocked by the site (no verdict)

- **UNIQLO UK:** "Access Denied" page served to the cloud browser.
- **Skyscanner:** "Are you a person or a robot?" press-and-hold check. The agent stopped and did not try to get past it.
- These are bot protection, not product faults. Promise Check now reports them as **blocked**, separately from broken.

## SNCF Connect: "Buy and book a train ticket online" (English site)

- **Verdict: stale wording, confirmed. Small.**
- **Article:** https://www.sncf-connect.com/en-en/help/buy-book-train-ticket-online. Step 3: "...and click on 'View prices'." Confirmed by a separate fetch of the live page.
- **Live site:** the button reads **"See prices"**. See `sncf_14.png`. The search itself worked.
- **Agent replay session:** c27a7848-46f7-4838-afa5-bf6e03225c0c

## Deutsche Bahn: "Wie kann ich bei der Buchung das Verkehrsmittel auswählen?" (German)

- **Verdict: promise kept.** The "Verkehrsmittel" filter and its options match the article.

## Excluded: verdicts we do not trust (28 Nov, batch 3 and 4)

- **Trainline (help centre on Zendesk):** the agent reported "broken" because the button said "Find cheap tickets", not "Get times & tickets". But the cloud browser was served Trainline's international site first and reached the UK site through menus, so the label may differ by region. Not presented.
- **Tesco store locator:** the search led to a blank page twice. That could be bot handling rather than a real fault. Inconclusive, not presented.
- **Amazon country switch:** the browser appeared to be located in France ("Deliver to France"), and Amazon's header menus change by country. Location-dependent, not presented.
- **Barclays branch finder:** the article says opening hours are "on the left"; they were on the right at our window size. Trivial and layout-dependent, not presented.
- **Lesson:** the cloud browser's location changes what sites show. A UK proxy (H's managed proxies support a country setting) would make UK checks fair. We haven't done that yet.

## Airlines, GWR, Eurostar

Grok searched twice and found no public help article from GWR, Eurostar, easyJet, Ryanair or Wizz Air that gives button-by-button steps for something doable without signing in. Their help content is mostly about booking flows that need an account or payment. None were checked.
