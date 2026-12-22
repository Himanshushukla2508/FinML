"""
run_all.py  -  run the whole machine-learning part with one command.

    python run_all.py                  real data: steps 1 to 5
    python run_all.py --demo           FAKE data, quick test (no internet needed)
    python run_all.py --skip-download  prices are already in data/raw/prices
    python run_all.py --tune           also run the optional step 6 (tune all 3 models) before training

Steps:  1 prices -> 2 fundamentals -> 3 build examples -> (6 tune) -> 4 train 9 experiments x 2 questions -> 5 export
"""
import argparse
import subprocess
import sys


def run(*args):
    """Run  python -m ml.<something>  and stop everything if it fails."""
    print("\n" + "=" * 70 + "\n  python -m " + " ".join(args) + "\n" + "=" * 70)
    if subprocess.call([sys.executable, "-m", *args]) != 0:
        sys.exit(f"\nStopped: '{args[0]}' failed. Read the error above, fix it, then run again.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="use fake data and a quick run")
    ap.add_argument("--quick", action="store_true", help="quick training run (numbers are meaningless)")
    ap.add_argument("--skip-download", action="store_true", help="prices are already downloaded")
    ap.add_argument("--tune", action="store_true", help="also tune the 3 models (optional step 6)")
    args = ap.parse_args()

    quick = ["--quick"] if (args.demo or args.quick) else []
    if args.demo:
        run("ml.make_demo_data")
    elif not args.skip_download:
        run("ml.step1_get_prices")
    run("ml.step2_get_fundamentals")         # offline and quick: reads the Excel files
    run("ml.step3_build_dataset")
    if args.tune:
        run("ml.step6_tune_models", *quick)
    run("ml.step4_train_and_compare", *quick)
    run("ml.step5_export_results", *quick)
    print("\nAll done. Now start the website: see docs/How_To_Start.pdf (Part 1, step 1).")


if __name__ == "__main__":
    main()
