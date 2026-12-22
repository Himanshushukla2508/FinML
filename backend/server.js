// server.js  -  starts the web server.
//
//   cd backend
//   npm install
//   npm start        ->  http://localhost:4000
//
// What it does:
//   /api/...         small JSON API (see src/routes.js)
//   everything else  the website, if it was built (frontend/dist)

const express = require("express");
const cors = require("cors");
const fs = require("fs");
const path = require("path");
const routes = require("./src/routes");

const PORT = process.env.PORT || 4000;
const DIST = path.join(__dirname, "..", "frontend", "dist");

const app = express();
app.use(cors());

// The browser should always ask again, so a new Python run shows up straight away.
app.use("/api", (req, res, next) => {
  res.set("Cache-Control", "no-cache");
  next();
});
app.use("/api", routes);

// Unknown /api address -> a clean JSON error (not an HTML page)
app.use("/api", (req, res) => res.status(404).json({ error: "Unknown API address" }));

// If the website has been built (frontend/dist), serve it too, so ONE command runs everything.
if (fs.existsSync(DIST)) {
  app.use(express.static(DIST));
  console.log("Website found: open http://localhost:" + PORT);
}

// Last safety net: if anything crashes while answering, send a message instead of dying.
app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: "Server error: " + err.message });
});

// Export the app so tests can use it; only start listening when run directly.
if (require.main === module) {
  app.listen(PORT, () => console.log(`API running on http://localhost:${PORT}`));
}
module.exports = app;
