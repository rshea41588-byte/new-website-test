"""Offline, production-origin browser checks. All requests are fulfilled from disk or stubbed."""
import json
import mimetypes
from xml.etree import ElementTree
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://www.sheabusinesssolutions.com'
ROUTES = {item['source']: item['destination'] for item in json.loads((ROOT/'vercel.json').read_text())['rewrites']}


def local_page(browser, width=375, height=812, gpc=False, js=True, dnt=False):
    context = browser.new_context(viewport={'width': width, 'height': height}, java_script_enabled=js,
                                  service_workers='block')
    if gpc:
        context.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{value:true})")
    if dnt:
        context.add_init_script("Object.defineProperty(navigator,'doNotTrack',{value:'1'})")
    requests = []
    errors = []
    failed = set()

    def handle(route):
        request = route.request
        url = urlsplit(request.url)
        if url.netloc != urlsplit(BASE).netloc or request.method != 'GET':
            requests.append((url.netloc + url.path, request.post_data, request.headers.get('origin')))
            if url.netloc == 'api.web3forms.com':
                return route.fulfill(headers={'Access-Control-Allow-Origin': BASE}, json={'success': 'delivery' not in failed})
            if url.netloc == 'maps.google.com':
                return route.fulfill(content_type='text/html',body='<html>Mock map</html>')
            if url.netloc in ('www.googletagmanager.com','bzrcdn.openai.com'):
                return route.fulfill(content_type='text/javascript',body='/* Stub SDK */')
            return route.fulfill(status=204)
        path = ROUTES.get(url.path,url.path).lstrip('/')
        file = (ROOT / path).resolve()
        if file.is_dir():
            file = file / 'index.html'
        if not file.is_relative_to(ROOT) or not file.is_file():
            errors.append(url.path)
            return route.fulfill(status=404)
        mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
        if file.suffix == '.js':
            mime = 'text/javascript'
        return route.fulfill(path=file, content_type=mime)

    context.route('**/*', handle)
    page = context.new_page()
    page.set_default_timeout(4500)
    page.on('pageerror', lambda error: errors.append(str(error)))
    return page, requests, errors, failed



def button(page, target, label):
    page.locator(target).get_by_role('button', name=label, exact=True).click()


def categories(page):
    return set(page.evaluate('CookieConsent.getCookie().categories'))


def calls(requests, path):
    return [data for url, data, _ in requests if url.endswith(path)]


def check_categories(browser):
    p, requests, errors, _ = local_page(browser, 320, 568)
    p.goto(BASE + '/')
    p.locator('.cm').wait_for()
    assert p.locator('.cm').bounding_box()['height'] < 245
    assert 'hashed contact details' in p.locator('.cm').inner_text()
    assert not requests
    button(p, '.cm', 'Necessary only')
    assert categories(p) == {'necessary'}
    assert not requests
    p.locator('.sbs-cookie-settings').click()
    p.locator('.pm').wait_for()
    assert 'automatic advanced matching' in p.locator('.pm').text_content().lower()
    p.locator('.pm input[name="cc-analytics"]').evaluate('(input) => input.click()')
    button(p, '.pm', 'Save preferences')
    p.wait_for_function("document.querySelector('script[src*=googletagmanager]')")
    assert categories(p) == {'necessary', 'analytics'}
    assert p.evaluate("dataLayer.filter(a=>a[0]==='config').map(a=>a[1])") == ['G-CFY1VTMLRK']
    assert p.locator('script[src*=googletagmanager]').get_attribute('src').endswith('?id=G-CFY1VTMLRK')
    assert not calls(requests, 'oaiq.min.js')
    assert not p.locator('iframe[data-sbs-map-src][src]').count()
    p.get_by_role('button', name='Allow Google Maps').first.click()
    assert categories(p) == {'necessary', 'analytics', 'external'}
    p.wait_for_function("document.querySelector('iframe[data-sbs-map-src][src]')")
    assert not calls(requests, 'oaiq.min.js')
    p.locator('.sbs-cookie-settings').click()
    button(p, '.pm', 'Accept all')
    p.wait_for_function("document.querySelector('script[src*=bzrcdn]')")
    assert categories(p) == {'necessary', 'analytics', 'marketing', 'external'}
    assert p.evaluate("dataLayer.filter(a=>a[0]==='consent').every(a=>a[2].ad_personalization==='denied')")
    p.evaluate("""() => {
        for (const key of ['_ga','_ga_sample','_gcl_au','__obref','__oppref'])
            document.cookie = key + '=mock; Path=/; Domain=sheabusinesssolutions.com';
        localStorage.setItem('_gcl_ls', 'test');
    }""")
    other = p.context.new_page()
    other.set_default_timeout(4500)
    other.goto(BASE + '/')
    other.wait_for_function('!!window.oaiq')
    p.locator('.sbs-cookie-settings').click()
    with other.expect_navigation(timeout=6000), p.expect_navigation():
        button(p, '.pm', 'Necessary only')
    for page in [other, p]:
        page.wait_for_function("window.CookieConsent && CookieConsent.validConsent()")
        assert categories(page) == {'necessary'}
        assert not page.evaluate("!!window.oaiq || !!localStorage.getItem('_gcl_ls')")
        assert not page.locator('iframe[data-sbs-map-src][src]').count()
    assert {c['name'] for c in p.context.cookies()} == {'sbs_cookie_consent'}
    receipts = [json.loads(body) for body in calls(requests, '/api/consent')]
    assert receipts and all(set(r) == {'id','language','revision','categories'} for r in receipts)
    assert receipts[-1]['categories'] == ['necessary'], receipts
    assert all(r['revision'] == 4 for r in receipts)
    assert not errors, errors
    p.context.close()

    for key in ['marketing', 'external']:
        p, requests, errors, _ = local_page(browser)
        p.goto(BASE + '/')
        button(p, '.cm', 'Preferences')
        p.locator(f'.pm input[name="cc-{key}"]').evaluate('(input) => input.click()')
        button(p, '.pm', 'Save preferences')
        assert categories(p) == {'necessary', key}
        p.wait_for_function("dataLayer.some(a=>a[0]==='consent' && a[1]==='update')")
        assert p.evaluate('!!window.oaiq') == (key == 'marketing')
        assert not p.evaluate("dataLayer.some(a=>a[0]==='config' && a[1].startsWith('G-'))")
        assert bool(p.locator('iframe[data-sbs-map-src][src]').count()) == (key == 'external')
        if key == 'marketing':
            p.evaluate("""() => {
                const a = document.querySelector('a[href^="tel:"]');
                a.onclick = e => e.preventDefault();
                a.click(); a.click();
            }""")
            events = p.evaluate("oaiq.q.filter(a=>a[0]==='measure').map(a=>[a[1],a[3].custom_event_name,a[3].opt_out])")
            assert events == [['custom','phone_call',True]], events
        assert not errors, errors
        p.context.close()
    print('Category isolation, Maps, event labels, receipts, storage cleanup and cross-tab withdrawal passed.', flush=True)


def submit(page, form, success=True):
    form.evaluate("""f => {
        f.elements.name.value = 'Test Person';
        f.elements.phone.value = '2025550123';
        if (f.elements.email) f.elements.email.value = 'test@example.invalid';
        if (f.querySelector('textarea') && !f.querySelector('textarea').value)
            f.querySelector('textarea').value = 'Bookkeeping example only';
        if (!f.reportValidity()) throw Error('Form invalid');
        f.requestSubmit();
    }""")
    if success:
        page.wait_for_url(BASE + '/thank-you/', wait_until='load')
    else:
        form.locator('.sbs-form-status').wait_for(state='visible')
        assert form.locator('button[type="submit"]').is_enabled()


def check_forms(browser):
    p, requests, errors, failed = local_page(browser)
    p.goto(BASE + '/')
    button(p, '.cm', 'Accept all')
    form = p.locator('#heroForm')
    assert not form.locator('.sbs-share').count()
    submit(p, form)
    assert len(calls(requests, 'api.web3forms.com/submit')) == 1
    assert all(url in {'api.web3forms.com/submit', 'www.sheabusinesssolutions.com/api/consent',
                       'www.googletagmanager.com/gtag/js', 'bzrcdn.openai.com/sdk/oaiq.min.js'}
               for url, _, _ in requests), requests
    assert not calls(requests, '/api/lead-log')
    p.evaluate("""() => {
        localStorage.setItem('bv_ft', 'old');
        sessionStorage.setItem('bvg_lead_pending','old');
        localStorage.setItem('bvg_ft','old');
        document.cookie = 'bv_ft=old; Path=/';
    }""")
    p.reload()
    assert not p.evaluate("localStorage.getItem('bv_ft') || sessionStorage.getItem('bvg_lead_pending') || localStorage.getItem('bvg_ft')")
    assert 'bv_ft' not in {c['name'] for c in p.context.cookies()}
    assert not calls(requests, '/api/lead-log')
    for path in ['/?email=someone%40example.invalid', '/tax-winter-park-fl', '/privacy-policy', '/cookie-policy', '/terms-of-service']:
        p.goto(BASE + path)
        assert not p.locator('script[src*=googletagmanager],script[src*=bzrcdn]').count(), path
    assert not errors, errors
    p.context.close()

    p, requests, errors, failed = local_page(browser)
    p.goto(BASE + '/')
    button(p, '.cm', 'Accept all')
    # Capture our own event calls before the thank-you navigation, using the stub SDK.
    p.add_init_script("""window.addEventListener('pagehide', () => {
        if (!window.oaiq) return;
        const actions = window.oaiq.q.filter(a => a[0] === 'measure').map(a => a[1]);
        sessionStorage.setItem('test_events', JSON.stringify(actions));
    })""")
    for value in ('Tax Preparation', 'Multiple Services', 'Not Sure Yet', 'Monthly Bookkeeping'):
        p.goto(BASE + '/')
        form = p.locator('#contactForm')
        form.locator('select').select_option(value)
        submit(p, form)
        expected = ['lead_created'] if value == 'Monthly Bookkeeping' else []
        assert p.evaluate("JSON.parse(sessionStorage.getItem('test_events'))") == expected, value
    p.goto(BASE + '/contact')
    form = p.locator('form')
    form.locator('textarea').fill('Help with my tax return')
    submit(p, form)
    assert p.evaluate("JSON.parse(sessionStorage.getItem('test_events'))") == []
    assert not calls(requests, '/api/lead-log')
    p.goto(BASE + '/')
    form = p.locator('#heroForm')
    failed.add('delivery')
    submit(p, form, False)
    assert not calls(requests, '/api/lead-log')
    assert not p.evaluate("oaiq.q.some(a=>a[0]==='measure')")
    assert not errors, errors
    p.context.close()
    p, requests, errors, _ = local_page(browser)
    p.goto(BASE + '/')
    button(p, '.cm', 'Necessary only')
    count = tax_count = 0
    urls = [node.text for node in ElementTree.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
    for url in urls:
        p.goto(url)
        assert not p.evaluate('document.documentElement.scrollWidth > innerWidth'), url
        assert p.locator('footer .sbs-cookie-settings').count() == 1, url
        if url == BASE + '/Blog/' or '/Blog/what-does-a-quickbooks-cleanup-involve' in url:
            p.locator('.sbs-cookie-settings').click()
            button(p, '.pm', 'Necessary only')
        for i in range(p.locator('form').count()):
            if i:
                p.goto(url)
            form = p.locator('form').nth(i)
            tax_count += int(form.get_attribute('data-tax-inquiry') is not None)
            assert form.get_attribute('action') == 'https://api.web3forms.com/submit', url
            assert form.locator('.form-privacy').count() == 1, url
            assert not form.locator('.sbs-share, [name=cc], [name=bcc], [name=agency_permission]').count(), url
            count += 1
            submit(p, form)
            emails = calls(requests, 'api.web3forms.com/submit')
            assert len(emails) == count and len(requests) == count, url
            assert 'agency_permission' not in emails[-1] and 'Test Person' in emails[-1], url
            assert not errors, (url, errors)
    assert all(origin == BASE for _, _, origin in requests)
    print(f'{len(urls)} pages, {count} simulated single deliveries including {tax_count} dedicated tax forms, no secondary copies.', flush=True)
    p.context.close()


def check_old_consent(browser):
    # An old choice predates the new measurement destination and matching notice.
    p, requests, errors, _ = local_page(browser)
    p.goto(BASE + '/')
    button(p, '.cm', 'Accept all')
    p.wait_for_function('!!window.oaiq')
    cookie = next(c for c in p.context.cookies() if c['name'] == 'sbs_cookie_consent')
    value = json.loads(unquote(cookie['value']))
    assert value['revision'] == 4
    value['revision'] = 2
    cookie['value'] = quote(json.dumps(value, separators=(',', ':')))
    p.context.add_cookies([cookie, {'name': '_ga_sample', 'value': 'old-test', 'url': BASE + '/'}])
    requests.clear()
    p.reload()
    p.locator('.cm').wait_for()
    assert not requests and not errors, (requests, errors)
    assert not p.locator('script[src*=googletagmanager],script[src*=bzrcdn]').count()
    assert not any(c['name'].startswith('_ga') for c in p.context.cookies())
    p.context.close()
    print('A previous notice version needs a fresh choice and stale analytics cookies are cleared.', flush=True)


def check_signals(browser):
    for signal in ('gpc','dnt'):
        p, requests, errors, _ = local_page(browser, **{signal: True})
        p.goto(BASE + '/')
        button(p, '.cm', 'Allow maps')
        assert categories(p) == {'necessary','external'}
        assert not p.evaluate('!!window.oaiq')
        assert not p.locator('.sbs-share').count()
        submit(p, p.locator('#heroForm'))
        assert not calls(requests, '/api/lead-log')
        assert not calls(requests, 'gtag/js')
        assert not errors, errors
        p.context.close()
    p, requests, errors, _ = local_page(browser, 320, 568)
    p.goto(BASE + '/servicios-de-contabilidad-orlando')
    p.locator('.cm').wait_for()
    assert 'datos de contacto en forma de hash' in p.locator('.cm').text_content()
    button(p, '.cm', 'Preferencias')
    p.locator('.pm').wait_for()
    assert 'coincidencia avanzada automática' in p.locator('.pm').text_content()
    button(p, '.pm', 'Solo necesarias')
    form = p.locator('form')
    form.locator('textarea').fill('Necesito ayuda con mis impuestos')
    assert not form.locator('.sbs-share').count()
    assert not requests and not errors
    p.context.close()
    p, requests, errors, _ = local_page(browser, js=False)
    p.goto(BASE + '/')
    assert not p.locator('.sbs-share').count()
    assert p.locator('h1').is_visible() and not requests
    p.context.close()
    print('GPC, DNT, Spanish and disabled JavaScript passed.', flush=True)


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        check_categories(browser)
        check_old_consent(browser)
        check_signals(browser)
        check_forms(browser)
        browser.close()
