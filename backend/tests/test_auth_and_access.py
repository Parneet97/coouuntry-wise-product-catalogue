"""Login, and role checks enforced by the API itself."""
from tests.conftest import PASSWORD, login


def test_login_returns_token_and_user(client):
    r = client.post("/api/auth/login", json={"email": "Ghana.Admin@Example.com ", "password": PASSWORD})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert body["user"]["role"] == "country_admin"
    assert body["user"]["country"]["code"] == "GH"


def test_wrong_password_and_unknown_email_get_the_same_answer(client):
    a = client.post("/api/auth/login", json={"email": "superadmin@example.com", "password": "nope"})
    b = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "nope"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"detail": "Incorrect email or password"}


def test_login_validation_message(client):
    r = client.post("/api/auth/login", json={"email": "not-an-email", "password": "x"})
    assert r.status_code == 422
    assert "valid email" in r.json()["detail"]


def test_me_needs_a_valid_token(client, su):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/api/auth/me", headers=su).json()["role"] == "super_admin"


def test_country_admin_cannot_use_super_admin_endpoints(client, ghana, ids):
    pid = ids["product"]["Basmati Rice"]
    assert client.get("/api/products", headers=ghana).status_code == 403
    assert client.post("/api/products", headers=ghana, json={}).status_code == 403
    assert client.delete(f"/api/products/{pid}", headers=ghana).status_code == 403


def test_super_admin_cannot_submit_requests(client, su, ids):
    r = client.post("/api/requests", headers=su,
                    json={"product_id": ids["product"]["IR 64 Rice"], "type": "activate"})
    assert r.status_code == 403


def test_country_admin_sees_only_their_country(client, kenya, ids):
    r = client.get("/api/availability", headers=kenya)
    assert r.status_code == 200
    for item in r.json()["items"]:
        assert [c["code"] for c in item["countries"]] == ["KE"]
    # asking for another country is refused, not silently widened
    r = client.get(f"/api/availability?country_id={ids['country']['GH']}", headers=kenya)
    assert r.status_code == 403
    r = client.get(f"/api/requests?country_id={ids['country']['GH']}", headers=kenya)
    assert r.status_code == 403


def test_super_admin_sees_every_country(client, su):
    item = client.get("/api/availability", headers=su).json()["items"][0]
    assert sorted(c["code"] for c in item["countries"]) == ["GH", "KE", "UG"]


def test_country_admin_cannot_read_another_countrys_request(client, ghana, kenya, ids):
    r = client.post("/api/requests", headers=kenya,
                    json={"product_id": ids["product"]["IR 64 Rice"], "type": "activate"})
    rid = r.json()["id"]
    assert client.get(f"/api/requests/{rid}", headers=kenya).status_code == 200
    assert client.get(f"/api/requests/{rid}", headers=ghana).status_code == 404
    assert client.get("/api/requests", headers=ghana).json()["total"] == 0


def test_inactive_user_cannot_sign_in(client):
    from app.db.session import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        u = db.query(User).filter_by(email="uganda.admin@example.com").one()
        u.is_active = False
        db.commit()
    r = client.post("/api/auth/login", json={"email": "uganda.admin@example.com", "password": PASSWORD})
    assert r.status_code == 401


def test_token_of_deactivated_user_stops_working(client):
    headers = login(client, "uganda.admin@example.com")
    from app.db.session import SessionLocal
    from app.models import User
    with SessionLocal() as db:
        db.query(User).filter_by(email="uganda.admin@example.com").one().is_active = False
        db.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401
