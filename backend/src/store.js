// store.js  -  reads the files made by the Python code, and remembers them.
//
// Reading and parsing a file on every request is slow. So we keep each file in memory
// and only read it again when the file has CHANGED on disk (its "modified time" is newer).
// That means: run the Python part again, and the website shows the new numbers
// without restarting the server.

const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..", "..");
const RESULTS_DIR = path.join(ROOT, "results");
const PRICES_DIR = path.join(ROOT, "data", "raw", "prices");

// file path -> { mtimeMs, value }
const cache = new Map();

// Return a cached value, or build it with `load()` when the file is new or changed.
function cached(file, load) {
  let stat;
  try {
    stat = fs.statSync(file);
  } catch {
    return null; // file does not exist (yet)
  }
  const hit = cache.get(file);
  if (hit && hit.mtimeMs === stat.mtimeMs) return hit.value;
  const value = load(file);
  cache.set(file, { mtimeMs: stat.mtimeMs, value });
  return value;
}

// One JSON file from results/ (summary.json, stocks.json, features.json). null if missing.
function readResults(name) {
  return cached(path.join(RESULTS_DIR, name), (file) => JSON.parse(fs.readFileSync(file, "utf8")));
}

// One price CSV as a list of candles. null if the file is missing.
// CSV columns: Date,Open,High,Low,Close,Volume
function readPrices(fileName) {
  const file = path.join(PRICES_DIR, path.basename(fileName)); // basename = no folder tricks
  return cached(file, (f) => {
    const lines = fs.readFileSync(f, "utf8").trim().split("\n").slice(1);
    return lines
      .map((line) => {
        const c = line.split(",");
        return {
          date: c[0].slice(0, 10),
          open: Number(Number(c[1]).toFixed(2)),
          high: Number(Number(c[2]).toFixed(2)),
          low: Number(Number(c[3]).toFixed(2)),
          close: Number(Number(c[4]).toFixed(2)),
          volume: Number(c[5]) || 0,
        };
      })
      .filter((p) => Number.isFinite(p.close)); // skip broken lines
  });
}

module.exports = { readResults, readPrices, RESULTS_DIR, PRICES_DIR };
