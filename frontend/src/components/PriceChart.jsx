// PriceChart.jsx  -  a TradingView-style price chart, drawn by hand with SVG (no chart library).
//
// Shows candles, a line, or an area; optional moving averages and volume bars;
// a crosshair that follows the mouse (or finger) with the price and date.
//
// Props:
//   candles  the full list [{date, open, high, low, close, volume}] (oldest first)
//   bars     how many of the newest candles to show (the "range": 1M, 6M, 1Y ...)
//   type     "candles" | "line" | "area"
//   showSma  show the 20 and 50 day moving averages
//   showVolume  show volume bars (switched off for indices)
import { useEffect, useId, useMemo, useRef, useState } from "react";
import { money } from "../labels.js";

// Moving average: for every day, the average of the last `period` closes (null at the start).
function movingAverage(values, period) {
  const out = new Array(values.length).fill(null);
  let sum = 0;
  for (let i = 0; i < values.length; i++) {
    sum += values[i];
    if (i >= period) sum -= values[i - period];
    if (i >= period - 1) out[i] = sum / period;
  }
  return out;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// "2024-03-15" -> "15 Mar" (short ranges)  or  "Mar '24" (long ranges)
function formatDate(text, short) {
  const [y, m, d] = text.split("-");
  return short ? `${Number(d)} ${MONTHS[Number(m) - 1]}` : `${MONTHS[Number(m) - 1]} '${y.slice(2)}`;
}

// Turn a list of points into an SVG path. A null y starts a new piece of the line.
function linePath(points) {
  let d = "";
  let pen = false;
  for (const [x, y] of points) {
    if (y == null) {
      pen = false;
      continue;
    }
    d += `${pen ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`;
    pen = true;
  }
  return d;
}

const MARGIN = { top: 10, right: 62, bottom: 26, left: 6 };

export default function PriceChart({ candles, bars, type, showSma, showVolume = true }) {
  const wrapRef = useRef(null);
  const [width, setWidth] = useState(800);
  const [hover, setHover] = useState(null); // { index, y }
  const gradientId = "area-" + useId().replace(/:/g, "");

  // Keep the chart as wide as its box, also when the window is resized.
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(280, Math.floor(entry.contentRect.width))));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  // Moving averages are computed on ALL candles, then cut to the visible part.
  const closes = useMemo(() => candles.map((c) => c.close), [candles]);
  const sma20 = useMemo(() => movingAverage(closes, 20), [closes]);
  const sma50 = useMemo(() => movingAverage(closes, 50), [closes]);

  const start = Math.max(0, candles.length - bars);
  const view = candles.slice(start);
  if (view.length < 2) return <div className="chart-empty">Not enough price data.</div>;

  // ---------- layout (all numbers in pixels)
  const height = width < 600 ? 330 : 450;
  const plotW = width - MARGIN.left - MARGIN.right;
  const plotH = height - MARGIN.top - MARGIN.bottom;
  const hasVolume = showVolume && view.some((c) => c.volume > 0);
  const volH = hasVolume ? plotH * 0.18 : 0;
  const priceH = plotH - volH - (hasVolume ? 8 : 0);
  const step = plotW / view.length;                       // width of one day
  const bodyW = Math.max(1, Math.min(14, step * 0.7));    // width of one candle body

  // ---------- price scale (with a little air above and below)
  const lows = view.map((c) => (type === "candles" ? c.low : c.close));
  const highs = view.map((c) => (type === "candles" ? c.high : c.close));
  const rawLo = Math.min(...lows);
  const rawHi = Math.max(...highs);
  const pad = (rawHi - rawLo) * 0.06 || 1;
  const lo = rawLo - pad;
  const hi = rawHi + pad;
  const yPrice = (v) => MARGIN.top + priceH * (1 - (v - lo) / (hi - lo));
  const priceAt = (y) => lo + (1 - (y - MARGIN.top) / priceH) * (hi - lo);
  const xDay = (i) => MARGIN.left + step * (i + 0.5);

  const maxVolume = Math.max(...view.map((c) => c.volume), 1);
  const decimals = hi > 1000 ? 0 : 2;
  const gridPrices = [0, 1, 2, 3, 4].map((k) => lo + ((hi - lo) * k) / 4);

  // Roughly one date label every 110 pixels.
  const labelCount = Math.max(2, Math.floor(plotW / 110));
  const dateIndexes = Array.from({ length: labelCount }, (_, k) => Math.round(((view.length - 1) * k) / (labelCount - 1)));

  // ---------- the bar shown in the legend: the hovered one, or the newest
  const shown = hover ? view[hover.index] : view[view.length - 1];
  const before = hover ? (hover.index > 0 ? view[hover.index - 1] : candles[start - 1]) : view[view.length - 2];
  const change = before ? shown.close / before.close - 1 : 0;

  const last = view[view.length - 1];
  const lastUp = last.close >= view[view.length - 2].close;

  function onMove(e) {
    const box = e.currentTarget.getBoundingClientRect();
    const index = Math.min(view.length - 1, Math.max(0, Math.floor((e.clientX - box.left - MARGIN.left) / step)));
    setHover({ index, y: e.clientY - box.top });
  }

  return (
    <div className="chart-wrap" ref={wrapRef}>
      <div className="chart-legend">
        <span className="muted">{shown.date}</span>
        {type === "candles" && (
          <>
            <span>O <b>{money(shown.open)}</b></span>
            <span>H <b>{money(shown.high)}</b></span>
            <span>L <b>{money(shown.low)}</b></span>
          </>
        )}
        <span>C <b>{money(shown.close)}</b></span>
        <span className={change >= 0 ? "up" : "down"}>{change >= 0 ? "+" : ""}{(change * 100).toFixed(2)}%</span>
        {showSma && (
          <>
            <span className="sma20-text">SMA 20 {sma20[start + (hover ? hover.index : view.length - 1)]?.toFixed(2) ?? "–"}</span>
            <span className="sma50-text">SMA 50 {sma50[start + (hover ? hover.index : view.length - 1)]?.toFixed(2) ?? "–"}</span>
          </>
        )}
      </div>

      <svg
        width={width}
        height={height}
        role="img"
        aria-label="Price chart"
        onPointerMove={onMove}
        onPointerLeave={() => setHover(null)}
        style={{ touchAction: "pan-y" }}
      >
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--blue)" stopOpacity="0.35" />
            <stop offset="100%" stopColor="var(--blue)" stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* grid lines and the price axis on the right */}
        {gridPrices.map((p) => (
          <g key={p}>
            <line className="grid-line" x1={MARGIN.left} x2={width - MARGIN.right} y1={yPrice(p)} y2={yPrice(p)} />
            <text className="axis-text" x={width - MARGIN.right + 8} y={yPrice(p) + 4}>{p.toFixed(decimals)}</text>
          </g>
        ))}

        {/* date axis */}
        {dateIndexes.map((i) => (
          <text key={i} className="axis-text" x={xDay(i)} y={height - 8}
            textAnchor={i === 0 ? "start" : i === view.length - 1 ? "end" : "middle"}>
            {formatDate(view[i].date, bars <= 126)}
          </text>
        ))}

        {/* volume bars along the bottom */}
        {hasVolume && view.map((c, i) => {
          const h = (c.volume / maxVolume) * volH;
          return (
            <rect key={c.date} x={xDay(i) - bodyW / 2} y={MARGIN.top + plotH - h} width={bodyW} height={h}
              className={c.close >= c.open ? "vol-up" : "vol-down"} />
          );
        })}

        {/* the price itself */}
        {type === "candles" && view.map((c, i) => {
          const up = c.close >= c.open;
          const top = yPrice(Math.max(c.open, c.close));
          const bottom = yPrice(Math.min(c.open, c.close));
          return (
            <g key={c.date} className={up ? "candle-up" : "candle-down"}>
              <line x1={xDay(i)} x2={xDay(i)} y1={yPrice(c.high)} y2={yPrice(c.low)} />
              <rect x={xDay(i) - bodyW / 2} y={top} width={bodyW} height={Math.max(1, bottom - top)} />
            </g>
          );
        })}
        {type === "area" && (
          <path
            d={`${linePath(view.map((c, i) => [xDay(i), yPrice(c.close)]))}L${xDay(view.length - 1)},${MARGIN.top + priceH}L${xDay(0)},${MARGIN.top + priceH}Z`}
            fill={`url(#${gradientId})`}
          />
        )}
        {(type === "line" || type === "area") && (
          <path className="price-line" d={linePath(view.map((c, i) => [xDay(i), yPrice(c.close)]))} />
        )}

        {/* moving averages */}
        {showSma && (
          <>
            <path className="sma20" d={linePath(view.map((c, i) => [xDay(i), sma20[start + i] == null ? null : yPrice(sma20[start + i])]))} />
            <path className="sma50" d={linePath(view.map((c, i) => [xDay(i), sma50[start + i] == null ? null : yPrice(sma50[start + i])]))} />
          </>
        )}

        {/* label of the newest price on the axis */}
        <line className={lastUp ? "last-line up-stroke" : "last-line down-stroke"} x1={MARGIN.left} x2={width - MARGIN.right}
          y1={yPrice(last.close)} y2={yPrice(last.close)} />
        <rect className={lastUp ? "tag-up" : "tag-down"} x={width - MARGIN.right + 2} y={yPrice(last.close) - 10} width={MARGIN.right - 4} height={20} rx="3" />
        <text className="tag-text" x={width - MARGIN.right + 8} y={yPrice(last.close) + 4}>{last.close.toFixed(decimals)}</text>

        {/* crosshair */}
        {hover && (
          <g className="crosshair">
            <line x1={xDay(hover.index)} x2={xDay(hover.index)} y1={MARGIN.top} y2={MARGIN.top + plotH} />
            {hover.y > MARGIN.top && hover.y < MARGIN.top + priceH && (
              <>
                <line x1={MARGIN.left} x2={width - MARGIN.right} y1={hover.y} y2={hover.y} />
                <rect className="tag-neutral" x={width - MARGIN.right + 2} y={hover.y - 10} width={MARGIN.right - 4} height={20} rx="3" />
                <text className="tag-text" x={width - MARGIN.right + 8} y={hover.y + 4}>{priceAt(hover.y).toFixed(decimals)}</text>
              </>
            )}
          </g>
        )}
      </svg>
    </div>
  );
}
