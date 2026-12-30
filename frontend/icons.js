"use strict";
/* One small drawing per topic. "f" shapes are filled with the topic colour. */
const topicIcon = (() => {
  const node = (x, y, f) => `<circle cx="${x}" cy="${y}" r="7"${f ? ' class="f"' : ""}/>`;
  const box = (x, y, w, h, f) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3"${f ? ' class="f"' : ""}/>`;
  const line = (d, dashed) => `<path d="${d}"${dashed ? ' stroke-dasharray="4 5"' : ""}/>`;
  const label = (x, y, t) => `<circle cx="${x}" cy="${y}" r="11"/><text x="${x}" y="${y}">${t}</text>`;
  const small = line("M48 12L28 32M48 12L68 32");
  const drawings = {
    "Array": box(10, 21, 19, 22) + box(29, 21, 19, 22) + box(48, 21, 19, 22, 1) + box(67, 21, 19, 22),
    "String": box(8, 18, 80, 28) + '<text x="48" y="32">"abc"</text>',
    "Linked List": line("M26 32H36M58 32H68") + box(6, 22, 20, 20) + box(37, 22, 20, 20, 1) + box(69, 22, 20, 20),
    "Stack and Queue": box(26, 8, 44, 13, 1) + box(26, 26, 44, 13) + box(26, 44, 44, 13),
    "Heap": line("M48 11L30 32M48 11L66 32M30 32L20 53M30 32L42 53M66 32L62 53") + node(48, 11, 1) + node(30, 32) + node(66, 32) + node(20, 53) + node(42, 53) + node(62, 53),
    "Graph": line("M20 16L48 33L76 14M48 33L24 52M48 33L78 50M24 52L20 16M76 14L78 50") + node(20, 16) + node(76, 14) + node(48, 33, 1) + node(24, 52) + node(78, 50),
    "Binary Tree": small + line("M28 32L16 53M28 32L40 53") + node(48, 12, 1) + node(28, 32) + node(68, 32) + node(16, 53) + node(40, 53),
    "Binary Search Tree": line("M48 16L24 47M48 16L72 47") + label(48, 16, 5) + label(24, 47, 2) + label(72, 47, 8),
    "AVL Tree": line("M48 22L28 48M48 22L68 48") + node(48, 22, 1) + node(28, 48) + node(68, 48) + line("M66 8A26 26 0 0 1 78 28M70 24L78 29L83 21"),
    "Tree Traversal": line("M12 54L30 33L48 12L66 33L84 54") + node(48, 12) + node(30, 33) + node(66, 33) + node(12, 54, 1) + node(84, 54) + line("M22 59C38 44 58 44 74 59", 1),
    "Tree Recursion": line("M48 12L28 32M48 12L68 32M68 32L58 51M68 32L79 51") + node(48, 12) + node(28, 32) + node(68, 32, 1) + node(58, 51, 1) + node(79, 51, 1) + '<rect x="45" y="22" width="46" height="39" rx="8" stroke-dasharray="4 5"/>',
    "Binary Search": [0, 1, 2, 3, 4].map((i) => box(9 + i * 16, 30, 14, 22, i === 2)).join("") + line("M48 6V22M42 17L48 23L54 17"),
    "Sorting": [12, 20, 29, 38, 48].map((h, i) => box(12 + i * 15, 58 - h, 11, h, i === 4)).join(""),
    "Recursion": box(14, 6, 68, 52) + box(26, 15, 44, 34) + box(38, 24, 20, 16, 1),
    "Dynamic Programming": [0, 1, 2].map((r) => [0, 1, 2, 3].map((c) => box(17 + c * 16, 9 + r * 16, 14, 14, c === r || (r === 2 && c === 3))).join("")).join(""),
  };
  return (topic) => `<svg viewBox="0 0 96 64" class="topic-icon" aria-hidden="true">${drawings[topic] || drawings["Binary Tree"]}</svg>`;
})();

const TOPIC_GROUPS = [
  { name: "Data structures", colour: "blue", topics: ["Array", "String", "Linked List", "Stack and Queue", "Heap", "Graph"] },
  { name: "Trees", colour: "green", topics: ["Binary Tree", "Binary Search Tree", "AVL Tree", "Tree Traversal", "Tree Recursion"] },
  { name: "Techniques", colour: "yellow", topics: ["Binary Search", "Sorting", "Recursion", "Dynamic Programming"] },
];
const topicColour = (topic) => (TOPIC_GROUPS.find((g) => g.topics.includes(topic)) || TOPIC_GROUPS[0]).colour;
