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
  let view = location.hash.slice(1) || "home";
  if (view === "solve" && !question) view = "problems";
  if (!["home", "problems", "solve", "ask"].includes(view)) view = "home";
  for (const id of ["home", "problems", "solve", "ask"]) $(id).hidden = id !== view;
  const section = view === "solve" ? "problems" : view;
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.dataset.view === section) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}
window.addEventListener("hashchange", showView);

$("theme").onclick = () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  store.set("theme", root.dataset.theme);
};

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
      el("summary", { textContent: `See the ${message.sources.length} notes behind this answer` }),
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
  if (!box.scrollHeight) return; // not visible yet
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
let difficulty = ""; // chosen filter, "" for all
const DIFFICULTY_COLOURS = { easy: "green", medium: "yellow", hard: "red" };
const capital = (text) => text[0].toUpperCase() + text.slice(1);

const iconBox = (topic) => el("span", { className: `icon-box ${topicColour(topic)}`, innerHTML: topicIcon(topic) });
const badge = (text, colour) => el("span", { className: `badge ${colour}`, textContent: text });

function setBar(bar, done, total) { bar.style.width = `${total ? (100 * done) / total : 0}%`; }

function renderHome() {
  $("topics").replaceChildren(...TOPIC_GROUPS.map((group) => el("section", { className: `group ${group.colour}` },
    el("h2", { textContent: group.name }),
    el("ul", { className: "tiles" }, ...group.topics.map((topic) => {
      const all = exercises.filter((e) => e.topics.includes(topic));
      const done = all.filter((e) => solved.has(e.title)).length;
      const bar = el("i");
      setBar(bar, done, all.length);
      return el("li", {}, el("button", { type: "button", onclick: () => showTopic(topic) },
        iconBox(topic), el("strong", { textContent: topic }),
        el("small", { textContent: done ? `${done} of ${all.length} solved` : `${all.length} problems` }),
        el("div", { className: "meter" }, bar)));
    })))));
  $("continue").hidden = !question;
  if (question) {
    const topic = question.topic;
    $("continue").replaceChildren(iconBox(topic),
      el("span", {}, el("small", { textContent: "Continue where you stopped" }), el("strong", { textContent: question.title })),
      el("em", { textContent: "Open" }));
  }
}
$("continue").onclick = () => { location.hash = "#solve"; };

function showTopic(topic) {
  $("search").value = "";
  $("topic").value = topic;
  difficulty = "";
  renderList();
  location.hash = "#problems";
  $("problems").scrollTop = 0;
}

function renderList() {
  const text = $("search").value.trim().toLowerCase();
  const topic = $("topic").value;
  const shown = exercises.filter((e) =>
    e.title.toLowerCase().includes(text) &&
    (topic === "Any topic" || e.topics.includes(topic)) &&
    (!difficulty || e.difficulty === difficulty));
  $("rows").replaceChildren(...shown.map((e) => el("li", {},
    el("button", { type: "button", onclick: () => openProblem({ title: e.title }) },
      iconBox(e.topics[0]),
      el("span", {}, el("strong", { textContent: e.title }), el("small", { textContent: e.topics.join(", ") })),
      badge(capital(e.difficulty), DIFFICULTY_COLOURS[e.difficulty]),
      el("em", { textContent: solved.has(e.title) ? "Solved" : "" })))));
  $("difficulty").replaceChildren(...["", "easy", "medium", "hard"].map((value) => {
    const button = el("button", { type: "button", textContent: value ? capital(value) : "All" });
    button.setAttribute("aria-pressed", String(value === difficulty));
    button.onclick = () => { difficulty = value; renderList(); };
    return button;
  }));
  $("no-rows").hidden = shown.length > 0;
  const done = exercises.filter((e) => solved.has(e.title)).length;
  $("progress").textContent = `${done} of ${exercises.length} solved`;
  setBar($("progress-bar"), done, exercises.length);
}
$("filters").oninput = renderList;
$("filters").onsubmit = (event) => event.preventDefault();

/* The search box on the home page finds problems and asks questions. */
function ask(text) {
  if (!text.trim() || answering) return;
  $("finder-input").value = "";
  $("finder-list").hidden = true;
  openChat(null);
  location.hash = "#ask";
  send(text);
}
function renderFinder() {
  const text = $("finder-input").value.trim();
  const words = text.toLowerCase().split(/\s+/);
  const found = exercises.filter((e) => {
    const all = `${e.title} ${e.topics.join(" ")}`.toLowerCase();
    return words.every((word) => all.includes(word));
  }).slice(0, 5);
  const option = (label, note, onclick) => el("li", {}, el("button", { type: "button", onclick },
    el("b", { textContent: label }), el("span", { textContent: note })));
  $("finder-list").hidden = !text;
  $("finder-list").replaceChildren(
    ...found.map((e) => option(e.title, capital(e.difficulty), () => {
      $("finder-input").value = "";
      $("finder-list").hidden = true;
      openProblem({ title: e.title });
    })),
    option(text, "Ask this", () => ask(text)));
}
$("finder-input").oninput = renderFinder;
$("finder").onsubmit = (event) => { event.preventDefault(); ask($("finder-input").value); };
$("finder").onkeydown = (event) => {
  if (event.key === "Escape") $("finder-list").hidden = true;
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  if (!step) return;
  event.preventDefault();
  const stops = [$("finder-input"), ...$("finder-list").querySelectorAll("button")];
  stops[(stops.indexOf(document.activeElement) + step + stops.length) % stops.length].focus();
};
document.addEventListener("click", (event) => { if (!$("finder").contains(event.target)) $("finder-list").hidden = true; });

async function openProblem(request) {
  showError("list-error", "");
  try {
    question = await api("api/practice/new", request);
    renderQuestion();
    renderHome();
    location.hash = "#solve";
    $("code").focus();
  } catch (error) {
    location.hash = "#problems";
    showError("list-error", error.message);
  }
}
$("generate").onclick = () => busy($("generate"), "Writing it, please wait", "list-error", () =>
  openProblem({ topic: $("topic").value, difficulty: difficulty || "easy", ai: true }));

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
  $("q-tags").replaceChildren(badge(capital(question.difficulty), DIFFICULTY_COLOURS[question.difficulty]), badge(question.topic, topicColour(question.topic)));
  $("q-title").textContent = question.title;
  $("q-statement").textContent = question.statement;
  $("q-rubric").replaceChildren(...question.rubric.map((item) => el("li", { textContent: item })));
  $("q-examples").replaceChildren(...question.examples.map((item, i) =>
    el("section", { className: "example" }, el("h2", { textContent: `Example ${i + 1}` }),
      ...caseView(item, ["returns", item.expected]))));
  $("hints").replaceChildren();
  $("results").replaceChildren(el("p", { className: "quiet", textContent: "Your test results appear here after you run your code." }));
  showError("solve-error", "");
  setCode(store.get(codeKey()) || starter());
}

$("hint").onclick = () => busy($("hint"), "Writing a hint", "solve-error", async () => {
  const asked = question;
  const { text } = await api("api/practice/hint", {});
  if (asked === question) $("hints").append(el("div", { className: "hint body", innerHTML: markdown(text) }));
});

$("reset").onclick = () => { if (confirm("Delete your code for this problem?")) setCode(starter()); };

/* The next unsolved problem, starting after the current one. */
function nextProblem() {
  const at = exercises.findIndex((e) => e.title === question.title);
  return [...exercises.slice(at + 1), ...exercises.slice(0, at + 1)]
    .find((e) => !solved.has(e.title) && e.title !== question.title);
}

function renderResults(graded) {
  const results = graded.results || [];
  const passed = results.filter((item) => item.passed).length;
  const correct = graded.verdict === "CORRECT";
  const banner = el("div", { className: `verdict ${correct ? "green" : graded.verdict === "PARTIAL" ? "yellow" : "red"}` },
    el("h2", { textContent: graded.error ? "Your code did not run"
      : correct ? `Solved. All ${results.length} tests passed` : `${passed} of ${results.length} tests passed` }));
  const next = correct && nextProblem();
  if (next) banner.append(el("button", { className: "primary", textContent: `Next: ${next.title}`, onclick: () => openProblem({ title: next.title }) }));
  $("results").replaceChildren(banner);
  if (graded.error) $("results").append(el("p", { className: "error mono", textContent: graded.error }));
  results.forEach((item, i) => $("results").append(el("details", { className: item.passed ? "pass" : "fail", open: !item.passed },
    el("summary", {}, badge(item.passed ? "Passed" : "Failed", item.passed ? "green" : "red"), `Test ${i + 1}`),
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
      renderHome();
    }
    const note = el("div", { className: "working", textContent: "Writing feedback" });
    $("results").querySelector(".verdict").after(note);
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
  $("starters").append(...STARTERS.map((text) => el("button", { type: "button", textContent: text, onclick: () => ask(text) })));
  pollStatus();
  renderChatList();
  try {
    const state = await api("api/state");
    const options = (items) => items.map((item) => el("option", { value: item, textContent: item }));
    $("topic").append(...options(state.topics));
    exercises = state.exercises;
    renderList();
    chats = state.chats;
    renderChatList();
    question = state.question;
    if (question) renderQuestion();
    renderHome();
  } catch (error) { showError("list-error", error.message); }
  showView();
}
start();
