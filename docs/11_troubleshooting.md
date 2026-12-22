# 11 · Troubleshooting

Most problems print a message that names the fix. The tables below list those messages by stage, with the cause and what to do.

## Website and API

| Message or symptom | Cause | Fix |
| --- | --- | --- |
| "Cannot reach the backend. Is it running?" | The API server is not running | `cd backend && npm start`, then reload the page |
| "No results yet. Run the Python part first" | `results/*.json` do not exist yet | Run `python run_all.py`, or only step 5 if step 4 has finished |
| The browser shows "Cannot GET /" at `localhost:4000` | `frontend/dist` has not been built (it is not kept in git), so only the API is served | `cd frontend && npm install && npm run build`, then restart the backend |
| **DEMO DATA** badge on the page | Fake demo data is loaded | `python -m ml.make_demo_data --clean`, then run the real pipeline |
| **QUICK TEST** badge on the page | The last export was `step5 --quick` | `python -m ml.step5_export_results` |
| Port 4000 already in use | Another program holds the port | Use another port: `PORT=4100 npm start` (PowerShell: `$env:PORT=4100; npm start`). The dev server's proxy in `vite.config.js` still points to 4000. |
| All bars of the Model results bar chart sit in one group | Known Phase-1 bug in that chart | Read the 3 × 3 grid and the year table, which are correct |

## Data steps

| Message or symptom | Cause | Fix |
| --- | --- | --- |
| "Fake demo data is still in data/. Delete it first" | Step 1 refuses to mix fake and real files | `python -m ml.make_demo_data --clean` |
| "data/raw already holds real files. Demo data will not overwrite them." | `--demo` was run in a folder with real data | Nothing is wrong; the demo protects real data. Use a fresh copy for the demo. |
| "Failed: [...]" after step 1 | A network error, or Yahoo renamed or dropped a symbol | Run step 1 again; it retries only the missing files. If a company keeps failing, replace it in `config.py` with a company of the same sector and add its Screener file (Tata Elxsi replaced LTIMindtree this way). |
| "(!) NIFTY … not found" in step 3 | A sector index file is missing | Step 3 compares that sector with the average of its own stocks; run step 1 again to get the real index |
| "NIFTY 50 prices not found" | Step 1 has not run | `python -m ml.step1_get_prices` |
| "No Excel files found in data/raw/fundamentals" | The Screener exports are elsewhere | Save one export per company in that folder, then `python -m ml.step2_get_fundamentals --check` |
| A company is missing in `--check` | The file name does not match | Name the file after the ticker without `.NS` (for example `TATAELXSI.xlsx`) |
| "missing rows: [...]" for a file | The file is not a complete Screener export | Export the company again with "Export to Excel" |
| "Still missing (n): ..." | No usable file for those companies | Add their files; until then they are skipped in every experiment |
| "No examples could be built" | Prices or reports are missing for every stock | Check steps 1 and 2 first |

## Training

| Message or symptom | Cause | Fix |
| --- | --- | --- |
| Step 4 stopped part-way (sleep, closed window, Ctrl+C) | Interrupted run | Run the same command again; finished runs are skipped |
| Step 4 is slow | The Transformer used about 159 of the 172 minutes on a CPU | Train one question at a time with `--target nifty` or `--target sector`; PyTorch uses a GPU automatically when it finds one |
| "dataset_meta.csv is from an older version" | The dataset predates the current code | `python -m ml.step3_build_dataset` |
| "results/all_runs.csv not found" in step 5 | Step 4 has not run | `python -m ml.step4_train_and_compare` |
| "all_runs.csv is from the older version" | Step 4 ran with older code | `python -m ml.step4_train_and_compare --fresh` |
| Results changed after a quick tuning test | `step6 --quick` wrote `results/best_params.json` | Delete that file, or run step 6 in full |
| The leak check prints a shuffled AUC of 0.58 or more | Information may be leaking from the future | Stop and find the leak before trusting any result; the feature and dataset tests are the first place to look |

## Environment

| Message or symptom | Cause | Fix |
| --- | --- | --- |
| Model tests show "skipped" | PyTorch or XGBoost is not installed | `pip install -r requirements.txt` |
| "running scripts is disabled on this system" when activating the venv | PowerShell's execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use Command Prompt |
| `pip install -r requirements.txt` fails on a newer Python | A package has no build for that Python version yet | Create the venv with Python 3.10, 3.11 or 3.12, the versions the project expects |

---

Previous: [10 · Testing](10_testing.md) · Next: [12 · Limitations and roadmap](12_limitations_and_roadmap.md)
