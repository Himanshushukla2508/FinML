# 12 · Limitations and roadmap

Phase-1 delivered a tested pipeline, a website and a complete run on real data for both questions. The results are a fair backtest with known gaps, listed here so nobody reads more into them than they hold.

## Known limitations

| Limitation | Effect on the results |
| --- | --- |
| **Survivorship bias:** all 60 companies still exist today | Companies that failed during 2017–2025 are missing. This affects all models equally. |
| **Overlapping answers:** examples are 5 days apart while each answer looks 20 days ahead | There are far fewer independent examples than the 21,527 rows suggest, so small AUC gaps are less certain than they look. |
| **Four test years**, and much of the sector edge comes from 2023 | The fundamental edge is a weak hint, not a proven effect. |
| **Dividends:** stock prices are dividend-adjusted, index levels are price-only | High-dividend stocks get a small head start in both answers. |
| **Healthcare benchmark:** NIFTY Pharma is used for 3 hospital chains (Apollo Hospitals, Max Healthcare, Fortis) | Question 2 is less exact for those three. |
| **Only yearly reports**, made public after a fixed 90 days | Quarterly results and the real filing dates are not used. |
| **Default model settings:** step 6 was not run | A tuned model might score differently. |
| **One shuffle** in the leak check | The range of chance results is not measured yet. |
| **No trading costs;** website predictions come from one backtest day | Not a live forecast and not a trading strategy. |
| **Website:** the Model results bar chart puts all bars in one group; not yet tested in Firefox, Safari, on a real phone or with a screen reader | Presentation only; the grid and tables are correct. |

## Phase-2 plan

1. Run step 6 for all three models and repeat the full 216-run comparison with the tuned settings.
2. Repeat the leak check with about twenty different shuffles, and report a per-day AUC that removes the effect of good and bad months.
3. Fix the bar chart and test the website on more browsers and a real phone.
4. If time allows: add quarterly results, an ensemble of the three models, and a simple portfolio test that includes trading costs.

---

Previous: [11 · Troubleshooting](11_troubleshooting.md) · Back to the [README](../README.md)
