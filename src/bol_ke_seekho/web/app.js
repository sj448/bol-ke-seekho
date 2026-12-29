// $("chat") is short for "find the element with id="chat" in index.html"
const $ = (id) => document.getElementById(id);

let session = null;    // {scenario, history}: the server keeps nothing, so we do
let lastLine = "";     // Kannada text that "Hear again" speaks
let recorder = null;   // the microphone recorder, while you are talking
let holding = false;   // is the talk button held down right now?
let busy = false;      // are we waiting for the server?
let audioContext = null; // lets us measure how loud the voice is, for the mouth
let currentAudio = null; // the clip being spoken now
let celebrated = false; // celebrate only the first time the goal is met

const CAPTIONS = { idle: "Your turn", listening: "Listening...", thinking: "Thinking...", talking: "Speaking..." };

// state: idle, listening, thinking or talking. The animation is in style.css.
function setState(state) {
  $("stage").dataset.state = state;
  $("caption").textContent = CAPTIONS[state];
}

// Browsers only allow audio processing to start from a click
function unlockAudio() {
  if (!window.AudioContext) return;
  audioContext ||= new AudioContext();
  audioContext.resume();
}

// Send a request and return the JSON answer. Throws if something went wrong.
async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    // Our server explains most errors in "detail"
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : `The server answered HTTP ${response.status}`;
    throw new Error(detail);
  }
  return response.json();
}

// POST a JavaScript object as JSON
function postJson(path, data) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

// Run one slow job: show a message, block other clicks, report errors
async function run(message, job) {
  if (busy) return;
  busy = true;
  setButtons(true);
  $("status").textContent = message;
  setState("thinking");
  try {
    await job();
    $("status").textContent = "";
  } catch (error) {
    console.error(error);
    $("status").textContent = `${error.message}. Please try again.`;
  } finally {
    busy = false;
    setButtons(false);
    if ($("stage").dataset.state === "thinking") setState("idle");
  }
}

function setButtons(disabled) {
  for (const button of document.querySelectorAll("button")) button.disabled = disabled;
}

// Speak the latest line
function playAudio() {
  stopAudio();
  // ?t= makes each address different, so the browser never replays an old clip
  const audio = new Audio(`/api/audio?text=${encodeURIComponent(lastLine)}&t=${Date.now()}`);
  currentAudio = audio;

  let analyser = null;
  if (audioContext && audioContext.state === "running") {
    analyser = audioContext.createAnalyser();
    analyser.fftSize = 512;
    audioContext.createMediaElementSource(audio).connect(analyser);
    analyser.connect(audioContext.destination);
  }

  audio.onplaying = () => {
    setState("talking");
    moveMouth(audio, analyser);
  };
  audio.onended = audio.onerror = () => {
    if (currentAudio === audio) setState("idle");
  };
  audio.play().catch((error) => {
    console.error(error);
    if (currentAudio === audio) $("status").textContent = "Could not play the audio.";
  });
}

function stopAudio() {
  if (!currentAudio) return;
  currentAudio.pause();
  currentAudio = null;
  setState("idle");
}

// Open the mouth more when the voice is louder, once per screen frame
function moveMouth(audio, analyser) {
  const samples = new Uint8Array(analyser ? analyser.fftSize : 0);
  const frame = () => {
    if (currentAudio !== audio || audio.paused || audio.ended) return;
    let open = 0.55 + 0.45 * Math.sin(Date.now() / 70); // used if we can't measure
    if (analyser) {
      analyser.getByteTimeDomainData(samples);
      let sum = 0;
      for (const sample of samples) sum += ((sample - 128) / 128) ** 2;
      open = Math.min(1, Math.sqrt(sum / samples.length) * 6);
    }
    $("stage").style.setProperty("--mouth", Math.max(0.12, open).toFixed(2));
    requestAnimationFrame(frame);
  };
  frame();
}

// Make an element with some text in it. textContent never runs text as HTML.
function make(tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

// A few 🎉 float up gently, then remove themselves
function celebrate() {
  for (const [i, left] of [18, 34, 50, 66, 82].entries()) {
    const piece = make("span", "🎉");
    piece.className = "confetti";
    piece.setAttribute("aria-hidden", "true");
    piece.style.left = `${left}vw`;
    piece.style.animationDelay = `${(i % 2) * 0.25}s`;
    document.body.append(piece);
    setTimeout(() => piece.remove(), 2800);
  }
}

// line is {kannada, romanized, english}. Anything missing is skipped.
// kind picks the bubble style: "them", "you", "hint" or "notice"
function addMessage(who, line, kind) {
  const item = document.createElement("li");
  item.className = kind;
  item.append(make("strong", who));
  for (const name of ["kannada", "romanized", "english"]) {
    if (!line[name]) continue;
    const row = make("div", line[name]);
    row.className = name;
    item.append(row);
  }
  $("messages").append(item);
  $("messages").scrollTop = $("messages").scrollHeight; // show the newest
}

async function startSession() {
  const text = $("scenario").value.trim();
  if (!text) {
    $("status").textContent = "Type a situation or tap an example first.";
    return;
  }
  unlockAudio(); // must happen during the click, before any waiting
  await run("Setting the scene...", async () => {
    const data = await postJson("/api/sessions", { text });
    session = data;
    lastLine = data.scenario.opening.kannada;
    $("setup").hidden = true;
    $("chat").hidden = false;
    $("goal").textContent = `Your goal: ${data.scenario.goal}`;
    addMessage("Them", data.scenario.opening, "them");
    playAudio();
  });
}

async function startRecording() {
  if (busy || recorder) return;
  holding = true;
  stopAudio(); // so the microphone doesn't hear the character
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (error) {
    console.error(error);
    $("status").textContent = "Allow microphone access to talk.";
    return;
  }
  // The button may have been released while the browser asked for permission
  if (!holding || recorder) {
    stream.getTracks().forEach((track) => track.stop());
    return;
  }

  const chunks = [];
  const startedAt = Date.now();
  const current = new MediaRecorder(stream);
  current.ondataavailable = (event) => chunks.push(event.data);
  current.onstop = () => {
    stream.getTracks().forEach((track) => track.stop()); // turns the mic light off
    recorder = null;
    $("talk").textContent = "Hold to talk";
    setState("idle");
    if (Date.now() - startedAt < 500 || !chunks.some((chunk) => chunk.size > 0)) {
      $("status").textContent = "Keep holding the button while you speak.";
      return;
    }
    sendTurn(new Blob(chunks, { type: current.mimeType }));
  };
  recorder = current;
  current.start();
  $("talk").textContent = "Listening... release to send";
  setState("listening");
  $("status").textContent = "";

  // Sarvam accepts at most 30 seconds
  setTimeout(() => {
    if (current.state === "recording") current.stop();
  }, 28000);
}

function stopRecording() {
  holding = false;
  if (recorder && recorder.state === "recording") recorder.stop();
}

async function sendTurn(blob) {
  await run("Thinking...", async () => {
    const form = new FormData();
    form.append("audio", blob, "turn"); // "audio" and "state" match take_turn in app.py
    form.append("state", JSON.stringify(session));
    // No Content-Type header here: the browser sets it for FormData
    const data = await api("/api/turns", { method: "POST", body: form });
    session.history = data.history;
    lastLine = data.reply.kannada;
    addMessage("You", { kannada: data.heard }, "you");
    addMessage("Them", data.reply, "them");
    // The character's face shows how the scene is going
    const { goal_met, ended } = data.reply;
    $("stage").dataset.mood = goal_met ? "happy" : ended ? "sad" : "neutral";
    if (goal_met && !celebrated) {
      celebrated = true;
      addMessage("🎉 You reached your goal!", {}, "notice");
      celebrate();
    } else if (ended && !goal_met) addMessage("The conversation is over.", {}, "notice");
    playAudio();
  });
}

async function askHelp(event) {
  event.preventDefault(); // stops the form from reloading the page
  const text = $("help-text").value.trim();
  if (!text) return;
  await run("Finding the phrase...", async () => {
    const line = await postJson("/api/help", { scenario: session.scenario, text });
    lastLine = line.kannada;
    addMessage("Try saying", line, "hint");
    $("help-text").value = "";
    playAudio();
  });
}

async function endSession() {
  await run("Writing your report...", async () => {
    const report = await postJson("/api/report", session);
    stopAudio();
    showReport(report);
  });
}

function showReport(report) {
  const box = $("report");
  box.replaceChildren(make("h2", report.goal_met ? "Goal met!" : "Goal not met yet"));
  for (const mistake of report.mistakes) {
    box.append(
      make("p", `You said: ${mistake.said}`),
      make("p", `Better: ${mistake.better.kannada} (${mistake.better.romanized}): ${mistake.better.english}`),
      make("p", mistake.why),
      document.createElement("hr"),
    );
  }
  const again = make("button", "Practise again");
  again.onclick = () => location.reload();
  box.append(again);
  $("chat").hidden = true;
  box.hidden = false;
}

// Highlight the chosen example, so it is clear what Start will use
function markExample(chosen) {
  for (const b of $("examples").children) b.setAttribute("aria-pressed", b === chosen);
}
for (const b of $("examples").children) {
  b.onclick = () => {
    $("scenario").value = b.textContent;
    markExample(b);
  };
}
$("scenario").oninput = () => markExample(null);
$("start").onclick = startSession;
$("talk").onpointerdown = startRecording;
$("talk").onpointerup = stopRecording;
$("talk").onpointerleave = stopRecording;
$("talk").onpointercancel = stopRecording;
$("help").onsubmit = askHelp;
$("end").onclick = endSession;
$("replay").onclick = () => {
  unlockAudio();
  playAudio();
};
$("show-english").onchange = (event) => {
  $("messages").classList.toggle("hide-english", !event.target.checked);
};
