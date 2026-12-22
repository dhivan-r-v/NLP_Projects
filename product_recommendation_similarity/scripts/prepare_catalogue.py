"""Build data/catalogue.csv from the raw dataset.

Repeats the notebook's cleaning so that row N here is vector N in the model,
then keeps the display details the notebook dropped: image, link, price, rating.

Run from the project folder: python -m scripts.prepare_catalogue
"""

import re
import sys

import pandas as pd

from backend.config import CATALOGUE_FILE, MODEL_PRODUCTS, RAW_DATASET
from backend.core.text import clean_text

TEXT_COLUMNS = ["name", "main_category", "sub_category"]


def number(column: pd.Series) -> pd.Series:
    """'₹1,274' -> 1274.0. Text such as 'Only 2 left in stock.' becomes empty."""
    return pd.to_numeric(column.str.replace(r"[₹,]", "", regex=True), errors="coerce")


def rating(column: pd.Series) -> pd.Series:
    """Some rating cells hold prices, so accept plain numbers from 0 to 5 only."""
    values = pd.to_numeric(column, errors="coerce")
    return values.where(values.between(0, 5))


def department_label(name: str) -> str:
    label = name[:1].upper() + name[1:]
    return re.sub(r"^Tv\b", "TV", label)


def build(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cleaned = raw[TEXT_COLUMNS].map(clean_text, na_action="ignore")
    cleaned = cleaned.replace("", pd.NA).dropna()
    cleaned = cleaned[~cleaned.apply(lambda column: column.str.lower()).duplicated()]

    kept = raw.loc[cleaned.index]
    catalogue = pd.DataFrame({
        "name": kept["name"].str.split().str.join(" "),
        "department": kept["main_category"].map(department_label),
        "category": kept["sub_category"],
        "price": number(kept["discount_price"]).fillna(number(kept["actual_price"])),
        "list_price": number(kept["actual_price"]),
        "rating": rating(kept["ratings"]),
        "rating_count": number(kept["no_of_ratings"]).astype("Int64"),
        # A third of the image links contain a segment Amazon no longer serves.
        "image": kept["image"].str.replace(r"/images/W/[^/]+/images/", "/images/", regex=True),
        "link": kept["link"],
    }).reset_index(drop=True)
    catalogue.index.name = "id"
    return catalogue, cleaned.reset_index(drop=True)


def main() -> None:
    if not RAW_DATASET.exists():
        sys.exit(f"Dataset not found: {RAW_DATASET}")

    catalogue, cleaned = build(pd.read_csv(RAW_DATASET, dtype=str))
    trained_on = pd.read_csv(MODEL_PRODUCTS, usecols=TEXT_COLUMNS, dtype=str, keep_default_na=False)
    if not cleaned[TEXT_COLUMNS].astype(object).equals(trained_on[TEXT_COLUMNS].astype(object)):
        sys.exit("The dataset does not match saved_models/products.csv. "
                 "Use the dataset the model was trained on, or retrain the model.")

    catalogue.to_csv(CATALOGUE_FILE, encoding="utf-8")
    print(f"Saved {len(catalogue):,} products to {CATALOGUE_FILE}")


if __name__ == "__main__":
    main()
