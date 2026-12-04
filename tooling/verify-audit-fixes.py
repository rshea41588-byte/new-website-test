"""Verify the December SEO fixes across every sitemap destination."""
import importlib.util
import json
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('technical', ROOT / 'tooling/verify-technical-seo.py')
technical = importlib.util.module_from_spec(spec)
spec.loader.exec_module(technical)


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.text = []
        self.suppressed = 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))
        if tag in ['script', 'style']:
            self.suppressed += 1

    def handle_endtag(self, tag):
        if tag in ['script', 'style']:
            self.suppressed -= 1

    def handle_data(self, data):
        if not self.suppressed:
            self.text.append(data)


def nodes(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child)


def normalize(value):
    return re.sub(r'\s+', ' ', unescape(value)).strip()


addresses = [node.text for node in ElementTree.parse(ROOT / 'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
controls = 0
for address in addresses:
    source = technical.source_file(address).read_text(encoding='utf-8')
    page = Page(source)
    ids = [attrs['id'] for _, attrs in page.elements if 'id' in attrs]
    assert len(ids) == len(set(ids)), f'Duplicate IDs on {address}'
    assert len([tag for tag, _ in page.elements if tag == 'h1']) == 1, address
    assert any(tag == 'meta' and attrs.get('property') == 'og:image' for tag, attrs in page.elements), address
    assert 'navigator.clipboard' not in source, address
    for tag, attrs in page.elements:
        classes = set(attrs.get('class', '').split())
        if tag == 'button' and classes.intersection({'hamburger', 'mm-toggle', 'faq-question'}):
            assert attrs.get('aria-expanded') in ['true', 'false'], address
            assert attrs.get('aria-controls') in ids, address
            controls += 1
        if tag == 'a' and attrs.get('href', '').endswith('/Blog'):
            raise AssertionError(f'Noncanonical blog link on {address}')
    for slug in ['privacy-policy', 'cookie-policy', 'terms-of-service']:
        assert any(tag == 'a' and attrs.get('href') == '/' + slug + '.html' for tag, attrs in page.elements), (address, slug)
    for raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>([\s\S]*?)</script>', source):
        for node in nodes(json.loads(raw)):
            kind = node.get('@type', [])
            kind = [kind] if isinstance(kind, str) else kind
            assert 'openingHoursSpecification' not in node and 'openingHours' not in node, address
            links = node.get('sameAs', [])
            if isinstance(links, list):
                if 'Person' in kind:
                    assert all('/in/' in link or 'proadvisor.intuit.com' in link or 'tiktok.com/@ryan' in link for link in links), address
                if set(kind).intersection({'Organization', 'AccountingService', 'LocalBusiness'}):
                    assert not any('/in/' in link or 'proadvisor.intuit.com' in link for link in links), address
            if address.endswith('/') and address == technical.ORIGIN + '/' and 'BreadcrumbList' in kind:
                assert len(node.get('itemListElement', [])) > 1, address

home = (ROOT / 'index.html').read_text(encoding='utf-8')
assert 'itemscope itemtype="https://schema.org/Person"' not in home
assert len(re.findall(r'data-service="', home)) == 4
assert 'href="sms:+16037598547"' in home
payroll = (ROOT / 'Blog/payroll-taxes-florida-small-business.html').read_text(encoding='utf-8')
for removed in ['Wednesday paydays are due Friday', '$168,600 (2024)', 'Electronic filing is required once you have employees', 'interest at 1% per month']:
    assert removed not in payroll, removed
tax = (ROOT / 'pages/guides/tax-prep-cost-orlando.html').read_text(encoding='utf-8')
assert 'inflation-adjusted' not in tax and 'var R={i1040:' not in tax
assert 'next ones up' not in (ROOT / 'Blog/tax-deadlines-winter-park-fl-small-business.html').read_text(encoding='utf-8')
print(f'Verified audit fixes on {len(addresses)} pages and {controls} menu or FAQ controls, policy destinations, preview images, identity graphs, contact actions and corrected financial claims.')
