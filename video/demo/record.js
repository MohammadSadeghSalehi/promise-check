// Record one real sweep on the live site, driven like a judge would, with a visible cursor and captions.
// Frames come from Chrome's screencast with timestamps; phases.json says where to speed up waiting.
// Usage: node record.js   ->  frames/*.jpg, frames.json, phases.json
const puppeteer = require("../launch/tooling/node_modules/puppeteer-core");
const fs = require("fs"), path = require("path");

const BASE = process.env.BASE || "https://promise-check.onrender.com";
const W = 1600, H = 1000, OUT = path.join(__dirname, "frames");
const sleep = ms => new Promise(r => setTimeout(r, ms));

const OVERLAY = `(() => {
  if (window.__ov) return; window.__ov = 1;
  const add = () => {
    const st = document.createElement("style");
    st.textContent = \`#__cap{position:fixed;left:50%;bottom:44px;transform:translateX(-50%);z-index:99999;max-width:1100px;
      padding:14px 26px;border-radius:16px;background:rgba(11,10,16,.82);backdrop-filter:blur(14px);color:#F3F0FA;
      font:600 26px/1.3 system-ui,-apple-system,sans-serif;letter-spacing:-.01em;text-align:center;border:1px solid rgba(184,166,255,.35);
      box-shadow:0 20px 60px rgba(0,0,0,.6);opacity:0;transition:opacity .35s}
      #__cap.on{opacity:1}#__cap b{color:#B8A6FF}
      #__cur{position:fixed;z-index:100000;width:26px;height:26px;left:-40px;top:-40px;pointer-events:none;
      transition:left .7s cubic-bezier(.3,.7,0,1),top .7s cubic-bezier(.3,.7,0,1);filter:drop-shadow(0 3px 6px rgba(0,0,0,.6))}
      #__cur.down svg{transform:scale(.82)}#__cur svg{transition:transform .12s}
      #__tag{position:fixed;top:18px;right:22px;z-index:99999;padding:6px 12px;border-radius:999px;background:rgba(11,10,16,.7);
      color:#B3ADC4;font:600 14px system-ui;border:1px solid rgba(255,255,255,.12)}\`;
    document.head.appendChild(st);
    const c = document.createElement("div"); c.id = "__cap"; document.body.appendChild(c);
    const k = document.createElement("div"); k.id = "__cur";
    k.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M4 2l15 9-6.5 1.6L9.6 19z" fill="#fff" stroke="#0B0A10" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    document.body.appendChild(k);
    const g = document.createElement("div"); g.id = "__tag"; g.textContent = "Live recording · promise-check.onrender.com"; document.body.appendChild(g);
    const p = sessionStorage.getItem("__curpos"); if (p) { const [x, y] = JSON.parse(p); k.style.transition = "none"; k.style.left = x + "px"; k.style.top = y + "px"; }
  };
  document.readyState === "loading" ? addEventListener("DOMContentLoaded", add) : add();
  window.__setCap = (html) => { const c = document.getElementById("__cap"); if (!c) return; if (!html) { c.classList.remove("on"); return; } c.innerHTML = html; c.classList.add("on"); };
})();`;

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    headless: true, args: ["--hide-scrollbars", "--force-color-profile=srgb", "--autoplay-policy=no-user-gesture-required"],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.evaluateOnNewDocument(OVERLAY);

  // Frames with their capture time.
  const cdp = await page.createCDPSession(), frames = []; let n = 0;
  cdp.on("Page.screencastFrame", async f => {
    const file = `f${String(n++).padStart(6, "0")}.jpg`;
    fs.writeFileSync(path.join(OUT, file), Buffer.from(f.data, "base64"));
    frames.push({ file, t: f.metadata.timestamp });
    cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });

  const phases = []; const t0 = Date.now() / 1000;
  const phase = (name, speed, vo) => { phases.push({ name, speed, vo: vo || null, t: Date.now() / 1000 }); console.log(((Date.now() / 1000) - t0).toFixed(1), name); };
  const cap = async html => { await page.evaluate(h => window.__setCap && window.__setCap(h), html).catch(() => {}); };
  const moveTo = async (el) => {
    const b = await el.boundingBox(); if (!b) return null;
    const x = b.x + b.width / 2, y = b.y + b.height / 2;
    await page.evaluate((x, y) => { const k = document.getElementById("__cur"); k.style.transition = ""; k.style.left = x + "px"; k.style.top = y + "px"; sessionStorage.setItem("__curpos", JSON.stringify([x, y])); }, x, y);
    await sleep(800); return [x, y];
  };
  const click = async (el) => {
    await moveTo(el);
    await page.evaluate(() => document.getElementById("__cur").classList.add("down")); await sleep(130);
    await page.evaluate(() => document.getElementById("__cur").classList.remove("down"));
    await el.click(); await sleep(300);
  };
  const byText = async (sel, text) => {
    const els = await page.$$(sel);
    for (const e of els) if ((await e.evaluate(n => n.textContent.trim())).startsWith(text) && await e.boundingBox()) return e;
    throw new Error("not found: " + text);
  };
  const scrollTo = async (sel, block = "start") => { await page.evaluate((s, b) => { const e = typeof s === "string" ? document.querySelector(s) : null; e && e.scrollIntoView({ behavior: "smooth", block: b }); }, sel, block); await sleep(900); };
  const scrollCard = async (title, block = "start") => {
    await page.evaluate((t, b) => { const c = [...document.querySelectorAll(".card")].find(c => c.textContent.includes(t)); c && c.scrollIntoView({ behavior: "smooth", block: b }); }, title, block); await sleep(1000);
  };
  const state = async () => (await (await fetch(BASE + "/api/state")).json());
  const waitDone = async (slugs, max = 240) => {
    for (let i = 0; i < max; i++) {
      const s = await state(); const a = s.sweep.articles;
      if (slugs.every(k => a[k] && a[k].status !== "queued" && a[k].status !== "running")) return a;
      await sleep(1000);
    }
    throw new Error("sweep did not finish");
  };

  await fetch(BASE + "/api/reset", { method: "POST" });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 88, maxWidth: W, maxHeight: H, everyNthFrame: 1 });

  // 1. Landing.
  await page.goto(BASE + "/", { waitUntil: "networkidle2" });
  phase("intro", 1, "intro");
  await cap("Every help article is a promise. <b>Promise Check</b> tests them on the live product.");
  await sleep(6500);
  await click(await byText("a", "Try it live"));
  await page.waitForSelector("#story", { timeout: 15000 }).catch(() => {});
  phase("dashboard", 1);
  await cap("This is a real run, recorded on the public site. Nothing here is mocked.");
  await sleep(4000);

  // 2. A judge ships a secret release.
  await page.goto(BASE + "/release", { waitUntil: "networkidle2" });
  phase("release", 1, "release");
  await cap("A judge secretly ships a release: <b>rename Cancel</b> and <b>break Pause</b>.");
  await sleep(1200);
  for (const name of ["rename_cancel", "break_pause"]) await click(await page.$(`input[name=${name}]`));
  await sleep(500);
  await click(await page.$("form button"));
  await sleep(2500);
  await click(await byText("a", "Watch it live"));
  await page.waitForSelector(".card", { timeout: 20000 }).catch(() => {});

  // 3. Agents start (H spins up three cloud browsers).
  phase("starting", 1, "agents");
  await cap("Three <b>H Company agents</b> each open a cloud browser and read one help article.");
  for (let i = 0; i < 60; i++) { const a = (await state()).sweep.articles; if (Object.values(a).some(c => c.shot)) break; await sleep(1000); }
  phase("startingFast", 6);
  await sleep(1);
  phase("running", 1, "cursor");
  await scrollCard("Cancel your subscription", "start");
  await cap("The cursor is where the agent just clicked, labelled with what it chose. <b>No scripts, no selectors.</b>");
  await sleep(7000);
  phase("runningFast", 3);
  await cap("Literal pass first: follow the words exactly. Then explore to find the goal.");
  await waitDone(["how-to-cancel", "how-to-pause", "change-address"]);

  // 4. Verdicts.
  await page.evaluate(() => scrollTo({ top: 0, behavior: "smooth" })); await sleep(1500);
  phase("verdicts", 1, "verdicts");
  await cap("Verdicts land, then the hidden answer key is revealed. <b>All three correct.</b>");
  await sleep(6500);

  // 5. Broken: a person declares.
  await scrollCard("Pause your subscription", "start");
  phase("broken", 1, "broken");
  await cap("<b>Broken:</b> the steps are right but Pause fails with an error. The agent proposes an incident.");
  await sleep(5000);
  await click(await byText("button", "Declare incident"));
  await cap("A person declares it. Nothing is declared until someone clicks.");
  await sleep(3500);

  // 6. Stale: approve the drafted fix, then re-check.
  await scrollCard("Cancel your subscription", "start");
  phase("stale", 1, "stale");
  await cap("<b>Stale:</b> 'Cancel subscription' is gone. The agent found the new route and drafted the fix.");
  await sleep(4000);
  await page.evaluate(() => { const c = [...document.querySelectorAll(".card")].find(c => c.textContent.includes("Cancel your subscription")); c.querySelector(".cols")?.scrollIntoView({ behavior: "smooth", block: "center" }); }); await sleep(3500);
  await scrollCard("Cancel your subscription", "start");
  await click(await byText("button", "Approve fix"));
  await cap("Approve, and the help centre is updated.");
  await sleep(2500);
  await click(await byText("button", "Re-check article"));
  phase("recheck", 1, "recheck");
  await cap("Then the agent re-checks the corrected article on the live product.");
  await sleep(5000);
  phase("recheckFast", 5);
  await waitDone(["how-to-cancel"]);
  await sleep(500);
  phase("kept", 1);
  await scrollCard("Cancel your subscription", "start");
  await cap("<b>Kept.</b> The article is true again.");
  await sleep(4500);

  // 7. Voice and video guides.
  await page.evaluate(() => scrollTo({ top: 0, behavior: "smooth" })); await sleep(1200);
  phase("voice", 1, "voice");
  await click(await byText("button", "Voice & video"));
  await cap("Video guides and support-line answers make the same promises out loud. <b>ElevenLabs</b> transcribes them.");
  await sleep(6000);
  phase("voiceFast", 6);
  await waitDone(["cancel-voice-guide", "support-line-address"]);
  await sleep(500);
  await scrollCard("Video guide", "start");
  phase("voiceVerdict", 1, "voiceVerdict");
  await cap("The video guide is out of date. Approve, and <b>ElevenLabs re-records the narration</b>.");
  await sleep(3000);
  await click(await byText("button", "Approve and re-record"));
  await sleep(6000);

  // 8. Real sites and the record.
  await scrollTo("#realsec");
  phase("real", 1, "real");
  await cap("Read-only on real help centres, it found drifted buttons at <b>Next, National Express and SNCF Connect</b>.");
  await sleep(7500);
  await page.goto(BASE + "/#real", { waitUntil: "networkidle2" });
  await page.evaluate(() => document.querySelector(".stat")?.scrollIntoView({ block: "center" })); await sleep(800);
  phase("outro", 1, "outro");
  await cap("<b>36 of 36</b> sandbox verdicts correct. Try it yourself at <b>promise-check.onrender.com</b>");
  await sleep(7000);
  phase("end", 1);

  await cdp.send("Page.stopScreencast");
  await sleep(500);
  fs.writeFileSync(path.join(__dirname, "frames.json"), JSON.stringify(frames));
  fs.writeFileSync(path.join(__dirname, "phases.json"), JSON.stringify(phases, null, 1));
  await fetch(BASE + "/api/reset", { method: "POST" });
  await browser.close();
  console.log("frames", frames.length);
})().catch(e => { console.error(e); process.exit(1); });
