"""The public catalogue: Active (master) AND Available (approved, per country)."""


def names(r):
    return sorted(p["name"] for p in r.json()["items"])


def test_country_specific_products_and_sizes(client):
    r = client.get("/api/public/products?country=UG")
    assert r.status_code == 200
    assert r.json()["country"]["name"] == "Uganda"
    assert names(r) == ["IR 64 Rice", "Red Chilli Powder"]
    sizes = {p["name"]: [s["label"] for s in p["pack_sizes"]] for p in r.json()["items"]}
    assert sizes == {"IR 64 Rice": ["50 kg"], "Red Chilli Powder": ["200 g"]}


def test_inactive_master_product_is_hidden(client, su, ids):
    pid = ids["product"]["Red Chilli Powder"]
    p = client.get(f"/api/products/{pid}", headers=su).json()
    body = {"name": p["name"], "sku": p["sku"], "description": p["description"],
            "category_id": p["category"]["id"], "subcategory_id": p["subcategory"]["id"],
            "pack_size_ids": [s["id"] for s in p["pack_sizes"]], "status": "inactive"}
    assert client.put(f"/api/products/{pid}", headers=su, json=body).status_code == 200
    assert "Red Chilli Powder" not in names(client.get("/api/public/products?country=UG"))
    assert "Red Chilli Powder" not in names(client.get("/api/public/products?country=GH"))


def test_search_and_filters(client, ids):
    assert names(client.get("/api/public/products?country=GH&search=RICE")) == ["Basmati Rice", "IR 64 Rice"]
    r = client.get(f"/api/public/products?country=GH&category_id={ids['category']['Spices']}")
    assert names(r) == ["Red Chilli Powder", "Turmeric Powder"]
    r = client.get(f"/api/public/products?country=GH&subcategory_id={ids['sub']['Turmeric']}")
    assert names(r) == ["Turmeric Powder"]
    assert client.get("/api/public/products?country=GH&search=nothing-like-this").json()["total"] == 0


def test_pagination(client):
    r = client.get("/api/public/products?country=GH&page_size=3&page=2").json()
    assert r["total"] == 4 and len(r["items"]) == 1 and r["page"] == 2


def test_unknown_country(client):
    assert client.get("/api/public/products?country=ZZ").status_code == 404
    assert client.get("/api/public/products").status_code == 422


def test_lookups_are_public(client):
    lk = client.get("/api/lookups").json()
    assert [c["code"] for c in lk["countries"]] == ["GH", "KE", "UG"]
    assert [p["label"] for p in lk["pack_sizes"]] == ["200 g", "450 g", "1 kg", "25 kg", "50 kg"]
    spices = next(c for c in lk["categories"] if c["name"] == "Spices")
    assert [s["name"] for s in spices["subcategories"]] == ["Red Chilli", "Turmeric"]
