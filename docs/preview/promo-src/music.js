// Original promo score, rendered offline with Web Audio. 120 BPM: 1 beat = 0.5 s, 1 bar = 2 s.
// Sections (seconds): intro 0-4, A 4-20, build 20-24, drop 24-38, calm 38-48, lift 48-52, outro 52-END.
async (END) => {
  const SR = 44100;
  const ctx = new OfflineAudioContext(2, Math.ceil(END * SR), SR);
  const BEAT = 0.5, BAR = 2;

  // ---- master chain: bus -> compressor -> gain -> out, with a shared reverb send
  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -14; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.2;
  const master = ctx.createGain(); master.gain.value = 0.9;
  comp.connect(master).connect(ctx.destination);
  master.gain.setValueAtTime(0.9, END - 3.5);
  master.gain.linearRampToValueAtTime(0.0001, END);
  const bus = ctx.createGain(); bus.connect(comp);
  const verb = ctx.createConvolver();
  const ir = ctx.createBuffer(2, SR * 2.6, SR);
  for (let ch = 0; ch < 2; ch++) {
    const d = ir.getChannelData(ch);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / d.length, 3.2);
  }
  verb.buffer = ir;
  const verbIn = ctx.createGain(); verbIn.gain.value = 0.32;
  verbIn.connect(verb).connect(bus);
  const delay = ctx.createDelay(1); delay.delayTime.value = BEAT * 0.75;
  const fb = ctx.createGain(); fb.gain.value = 0.32;
  const delayIn = ctx.createGain(); delayIn.gain.value = 0.25;
  delayIn.connect(delay); delay.connect(fb).connect(delay); delay.connect(bus);

  const noiseBuf = ctx.createBuffer(1, SR * 2, SR);
  { const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
  const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);

  function voice({ t, f, type = 'sine', a = 0.005, d = 0.3, v = 0.2, lp = null, q = 0.7, to = null, pan = 0, send = 0, echo = 0, detune = 0 }) {
    const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t); o.detune.value = detune;
    if (to) o.frequency.exponentialRampToValueAtTime(to, t + d);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + a + d);
    let node = o;
    if (lp) { const fl = ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = lp; fl.Q.value = q; node.connect(fl); node = fl; }
    node.connect(g);
    const p = ctx.createStereoPanner(); p.pan.value = pan; g.connect(p); p.connect(bus);
    if (send) { const s = ctx.createGain(); s.gain.value = send; p.connect(s).connect(verbIn); }
    if (echo) { const s = ctx.createGain(); s.gain.value = echo; p.connect(s).connect(delayIn); }
    o.start(t); o.stop(t + a + d + 0.05);
  }
  function noise({ t, d = 0.1, v = 0.2, type = 'highpass', f = 6000, to = null, q = 0.8, pan = 0, send = 0, a = 0.002 }) {
    const s = ctx.createBufferSource(); s.buffer = noiseBuf;
    const fl = ctx.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(f, t); fl.Q.value = q;
    if (to) fl.frequency.exponentialRampToValueAtTime(to, t + d);
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + a + d);
    const p = ctx.createStereoPanner(); p.pan.value = pan;
    s.connect(fl).connect(g).connect(p).connect(bus);
    if (send) { const sg = ctx.createGain(); sg.gain.value = send; p.connect(sg).connect(verbIn); }
    s.start(t, Math.random()); s.stop(t + a + d + 0.05);
  }

  // ---- instruments
  const kick = (t, v = 0.9) => { voice({ t, f: 140, to: 42, d: 0.32, v, a: 0.002 }); noise({ t, d: 0.015, v: v * 0.25, f: 3000 }); };
  const clap = (t, v = 0.35) => {
    for (const o of [0, 0.011, 0.022]) noise({ t: t + o, d: 0.09, v, type: 'bandpass', f: 1700, q: 1.2, send: 0.4 });
    voice({ t, f: 190, to: 140, d: 0.08, v: v * 0.5 });
  };
  const hat = (t, v = 0.08, open = false) => noise({ t, d: open ? 0.22 : 0.04, v, f: 8500, pan: 0.25 });
  const crash = (t, v = 0.28) => noise({ t, d: 2.2, v, f: 5000, to: 3000, send: 0.6, a: 0.004 });
  const bassNote = (t, m, d = BEAT * 0.45, v = 0.32) => {
    voice({ t, f: hz(m), type: 'sawtooth', d, v, lp: 520, q: 2 });
    voice({ t, f: hz(m - 12), type: 'sine', d, v: v * 0.9 });
  };
  const padChord = (t, notes, d = BAR, v = 0.05, lp = 1600) => {
    for (const m of notes) for (const det of [-9, 0, 8]) voice({ t, f: hz(m), type: 'sawtooth', a: 0.35, d, v, lp, detune: det, send: 0.5, pan: det / 20 });
  };
  const pluck = (t, m, v = 0.07, pan = 0) => voice({ t, f: hz(m), type: 'triangle', d: 0.22, v, echo: 1, send: 0.2, pan });
  const bell = (t, m, v = 0.12) => { voice({ t, f: hz(m), d: 1.6, v, send: 0.7 }); voice({ t, f: hz(m) * 2.76, d: 0.6, v: v * 0.25, send: 0.7 }); voice({ t, f: hz(m) * 5.4, d: 0.25, v: v * 0.12 }); };
  const lead = (t, m, d, v = 0.085) => {
    voice({ t, f: hz(m), type: 'square', a: 0.01, d, v, lp: 2600, echo: 0.6, send: 0.3, pan: -0.1 });
    voice({ t, f: hz(m + 12), type: 'sine', a: 0.01, d, v: v * 0.35, send: 0.3, pan: 0.1 });
  };

  // D major: I - V - vi - IV  (D, A, Bm, G)
  const CHORDS = [
    { root: 38, pad: [62, 66, 69], arp: [62, 66, 69, 74] },
    { root: 33, pad: [61, 64, 69], arp: [61, 64, 69, 73] },
    { root: 35, pad: [62, 66, 71], arp: [59, 62, 66, 71] },
    { root: 31, pad: [62, 67, 71], arp: [59, 62, 67, 71] },
  ];
  // original 4-bar motif (MIDI note, start beat, length beats)
  const MOTIF = [
    [[69, 0, 1.5], [66, 1.5, 0.5], [69, 2, 0.5], [71, 2.5, 0.5], [69, 3, 0.5], [66, 3.5, 0.5]],
    [[64, 0, 1.5], [61, 1.5, 0.5], [64, 2, 0.5], [66, 2.5, 0.5], [64, 3, 1]],
    [[74, 0, 1.5], [71, 1.5, 0.5], [74, 2, 0.5], [76, 2.5, 0.5], [74, 3, 0.5], [71, 3.5, 0.5]],
    [[71, 0, 0.5], [69, 0.5, 0.5], [67, 1, 0.5], [66, 1.5, 0.5], [64, 2, 2]],
  ];

  const section = (t) => t < 4 ? 'intro' : t < 20 ? 'A' : t < 24 ? 'build' : t < 38 ? 'drop' : t < 48 ? 'calm' : t < 52 ? 'lift' : 'outro';
  const nBars = Math.ceil(END / BAR);
  for (let b = 0; b < nBars; b++) {
    const t0 = b * BAR;
    const sec = section(t0);
    const ch = CHORDS[b % 4];
    if (sec === 'outro') break;
    // pad
    padChord(t0, ch.pad, BAR + 0.2, sec === 'intro' ? 0.04 : sec === 'calm' ? 0.045 : 0.035, sec === 'build' ? 900 + (t0 - 20) * 900 : 1700);
    for (let k = 0; k < 4; k++) {
      const t = t0 + k * BEAT;
      // drums
      if (sec === 'A' || sec === 'drop' || sec === 'lift') {
        kick(t, sec === 'A' ? 0.75 : 0.9);
        if (k % 2 === 1) clap(t, sec === 'A' ? 0.28 : 0.36);
        hat(t + BEAT / 2, sec === 'drop' || sec === 'lift' ? 0.09 : 0.07, k === 3);
        if (sec !== 'A') { hat(t + BEAT / 4, 0.035); hat(t + BEAT * 0.75, 0.035); }
      } else if (sec === 'calm') {
        if (k === 0) kick(t, 0.6);
        if (k === 2) clap(t, 0.2);
        hat(t + BEAT / 2, 0.05);
      } else if (sec === 'build') {
        kick(t, 0.7);
      }
      // bass: driving 8ths
      if (sec !== 'intro') {
        const r = ch.root + 12;
        const v = sec === 'calm' ? 0.22 : 0.3;
        bassNote(t, r, BEAT * 0.42, v);
        if (sec !== 'calm') bassNote(t + BEAT / 2, k === 3 ? r + 7 : r, BEAT * 0.38, v * 0.8);
      }
      // arpeggio 16ths
      if (sec !== 'build' || t0 < 22) {
        const steps = sec === 'intro' && t0 < 2 ? 0 : 4;
        for (let s = 0; s < steps; s++) {
          const idx = (k * 4 + s) % 4;
          const up = (k % 2) ? 12 : 0;
          pluck(t + s * BEAT / 4, ch.arp[idx] + up, sec === 'intro' ? 0.045 : sec === 'calm' ? 0.055 : 0.05, s % 2 ? 0.35 : -0.35);
        }
      }
    }
    // lead melody in the drop and the lift
    if (sec === 'drop' || sec === 'lift') {
      for (const [m, s, l] of MOTIF[b % 4]) lead(t0 + s * BEAT, m, l * BEAT * 0.95);
    }
    // calm: soft bell counter-line
    if (sec === 'calm' && b % 2 === 0) bell(t0 + BEAT, ch.arp[3] + 12, 0.06);
  }
  // intro: logo hit + shimmering bells
  crash(0.05, 0.22); kick(0.05, 0.8);
  [74, 78, 81, 86].forEach((m, i) => bell(0.05 + i * 0.09, m, 0.09));
  // build: noise riser + accelerating snare roll into the drop at 24 s
  noise({ t: 20, d: 4, v: 0.16, type: 'bandpass', f: 400, to: 9000, q: 1.5, a: 3.8, send: 0.3 });
  for (let t = 22, step = 0.25; t < 24 - 0.01; t += step) { clap(t, 0.12 + (t - 22) * 0.1); if (t >= 23) step = 0.125; }
  // impacts
  crash(24, 0.24); kick(24, 1);
  crash(48, 0.16);
  // outro: final chord with bells
  crash(52, 0.22); kick(52, 1);
  bassNote(52, 26 + 12, 4, 0.3);
  padChord(52, [62, 66, 69, 74], END - 52, 0.045, 2000);
  [74, 78, 81, 86, 90].forEach((m, i) => bell(52.05 + i * 0.12, m, 0.1));
  bell(54, 74, 0.08); bell(54.2, 81, 0.07);

  const buf = await ctx.startRendering();
  // 16-bit WAV
  const n = buf.length, L = buf.getChannelData(0), R = buf.getChannelData(1);
  const out = new DataView(new ArrayBuffer(44 + n * 4));
  const ws = (o, s) => { for (let i = 0; i < s.length; i++) out.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); out.setUint32(4, 36 + n * 4, true); ws(8, 'WAVE'); ws(12, 'fmt ');
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 2, true); out.setUint32(24, SR, true);
  out.setUint32(28, SR * 4, true); out.setUint16(32, 4, true); out.setUint16(34, 16, true); ws(36, 'data'); out.setUint32(40, n * 4, true);
  let peak = 0;
  for (let i = 0; i < n; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
  const norm = peak > 0.98 ? 0.98 / peak : 1;
  for (let i = 0, o = 44; i < n; i++, o += 4) {
    out.setInt16(o, Math.max(-1, Math.min(1, L[i] * norm)) * 0x7fff, true);
    out.setInt16(o + 2, Math.max(-1, Math.min(1, R[i] * norm)) * 0x7fff, true);
  }
  const bytes = new Uint8Array(out.buffer);
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return [btoa(s), peak];
}
