"""Cut the X explainer video: one scene per voice-over line, slow zoom and short fades, then join.

Usage: .venv/bin/python tools/make_video.py   (expects video/frames/*.png and video/vo/NN.mp3 + durations.json)
"""
import json
import pathlib
import subprocess

V = pathlib.Path(__file__).resolve().parent.parent / "video"
SCENES = ["00_title", "phone", "03_running_b", "04_done", "05_decided", "06_real", "end"]
PAD = 0.8   # a beat of silence after each line
FPS = 30

durations = json.loads((V / "vo" / "durations.json").read_text())
assert len(durations) == len(SCENES), "one voice line per scene"
parts = []
for i, (img, vo) in enumerate(zip(SCENES, durations), 1):
    d = round(vo + PAD, 2)
    frames = int(d * FPS)
    out = V / f"scene_{i:02d}.mp4"
    vf = (f"[0:v]scale=3840:2160,zoompan=z='1+0.035*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS},"
          f"fade=t=in:st=0:d=0.3,fade=t=out:st={d - 0.35:.2f}:d=0.35,format=yuv420p[v];"
          f"[1:a]adelay=200|200,apad,atrim=0:{d}[a]")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-i", str(V / "frames" / f"{img}.png"), "-i", str(V / "vo" / f"{i:02d}.mp3"),
                    "-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-t", str(d), "-r", str(FPS),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(out)], check=True)
    parts.append(out)
    print(f"scene {i} {img}: {d}s")

(V / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
final = V / "promise-check-x.mp4"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(V / "list.txt"), "-c", "copy",
                "-movflags", "+faststart", str(final)], check=True, cwd=V)
total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(final)],
                             capture_output=True, text=True, check=True).stdout)
assert abs(total - sum(round(v + PAD, 2) for v in durations)) < 1.0, "joined length should match the scenes"
print(f"{final} {total:.1f}s, {final.stat().st_size // 1024} KB")
