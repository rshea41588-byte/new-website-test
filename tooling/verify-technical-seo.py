"""Check published HTML, discovery, and consent boundaries without network requests."""
import json
import re
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://www.sheabusinesssolutions.com'
CONFIG = json.loads((ROOT / 'vercel.json').read_text(encoding='utf-8'))
REWRITES = {rule['source']: rule['destination'] for rule in CONFIG['rewrites']}
REDIRECTS = {rule['source']: rule['destination'] for rule in CONFIG['redirects'] if ':' not in rule['source']}
EXCLUDED = [line.strip() for line in (ROOT / '.vercelignore').read_text().splitlines() if line.strip()]


def source_file(address):
    path = unquote(urlparse(address).path)
    seen = set()
    while path in REDIRECTS:
        assert path not in seen, f'Redirect loop at {address}'
        seen.add(path)
        path = REDIRECTS[path]
    relative = REWRITES.get(path, path).lstrip('/')
    if not relative or relative.endswith('/'):
        relative += 'index.html'
    assert not any(relative == item or (item.endswith('/') and relative.startswith(item)) for item in EXCLUDED), f'Excluded destination {address}'
    result = ROOT / relative
    assert result.is_file(), f'Missing destination {address}'
    return result


def unique_fields(pairs):
    # json.loads normally discards earlier values, hiding duplicate JSON-LD properties.
    obj = {}
    for field, value in pairs:
        if field in obj:
            raise ValueError(f'Duplicate structured data property {field!r}')
        obj[field] = value
    return obj


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.canonical = []
        self.alternates = []
        self.links = []
        self.scripts = []
        self.robots = []
        self.og_urls = []
        self.form_count = 0
        self.tax_count = 0
        self.insecure_embeds = []
        self.current = None
        self.feed(text)

    def handle_starttag(self, tag, items):
        attrs = dict(items)
        if tag == 'meta' and attrs.get('property') == 'og:url':
            self.og_urls.append(attrs.get('content'))
        if tag == 'form':
            self.form_count += 1
            self.tax_count += int('data-tax-inquiry' in attrs)
        if tag == 'iframe' and 'src' in attrs:
            self.insecure_embeds.append(attrs['src'])
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs.get('href'))
        if tag == 'link' and 'hreflang' in attrs:
            self.alternates.append(attrs['href'])
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
        if tag == 'meta' and attrs.get('name') in ('robots', 'googlebot'):
            self.robots.append(attrs.get('content', ''))
        if tag == 'script':
            self.current = {'attrs': attrs, 'text': ''}
            self.scripts.append(self.current)

    def handle_data(self, text):
        if self.current is not None:
            self.current['text'] += text

    def handle_endtag(self, tag):
        if tag == 'script':
            self.current = None


def main():
    # Reject obsolete reporting and sharing code even if it is hidden behind consent.
    for script in (ROOT / 'assets').glob('*.js'):
        text = script.read_text(encoding='utf-8').lower()
        assert not any(marker in text for marker in ('bloomview', 'g-lydbn7kgbn', '/api/lead-log', 'agency_permission', 'sbs-share')), script
    assert not (ROOT / 'api/lead-log.js').exists()
    xml = ElementTree.parse(ROOT / 'sitemap.xml')
    addresses = [node.text for node in xml.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    modified = {item.find('{*}loc').text: date.fromisoformat(item.find('{*}lastmod').text) for item in xml.getroot()}
    assert len(modified) == len(addresses), 'Duplicate sitemap entry'
    articles = {}
    cards = {}
    pages = {}
    schema_count = 0
    link_count = 0
    for address in addresses:
        text = source_file(address).read_text(encoding='utf-8')
        page = Page(text)
        assert page.canonical == [address], f'Canonical conflict on {address}'
        assert page.og_urls == [address], f'Social URL mismatch on {address}'
        assert not page.insecure_embeds, f'Check automatic iframe on {address}'
        assert not re.search(r'fonts\.(googleapis|gstatic)\.com|bvg_lead_pending|bv-attr\.js|callrail\.com|bloomview|/api/lead-log|G-LYDBN7KGBN', text, re.I), address
        if page.form_count:
            assert '/assets/site-forms.js' in text and text.count('class="form-privacy"') == page.form_count, address
            assert 'sbs-share' not in text and 'agency_permission' not in text, address
            assert not page.tax_count or '/assets/site-measurement.js' not in text, address
        copy = ' '.join(unescape(re.sub('<[^>]+>', ' ', text)).split())
        assert not re.search(r'(?:\bcleanup(?: work)? (?:is )?quoted flat|flat cleanup quote|'
                             r'flat quote after the file is reviewed|quote the cleanup flat|'
                             r'cleanup as (?:one |its own )?flat|cleanup starts with [^.]{0,60}flat quote)', copy, re.I), address
        assert not urlparse(address).path.endswith('.html'), f'HTML suffix on {address}'
        assert not any('noindex' in value.lower() for value in page.robots), f'Noindex on {address}'
        assert 'cookiebot.com' not in text, f'Obsolete consent dependency on {address}'
        schemas = [script for script in page.scripts if script['attrs'].get('type') == 'application/ld+json']
        assert schemas, f'No schema on {address}'
        for schema in schemas:
            try:
                doc = json.loads(schema['text'], object_pairs_hook=unique_fields)
            except ValueError as exc:
                raise AssertionError(f'{address}: {exc}') from exc
            for node in doc.get('@graph', [doc]):
                if node.get('@type') in ('Article', 'BlogPosting') and '/Blog/' in address:
                    assert node.get('url', address) == address, address
                    assert date.fromisoformat(node['dateModified'][:10]) == modified[address], address
                    assert node['datePublished'][:10] <= node['dateModified'][:10], address
                    articles[address] = (node['headline'], node['datePublished'])
                if node.get('@type') == 'Blog':
                    for post in node['blogPost']:
                        assert post['url'] not in cards, post['url']
                        cards[post['url']] = (post['headline'], post['datePublished'])
            schema_count += 1
        assert any(script['attrs'].get('src') == '/assets/site-consent.js' for script in page.scripts), f'No consent control on {address}'
        for script in page.scripts:
            attrs = script['attrs']
            combined = script['text'] + str(attrs.get('src', '')) + str(attrs.get('data-src', ''))
            tracker = any(marker in combined.lower() for marker in ('googletagmanager.com', 'oaiq', 'callrail', 'phone-click.php', 'bv-attr.js'))
            if attrs.get('type') == 'application/ld+json':
                continue
            assert not tracker, f'Use the shared consent controller for tracking on {address}'
        pages[address] = page
    assert articles == cards, 'Blog index and article structured data disagree'
    for address, page in pages.items():
        if page.alternates:
            assert address in page.alternates, f'Missing language self reference on {address}'
            for alternate in page.alternates:
                assert address in pages[alternate].alternates, f'Missing language return reference on {address}'
        for link in set(page.links):
            destination = urljoin(address, link)
            parsed = urlparse(destination)
            if parsed.scheme in ('http', 'https') and parsed.hostname in ('www.sheabusinesssolutions.com', 'sheabusinesssolutions.com'):
                assert not parsed.path.endswith('.html'), f'Legacy page link on {address}: {link}'
                source_file(destination)
                link_count += 1
    headers = {item['key'].lower(): item['value'] for group in CONFIG['headers'] for item in group['headers']}
    for name in ('content-security-policy', 'x-frame-options', 'x-content-type-options', 'referrer-policy'):
        assert headers.get(name), f'Missing security header {name}'
    assert REDIRECTS['/index.html'] == '/'
    assert REDIRECTS['/Blog'] == REDIRECTS['/Blog/index.html'] == '/Blog/'
    confirmation = Page((ROOT / 'thank-you/index.html').read_text(encoding='utf-8'))
    assert any(script['attrs'].get('src') == '/assets/site-consent.js' for script in confirmation.scripts)
    for script in confirmation.scripts:
        attrs = script['attrs']
        combined = script['text'] + str(attrs.get('src', '')) + str(attrs.get('data-src', ''))
        if any(marker in combined.lower() for marker in ('googletagmanager.com', 'oaiq', 'callrail', 'phone-click.php')):
            assert attrs.get('type') == 'text/plain', 'Ungated tracking on confirmation page'
    print(f'Verified {len(pages)} public pages, {schema_count} schema blocks, {link_count} internal links, language alternates, consent gates including confirmation, and security headers.')


if __name__ == '__main__':
    main()
