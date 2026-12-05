"""Render the promo picture frame by frame (deterministic) and pipe it into ffmpeg.

usage: compose.py video OUT.mp4        full render (silent picture track)
       compose.py stills OUT_DIR t1 t2  preview stills at given seconds
"""
import bisect, json, subprocess, sys
from playwright.sync_api import sync_playwright
import imageio_ffmpeg

P = "/tmp/claude-1000/s/643342903430/scratchpad/promo"
EDL = json.load(open(f"{P}/edl.json"))
REC = json.load(open(f"{P}/raw/rec.json"))
FR, F0 = REC["frames"], REC["frames"][0]
CLIPS = EDL["clips"]
XF = 0.12  # crossfade between cuts
OUTRO = 52.0


def frame_path(src):
    i = max(0, min(len(FR) - 1, bisect.bisect_right(FR, F0 + src) - 1))
    return f"file://{P}/raw/frames/{i:05d}.jpg"


def layers(t):
    first, last = CLIPS[0], CLIPS[-1]
    if t < first["t0"]:
        return frame_path(first["src"] + 0.6), None, 0  # home fully drawn while the phone slides in
    if t >= last["t1"]:
        return frame_path(last["src"] + last["t1"] - last["t0"]), None, 0
    k = next(i for i, c in enumerate(CLIPS) if c["t0"] <= t < c["t1"])
    c = CLIPS[k]
    cur = frame_path(c["src"] + t - c["t0"])
    if k and t - c["t0"] < XF:
        p = CLIPS[k - 1]
        prev = frame_path(p["src"] + t - p["t0"])
        return prev, cur, (t - c["t0"]) / XF
    return cur, None, 0


def main():
    mode = sys.argv[1]
    cfg = {**EDL, "outroStart": OUTRO}
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/chromium",
                               args=["--no-sandbox", "--allow-file-access-from-files", "--force-color-profile=srgb"])
        page = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(f"file://{P}/compose.html")
        page.evaluate("cfg => { window.CFG = cfg }", cfg)
        page.wait_for_timeout(500)

        def render(t):
            a, bb, mix = layers(t)
            page.evaluate("([t, a, b, m]) => window.renderAt(t, a, b, m)", [t, a, bb, mix])

        if mode == "stills":
            out = sys.argv[2]
            for s in sys.argv[3:]:
                t = float(s)
                render(t)
                page.screenshot(path=f"{out}/still-{t:05.2f}.png")
            b.close()
            return

        out = sys.argv[2]
        fps, end = EDL["fps"], EDL["end"]
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        enc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg",
                                "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                                "-r", str(fps), out], stdin=subprocess.PIPE)
        n = int(round(end * fps))
        for i in range(n):
            render(i / fps)
            enc.stdin.write(page.screenshot(type="jpeg", quality=94))
            if i % 150 == 0:
                print(f"frame {i}/{n}", flush=True)
        enc.stdin.close()
        enc.wait()
        b.close()
        print("picture done", out)


main()
