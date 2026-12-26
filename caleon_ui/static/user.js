const speaker = () => $("speaker").value.trim() || "me";
$("speaker").value = localStorage.getItem("speaker") || "me";
$("speaker").onchange = () => localStorage.setItem("speaker", speaker());

function say(message, kind = "") {
  $("status").className = `state ${kind}`;
  $("status").textContent = message;
}

let turn = crypto.randomUUID(); // one ID per turn: dictated phrases and the send share it

// Her question, answered in the person's words. The first record stays; a new one is written.
function question(trace, dictated) {
  const { heard, other } = trace.ask;
  const input = el("input", { value: heard, maxLength: 4000, ariaLabel: "What you really said" });
  const note = el("span", { className: "dim" });
  const buttons = [];
  const answer = async (actual) => {
    buttons.forEach((b) => (b.disabled = true));
    try {
      const reply = await api("/api/answer", { json: { trace_id: trace.trace_id, actual } });
      note.textContent = "Thank you.";
      const before = trace.transcription.corrected;
      if (dictated) $("text").value = $("text").value.replace(before, () => reply.transcription.corrected);
      show(reply, "Settled", dictated);
      if (!dictated) respond(reply);
    } catch (error) {
      note.textContent = error.message;
      buttons.forEach((b) => (b.disabled = false));
    }
  };
  const choice = (label, value) => {
    const button = el("button", { textContent: label });
    button.onclick = () => answer(value());
    buttons.push(button);
    return button;
  };
  return el("div", {},
    el("div", { className: "warn said", textContent: trace.clarifying_question }),
    el("div", { className: "row" },
      choice(`"${heard}"`, () => heard),
      other ? choice(`"${other}"`, () => other) : null),
    el("div", { className: "row" }, input, choice("Send my words", () => input.value), note));
}

function show(trace, title, dictated = false) {
  const t = trace.transcription;
  const card = el("div", { className: "card" },
    el("h2", { textContent: title }),
    el("div", { className: "said", textContent: t.corrected || "(no speech detected)" }));
  if (t.original && t.original !== t.corrected)
    card.append(el("div", { className: "dim", textContent: `First heard: ${t.original}` }));
  for (const line of trace.spoken_corrections || []) card.append(el("div", { className: "dim", textContent: line }));
  if (trace.ask) card.append(question(trace, dictated));
  $("log").prepend(card);
}

// ---- her reply and her voice ----
// Voice Studio can be slow to answer just after it starts, so ask a few times.
const listVoices = (tries) => api("/api/voices").then((voices) => {
  for (const v of voices) $("voice").append(el("option", { value: v.id, textContent: v.name }));
  const saved = localStorage.getItem("voice");
  if (saved && voices.some((v) => v.id === saved)) $("voice").value = saved;
}).catch((error) => (tries > 1 ? setTimeout(listVoices, 5000, tries - 1) : say(error.message, "warn")));
listVoices(4);
$("voice").onchange = () => localStorage.setItem("voice", $("voice").value);

let playing = null;
let reasoning = false; // true only while the server says her reasoning stages are running

async function voiceOver(record) {
  if (!$("speakaloud").checked) return;
  const note = el("div", { className: "dim", textContent: "Preparing her voice…" });
  $("log").firstElementChild.append(note);
  try {
    const response = await fetch("/api/speak", {
      method: "POST", headers: { "X-Caleon": "1", "Content-Type": "application/json" },
      body: JSON.stringify({ trace_id: record.trace_id, voice: $("voice").value || undefined }),
    });
    if (!response.ok) throw new Error((await response.json()).detail);
    const audio = el("audio", { controls: true, src: URL.createObjectURL(await response.blob()) });
    note.replaceWith(audio);
    playing?.pause();
    playing = audio;
    // Never play into a microphone that is recording. In a conversation it is paused while she answers.
    if (!session || session.waiting) await audio.play().catch(() => {});
  } catch (error) {
    note.textContent = error.message;
    note.className = "bad";
  }
}

// Her question is asked aloud; anything she is sure of gets a reply.
async function respond(trace) {
  if (trace.ask) return voiceOver(trace);
  if (!trace.transcription.corrected) return;
  // Waiting is not thinking: ask the server whether her reasoning is actually running.
  let done = false;
  const watching = setInterval(async () => {
    const state = await api("/api/reasoning").catch(() => ({}));
    if (!done) reasoning = state.running === true;
  }, 250);
  try {
    const record = await api("/api/respond", { json: { trace_id: trace.trace_id } });
    $("log").prepend(el("div", { className: "card" },
      el("h2", { textContent: "Caleon" }),
      el("div", { className: record.answered ? "said" : "warn said", textContent: record.answered ? record.text : record.message })));
    if (record.answered) await voiceOver(record);
  } catch (error) {
    say(error.message, "bad");
  } finally {
    done = true;
    reasoning = false;
    clearInterval(watching);
  }
}

// ---- typed input ----
$("send").onclick = async () => {
  const text = $("text").value.trim();
  if (!text) return;
  $("send").disabled = true;
  try {
    const sent = await api("/api/text", { json: { text, speaker: speaker(), turn } });
    show(sent, "You sent");
    turn = crypto.randomUUID();
    $("text").value = "";
    respond(sent);
  } catch (error) {
    say(error.message, "bad");
  }
  $("send").disabled = false;
};

$("readback").onclick = () => {
  const text = $("text").value.trim() || document.querySelector("#log .said")?.textContent;
  // Local voices only: online voices would send the text to another service.
  const voice = speechSynthesis.getVoices().find((v) => v.localService);
  if (!text || !voice) return say(text ? "No local voice available" : "Nothing to read", "warn");
  speechSynthesis.cancel();
  speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(text), { voice }));
};

// ---- speech ----
let uploads = Promise.resolve(); // one at a time, so dictated phrases stay in order
let waiting = 0;

function hear(blob, mode) {
  const who = speaker();
  const id = mode === "dictate" ? turn : crypto.randomUUID();
  waiting += 1;
  say(mode === "dictate" && session ? "Dictating · transcribing" : "Transcribing");
  uploads = uploads.then(async () => {
    try {
      const trace = await api(`/api/listen?speaker=${encodeURIComponent(who)}&turn=${id}`, { body: blob });
      if (mode === "dictate") {
        const heard = trace.transcription.corrected;
        if (heard) $("text").value = `${$("text").value.trimEnd()} ${heard}`.trim();
        if (trace.ask) show(trace, "Check what you dictated", true);
      } else {
        show(trace, "Caleon heard");
      }
      waiting -= 1;
      if (!waiting) say(session?.waiting ? "One moment" : session ? "Listening" : "Standing by");
      if (mode !== "dictate") takeTurn(trace); // not awaited: later phrases keep uploading
    } catch (error) {
      waiting -= 1;
      say(error.message, "bad");
      resume();
    }
  });
}

let session = null; // { mode, stream, context, analyser, recorder, waiting, ... }

// Talk is a conversation: she answers, and when her voice finishes she listens again.
async function takeTurn(trace) {
  await respond(trace);
  if (playing && !playing.paused) playing.addEventListener("ended", resume, { once: true });
  else resume();
}

function resume() {
  if (!session?.waiting) return;
  session.waiting = false;
  newSegment(session);
  say("Listening");
}

function newSegment(s) {
  const chunks = [];
  const recorder = new MediaRecorder(s.stream);
  recorder.ondataavailable = (event) => chunks.push(event.data);
  recorder.onstop = () => {
    const blob = new Blob(chunks, { type: recorder.mimeType });
    if (s !== session) { // Stop was pressed
      if (s.spoke) hear(blob, s.mode);
    } else if (s.mode === "talk" && s.spoke) { // your turn is over; hold the microphone until she has answered
      s.waiting = true;
      hear(blob, s.mode);
    } else {
      if (s.spoke) hear(blob, s.mode);
      newSegment(s);
    }
  };
  Object.assign(s, { recorder, spoke: false, quietSince: null, started: performance.now() });
  recorder.start();
}

// A phrase closes at each pause (or every 25 seconds).
function watch(s, now) {
  if (s !== session || s.waiting || s.recorder.state !== "recording") return;
  if (level > 0.035) { s.spoke = true; s.quietSince = null; }
  else s.quietSince ??= now;
  const paused = s.spoke && s.quietSince && now - s.quietSince > (s.mode === "talk" ? 1200 : 900);
  if (paused || (s.spoke && now - s.started > 25000)) s.recorder.stop();
  else if (!s.spoke && now - s.started > 15000) s.recorder.stop(); // discard long silence
}

function stopSession() {
  const s = session;
  if (!s) return;
  session = null;
  playing?.pause();
  if (s.recorder.state === "recording") s.recorder.stop();
  s.stream.getTracks().forEach((track) => track.stop());
  s.context.close();
  for (const [id, label] of [["dictate", "Dictate"], ["talk", "Talk"]]) {
    Object.assign($(id), { textContent: label, disabled: false, ariaPressed: "false" });
    $(id).classList.remove("live");
  }
  if (!waiting) say("Standing by");
}

async function toggle(mode) {
  if (session) return stopSession();
  playing?.pause(); // so she does not hear herself
  $("dictate").disabled = $("talk").disabled = true;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const context = new AudioContext();
    const analyser = context.createAnalyser();
    analyser.fftSize = 512;
    context.createMediaStreamSource(stream).connect(analyser);
    session = { mode, stream, context, analyser, samples: new Float32Array(analyser.fftSize) };
    newSegment(session);
    Object.assign($(mode), { textContent: "Stop", disabled: false, ariaPressed: "true" });
    $(mode).classList.add("live");
    say(mode === "dictate" ? "Dictating" : "Listening");
  } catch (error) {
    $("dictate").disabled = $("talk").disabled = false;
    say(`Microphone unavailable: ${error.message}`, "bad");
  }
}
$("dictate").onclick = () => toggle("dictate");
$("talk").onclick = () => toggle("talk");

$("file").onchange = () => {
  if ($("file").files[0]) hear($("file").files[0], "talk");
  $("file").value = "";
};

// ---- what the ORB senses (drawn in orb.js) ----
let level = 0;
function sense(now) {
  if (session) {
    session.analyser.getFloatTimeDomainData(session.samples);
    level = Math.sqrt(session.samples.reduce((sum, x) => sum + x * x, 0) / session.samples.length);
    watch(session, now);
  } else level = 0;
  return level;
}
