// labels.js  -  friendly names, colours and small helper functions used all over the page.

export const DATA_TYPES = ["technical", "fundamental", "both"];
export const MODELS = ["xgboost", "lstm", "transformer"];

export const DATA_TYPE_LABEL = {
  technical: "Technical",
  fundamental: "Fundamental",
  both: "Both together",
};
export const DATA_TYPE_HINT = {
  technical: "price & volume patterns",
  fundamental: "company financials",
  both: "price patterns + financials",
};
export const MODEL_LABEL = { xgboost: "XGBoost", lstm: "LSTM", transformer: "Transformer" };
export const MODEL_COLOR = { xgboost: "#2962ff", lstm: "#26a69a", transformer: "#ff9800" };

// The metrics the user can switch between on the Model Results page.
//   neutral = the value that means "no skill" (the red dashed line)
export const METRICS = {
  roc_auc: { label: "AUC", neutral: 0.5, digits: 3, hint: "AUC = how well the model puts stocks that really beat the index above those that did not. 0.50 = coin flip, 1.00 = perfect." },
  accuracy: { label: "Accuracy", neutral: 0.5, percent: true, digits: 1, hint: "Share of yes/no answers that were right. Compare it with “always say the common answer”, because in some years most stocks beat the index." },
};

// Colours of the two kinds of input (used in "What the models looked at").
export const GROUP_LABEL = { technical: "Technical", fundamental: "Fundamental" };
export const GROUP_COLOR = { technical: "#2962ff", fundamental: "#f59f00" };

// Friendly names for the inputs shown in the "what the model used" panel.
export const FEATURE_LABEL = {
  ret_1d: "1-day change", ret_5d: "5-day change", ret_20d: "20-day change", ret_60d: "60-day change",
  ret_120d: "120-day change", volatility_10d: "10-day volatility", rsi_14: "RSI (14)",
  macd_hist: "MACD", bollinger_pos: "Bollinger position", sma20_gap: "Gap to 20-day average",
  volume_ratio: "Volume vs normal", range_pct: "Daily high-low range", rel_ret_1d: "1-day vs NIFTY",
  rel_ret_20d: "20-day vs NIFTY", rel_ret_60d: "60-day vs NIFTY", sector_rel_ret_20d: "20-day vs sector",
  dist_high_120d: "Distance below 120-day high", market_ret_20d: "NIFTY 20-day change",
  market_vol_20d: "NIFTY volatility", sales_growth: "Sales growth", profit_growth: "Profit growth",
  operating_margin: "Operating margin", net_margin: "Net margin", roe: "Return on equity",
  debt_to_equity: "Debt / equity", interest_cover: "Interest cover", cash_flow_margin: "Cash-flow margin",
  is_bank: "Is a bank", cash_flow_missing: "Cash flow missing", earnings_yield: "Earnings yield (cheapness)",
  book_to_price: "Book / price (cheapness)", sales_to_price: "Sales / price (cheapness)",
};

// ------------------------------------------------------------------ helpers --
// 0.5234 -> "52.3%"
export const pct = (x, digits = 1) => (x == null ? "–" : `${(x * 100).toFixed(digits)}%`);
// 0.0123 -> "+1.2%"   (always shows the sign)
export const signedPct = (x, digits = 2) => (x == null ? "–" : `${x >= 0 ? "+" : ""}${(x * 100).toFixed(digits)}%`);
// A model's chance: whole percent, but one decimal close to 50% (so 49.6% "No" never shows as "50%")
export const chance = (p) => (p == null ? "–" : pct(p, Math.abs(p - 0.5) < 0.005 ? 1 : 0));
// 1234.5 -> "1,234.50"
export const money = (x) => (x == null ? "–" : x.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
// "TCS.NS" -> "TCS"
export const shortTicker = (t) => t.replace(".NS", "");

// Show one metric value the right way (percent or plain number).
export function formatMetric(key, value) {
  if (value == null) return "–";
  const m = METRICS[key];
  return m.percent ? `${(value * 100).toFixed(m.digits)}%` : value.toFixed(m.digits);
}

// The question of a target, for one stock:  "nifty" -> "beat NIFTY 50",  "sector" -> "beat NIFTY IT"
export function questionFor(target, stock, meta) {
  if (target === "nifty") return `beat ${meta?.benchmark || "NIFTY 50"}`;
  return `beat ${stock?.sector_index || "its sector index"}`;
}

// The 3 probabilities (XGBoost, LSTM, Transformer) of one stock for one question and one data type.
export function probabilities(stock, target, dataType = "both") {
  return stock?.prediction?.[target]?.[dataType] || {};
}

// Average of the 3 models' probabilities (or null if there is no prediction).
export function averageVote(stock, target, dataType = "both") {
  const values = Object.values(probabilities(stock, target, dataType)).filter((v) => v != null);
  return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
}

// The AUC of one experiment (question + data type + model), averaged over all test years and seeds.
export function experimentAuc(summary, target, dataType, model) {
  const cell = summary?.by_target?.[target]?.cells?.find((c) => c.data_type === dataType && c.model === model);
  return cell?.roc_auc ?? null;
}
