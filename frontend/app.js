"use strict";
const $ = (id) => document.getElementById(id);

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function api(path, body) {
  let response;
  try {
    response = await fetch(path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("The app is not responding. Check that it is still running.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status}).`);
  return data;
}

/* Browser storage can be disabled; the app works without it. */
const store = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* ignore */ } },
};

/* ---------------------------------------------------------- navigation */
function showView() {
  const view = location.hash === "#practice" ? "practice" : "ask";
  for (const id of ["ask", "practice"]) $(id).hidden = id !== view;
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.dataset.view === view) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}
window.addEventListener("hashchange", showView);

/* -------------------------------------------------------------- status */
async function pollStatus() {
  let waiting = true;
  try {
    const status = await api("api/status");
    waiting = !(status.notes.ready && status.model.ready);
    $("status").replaceChildren(...[status.notes, status.model].map((item) =>
      el("li", { className: item.ready ? "ready" : "waiting", textContent: item.text })));
  } catch (error) {
    $("status").replaceChildren(el("li", { className: "waiting", textContent: error.message }));
  }
  setTimeout(pollStatus, waiting ? 2000 : 20000);
}

/* ---------------------------------------------------------------- chat */
const STARTERS = [
  "When should I use a hash map instead of sorting?",
  "Explain BFS and DFS with a small example",
  "How does an AVL tree rebalance itself?",
  "How do I recognise a dynamic programming problem?",
];
let chats = [];
let current = null; // null is a new, unsent chat
let answering = null; // AbortController while an answer is streaming
let attached = [];

function renderChatList() {
  const items = [...chats].reverse().map((chat) => {
    const open = el("button", { className: "chat-link", textContent: chat.title, title: chat.title });
    if (chat === current) open.setAttribute("aria-current", "true");
    open.onclick = () => { openChat(chat); location.hash = "#ask"; };
    const remove = el("button", { className: "chat-remove", textContent: "×", title: "Delete chat" });
    remove.setAttribute("aria-label", `Delete chat: ${chat.title}`);
    remove.onclick = async () => {
      if (!confirm(`Delete “${chat.title}”? This cannot be undone.`)) return;
      try {
        await fetch(`api/chats/${chat.id}`, { method: "DELETE" });
        chats = chats.filter((c) => c !== chat);
        if (chat === current) openChat(null);
        renderChatList();
      } catch { alert("The chat could not be deleted. Check that the app is still running."); }
    };
    return el("li", {}, open, remove);
  });
  $("chat-list").replaceChildren(...(items.length ? items
    : [el("li", { className: "none", textContent: "Your chats appear here." })]));
}

function renderMessage(message) {
  const body = el("div", { className: "body" });
  const node = el("article", { className: `message ${message.role}` }, body);
  if (message.role === "user") {
    body.textContent = message.content;
    if (message.files?.length) node.append(el("p", { className: "sources", textContent: `Attached: ${message.files.join(", ")}` }));
    return node;
  }
  body.innerHTML = markdown(message.content); // markdown() escapes everything
  if (message.status) node.append(el("p", { className: "working", textContent: message.status }));
  if (message.error) node.append(el("p", { className: "error", textContent: `No answer: ${message.error}` }));
  if (message.sources?.length && !message.status) {
    node.append(el("details", { className: "passages" },
      el("summary", { textContent: `Read the ${message.sources.length} note passages behind this answer` }),
      ...message.sources.map((s) => el("figure", {},
        el("figcaption", { textContent: s.file.split("/").pop() }), el("blockquote", { textContent: s.text })))));
  }
  return node;
}

function openChat(chat) {
  answering?.abort();
  current = chat;
  $("welcome").hidden = Boolean(chat);
  $("messages").replaceChildren(...(chat ? chat.messages.map(renderMessage) : []));
  $("thread").scrollTop = $("thread").scrollHeight;
  renderChatList();
}

function renderFiles() {
  $("files").replaceChildren(...attached.map((file) => {
    const remove = el("button", { type: "button", textContent: "×", title: "Remove" });
    remove.setAttribute("aria-label", `Remove ${file.name}`);
    remove.onclick = () => { attached = attached.filter((f) => f !== file); renderFiles(); };
    return el("li", {}, file.name, remove);
  }));
}

function fitComposer() {
  const box = $("message");
  box.style.height = "auto";
  box.style.height = `${Math.min(box.scrollHeight, 180)}px`;
}

async function send(text) {
  text = text.trim();
  if (!text || answering) return;
  const control = answering = new AbortController();
  const form = new FormData();
  form.append("message", text);
  form.append("chat_id", current?.id || "");
  attached.forEach((file) => form.append("files", file));

  let chat = current || { id: "", title: text, messages: [] };
  const answer = { role: "assistant", content: "", status: "Thinking", sources: [] };
  chat.messages.push({ role: "user", content: text, files: attached.map((f) => f.name) }, answer);
  current = chat;
  $("welcome").hidden = true;
  $("messages").replaceChildren(...chat.messages.map(renderMessage));
  $("message").value = "";
  attached = [];
  renderFiles();
  fitComposer();
  $("send").textContent = "Stop";

  const thread = $("thread");
  thread.scrollTop = thread.scrollHeight;
  let queued = false;
  const redraw = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      if (current !== chat) return;
      const follow = thread.scrollHeight - thread.scrollTop - thread.clientHeight < 80;
      $("messages").lastElementChild.replaceWith(renderMessage(answer));
      if (follow) thread.scrollTop = thread.scrollHeight;
    });
  };
  const handle = (event) => {
    if (event.type === "chat") {
      if (!chat.id) { Object.assign(chat, { id: event.id, title: event.title }); chats.push(chat); }
      renderChatList();
    } else if (event.type === "status") answer.status = event.text;
    else if (event.type === "sources") answer.sources = event.sources;
    else if (event.type === "delta") answer.content += event.text;
    else if (event.type === "error") answer.error = event.text;
    redraw();
  };

  try {
    const response = await fetch("api/chat", { method: "POST", body: form, signal: control.signal });
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error || `Request failed (${response.status}).`);
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const lines = (buffer + value).split("\n");
      buffer = lines.pop();
      lines.filter(Boolean).forEach((line) => handle(JSON.parse(line)));
    }
    if (!answer.content && !answer.error) answer.error = "The model returned nothing. Try asking again.";
  } catch (error) {
    if (error.name === "AbortError") { if (!answer.content) answer.content = "*Stopped.*"; }
    else answer.error = error instanceof TypeError ? "The app stopped responding. Check that it is still running." : error.message;
  } finally {
    answer.status = "";
    if (answering === control) { answering = null; $("send").textContent = "Send"; }
    redraw();
  }
}

$("composer").onsubmit = (event) => {
  event.preventDefault();
  if (answering) answering.abort();
  else send($("message").value);
};
$("message").onkeydown = (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); send($("message").value); }
};
$("message").oninput = fitComposer;
$("new-chat").onclick = () => { openChat(null); location.hash = "#ask"; $("message").focus(); };
$("file-input").onchange = (event) => {
  attached = [...attached, ...event.target.files].slice(0, 5);
  event.target.value = "";
  renderFiles();
};

/* ------------------------------------------------------------ practice */
let question = null;

function showValue(value, kind) {
  if (kind === "tree" && Array.isArray(value) && value.length <= 31) return drawTree(value);
  if (kind === "linked_list" && Array.isArray(value) && value.length <= 31) return drawList(value);
  return el("code", { textContent: JSON.stringify(value) });
}

function caseInputs(item) {
  return item.input.map((value, i) => el("div", { className: "param" },
    el("span", { className: "name", textContent: question.param_names[i] }), showValue(value, question.param_types[i])));
}

function outcome(label, value) {
  // A failed test returns its error as text even when a tree or list is expected.
  const kind = Array.isArray(value) ? question.return_type : "value";
  return el("div", { className: "param" }, el("span", { className: "name", textContent: label }), showValue(value, kind));
}

function starter() { return `${question.signature}\n    # Write your solution here\n    pass\n`; }

function setCode(text) { $("code").value = text; paintCode(); }

/* Solved built-in exercises are remembered in this browser. */
let exercises = [];
const solved = new Set(JSON.parse(store.get("solved") || "[]"));
function markSolved() {
  if (!question.topics.length) return;
  solved.add(question.title);
  store.set("solved", JSON.stringify([...solved]));
  renderTopics();
}

function renderTopics() {
  const topics = [...new Set(exercises.flatMap((e) => e.topics))];
  $("topics").replaceChildren(...topics.map((topic) => {
    const all = exercises.filter((e) => e.topics.includes(topic));
    const done = all.filter((e) => solved.has(e.title)).length;
    const meter = el("span", { className: "meter" }, ...all.map((_, i) => el("i", { className: i < done ? "on" : "" })));
    const button = el("button", { type: "button" }, el("strong", { textContent: topic }), meter,
      el("span", { className: "count", textContent: `${done} of ${all.length} solved` }));
    button.onclick = () => { $("topic").value = topic; $("source").value = ""; $("picker").requestSubmit(); };
    return el("li", {}, button);
  }));
}

function showTopics(show) {
  $("practice-empty").hidden = !show;
  $("workspace").hidden = show;
  $("all-topics").hidden = show;
}
$("all-topics").onclick = () => showTopics(true);

function renderQuestion() {
  showTopics(!question);
  if (!question) return;
  $("q-meta").textContent = `${question.topic}, ${question.difficulty}`;
  $("q-title").textContent = question.title;
  $("q-statement").textContent = question.statement;
  $("q-rubric").replaceChildren(...question.rubric.map((item) => el("li", { textContent: item })));
  $("q-examples").replaceChildren(...question.examples.map((item) =>
    el("div", { className: "example" }, ...caseInputs(item), outcome("returns", item.expected))));
  $("hints").replaceChildren();
  $("results").replaceChildren();
}

function showPracticeError(message) {
  $("practice-error").textContent = message || "";
  $("practice-error").hidden = !message;
}

async function busy(button, label, action) {
  const original = button.textContent;
  button.disabled = true;
  button.textContent = label;
  showPracticeError("");
  try { await action(); }
  catch (error) { showPracticeError(error.message); }
  finally { button.disabled = false; button.textContent = original; }
}

$("picker").onsubmit = (event) => {
  event.preventDefault();
  const ai = $("source").value === "ai";
  busy($("new-question"), ai ? "Writing and checking" : "Loading", async () => {
    question = await api("api/practice/new", { topic: $("topic").value, difficulty: $("difficulty").value, ai });
    renderQuestion();
    setCode(starter());
    $("code").focus();
  });
};

$("hint").onclick = () => busy($("hint"), "Thinking of a hint", async () => {
  const asked = question;
  const { text } = await api("api/practice/hint", {});
  if (asked === question) $("hints").append(el("div", { className: "hint", innerHTML: markdown(text) }));
});

$("reset").onclick = () => { if (confirm("Replace your code with the starting code?")) setCode(starter()); };

const VERDICTS = {
  CORRECT: "Correct. Every test passed.",
  PARTIAL: "Not yet. Some tests passed.",
  INCORRECT: "Not yet. No tests passed.",
};

function renderResults(graded) {
  const box = $("results");
  const heading = el("h2", { className: graded.verdict.toLowerCase(), textContent: graded.error ? "Your code did not run." : VERDICTS[graded.verdict] });
  box.replaceChildren(heading);
  if (graded.error) box.append(el("p", { className: "error mono", textContent: graded.error }));
  (graded.results || []).forEach((item, i) => {
    const details = el("details", { className: item.passed ? "pass" : "fail" },
      el("summary", {}, el("span", { className: "mark", textContent: item.passed ? "Pass" : "Fail" }), `Test ${i + 1}`),
      el("div", { className: "example" }, ...caseInputs(item), outcome("expected", item.expected), outcome("you returned", item.actual)));
    details.open = !item.passed;
    box.append(details);
  });
}

function run() {
  if (!question || $("run").disabled) return;
  busy($("run"), "Running", async () => {
    const asked = question;
    const graded = await api("api/practice/submit", { code: $("code").value });
    renderResults(graded);
    if (graded.verdict === "CORRECT") markSolved();
    const note = el("div", { className: "feedback working", textContent: "Coach is reading your code" });
    $("results").querySelector("h2").after(note);
    // Not awaited: the learner can edit and run again meanwhile.
    api("api/practice/feedback", {})
      .then(({ text }) => { if (asked === question) { note.className = "feedback"; note.innerHTML = markdown(text); } })
      .catch((error) => { note.className = "feedback"; note.textContent = error.message; });
  });
}
$("run").onclick = run;

/* -------------------------------------------------------------- editor */
const code = $("code");
let tabLeaves = false;

function paintCode() {
  $("highlight").innerHTML = `${highlight(code.value)}\n`; // highlight() escapes everything
  $("lines").textContent = code.value.split("\n").map((_, i) => i + 1).join("\n");
  if (question) store.set("code", JSON.stringify({ title: question.title, code: code.value }));
  syncScroll();
}
function syncScroll() {
  $("highlight").scrollTop = code.scrollTop;
  $("highlight").scrollLeft = code.scrollLeft;
  $("lines").scrollTop = code.scrollTop;
}
// execCommand keeps the browser's undo history working.
const insert = (text) => document.execCommand("insertText", false, text);

code.oninput = paintCode;
code.onscroll = syncScroll;
code.onkeydown = (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) { event.preventDefault(); run(); return; }
  if (event.key === "Escape") { tabLeaves = true; return; }
  if (event.key === "Tab" && !tabLeaves && !event.shiftKey) { event.preventDefault(); insert("    "); return; }
  if (event.key !== "Tab" && event.key !== "Shift") tabLeaves = false;
  const line = code.value.slice(0, code.selectionStart).split("\n").pop();
  if (event.key === "Enter" && !event.isComposing) {
    event.preventDefault();
    insert(`\n${line.match(/^\s*/)[0]}${/:\s*(#.*)?$/.test(line) ? "    " : ""}`);
  } else if (event.key === "Backspace" && code.selectionStart === code.selectionEnd && /^( {4})+$/.test(line)) {
    event.preventDefault();
    code.setSelectionRange(code.selectionStart - 4, code.selectionStart);
    document.execCommand("delete");
  }
};

/* --------------------------------------------------------------- start */
async function start() {
  $("welcome-tree").append(drawTree([8, 4, 12, 2, 6, 10, 14, 1, 3, 5, 7]));
  $("starters").append(...STARTERS.map((text) => el("button", { type: "button", textContent: text, onclick: () => send(text) })));
  showView();
  pollStatus();
  renderChatList();
  try {
    const state = await api("api/state");
    const options = (items) => items.map((item) => el("option", { value: item, textContent: item }));
    $("topic").append(...options(state.topics));
    $("difficulty").append(...options(state.difficulties));
    exercises = state.exercises;
    renderTopics();
    chats = state.chats;
    renderChatList();
    question = state.question;
    renderQuestion();
    if (question) {
      let saved = {};
      try { saved = JSON.parse(store.get("code")) || {}; } catch { /* ignore */ }
      setCode(saved.title === question.title ? saved.code : starter());
      $("topic").value = question.topic;
      $("difficulty").value = question.difficulty;
    }
  } catch (error) { showPracticeError(error.message); }
}
start();
