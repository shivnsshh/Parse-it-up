import * as d3 from "d3";
import { useEffect, useMemo, useRef, useState } from "react";

function nodeLabel(n) {
  if (!n) return "";
  if (n.symbol === "NUM" && n.lexeme != null) return n.lexeme;
  return n.symbol ?? "";
}

function kindLabel(n) {
  if (!n?.symbol) return "nonterminal";
  if (n.symbol === "NUM") return "terminal";
  if (["+", "-", "*", "/", "(", ")"].includes(n.symbol)) return "terminal";
  return "nonterminal";
}

function pathKey(path) {
  return path.join("/");
}

function getNodeAtPath(ast, path) {
  let n = ast;
  for (const i of path) {
    n = n?.children?.[i];
    if (!n) return null;
  }
  return n;
}

/** Replace children with [] when folded; mark _folded for ellipsis. */
function pruneAst(ast, path, collapsed) {
  if (!ast) return null;
  const key = pathKey(path);
  const kids = (ast.children || []).filter(Boolean);
  if (collapsed[key] && kids.length) {
    return { ...ast, children: [], _folded: true };
  }
  return {
    ...ast,
    children: kids.map((c, i) => pruneAst(c, [...path, i], collapsed)),
  };
}

function toHierarchyData(ast, path) {
  if (!ast) return null;
  const kids = (ast.children || []).filter(Boolean);
  return {
    name: nodeLabel(ast),
    kind: kindLabel(ast),
    path: [...path],
    folded: !!ast._folded,
    children: kids.length
      ? kids.map((c, i) => toHierarchyData(c, [...path, i]))
      : undefined,
  };
}

/**
 * Minimal D3 tree (d3.tree + linkVertical) — not a force graph.
 * @param interactive - click internal nodes to fold/unfold subtrees
 */
export function D3TreeViz({ root, interactive = false, caption }) {
  const containerRef = useRef(null);
  const [collapsed, setCollapsed] = useState({});

  useEffect(() => {
    setCollapsed({});
  }, [root]);

  const pruned = useMemo(() => {
    if (!root) return null;
    if (!interactive) return root;
    return pruneAst(root, [], collapsed);
  }, [root, interactive, collapsed]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    el.innerHTML = "";
    if (!pruned) {
      const p = document.createElement("p");
      p.className = "viz-empty";
      p.textContent = "No tree to show.";
      el.appendChild(p);
      return;
    }

    const data = toHierarchyData(pruned, []);
    if (!data) return;

    const margin = { top: 28, right: 24, bottom: 24, left: 24 };
    const width = Math.max(el.clientWidth || 640, 480);
    const height = 420;

    const rootH = d3.hierarchy(data);
    const treeLayout = d3
      .tree()
      .size([width - margin.left - margin.right, height - margin.top - margin.bottom]);

    treeLayout(rootH);

    const svg = d3
      .select(el)
      .append("svg")
      .attr("width", width)
      .attr("height", height)
      .attr("class", "d3-tree-svg")
      .attr("role", "img")
      .attr("aria-label", "Syntax tree");

    const g = svg
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    const linkGen = d3
      .linkVertical()
      .x((d) => d.x)
      .y((d) => d.y);

    g.selectAll("path.tree-link")
      .data(rootH.links())
      .join("path")
      .attr("class", "tree-link")
      .attr("fill", "none")
      .attr("stroke", "#94a3b8")
      .attr("stroke-width", 1.25)
      .attr("d", linkGen);

    const node = g
      .selectAll("g.tree-node")
      .data(rootH.descendants())
      .join("g")
      .attr("class", "tree-node")
      .attr("transform", (d) => `translate(${d.x},${d.y})`);

    node
      .append("circle")
      .attr("r", (d) => (d.children ? 5 : 4))
      .attr("fill", (d) =>
        d.data.kind === "terminal" ? "#0ea5e9" : "#2563eb"
      )
      .attr("stroke", "#fff")
      .attr("stroke-width", 1)
      .style("cursor", (d) =>
        interactive && (d.children || d.data.folded) ? "pointer" : "default"
      )
      .on("click", (event, d) => {
        if (!interactive) return;
        event.stopPropagation();
        const pth = d.data.path;
        const orig = getNodeAtPath(root, pth);
        const origKids = (orig?.children || []).filter(Boolean);
        if (origKids.length === 0) return;
        const pk = pathKey(pth);
        setCollapsed((c) => ({ ...c, [pk]: !c[pk] }));
      });

    node
      .append("text")
      .attr("dy", "0.32em")
      .attr("x", (d) => (d.children ? -10 : 10))
      .attr("text-anchor", (d) => (d.children ? "end" : "start"))
      .attr("font-size", 12)
      .attr("fill", "#0f172a")
      .text((d) => d.data.name);

    node
      .filter((d) => d.data.folded)
      .append("text")
      .attr("dy", "1.55em")
      .attr("x", 0)
      .attr("text-anchor", "middle")
      .attr("font-size", 10)
      .attr("fill", "#64748b")
      .text("…");
  }, [pruned, interactive, root]);

  return (
    <div className="d3-tree-wrap">
      {caption && <p className="teach-lead">{caption}</p>}
      <div ref={containerRef} className="d3-tree-host" />
      {interactive && (
        <p className="d3-tree-hint">
          Click a node with children to fold or unfold its subtree.
        </p>
      )}
    </div>
  );
}
