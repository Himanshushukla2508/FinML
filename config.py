"""
config.py  -  ALL settings of FinML live in this one file.

Change a number here and the whole project follows. Nothing else needs editing
for normal use. After you change the company list, the window sizes, the dates
or the label, run step 3 and step 4 again (see docs/How_To_Start.pdf).
"""
from pathlib import Path

PROJECT_NAME = "FinML"

# ------------------------------------------------------------------ folders --
ROOT = Path(__file__).resolve().parent
PRICES_DIR = ROOT / "data" / "raw" / "prices"             # step 1 saves one CSV per stock here
FUNDAMENTALS_DIR = ROOT / "data" / "raw" / "fundamentals" # YOU put one Screener .xlsx per stock here
PROCESSED_DIR = ROOT / "data" / "processed"               # files our code builds (examples, tables)
RESULTS_DIR = ROOT / "results"                            # numbers the website shows
DEMO_MARKER = ROOT / "data" / "DEMO_DATA.txt"             # exists only while FAKE demo data is in use


def price_file(symbol: str) -> Path:
    """Where the price CSV of a symbol lives.  '^NSEI' -> INDEX_NSEI.csv,  'M&M.NS' -> MANDM.NS.csv"""
    safe = symbol.replace("^", "INDEX_").replace("&", "AND")
    return PRICES_DIR / f"{safe}.csv"


# ---------------------------------------------------------------- companies --
# 5 sectors x 12 companies = 60 companies.   (Yahoo ticker, company name, sector)
COMPANIES = [
    # ---- Banking
    ("HDFCBANK.NS",    "HDFC Bank",                           "Banking"),
    ("ICICIBANK.NS",   "ICICI Bank",                          "Banking"),
    ("SBIN.NS",        "State Bank of India",                 "Banking"),
    ("AXISBANK.NS",    "Axis Bank",                           "Banking"),
    ("KOTAKBANK.NS",   "Kotak Mahindra Bank",                 "Banking"),
    ("INDUSINDBK.NS",  "IndusInd Bank",                       "Banking"),
    ("BANKBARODA.NS",  "Bank of Baroda",                      "Banking"),
    ("CANBK.NS",       "Canara Bank",                         "Banking"),
    ("PNB.NS",         "Punjab National Bank",                "Banking"),
    ("IDFCFIRSTB.NS",  "IDFC First Bank",                     "Banking"),
    ("FEDERALBNK.NS",  "Federal Bank",                        "Banking"),
    ("YESBANK.NS",     "Yes Bank",                            "Banking"),
    # ---- FMCG / Consumer Goods
    ("HINDUNILVR.NS",  "Hindustan Unilever",                  "FMCG"),
    ("ITC.NS",         "ITC",                                 "FMCG"),
    ("NESTLEIND.NS",   "Nestle India",                        "FMCG"),
    ("BRITANNIA.NS",   "Britannia Industries",                "FMCG"),
    ("DABUR.NS",       "Dabur India",                         "FMCG"),
    ("MARICO.NS",      "Marico",                              "FMCG"),
    ("GODREJCP.NS",    "Godrej Consumer Products",            "FMCG"),
    ("COLPAL.NS",      "Colgate-Palmolive India",             "FMCG"),
    ("TATACONSUM.NS",  "Tata Consumer Products",              "FMCG"),
    ("VBL.NS",         "Varun Beverages",                     "FMCG"),
    ("EMAMILTD.NS",    "Emami",                               "FMCG"),
    ("PATANJALI.NS",   "Patanjali Foods",                     "FMCG"),
    # ---- Information Technology
    ("TCS.NS",         "Tata Consultancy Services",           "IT"),
    ("INFY.NS",        "Infosys",                             "IT"),
    ("HCLTECH.NS",     "HCL Technologies",                    "IT"),
    ("WIPRO.NS",       "Wipro",                               "IT"),
    ("TECHM.NS",       "Tech Mahindra",                       "IT"),
    ("PERSISTENT.NS",  "Persistent Systems",                  "IT"),
    ("COFORGE.NS",     "Coforge",                             "IT"),
    ("TATAELXSI.NS",   "Tata Elxsi",                          "IT"),   # replaced LTIMindtree (LTIM.NS is gone from Yahoo)
    ("MPHASIS.NS",     "Mphasis",                             "IT"),
    ("OFSS.NS",        "Oracle Financial Services Software",  "IT"),
    ("KPITTECH.NS",    "KPIT Technologies",                   "IT"),
    ("CYIENT.NS",      "Cyient",                              "IT"),
    # ---- Real Estate
    ("DLF.NS",         "DLF",                                 "Real Estate"),
    ("GODREJPROP.NS",  "Godrej Properties",                   "Real Estate"),
    ("OBEROIRLTY.NS",  "Oberoi Realty",                       "Real Estate"),
    ("PHOENIXLTD.NS",  "The Phoenix Mills",                   "Real Estate"),
    ("PRESTIGE.NS",    "Prestige Estates Projects",           "Real Estate"),
    ("SOBHA.NS",       "Sobha",                               "Real Estate"),
    ("BRIGADE.NS",     "Brigade Enterprises",                 "Real Estate"),
    ("LODHA.NS",       "Lodha Developers",                    "Real Estate"),
    ("MAHLIFE.NS",     "Mahindra Lifespace Developers",       "Real Estate"),
    ("SUNTECK.NS",     "Sunteck Realty",                      "Real Estate"),
    ("PURVA.NS",       "Puravankara",                         "Real Estate"),
    ("KOLTEPATIL.NS",  "Kolte-Patil Developers",              "Real Estate"),
    # ---- Healthcare / Pharmaceuticals
    ("SUNPHARMA.NS",   "Sun Pharmaceutical Industries",       "Healthcare"),
    ("DRREDDY.NS",     "Dr. Reddy's Laboratories",            "Healthcare"),
    ("CIPLA.NS",       "Cipla",                               "Healthcare"),
    ("DIVISLAB.NS",    "Divi's Laboratories",                 "Healthcare"),
    ("APOLLOHOSP.NS",  "Apollo Hospitals Enterprise",         "Healthcare"),
    ("MAXHEALTH.NS",   "Max Healthcare Institute",            "Healthcare"),
    ("FORTIS.NS",      "Fortis Healthcare",                   "Healthcare"),
    ("LUPIN.NS",       "Lupin",                               "Healthcare"),
    ("AUROPHARMA.NS",  "Aurobindo Pharma",                    "Healthcare"),
    ("ZYDUSLIFE.NS",   "Zydus Lifesciences",                  "Healthcare"),
    ("TORNTPHARM.NS",  "Torrent Pharmaceuticals",             "Healthcare"),
    ("ALKEM.NS",       "Alkem Laboratories",                  "Healthcare"),
]
# A company with a short history (Lodha 2021, Max Healthcare 2020 ...) simply gets no
# examples for the dates before its data starts. That is fine.
TICKERS = [c[0] for c in COMPANIES]
NAMES = {c[0]: c[1] for c in COMPANIES}
SECTORS = {c[0]: c[2] for c in COMPANIES}
BANK_SECTOR = "Banking"          # banks report differently, so they get an "is_bank" flag

BENCHMARK = "^NSEI"              # NIFTY 50 index (the whole market)
BENCHMARK_NAME = "NIFTY 50"

# Every sector is compared with its own NSE sector index (Yahoo symbol, display name).
# NSE has no long-running healthcare index on Yahoo, so Healthcare uses NIFTY Pharma
# (9 of our 12 Healthcare companies are drug makers).
# If a sector index cannot be downloaded, step 3 uses the average of that sector's
# own stocks instead and prints a warning, so the project still works.
SECTOR_INDEX = {
    "Banking":     ("^NSEBANK",   "NIFTY Bank"),
    "FMCG":        ("^CNXFMCG",   "NIFTY FMCG"),
    "IT":          ("^CNXIT",     "NIFTY IT"),
    "Real Estate": ("^CNXREALTY", "NIFTY Realty"),
    "Healthcare":  ("^CNXPHARMA", "NIFTY Pharma"),
}
# all indices, in the order the watchlist shows them: (symbol, name, sector or None)
INDICES = [(BENCHMARK, BENCHMARK_NAME, None)] + [(sym, name, sector) for sector, (sym, name) in SECTOR_INDEX.items()]

# -------------------------------------------------------------------- dates --
# We start in 2017 so that the first yearly reports (FY2017) are covered.
START_DATE = "2017-01-01"
END_DATE = "2025-12-31"
TEST_YEARS = [2022, 2023, 2024, 2025]     # each test year is predicted using ONLY earlier data

# ------------------------------------------------------ what we predict -------
WINDOW = 60              # the models look at the last 60 trading days of technical data
HORIZON = 20             # ...and predict 20 trading days (about 1 month) ahead
SAMPLE_EVERY = 5         # one example per stock every 5 trading days
FIRST_SAMPLE_OFFSET = 190  # skip the first 190 trading days (the 120-day features need time to warm up)

# FUND_REPORTS = how many yearly reports one example contains.
# Screener only gives about 10 years, and an example needs this many PUBLIC reports,
# so a bigger number means a later first example (= less training data). 2 is a good balance.
FUND_REPORTS = 2
REPORT_LAG_DAYS = 90     # a yearly report is treated as public 90 days after the year ends

# TARGETS = the two yes/no questions. Every model is trained separately for each one.
#   "nifty"  -> "Will this stock beat the NIFTY 50 over the next 20 trading days?"
#   "sector" -> "Will this stock beat ITS OWN SECTOR INDEX over the next 20 trading days?"
#               (an HDFC Bank example is compared with NIFTY Bank, a TCS example with NIFTY IT ...)
# "beat" = the stock's % change over the 20 days is bigger than the index's % change.
TARGETS = {
    "nifty": "Beats NIFTY 50",
    "sector": "Beats its sector index",
}

# ---------------------------------------------------------------- outliers ---
BAD_TICK_JUMP = 0.40     # a 1-day move above 40% that reverses the next day is a bad data point
WINSOR_LOW = 1.0         # extreme values are cut at the 1st and 99th percentile of the TRAINING data
WINSOR_HIGH = 99.0
SCALE_CLIP = 5.0         # after scaling, nothing may be further than 5 standard deviations from 0

# -------------------------------------------------------------- validation ---
# 20 trading days can be up to ~30 calendar days, so we keep a 35-day safety gap.
EMBARGO_DAYS = 35
VAL_FRACTION = 0.15      # the last 15% of the training dates decide when to stop training
REFIT_ON_FULL = True     # after finding the best stopping point, retrain on ALL training rows

# ---------------------------------------------------------------- training ---
SEEDS = [0, 1, 2]        # every experiment is repeated with 3 random seeds
MAX_EPOCHS = 30          # LSTM / Transformer: upper limit (early stopping usually stops sooner)
PATIENCE = 5
GRAD_CLIP = 1.0          # stops a neural network from taking one giant wrong step

# Default settings ("hyperparameters") of the three models. The optional step 6 tries a few others
# on the validation data and saves the winners in results/best_params.json, which then wins.
DEFAULT_PARAMS = {
    "xgboost": {
        "max_depth": 4,            # how deep one tree may grow (small = simple = harder to overfit)
        "learning_rate": 0.05,     # how much each new tree is allowed to change the answer
        "min_child_weight": 5,     # a leaf must hold enough examples
        "colsample_bytree": 0.8,   # every tree sees a random 80% of the columns
    },
    "lstm": {
        "hidden": 32,              # size of the LSTM memory
        "dropout": 0.3,            # share of the memory switched off at random while training
        "lr": 0.001,               # learning rate: how big each training step is
    },
    "transformer": {
        "d_model": 32,             # size of the vector that describes one day
        "layers": 2,               # how many attention layers are stacked
        "dropout": 0.2,
        "lr": 0.001,
    },
}

# ------------------------------------------------------- feature importance --
# "What did the model look at?" is measured the same way for all three models:
# shuffle one input between examples and see how much the AUC drops (permutation importance).
IMPORTANCE_ROWS = 2000   # test examples used for it (more = slower, a little more precise)
