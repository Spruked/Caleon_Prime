// The ORB. It reacts to what is really happening: the microphone level, her voice level, and waiting.
// Coordinates are in the artwork's 900x900 space; the canvas adds a 150 margin for effects.
// What she is really doing. Speech only ever comes from /api/speak: her verdicts and her hearing questions.
function orbMode() {
  if (session && !session.waiting) return session.mode === "dictate" ? "dictate" : "listen";
  if (playing && !playing.paused) return "speak";
  return reasoning ? "think" : "idle";
}

(() => {
  const canvas = $("orb");
  const g = canvas.getContext("2d");
  const art = new Image();
  art.src = "/static/orb.webp";
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const EYE = { x: 448, y: 426 };          // centre of the silver ring
  const IRIS = { x: 448, y: 436, r: 128 };
  const LENSES = [[449, 55], [447, 799], [71, 431], [827, 431], [27, 505], [871, 505]];
  const TAU = Math.PI * 2;
  const rand = (a, b) => a + Math.random() * (b - a);
  const ease = (from, to, k) => from + (to - from) * k;

  let pointer = null, gaze = { x: 0, y: 0 }, target = { x: 0, y: 0 }, nextGlance = 0;
  let nextBlink = 2, blink = 1, nextWeird = 6, weird = null, ringAngle = 0, spin = 0, last = 0, loud = 0;
  const sparks = [], waves = [];

  addEventListener("pointermove", (e) => {
    const box = canvas.getBoundingClientRect();
    pointer = { x: e.clientX - box.left - box.width / 2, y: e.clientY - box.top - box.height / 2, at: performance.now() };
  });
  const TRICKS = ["roll", "glitch", "split", "hypno", "jelly"];
  const trick = (now, name = TRICKS[Math.floor(Math.random() * TRICKS.length)]) => {
    weird = { name, start: now, length: { roll: 1.4, glitch: 0.7, split: 1.8, hypno: 2.6, jelly: 1.2 }[name] };
  };
  canvas.addEventListener("click", () => trick(performance.now() / 1000));

  // Her voice level, read from the clip that is playing without rerouting its sound.
  let ears = null;
  function voiceLevel() {
    if (!playing || playing.paused || !playing.captureStream) return 0;
    if (ears?.audio !== playing) {
      const stream = playing.captureStream();
      if (!stream.getAudioTracks().length) return 0;   // not decoding yet; try next frame
      ears?.context.close();
      const context = new AudioContext(), analyser = context.createAnalyser();
      analyser.fftSize = 512;
      context.createMediaStreamSource(stream).connect(analyser);
      ears = { audio: playing, context, analyser, samples: new Float32Array(512) };
    }
    ears.analyser.getFloatTimeDomainData(ears.samples);
    return Math.sqrt(ears.samples.reduce((s, x) => s + x * x, 0) / 512);
  }

  const circle = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, TAU); };
  const glow = (x, y, r, color, alpha) => {
    const fill = g.createRadialGradient(x, y, 0, x, y, r);
    fill.addColorStop(0, `rgba(${color},${alpha})`);
    fill.addColorStop(1, `rgba(${color},0)`);
    g.fillStyle = fill;
    circle(x, y, r);
    g.fill();
  };
  // Redraw one ring-shaped or round piece of the artwork, rotated, scaled or shifted about a point.
  function piece(c, outer, inner, { turn = 0, scale = 1, dx = 0, dy = 0 } = {}) {
    g.save();
    g.beginPath();
    g.arc(c.x, c.y, outer, 0, TAU);
    if (inner) g.arc(c.x, c.y, inner, 0, TAU, true);
    g.clip();
    g.translate(c.x + dx, c.y + dy);
    g.rotate(turn);
    g.scale(scale, scale);
    g.drawImage(art, -c.x, -c.y);
    g.restore();
  }

  function lightning(x1, y1, x2, y2, color) {
    g.beginPath();
    g.moveTo(x1, y1);
    for (let i = 1; i < 9; i += 1)
      g.lineTo(x1 + ((x2 - x1) * i) / 9 + rand(-22, 22), y1 + ((y2 - y1) * i) / 9 + rand(-22, 22));
    g.lineTo(x2, y2);
    g.strokeStyle = color;
    g.lineWidth = rand(1.5, 4);
    g.shadowColor = color;
    g.shadowBlur = 20;
    g.stroke();
    g.shadowBlur = 0;
  }

  function frame(ms) {
    requestAnimationFrame(frame);
    const mic = sense(ms);               // also drives dictation's pause detection
    const now = ms / 1000, dt = Math.min(now - last, 0.05);
    last = now;
    if (!art.complete || !art.naturalWidth) return;
    const voice = voiceLevel();
    const mode = orbMode();
    loud = ease(loud, Math.min((mode === "speak" ? voice : mic) * 6, 1), 0.35);
    const t = still ? 0 : now;

    if (!still) {
      if (now > nextWeird) { if (mode === "idle") trick(now); nextWeird = now + rand(7, 14); }
      if (now > nextBlink) { blink = 0; nextBlink = now + rand(2.5, 6); }
      if (now > nextGlance) {
        target = mode === "think" ? { x: rand(-34, 34), y: rand(-28, 28) } : { x: rand(-20, 20), y: rand(-14, 14) };
        nextGlance = now + (mode === "think" ? rand(0.12, 0.45) : rand(0.8, 2.6));
      }
    }
    blink = Math.min(1, blink + dt * 6);
    let look = target;
    if (pointer && ms - pointer.at < 2500 && mode !== "think") {
      const d = Math.hypot(pointer.x, pointer.y) || 1, reach = Math.min(d / 8, 30);
      look = { x: (pointer.x / d) * reach, y: (pointer.y / d) * reach };
    }
    gaze = { x: ease(gaze.x, look.x, 0.14), y: ease(gaze.y, look.y, 0.14) };

    let p = weird ? (now - weird.start) / weird.length : 2;
    if (p >= 1) { weird = null; p = 0; }
    const arc = Math.sin(Math.PI * p);   // rises and falls over a trick
    const name = weird?.name;
    spin = name === "roll" ? TAU * (p < 0.5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2) : 0;
    ringAngle += dt * ({ idle: 0.12, listen: 0.7, dictate: -0.7, think: 4.2, speak: 0.4 }[mode] + loud * 2);
    const blue = mode === "listen" ? "255,93,126" : mode === "dictate" ? "157,123,255" : "79,227,255";

    g.clearRect(0, 0, 1200, 1200);
    g.save();
    g.translate(150, 150);
    const bob = still ? 0 : Math.sin(t * 1.3) * 12;
    const squash = name === "jelly" ? Math.sin(p * 22) * (1 - p) * 0.12 : 0;
    glow(450, 450 + bob, 590 + loud * 40, blue, 0.16 + loud * 0.3 + (mode === "think" ? 0.1 * Math.sin(t * 6) : 0));

    // shockwaves ride on real sound
    if (loud > 0.3 && (!waves.length || now - waves.at(-1) > 0.22) && !still) waves.push(now);
    while (waves.length && now - waves[0] > 1.2) waves.shift();
    for (const born of waves) {
      const age = (now - born) / 1.2;
      circle(450, 450 + bob, 440 + age * 160);
      g.strokeStyle = `rgba(${blue},${(1 - age) * 0.7})`;
      g.lineWidth = 6 * (1 - age) + 1;
      g.stroke();
    }

    g.translate(450, 450 + bob);
    g.rotate((still ? 0 : Math.sin(t * 0.7) * 0.035) + spin);
    const breathe = 1 + (still ? 0 : Math.sin(t * 2) * 0.006) + loud * 0.035;
    g.scale(breathe + squash, breathe - squash);
    g.translate(-450, -450);

    if (name === "split") {
      // the shell pulls apart in wedges around the eye
      for (let i = 0; i < 6; i += 1) {
        const a = (i / 6) * TAU;
        g.save();
        g.translate(Math.cos(a + TAU / 12) * arc * 70, Math.sin(a + TAU / 12) * arc * 70);
        g.beginPath();
        g.moveTo(EYE.x, EYE.y);
        g.arc(EYE.x, EYE.y, 640, a, a + TAU / 6);
        g.clip();
        g.drawImage(art, 0, 0);
        g.restore();
      }
      glow(EYE.x, EYE.y, 420 * arc + 1, blue, 0.8 * arc);
      piece(EYE, 262, 0, { turn: -arc * 3 });
    } else g.drawImage(art, 0, 0);

    // the silver housing turns, and its inner collar turns against it
    piece(EYE, 262, 210, { turn: ringAngle });
    piece(EYE, 209, 160, { turn: -ringAngle * 1.6 });
    // the eye: looks around, and the iris swells with sound
    piece(IRIS, IRIS.r + 24, 0, {});
    piece(IRIS, IRIS.r, 0, {
      dx: gaze.x, dy: gaze.y, scale: 1.04 + loud * 0.22 + (mode === "think" ? 0.05 * Math.sin(t * 9) : 0),
      turn: mode === "think" ? t * 2.4 : Math.sin(t * 0.4) * 0.12,
    });
    g.globalCompositeOperation = "lighter";
    glow(IRIS.x + gaze.x, IRIS.y - 18 + gaze.y, 70 + loud * 90, blue, 0.18 + loud * 0.55);
    LENSES.forEach(([x, y], i) => {
      const pulse = mode === "think" ? (Math.floor(t * 12) % 6 === i ? 1 : 0.05)
        : Math.max(0, Math.sin(t * 2.2 - i * 1.05)) * 0.45 + loud * 0.7;
      glow(x, y, i > 3 ? 34 : 52, blue, pulse);
    });
    if (name === "hypno") {
      for (let i = 0; i < 9; i += 1) {
        const r = ((i / 9 + p * 2.2) % 1) * 440;
        g.setLineDash([r * 0.5 + 8, r * 0.25 + 6]);
        g.lineDashOffset = (i % 2 ? 1 : -1) * t * 260;
        circle(EYE.x, EYE.y, r);
        g.strokeStyle = `rgba(${blue},${arc * (1 - r / 470)})`;
        g.lineWidth = 7;
        g.stroke();
      }
      g.setLineDash([]);
    }
    if (mode === "think") {
      // a scanner sweeps the shell
      const y = 450 + Math.sin(t * 2.6) * 420;
      const beam = g.createLinearGradient(0, y - 40, 0, y + 40);
      beam.addColorStop(0, `rgba(${blue},0)`);
      beam.addColorStop(0.5, `rgba(${blue},.55)`);
      beam.addColorStop(1, `rgba(${blue},0)`);
      g.save();
      circle(450, 450, 446);
      g.clip();
      g.fillStyle = beam;
      g.fillRect(0, y - 40, 900, 80);
      g.restore();
    }
    // arcs jump from the eye to the side lenses
    if (!still && (mode === "think" ? Math.random() < 0.35 : loud > 0.55)) {
      const [x, y] = LENSES[Math.floor(Math.random() * LENSES.length)];
      const a = Math.atan2(y - EYE.y, x - EYE.x);
      lightning(EYE.x + Math.cos(a) * 160, EYE.y + Math.sin(a) * 160, x, y, `rgb(${blue})`);
    }
    g.globalCompositeOperation = "source-over";
    // blink: dark shutters close across the eye
    if (blink < 1) {
      const shut = Math.sin(Math.PI * blink) * IRIS.r * 1.05;
      g.save();
      circle(IRIS.x, IRIS.y, IRIS.r + 6);
      g.clip();
      g.fillStyle = "#14070b";
      g.fillRect(IRIS.x - 160, IRIS.y - 140, 320, shut + 6);
      g.fillRect(IRIS.x - 160, IRIS.y + 134 - shut, 320, shut + 6);
      g.fillStyle = `rgba(${blue},.9)`;
      g.fillRect(IRIS.x - 160, IRIS.y - 134 + shut, 320, 3);
      g.fillRect(IRIS.x - 160, IRIS.y + 131 - shut, 320, 3);
      g.restore();
    }
    g.restore();

    // sparks in tilted orbits, passing behind and in front
    const wanted = still ? 0 : mode === "think" ? 46 : mode === "idle" ? 14 : 28;
    while (sparks.length < wanted) sparks.push({ a: rand(0, TAU), r: rand(490, 580), tilt: rand(-1, 1), v: rand(0.3, 1.1), s: rand(2, 6) });
    sparks.length = Math.min(sparks.length, wanted);
    g.globalCompositeOperation = "lighter";
    for (const s of sparks) {
      s.a += dt * s.v * (mode === "think" ? 3.5 : 1 + loud * 3);
      const x = Math.cos(s.a) * s.r, y = Math.sin(s.a) * s.r * 0.28;
      const px = 600 + x * Math.cos(s.tilt) - y * Math.sin(s.tilt);
      const py = 600 + bob + x * Math.sin(s.tilt) + y * Math.cos(s.tilt);
      if (Math.sin(s.a) < 0 && Math.hypot(px - 600, py - 600 - bob) < 450) continue; // behind the orb
      glow(px, py, s.s * 3, blue, 0.85);
    }
    g.globalCompositeOperation = "source-over";

    // glitch: the whole picture tears sideways for a moment
    if (name === "glitch") {
      for (let i = 0; i < 12; i += 1) {
        const y = rand(160, 1040), h = rand(6, 50), dx = rand(-90, 90) * arc;
        g.drawImage(canvas, 0, y, 1200, h, dx, y, 1200, h);
      }
      g.fillStyle = `rgba(${blue},${0.25 * arc})`;
      for (let i = 0; i < 5; i += 1) g.fillRect(rand(100, 900), rand(150, 1050), rand(40, 260), 3);
    }
  }
  requestAnimationFrame(frame);
})();
