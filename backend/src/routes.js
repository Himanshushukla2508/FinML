// routes.js  -  the web addresses (endpoints) of the API.
//
// The API does NOT train or predict anything. It only reads the files the Python code
// already created and sends them to the website as JSON.

const express = require("express");
const { readResults, readPrices } = require("./store");

const router = express.Router();

const NOT_READY = {
  error: "No results yet. Run the Python part first:  python run_all.py   (see docs/How_To_Start.pdf)",
};

// A tiny helper: send a results file, or a friendly 404 when it does not exist yet.
function sendResults(name) {
  return (req, res) => {
    const data = readResults(name);
    if (data === null) return res.status(404).json(NOT_READY);
    res.json(data);
  };
}

// ?days=N  -> the last N trading days (between 20 and 3000, default 500)
function lastDays(req) {
  return Math.min(Math.max(parseInt(req.query.days, 10) || 500, 20), 3000);
}

// 0) Is the server alive?
router.get("/health", (req, res) => {
  res.json({ ok: true, uptime_seconds: Math.round(process.uptime()) });
});

// 1) Small facts the page needs first: are there results, are they fake / quick, which questions?
router.get("/meta", (req, res) => {
  const summary = readResults("summary.json");
  if (!summary) return res.json({ ready: false });
  const { project, demo, quick, generated_at, horizon_days, test_years, targets, benchmark, sector_index } = summary;
  res.json({ ready: true, project, demo, quick, generated_at, horizon_days, test_years, targets, benchmark, sector_index });
});

// 2) The comparison for both questions (beat NIFTY 50 / beat the sector index)
router.get("/summary", sendResults("summary.json"));

// 3) The list of companies with their newest predictions
router.get("/stocks", sendResults("stocks.json"));

// 4) NIFTY 50 and the 5 sector indices
router.get("/indices", (req, res) => res.json(readResults("indices.json") || []));

// 5) Which inputs each model relied on (per question and model)
router.get("/features", (req, res) => res.json(readResults("features.json") || {}));

// 6) Candles of one company for the chart.   /api/stocks/TCS.NS/prices?days=500
router.get("/stocks/:ticker/prices", (req, res) => {
  const stocks = readResults("stocks.json");
  if (!stocks) return res.status(404).json(NOT_READY);

  // We look the ticker up in our own list, so nobody can ask for an arbitrary file.
  const stock = stocks.find((s) => s.ticker === req.params.ticker);
  if (!stock) return res.status(404).json({ error: "Unknown company" });

  const candles = readPrices(stock.price_file);
  if (!candles) return res.status(404).json({ error: "No price file for this company" });
  res.json({ ...stock, prices: candles.slice(-lastDays(req)) });
});

// 7) Candles of one index.   /api/indices/%5ENSEI/prices?days=500   (%5E is the ^ sign)
router.get("/indices/:symbol/prices", (req, res) => {
  const indices = readResults("indices.json") || [];
  const index = indices.find((i) => i.symbol === req.params.symbol);
  if (!index) return res.status(404).json({ error: "Unknown index" });

  const candles = readPrices(index.price_file);
  if (!candles) return res.status(404).json({ error: "No price file for this index" });
  res.json({ ...index, prices: candles.slice(-lastDays(req)) });
});

module.exports = router;
