import pickle
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from engine import classify_clause

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Legal Clause Similarity Engine")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

with open(BASE_DIR / "legal_similarity_model.pkl", "rb") as file:
    search_model = pickle.load(file)

CLASS_NAMES = sorted(set(search_model["clause_types"]), key=str.lower)

# Changes whenever a CSS/JS file changes, so browsers never use a stale copy
ASSET_VERSION = str(int(max(p.stat().st_mtime for p in (BASE_DIR / "static").rglob("*.*"))))


class ClauseRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {
        "asset_version": ASSET_VERSION,
        "classes": CLASS_NAMES,
        "num_classes": len(CLASS_NAMES),
        "num_clauses": len(search_model["clause_types"]),
    })


@app.get("/api/classes")
def classes():
    return {"classes": CLASS_NAMES}


@app.post("/api/predict")
def predict(body: ClauseRequest):
    result = classify_clause(body.text, search_model)
    if result is None:
        raise HTTPException(status_code=422,
                            detail="None of the words in this text are in the model's vocabulary. Try a longer legal clause.")
    return result


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8003)
