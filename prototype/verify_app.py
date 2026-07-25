from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    errors = []
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.on('pageerror', lambda exc: errors.append(str(exc)))

    page.goto('file:///home/claude/Engage_Prototype.html')
    time.sleep(0.5)
    page.screenshot(path='shot_1_empty.png')

    # click first patient
    page.click('.roster-item')
    time.sleep(0.3)
    page.screenshot(path='shot_2_patient_hybrid.png')

    # click CBF tab
    page.click('[data-tab="cbf"]')
    time.sleep(0.3)
    page.screenshot(path='shot_3_cbf.png')

    # click CF tab
    page.click('[data-tab="cf"]')
    time.sleep(0.3)
    page.screenshot(path='shot_4_cf.png')

    # click performance tab
    page.click('[data-tab="performance"]')
    time.sleep(0.3)
    page.screenshot(path='shot_5_performance.png')

    # test K toggle
    page.click('[data-k="20"]')
    time.sleep(0.3)
    page.screenshot(path='shot_6_performance_k20.png')

    # test search
    page.fill('#patient-search', 'diabetes')
    time.sleep(0.3)
    page.screenshot(path='shot_7_search.png')

    browser.close()
    print('Console/page errors:', errors if errors else 'NONE')
    print('Done - screenshots saved')
