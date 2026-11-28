"""Cut the short X version from the rendered film: hook, logo, verdicts, real sites, end card.

Each segment is a whole scene window from film.html, so its own fades make clean cuts. Voice lines keep their
offset inside their scene; the music runs continuously under the new cut and is ducked as in the full mix.
Usage: python cut_x.py  ->  ../promise-check-x-cut.mp4
"""
import json
import pathlib
import subprocess

D = pathlib.Path(__file__).resolve().parent.parent
FULL_CUES = [1.0, 4.1, 9.5, 12.2, 19.7, 28.7, 31.9, 38.4, 46.3, 50.9]
# (start, end) in the full film, and which voice lines (1-based) fall inside
SEGMENTS = [(0.0, 9.5, [1, 2]), (9.5, 12.2, [3]), (19.5, 28.7, [5]), (38.4, 46.3, [8]), (50.9, 57.0, [10])]

durs = json.loads((D / "vo" / "durations.json").read_text())
parts, vo_inputs, vo_delays, t = [], [], [], 0.0
for i, (a, b, lines) in enumerate(SEGMENTS):
    parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[s{i}];")
    for n in lines:
        assert a <= FULL_CUES[n - 1] and FULL_CUES[n - 1] + durs[n - 1] <= b + 0.05, f"line {n} not inside segment {i}"
        vo_inputs.append(n); vo_delays.append(t + FULL_CUES[n - 1] - a)
    t += b - a
total = round(t, 2)

inputs = ["-i", str(D / "film_video.mp4"), "-i", str(D / "music.mp3")]
for n in vo_inputs:
    inputs += ["-i", str(D / "vo" / f"{n:02d}.mp3")]
fc = "".join(parts) + "".join(f"[s{i}]" for i in range(len(SEGMENTS))) + f"concat=n={len(SEGMENTS)}:v=1:a=0[v];"
fc += "".join(f"[{k + 2}:a]adelay={int(d * 1000)}|{int(d * 1000)}[v{k}];" for k, d in enumerate(vo_delays))
fc += "".join(f"[v{k}]" for k in range(len(vo_delays))) + f"amix=inputs={len(vo_delays)}:normalize=0,aresample=48000,apad=whole_dur={total}[voice];"
fc += ("[voice]asplit=2[vkey][vmix];"
       f"[1:a]aresample=48000,volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st={total - 1.6}:d=1.6[music];"
       "[music][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=450[ducked];"
       "[ducked][vmix]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]")
out = D / "promise-check-x-cut.mp4"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(total),
                "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                "-movflags", "+faststart", str(out)], check=True)
print(f"{out} {total}s {out.stat().st_size // 1024} KB")
