"use strict";
/* Drawings of the two node-based structures. Trees are given as level-order
   lists, e.g. [3, 9, 20, null, null, 15, 7]; linked lists as plain lists. */

function buildTree(values) {
  if (!values.length || values[0] === null) return null;
  const nodes = values.map((v) => (v === null ? null : { value: v, left: null, right: null }));
  let child = 1;
  for (const node of nodes) {
    if (!node) continue;
    if (child < nodes.length) node.left = nodes[child++];
    if (child < nodes.length) node.right = nodes[child++];
  }
  return nodes[0];
}

function drawTree(values) {
  const NS = "http://www.w3.org/2000/svg";
  const make = (name, attributes, parent) => {
    const el = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attributes)) el.setAttribute(k, v);
    parent.append(el);
    return el;
  };
  const root = buildTree(values);
  if (!root) {
    const empty = document.createElement("span");
    empty.className = "tree-empty";
    empty.textContent = "empty tree";
    return empty;
  }
  // x is the inorder position, so left/right is always visible, even for
  // an only child.
  const nodes = [];
  let depthMax = 0;
  (function place(node, depth) {
    if (!node) return;
    place(node.left, depth + 1);
    node.x = nodes.length * 32 + 20;
    node.y = depth * 48 + 20;
    node.depth = depth;
    nodes.push(node);
    depthMax = Math.max(depthMax, depth);
    place(node.right, depth + 1);
  })(root, 0);

  const width = (nodes.length - 1) * 32 + 40;
  const height = depthMax * 48 + 40;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("width", width);
  svg.setAttribute("height", height);
  svg.setAttribute("class", "tree");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Tree in level order: ${JSON.stringify(values)}`);
  for (const node of nodes) {
    for (const child of [node.left, node.right]) {
      if (child) make("line", { x1: node.x, y1: node.y, x2: child.x, y2: child.y }, svg);
    }
  }
  for (const node of nodes) {
    const label = String(node.value);
    make("circle", { cx: node.x, cy: node.y, r: 16, class: node.depth % 2 ? "red" : "black" }, svg);
    make("text", { x: node.x, y: node.y, class: label.length > 3 ? "long" : "" }, svg).textContent = label;
  }
  return svg;
}

function drawList(values) {
  const list = document.createElement("ol");
  list.className = values.length ? "linked-list" : "tree-empty";
  if (!values.length) list.textContent = "empty list";
  for (const value of values) {
    const item = document.createElement("li");
    item.textContent = String(value);
    list.append(item);
  }
  return list;
}
