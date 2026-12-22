// Watchlist.jsx  -  the list on the left (like a trading watchlist), in two parts:
//   Indices  NIFTY 50 and the 5 sector indices the stocks are compared with
//   Stocks   the companies. Search, filter by sector, sort, click to open the chart.
//
// The two small coloured numbers of a stock are the average chance (3 models, both kinds of data)
// that it beats the NIFTY 50 ("vs NIFTY") and that it beats its own sector index ("vs sector").
import { useMemo, useState } from "react";
import { averageVote, chance, money, shortTicker, signedPct } from "../labels.js";

const SORTS = {
  name: "Name",
  change_1d: "1-day change",
  return_1y: "1-year return",
  nifty: "Chance to beat NIFTY 50",
  sector: "Chance to beat its sector",
};

// A small coloured box with a probability: green = more than 50%, red = less.
function Chance({ value, title }) {
  const cls = value == null ? "" : value >= 0.5 ? "score-up" : "score-down";
  return <span className={"score " + cls} title={title}>{chance(value)}</span>;
}

export default function Watchlist({ stocks, indices, selected, onSelect }) {
  const [search, setSearch] = useState("");
  const [sector, setSector] = useState("All");
  const [sort, setSort] = useState("name");

  const sectors = useMemo(() => ["All", ...new Set(stocks.map((s) => s.sector))], [stocks]);

  // With a sector chosen, show NIFTY 50 and that sector's index only.
  const shownIndices = indices.filter((i) => sector === "All" || i.kind === "market" || i.sector === sector);

  const shown = useMemo(() => {
    const text = search.toLowerCase();
    const list = stocks.filter(
      (s) => (sector === "All" || s.sector === sector) && (s.name + s.ticker).toLowerCase().includes(text)
    );
    const value = (s) => (sort === "nifty" || sort === "sector" ? averageVote(s, sort) : s[sort]);
    if (sort === "name") return list.sort((a, b) => a.name.localeCompare(b.name));
    return list.sort((a, b) => (value(b) ?? -Infinity) - (value(a) ?? -Infinity)); // biggest first
  }, [stocks, search, sector, sort]);

  const isSelected = (kind, id) => selected.kind === kind && selected.id === id;

  return (
    <aside className="panel watchlist">
      <div className="panel-title">Watchlist <span className="muted">{shown.length} / {stocks.length} stocks</span></div>

      <input className="input" placeholder="Search name or ticker…" value={search}
        onChange={(e) => setSearch(e.target.value)} aria-label="Search companies" />

      <div className="chips">
        {sectors.map((name) => (
          <button key={name} className={name === sector ? "chip active" : "chip"} onClick={() => setSector(name)}>{name}</button>
        ))}
      </div>

      {/* ---------------- indices */}
      {shownIndices.length > 0 && (
        <>
          <div className="watch-section">Indices</div>
          <div className="watch-head index-head"><span>Index</span><span>Last</span><span>1D</span><span title="How many of our stocks the models expect to beat this index">Expected to beat it</span></div>
          {shownIndices.map((i) => (
            <button key={i.symbol} className={isSelected("index", i.symbol) ? "watch-row index-row active" : "watch-row index-row"}
              onClick={() => onSelect({ kind: "index", id: i.symbol })}>
              <span className="watch-name">
                <b>{i.name}</b>
                <small>{i.kind === "market" ? "whole market" : i.sector}</small>
              </span>
              <span className="num">{money(i.last_close)}</span>
              <span className={"num " + (i.change_1d >= 0 ? "up" : "down")}>{signedPct(i.change_1d, 1)}</span>
              <span className="num muted small">
                {i.expected_to_beat == null ? "–" : `${i.expected_to_beat} of ${i.with_prediction}`}
              </span>
            </button>
          ))}
        </>
      )}

      {/* ---------------- stocks */}
      <div className="watch-section">
        Stocks
        <label className="sort-row">
          <span className="muted small">Sort</span>
          <select className="input" value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort stocks by">
            {Object.entries(SORTS).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
      </div>
      <div className="watch-head stock-head-row">
        <span>Company</span><span>Last</span><span>1D</span>
        <span title="Average chance (3 models) that it beats the NIFTY 50">vs NIFTY</span>
        <span title="Average chance (3 models) that it beats its own sector index">vs sector</span>
      </div>
      <div className="watch-scroll">
        {shown.map((s) => (
          <button key={s.ticker} className={isSelected("stock", s.ticker) ? "watch-row stock-row active" : "watch-row stock-row"}
            onClick={() => onSelect({ kind: "stock", id: s.ticker })}>
            <span className="watch-name">
              <b>{shortTicker(s.ticker)}</b>
              <small>{s.name}</small>
            </span>
            <span className="num">{money(s.last_close)}</span>
            <span className={"num " + (s.change_1d >= 0 ? "up" : "down")}>{signedPct(s.change_1d, 1)}</span>
            <Chance value={averageVote(s, "nifty")} title="Chance to beat NIFTY 50" />
            <Chance value={averageVote(s, "sector")} title={`Chance to beat ${s.sector_index}`} />
          </button>
        ))}
        {shown.length === 0 && <p className="muted pad">No company matches.</p>}
      </div>
    </aside>
  );
}
