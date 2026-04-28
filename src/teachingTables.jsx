import { useMemo } from "react";

/** FIRST / FOLLOW as symbol → set of terminals (teaching layout). */
export function SetsTeachingTable({ title, subtitle, data }) {
  const rows = useMemo(() => {
    if (!data || typeof data !== "object") return [];
    return Object.entries(data).sort(([a], [b]) => a.localeCompare(b));
  }, [data]);

  return (
    <section className="teach-block" aria-labelledby={`teach-${title.replace(/\s/g, "-")}`}>
      <h3 className="teach-h" id={`teach-${title.replace(/\s/g, "-")}`}>
        {title}
      </h3>
      {subtitle && <p className="teach-sub">{subtitle}</p>}
      <div className="teach-table-wrap">
        <table className="teach-table">
          <thead>
            <tr>
              <th scope="col">Symbol</th>
              <th scope="col">Set</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([sym, set]) => (
              <tr key={sym}>
                <td>
                  <code className="teach-sym">{sym}</code>
                </td>
                <td>
                  <div className="teach-chips">
                    {(set || []).map((t) => (
                      <span key={t} className="teach-chip">
                        {t}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function parseGotoKey(k) {
  const i = k.indexOf(",");
  if (i <= 0) return null;
  const st = Number(k.slice(0, i));
  const sym = k.slice(i + 1);
  if (Number.isNaN(st)) return null;
  return { state: st, sym };
}

/** GOTO[state, A] — matrix for teaching. */
export function GotoTeachingTable({ gotoMap, stateCount, title = "GOTO" }) {
  const { nonterms, matrix } = useMemo(() => {
    const raw = gotoMap && typeof gotoMap === "object" ? gotoMap : {};
    const nt = new Set();
    let maxSt = -1;
    Object.keys(raw).forEach((k) => {
      const p = parseGotoKey(k);
      if (p) {
        nt.add(p.sym);
        maxSt = Math.max(maxSt, p.state);
      }
    });
    const cols = [...nt].sort((a, b) => a.localeCompare(b));
    const nStates =
      stateCount > 0 ? stateCount : maxSt >= 0 ? maxSt + 1 : 0;
    const m = [];
    for (let s = 0; s < nStates; s++) {
      const row = {};
      cols.forEach((c) => {
        row[c] = raw[`${s},${c}`];
      });
      m.push(row);
    }
    return { nonterms: cols, matrix: m };
  }, [gotoMap, stateCount]);

  if (!nonterms.length) {
    return (
      <section className="teach-block">
        <h3 className="teach-h">{title}</h3>
        <p className="teach-sub">No GOTO entries (load parse table first).</p>
      </section>
    );
  }

  return (
    <section className="teach-block" aria-label={title}>
      <h3 className="teach-h">{title}</h3>
      <p className="teach-sub">
        Entry GOTO[<em>i</em>, <em>A</em>] is the state reached after reducing and shifting
        nonterminal <em>A</em> in state <em>i</em>.
      </p>
      <div className="teach-table-wrap teach-table-wrap--scroll">
        <table className="teach-table teach-table--goto">
          <thead>
            <tr>
              <th scope="col">State</th>
              {nonterms.map((c) => (
                <th key={c} scope="col">
                  <code>{c}</code>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, s) => (
              <tr key={s}>
                <th scope="row">{s}</th>
                {nonterms.map((c) => (
                  <td key={c}>
                    {row[c] != null && row[c] !== "" ? (
                      <span className="teach-goto-val">{row[c]}</span>
                    ) : (
                      <span className="teach-empty-cell">—</span>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
