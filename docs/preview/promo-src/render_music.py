import base64, sys
from playwright.sync_api import sync_playwright
P = "/tmp/claude-1000/s/643342903430/scratchpad/promo"
END = float(sys.argv[1])
js = open(f"{P}/music.js", encoding="utf-8").read()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = b.new_page()
    page.goto("about:blank")
    data, peak = page.evaluate(js, END)
    b.close()
open(f"{P}/bgm.wav", "wb").write(base64.b64decode(data))
print("bgm.wav written, raw peak", round(peak, 3))
