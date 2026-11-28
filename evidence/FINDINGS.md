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

- **Verdict reported: broken. Assessed: false positive. Do not present it.**
- **What happened:** the agent pressed Enter in the destination box instead of choosing from the station suggestions, and the site navigated to a Booking.com hotel search.
- **Cause:** the agent fumbled the autocomplete, not a site fault.
- **Fix:** the prompt now tells the agent to pick from suggestion lists rather than pressing Enter.
