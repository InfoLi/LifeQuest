"""Build the edited sound-effects track by copying samples (48 kHz stereo 16-bit)."""
import array, json, wave
P = "/tmp/claude-1000/s/643342903430/scratchpad/promo"
EDL = json.load(open(f"{P}/edl.json"))
with wave.open(f"{P}/sfx_raw.wav") as w:
    sr, ch = w.getframerate(), w.getnchannels()
    assert w.getsampwidth() == 2
    src = array.array("h", w.readframes(w.getnframes()))
out = array.array("h", bytes(2 * ch * int(EDL["end"] * sr)))
FADE = int(0.012 * sr)
for c in EDL["clips"]:
    a = int(round((c["src"] + EDL["audio_offset"]) * sr))
    n = int(round((c["t1"] - c["t0"]) * sr))
    o = int(round(c["t0"] * sr))
    seg = src[a * ch:(a + n) * ch]
    seg = seg + array.array("h", bytes(2 * (n * ch - len(seg))))
    for i in range(FADE):
        g = i / FADE
        for k in range(ch):
            seg[i * ch + k] = int(seg[i * ch + k] * g)
            j = (n - 1 - i) * ch + k
            seg[j] = int(seg[j] * g)
    out[o * ch:(o + n) * ch] = seg
with wave.open(f"{P}/sfx_track.wav", "wb") as w:
    w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())
print("sfx_track.wav", len(out) // ch / sr, "s")
