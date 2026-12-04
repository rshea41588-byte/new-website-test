"""Check the audit fixes against the local preview without submitting forms."""
import json
import os
import importlib.util
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'docs/previews/seo-2026-12-04'
OUTPUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(Path.home() / '.codex/skills/seo/ms-playwright'))
ORIGIN = 'http://127.0.0.1:8766'
spec = importlib.util.spec_from_file_location('preview', ROOT / 'tooling/preview-site.py')
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)
server = preview.ThreadingHTTPServer(('127.0.0.1', 8766), preview.Preview)
Thread(target=server.serve_forever, daemon=True).start()
ROUTES = ['/', '/bookkeeping-services-orlando.html', '/bookkeeping-lake-nona-fl.html',
          '/flat-rate-bookkeeping-orlando.html', '/tax-prep-cost-orlando.html',
          '/Blog/how-much-does-bookkeeping-cost-orlando.html',
          '/Blog/small-business-bookkeeping-orlando.html']
report = {'pages': [], 'javascript_errors': []}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, chromium_sandbox=True)
    context = browser.new_context(viewport={'width': 375, 'height': 812})
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(ORIGIN) else route.abort())
    page = context.new_page()
    page.set_default_timeout(10000)
    page.on('pageerror', lambda error: report['javascript_errors'].append(str(error)))
    for route in ROUTES:
        print('Checking ' + route, flush=True)
        page.goto(ORIGIN + route, wait_until='load')
        page.wait_for_timeout(1400)
        assert page.locator('h1').count() == 1, route
        button = page.locator('.hamburger')
        button.focus()
        button.press('Enter')
        assert button.get_attribute('aria-expanded') == 'true', route
        assert page.locator('#mobileMenu').is_visible(), route
        toggle = page.locator('.mm-toggle').first
        toggle.press('Enter')
        assert toggle.get_attribute('aria-expanded') == 'true', route
        assert page.locator('#' + toggle.get_attribute('aria-controls')).is_visible(), route
        page.keyboard.press('Escape')
        assert button.get_attribute('aria-expanded') == 'false', route
        assert button.evaluate('(element) => element === document.activeElement'), route
        controls = page.locator('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]),select,textarea')
        sizes = controls.evaluate_all('(elements) => elements.map(x => parseFloat(getComputedStyle(x).fontSize))')
        assert all(size >= 16 for size in sizes), (route, sizes)
        assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'), route
        assert page.locator('a[href="/privacy-policy.html"]').count(), route
        report['pages'].append({'route': route, 'keyboard_menu': 'pass', 'mobile_form_text': 'pass', 'overflow': False})
        if route == '/':
            faq = page.locator('.faq-question')
            faq.nth(1).focus()
            faq.nth(1).press('Enter')
            assert faq.first.get_attribute('aria-expanded') == 'false'
            assert faq.nth(1).get_attribute('aria-expanded') == 'true'
            assert page.locator('#' + faq.nth(1).get_attribute('aria-controls')).is_visible()
            faq.nth(1).press('Enter')
            assert faq.nth(1).get_attribute('aria-expanded') == 'false'
            for link in page.locator('#pricing [data-service]').all():
                service = link.get_attribute('data-service')
                link.click()
                assert page.locator('#contactForm select[name="service"]').input_value() == service
            assert page.locator('a[href="sms:+16037598547"]').count()
            for width in [320, 375, 390]:
                page.set_viewport_size({'width': width, 'height': 812})
                page.goto(ORIGIN)
                page.wait_for_timeout(1400)
                boxes = [page.locator(selector).first.bounding_box() for selector in ['.nav-logo', '.nav-phone', '.hamburger']]
                assert all(boxes), (width, boxes)
                assert boxes[0]['x'] + boxes[0]['width'] <= boxes[1]['x'] + 1, (width, boxes)
                assert boxes[1]['x'] + boxes[1]['width'] <= boxes[2]['x'] + 1, (width, boxes)
                page.screenshot(path=str(OUTPUT / f'home-{width}.png'))
            page.set_viewport_size({'width': 375, 'height': 812})
        if 'tax-prep-cost' in route:
            page.select_option('#bvc-type', 'scorp')
            page.select_option('#bvc-books', '2')
            page.locator('#bvc-go').click()
            assert 'quoted after a free review' in page.locator('#bvc-out').inner_text()
        if 'small-business-bookkeeping-orlando' in route:
            for key, amount in [('books', '350'), ('payroll', '100'), ('software', '30'), ('tax', '250'), ('project', '600')]:
                page.locator('#budget-' + key).fill(amount)
            page.locator('#budget-calculate').click()
            result = page.locator('#budget-result').inner_text()
            assert '$6,610.00' in result and '$6,010.00' in result
    for slug, title in [('privacy-policy', 'Privacy Policy'), ('cookie-policy', 'Cookie Policy'), ('terms-of-service', 'Terms of Service')]:
        response = page.goto(ORIGIN + '/' + slug + '.html')
        assert response.status == 200
        assert page.locator('h1').inner_text() == title
        assert page.locator('[onclick]').count() == 0
    page.set_viewport_size({'width': 1366, 'height': 768})
    page.goto(ORIGIN)
    page.wait_for_timeout(1400)
    page.screenshot(path=str(OUTPUT / 'home-desktop.png'))
    assert not report['javascript_errors'], report['javascript_errors']
    browser.close()

(OUTPUT / 'browser-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('Browser checks passed for seven templates, four pricing choices, three policies and both planning tools.', flush=True)
