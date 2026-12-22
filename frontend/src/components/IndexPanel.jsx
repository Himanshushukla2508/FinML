// IndexPanel.jsx  -  under the chart when an INDEX is chosen in the watchlist.
//
// An index itself is not predicted. It is the thing our stocks are compared with. So this panel
// lists the stocks that are compared with this index and how likely the models think each one
// is to beat it (average of XGBoost, LSTM and Transformer on technical + fundamental data).
import { averageVote, chance, shortTicker } from "../labels.js";

export default function IndexPanel({ index, stocks, onOpen }) {
  const target = index.kind === "market" ? "nifty" : "sector";
  const members = stocks
    .filter((s) => index.kind === "market" || s.sector === index.sector)
    .map((s) => ({ stock: s, p: averageVote(s, target), actual: s.prediction?.actual?.[target] }))
    .sort((a, b) => (b.p ?? -1) - (a.p ?? -1));
  const date = members.find((m) => m.stock.prediction)?.stock.prediction.date;

  return (
    <section className="panel">
      <div className="panel-title">
        Which of our stocks may beat {index.name}?
        {index.expected_to_beat != null && (
          <span className="verdict">{index.expected_to_beat} of {index.with_prediction} expected to beat it</span>
        )}
      </div>
      <p className="muted small">
        {index.kind === "market"
          ? "Every stock is compared with the NIFTY 50 (question 1)."
          : `The ${index.sector} stocks are compared with ${index.name} (question 2).`}
        {" "}Average chance of the 3 models, newest backtest day{date ? ` (${date})` : ""}. Click a stock to see what each model says.
      </p>
      <div className="member-list">
        <div className="member-row member-head"><span>Stock</span><span>Chance to beat</span><span></span><span>Models say</span><span>Really</span></div>
        {members.map(({ stock, p, actual }) => (
          <button key={stock.ticker} className="member-row" onClick={() => onOpen(stock.ticker)}>
            <span className="watch-name"><b>{shortTicker(stock.ticker)}</b><small>{stock.name}</small></span>
            <span className="bar-track">
              <span className="bar-mid" />
              {p != null && (
                <span className={"bar-fill " + (p >= 0.5 ? "bar-up" : "bar-down")}
                  style={p >= 0.5 ? { left: "50%", width: `${(p - 0.5) * 100}%` } : { left: `${p * 100}%`, width: `${(0.5 - p) * 100}%` }} />
              )}
            </span>
            <span className={"num " + (p == null ? "" : p >= 0.5 ? "up" : "down")}>{chance(p)}</span>
            <span>{p == null ? "–" : <span className={"yesno " + (p >= 0.5 ? "score-up" : "score-down")}>{p >= 0.5 ? "Yes" : "No"}</span>}</span>
            <span className={"small " + (actual == null ? "muted" : actual ? "up" : "down")}>{actual == null ? "–" : actual ? "beat" : "did not"}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
