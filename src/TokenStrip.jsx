export function TokenStrip({ tokens }) {
  if (!tokens?.length) {
    return <p className="viz-empty">No tokens.</p>;
  }
  return (
    <div className="token-strip" role="list">
      {tokens.map((t, i) => (
        <span key={i} className="token-chip" role="listitem">
          <span className="token-kind">{t.kind}</span>
          {t.kind === "NUM" && t.value != null && (
            <span className="token-val">{t.value}</span>
          )}
        </span>
      ))}
    </div>
  );
}
