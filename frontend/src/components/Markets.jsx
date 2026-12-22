// Markets.jsx  -  the main "trading" page:
//
//   watchlist | price chart
//             | what each model says (under the chart)
//
// The watchlist holds indices AND stocks, so `selected` is {kind: "stock" | "index", id}.
import { useEffect, useState } from "react";
import { get } from "../api.js";
import { money, pct, signedPct, shortTicker } from "../labels.js";
import IndexPanel from "./IndexPanel.jsx";
import Predictions from "./Predictions.jsx";
import PriceChart from "./PriceChart.jsx";
import Watchlist from "./Watchlist.jsx";

// range buttons: label -> number of trading days
const RANGES = { "1M": 21, "3M": 63, "6M": 126, "1Y": 252, "3Y": 756 };
const TYPES = { candles: "Candles", line: "Line", area: "Area" };

export default function Markets({ stocks, indices, summary, meta }) {
  const [selected, setSelected] = useState({ kind: "stock", id: stocks[0]?.ticker });
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");
  const [range, setRange] = useState("6M");
  const [type, setType] = useState("candles");
  const [showSma, setShowSma] = useState(true);

  // Load the candles whenever another stock or index is chosen.
  useEffect(() => {
    if (!selected.id) return;
    setDetail(null);
    setError("");
    const base = selected.kind === "index" ? "/api/indices" : "/api/stocks";
    get(`${base}/${encodeURIComponent(selected.id)}/prices?days=800`)
      .then(setDetail)
      .catch((e) => setError(e.message));
  }, [selected]);

  const stock = selected.kind === "stock" ? stocks.find((s) => s.ticker === selected.id) : null;
  const index = selected.kind === "index" ? indices.find((i) => i.symbol === selected.id) : null;
  const item = stock || index;
  const candles = detail?.prices;
  const last = candles?.[candles.length - 1];
  const previous = candles?.[candles.length - 2];
  const change = last && previous ? last.close / previous.close - 1 : null;

  const openStock = (ticker) => {
    setSelected({ kind: "stock", id: ticker });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <main className="markets">
      <Watchlist stocks={stocks} indices={indices} selected={selected} onSelect={setSelected} />

      <div className="main-column">
        <section className="panel chart-panel">
          {item && (
            <div className="stock-head">
              <div>
                <h2>{item.name}</h2>
                <span className="muted">
                  {stock
                    ? `${shortTicker(stock.ticker)} · NSE · ${stock.sector} · compared with NIFTY 50 and ${stock.sector_index}`
                    : index.kind === "market" ? "Index · the whole market (benchmark for every stock)"
                      : `Index · benchmark of our ${index.members} ${index.sector} stocks`}
                </span>
              </div>
              <div className="stock-price">
                <span className="price-big">{stock ? "₹" : ""}{money(last?.close ?? item.last_close)}</span>
                <span className={change >= 0 ? "up" : "down"}>{signedPct(change)}</span>
                <span className="muted small">1Y {pct(item.return_1y, 1)}</span>
              </div>
            </div>
          )}

          <div className="toolbar">
            <div className="segmented" role="group" aria-label="Time range">
              {Object.keys(RANGES).map((name) => (
                <button key={name} className={name === range ? "seg active" : "seg"} onClick={() => setRange(name)}>{name}</button>
              ))}
            </div>
            <div className="segmented" role="group" aria-label="Chart type">
              {Object.entries(TYPES).map(([key, label]) => (
                <button key={key} className={key === type ? "seg active" : "seg"} onClick={() => setType(key)}>{label}</button>
              ))}
            </div>
            <label className="check">
              <input type="checkbox" checked={showSma} onChange={(e) => setShowSma(e.target.checked)} /> Moving averages
            </label>
          </div>

          {error && <div className="box error">{error}</div>}
          {!error && !candles && <div className="skeleton chart-skeleton" />}
          {candles && <PriceChart candles={candles} bars={RANGES[range]} type={type} showSma={showSma}
            showVolume={selected.kind === "stock"} />}
        </section>

        {stock && <Predictions stock={stock} summary={summary} meta={meta} />}
        {index && <IndexPanel index={index} stocks={stocks} onOpen={openStock} />}
      </div>
    </main>
  );
}
