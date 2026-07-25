from playwright.sync_api import sync_playwright
import time

errors = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    page.on('pageerror', lambda exc: errors.append(f'PAGEERROR: {exc}'))
    page.on('console', lambda msg: errors.append(f'CONSOLE {msg.type}: {msg.text}') if msg.type == 'error' else None)

    page.goto('file:///home/claude/Engage_Prototype.html')
    time.sleep(0.3)

    # ---- PATIENT SIGN-IN PATH (existing patient) ----
    page.click('#gate-patient')
    time.sleep(0.2)
    assert 'Find your name' in page.inner_text('.gate')
    print('[OK] Patient sign-in gate renders')

    page.fill('#pt-search', 'Afton')
    time.sleep(0.2)
    matches = page.query_selector_all('.signin-item')
    assert len(matches) > 0, 'No sign-in matches for Afton'
    print(f'[OK] Sign-in search found {len(matches)} match(es)')
    matches[0].click()
    time.sleep(0.2)

    assert 'Hi,' in page.inner_text('.pt-greeting')
    print('[OK] Signed in, greeting rendered:', page.inner_text('.pt-greeting'))
    print('    Progress text:', page.inner_text('.pt-progress-text'))

    rec_cards_before = page.query_selector_all('.pt-card')
    print(f'    {len(rec_cards_before)} recommendation cards shown')
    assert len(rec_cards_before) > 0

    first_card_text = page.inner_text('.pt-card')
    print('    First card:', first_card_text.replace(chr(10), ' | ')[:150])

    # mark first as done
    page.click('.do-done')
    time.sleep(0.3)
    print('    After marking done:', page.inner_text('.pt-progress-text'))
    assert '1 of' in page.inner_text('.pt-progress-text')
    print('[OK] Engagement action (mark as done) updates progress ring/counter')
    assert 'COMPLETED' in page.inner_text('.pt-body')
    print('[OK] Completed section appears')

    # mark another as skipped if available
    remaining = page.query_selector_all('.do-skip')
    if remaining:
        remaining[0].click()
        time.sleep(0.2)
        print('[OK] Skip action executed without error')

    # ---- PERSISTENCE CHECK: reload page, should remember engagement ----
    page.reload()
    time.sleep(0.3)
    # should land back on gate since ptSignedInId is in-memory state, not persisted (expected)
    assert 'Choose how' in page.inner_text('.gate')
    print('[OK] Reload returns to gate (session state resets, as expected)')

    page.click('#gate-patient')
    time.sleep(0.2)
    page.fill('#pt-search', 'Afton')
    time.sleep(0.2)
    page.click('.signin-item')
    time.sleep(0.2)
    print('    Progress after reload (localStorage persistence check):', page.inner_text('.pt-progress-text'))
    assert '1 of' in page.inner_text('.pt-progress-text')
    print('[OK] Engagement state persisted across reload via localStorage')

    # ---- SELF-SERVICE NEW PATIENT INTAKE ----
    page.click('#pt-signout')
    time.sleep(0.2)
    page.click('#pt-new')
    time.sleep(0.2)
    assert 'Let' in page.inner_text('.intake-wrap')
    print('[OK] Self-service intake form renders for patient role')

    page.fill('#in-name', 'Self Registered')
    page.fill('#in-age', '30')
    page.fill('.cond-search', 'hypertension')
    time.sleep(0.2)
    cbs = page.query_selector_all('.cond-item input')
    assert len(cbs) > 0
    cbs[0].click()
    time.sleep(0.1)
    page.click('#in-submit')
    time.sleep(0.3)
    assert 'Hi, Self' in page.inner_text('.pt-greeting')
    print('[OK] Self-registered patient lands directly on their own home dashboard')
    print('    Notice shown:', 'no recorded' in page.inner_text('.pt-body') or 'new here' in page.inner_text('.pt-body').lower())

    context.close()
    browser.close()

print()
print('=== ERRORS ===' if errors else '=== NO ERRORS ===')
for e in errors:
    print(e)
