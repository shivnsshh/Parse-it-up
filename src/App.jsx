import { useCallback, useEffect, useMemo, useState } from "react";
import { D3TreeViz } from "./d3TreeViz.jsx";
import { GotoTeachingTable, SetsTeachingTable } from "./teachingTables.jsx";
import { TokenStrip } from "./TokenStrip.jsx";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function fetchJson(path, options) {
  const r = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!r.ok) {
    const t = await r.text();
    throw new Error(t || r.statusText);
  }
  return r.json();
}

function actionCell(actionMap, state, sym) {
  const k = `${state},${sym}`;
  const v = actionMap[k];
  if (!v || !v.length) return "";
  return v.join(" / ");
}

export default function App() {
  const [mode, setMode] = useState("arithmetic"); // arithmetic | advanced

  const [grammar, setGrammar] = useState(null);
  const [tableMeta, setTableMeta] = useState(null);
  const [expr, setExpr] = useState("3 + 4 * 5");
  const [algo, setAlgo] = useState("slr");
  const [result, setResult] = useState(null);

  const [bnf, setBnf] = useState(
    [
      "E -> E '+' T | T",
      "T -> T '*' F | F",
      "F -> '(' E ')' | num",
    ].join("\n")
  );
  const [startSym, setStartSym] = useState("E");
  const [analysis, setAnalysis] = useState(null);
  const [advExpr, setAdvExpr] = useState("(1+2)*3");
  const [advResult, setAdvResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(null);
  const [tab, setTab] = useState("tokens");

  useEffect(() => {
    fetchJson("/grammar")
      .then(setGrammar)
      .catch((e) => setErr(String(e)));
  }, []);

  useEffect(() => {
    fetchJson(`/tables/${algo}`)
      .then(setTableMeta)
      .catch(() => setTableMeta(null));
  }, [algo]);

  const runParse = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const data = await fetchJson("/parse", {
        method: "POST",
        body: JSON.stringify({ input: expr, algorithm: algo }),
      });
      setResult(data);
    } catch (e) {
      setErr(String(e.message || e));
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, [expr, algo]);

  const runAnalyze = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const data = await fetchJson("/analyze", {
        method: "POST",
        body: JSON.stringify({
          grammar_bnf: bnf,
          start_symbol: startSym,
          algorithm: algo,
        }),
      });
      setAnalysis(data);
    } catch (e) {
      setErr(String(e.message || e));
      setAnalysis(null);
    } finally {
      setLoading(false);
    }
  }, [bnf, startSym, algo]);

  const runAdvParse = useCallback(async () => {
    setLoading(true);
    setErr(null);
    try {
      const data = await fetchJson("/parse", {
        method: "POST",
        body: JSON.stringify({
          input: advExpr,
          algorithm: algo,
          grammar_bnf: bnf,
          start_symbol: startSym,
          allow_conflicts: false,
        }),
      });
      setAdvResult(data);
    } catch (e) {
      setErr(String(e.message || e));
      setAdvResult(null);
    } finally {
      setLoading(false);
    }
  }, [advExpr, algo, bnf, startSym]);

  const actionCols = useMemo(() => {
    const active = mode === "advanced" ? advResult : result;
    if (!active?.table?.action) return [];
    const syms = new Set();
    Object.keys(active.table.action).forEach((k) => {
      const parts = k.split(",");
      if (parts.length >= 2) syms.add(parts.slice(1).join(","));
    });
    const order =
      mode === "advanced"
        ? ["$", "num", "id", "(", ")", "+", "-", "*", "/"]
        : ["$", "NUM", "(", ")", "+", "-", "*", "/"];
    const rest = [...syms].filter((s) => !order.includes(s));
    rest.sort();
    return [...order.filter((s) => syms.has(s)), ...rest];
  }, [result, advResult, mode]);

  const activeResult = mode === "advanced" ? advResult : result;
  const statesCount = activeResult?.table?.states?.length ?? 0;
  const metaStateCount = tableMeta?.states?.length ?? 0;

  return (
    <div className="app">
      <header>
        <h1>ParseItUp</h1>
        <p>
          Interactive bottom-up parsing workbench for arithmetic expressions (SLR
          vs LALR).
        </p>
      </header>

      <div className="panel">
        <div className="row">
          <label>
            <input
              type="radio"
              name="mode"
              checked={mode === "arithmetic"}
              onChange={() => {
                setMode("arithmetic");
                setErr(null);
              }}
            />
            Arithmetic (built-in)
          </label>
          <label>
            <input
              type="radio"
              name="mode"
              checked={mode === "advanced"}
              onChange={() => {
                setMode("advanced");
                setErr(null);
              }}
            />
            Advanced (custom grammar)
          </label>
        </div>

        <div className="row" style={{ marginTop: "0.75rem" }}>
          <label>
            <input
              type="radio"
              name="algo"
              checked={algo === "slr"}
              onChange={() => setAlgo("slr")}
            />
            SLR
          </label>
          <label>
            <input
              type="radio"
              name="algo"
              checked={algo === "lalr"}
              onChange={() => setAlgo("lalr")}
            />
            LALR
          </label>
        </div>

        {mode === "arithmetic" && (
          <div className="row" style={{ marginTop: "0.75rem" }}>
            <input
              type="text"
              value={expr}
              onChange={(e) => setExpr(e.target.value)}
              placeholder="e.g. (1+2)*3"
            />
            <button type="button" onClick={runParse} disabled={loading}>
              {loading ? "Parsing…" : "Parse"}
            </button>
          </div>
        )}

        {mode === "advanced" && (
          <div style={{ marginTop: "0.75rem" }}>
            <p className="teach-lead">
              Constraints: uppercase nonterminals, lowercase terminals (or quoted
              literals like <code>'+'</code>), no ε, ≤10 nonterminals, ≤20
              productions. Use <code>num</code> and/or <code>id</code> terminals
              if you want numbers/identifiers in the input.
            </p>
            <div className="row" style={{ alignItems: "flex-start" }}>
              <div style={{ flex: 1 }}>
                <textarea
                  value={bnf}
                  onChange={(e) => setBnf(e.target.value)}
                  rows={8}
                  style={{ width: "100%", fontFamily: "ui-monospace, monospace" }}
                />
              </div>
              <div style={{ width: 220 }}>
                <label style={{ display: "block", marginBottom: "0.5rem" }}>
                  Start symbol
                  <input
                    type="text"
                    value={startSym}
                    onChange={(e) => setStartSym(e.target.value)}
                    style={{ width: "100%" }}
                  />
                </label>
                <button type="button" onClick={runAnalyze} disabled={loading}>
                  {loading ? "Analyzing…" : "Analyze grammar"}
                </button>
              </div>
            </div>

            <div className="row" style={{ marginTop: "0.75rem" }}>
              <input
                type="text"
                value={advExpr}
                onChange={(e) => setAdvExpr(e.target.value)}
                placeholder="input string"
              />
              <button type="button" onClick={runAdvParse} disabled={loading}>
                {loading ? "Parsing…" : "Parse (if conflict-free)"}
              </button>
            </div>
          </div>
        )}
      </div>

      {err && <p className="err">{err}</p>}

      {activeResult && (
        <div className="panel">
          <p>
            {activeResult.error ? (
              <span className="err">Parse error: {activeResult.error}</span>
            ) : (
              <span className="ok">
                {activeResult.value != null
                  ? `Value = ${activeResult.value}`
                  : "Accepted"}
              </span>
            )}
            {activeResult.table?.conflicts?.length > 0 && (
              <span>
                {" "}
                · {activeResult.table.conflicts.length} conflict(s) in table
              </span>
            )}
          </p>

          <div className="tabs">
            {["tokens", "steps", "table", "ast", "parse tree", "conflicts"].map(
              (k) => (
                <button
                  key={k}
                  type="button"
                  className={`tab ${tab === k ? "active" : ""}`}
                  onClick={() => setTab(k)}
                >
                  {k}
                </button>
              )
            )}
          </div>

          {tab === "tokens" && (
            <div>
              <p className="teach-lead">Token stream (left → right).</p>
              <TokenStrip tokens={activeResult.tokens} />
            </div>
          )}

          {tab === "steps" && (
            <pre className="code">
              {activeResult.steps
                ?.map(
                  (s, i) =>
                    `${i + 1}. state=${s.stack_states?.at(-1)} la=${s.lookahead} ` +
                    `actions=[${(s.actions_available || []).join(", ")}] -> ${s.action_taken}`
                )
                .join("\n")}
            </pre>
          )}

          {tab === "table" && activeResult.table && (
            <div style={{ overflowX: "auto" }}>
              <p className="teach-lead">
                ACTION[<em>s</em>, <em>a</em>] for lookahead terminal <em>a</em>; shifts
                start with <code>s</code>, reduces with <code>r</code>, accept{" "}
                <code>acc</code>.
              </p>
              <table className="grid">
                <thead>
                  <tr>
                    <th>State</th>
                    {actionCols.map((c) => (
                      <th key={c}>{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Array.from({ length: statesCount }, (_, s) => (
                    <tr key={s}>
                      <th>{s}</th>
                      {actionCols.map((c) => (
                        <td key={c}>
                          {actionCell(activeResult.table.action, s, c)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              <GotoTeachingTable
                gotoMap={activeResult.table.goto}
                stateCount={statesCount}
                title="GOTO (same table)"
              />
            </div>
          )}

          {tab === "ast" && (
            <div>
              <D3TreeViz
                root={activeResult.ast}
                interactive
                caption="Abstract syntax tree — D3 tree layout; click nodes to fold subtrees."
              />
              <details style={{ marginTop: "0.75rem" }}>
                <summary>Raw AST JSON</summary>
                <pre className="code">
                  {JSON.stringify(activeResult.ast, null, 2)}
                </pre>
              </details>
            </div>
          )}

          {tab === "parse tree" && (
            <div>
              <D3TreeViz
                root={activeResult.ast}
                interactive={false}
                caption="Parse tree (same derivation structure) — static D3 layout."
              />
            </div>
          )}

          {tab === "conflicts" && (
            <pre className="code">
              {JSON.stringify(activeResult.table?.conflicts || [], null, 2)}
            </pre>
          )}
        </div>
      )}

      {mode === "arithmetic" && grammar && (
        <div className="panel teach-grammar">
          <h2 className="teach-h2">Grammar &amp; static analysis</h2>
          <p className="teach-lead">
            Productions and sets for the arithmetic grammar (used for SLR/LALR
            teaching). Algorithm: <strong>{algo.toUpperCase()}</strong>.
          </p>
          <ul className="prod-list">
            {grammar.productions?.map((p) => (
              <li key={p.id}>
                <span className="prod-id">({p.id})</span>{" "}
                <code className="prod-txt">{p.text}</code>
              </li>
            ))}
          </ul>

          <SetsTeachingTable
            title="FIRST sets"
            subtitle="Terminals that can begin a string derived from each grammar symbol."
            data={grammar.first}
          />
          <SetsTeachingTable
            title="FOLLOW sets"
            subtitle="Terminals that can appear immediately after each nonterminal in some sentential form."
            data={grammar.follow}
          />

          {tableMeta?.goto && (
            <GotoTeachingTable
              gotoMap={tableMeta.goto}
              stateCount={metaStateCount}
              title={`GOTO (${algo.toUpperCase()} table)`}
            />
          )}
        </div>
      )}

      {mode === "advanced" && analysis?.grammar && (
        <div className="panel teach-grammar">
          <h2 className="teach-h2">Custom grammar analysis</h2>
          <p className="teach-lead">
            Augmented start: <code>{analysis.grammar.start}</code>. Algorithm:{" "}
            <strong>{algo.toUpperCase()}</strong>.
          </p>
          <ul className="prod-list">
            {analysis.grammar.productions?.map((p) => (
              <li key={p.id}>
                <span className="prod-id">({p.id})</span>{" "}
                <code className="prod-txt">{p.text}</code>
              </li>
            ))}
          </ul>

          <SetsTeachingTable
            title="FIRST sets"
            subtitle="Terminals that can begin a string derived from each grammar symbol."
            data={analysis.grammar.first}
          />
          <SetsTeachingTable
            title="FOLLOW sets"
            subtitle="Terminals that can appear immediately after each nonterminal in some sentential form."
            data={analysis.grammar.follow}
          />

          {analysis.table?.goto && (
            <GotoTeachingTable
              gotoMap={analysis.table.goto}
              stateCount={analysis.table.states?.length ?? 0}
              title={`GOTO (${algo.toUpperCase()} table)`}
            />
          )}

          {analysis.table?.conflicts?.length > 0 && (
            <details style={{ marginTop: "0.75rem" }}>
              <summary>Conflicts ({analysis.table.conflicts.length})</summary>
              <pre className="code">
                {JSON.stringify(analysis.table.conflicts, null, 2)}
              </pre>
            </details>
          )}
        </div>
      )}
    </div>
  );
}
