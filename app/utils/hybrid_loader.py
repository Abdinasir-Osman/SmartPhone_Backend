import os
import pandas as pd
import numpy as np
import joblib

BASE_PATH = r"C:\Users\SCRPC\Desktop\RS"

CBF_MATRIX_FILE = os.path.join(BASE_PATH, "CBF_Similarity_Matrix_Weighted.npy")
HYBRID_DATA_FILE = os.path.join(BASE_PATH, "Cleaned_Hybrid_Dataset.csv")
SVD_MODEL_FILE = os.path.join(BASE_PATH, "svd_model.pkl")

# Load similarity matrix
cbf_similarity_weighted = np.load(CBF_MATRIX_FILE, allow_pickle=True)

# Load dataset (keep duplicates as-is)
models_df = pd.read_csv(HYBRID_DATA_FILE)

# Convert numeric fields safely
for col in ["Selling Price", "Original Price", "Rating", "Memory", "Storage"]:
    if col in models_df.columns:
        models_df[col] = pd.to_numeric(models_df[col], errors="coerce").fillna(0)

# Load SVD model
try:
    svd_model = joblib.load(SVD_MODEL_FILE)
except:
    svd_model = None

def load_hybrid_features():
    """Return the raw hybrid DataFrame (duplicates kept)."""
    return models_df

# --- Normalize Price (shared between recommend & orders) ---
def normalize_price(row):
    selling_price = row.get("Selling Price", 0)
    original_price = row.get("Original Price", 0)
    final_price = selling_price if selling_price and selling_price > 1 else original_price
    return round(final_price / 500, 2)  # convert to USD-like unit

__all__ = [
    "cbf_similarity_weighted", "models_df", "svd_model",
    "load_hybrid_features", "normalize_price"
]
