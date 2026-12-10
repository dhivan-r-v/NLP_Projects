# Meaning Search: Semantic Document Similarity

A search system that returns the documents closest in **meaning** to a query, not only the ones that
share its words. FastText word vectors and cosine similarity do the ranking, a TF-IDF keyword search is
included as a baseline, and a FastAPI backend serves a web page that compares the two side by side.

![Architecture](docs/architecture.svg)

## Business understanding

| Question | Answer |
|---|---|
| Problem | Keyword search misses relevant documents that use different words ("hackers" vs "cyberattack"). |
| Goal | Rank documents by meaning, and let the caller choose how many results to return (`top_k`). |
| Success | Higher Precision@k, MRR and nDCG than the TF-IDF baseline on documents held out from training. |
| Constraints | Must work on any text collection, and must handle unseen or misspelled words. |

## Run

Requires Python 3.10 to 3.13 (gensim has no ready-made Windows build for 3.14 yet). From this folder:

**Windows (PowerShell)**

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pip install -e .
python -m semantic_search train
python -m semantic_search serve
```

**macOS / Linux**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
python -m semantic_search train
python -m semantic_search serve
```

Then open http://127.0.0.1:8000. API docs are at `/docs`.

`train` takes about 5 minutes. It reads `data/raw/semantic_search_dataset.csv` and writes the model to
`artifacts/semantic_search_model.pkl` (about 120 MB, not stored in Git) and the metrics to `reports/`.
After that, `serve` only loads the saved model. It never retrains.

Other commands:

```
python -m semantic_search profile                       # data understanding report
python -m semantic_search evaluate                      # re-evaluate the saved model
python -m semantic_search search "how do banks set interest rates" --top-k 5
python -m semantic_search search --method keyword "cheap flights"   # TF-IDF baseline
python -m semantic_search search                        # interactive prompt
pytest                                                  # 48 tests
```

## How it works

```
query ──► preprocess ──► FastText word vectors ──► average ──► query vector ──┐
                                                                              ├─► cosine similarity ─► top_k
document ► preprocess ► FastText word vectors ──► average ──► document vector ┘
```

1. **Preprocess**, identically for documents and queries: lowercase, strip HTML and URLs, tokenize, remove
   stop words. Negations such as "not" and "without" are kept because they change meaning.
2. **FastText** (skip-gram, character n-grams of length 3 to 6) gives every word a vector. A word that never
   appeared in training still gets one, built from its character pieces, so typos and new words work.
3. **Document vector** = the average of its word vectors. The title is repeated twice and the keywords are
   appended, so they count more.
4. **Cosine similarity** between the query vector and every document vector; the highest scores come first.
5. **Baseline**: TF-IDF (1 and 2 word grams) with the same cosine ranking.

Training uses only the 80% training split and never uses the category labels. Evaluation searches only the
20% held-out test split. The saved index covers every document.

## Data

`data/raw/semantic_search_dataset.csv` is a synthetic, perfectly balanced sample: 50,000 documents,
8 domains (technology, health, sports, finance, travel, food, education, automotive), 6,250 each.

| Column | Meaning |
|---|---|
| `doc_id` | Unique document id |
| `title` | Short title |
| `text` | Document body |
| `category` | Domain label (used for evaluation only) |
| `keywords` | Top 5 TF-IDF terms of the text |

`generate_dataset.py` recreates it. To use your own collection, change `data.path` and the column names in
`configs/config.yaml`, replace `configs/eval_queries.yaml` with queries and categories from your data, and run
`train`. Nothing else is dataset-specific.

## Evaluation

Relevance is category based: a result is relevant when its category is one of the query's
`relevant_categories`. 10 queries, k = 5, searched in the 10,000 held-out test documents.

| Method | Precision@5 | Hit rate@5 | MRR | nDCG@5 |
|---|---|---|---|---|
| FastText (semantic) | 0.90 | 0.90 | 0.90 | 0.90 |
| TF-IDF (keyword) | 0.76 | 0.90 | 0.85 | 0.77 |

For example, "protecting computers from hackers" returns technology documents from semantic search, while the
keyword search returns nothing because those words never appear together in a document.

Both methods score 0 on "How do athletes prepare for competitions?": athlete-training documents also appear
in the health category, so the category label is ambiguous for that query.

## Web page

The page loads the saved model once and offers Compare, Semantic and Keyword views, a results selector,
and a panel showing how the query was tokenized (words never seen in training are outlined). It uses a
maroon and grey theme with staggered result animations, and respects the "reduce motion" setting.

API:

| Endpoint | Purpose |
|---|---|
| `GET /api/search?q=...&top_k=5&method=compare` | Ranked results; `method` is `compare`, `semantic` or `keyword` |
| `GET /api/stats` | Corpus size, domains, evaluation numbers |
| `GET /api/health` | Liveness and whether the model is loaded |

## Use in your own code

```python
from semantic_search.service import SearchService

service = SearchService.from_file("artifacts/semantic_search_model.pkl")
results = service.search("protecting computers from hackers", top_k=5)
print(results[["rank", "score", "title", "category"]])
```

## Project layout

```
├── configs/
│   ├── config.yaml            all settings (paths, model sizes, split, k)
│   └── eval_queries.yaml      evaluation queries and their relevant categories
├── data/raw/                  the dataset CSV
├── artifacts/                 trained model (.pkl), created by `train`
├── reports/                   data profile, metrics, training summary
├── docs/architecture.svg      the diagram above
├── src/semantic_search/
│   ├── config.py              typed config, rejects unknown keys
│   ├── data/                  loader, profiling, preprocessing
│   ├── models/                embeddings, semantic engine, tfidf engine, ranking, pickle I/O
│   ├── evaluation/            metrics and evaluator
│   ├── pipelines/training.py  the whole workflow
│   ├── service.py             SearchService: what an app imports
│   ├── api/app.py             FastAPI backend
│   ├── web/static/            the web page (index.html, style.css, app.js)
│   └── cli.py                 profile | train | evaluate | search | serve
└── tests/                     pytest suite
```

## Notes and limits

- **Pickle safety:** only load model files you created or trust. Loading needs this package installed and
  the same major gensim and scikit-learn versions (stored in the model metadata).
- **Averaging** word vectors loses word order. For harder data, a sentence-transformer model is the next step.
- Category relevance is a proxy for human judgement; a query can be relevant to a second category.
- Use `embedding.workers: 1` in the config for exactly reproducible training (slower).
- The model file is about 120 MB, above GitHub's 100 MB file limit, so it is rebuilt with `train`, not stored.
