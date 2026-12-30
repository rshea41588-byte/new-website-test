"""Run offline with the same Python and Chromium setup as verify-privacy-browser.py."""
import runpy
from pathlib import Path
from playwright.sync_api import sync_playwright

site = runpy.run_path(str(Path(__file__).with_name('verify-privacy-browser.py')))
URL = site['BASE'] + '/quickbooks-health-check'


def fits(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def choose(page, answer):
    if answer is None:
        page.get_by_role('radio', name='I’m not sure').check()
    else:
        page.locator('#choices label').nth(answer).click()
    page.locator('#next').click()


def complete(page, answers, counts):
    for step, answer in enumerate(answers, 1):
        assert page.locator('#step').inner_text() == f'Question {step} of 10'
        fits(page)
        choose(page, answer)
    assert page.locator('#results').is_visible() and page.url == URL
    assert page.locator('#responses li').count() == 10
    assert page.locator('#breakdown strong').all_text_contents() == list(map(str, counts))
    assert page.locator('#breakdown').evaluate(
        'e => [...e.children].every(n => n.getBoundingClientRect().top >= e.getBoundingClientRect().top)')
    fits(page)


def check_homepage(browser):
    p, sent, errors, _ = site['local_page'](browser)
    p.goto(site['BASE'] + '/')
    site['button'](p, '.cm', 'Necessary only')
    for width in (320, 390, 830, 1024, 1440):
        p.set_viewport_size({'width': width, 'height': 830})
        p.evaluate('document.fonts.ready')
        fits(p)
        assert p.locator('#home a[href="/quickbooks-health-check"]').count() == 1
        section = p.locator('#services ~ #health-check:has(~ #pricing)')
        assert section.locator('a').get_attribute('href') == '/quickbooks-health-check'
        assert section.locator('.health-example li').count() == 3
        sidebar = p.locator('.social-sidebar').bounding_box()
        card = section.locator('.health-example').bounding_box()
        assert not sidebar or card['x'] + card['width'] < sidebar['x'], width
    section.locator('a').click()
    p.wait_for_url(URL)
    p.locator('#quiz').wait_for()
    assert not sent and not errors, (sent, errors)
    p.context.close()


def check_assessment(browser):
    p, sent, errors, _ = site['local_page'](browser, 375, 812)
    p.goto(URL)
    p.locator('.cm').wait_for()
    p.evaluate('window.scrollTo(0, document.body.scrollHeight)')
    assert p.evaluate("document.querySelector('#next').getBoundingClientRect().bottom < document.querySelector('.cm').getBoundingClientRect().top")
    site['button'](p, '.cm', 'Necessary only')
    assert not p.locator('#previous').is_visible() and p.locator('#next').is_disabled()
    p.locator('#choices input').first.focus()
    p.keyboard.press('ArrowDown')
    p.locator('#next').click()
    p.locator('#previous').click()
    assert p.locator('#choices input').nth(1).is_checked()

    # No assessment activity may add requests or write answers to browser storage.
    traffic = []
    p.on('request', lambda req: traffic.append(req.url))
    storage = 'JSON.stringify([localStorage, sessionStorage, document.cookie])'
    baseline = p.evaluate(storage)
    complete(p, [1, None, 0, 0, 0, -1, 1, 0, -1, 0], [2, 1, 5, 2])
    assert p.locator('#recommendations h4').all_text_contents()[:3] == [
        'Reconciliation', 'Customer invoices', 'Balance differences']
    p.locator('#responses summary').click()
    p.get_by_role('button', name='Edit answer for Reconciliation').click()
    assert p.locator('#choices input').nth(1).is_checked()
    choose(p, 0)
    assert p.locator('#breakdown strong').all_text_contents() == ['1', '1', '6', '2']
    assert p.locator('#recommendations h4').first.inner_text() == 'Customer invoices'
    p.emulate_media(media='print')
    assert p.locator('.print-contact').is_visible() and p.locator('#responses').is_hidden()
    assert p.pdf(format='Letter').startswith(b'%PDF')
    p.emulate_media(media='screen')
    p.locator('#reset').click()
    assert p.locator('#next').is_disabled() and not p.locator('#responses li').count()
    p.set_viewport_size({'width': 320, 'height': 568})
    complete(p, [0] * 5 + [-1] * 4 + [0], [0, 0, 6, 4])
    assert p.locator('#result-title').inner_text() == 'Your answers look on track'
    p.locator('#reset').click()
    p.set_viewport_size({'width': 1440, 'height': 900})
    complete(p, [None] * 10, [0, 10, 0])
    assert p.locator('#result-title').inner_text() == 'What to verify'
    p.locator('#reset').click()
    complete(p, [1] * 10, [10, 0, 0])
    assert p.locator('#recommendations a').count() == 10
    assert p.evaluate(storage) == baseline and not traffic and not sent and not errors, (traffic, sent, errors)
    p.locator('#results aside .primary').click()
    p.wait_for_url(site['BASE'] + '/quickbooks-cleanup-orlando#quote-form')
    assert p.locator('#quote-form form').is_visible() and not errors
    p.context.close()


def check_privacy_and_fallback(browser):
    p, sent, errors, _ = site['local_page'](browser)
    p.goto(URL)
    site['button'](p, '.cm', 'Accept all')
    p.wait_for_function('CookieConsent.validConsent()')
    complete(p, [0] * 9 + [1], [1, 0, 9])
    assert len(sent) == 1 and sent[0][0].endswith('/api/consent') and not errors, (sent, errors)
    assert 'remaining items' not in p.locator('#summary').inner_text()
    p.reload()
    assert p.locator('#next').is_disabled() and not p.locator('#choices input:checked').count()
    p.context.close()

    p, sent, errors, _ = site['local_page'](browser, js=False)
    p.goto(URL)
    assert p.locator('#manual').is_visible() and p.locator('#manual li').count() == 10
    assert not p.locator('#quiz').is_visible() and not sent and not errors
    fits(p)
    p.context.close()


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        check_homepage(browser)
        check_assessment(browser)
        check_privacy_and_fallback(browser)
        browser.close()
    print('Health Check navigation, results, privacy, mobile layout, printing and fallback passed.')
