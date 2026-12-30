"""Offline checks for the homepage price links, service picker, reviews and quote form."""
import runpy
from pathlib import Path
from playwright.sync_api import sync_playwright

site = runpy.run_path(str(Path(__file__).with_name('verify-privacy-browser.py')))
HOME = site['BASE'] + '/'
SERVICES = {
    'monthly': ('/bookkeeping-services-orlando', 'Monthly Bookkeeping'),
    'payroll': ('/payroll-services-orlando', 'Payroll Processing'),
    'tax': ('/small-business-tax-prep-orlando', 'Tax Preparation'),
    'cleanup': ('/quickbooks-cleanup-orlando', 'QuickBooks Setup / Cleanup'),
}


def click(link):
    # Avoid the fixed header and phone bar when bringing a control into view.
    link.evaluate("e => e.scrollIntoView({block:'center', behavior:'instant'})")
    link.click()


def selected(p, key):
    assert p.locator('[role="tab"][aria-selected="true"]').get_attribute('id') == 'choose-' + key
    assert p.get_by_role('tabpanel').get_attribute('id') == 'service-' + key
    assert p.locator('[role="tab"][tabindex="0"]').count() == 1


def check_portrait(p):
    ring = p.locator('.hero-badge-ring')
    toggle = p.locator('.hero-orbit-toggle')

    def check_running():
        p.get_by_role('button', name='Pause portrait animation').wait_for()
        assert ring.evaluate("""el => {
            const style = getComputedStyle(el);
            return style.animationDuration === '14s' && style.animationIterationCount === 'infinite'
                && style.animationPlayState === 'running';
        }""")
        start = ring.evaluate('el => getComputedStyle(el).transform')
        p.wait_for_function("""start =>
            getComputedStyle(document.querySelector('.hero-badge-ring')).transform !== start
        """, arg=start)
        assert p.locator('.hero-img-frame, .hero-stars-tag, .hero-badge-tag').evaluate_all(
            "els => els.every(el => getComputedStyle(el).transform === 'none')")

    # The dot starts on its own even when the browser requests reduced motion.
    check_running()
    click(toggle)
    assert ring.evaluate("el => getComputedStyle(el).animationPlayState === 'paused'")
    assert toggle.get_attribute('aria-label') == 'Play portrait animation'
    p.emulate_media(reduced_motion='no-preference')
    assert ring.evaluate("el => getComputedStyle(el).animationPlayState === 'paused'")
    toggle.press('Space')
    check_running()
    p.emulate_media(reduced_motion='reduce')
    check_running()


def check_picker(browser, width, height):
    p, requests, errors, _ = site['local_page'](browser, width, height)
    p.emulate_media(reduced_motion='reduce')
    p.goto(HOME)
    site['button'](p, '.cm', 'Necessary only')
    p.evaluate('document.fonts.ready')
    check_portrait(p)
    assert p.locator('h1').all_text_contents() == ['Bookkeeping, Payroll & Tax Services in Orlando, FL']
    assert p.locator('.hero-price-bar a').count() == p.get_by_role('tab').count() == 4
    selected(p, 'cleanup')
    for key, (path, service) in SERVICES.items():
        click(p.locator(f'.hero-price-bar a[href="#service-{key}"]'))
        selected(p, key)
        assert p.evaluate('document.activeElement.id') == 'choose-' + key
        assert p.locator('#services-title').bounding_box()['y'] >= 58
        panel = p.locator('#service-' + key)
        assert panel.locator('.service-actions a:not(.btn)').get_attribute('href') == path
        assert path in site['ROUTES']
        assert panel.locator('.service-actions .btn').get_attribute('href') == p.locator(
            '.hero-actions a[href*="calendly.com"]').get_attribute('href')
        quote = panel.locator('blockquote').inner_text().strip('“”')
        card = p.locator('#review-' + key)
        assert quote in ' '.join(card.locator('.testimonial-text').text_content().split())
        click(panel.locator('.service-review a'))
        p.wait_for_function("id => document.activeElement.id === id", arg='review-' + key)
        p.wait_for_function("""id => {
            const rect = document.getElementById(id).getBoundingClientRect();
            return rect.left >= 0 && rect.right <= innerWidth && rect.top >= 58 && rect.top < innerHeight;
        }""", arg='review-' + key)
        p.go_back()
        selected(p, key)
        click(p.locator(f'#pricing [data-service="{service}"]'))
        assert p.url == HOME + '#contact'
        assert p.locator('#contactForm select[name="service"]').input_value() == service
        p.go_back()
        selected(p, key)

    click(p.locator('#choose-monthly'))
    for key, name in [('End', 'payroll'), ('ArrowRight', 'cleanup'), ('ArrowLeft', 'payroll'),
                      ('Home', 'cleanup'), ('ArrowDown', 'tax' if width <= 768 else 'monthly')]:
        p.keyboard.press(key)
        selected(p, name)
        assert p.evaluate('document.activeElement.id') == 'choose-' + name
    p.goto(HOME + '#service-payroll')
    p.reload()
    selected(p, 'payroll')
    for w in [320, 390, 531, 768, 820, 951, 1041, 1151, 1366, 1440]:
        p.set_viewport_size({'width': w, 'height': height})
        p.evaluate('document.fonts.ready')
        assert p.evaluate('document.body.scrollWidth <= innerWidth'), w
        assert p.evaluate("""() => ['.hero-actions > .btn', '.hero-badge-tag', '.hero-price-bar',
            '.service-frame', '.pricing-grid'].every(s => {
                const r = document.querySelector(s).getBoundingClientRect();
                return r.left >= 0 && r.right <= innerWidth;
            })"""), w
    assert all(url.endswith('/api/consent') for url, _, _ in requests)
    assert not errors, errors
    p.context.close()


def check_fallback(browser):
    p, sent, errors, _ = site['local_page'](browser, js=False)
    p.goto(HOME)
    assert p.locator('.service-answer:visible').count() == 4
    for key in SERVICES:
        click(p.locator(f'.hero-price-bar a[href="#service-{key}"]'))
        assert p.url == HOME + '#service-' + key
    assert not sent and not errors, (sent, errors)
    p.context.close()


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        check_picker(browser, 1440, 900)
        check_picker(browser, 390, 844)
        check_fallback(browser)
        browser.close()
    print('Portrait motion, homepage shortcuts, reviews, service details, keyboard, pricing, layouts and fallback passed.')
