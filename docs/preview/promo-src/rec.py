"""Record the promo's raw footage: CDP screencast frames + the app's own Web Audio output + scene marks.

usage: rec.py OUT_DIR DB_FILE
"""
import base64, json, os, sqlite3, sys, time
from playwright.sync_api import sync_playwright

OUT, DB_FILE = sys.argv[1], sys.argv[2]
BASE = "http://127.0.0.1:8770"
os.makedirs(f"{OUT}/frames", exist_ok=True)
for f in os.listdir(f"{OUT}/frames"):
    os.remove(f"{OUT}/frames/{f}")

INIT = r"""
(() => {
  const Orig = window.AudioContext;
  window.AudioContext = class extends Orig {
    constructor(...a) {
      super(...a);
      const dest = this.createMediaStreamDestination();
      Object.defineProperty(this, 'destination', { get: () => dest });
      window.__chunks = [];
      const rec = new MediaRecorder(dest.stream, { mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 160000 });
      rec.ondataavailable = (e) => e.data.size && window.__chunks.push(e.data);
      rec.start(250);
      window.__rec = rec;
      window.__recStart = Date.now();
    }
  };
  window.__audioDump = () => new Promise((res) => {
    window.__rec.onstop = async () => {
      const buf = await new Blob(window.__chunks, { type: 'audio/webm' }).arrayBuffer();
      let s = ''; const b = new Uint8Array(buf);
      for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
      res([btoa(s), window.__recStart]);
    };
    window.__rec.stop();
  });
})();
"""

marks, log = [], {}


def mark(name):
    marks.append((name, time.time()))
    print(f"mark {name}", flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium",
                           args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, locale="zh-CN")
    page = ctx.new_page()
    page.add_init_script(INIT)
    W = page.wait_for_timeout
    rq = ctx.request
    rq.post(f"{BASE}/api/login", data={"password": "dev"})

    def on_resp(r):
        if "/checkin" in r.url and r.request.method == "POST":
            try:
                for e in r.json().get("effects", []):
                    if e["type"] in ("damage", "boss_appear", "boss_defeated", "fullclear", "levelup"):
                        log.setdefault("effects", []).append({k: e.get(k) for k in ("type", "amount", "crit", "move")})
            except Exception:
                pass
        if "/open" in r.url and r.request.method == "POST":
            try:
                log["pack"] = [(i["rarity"], i["name"], i["score"]) for i in r.json()["items"]]
            except Exception:
                pass
    page.on("response", on_resp)

    def tap(loc, dy=0):
        bb = loc.bounding_box()
        page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2 + dy)

    def overlay_visible():
        ov = page.locator(".overlay")
        return ov.count() and ov.first.is_visible()

    def dismiss_overlay(hold=1400):
        if overlay_visible():
            W(hold)
            page.mouse.click(195, 120)
            W(450)

    def walk_overlays(tag, hold=2300, first_wait=5000):
        """Hold every popup card that shows up on screen for `hold` ms, marking when each appears."""
        try:
            page.wait_for_selector(".overlay", timeout=first_wait)
        except Exception:
            return
        n = 0
        while overlay_visible() and n < 8:
            W(250)
            txt = page.locator(".overlay").first.inner_text()[:40].replace("\n", " ")
            mark(f"{tag}_ov{n}")
            log.setdefault("overlays", []).append([tag, n, txt])
            W(hold)
            page.mouse.click(195, 120)
            W(500)
            n += 1

    def scroll(dy, steps=12):
        for _ in range(steps):
            page.mouse.wheel(0, dy / steps)
            W(16)

    def quest(name):
        return page.locator(".quest", has_text=name).locator(".check")

    page.goto(BASE + "/")
    page.wait_for_selector(".quest")
    W(800)
    # warm the AudioContext before filming (first gesture unlocks audio)
    page.mouse.click(195, 30)
    W(300)

    cdp = ctx.new_cdp_session(page)
    frames = []

    def on_frame(p):
        frames.append((p["metadata"]["timestamp"], p["data"]))
        try:
            cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
        except Exception:
            pass
    cdp.on("Page.screencastFrame", on_frame)
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 90, "maxWidth": 780, "maxHeight": 1688, "everyNthFrame": 1})
    W(400)

    # ---------------------------------------------------------------- 1. home + check-ins
    page.locator(".tabbar .tab").nth(2).click()
    W(700)
    mark("s1")
    page.locator(".tabbar .tab").nth(0).click()  # home fades in with its stagger
    page.wait_for_selector(".quest")
    W(2200)
    scroll(430)
    W(900)
    mark("ci_read")
    tap(quest("读书 30 页"))  # labyrinth hits 100% -> the floor boss shows up
    walk_overlays("s1", hold=2600)
    mark("s1_end")
    W(400)

    # ---------------------------------------------------------------- 2. a few days later: finish the boss
    con = sqlite3.connect(DB_FILE)
    con.execute("UPDATE player SET boss_hp = 160 WHERE id = 1")
    con.commit()
    con.close()
    page.locator(".tabbar .tab").nth(1).click()
    W(900)
    page.locator(".tabbar .tab").nth(0).click()
    page.wait_for_selector(".quest")
    W(900)
    page.mouse.wheel(0, -2000)
    W(600)
    mark("s2")
    W(1300)
    scroll(430)
    W(700)
    mark("ci_kill")
    tap(quest("晨跑 20 分钟"))  # final blow
    W(900)
    walk_overlays("kill")
    W(600)
    mark("ci_fc")
    tap(quest("冥想 10 分钟"))  # completes today's dailies -> full clear
    W(900)
    walk_overlays("fc")
    mark("s2_end")
    W(300)

    # ---------------------------------------------------------------- 3. open the boss coffer
    page.locator(".tabbar .tab").nth(2).click()
    page.wait_for_selector(".shelf .slot")
    W(500)
    mark("s3")
    W(900)
    tap(page.locator(".shelf .slot", has_text="领主秘匣").first)
    page.wait_for_selector(".open .pack-wrap")
    W(1500)
    pb = page.locator(".open .pack-wrap").bounding_box()
    for fx_, fy_ in [(0.22, 0.25), (0.8, 0.3), (0.75, 0.8), (0.25, 0.75), (0.5, 0.5)]:
        page.mouse.move(pb["x"] + pb["width"] * fx_, pb["y"] + pb["height"] * fy_, steps=12)
        W(200)
    x0, y0 = pb["x"] + 70, pb["y"] + 40
    page.mouse.move(x0, y0, steps=5)
    page.mouse.down()
    W(180)
    for k in range(1, 40):
        page.mouse.move(x0 + k * 4.2, y0 + (k % 5) * 0.6)
        W(20)
    page.mouse.up()
    page.wait_for_selector(".open .slot")
    W(1300)
    n_cards = len(log.get("pack", [])) or 5
    for k in range(n_cards):
        slot = page.locator(".open .slot:not(.card-leave-active)").last
        cls = slot.get_attribute("class") or ""
        big = "r-UR" in cls or "r-SSR" in cls
        mid = "r-SR" in cls
        last = k == n_cards - 1
        sb = slot.bounding_box()
        cx, cy = sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2
        page.mouse.click(cx, cy)
        W(2300 if big else 1200 if mid else 700)
        if big or last:
            for fx_, fy_ in [(0.25, 0.3), (0.75, 0.35), (0.7, 0.7), (0.3, 0.65), (0.5, 0.5)]:
                page.mouse.move(sb["x"] + sb["width"] * fx_, sb["y"] + sb["height"] * fy_, steps=10)
                W(110)
            W(400)
        if k % 2 == 0:  # flick it away
            page.mouse.move(cx, cy)
            page.mouse.down()
            for s in range(1, 9):
                page.mouse.move(cx + s * 22, cy - s * 2)
                W(14)
            page.mouse.up()
        else:
            page.mouse.click(cx, cy)
        W(650)
    page.wait_for_selector(".open .summary")
    W(2600)
    mark("s3_end")
    page.locator(".open .btn.gold").click()
    W(900)
    while overlay_visible():
        dismiss_overlay(200)

    # ---------------------------------------------------------------- 4. wear the best new piece
    page.locator(".tabbar .tab").nth(3).click()
    W(1000)
    mark("s4")
    W(1000)
    best_name = max(log.get("pack", [("N", "", 0)]), key=lambda t: ("N R SR SSR UR".split().index(t[0]), t[2]))[1]
    tile = page.locator("button.tile", has_text=best_name).first if best_name else page.locator("button.tile").first
    if not tile.count():
        tile = page.locator("button.tile").first
    names = page.locator("button.tile").evaluate_all("els => els.slice(0, 12).map(e => e.innerText)")
    log["bag_first_tiles"] = names[:4]
    tile.scroll_into_view_if_needed()
    W(400)
    tap(tile)
    W(1600)
    W(1600)  # the item card with its affixes is the shot; no need to press anything
    mark("s4_end")
    page.mouse.click(195, 40)  # tap the dimmed backdrop to close the sheet
    W(700)

    # ---------------------------------------------------------------- 5. redeem a real-life reward
    page.locator(".tabbar .tab").nth(4).click()
    W(1100)
    page.locator(".entry", has_text="城镇商会").scroll_into_view_if_needed()
    W(300)
    mark("s5")
    W(500)
    tap(page.locator(".entry", has_text="城镇商会"))
    page.wait_for_selector(".reward.card")
    W(1500)
    card = page.locator(".reward.card", has_text="一杯奶茶")
    tap(card.locator("button").last)
    W(1300)
    tap(page.locator(".sheet .confirm button").last)
    W(2600)
    mark("s5_end")
    while overlay_visible():
        dismiss_overlay(200)

    # ---------------------------------------------------------------- 6. calendar + weekly report
    page.locator(".tabbar .tab").nth(1).click()
    W(800)
    mark("s6")
    W(1200)
    tap(page.locator("button[aria-label=上个月]"))
    mark("cal_nov")
    W(2200)
    tap(page.locator("button", has_text="周报").first)
    W(1400)
    scroll(500, 20)
    W(1500)
    mark("s6_end")

    # ---------------------------------------------------------------- 7. chapters, side stories, trophies
    page.locator(".tabbar .tab").nth(4).click()
    W(900)
    mark("s7")
    W(700)
    tap(page.locator(".entry", has_text="攻略编年史"))
    W(1700)
    page.go_back()
    W(900)
    tap(page.locator(".entry", has_text="攻略功勋"))
    W(1500)
    scroll(600, 24)
    W(1100)
    mark("s7_end")

    W(300)
    cdp.send("Page.stopScreencast")
    audio_b64, rec_start_ms = page.evaluate("window.__audioDump()")
    b.close()

open(f"{OUT}/audio.webm", "wb").write(base64.b64decode(audio_b64))
frames.sort()
index = []
for i, (ts, data) in enumerate(frames):
    open(f"{OUT}/frames/{i:05d}.jpg", "wb").write(base64.b64decode(data))
    index.append(ts)
json.dump({"frames": index, "audio_start": rec_start_ms / 1000, "marks": marks, "log": log},
          open(f"{OUT}/rec.json", "w"), ensure_ascii=False, indent=1)
span = index[-1] - index[0]
print(f"frames {len(index)} over {span:.1f}s (~{len(index) / span:.0f} fps)")
print(json.dumps(log, ensure_ascii=False))
