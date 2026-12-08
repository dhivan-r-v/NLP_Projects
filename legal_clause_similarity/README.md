# Clause Similarity Engine — Legal Clause Classification

A web app that predicts the type of a contract clause. Paste a clause and it returns the predicted
clause type, a confidence and a similarity score, and shows the most similar clauses from the
training set. The model is a Word2Vec similarity index trained in Colab, served by a FastAPI backend.

## Run

Requires Python 3.10 or newer. From this folder:

**Windows (PowerShell)**

```
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m spacy download en_core_web_sm
run_app.bat
```

**macOS / Linux**

```
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -m spacy download en_core_web_sm
venv/bin/python -m uvicorn app:app --port 8003
```

Then open http://127.0.0.1:8003. API docs are at `/docs`.

The first start takes a few seconds while spaCy and the 24 MB model load. On first run NLTK also
downloads its English stopword list.

## How it works

```
clause text ──► clean (lowercase, strip punctuation/digits, spaCy lemmas, drop stopwords)
            ──► average Word2Vec vectors (100 d)
            ──► cosine similarity against 20,636 reference clause vectors
            ──► 15 nearest clauses vote, weighted by similarity ──► predicted type
```

The text cleaning is the same as in training. The model file `legal_similarity_model.pkl` is a
dictionary with four entries:

| Key | Contents |
|---|---|
| `word_vectors` | Word2Vec vector for each of the 6,502 vocabulary words |
| `clause_vectors` | One 100-d vector per reference clause (20,636 × 100) |
| `clause_texts` | The reference clause texts |
| `clause_types` | The clause type of each reference clause (42 types) |

What the app reports:

- **Predicted type**: the type with the most similarity-weighted votes among the 15 nearest clauses.
- **Confidence**: that type's share of the vote.
- **Similarity score**: cosine similarity between the input and the closest clause of that type.
- **Candidate types**: the top five types with their vote share and best similarity.
- **Nearest reference clauses**: the five closest clauses from the training set.

Clause types are shown exactly as they are stored in the model file.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/predict` `{"text": "..."}` | Classify a clause |
| GET | `/api/classes` | List the 42 clause types |
| GET | `/` | Web app |

Example:

```
curl -X POST http://127.0.0.1:8003/api/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "If any provision of this Agreement is held invalid, the remaining provisions shall remain in full force and effect."}'
```

```json
{
  "predicted_class": "Severability",
  "confidence": 1.0,
  "similarity_score": 0.98,
  "class_scores": [...],
  "similar_clauses": [...]
}
```

If none of the words in the text are in the model's vocabulary, the API returns `422` with a message.

## Project structure

```
app.py                        FastAPI app: routes and model loading
engine.py                     Text cleaning, vectorizing and classification
legal_similarity_model.pkl    Trained model (from Colab)
templates/index.html          Web page
static/css/app.css            Styles
static/js/app.js              Front-end logic
requirements.txt
run_app.bat                   Windows launcher
```
