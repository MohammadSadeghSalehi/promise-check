"""Mix the launch film: voice lines on their scene cues, music ducked under the voice, mastered to -14 LUFS.

Usage: python mix.py   (reads ../film_video.mp4, ../music.mp3, ../vo/NN.mp3) -> ../promise-check-launch.mp4
"""
import json
import pathlib
import subprocess

D = pathlib.Path(__file__).resolve().parent.parent
CUES = [1.0, 4.1, 9.5, 12.2, 19.7, 28.7, 31.9, 38.4, 46.3, 50.9]   # seconds; must match the scene windows in film.html
durs = json.loads((D / "vo" / "durations.json").read_text())
assert len(CUES) == len(durs)
for i in range(len(CUES) - 1):   # each line must end before the next cue, or lines would overlap
    assert CUES[i] + durs[i] < CUES[i + 1], f"line {i + 1} overruns its scene"

inputs = ["-i", str(D / "film_video.mp4"), "-i", str(D / "music.mp3")]
for i in range(len(CUES)):
    inputs += ["-i", str(D / "vo" / f"{i + 1:02d}.mp3")]
vo = "".join(f"[{i + 2}:a]adelay={int(c * 1000)}|{int(c * 1000)},volume=1.0[v{i}];" for i, c in enumerate(CUES))
vo += "".join(f"[v{i}]" for i in range(len(CUES))) + f"amix=inputs={len(CUES)}:normalize=0,aresample=48000,apad=whole_dur=58[voice];"
fc = (vo +
      "[voice]asplit=2[vkey][vmix];"
      "[1:a]aresample=48000,volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st=56.2:d=1.8[music];"
      "[music][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=450[ducked];"
      "[ducked][vmix]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]")
out = D / "promise-check-launch.mp4"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True, check=True).stdout)
print(f"{out} {dur:.1f}s {out.stat().st_size // 1024} KB")
