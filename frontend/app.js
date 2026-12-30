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
  let view = location.hash.slice(1);
  if (view === "solve" && !question) view = "problems";
  if (!["problems", "solve", "ask"].includes(view)) view = "problems";
  for (const id of ["problems", "solve", "ask"]) $(id).hidden = id !== view;
  const section = view === "solve" ? "problems" : view;
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.dataset.view === section) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}
window.addEventListener("hashchange", showView);

/* -------------------------------------------------------------- status */
async function pollStatus() {
  let waiting = true;
  try {
    const { notes, model } = await api("api/status");
    waiting = !(notes.ready && model.ready);
    $("status").textContent = waiting
      ? [notes, model].filter((item) => !item.ready).map((item) => item.text).join(". ")
      : model.name;
  } catch (error) { $("status").textContent = error.message; }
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
      if (!confirm(`Delete "${chat.title}"?`)) return;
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
    : [el("li", { className: "quiet", textContent: "No chats yet." })]));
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
      el("summary", { textContent: `Notes used (${message.sources.length})` }),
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

/* ------------------------------------------------------------ problems */
let exercises = [];
let question = null;
const solved = new Set(JSON.parse(store.get("solved") || "[]")); // titles, in this browser

function renderList() {
  const text = $("search").value.trim().toLowerCase();
  const topic = $("topic").value;
  const difficulty = $("difficulty").value;
  const shown = exercises.filter((e) =>
    e.title.toLowerCase().includes(text) &&
    (topic === "Any topic" || e.topics.includes(topic)) &&
    (!difficulty || e.difficulty === difficulty));
  $("rows").replaceChildren(...shown.map((e) => el("tr", {},
    el("td", {}, el("button", { type: "button", textContent: e.title, onclick: () => openProblem({ title: e.title }) })),
    el("td", { textContent: e.topics.join(", ") }),
    el("td", { className: e.difficulty, textContent: e.difficulty }),
    el("td", { className: "done", textContent: solved.has(e.title) ? "Solved" : "" }))));
  $("no-rows").hidden = shown.length > 0;
  $("progress").textContent = `${exercises.filter((e) => solved.has(e.title)).length} of ${exercises.length} solved`;
}
$("filters").oninput = renderList;
$("filters").onsubmit = (event) => event.preventDefault();

async function openProblem(request) {
  showError("list-error", "");
  try {
    question = await api("api/practice/new", request);
    renderQuestion();
    location.hash = "#solve";
    $("code").focus();
  } catch (error) { showError("list-error", error.message); }
}
$("generate").onclick = () => busy($("generate"), "Generating, please wait", "list-error", () =>
  openProblem({ topic: $("topic").value, difficulty: $("difficulty").value || "easy", ai: true }));

function showError(id, message) {
  $(id).textContent = message;
  $(id).hidden = !message;
}

async function busy(button, label, errorId, action) {
  const original = button.textContent;
  button.disabled = true;
  button.textContent = label;
  showError(errorId, "");
  try { await action(); }
  catch (error) { showError(errorId, error.message); }
  finally { button.disabled = false; button.textContent = original; }
}

/* ------------------------------------------------------------- solving */
function showValue(value, kind) {
  if (Array.isArray(value) && value.length <= 31) {
    if (kind === "tree") return drawTree(value);
    if (kind === "linked_list") return drawList(value);
  }
  return el("code", { textContent: JSON.stringify(value) });
}

function param(name, value, kind) {
  const shown = showValue(value, kind);
  return el("div", { className: shown.tagName === "svg" ? "param drawn" : "param" },
    el("span", { className: "name", textContent: name }), shown);
}

function caseView(item, ...outcomes) {
  return [
    ...item.input.map((value, i) => param(question.param_names[i], value, question.param_types[i])),
    // A failed test returns its error as text even when a tree or list is expected.
    ...outcomes.map(([name, value]) => param(name, value, question.return_type)),
  ];
}

const starter = () => `${question.signature}\n    `;
const codeKey = () => `code:${question.title}`;
function setCode(text) { $("code").value = text; paintCode(); }

function renderQuestion() {
  $("q-meta").textContent = `${question.topic}, ${question.difficulty}`;
  $("q-title").textContent = question.title;
  $("q-statement").textContent = question.statement;
  $("q-rubric").replaceChildren(...question.rubric.map((item) => el("li", { textContent: item })));
  $("q-examples").replaceChildren(...question.examples.map((item, i) =>
    el("section", { className: "example" }, el("h2", { textContent: `Example ${i + 1}` }),
      ...caseView(item, ["returns", item.expected]))));
  $("hints").replaceChildren();
  $("results").replaceChildren(el("p", { className: "quiet", textContent: "Run your code to see the test results." }));
  showError("solve-error", "");
  setCode(store.get(codeKey()) || starter());
}

$("hint").onclick = () => busy($("hint"), "Writing a hint", "solve-error", async () => {
  const asked = question;
  const { text } = await api("api/practice/hint", {});
  if (asked === question) $("hints").append(el("div", { className: "hint body", innerHTML: markdown(text) }));
});

$("reset").onclick = () => { if (confirm("Delete your code for this problem?")) setCode(starter()); };

function renderResults(graded) {
  const results = graded.results || [];
  const passed = results.filter((item) => item.passed).length;
  $("results").replaceChildren(el("h2", {
    className: graded.verdict.toLowerCase(),
    textContent: graded.error ? "Error" : `${passed} of ${results.length} tests passed`,
  }));
  if (graded.error) $("results").append(el("p", { className: "error mono", textContent: graded.error }));
  results.forEach((item, i) => $("results").append(el("details", { className: item.passed ? "pass" : "fail", open: !item.passed },
    el("summary", {}, el("span", { className: "mark", textContent: item.passed ? "Passed" : "Failed" }), `Test ${i + 1}`),
    el("div", { className: "example" }, ...caseView(item, ["expected", item.expected], ["returned", item.actual])))));
}

function run() {
  if (!question || $("run").disabled) return;
  busy($("run"), "Running", "solve-error", async () => {
    const asked = question;
    const graded = await api("api/practice/submit", { code: $("code").value });
    renderResults(graded);
    if (graded.verdict === "CORRECT") {
      solved.add(question.title);
      store.set("solved", JSON.stringify([...solved]));
      renderList();
    }
    const note = el("div", { className: "working", textContent: "Writing feedback" });
    $("results").querySelector("h2").after(note);
    // Not awaited: the learner can edit and run again meanwhile.
    api("api/practice/feedback", {})
      .then(({ text }) => { if (asked === question) { note.className = "body"; note.innerHTML = markdown(text); } })
      .catch((error) => { note.className = "quiet"; note.textContent = error.message; });
  });
}
$("run").onclick = run;

/* -------------------------------------------------------------- editor */
const code = $("code");
let tabLeaves = false;

function paintCode() {
  $("highlight").innerHTML = `${highlight(code.value)}\n`; // highlight() escapes everything
  $("lines").textContent = code.value.split("\n").map((_, i) => i + 1).join("\n");
  if (question) store.set(codeKey(), code.value);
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
  $("starters").append(...STARTERS.map((text) =>
    el("li", {}, el("button", { type: "button", textContent: text, onclick: () => send(text) }))));
  pollStatus();
  renderChatList();
  try {
    const state = await api("api/state");
    const options = (items) => items.map((item) => el("option", { value: item, textContent: item }));
    $("topic").append(...options(state.topics));
    $("difficulty").append(...options(state.difficulties));
    exercises = state.exercises;
    renderList();
    chats = state.chats;
    renderChatList();
    question = state.question;
    if (question) renderQuestion();
  } catch (error) { showError("list-error", error.message); }
  showView();
}
start();
