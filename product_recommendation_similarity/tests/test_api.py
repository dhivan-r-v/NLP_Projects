def test_similar_products_are_ranked_and_exclude_the_query(client):
    body = client.get("/api/products/3/similar", params={"limit": 10}).json()
    scores = [item["similarity"] for item in body["results"]]
    assert body["product"]["name"].startswith("Adidas")
    assert len(scores) == 10
    assert scores == sorted(scores, reverse=True)
    assert 3 not in [item["id"] for item in body["results"]]


def test_a_product_listed_twice_is_not_its_own_match(client):
    body = client.get("/api/products/1/similar").json()
    names = [item["name"].casefold() for item in body["results"]]
    assert body["product"]["name"].casefold() not in names
    assert len(names) == len(set(names))


def test_search_finds_the_right_kind_of_product(client):
    body = client.get("/api/search", params={"q": "bluetooth earphones"}).json()
    assert all(item["category"] == "Headphones" for item in body["results"])


def test_apostrophes_are_cleaned_like_the_training_data(client):
    body = client.get("/api/search", params={"q": "men's shoes"}).json()
    assert body["known_words"] == ["mens", "shoes"]


def test_unknown_words_are_reported(client):
    mixed = client.get("/api/search", params={"q": "zzqx shoes"}).json()
    assert mixed["unknown_words"] == ["zzqx"] and mixed["results"]
    unknown = client.get("/api/search", params={"q": "zzqx blorf"})
    assert unknown.status_code == 200 and unknown.json()["results"] == []


def test_suggestions_match_names_and_ids(client):
    by_name = client.get("/api/suggestions", params={"q": "adidas run"}).json()
    assert by_name and all("adidas" in item["name"].casefold() for item in by_name)
    assert client.get("/api/suggestions", params={"q": "3"}).json()[0]["id"] == 3


def test_browsing_a_department_in_pages(client):
    params = {"department": "Music", "limit": 50}
    first = client.get("/api/products", params=params).json()
    rest = client.get("/api/products", params={**params, "offset": 50}).json()
    assert {item["department"] for item in first["products"]} == {"Music"}
    assert not {p["id"] for p in first["products"]} & {p["id"] for p in rest["products"]}
    departments = client.get("/api/departments").json()
    assert first["total"] == next(d["count"] for d in departments if d["name"] == "Music")


def test_invalid_requests_are_rejected(client):
    assert client.get("/api/products/999999/similar").status_code == 404
    assert client.get("/api/products/-1/similar").status_code == 404
    assert client.get("/api/products/abc/similar").status_code == 422
    assert client.get("/api/search", params={"q": ""}).status_code == 422
    assert client.get("/api/search", params={"q": "shoes", "limit": 500}).status_code == 422


def test_the_web_page_is_served(client):
    assert "Kaadugal" in client.get("/").text
