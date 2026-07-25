from playwright.sync_api import sync_playwright
import time

errors = []

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.on('pageerror', lambda exc: errors.append(f'PAGEERROR: {exc}'))
        page.on('console', lambda msg: errors.append(f'CONSOLE {msg.type}: {msg.text}') if msg.type == 'error' else None)

        page.goto('file:///home/claude/Engage_Prototype.html')
        time.sleep(0.3)
        assert 'Choose how you' in page.inner_text('.gate'), 'Gate screen missing'
        print('[OK] Role gate renders')

        # ---- CARE TEAM PATH ----
        page.click('#gate-care')
        time.sleep(0.2)
        assert len(page.query_selector_all('.roster-item')) == 113, 'Roster should show 113 patients'
        print('[OK] Care team roster loaded (113 patients)')

        page.click('.roster-item')
        time.sleep(0.2)
        assert 'Recommended Care' in page.inner_text('#care-tabs')
        print('[OK] Patient selected, tabs present')
        first_card = page.inner_text('.rec-card')
        print('    Sample recommended card:', first_card.replace(chr(10), ' | ')[:120])

        page.click('[data-tab="compare"]')
        time.sleep(0.2)
        assert len(page.query_selector_all('.compare-col')) == 3, 'Compare view should show 3 columns'
        print('[OK] Compare Engines shows 3 columns')

        page.click('button[data-sec="insights"]')
        time.sleep(0.2)
        assert 'System Insights' in page.inner_text('#content')
        assert len(page.query_selector_all('#content svg')) == 2
        print('[OK] System Insights (admin) view renders with 2 charts, separate from patient nav')

        page.click('button[data-sec="patients"]')
        time.sleep(0.2)

        # ---- ENROLL NEW PATIENT (care team) ----
        page.click('#add-patient-btn')
        time.sleep(0.2)
        page.fill('#in-name', 'Test Newperson')
        page.fill('#in-age', '55')
        page.select_option('#in-gender', 'F')
        page.fill('.cond-search', 'diabetes')
        time.sleep(0.2)
        cbs = page.query_selector_all('.cond-item input')
        assert len(cbs) > 0, 'No condition checkboxes found for diabetes search'
        cbs[0].click()
        time.sleep(0.1)
        page.click('#in-submit')
        time.sleep(0.3)
        assert 'Test Newperson' in page.inner_text('#roster')
        print('[OK] New patient enrolled via Care Team, appears in roster')
        assert 'no recorded care history' in page.inner_text('#content')
        print('[OK] Cold-start notice shown for new patient')
        rec_cards = page.query_selector_all('.rec-card')
        print(f'    Cold-start patient generated {len(rec_cards)} live recommendations')

        browser.close()
        return True
    return False

ok = run()
print()
print('=== ERRORS ===' if errors else '=== NO ERRORS ===')
for e in errors:
    print(e)
