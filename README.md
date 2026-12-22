# NLP Projects

| Project | Description |
|---|---|
| [customer_feedback_analysis](customer_feedback_analysis/) | Sentiment analysis of customer product reviews (TF-IDF + logistic regression) with a FastAPI backend and web frontend. |
| [email_spam_ham_classification](email_spam_ham_classification/) | Email / SMS spam detection (Count vectorizer + multinomial Naive Bayes) with a FastAPI backend and "Spam Shield" web frontend. |
| [news_classification](news_classification/) | Multi-class news classification (TF-IDF + LinearSVC, 7 categories) with "NewsDesk": an editor web app that fetches live RSS news, routes each story to a desk, and flags low-confidence stories for review. |
| [legal_clause_similarity](legal_clause_similarity/) | Legal clause classification (Word2Vec similarity search, 42 clause types) with a FastAPI backend and "Clause Similarity Engine" web app that shows the predicted type, confidence, similarity score and nearest reference clauses. |
| [semantic_similarity_search](semantic_similarity_search/) | Meaning-based document search (FastText vectors + cosine similarity, with a TF-IDF baseline and Precision/MRR/nDCG evaluation) with a FastAPI backend and an animated web app that compares semantic and keyword results side by side. |
| [product_recommendation_similarity](product_recommendation_similarity/) | Product recommendations from a 64,839-item catalogue (Word2Vec embeddings + cosine similarity, compared with TF-IDF and FastText using Precision@5) with a FastAPI backend and "Kaadugal" web app that ranks similar products from a catalogue item or a plain description. |
