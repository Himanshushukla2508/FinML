// App.jsx  -  the whole page. It loads the data once, then shows one of two tabs:
//   Markets        watchlist (indices + stocks) | price chart | what each model says
//   Model results  the 3 x 3 comparison for both questions + what the models looked at
import { useEffect, useState } from "react";
import { get } from "./api.js";
import Comparison from "./components/Comparison.jsx";
import FeatureBars from "./components/FeatureBars.jsx";
import Markets from "./components/Markets.jsx";
import TopBar from "./components/TopBar.jsx";

export default function App() {
  const [meta, setMeta] = useState(null);
  const [summary, setSummary] = useState(null);
  const [stocks, setStocks] = useState(null);
  const [indices, setIndices] = useState([]);
  const [features, setFeatures] = useState({});
  const [error, setError] = useState("");
  const [tab, setTab] = useState("markets");
  const [target, setTarget] = useState("nifty");     // which question the Model results page shows
  const [theme, setTheme] = useState(() => {
    try {
      // 1) the choice the user made before, 2) otherwise the computer's own setting, 3) dark
      const saved = localStorage.getItem("theme");
      if (saved) return saved;
      return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    } catch {
      return "dark";
    }
  });

  // Apply the theme to the whole page (the CSS reads  data-theme="dark" / "light").
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch {
      /* private browsing: ignore */
    }
  }, [theme]);

  // Load everything once when the page opens.
  useEffect(() => {
    Promise.all([get("/api/meta"), get("/api/summary"), get("/api/stocks"), get("/api/indices"), get("/api/features")])
      .then(([m, s, list, idx, f]) => {
        setMeta(m);
        setSummary(s);
        setStocks(list);
        setIndices(idx);
        setFeatures(f);
      })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div className="app">
      <TopBar tab={tab} onTab={setTab} meta={meta} theme={theme}
        onTheme={() => setTheme(theme === "dark" ? "light" : "dark")} />

      <div className="content">
        {error && (
          <div className="box error">
            <b>Could not load the results.</b> {error}
          </div>
        )}
        {!error && !summary && <div className="skeleton page-skeleton" />}

        {summary && stocks && tab === "markets" && (
          <Markets stocks={stocks} indices={indices} summary={summary} meta={meta} />
        )}
        {summary && tab === "results" && (
          <>
            <Comparison summary={summary} target={target} onTarget={setTarget} />
            <FeatureBars features={features} summary={summary} target={target} />
          </>
        )}
      </div>

      <footer>
        FinML is a learning project, not financial advice. Predictions shown are backtests on past data.
      </footer>
    </div>
  );
}
