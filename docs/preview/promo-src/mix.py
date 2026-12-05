"""Cut the app's own sound along the edit, duck the score under it, and mux with the picture."""
import json, subprocess, sys
import imageio_ffmpeg

P = "/tmp/claude-1000/s/643342903430/scratchpad/promo"
FF = imageio_ffmpeg.get_ffmpeg_exe()
EDL = json.load(open(f"{P}/edl.json"))
END, OFF = EDL["end"], EDL["audio_offset"]
out = sys.argv[1]

graph = (f"[0:a]aformat=sample_fmts=fltp,volume=2.0,asplit=2[sfx][key];"
         f"[1:a]aresample=48000,aformat=sample_fmts=fltp,volume=0.55[bgm];"
         f"[bgm][key]sidechaincompress=threshold=0.02:ratio=5:attack=8:release=320:makeup=1[duck];"
         f"[duck][sfx]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,"
         f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[mix]")
if out.endswith(".wav"):  # audio-only check
    cmd = [FF, "-y", "-loglevel", "error", "-i", f"{P}/sfx_track.wav", "-i", f"{P}/bgm.wav",
           "-filter_complex", graph, "-map", "[mix]", "-t", str(END), out]
else:
    cmd = [FF, "-y", "-loglevel", "error", "-i", f"{P}/sfx_track.wav", "-i", f"{P}/bgm.wav", "-i", f"{P}/picture.mp4",
           "-filter_complex", graph, "-map", "2:v", "-map", "[mix]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-t", str(END), "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
print("muxed", out)
