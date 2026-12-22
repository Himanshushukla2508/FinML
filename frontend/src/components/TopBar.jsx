// TopBar.jsx  -  the bar at the top: logo, the two tabs, status badges and the theme button.
export default function TopBar({ tab, onTab, meta, theme, onTheme }) {
  return (
    <header className="topbar">
      <div className="topbar-main">
        <div className="logo">
          <span className="logo-mark">Fin</span>
          <span className="logo-text">FinML</span>
        </div>

        <nav className="tabs" aria-label="Pages">
          <button className={tab === "markets" ? "tab active" : "tab"} onClick={() => onTab("markets")}>Markets</button>
          <button className={tab === "results" ? "tab active" : "tab"} onClick={() => onTab("results")}>Model results</button>
        </nav>

        <div className="badges">
          {meta?.demo && <span className="badge warn">DEMO DATA</span>}
          {meta?.quick && !meta?.demo && <span className="badge warn">QUICK TEST</span>}
          {meta?.ready && (
            <span className="badge" title="The two yes/no questions every model answers">
              Beats {meta.benchmark}? · Beats its sector index? · {meta.horizon_days} trading days
            </span>
          )}
          <button className="icon-btn" onClick={onTheme} aria-label="Switch dark / light theme" title="Switch theme">
            {theme === "dark" ? "☀" : "☾"}
          </button>
        </div>
      </div>
    </header>
  );
}
