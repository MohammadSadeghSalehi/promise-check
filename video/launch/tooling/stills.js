// Render a few stills of film.html at given times into a contact sheet folder.
const puppeteer = require("puppeteer-core"), path = require("path");
const times = process.argv.slice(2).map(Number);
(async () => {
  const b = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true, args: ["--allow-file-access-from-files"] });
  const p = await b.newPage(); await p.setViewport({ width: 1920, height: 1080 });
  await p.goto("file://" + path.resolve(__dirname, "../film.html"), { waitUntil: "load" });
  await p.evaluate(async () => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  for (const t of times) { await p.evaluate(t => window.render(t), t); await p.screenshot({ path: path.resolve(__dirname, `../still_${t}.jpg`), type: "jpeg", quality: 80 }); }
  await b.close();
})();
