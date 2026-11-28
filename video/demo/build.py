"""Cut the real-sweep recording: narrated moments play at real speed, waiting is fast-forwarded (and labelled),
then lay Alice's voice-over at each phase and a ducked music bed under it.
Usage: python build.py  ->  promise-check-demo.mp4"""
import json, pathlib, subprocess

D = pathlib.Path(__file__).parent
frames = json.loads((D / "frames.json").read_text())
phases = json.loads((D / "phases.json").read_text())
VO = {p.stem: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))
      for p in (D / "vo").glob("*.mp3")}
FAST = {"intro": 4, "starting": 14, "startingFast": 14, "running": 2, "runningFast": 14, "verdicts": 2, "broken": 2, "stale": 2, "recheck": 24, "recheckFast": 24, "kept": 2, "voice": 24, "voiceFast": 24, "voiceVerdict": 3, "real": 2}
SKIP = {"dashboard", "real", "outro", "end"}  # phases cut from the 2-minute version

# Walk the frames on the output timeline. Each narrated phase plays at real speed until its line has finished,
# then its waiting is fast-forwarded. Lines never overlap.
by_t = sorted(phases, key=lambda p: p["t"])
lines, out_t, fast_spans, vo_at = ["file 'titlecard.jpg'\nduration 2.2"], 2.2, [], []  # branded open, as in the launch film
vo_end, vo_free, seen, cur, starts = 0.0, 0.0, set(), None, {}

def say(name):
    global vo_end, vo_free
    start = max(out_t + 0.25, vo_free)
    vo_at.append((name, start)); vo_end = start + VO[name]; vo_free = vo_end + 0.3

for i, f in enumerate(frames[:-1]):
    dt = max(frames[i + 1]["t"] - f["t"], 0.0)
    for p in by_t:
        if p["t"] <= f["t"] and p["name"] not in seen:
            seen.add(p["name"]); cur = p
            if p["name"] == "broken":  # cut away to the same run on H's own platform log first
                say("hlog"); d = vo_end + 0.5 - out_t
                lines.append(f"file 'frames_hlog.jpg'\nduration {d:.3f}"); out_t += d
            if p["vo"] and p["name"] not in SKIP:
                say(p["vo"])
            if p["name"] == "real":
                say("real"); d = vo_end + 0.6 - out_t
                lines.append(f"file 'frames_real.jpg'\nduration {d:.3f}"); out_t += d
            starts[p["name"]] = out_t
    if cur is None or cur["name"] in SKIP:
        continue
    s = 1 if out_t < vo_end + 0.4 else FAST.get(cur["name"], 1)
    if s > 1 and dt > 0 and cur["name"] not in ("intro", "dashboard"):  # the badge only marks agents at work
        fast_spans.append((out_t, out_t + dt / s, s))
    lines.append(f"file 'frames/{f['file']}'\nduration {dt / s:.4f}")
    out_t += dt / s
# Hold the last frame until the closing line ends, then the end card.
hold = max(vo_end + 0.6 - out_t, 0)
lines.append(f"file 'frames/{frames[-1]['file']}'\nduration {hold + 0.04:.3f}"); out_t += hold + 0.04
if (D / "endcard.jpg").exists():
    say("vision"); d = vo_end + 2.0 - out_t
    lines.append(f"file 'endcard.jpg'\nduration {d:.3f}"); out_t += d
    lines.append("file 'endcard.jpg'")
else:
    lines.append(f"file 'frames/{frames[-1]['file']}'")
(D / "list.txt").write_text("\n".join(lines) + "\n")
total = out_t

# Merge fast spans into labelled ranges for an on-screen "×N" badge.
merged = []
for a, b, s in fast_spans:
    if merged and a - merged[-1][1] < 0.05 and merged[-1][2] == s:
        merged[-1][1] = b
    else:
        merged.append([a, b, s])
merged = [m for m in merged if m[1] - m[0] > 0.6]

print("length %.1fs" % total, *(f"{n}@{t:.1f}" for n, t in vo_at))

badge = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b, _ in merged) or "0"
inputs = ["-f", "concat", "-safe", "0", "-i", str(D / "list.txt"), "-i", str(D.parent / "launch" / "music.mp3"),
          "-loop", "1", "-i", str(D / "badge.png")]
for n, _ in vo_at:
    inputs += ["-i", str(D / "vo" / f"{n}.mp3")]
vo_chain = "".join(f"[{i + 3}:a]adelay={int(t * 1000)}|{int(t * 1000)}[n{i}];" for i, (_, t) in enumerate(vo_at))
vo_mix = "".join(f"[n{i}]" for i in range(len(vo_at))) + f"amix=inputs={len(vo_at)}:normalize=0,apad=whole_dur={total:.2f}[vo];"
fc = (
    # Intro: zoom into the hero so the half-hidden heading under the caption is out of frame.
    f"[0:v]split[full][zin];[zin]crop=1360:850:120:0,scale=1600:1000:flags=lanczos[zoom];"
    f"[full][zoom]overlay=0:0:enable='between(t,2.2,{starts['release'] - 0.05:.2f})',"
    f"fps=30,scale=1728:1080:flags=lanczos,pad=1920:1080:96:0:color=0x0B0A10,"
    f"fade=in:st=0:d=0.5,fade=out:st={total - 0.8:.2f}:d=0.8[v0];"
    f"[v0][2:v]overlay=x=(W-w)/2:y=28:shortest=1:enable='{badge}'[vb];"
    + vo_chain + vo_mix +
    "[vo]asplit=2[vo1][vo2];"
    "[1:a]aresample=48000,asplit=3[m1][m2][m3];[m1][m2]acrossfade=d=6:c1=qsin:c2=qsin[m12];[m12][m3]acrossfade=d=6:c1=qsin:c2=qsin[bed];"
    f"[bed]atrim=0:{total:.2f},volume=0.45,afade=in:d=0.8,afade=out:st={total - 2.5:.2f}:d=2.5[mus];"
    "[mus][vo1]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=450[duck];"
    "[duck][vo2]amix=inputs=2:normalize=0,aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=9[a]"
)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[vb]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-t", f"{total:.2f}", "-movflags", "+faststart", str(D / "promise-check-demo.mp4")], check=True)
json.dump({"fast": merged, "vo": vo_at, "total": total}, open(D / "cut.json", "w"), indent=1)
print("wrote promise-check-demo.mp4")
