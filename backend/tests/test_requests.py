"""Maker–checker: only approved requests change the country catalogue."""
import pytest


def kenya_state(client, su, product_name):
    item = client.get("/api/availability", headers=su, params={"search": product_name}).json()["items"][0]
    ke = next(c for c in item["countries"] if c["code"] == "KE")
    return ke["is_available"], [s["label"] for s in ke["pack_sizes"]]


def public_names(client, code):
    return [p["name"] for p in client.get(f"/api/public/products?country={code}").json()["items"]]


def submit(client, headers, **body):
    return client.post("/api/requests", headers=headers, json=body)


# ── submitting ──────────────────────────────────────────────────────────────

def test_submit_creates_pending_request_for_own_country(client, kenya, ids):
    r = submit(client, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate",
               pack_size_ids=[ids["size"]["25 kg"]], note="Demand from wholesalers")
    assert r.status_code == 201, r.text
    req = r.json()
    assert req["status"] == "pending" and req["country"]["code"] == "KE"
    assert [s["label"] for s in req["pack_sizes"]] == ["25 kg"]
    assert req["current"] == {"is_available": False, "pack_sizes": []}
    assert [e["action"] for e in req["events"]] == ["submitted"]


def test_country_comes_from_the_account_not_the_body(client, kenya, ids):
    r = submit(client, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate",
               country_id=ids["country"]["GH"])
    assert r.json()["country"]["code"] == "KE"


def test_pending_request_does_not_change_anything(client, su, kenya, ids):
    before = kenya_state(client, su, "IR 64 Rice")
    submit(client, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate")
    assert kenya_state(client, su, "IR 64 Rice") == before == (False, [])
    assert "IR 64 Rice" not in public_names(client, "KE")


@pytest.mark.parametrize("body, status, words", [
    ({"type": "activate", "product": "Basmati Rice"}, 409, "already available"),
    ({"type": "deactivate", "product": "IR 64 Rice"}, 409, "already unavailable"),
    ({"type": "change_pack_sizes", "product": "Basmati Rice", "sizes": ["1 kg"]}, 409, "already the pack sizes"),
    ({"type": "change_pack_sizes", "product": "Basmati Rice", "sizes": ["200 g"]}, 422, "made in"),
    ({"type": "change_pack_sizes", "product": "Basmati Rice", "sizes": []}, 422, "at least one"),
    ({"type": "deactivate", "product": "Basmati Rice", "sizes": ["1 kg"]}, 422, "no pack sizes"),
])
def test_submit_rejects_requests_that_make_no_sense(client, kenya, ids, body, status, words):
    payload = {"product_id": ids["product"][body["product"]], "type": body["type"]}
    if "sizes" in body:
        payload["pack_size_ids"] = [ids["size"][s] for s in body["sizes"]]
    r = submit(client, kenya, **payload)
    assert r.status_code == status, r.text
    assert words in r.json()["detail"].lower()


def test_only_one_pending_request_per_product(client, kenya, ids):
    pid = ids["product"]["Basmati Rice"]
    assert submit(client, kenya, product_id=pid, type="deactivate").status_code == 201
    r = submit(client, kenya, product_id=pid, type="change_pack_sizes", pack_size_ids=[ids["size"]["25 kg"]])
    assert r.status_code == 409 and "still pending" in r.json()["detail"]


def test_two_countries_can_each_have_a_pending_request(client, ghana, kenya, ids):
    pid = ids["product"]["Basmati Rice"]
    assert submit(client, kenya, product_id=pid, type="deactivate").status_code == 201
    assert submit(client, ghana, product_id=pid, type="deactivate").status_code == 201


def test_unknown_product(client, kenya):
    assert submit(client, kenya, product_id=9999, type="activate").status_code == 404


# ── approving ───────────────────────────────────────────────────────────────

def test_approve_activation_publishes_the_product(client, su, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate",
                 pack_size_ids=[ids["size"]["50 kg"]]).json()["id"]
    r = client.post(f"/api/requests/{rid}/approve", headers=su, json={"remark": "OK for Q1"})
    assert r.status_code == 200, r.text
    req = r.json()
    assert req["status"] == "approved" and req["reviewed_by"]["email"] == "superadmin@example.com"
    assert req["applied_changes"] == {"before": {"is_available": False, "pack_sizes": []},
                                      "after": {"is_available": True, "pack_sizes": ["50 kg"]}}
    assert [e["action"] for e in req["events"]] == ["submitted", "approved"]
    assert kenya_state(client, su, "IR 64 Rice") == (True, ["50 kg"])
    assert "IR 64 Rice" in public_names(client, "KE")


def test_activation_without_sizes_uses_the_master_sizes(client, su, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate").json()["id"]
    client.post(f"/api/requests/{rid}/approve", headers=su)
    assert kenya_state(client, su, "IR 64 Rice") == (True, ["25 kg", "50 kg"])


def test_deactivate_then_reactivate_keeps_the_countrys_sizes(client, su, kenya, ids):
    pid = ids["product"]["Turmeric Powder"]          # Kenya: 200 g, 450 g
    rid = submit(client, kenya, product_id=pid, type="deactivate").json()["id"]
    client.post(f"/api/requests/{rid}/approve", headers=su)
    assert kenya_state(client, su, "Turmeric Powder") == (False, ["200 g", "450 g"])
    assert "Turmeric Powder" not in public_names(client, "KE")
    rid = submit(client, kenya, product_id=pid, type="activate").json()["id"]
    client.post(f"/api/requests/{rid}/approve", headers=su)
    assert kenya_state(client, su, "Turmeric Powder") == (True, ["200 g", "450 g"])


def test_approve_pack_size_change(client, su, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="change_pack_sizes",
                 pack_size_ids=[ids["size"]["1 kg"], ids["size"]["25 kg"]]).json()["id"]
    client.post(f"/api/requests/{rid}/approve", headers=su)
    assert kenya_state(client, su, "Basmati Rice") == (True, ["1 kg", "25 kg"])
    public = next(p for p in client.get("/api/public/products?country=KE").json()["items"]
                  if p["name"] == "Basmati Rice")
    assert [s["label"] for s in public["pack_sizes"]] == ["1 kg", "25 kg"]


def test_other_countries_are_not_affected(client, su, kenya, ids):
    before_gh = client.get("/api/public/products?country=GH").json()
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    client.post(f"/api/requests/{rid}/approve", headers=su)
    assert client.get("/api/public/products?country=GH").json() == before_gh


# ── rejecting ───────────────────────────────────────────────────────────────

def test_reject_keeps_approved_data_and_shows_remark(client, su, kenya, ids):
    before = kenya_state(client, su, "Basmati Rice")
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    r = client.post(f"/api/requests/{rid}/reject", headers=su, json={"remark": "  Stock still selling well  "})
    assert r.status_code == 200
    assert kenya_state(client, su, "Basmati Rice") == before
    seen_by_kenya = client.get(f"/api/requests/{rid}", headers=kenya).json()
    assert seen_by_kenya["status"] == "rejected"
    assert seen_by_kenya["review_remark"] == "Stock still selling well"


def test_reject_without_remark(client, su, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    r = client.post(f"/api/requests/{rid}/reject", headers=su)
    assert r.status_code == 200 and r.json()["review_remark"] is None


def test_after_a_decision_a_new_request_can_be_sent(client, su, kenya, ids):
    pid = ids["product"]["Basmati Rice"]
    rid = submit(client, kenya, product_id=pid, type="deactivate").json()["id"]
    client.post(f"/api/requests/{rid}/reject", headers=su)
    assert submit(client, kenya, product_id=pid, type="deactivate").status_code == 201


# ── deciding safely ─────────────────────────────────────────────────────────

def test_a_request_is_decided_only_once(client, su, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    assert client.post(f"/api/requests/{rid}/approve", headers=su).status_code == 200
    r = client.post(f"/api/requests/{rid}/reject", headers=su)
    assert r.status_code == 409 and "already approved" in r.json()["detail"]
    assert client.post(f"/api/requests/{rid}/approve", headers=su).status_code == 409


def test_country_admin_cannot_approve_own_request(client, kenya, ids):
    rid = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    assert client.post(f"/api/requests/{rid}/approve", headers=kenya).status_code == 403


def test_approval_rechecks_master_sizes(client, su, kenya, ids):
    """Master sizes changed after the request was sent → approval refused."""
    pid = ids["product"]["IR 64 Rice"]
    rid = submit(client, kenya, product_id=pid, type="activate", pack_size_ids=[ids["size"]["25 kg"]]).json()["id"]
    body = {"name": "IR 64 Rice", "sku": "GRN-RICE-IR64-001", "description": "",
            "category_id": ids["category"]["Grains & Cereals"], "subcategory_id": ids["sub"]["Rice"],
            "pack_size_ids": [ids["size"]["50 kg"]], "status": "active"}
    # Ghana sells 25 kg + 50 kg and Uganda 50 kg, so dropping 25 kg is allowed
    assert client.put(f"/api/products/{pid}", headers=su, json=body).status_code == 200
    r = client.post(f"/api/requests/{rid}/approve", headers=su)
    assert r.status_code == 409 and "master pack sizes changed" in r.json()["detail"]
    assert kenya_state(client, su, "IR 64 Rice") == (False, [])


def test_concurrent_approvals_apply_once(su, kenya, ids):
    """Two reviewers approve the same request at the same moment."""
    from concurrent.futures import ThreadPoolExecutor
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    rid = submit(c, kenya, product_id=ids["product"]["IR 64 Rice"], type="activate").json()["id"]
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(pool.map(lambda _: TestClient(app).post(f"/api/requests/{rid}/approve", headers=su).status_code,
                                range(4)))
    assert codes == [200, 409, 409, 409]
    events = c.get(f"/api/requests/{rid}", headers=su).json()["events"]
    assert [e["action"] for e in events] == ["submitted", "approved"]


# ── listing ─────────────────────────────────────────────────────────────────

def test_list_filters(client, su, ghana, kenya, ids):
    a = submit(client, kenya, product_id=ids["product"]["Basmati Rice"], type="deactivate").json()["id"]
    submit(client, ghana, product_id=ids["product"]["Turmeric Powder"], type="deactivate")
    client.post(f"/api/requests/{a}/approve", headers=su)
    assert client.get("/api/requests", headers=su).json()["total"] == 2
    assert client.get("/api/requests", headers=su, params={"status": "pending"}).json()["total"] == 1
    assert client.get("/api/requests", headers=su, params={"country_id": ids["country"]["KE"]}).json()["total"] == 1
    assert client.get("/api/requests", headers=su, params={"search": "turmeric"}).json()["total"] == 1
    mine = client.get("/api/requests", headers=kenya).json()
    assert mine["total"] == 1 and mine["items"][0]["status"] == "approved"
