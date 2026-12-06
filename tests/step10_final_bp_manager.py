ROLE = "manager"; EMAIL = "manager@demo.fieldcollect"; PW = "Demo-najcS0K1BuQVIEVF"
SCREENS = [("dashboard","/dashboard","dashboard-page"),("borrowers","/borrowers","borrowers-page"),("borrower360","/borrowers/dca0caf5-f5d8-5eea-8126-31cb7391dbc9","borrower-profile-page"),("verification","/verification","verification-page"),("exceptions","/reconciliation","exceptions-page"),("exception_detail","/reconciliation/be1ac763-b0ec-4f6d-8cfa-c42c10dfe176","exception-detail-page"),("recommendations","/recommendations","recommendations-page"),("cases","/cases","cases-page"),("case_detail","/cases/22b3ca5b-c5a4-52d0-8f83-d4bc1adf91f2","case-detail-page"),("audit","/audit","audit-page")]
# Step 10 final: breakpoint sweep (scroll width, tables->cards, header fit) per role. ROLE/SCREENS set by caller prefix.
BASE = "https://7d57170e-0952-4c60-a147-5169e4897b46.preview.emergentagent.com"
OUT = "/app/test_reports/step10_final_screens/"
cons = []
page.on("console", lambda m: cons.append(f"{page.url.replace(BASE,'')} {m.type}: {m.text[:120]}") if m.type in ("error", "warning") and "PostHog" not in m.text else None)
await page.set_viewport_size({"width": 1280, "height": 900})
await page.goto(BASE + "/login")
await page.fill('[data-testid=login-email-input]', EMAIL)
await page.fill('[data-testid=login-password-input]', PW)
await page.click('[data-testid=login-submit-button]')
await page.wait_for_function("() => !location.pathname.startsWith('/login')", timeout=15000)
CHECK = """() => {
 const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
 const tables = Array.from(document.querySelectorAll('main table')).filter(vis).length;
 const h = document.querySelector('[data-testid=app-header]');
 const hr = h ? h.getBoundingClientRect() : null;
 const over = h ? Array.from(h.querySelectorAll('*')).filter(e => { const r = e.getBoundingClientRect(); return vis(e) && (r.right > hr.right + 1 || r.left < hr.left - 1); }).map(e => e.dataset.testid || e.tagName).slice(0, 4) : ['NO HEADER'];
 const wide = Array.from(document.querySelectorAll('main *')).filter(e => vis(e) && e.getBoundingClientRect().right > innerWidth + 1).map(e => (e.dataset.testid || e.tagName) ).slice(0, 4);
 return {sw: document.documentElement.scrollWidth, iw: innerWidth, tables, headerFits: hr ? (hr.right <= innerWidth && h.scrollWidth <= h.clientWidth + 1 && over.length === 0) : false, over, wide};
}"""
fails = []
for w in [390, 768, 1280, 1440]:
    await page.set_viewport_size({"width": w, "height": 900})
    for name, path, wait in SCREENS:
        try:
            await page.goto(BASE + path)
            await page.wait_for_selector(f'[data-testid={wait}]', timeout=15000)
            await page.wait_for_timeout(1200)
            r = await page.evaluate(CHECK)
            ok = r["sw"] == r["iw"] and r["headerFits"] and (r["tables"] == 0 if w < 640 else True)
            line = f"{ROLE} {w} {name}: sw={r['sw']} iw={r['iw']} tables={r['tables']} headerFits={r['headerFits']} over={r['over']} wide={r['wide']} url={page.url.replace(BASE,'')} {'OK' if ok else 'FAIL'}"
            print(line)
            if not ok:
                fails.append(line)
            if w in (390, 1280):
                b = await page.screenshot(type="jpeg", quality=40)
                open(f"{OUT}{ROLE}_{name}_{w}.jpeg", "wb").write(b)
        except Exception as e:
            print(f"{ROLE} {w} {name}: ERROR {str(e)[:150]}")
            fails.append(name)
print("FAILS:", fails)
print("CONSOLE:", cons)
