import re
env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l and not l.startswith("#"))
PW = env["SEED_PASSWORD_MANAGER"].strip('"')
BASE = "https://analyzer-pro-12--2uekxq7w.preview.emergentagent.com"
CASE_ID = "f9571f3b-6e1a-5d0e-8a3f-79a0cebb1e27"
EXC_ID = "33d94ed6-d35c-4445-a85f-8d8daa461385"
errors = []
page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
await page.set_viewport_size({"width": 1280, "height": 900})

async def active():
    return await page.evaluate("""() => { const a = document.activeElement; return (a && (a.getAttribute('data-testid') || a.tagName)) + '|inDialog=' + !!(a && a.closest('[data-testid=confirm-dialog]')); }""")

try:
    await page.goto(BASE + "/login")
    await page.fill('[data-testid=login-email-input]', "manager@demo.fieldcollect")
    await page.fill('[data-testid=login-password-input]', PW)
    await page.click('[data-testid=login-submit-button]')
    await page.wait_for_url("**/dashboard", timeout=15000)
    print("LOGIN OK")
except Exception as e:
    print("LOGIN FAIL", e)

# 1 verification stale summary
try:
    await page.goto(BASE + "/verification")
    await page.wait_for_selector('[data-testid=verification-run-button]:not([disabled])', timeout=15000)
    await page.click('[data-testid=verification-run-button]')
    await page.wait_for_selector('[data-testid=verification-run-summary]', timeout=15000)
    print("RUN1 summary:", await page.inner_text('[data-testid=verification-run-summary]'))
    async def fail(route):
        await route.fulfill(status=500, body='{"error":{"code":"X","message":"boom"}}', content_type="application/json")
    await page.route("**/api/v1/verification/run**", fail)
    await page.click('[data-testid=verification-run-button]')
    await page.wait_for_selector('[data-testid=verification-run-error]', timeout=15000)
    await page.wait_for_timeout(500)
    print("RUN2 error visible:", await page.is_visible('[data-testid=verification-run-error]'),
          "summary count:", await page.locator('[data-testid=verification-run-summary]').count())
    await page.unroute("**/api/v1/verification/run**")
    await page.screenshot(path="/app/test_reports/step10_screens/r_verif_error.jpeg", quality=40)
    # third run after error: success again, error should clear
    await page.click('[data-testid=verification-run-button]')
    await page.wait_for_selector('[data-testid=verification-run-summary]', timeout=15000)
    print("RUN3 summary:", await page.locator('[data-testid=verification-run-summary]').count(), "error:", await page.locator('[data-testid=verification-run-error]').count())
except Exception as e:
    print("VERIF FAIL", e)

# 2 resolve dialog focus
try:
    await page.goto(BASE + "/reconciliation/" + EXC_ID)
    await page.wait_for_selector('[data-testid=exception-resolve-form]', timeout=15000)
    form = page.locator('[data-testid=exception-resolve-form]')
    for kind in ["Escape", "GoBack"]:
        await page.fill('[data-testid=exception-resolve-note]', "TEST_ note for focus check only")
        if await page.locator('[data-testid=exception-resolve-evidence]').count():
            ev = page.locator('[data-testid=exception-resolve-evidence]')
            tag = await ev.evaluate("e => e.tagName")
            if tag in ("INPUT", "TEXTAREA"):
                await ev.fill("TEST_evidence")
        await page.click('[data-testid=exception-resolve-submit]')
        try:
            await page.wait_for_selector('[data-testid=confirm-dialog]', timeout=5000)
        except Exception:
            print("RESOLVE dialog did not open; error:", await page.locator('[data-testid=exception-resolve-error]').all_inner_texts())
            break
        await page.wait_for_timeout(400)
        print(f"RESOLVE[{kind}] open focus:", await active())
        if kind == "Escape":
            await page.keyboard.press("Escape")
        else:
            await page.click('[data-testid=confirm-dialog-cancel-button]')
        await page.wait_for_selector('[data-testid=confirm-dialog]', state="detached", timeout=5000)
        await page.wait_for_timeout(400)
        print(f"RESOLVE[{kind}] after close focus:", await active())
except Exception as e:
    print("RESOLVE FAIL", e)

# 3 recommendations decision dialog focus + filter
try:
    await page.goto(BASE + "/recommendations")
    await page.wait_for_selector('[data-testid^=recommendation-card-]', timeout=15000)
    card = page.locator('[data-testid^=recommendation-card-]').filter(has_text="BRW-002").first
    rid = (await card.get_attribute("data-testid")).replace("recommendation-card-", "")
    print("BRW-002 rec id", rid, "approve btns:", await page.locator('[data-testid^=recommendation-approve-]').count(),
          "override btns:", await page.locator('[data-testid^=recommendation-override-]').count())
    await page.click(f'[data-testid=recommendation-reject-{rid}]')
    await page.wait_for_selector('[data-testid=decision-form]', timeout=5000)
    for kind in ["Escape", "GoBack"]:
        await page.fill('[data-testid=decision-reason]', "TEST_ reason for focus only, cancel")
        await page.click('[data-testid=decision-submit]')
        await page.wait_for_selector('[data-testid=confirm-dialog]', timeout=5000)
        await page.wait_for_timeout(400)
        print(f"DECISION[{kind}] open focus:", await active())
        if kind == "Escape":
            await page.keyboard.press("Escape")
        else:
            await page.click('[data-testid=confirm-dialog-cancel-button]')
        await page.wait_for_selector('[data-testid=confirm-dialog]', state="detached", timeout=5000)
        await page.wait_for_timeout(400)
        print(f"DECISION[{kind}] after close focus:", await active())
    await page.goto(BASE + "/recommendations")
    await page.wait_for_selector('[data-testid^=recommendation-card-]', timeout=15000)
    before = await page.locator('[data-testid^=recommendation-card-]').count()
    await page.select_option('[data-testid=recommendations-filter]', "INSUFFICIENT_EVIDENCE")
    await page.wait_for_timeout(1500)
    print("FILTER empty:", await page.locator('[data-testid=recommendations-empty]').all_inner_texts(),
          "cards:", await page.locator('[data-testid^=recommendation-card-]').count())
    await page.screenshot(path="/app/test_reports/step10_screens/r_rec_filter_empty.jpeg", quality=40)
    await page.click('[data-testid=recommendations-clear-filter-button]')
    await page.wait_for_timeout(1500)
    print("FILTER cleared cards:", await page.locator('[data-testid^=recommendation-card-]').count(), "before", before,
          "filter value:", await page.input_value('[data-testid=recommendations-filter]'))
except Exception as e:
    print("REC FAIL", e)

# 4 case follow-up
try:
    await page.goto(BASE + "/cases/" + CASE_ID)
    await page.wait_for_selector('[data-testid=case-follow-up-input]', timeout=15000)
    print("followup initial:", await page.input_value('[data-testid=case-follow-up-input]'))
    await page.fill('[data-testid=case-follow-up-input]', "2026-11-01T10:00")
    await page.click('[data-testid=case-follow-up-save]')
    await page.wait_for_timeout(2000)
    print("PAST err:", await page.locator('[data-testid=case-action-error]').all_inner_texts(),
          "saved:", await page.locator('[data-testid=case-action-saved]').all_inner_texts())
    await page.screenshot(path="/app/test_reports/step10_screens/r_case_past.jpeg", quality=40)
    await page.reload()
    await page.wait_for_selector('[data-testid=case-follow-up-input]', timeout=15000)
    print("after reload:", await page.input_value('[data-testid=case-follow-up-input]'))
    await page.fill('[data-testid=case-follow-up-input]', "2026-12-10T11:00")
    await page.click('[data-testid=case-follow-up-save]')
    await page.wait_for_timeout(2000)
    print("FUTURE err:", await page.locator('[data-testid=case-action-error]').all_inner_texts(),
          "saved:", await page.locator('[data-testid=case-action-saved]').all_inner_texts())
    await page.reload()
    await page.wait_for_selector('[data-testid=case-follow-up-input]', timeout=15000)
    print("after reload2:", await page.input_value('[data-testid=case-follow-up-input]'))
except Exception as e:
    print("CASE FAIL", e)

print("CONSOLE ERRORS:", errors)
