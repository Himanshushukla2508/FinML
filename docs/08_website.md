# 08 · Website guide

The website has two tabs: **Markets** shows a price chart for any stock or index with what each model predicted for it, and **Model results** compares the nine experiments for either question.

Open it at <http://localhost:4000> after `npm start` in `backend/` (see [01 · Getting started](01_getting_started.md#4-start-the-website)).

## Top bar

- The FinML logo and the two tabs.
- A badge naming both questions and the 20-trading-day horizon.
- A **DEMO DATA** or **QUICK TEST** warning badge when fake or quick-run results are loaded, so they are never mistaken for real ones.
- The sun/moon button switches between the dark and light themes. The first visit follows the computer's setting; the choice is remembered in the browser.

## Markets tab

### Watchlist (left)

- **Indices:** the NIFTY 50 and the 5 sector indices, with last value, 1-day change and "Expected to beat it": how many of our stocks the models expect to beat that index (44 of 60 for the NIFTY 50 in Phase-1).
- **Stocks:** a search box (name or ticker), sector chips (All, Banking, FMCG, IT, Real Estate, Healthcare) and a sort menu: name, 1-day change, 1-year return, chance to beat NIFTY 50, or chance to beat its sector. Choosing a sector also narrows the indices to the NIFTY 50 and that sector's index.
- Each stock shows its last price, 1-day change and two coloured chances, **vs NIFTY** and **vs sector**: the average of the three models on combined data, green above 50% and red below.

### Price chart

A chart drawn in SVG without a chart library:

- ranges **1M, 3M, 6M, 1Y, 3Y**;
- **Candles**, **Line** or **Area**;
- **Moving averages** (20 and 50 days), with their values in the chart's legend;
- volume bars for stocks (indices have no volume data);
- a crosshair that follows the mouse or finger with the date and price.

The header shows the name, ticker, sector, which indices the stock is compared with, the last price, the 1-day change and the 1-year change.

### What each model says (a stock is selected)

- A switch picks the data the models were trained on: **Both together**, **Fundamental** or **Technical**.
- Two cards ask "Will it beat the NIFTY 50?" and "Will it beat its sector index?" (for example NIFTY IT for TCS).
- Each card lists XGBoost, LSTM and Transformer with:
  - a bar centred on 50%: to the right means "yes", to the left "no";
  - the chance, and the Yes/No answer (50% or more = Yes);
  - the AUC chip of that experiment over all test years: green at 0.52 or more, red under 0.48, grey between.
- The card header counts how many models say Yes; the footer gives the average chance and what really happened.

### Index panel (an index is selected)

"Which of our stocks may beat this index?" lists the stocks compared with it (all 60 for the NIFTY 50, 12 for a sector index), sorted by average chance, with the models' answer and the real outcome. Clicking a stock opens it.

> All predictions on this tab come from one day: the newest example day of the last test year (26 November 2025 in Phase-1). They are backtests, not live forecasts, and not advice.

## Model results tab

1. **Question switch:** Beats NIFTY 50, or Beats its sector index.
2. **Key numbers:** the best experiment, the 120-day momentum baseline, how many experiments beat that baseline, and the data used (stocks, examples, test years).
3. **3 × 3 grid** of data type by model, switchable between **AUC** and **Accuracy**. Cells are green when better than "no skill" and red when worse, with the ± spread between runs and a *best* badge. For accuracy, "no skill" is the majority accuracy, not 50%.
4. **Bar chart** of the same numbers, with the coin-flip and momentum lines. *Known issue:* all nine bars are drawn under the first group instead of three per data type; the grid and the tables are correct.
5. **What this tells us:** a plain-language reading: the best data type, the best model, and whether the best cell is clearly better than a coin flip.
6. **Year table:** every experiment's score in each test year, with the momentum baseline.
7. **What the models looked at:** for each model, one bar split into technical and fundamental importance, and the top 12 inputs of the chosen model (blue = technical, orange = fundamental).

## Screen sizes and errors

- On a desktop the watchlist sits left of the chart. At tablet and phone widths (checked at 1000 px and 390 px) the panels stack, with no sideways scrolling.
- If the API cannot be reached, the page shows **Could not load the results** with the reason, for example "Cannot reach the backend. Is it running?".
- Before any results exist, the API answers "No results yet. Run the Python part first". See [11 · Troubleshooting](11_troubleshooting.md).

---

Previous: [07 · API reference](07_api_reference.md) · Next: [09 · Configuration](09_configuration.md)
