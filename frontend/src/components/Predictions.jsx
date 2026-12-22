// Predictions.jsx  -  under the chart: what EACH model says about the chosen stock.
//
// Two questions, one card each:
//   Will it beat the NIFTY 50 over the next 20 trading days?
//   Will it beat its own sector index (for example NIFTY IT for TCS)?
// In every card: XGBoost, LSTM and Transformer, each with its chance, its Yes / No answer, and
// its AUC (how good that model was at this question over all test years: 0.50 = coin flip).
import { useState } from "react";
import {
  DATA_TYPES, DATA_TYPE_HINT, DATA_TYPE_LABEL, MODELS, MODEL_LABEL, averageVote, experimentAuc, pct,
  chance, probabilities, questionFor, shortTicker,
} from "../labels.js";

// A bar that starts in the middle (50% = "no idea"): to the right = Yes, to the left = No.
function CentreBar({ p, label }) {
  return (
    <span className="bar-track" role="img" aria-label={label}>
      <span className="bar-mid" />
      {p != null && (
        <span className={"bar-fill " + (p >= 0.5 ? "bar-up" : "bar-down")}
          style={p >= 0.5 ? { left: "50%", width: `${(p - 0.5) * 100}%` } : { left: `${p * 100}%`, width: `${(0.5 - p) * 100}%` }} />
      )}
    </span>
  );
}

// The AUC as a small coloured chip: green = clearly better than a coin flip, grey = about a coin flip.
function AucChip({ auc }) {
  if (auc == null) return <span className="auc-chip">–</span>;
  const cls = auc >= 0.52 ? "auc-good" : auc < 0.48 ? "auc-bad" : "";
  return <span className={"auc-chip " + cls} title="AUC over all test years. 0.50 = coin flip">{auc.toFixed(3)}</span>;
}

function VerdictCard({ stock, summary, meta, target, dataType }) {
  const probs = probabilities(stock, target, dataType);
  const yes = MODELS.filter((m) => probs[m] != null && probs[m] >= 0.5).length;
  const answered = MODELS.filter((m) => probs[m] != null).length;
  const average = averageVote(stock, target, dataType);
  const actual = stock.prediction?.actual?.[target];
  const question = questionFor(target, stock, meta);

  return (
    <div className="verdict-card">
      <div className="verdict-head">
        <b>Will {shortTicker(stock.ticker)} {question}?</b>
        {answered > 0 && <span className={"verdict " + (yes * 2 > answered ? "score-up" : "score-down")}>{yes} of {answered} say Yes</span>}
      </div>

      <div className="table-wrap">
        <table className="verdict-table">
          <thead>
            <tr><th>Model</th><th className="bar-col">Chance</th><th></th><th>Says</th><th>AUC</th></tr>
          </thead>
          <tbody>
            {MODELS.map((m) => {
              const p = probs[m];
              return (
                <tr key={m}>
                  <td className="pred-model">{MODEL_LABEL[m]}</td>
                  <td className="bar-col"><CentreBar p={p} label={`${MODEL_LABEL[m]} ${pct(p, 0)}`} /></td>
                  <td className={"num " + (p == null ? "" : p >= 0.5 ? "up" : "down")}>{chance(p)}</td>
                  <td>{p == null ? "–" : <span className={"yesno " + (p >= 0.5 ? "score-up" : "score-down")}>{p >= 0.5 ? "Yes" : "No"}</span>}</td>
                  <td><AucChip auc={experimentAuc(summary, target, dataType, m)} /></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="verdict-foot small">
        <span>Average chance <b className={average >= 0.5 ? "up" : "down"}>{pct(average, 1)}</b></span>
        {actual != null && (
          <span>What really happened: <b className={actual ? "up" : "down"}>{actual ? "it did beat it" : "it did not beat it"}</b></span>
        )}
      </div>
    </div>
  );
}

export default function Predictions({ stock, summary, meta }) {
  const [dataType, setDataType] = useState("both");
  const prediction = stock.prediction;
  const horizon = meta?.horizon_days ?? 20;

  return (
    <section className="panel predictions">
      <div className="panel-title">
        What each model says about {stock.name}
        <div className="segmented" role="group" aria-label="Kind of data the models used">
          {[...DATA_TYPES].reverse().map((dt) => (
            <button key={dt} className={dt === dataType ? "seg active" : "seg"} onClick={() => setDataType(dt)}
              title={DATA_TYPE_HINT[dt]}>{DATA_TYPE_LABEL[dt]}</button>
          ))}
        </div>
      </div>

      {!prediction ? (
        <p className="muted pad">No prediction for this company (missing price or financial data).</p>
      ) : (
        <>
          <p className="muted small">
            Each model was asked on <b>{prediction.date}</b> (the newest day of the last test year): will the stock do
            better than the index over the next {horizon} trading days? Its chance above 50% means “Yes”.
            Models trained on <b>{DATA_TYPE_LABEL[dataType].toLowerCase()}</b> data ({DATA_TYPE_HINT[dataType]}).
          </p>
          <div className="verdict-grid">
            {(meta?.targets || []).map((t) => (
              <VerdictCard key={t.key} stock={stock} summary={summary} meta={meta} target={t.key} dataType={dataType} />
            ))}
          </div>
          <p className="muted small">
            <b>AUC</b> = how good that model was at this question with this kind of data over all test years
            (0.50 = coin flip, higher = better). A “Yes” from a model with an AUC near 0.50 is close to a guess.
            This is a <b>backtest on past data</b>, not a live forecast and not advice.
          </p>
        </>
      )}
    </section>
  );
}
