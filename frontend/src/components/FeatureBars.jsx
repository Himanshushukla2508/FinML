// FeatureBars.jsx  -  "What the models looked at", for ALL three models.
//
// Measured the same way for every model (permutation importance): shuffle one input between the
// test examples and see how much the AUC drops. A bigger drop = the model relied on it more.
// Blue inputs are technical (price and volume), orange inputs are fundamental (company reports).
// From results/features.json (models trained on technical + fundamental data, all test years).
import { useState } from "react";
import { FEATURE_LABEL, GROUP_COLOR, GROUP_LABEL, MODELS, MODEL_LABEL, pct } from "../labels.js";

// One horizontal bar split into the technical share and the fundamental share.
function SplitBar({ groups }) {
  const tech = groups?.technical ?? 0;
  const fund = groups?.fundamental ?? 0;
  if (!tech && !fund) return <span className="muted small">no input made a difference</span>;
  return (
    <span className="split-bar" role="img" aria-label={`technical ${pct(tech, 0)}, fundamental ${pct(fund, 0)}`}>
      <span style={{ width: `${tech * 100}%`, background: GROUP_COLOR.technical }}>{tech >= 0.12 ? pct(tech, 0) : ""}</span>
      <span style={{ width: `${fund * 100}%`, background: GROUP_COLOR.fundamental }}>{fund >= 0.12 ? pct(fund, 0) : ""}</span>
    </span>
  );
}

export default function FeatureBars({ features, summary, target }) {
  const [model, setModel] = useState("xgboost");
  const forTarget = features?.[target];
  if (!forTarget || Object.keys(forTarget).length === 0) return null;

  const chosen = forTarget[model] || Object.values(forTarget)[0];
  const top = chosen.top || [];
  const biggest = Math.max(...top.map((f) => Math.abs(f.importance)), 1e-9);
  const targetLabel = summary.targets.find((t) => t.key === target)?.label;

  return (
    <section className="panel">
      <div className="panel-title">What the models looked at <span className="muted small">{targetLabel} · technical + fundamental data</span></div>
      <p className="muted small">
        For every model we shuffled one input at a time between the test examples and measured how much its AUC dropped.
        A bigger drop means the model relied on that input more. The same test is used for all three models, so they can be compared.
      </p>

      {/* technical vs fundamental, all three models side by side */}
      <div className="split-list">
        <div className="legend small">
          <span><i style={{ background: GROUP_COLOR.technical }} /> {GROUP_LABEL.technical} (price and volume)</span>
          <span><i style={{ background: GROUP_COLOR.fundamental }} /> {GROUP_LABEL.fundamental} (company reports)</span>
        </div>
        {MODELS.filter((m) => forTarget[m]).map((m) => (
          <div className="split-row" key={m}>
            <span className="feature-name">{MODEL_LABEL[m]}</span>
            <SplitBar groups={forTarget[m].groups} />
            <span className="num muted small" title="Total AUC lost when the inputs were shuffled">−{(forTarget[m].total_drop ?? 0).toFixed(3)} AUC</span>
          </div>
        ))}
      </div>

      {/* the top inputs of one model */}
      <div className="panel-title sub-title">
        Top {top.length} inputs of {MODEL_LABEL[model]}
        <div className="segmented" role="group" aria-label="Model">
          {MODELS.filter((m) => forTarget[m]).map((m) => (
            <button key={m} className={m === model ? "seg active" : "seg"} onClick={() => setModel(m)}>{MODEL_LABEL[m]}</button>
          ))}
        </div>
      </div>
      <div className="feature-list">
        {top.map((f) => (
          <div className="feature-row" key={f.feature}>
            <span className="feature-name">
              <i className="dot" style={{ background: GROUP_COLOR[f.group] }} />
              {FEATURE_LABEL[f.feature] || f.feature}
            </span>
            <span className="bar-track">
              <span className="bar-fill" style={{ left: 0, width: `${(Math.max(f.importance, 0) / biggest) * 100}%`, background: GROUP_COLOR[f.group] }} />
            </span>
            <span className="num muted small">{f.importance >= 0 ? "−" : "+"}{Math.abs(f.importance).toFixed(4)}</span>
          </div>
        ))}
      </div>
      <p className="muted small">
        The numbers are the AUC lost when that input was shuffled (averaged over the test years {chosen.years?.join(", ")}).
        If every number is tiny, the model found no strong clue at all, which fits an AUC close to 0.50.
        Importance shows what a model used, not what really moves the stock.
      </p>
    </section>
  );
}
