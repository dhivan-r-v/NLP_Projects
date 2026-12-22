# Kaadugal: product similarity system

A web app that finds similar products in a catalogue of 64,839 items. Give it a
catalogue product or a plain description and it returns a ranked list, using
Word2Vec embeddings and cosine similarity.

## Run it

You need:

- Windows
- Python 3.12 (check with `py -3.12 --version`)
- Internet, for the first install and for the product photos

There are two ways to run the app. Use either one.

### Option 1: double-click

Double-click `run_app.bat`, then open http://localhost:8005. The first run installs
the packages, which takes a few minutes. Press **Ctrl+C** in its window to stop.

### Option 2: VS Code terminal

Open this folder in VS Code (**File > Open Folder**), then open a terminal
(**Terminal > New Terminal**). Run every command from this folder.

**Step 1. Create the virtual environment** (first time only)

```powershell
py -3.12 -m venv .venv
```

This only creates it. It prints nothing when it works.

**Step 2. Activate it** (every time you open a new terminal)

```powershell
.venv\Scripts\Activate.ps1
```

`(.venv)` now appears at the start of the line. If you see "running scripts is
disabled on this system", run this, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**Step 3. Install the packages** (first time only)

```powershell
python -m pip install -r requirements.txt
```

**Step 4. Start the app**

```powershell
python -m uvicorn backend.main:app --port 8005
```

Wait for `Application startup complete`, then open:

- http://localhost:8005 for the web app
- http://localhost:8005/docs for the interactive API documentation

**Step 5. Stop the app:** press **Ctrl+C** in the terminal. To leave the virtual
environment, run `deactivate`.

**Next time** you only need steps 2 and 4. Once the packages are installed, you can
also press **F5** in VS Code (needs the Python extension).

### If something goes wrong

| Message | What to do |
|---|---|
| `running scripts is disabled on this system` | Run the `Set-ExecutionPolicy` command in step 2 |
| `No module named uvicorn` | Activate the environment (step 2), then install the packages (step 3) |
| `No module named backend` | The terminal is in the wrong folder. Open the folder that contains `README.md` |
| `No suitable Python runtime found` | Install Python 3.12 from python.org. Python 3.14 does not work with gensim 4.4.0 |
| An error about port 8005 or the socket address | The app is already running. Stop it, or use `--port 8006` and open http://localhost:8006 |
| `catalogue.csv is missing` | Follow "Rebuilding the catalogue" below |

## Structure

```
backend/
  main.py               Creates the FastAPI app and loads the model at startup
  config.py             File locations and limits
  api/
    routes.py           HTTP endpoints
    schemas.py          Response formats
  core/
    text.py             Text cleaning and tokenising, same rules as the notebook
    recommender.py      Word2Vec: text to vector, cosine similarity, ranking
    catalogue.py        Product details, browsing and name suggestions
    service.py          Joins the ranking with the product details
frontend/
  index.html
  css/                  base, layout, components
  js/
    main.js             Starts the page and switches views
    router.js           Keeps the current search in the address bar
    api.js              Calls to the backend
    views/              Browse, similar products, search results
    components/         Search box, product card, results list
scripts/
  prepare_catalogue.py  Builds data/catalogue.csv from the raw dataset
data/                   Raw dataset and the prepared catalogue
saved_models/           Trained Word2Vec model, product vectors, word weights
tests/                  Automated tests
.vscode/                F5 and test settings for VS Code
run_app.bat             Sets up and starts the app with a double-click
requirements.txt        Packages the app needs
requirements-dev.txt    The same, plus the packages for the tests
Product_Recommendation_Similarity_System.ipynb
                        Notebook: cleaning, training and evaluating the models
```

## How a search works

1. **Clean:** the text goes through the same cleaning as the training data.
   `Men's running shoes` becomes `mens`, `running`, `shoes`.
2. **Represent:** each word becomes a 100-number Word2Vec vector. They are averaged
   with IDF weights, so rarer words count more, and scaled to length 1.
3. **Compare:** the dot product with every product vector gives the cosine similarity.
4. **Rank:** products are sorted by score. Each product name appears once, because
   the dataset lists some products under several categories.

## API

| Endpoint | Returns |
|---|---|
| `GET /api/products/{id}/similar?limit=10` | Products most like a catalogue product |
| `GET /api/search?q=running shoes&limit=10` | Products closest to a description |
| `GET /api/suggestions?q=adidas` | Products whose name or ID matches |
| `GET /api/products?department=Music&offset=0&limit=24` | One page of the catalogue |
| `GET /api/departments` | Departments and their sizes |

## Evaluation

Measured in the notebook on 1,000 random products. Precision@5 is the share of the
top five results in the same category as the query product.

| Model | Sub-category | Main category | Sub-category, with typos |
|---|---|---|---|
| TF-IDF | 0.584 | 0.785 | 0.542 |
| **Word2Vec** | **0.622** | **0.826** | **0.603** |
| FastText | 0.619 | 0.818 | 0.593 |

## Known limits

- Word2Vec only knows words that appear at least twice in the training catalogue. Others are ignored,
  and the page shows which ones. If no word is known, there are no results.
- The dataset has no description column, so similarity uses the name and categories.
- Prices, ratings, links and photos come from the dataset and may be out of date.

## Tests

With the virtual environment activated:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Rebuilding the catalogue

Needed only if the dataset changes. The script stops if the dataset no longer matches
the trained model. With the virtual environment activated:

```powershell
python -m scripts.prepare_catalogue
```
