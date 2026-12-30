"use strict";
/* Markdown and Python highlighting. Everything is escaped before any tag is
   added, so text from the model or the learner can never become HTML. */

const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

function inline(text) {
  return escapeHtml(text)
    .split(/(`[^`]+`)/)
    .map((part) => part.startsWith("`") && part.length > 2
      ? `<code>${part.slice(1, -1)}</code>`
      : part.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
            .replace(/(^|[\s(])\*(\S(?:.*?\S)?)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>"))
    .join("");
}

function markdown(source) {
  const lines = source.replace(/\r/g, "").split("\n");
  const out = [];
  const lists = []; // open lists: {tag, indent}
  let paragraph = [];
  const endParagraph = () => {
    if (paragraph.length) out.push(`<p>${paragraph.map(inline).join("<br>")}</p>`);
    paragraph = [];
  };
  const endLists = (indent = -1) => {
    while (lists.length && lists[lists.length - 1].indent > indent) out.push(`</li></${lists.pop().tag}>`);
  };
  const cells = (row) => row.trim().replace(/^\||\|$/g, "").split("|").map((c) => inline(c.trim()));

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    let m;
    if ((m = line.match(/^(\s*)```\s*(\w*)/))) {
      endParagraph();
      const code = [];
      while (++i < lines.length && !/^\s*```/.test(lines[i])) {
        code.push(lines[i].startsWith(m[1]) ? lines[i].slice(m[1].length) : lines[i]);
      }
      const text = code.join("\n");
      if (!m[1]) endLists();
      out.push(`<pre><code>${/^(py|python)$/i.test(m[2]) ? highlight(text) : escapeHtml(text)}</code></pre>`);
    } else if (!line.trim()) {
      endParagraph();
    } else if ((m = line.match(/^(#{1,6})\s+(.*)/))) {
      endParagraph(); endLists();
      const level = Math.min(m[1].length + 1, 4);
      out.push(`<h${level}>${inline(m[2])}</h${level}>`);
    } else if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) {
      endParagraph(); endLists();
      out.push("<hr>");
    } else if ((m = line.match(/^(\s*)([-*+]|\d+[.)])\s+(.*)/))) {
      endParagraph();
      const indent = m[1].length;
      const tag = /\d/.test(m[2]) ? "ol" : "ul";
      endLists(indent);
      const open = lists[lists.length - 1];
      if (open && open.indent === indent && open.tag === tag) out.push("</li><li>");
      else {
        if (open && open.indent === indent) endLists(indent - 1);
        out.push(tag === "ol" ? `<ol start="${parseInt(m[2], 10)}"><li>` : "<ul><li>");
        lists.push({ tag, indent });
      }
      out.push(inline(m[3]));
    } else if (line.includes("|") && /^\s*\|?[\s:|-]*-[\s:|-]*$/.test(lines[i + 1] || "")) {
      endParagraph(); endLists();
      out.push(`<div class="table"><table><thead><tr>${cells(line).map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>`);
      i++;
      while (i + 1 < lines.length && lines[i + 1].includes("|")) {
        out.push(`<tr>${cells(lines[++i]).map((c) => `<td>${c}</td>`).join("")}</tr>`);
      }
      out.push("</tbody></table></div>");
    } else {
      if (lists.length && !/^\s/.test(line)) endLists();
      paragraph.push(line.trim());
    }
  }
  endParagraph(); endLists();
  return out.join("");
}

const PYTHON = new RegExp([
  /(?<comment>#[^\n]*)/,
  /(?<string>"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)/,
  /(?<keyword>\b(?:and|as|assert|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield|None|True|False)\b)/,
  /(?<number>\b\d+(?:\.\d+)?\b)/,
].map((r) => r.source).join("|"), "g");

function highlight(code) {
  let html = "";
  let end = 0;
  for (const m of code.matchAll(PYTHON)) {
    const kind = Object.keys(m.groups).find((k) => m.groups[k] !== undefined);
    html += `${escapeHtml(code.slice(end, m.index))}<span class="${kind}">${escapeHtml(m[0])}</span>`;
    end = m.index + m[0].length;
  }
  return html + escapeHtml(code.slice(end));
}
