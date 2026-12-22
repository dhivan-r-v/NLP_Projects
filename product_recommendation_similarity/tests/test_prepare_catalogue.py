import pandas as pd

from scripts.prepare_catalogue import build

COLUMNS = ["name", "main_category", "sub_category", "image", "link",
           "ratings", "no_of_ratings", "discount_price", "actual_price"]


def test_build_parses_values_and_drops_duplicates():
    raw = pd.DataFrame([
        ["Red  Cap", "tv, audio & cameras", "Hats", "https://x/images/W/ABC-T1/images/I/1.jpg", "l1",
         "4.1", "1,204", "₹1,299", "₹2,000"],
        ["red cap", "tv, audio & cameras", "hats", "i2", "l2", "4", "1", "₹1", "₹2"],
        ["Blue Cap", "music", "Hats", "i3", "l3", "₹65", "Only 2 left in stock.", None, "₹500.50"],
    ], columns=COLUMNS)

    catalogue, _ = build(raw)

    assert catalogue["name"].tolist() == ["Red Cap", "Blue Cap"]
    red, blue = catalogue.iloc[0], catalogue.iloc[1]
    assert (red["price"], red["list_price"], red["rating"], red["rating_count"]) == (1299, 2000, 4.1, 1204)
    assert red["image"] == "https://x/images/I/1.jpg"
    assert red["department"] == "TV, audio & cameras"
    assert blue["price"] == 500.5
    assert pd.isna(blue["rating"]) and pd.isna(blue["rating_count"])
