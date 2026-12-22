// api.test.js  -  checks the API answers correctly.   Run:  cd backend && npm test
// Uses Node's built-in test runner (no extra packages). Needs the demo results in results/.

const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const app = require("../server");

// Start the app on a random free port for the tests, and ask it for `url`.
function get(url) {
  return new Promise((resolve, reject) => {
    const server = app.listen(0, () => {
      http
        .get(`http://127.0.0.1:${server.address().port}${url}`, (res) => {
          let body = "";
          res.on("data", (chunk) => (body += chunk));
          res.on("end", () => {
            server.close();
            resolve({ status: res.statusCode, json: JSON.parse(body) });
          });
        })
        .on("error", (e) => {
          server.close();
          reject(e);
        });
    });
  });
}

test("health answers ok", async () => {
  const { status, json } = await get("/api/health");
  assert.strictEqual(status, 200);
  assert.strictEqual(json.ok, true);
});

test("unknown api address is a JSON 404", async () => {
  const { status, json } = await get("/api/nothing-here");
  assert.strictEqual(status, 404);
  assert.ok(json.error);
});

test("an unknown company is a 404, not a crash", async () => {
  const { status } = await get("/api/stocks/DOES-NOT-EXIST/prices");
  assert.ok(status === 404);
});

test("prices come back as candles", async (t) => {
  const stocks = await get("/api/stocks");
  if (stocks.status !== 200) return t.skip("no results yet");
  const first = stocks.json[0].ticker;
  const { status, json } = await get(`/api/stocks/${first}/prices?days=30`);
  assert.strictEqual(status, 200);
  assert.strictEqual(json.prices.length, 30);
  for (const key of ["date", "open", "high", "low", "close", "volume"]) assert.ok(key in json.prices[0]);
});

test("meta names the two questions", async (t) => {
  const { json } = await get("/api/meta");
  if (!json.ready) return t.skip("no results yet");
  assert.deepStrictEqual(json.targets.map((x) => x.key), ["nifty", "sector"]);
});

test("indices come back with NIFTY 50 first, and their candles load", async (t) => {
  const { status, json } = await get("/api/indices");
  assert.strictEqual(status, 200);
  if (json.length === 0) return t.skip("no results yet");
  assert.strictEqual(json[0].name, "NIFTY 50");
  const prices = await get(`/api/indices/${encodeURIComponent(json[0].symbol)}/prices?days=25`);
  assert.strictEqual(prices.status, 200);
  assert.strictEqual(prices.json.prices.length, 25);
});

test("an unknown index is a 404, not a crash", async () => {
  const { status } = await get("/api/indices/NOPE/prices");
  assert.strictEqual(status, 404);
});
