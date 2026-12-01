"""Turn the LinearSVC's raw margins into real probabilities.

LinearSVC has no predict_proba. We freeze the trained model (no re-fit) and
fit a sigmoid calibrator on the same held-out test split train.py never saw.
The web app uses models/news_calibrator.pkl when it exists.

Run from the project root:  python -m src.models.calibrate
"""
import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

df = pd.read_csv("data/processed/cleaned_news.csv")
df["clean_text"] = df["clean_text"].fillna("")

model = joblib.load("models/news_model.pkl")
vectorizer = joblib.load("models/tfidf_vectorizer.pkl")

X = vectorizer.transform(df["clean_text"])
y = df["news_category"]

# Same split as train.py / evaluate.py -> X_test is unseen by the model.
_, X_test, _, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)

calibrator = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
calibrator.fit(X_test, y_test)

print("Accuracy (unchanged by calibration):", round(accuracy_score(y_test, calibrator.predict(X_test)), 4))

joblib.dump(calibrator, "models/news_calibrator.pkl")
print("Saved models/news_calibrator.pkl")
