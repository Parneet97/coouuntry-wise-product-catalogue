"""End-to-end browser test: walks every role through the maker-checker flow,
asserts the results, and saves the screenshots used in the README.

Needs the app running (docker compose up -d --build) on fresh seed data:
    docker exec catalogue_api python -m scripts.seed --reset
    pip install -r e2e/requirements.txt && python -m playwright install chromium
    python e2e/test_e2e.py [screenshot_dir]          (default: docs/screenshots)

WEB_URL / API_URL override the defaults (http://127.0.0.1:5174, http://127.0.0.1:8010)."""
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

WEB = os.environ.get("WEB_URL", "http://127.0.0.1:5174")
API = os.environ.get("API_URL", "http://127.0.0.1:8010")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs" / "screenshots")
OUT.mkdir(parents=True, exist_ok=True)
errors: list[str] = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        errors.append(msg)


def shot(page, name):
    page.wait_for_timeout(350)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=False)


def login(page, email):
    page.goto(f"{WEB}/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password", exact=True).fill("Password@123")
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.wait_for_load_state("networkidle")


def logout(page):
    page.get_by_role("button", name="Sign out").first.click()
    page.wait_for_timeout(300)


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page = ctx.new_page()
    # 401 (wrong-password step) and 409 (duplicate-SKU step) are expected answers
    page.on("console", lambda m: m.type == "error" and not any(c in m.text for c in ("401", "409"))
            and errors.append(f"console: {m.text}"))
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

    # ── public page ──
    page.goto(f"{WEB}/?country=GH")
    page.wait_for_load_state("networkidle")
    ok(page.locator("article").count() == 4, "public Ghana shows 4 products")
    shot(page, "01-public-ghana")
    page.get_by_role("radio", name="KE Kenya").click()
    page.wait_for_load_state("networkidle")
    names = page.locator("article h2").all_inner_texts()
    ok(names == ["Basmati Rice", "Turmeric Powder"], f"public Kenya shows its 2 products: {names}")
    page.get_by_role("button", name="Spices").click()
    expect(page.locator("article")).to_have_count(1)
    ok(page.locator("article h2").all_inner_texts() == ["Turmeric Powder"], "category filter Spices (Kenya) → Turmeric only")
    page.get_by_role("button", name="All categories").click()
    page.get_by_label("Search products").fill("zzz")
    page.wait_for_timeout(600)
    expect(page.get_by_text("No products match your filters")).to_be_visible()
    ok(True, "empty state on no search match")
    shot(page, "02-public-empty-state")
    page.get_by_label("Search products").fill("")
    page.goto(f"{WEB}/?country=GH&category=2")
    page.wait_for_load_state("networkidle")
    expect(page.locator("article")).to_have_count(2)
    page.get_by_role("button", name="Turmeric", exact=True).click()
    expect(page.locator("article")).to_have_count(1)
    ok(page.locator("article h2").all_inner_texts() == ["Turmeric Powder"], "subcategory filter Turmeric")
    shot(page, "03-public-subcategory-filter")

    # ── login validation ──
    page.goto(f"{WEB}/login")
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_text("Enter a valid email address")).to_be_visible()
    page.get_by_label("Email").fill("kenya.admin@example.com")
    page.get_by_label("Password", exact=True).fill("wrong")
    page.get_by_role("button", name="Sign in", exact=True).click()
    expect(page.get_by_text("Incorrect email or password")).to_be_visible()
    ok(True, "login: client + server validation messages")
    shot(page, "04-login")

    # ── Kenya admin: request IR 64 Rice (25 kg) ──
    login(page, "kenya.admin@example.com")
    ok(page.url.endswith("/country/catalogue"), "country admin lands on their catalogue")
    shot(page, "05-country-catalogue")
    row = page.locator("li", has_text="IR 64 Rice")
    row.get_by_role("button", name="Request to sell").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_role("checkbox", name="50 kg").click()          # untick 50 kg → only 25 kg
    dialog.get_by_label("Note for the reviewer").fill("Wholesalers in Nairobi are asking for 25 kg bags")
    shot(page, "06-country-request-modal")
    dialog.get_by_role("button", name="Send for approval").click()
    expect(page.get_by_text("sent for review")).to_be_visible()
    expect(row.get_by_text("pending review")).to_be_visible()
    ok(True, "Kenya: activation request sent, row shows pending")
    # second request: deactivate Turmeric
    page.locator("li", has_text="Turmeric Powder").get_by_role("button", name="Make unavailable").click()
    page.get_by_role("dialog").get_by_role("button", name="Send for approval").click()
    expect(page.get_by_text("sent for review").first).to_be_visible()
    # the public page has NOT changed yet
    r = page.request.get(f"{API}/api/public/products?country=KE").json()
    ok(sorted(i["name"] for i in r["items"]) == ["Basmati Rice", "Turmeric Powder"], "pending requests change nothing publicly")
    page.goto(f"{WEB}/country/requests")
    page.wait_for_load_state("networkidle")
    shot(page, "07-country-my-requests-pending")
    # direct URL to a super-admin page is refused (redirected)
    page.goto(f"{WEB}/admin/products")
    page.wait_for_load_state("networkidle")
    ok(page.url.endswith("/country/catalogue"), "country admin cannot open super admin pages")
    logout(page)

    # ── Super admin: review ──
    login(page, "superadmin@example.com")
    ok(page.url.endswith("/admin/requests"), "super admin lands on review queue")
    expect(page.get_by_role("tab", name="Pending 2")).to_be_visible()
    shot(page, "08-admin-review-queue")
    page.get_by_role("button", name="IR 64 Rice").click()
    drawer = page.get_by_role("dialog")
    expect(drawer.get_by_text("If approved")).to_be_visible()
    shot(page, "09-admin-request-detail")
    drawer.get_by_label("Remark").fill("Approved for the Q1 range")
    drawer.get_by_role("button", name="Approve").click()
    expect(page.get_by_text("Approved: IR 64 Rice in Kenya")).to_be_visible()
    ok(True, "approve: toast shown")
    page.get_by_role("button", name="Turmeric Powder").click()
    drawer = page.get_by_role("dialog")
    drawer.get_by_label("Remark").fill("Still selling well; please keep it for now")
    drawer.get_by_role("button", name="Reject").click()
    expect(page.get_by_text("Rejected request")).to_be_visible()
    page.wait_for_timeout(500)
    expect(page.get_by_text("All caught up")).to_be_visible()
    ok(True, "queue empty after both decisions")
    r = page.request.get(f"{API}/api/public/products?country=KE").json()
    got = {i["name"]: [s["label"] for s in i["pack_sizes"]] for i in r["items"]}
    ok(got == {"Basmati Rice": ["1 kg"], "IR 64 Rice": ["25 kg"], "Turmeric Powder": ["200 g", "450 g"]},
       f"public Kenya after decisions: {got}")
    page.get_by_role("tab", name="Approved").click()
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="IR 64 Rice").click()
    expect(page.get_by_role("dialog").get_by_text("What changed")).to_be_visible()
    shot(page, "10-admin-approved-detail")
    page.keyboard.press("Escape")

    page.goto(f"{WEB}/admin/availability")
    page.wait_for_load_state("networkidle")
    shot(page, "11-admin-availability")

    page.goto(f"{WEB}/admin/products")
    page.wait_for_load_state("networkidle")
    shot(page, "12-admin-products")
    page.get_by_role("button", name="New product").first.click()
    drawer = page.get_by_role("dialog")
    drawer.get_by_role("button", name="Create product").click()
    expect(drawer.get_by_text("Choose at least one pack size")).to_be_visible()
    ok(True, "product form: client validation")
    drawer.get_by_label("Product name").fill("Jasmine Rice")
    drawer.get_by_label("SKU").fill("spc-tur-001")                 # clashes with Turmeric
    drawer.get_by_label("Category", exact=True).select_option(label="Grains & Cereals")
    drawer.get_by_label("Subcategory").select_option(label="Rice")
    drawer.get_by_role("checkbox", name="1 kg").click()
    drawer.get_by_role("checkbox", name="25 kg").click()
    drawer.get_by_label("Description").fill("Fragrant long-grain rice from Thailand.")
    drawer.get_by_role("button", name="Create product").click()
    expect(drawer.get_by_text("already used by")).to_be_visible()
    ok(True, "product form: duplicate SKU shown on the field")
    shot(page, "13-admin-product-form-errors")
    drawer.get_by_label("SKU").fill("GRN-RICE-JAS-001")
    drawer.get_by_role("button", name="Create product").click()
    expect(page.get_by_text("Created “Jasmine Rice”")).to_be_visible()
    expect(page.locator("tr", has_text="Jasmine Rice")).to_have_count(1)
    ok(True, "new product in the table")
    # new product is in no country's public page until requested+approved
    r = page.request.get(f"{API}/api/public/products?country=GH").json()
    ok("Jasmine Rice" not in [i["name"] for i in r["items"]], "new product not public until a country requests it")
    # delete it (custom confirm dialog)
    page.get_by_role("button", name="Delete Jasmine Rice").click()
    shot(page, "14-admin-delete-confirm")
    page.get_by_role("dialog").get_by_role("button", name="Delete product").click()
    expect(page.get_by_text("Deleted “Jasmine Rice”")).to_be_visible()
    ok(True, "soft delete via confirm dialog")
    logout(page)

    # ── Kenya admin sees decisions + remark ──
    login(page, "kenya.admin@example.com")
    page.goto(f"{WEB}/country/requests")
    page.wait_for_load_state("networkidle")
    expect(page.get_by_text("Still selling well")).to_be_visible()
    ok(True, "country admin sees rejection remark in list")
    shot(page, "15-country-requests-decided")
    page.get_by_role("button", name="Turmeric Powder").click()
    expect(page.get_by_role("dialog").get_by_text("Remark from Super Admin")).to_be_visible()
    shot(page, "16-country-rejected-detail")
    page.keyboard.press("Escape")
    logout(page)

    # ── mobile ──
    m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    mp = m.new_page()
    mp.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
    mp.goto(f"{WEB}/?country=UG")
    mp.wait_for_load_state("networkidle")
    sw = mp.evaluate("document.documentElement.scrollWidth")
    ok(sw <= 390, f"mobile public: no horizontal scroll ({sw})")
    mp.screenshot(path=str(OUT / "17-mobile-public.png"))
    login(mp, "uganda.admin@example.com")
    sw = mp.evaluate("document.documentElement.scrollWidth")
    ok(sw <= 390, f"mobile country catalogue: no horizontal scroll ({sw})")
    mp.screenshot(path=str(OUT / "18-mobile-country.png"))
    browser.close()

print(f"\n{checks - len([e for e in errors if not e.startswith(('console', 'pageerror', 'mobile'))])}/{checks} checks passed")
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)
