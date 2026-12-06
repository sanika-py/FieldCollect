env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l and not l.startswith("#"))
PWS = {k: env[f"SEED_PASSWORD_{k}"].strip('"') for k in ["MANAGER", "AGENT", "ADMIN"]}
BASE = "https://analyzer-pro-12--2uekxq7w.preview.emergentagent.com"
CASE_ID = "f9571f3b-6e1a-5d0e-8a3f-79a0cebb1e27"
EXC_ID = "33d94ed6-d35c-4445-a85f-8d8daa461385"
REC_ID = "7dcbef90-b510-466e-b4c3-618d1a1d3e81"
errors = []
page.on("console", lambda m: errors.append((page.url, m.text)) if m.type in ("error", "warning") else None)

async def login(role, email, keyboard=False):
    await page.context.clear_cookies()
    await page.goto(BASE + "/login")
    await page.wait_for_selector('[data-testid=login-email-input]')
    if keyboard:
        await page.focus('[data-testid=login-email-input]')
        await page.keyboard.type(email)
        await page.keyboard.press("Tab")
        await page.keyboard.type(PWS[role])
        await page.keyboard.press("Enter")
    else:
        await page.fill('[data-testid=login-email-input]', email)
        await page.fill('[data-testid=login-password-input]', PWS[role])
        await page.click('[data-testid=login-submit-button]')
    await page.wait_for_function("() => !location.pathname.startsWith('/login')", timeout=15000)
    print(f"LOGIN {role} -> {page.url}")

await page.set_viewport_size({"width": 1280, "height": 900})
# ADMIN
try:
    await login("ADMIN", "admin@demo.fieldcollect")
    for p in ["/cases", "/cases/" + CASE_ID, "/recommendations"]:
        await page.goto(BASE + p)
        await page.wait_for_timeout(2500)
        print(f"ADMIN visit {p} -> {page.url}")
    for m, p in [("GET", "/api/v1/cases"), ("GET", "/api/v1/recommendations"), ("GET", f"/api/v1/cases/{CASE_ID}"),
                 ("POST", f"/api/v1/recommendations/{REC_ID}/approve"), ("POST", f"/api/v1/cases/{CASE_ID}/follow-up")]:
        r = await (page.request.get(BASE + p) if m == "GET" else page.request.post(BASE + p, data={"next_follow_up_at": "2026-12-20T10:00:00Z", "note": "TEST_"}))
        print(f"ADMIN API {m} {p} -> {r.status} {(await r.text())[:120]}")
    for p, tid in [("/dashboard", None), ("/borrowers", None), ("/reconciliation", None), ("/audit", None), ("/admin", "page-admin")]:
        await page.goto(BASE + p)
        await page.wait_for_timeout(2500)
        txt = await page.inner_text("main") if await page.locator("main").count() else (await page.inner_text("body"))[:300]
        print(f"ADMIN page {p} url={page.url} text={txt[:160]!r}")
    print("ADMIN page copy:", await page.locator('[data-testid=page-admin]').all_inner_texts())
    await page.goto(BASE + "/reconciliation/" + EXC_ID)
    await page.wait_for_timeout(2500)
    if await page.locator('[data-testid=exception-resolve-note]').count():
        col = await page.eval_on_selector('[data-testid=exception-resolve-note]', "e => getComputedStyle(e, '::placeholder').color")
        print("Resolve note placeholder colour:", col)
    nav = await page.locator("nav a").all_inner_texts()
    print("ADMIN nav:", nav)
except Exception as e:
    print("ADMIN FAIL", e)

# AGENT keyboard login
try:
    await login("AGENT", "agent@demo.fieldcollect", keyboard=True)
    await page.goto(BASE + "/cases")
    await page.wait_for_timeout(2500)
    print("AGENT cases rows:", await page.locator('[data-testid^=case-row-], [data-testid^=case-card-]').count())
    await page.goto(BASE + "/recommendations")
    await page.wait_for_timeout(2500)
    print("AGENT recs cards:", await page.locator('[data-testid^=recommendation-card-]').count(),
          "approve:", await page.locator('[data-testid^=recommendation-approve-]').count(),
          "reject:", await page.locator('[data-testid^=recommendation-reject-]').count(),
          "override:", await page.locator('[data-testid^=recommendation-override-]').count())
    await page.goto(BASE + "/cases/" + CASE_ID)
    await page.wait_for_timeout(2500)
    print("AGENT case detail:", await page.locator('[data-testid=case-detail-page]').count(),
          "close btn:", await page.locator('[data-testid=case-close-button]').count(), "assign:", await page.locator('[data-testid=case-assign-select]').count())
    col = None
    if await page.locator('[data-testid=activity-note]').count():
        col = await page.eval_on_selector('[data-testid=activity-note]', "e => getComputedStyle(e, '::placeholder').color")
    print("Activity note placeholder colour:", col)
except Exception as e:
    print("AGENT FAIL", e)

# Responsive + console sweep
errors.clear()
for role, email in [("AGENT", "agent@demo.fieldcollect"), ("MANAGER", "manager@demo.fieldcollect")]:
    try:
        await page.set_viewport_size({"width": 1280, "height": 900})
        await login(role, email)
        for w in [1280, 390]:
            await page.set_viewport_size({"width": w, "height": 900 if w == 1280 else 844})
            for p in ["/cases", "/recommendations", "/cases/" + CASE_ID, "/verification"]:
                await page.goto(BASE + p)
                await page.wait_for_timeout(2500)
                sw = await page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                print(f"{role} {w} {p} scroll={sw} ok={sw[0] <= sw[1]}")
                if w == 390 and p == "/cases/" + CASE_ID and role == "MANAGER":
                    await page.screenshot(path="/app/test_reports/step10_screens/r_case_390.jpeg", quality=40)
    except Exception as e:
        print("SWEEP FAIL", role, e)
print("CONSOLE (sweep):", errors)
