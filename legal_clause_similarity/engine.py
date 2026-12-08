import re
import string
from collections import defaultdict

import nltk
import numpy as np
import spacy
from nltk.corpus import stopwords
from sklearn.metrics.pairwise import cosine_similarity

nltk.data.path[:] = [folder for folder in nltk.data.path if not folder.upper().startswith("E:")]
nltk.download("stopwords", quiet=True)
spacy_model = spacy.load("en_core_web_sm")
stop_words = set(stopwords.words("english")) - {"no", "nor", "not", "if", "only", "will"}


# Text -> list of clean words (same preprocessing as training)
def clean_text(text):
    text = str(text).lower()
    text = re.sub(f"[{re.escape(string.punctuation)}0-9]", " ", text)
    return [token.lemma_ for token in spacy_model(text)
            if token.is_alpha and token.text not in stop_words]


# Words -> one vector (average of known word vectors)
def get_clause_vector(words, word_vectors):
    known_vectors = [word_vectors[word] for word in words if word in word_vectors]
    if not known_vectors:
        return np.zeros(100), 0
    return np.mean(known_vectors, axis=0), len(known_vectors)


def tidy(text):
    # Training texts contain broken quote characters; show them as plain quotes
    return str(text).replace("�", '"').strip()


# Query -> predicted clause type + score + most similar clauses
def classify_clause(query, search_model, k=15, top_n=5):
    words = clean_text(query)
    query_vector, known = get_clause_vector(words, search_model["word_vectors"])
    if not query_vector.any():
        return None

    scores = cosine_similarity([query_vector], search_model["clause_vectors"])[0]
    nearest = scores.argsort()[::-1][:k]

    # Similarity-weighted vote among the k nearest training clauses
    votes, best_score = defaultdict(float), defaultdict(float)
    for position in nearest:
        clause_type = search_model["clause_types"][position]
        votes[clause_type] += max(float(scores[position]), 0.0)
        best_score[clause_type] = max(best_score[clause_type], float(scores[position]))
    total = sum(votes.values()) or 1.0
    ranking = sorted(votes, key=votes.get, reverse=True)

    return {
        "predicted_class": ranking[0],
        "confidence": round(votes[ranking[0]] / total, 4),
        "similarity_score": round(best_score[ranking[0]], 4),
        "words_used": known,
        "words_total": len(words),
        "class_scores": [{"clause_type": c,
                          "confidence": round(votes[c] / total, 4),
                          "similarity_score": round(best_score[c], 4)}
                         for c in ranking[:5]],
        "similar_clauses": [{"clause_type": search_model["clause_types"][p],
                             "clause_text": tidy(search_model["clause_texts"][p]),
                             "score": round(float(scores[p]), 4)}
                            for p in nearest[:top_n]],
    }
