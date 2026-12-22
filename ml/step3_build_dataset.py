"""
STEP 3 of 5  -  build the training examples.

Combines prices (step 1) and fundamentals (step 2) into one table of examples and saves:
    data/processed/dataset.npz        the numbers (technical tables and fundamental tables)
    data/processed/dataset_meta.csv   which stock / which day / what happened next

All the real work is in ml/dataset.py and ml/features.py. This file only starts it.

Run:  python -m ml.step3_build_dataset
"""
from ml.dataset import build_dataset

if __name__ == "__main__":
    build_dataset()
