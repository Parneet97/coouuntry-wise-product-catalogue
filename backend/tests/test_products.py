"""Master product management (Super Admin)."""


def new_product(ids, **over):
    body = {"name": "Jasmine Rice", "sku": "grn-rice-jas-001", "description": "Fragrant rice",
            "category_id": ids["category"]["Grains & Cereals"], "subcategory_id": ids["sub"]["Rice"],
            "pack_size_ids": [ids["size"]["1 kg"], ids["size"]["25 kg"]], "status": "active"}
    body.update(over)
    return body


def test_create_product(client, su, ids):
    r = client.post("/api/products", headers=su, json=new_product(ids))
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["sku"] == "GRN-RICE-JAS-001"                    # normalised to upper case
    assert [s["label"] for s in p["pack_sizes"]] == ["1 kg", "25 kg"]
    assert p["subcategory"]["name"] == "Rice"


def test_subcategory_is_optional(client, su, ids):
    r = client.post("/api/products", headers=su, json=new_product(ids, subcategory_id=None))
    assert r.status_code == 201
    assert r.json()["subcategory"] is None


def test_sku_must_be_unique_case_insensitive(client, su, ids):
    r = client.post("/api/products", headers=su, json=new_product(ids, sku="spc-tur-001"))
    assert r.status_code == 409
    assert "Turmeric Powder" in r.json()["detail"]


def test_validation_errors_are_readable(client, su, ids):
    r = client.post("/api/products", headers=su, json=new_product(ids, name="", sku="!!", pack_size_ids=[]))
    assert r.status_code == 422
    errors = r.json()["errors"]
    assert {"name", "sku", "pack_size_ids"} <= set(errors)
    assert "letters, digits and hyphens" in errors["sku"]


def test_subcategory_must_belong_to_category(client, su, ids):
    r = client.post("/api/products", headers=su,
                    json=new_product(ids, category_id=ids["category"]["Spices"], subcategory_id=ids["sub"]["Rice"]))
    assert r.status_code == 422
    assert "does not belong" in r.json()["detail"]


def test_pack_sizes_must_come_from_master_list(client, su, ids):
    r = client.post("/api/products", headers=su, json=new_product(ids, pack_size_ids=[999]))
    assert r.status_code == 422


def test_update_product(client, su, ids):
    pid = ids["product"]["Basmati Rice"]
    body = new_product(ids, name="Basmati Rice Premium", sku="GRN-RICE-BAS-001", status="inactive",
                       pack_size_ids=[ids["size"]["1 kg"], ids["size"]["25 kg"], ids["size"]["50 kg"]])
    r = client.put(f"/api/products/{pid}", headers=su, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Basmati Rice Premium" and r.json()["status"] == "inactive"
    assert len(r.json()["pack_sizes"]) == 3


def test_removing_a_master_size_removes_it_from_countries(client, su, ids):
    pid = ids["product"]["Basmati Rice"]           # Ghana sells 1 kg + 25 kg, Kenya 1 kg
    body = new_product(ids, name="Basmati Rice", sku="GRN-RICE-BAS-001", pack_size_ids=[ids["size"]["1 kg"]])
    assert client.put(f"/api/products/{pid}", headers=su, json=body).status_code == 200
    ghana = next(c for c in client.get("/api/availability", headers=su, params={"search": "Basmati"})
                 .json()["items"][0]["countries"] if c["code"] == "GH")
    assert [s["label"] for s in ghana["pack_sizes"]] == ["1 kg"]


def test_cannot_remove_the_only_sizes_a_country_sells(client, su, ids):
    pid = ids["product"]["Basmati Rice"]           # Kenya sells only 1 kg
    body = new_product(ids, name="Basmati Rice", sku="GRN-RICE-BAS-001", pack_size_ids=[ids["size"]["25 kg"]])
    r = client.put(f"/api/products/{pid}", headers=su, json=body)
    assert r.status_code == 409
    assert "Kenya" in r.json()["detail"]


def test_soft_delete_hides_product_everywhere_and_frees_the_sku(client, su, kenya, ids):
    pid = ids["product"]["IR 64 Rice"]
    pending = client.post("/api/requests", headers=kenya, json={"product_id": pid, "type": "activate"}).json()
    assert client.delete(f"/api/products/{pid}", headers=su).status_code == 204
    assert client.get(f"/api/products/{pid}", headers=su).status_code == 404
    assert pid not in [p["id"] for p in client.get("/api/products", headers=su).json()["items"]]
    assert "IR 64 Rice" not in [p["name"] for p in client.get("/api/public/products?country=GH").json()["items"]]
    # its pending request was closed, with a reason the country admin can read
    req = client.get(f"/api/requests/{pending['id']}", headers=kenya).json()
    assert req["status"] == "rejected" and "deleted" in req["review_remark"]
    # the SKU can be used again
    r = client.post("/api/products", headers=su, json=new_product(ids, sku="GRN-RICE-IR64-001"))
    assert r.status_code == 201


def test_list_search_filter_and_pagination(client, su, ids):
    r = client.get("/api/products", headers=su, params={"search": "rice"}).json()
    assert r["total"] == 2
    r = client.get("/api/products", headers=su, params={"category_id": ids["category"]["Spices"]}).json()
    assert sorted(p["name"] for p in r["items"]) == ["Red Chilli Powder", "Turmeric Powder"]
    r = client.get("/api/products", headers=su, params={"page_size": 3, "page": 2}).json()
    assert r["total"] == 4 and len(r["items"]) == 1
    r = client.get("/api/products", headers=su, params={"search": "100%_"}).json()   # wildcards are literal
    assert r["total"] == 0
