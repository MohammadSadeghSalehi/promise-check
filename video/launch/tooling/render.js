// Render film.html frame by frame (render(t) is a pure function of time) and pipe JPEG frames into ffmpeg.
// Usage: node render.js [startSec] [endSec]   ->  ../film_video.mp4 (no audio)
const puppeteer = require("puppeteer-core");
const { spawn } = require("child_process");
const path = require("path");

const FPS = 30, W = 1920, H = 1080;
const start = parseFloat(process.argv[2] || "0"), end = parseFloat(process.argv[3] || "58");
const out = path.resolve(__dirname, process.argv[4] || "../film_video.mp4");

(async () => {
  const browser = await puppeteer.launch({
    executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    headless: true, args: ["--allow-file-access-from-files", "--hide-scrollbars", "--force-color-profile=srgb"],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.goto("file://" + path.resolve(__dirname, "../film.html"), { waitUntil: "load" });
  await page.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); });

  const ff = spawn("ffmpeg", ["-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
  const frames = Math.round((end - start) * FPS);
  for (let i = 0; i < frames; i++) {
    const t = start + i / FPS;
    await page.evaluate(t => window.render(t), t);
    const buf = await page.screenshot({ type: "jpeg", quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (i % 150 === 0) process.stdout.write(`t=${t.toFixed(1)}s `);
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on("close", c => c === 0 ? res() : rej(new Error("ffmpeg exit " + c))));
  await browser.close();
  console.log(`\n${out} (${frames} frames)`);
})().catch(e => { console.error(e); process.exit(1); });
