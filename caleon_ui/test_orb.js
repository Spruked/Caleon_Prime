// Runs the page's real scripts against a stand-in browser and server, and checks what the ORB would show.
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const element = () => ({
  value: "", checked: true, paused: true, dataset: {}, classList: { add() {}, remove() {} },
  append() {}, prepend() {}, replaceWith() {}, addEventListener() {}, getContext: () => ({}),
  get firstElementChild() { return element(); },
  play() { this.paused = false; return Promise.resolve(); },
  pause() { this.paused = true; },
});
const elements = {};
const calls = [];
const pending = {}; // requests the test answers when it chooses
let running = false;
const reply = (body) => ({ ok: true, json: async () => body, blob: async () => ({}) });
const page = vm.createContext({
  document: { getElementById: (id) => (elements[id] ??= element()), createElement: element, querySelector: () => null },
  localStorage: { getItem: () => null, setItem() {} },
  crypto: { randomUUID: () => "id" }, URL: { createObjectURL: () => "blob:x" }, Image: function () {},
  matchMedia: () => ({ matches: false }), addEventListener() {}, requestAnimationFrame() {},
  setTimeout, setInterval, clearInterval, console,
  fetch(url) {
    calls.push(url);
    if (url === "/api/reasoning") return Promise.resolve(reply({ running }));
    if (url === "/api/voices") return Promise.resolve(reply([]));
    return new Promise((resolve) => (pending[url.split("?")[0]] = (body) => resolve(reply(body))));
  },
});
for (const file of ["common.js", "user.js", "orb.js"])
  vm.runInContext(fs.readFileSync(path.join(__dirname, "static", file), "utf8"), page, { filename: file });

const run = (code) => vm.runInContext(code, page);
const mode = () => run("orbMode()");
const wait = (ms = 600) => new Promise((done) => setTimeout(done, ms));
const question = { trace_id: "t", ask: {}, transcription: { corrected: "x" } };
const sentence = { trace_id: "t", transcription: { corrected: "Is this truck reliable?" } };

(async () => {
  assert.equal(mode(), "idle");

  run("hear({}, 'dictate')"); // waiting on Whisper
  await wait();
  assert.equal(mode(), "idle", "thinking while waiting on Whisper");
  pending["/api/listen"]({ transcription: { corrected: "hi" } });

  let done = run("respond")(sentence); // waiting on the server, her reasoning not running
  await wait();
  assert.equal(mode(), "idle", "thinking while nothing in her is");
  pending["/api/respond"]({ answered: false, message: "not connected" });
  await done;
  assert.equal(mode(), "idle");
  assert.ok(!calls.includes("/api/speak"), "spoke without a verdict or a question");

  done = run("respond")(sentence);
  running = true;
  await wait();
  assert.equal(mode(), "think", "not thinking while her stages run");
  running = false;
  await wait();
  assert.equal(mode(), "idle");
  running = true; // a late report must not restart it after the reply is in
  pending["/api/respond"]({ answered: false, message: "not connected" });
  await done;
  await wait();
  assert.equal(mode(), "idle");
  running = false;

  for (const [name, start] of [["question", () => run("respond")(question)], ["verdict", () => run("respond")(sentence)]]) {
    done = start();
    if (name === "verdict") pending["/api/respond"]({ answered: true, text: "Her verdict.", trace_id: "v" });
    await wait(50);
    assert.equal(mode(), "idle", `${name}: thinking while waiting on Voice Studio`);
    pending["/api/speak"]({});
    await done;
    assert.equal(mode(), "speak", `${name}: not speaking`);
    run("playing.pause()");
    assert.equal(mode(), "idle");
  }
  console.log("ORB shows only what is happening");
  process.exit(0);
})().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
