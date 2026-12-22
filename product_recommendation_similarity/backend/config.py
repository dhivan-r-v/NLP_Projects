"""File locations and limits used across the backend."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FRONTEND_DIR = ROOT / "frontend"
RAW_DATASET = ROOT / "data" / "raw" / "AcmeRetail_Products_70000.csv"
CATALOGUE_FILE = ROOT / "data" / "catalogue.csv"

MODEL_DIR = ROOT / "saved_models"
MODEL_PRODUCTS = MODEL_DIR / "products.csv"
WORD2VEC_MODEL = MODEL_DIR / "word2vec.model"
WORD2VEC_VECTORS = MODEL_DIR / "word2vec_vectors.npy"
WORD_WEIGHTS = MODEL_DIR / "word_weights.joblib"

DEFAULT_RESULTS = 10
MAX_RESULTS = 50
MAX_QUERY_LENGTH = 500
