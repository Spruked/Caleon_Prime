let token = sessionStorage.getItem("token") || "";
const row = (...cells) => el("tr", {}, ...cells.map((c) => el("td", {}, c)));
const fill = (id, nodes, empty, columns) =>
  $(id).replaceChildren(...(nodes.length ? nodes : [columns
    ? el("tr", {}, el("td", { colSpan: columns, className: "dim", textContent: empty }))
    : el("div", { className: "dim", textContent: empty })]));

async function act(work) {
  $("error").textContent = "";
  try { await work(); } catch (error) { $("error").textContent = error.message; }
}

async function load() {
  const [status, hearing, traces] = await Promise.all(
    ["status", "hearing", "traces"].map((name) => api(`/api/admin/${name}`, { token })));
  $("login").hidden = true;
  $("panel").hidden = false;
  fill("checks", [
    ...Object.entries(status.checks).map(([name, ok]) =>
      el("div", { className: ok ? "ok" : "bad", textContent: `${ok ? "✓" : "✗"} ${name}` })),
    el("div", { className: "dim", textContent: `${status.traces} traces recorded` })], "");
  fill("stages", status.stages.map((s) => row(String(s.order), s.name,
    el("span", { className: s.state === "connected" ? "ok" : "dim", textContent: s.state }))), "No stages", 3);
  fill("attention", Object.entries(hearing.attention).map(([name, rule]) => {
    const input = el("input", { type: "number", min: 0.1, max: 2, step: 0.1, value: rule.weight, ariaLabel: `Weight for ${name}` });
    input.onchange = () => act(async () => {
      await api("/api/admin/attention", { token, json: { name, weight: Number(input.value) } });
      await load();
    });
    return row(name, rule.triggers.join(", "), input);
  }), "No rules", 3);
  const m = hearing.learning;
  const percent = (scores) => Object.entries(scores).map(([name, v]) => `${name} ${Math.round(v * 100)}%`).join(", ") || "nothing yet";
  fill("learned", [
    ["Corrections so far", String(m.total_corrections_processed)],
    ["How well she hears each speaker", percent(m.speaker_mastery)],
    ["Subjects", percent(m.context_mastery)],
    ["Sounds she finds hard", m.difficult_phonemes.join(", ") || "none yet"],
  ].map(([label, value]) => el("div", {}, el("span", { className: "dim", textContent: `${label}: ` }), value)), "");
  fill("traces", traces.map((trace) => el("details", {},
    el("summary", { textContent: `${new Date(trace.timestamp * 1000).toLocaleString()} · ${trace.speaker_id || "unknown"} · ${trace.transcription.corrected || "(no speech)"}` }),
    el("pre", { textContent: JSON.stringify(trace, null, 2) }))), "No traces yet");
}

$("login").onsubmit = (event) => {
  event.preventDefault();
  token = $("password").value;
  act(async () => { await load(); sessionStorage.setItem("token", token); $("password").value = ""; });
};
$("refresh").onclick = () => act(load);
$("signout").onclick = () => { sessionStorage.removeItem("token"); location.reload(); };
if (token) act(load);
