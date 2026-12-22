// Comparison.jsx  -  the "Model results" page: which combination of data and model works best?
//
// 0. Choose the question: beat the NIFTY 50, or beat the stock's own sector index
// 1. Key numbers (cards)
// 2. The 3 x 3 heatmap (switch the metric: AUC or accuracy)
// 3. A bar chart of the same numbers
// 4. A plain-language summary
// 5. A table with the result of every test year
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  DATA_TYPES, DATA_TYPE_HINT, DATA_TYPE_LABEL, METRICS, MODELS, MODEL_COLOR, MODEL_LABEL, formatMetric, pct,
} from "../labels.js";

// Find one experiment (data type + model) in the list.
const findCell = (cells, dataType, model) => cells.find((c) => c.data_type === dataType && c.model === model);

// Colour of a heatmap cell: green when better than "no skill", red when worse. Stronger = further away.
function heatColor(metric, value, neutral) {
  if (value == null) return undefined;
  const t = Math.max(-1, Math.min(1, (value - (neutral ?? METRICS[metric].neutral)) / 0.05));
  const alpha = 0.12 + 0.4 * Math.abs(t);
  return t >= 0 ? `rgba(38, 166, 154, ${alpha})` : `rgba(239, 83, 80, ${alpha})`;
}

export default function Comparison({ summary, target, onTarget }) {
  const [metric, setMetric] = useState("roc_auc");
  const info = METRICS[metric];
  const part = summary.by_target[target] || Object.values(summary.by_target)[0];
  const { cells } = part;
  const baseline = part.momentum_baseline;
  // For accuracy, "no skill" is NOT 50%: always giving the most common answer already scores this.
  const neutral = metric === "accuracy" ? part.majority_accuracy ?? 0.5 : info.neutral;
  const targetLabel = summary.targets.find((t) => t.key === target)?.label;

  // Best experiment for the chosen metric.
  const ranked = [...cells].filter((c) => c[metric] != null).sort((a, b) => b[metric] - a[metric]);
  const best = ranked[0];
  const beatBaseline = baseline ? cells.filter((c) => c[metric] != null && c[metric] > baseline[metric]).length : null;

  // Data for the bar chart: one group per data type, one bar per model.
  const scale = info.percent ? 100 : 1;
  const chartData = DATA_TYPES.map((dt) => {
    const row = { name: DATA_TYPE_LABEL[dt] };
    MODELS.forEach((m) => {
      const cell = findCell(cells, dt, m);
      row[MODEL_LABEL[m]] = cell?.[metric] != null ? Number((cell[metric] * scale).toFixed(info.percent ? 2 : 4)) : null;
    });
    return row;
  });
  const values = chartData.flatMap((r) => MODELS.map((m) => r[MODEL_LABEL[m]])).filter((v) => v != null);
  const lowest = Math.min(...values, neutral * scale);
  const highest = Math.max(...values, neutral * scale);
  const room = (highest - lowest) * 0.25 || 1;

  const topOf = (list) => [...list].filter((x) => x[metric] != null).sort((a, b) => b[metric] - a[metric])[0];
  const bestType = topOf(part.by_data_type);
  const bestModel = topOf(part.by_model);
  const settings = summary.settings?.[target] || {};
  const tuned = MODELS.filter((m) => settings[m] === "tuned");

  return (
    <div className="results">
      {/* ---------- 0. which question */}
      <section className="panel question-bar">
        <div>
          <div className="muted small">Question</div>
          <b>Will the stock {target === "nifty" ? `beat the ${summary.benchmark}` : "beat its own sector index"} over the next {summary.horizon_days} trading days?</b>
          {target === "sector" && (
            <div className="muted small">
              {Object.entries(summary.sector_index).map(([s, name]) => `${s} → ${name}`).join(" · ")}
            </div>
          )}
        </div>
        <div className="segmented big-seg" role="group" aria-label="Question">
          {summary.targets.map((t) => (
            <button key={t.key} className={t.key === target ? "seg active" : "seg"} onClick={() => onTarget(t.key)}>{t.label}</button>
          ))}
        </div>
      </section>

      {/* ---------- 1. key numbers */}
      <div className="kpis">
        <div className="kpi">
          <span className="muted small">Best combination ({info.label})</span>
          <b>{best ? `${DATA_TYPE_LABEL[best.data_type]} · ${MODEL_LABEL[best.model]}` : "–"}</b>
          <span className="kpi-value">{best ? formatMetric(metric, best[metric]) : "–"}</span>
        </div>
        <div className="kpi">
          <span className="muted small">No-ML baseline: 120-day momentum</span>
          <b>“What rose most will keep winning”</b>
          <span className="kpi-value">{baseline ? formatMetric(metric, baseline[metric]) : "–"}</span>
        </div>
        <div className="kpi">
          <span className="muted small">{metric === "accuracy" ? "Always say the common answer" : "Experiments beating the baseline"}</span>
          <b>{metric === "accuracy" ? `${pct(part.pos_rate, 0)} of answers were “Yes”` : beatBaseline == null ? "–" : `${beatBaseline} of ${cells.length}`}</b>
          {metric === "accuracy"
            ? <span className="kpi-value">{formatMetric("accuracy", part.majority_accuracy)}</span>
            : <span className="muted small">on AUC</span>}
        </div>
        <div className="kpi">
          <span className="muted small">Data used</span>
          <b>{summary.stocks} stocks</b>
          <span className="muted small">{summary.examples.toLocaleString()} examples · tests {summary.test_years.join(", ")}</span>
        </div>
      </div>

      {/* ---------- 2. heatmap */}
      <section className="panel">
        <div className="panel-title">
          Which combination works best? <span className="muted small">{targetLabel}</span>
          <div className="segmented" role="group" aria-label="Metric">
            {Object.entries(METRICS).map(([key, m]) => (
              <button key={key} className={key === metric ? "seg active" : "seg"} onClick={() => setMetric(key)}>{m.label}</button>
            ))}
          </div>
        </div>
        <p className="muted small">
          {info.hint} Each box is the average over {summary.test_years.length} test year(s) and several random seeds
          (± = spread between them). Green = better than no skill{metric === "accuracy" ? ` (${formatMetric("accuracy", neutral)} here)` : ""}, red = worse.
        </p>

        <div className="table-wrap">
          <table className="heatmap">
            <thead>
              <tr><th></th>{MODELS.map((m) => <th key={m}>{MODEL_LABEL[m]}</th>)}</tr>
            </thead>
            <tbody>
              {DATA_TYPES.map((dt) => (
                <tr key={dt}>
                  <th>{DATA_TYPE_LABEL[dt]}<small>{DATA_TYPE_HINT[dt]}</small></th>
                  {MODELS.map((m) => {
                    const c = findCell(cells, dt, m);
                    if (!c) return <td key={m}>–</td>;
                    const isBest = best && best.data_type === dt && best.model === m;
                    const spread = c[`${metric}_std`];
                    return (
                      <td key={m} style={{ background: heatColor(metric, c[metric], neutral) }} className={isBest ? "best" : ""}>
                        <div className="big">{formatMetric(metric, c[metric])}</div>
                        <div className="small muted">± {spread == null ? "–" : formatMetric(metric, spread)}</div>
                        <div className="small muted">AUC {c.roc_auc?.toFixed(3)} · Acc {(c.accuracy * 100).toFixed(1)}%</div>
                        {isBest && <span className="badge-best">best</span>}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* ---------- 3. bar chart */}
      <section className="panel">
        <div className="panel-title">{info.label} by data type and model <span className="muted small">{targetLabel}</span></div>
        <div className="chart-box">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--line)" />
              <XAxis dataKey="name" stroke="var(--muted)" />
              <YAxis domain={[lowest - room, highest + room]} tickCount={5} stroke="var(--muted)" tickFormatter={(v) => Number(v.toFixed(3))} unit={info.percent ? "%" : ""} />
              <Tooltip contentStyle={{ background: "var(--panel)", border: "1px solid var(--line)", color: "var(--text)" }} />
              <Legend />
              <ReferenceLine y={neutral * scale} stroke="#ef5350" strokeDasharray="5 4"
                label={{ value: metric === "accuracy" ? "always the common answer" : "coin flip", position: "insideTopRight", fill: "#ef5350", fontSize: 12 }} />
              {baseline && baseline[metric] != null && (
                <ReferenceLine y={baseline[metric] * scale} stroke="#b388ff" strokeDasharray="2 4"
                  label={{ value: "momentum baseline", position: "insideBottomRight", fill: "#b388ff", fontSize: 12 }} />
              )}
              {MODELS.map((m) => <Bar key={m} dataKey={MODEL_LABEL[m]} fill={MODEL_COLOR[m]} radius={[3, 3, 0, 0]} />)}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* ---------- 4. summary in plain language */}
      <section className="panel">
        <div className="panel-title">What this tells us</div>
        <ul className="plain-list">
          {bestType && <li>Best kind of data on average: <b>{DATA_TYPE_LABEL[bestType.name]}</b> ({info.label} {formatMetric(metric, bestType[metric])}).</li>}
          {bestModel && <li>Best model on average: <b>{MODEL_LABEL[bestModel.name]}</b> ({info.label} {formatMetric(metric, bestModel[metric])}).</li>}
          <li>
            {part.best && part.best.roc_auc - 0.5 < 0.02
              ? "Even the best box is only a little better than a coin flip. That is normal: predicting whether a stock beats an index is very hard, and this is a valid result for a comparison study."
              : "The best box beats a coin flip by a clear margin. Double-check for leaks (python -m ml.step4_train_and_compare --check-leaks) before trusting a gap this big."}
          </li>
          {baseline && <li>A model is only useful if it beats the simple momentum baseline. If it does not, the extra complexity brings nothing.</li>}
          <li>Differences smaller than the “±” spread between seeds are probably just noise.</li>
          <li>Model settings: {tuned.length ? `${tuned.map((m) => MODEL_LABEL[m]).join(", ")} tuned on validation data (step 6)` : "defaults (step 6 tuning not run)"}.</li>
        </ul>
      </section>

      {/* ---------- 5. every test year */}
      <YearTable summary={summary} part={part} metric={metric} neutral={neutral} />
    </div>
  );
}

// The chosen metric for every experiment in every test year.
function YearTable({ summary, part, metric, neutral }) {
  const years = summary.test_years;
  const get = (dt, m, y) => part.by_year.find((r) => r.data_type === dt && r.model === m && r.year === y);
  const base = part.momentum_baseline;
  const yearRow = (y) => part.by_year.find((r) => r.year === y);
  return (
    <section className="panel">
      <details open>
        <summary>{METRICS[metric].label} in each test year</summary>
        <div className="table-wrap">
          <table className="years">
            <thead>
              <tr><th>Data</th><th>Model</th>{years.map((y) => <th key={y}>{y}</th>)}</tr>
            </thead>
            <tbody>
              <tr className="muted-row">
                <td colSpan={2}>Share of “Yes” answers that year</td>
                {years.map((y) => <td key={y}>{pct(yearRow(y)?.pos_rate, 0)}</td>)}
              </tr>
              {DATA_TYPES.flatMap((dt) =>
                MODELS.map((m) => (
                  <tr key={dt + m}>
                    <td>{DATA_TYPE_LABEL[dt]}</td>
                    <td>{MODEL_LABEL[m]}</td>
                    {years.map((y) => {
                      const row = get(dt, m, y);
                      const n = metric === "accuracy" ? row?.baseline_accuracy : neutral;
                      return <td key={y} style={{ background: heatColor(metric, row?.[metric], n) }}>{formatMetric(metric, row?.[metric])}</td>;
                    })}
                  </tr>
                ))
              )}
              {base && (
                <tr className="baseline-row">
                  <td colSpan={2}>Momentum baseline</td>
                  {years.map((y) => <td key={y}>{formatMetric(metric, base.by_year.find((r) => r.year === y)?.[metric])}</td>)}
                </tr>
              )}
              {metric === "accuracy" && (
                <tr className="baseline-row">
                  <td colSpan={2}>Always the common answer</td>
                  {years.map((y) => <td key={y}>{formatMetric("accuracy", yearRow(y)?.baseline_accuracy)}</td>)}
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
