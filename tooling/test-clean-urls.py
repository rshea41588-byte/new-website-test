"""Exercise clean routes over HTTP and scheduled publication in a temporary fixture."""
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preview = load('preview', ROOT / 'tooling/preview-site.py')
server = preview.ThreadingHTTPServer(('127.0.0.1', 0), preview.Preview)
Thread(target=server.serve_forever, daemon=True).start()
connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)


def request(path, method='GET'):
    connection.request(method, path)
    response = connection.getresponse()
    data = response.read()
    return response.status, dict(response.getheaders()), data


try:
    for rule in preview.CONFIG['rewrites']:
        clean, source = rule['source'], rule['destination']
        query = '?utm_source=route-test&ref=existing-link'
        status, headers, _ = request(clean + '.html' + query)
        assert status == 308 and headers['Location'] == clean + query, (clean, status, headers)
        status, headers, body = request(clean + query)
        assert status == 200, (clean, status)
        assert body == (ROOT / source.lstrip('/')).read_bytes(), clean
        assert f'href="https://www.sheabusinesssolutions.com{clean}"'.encode() in body, clean
        assert request(clean, 'HEAD')[0] == 200
        if source.startswith('/pages/'):
            status, headers, _ = request(source + query)
            assert status == 308 and headers['Location'] == clean + query, (source, headers)
    for alias, clean in [('/index.html', '/'), ('/Blog/index.html', '/Blog/'), ('/Blog', '/Blog/')]:
        status, headers, _ = request(alias + '?ref=test')
        assert status == 308 and headers['Location'] == clean + '?ref=test'
        assert request(clean)[0] == 200
    # Check the current IndexNow verification file without pinning a particular key.
    keys = [p for p in ROOT.glob('*.txt') if len(p.stem) == 32]
    assert len(keys) == 1 and keys[0].read_text().strip() == keys[0].stem
    for asset in ['/' + keys[0].name,
                  '/images/logo_header_440.webp', '/assets/site-ui.js', '/thank-you/']:
        assert request(asset)[0] == 200, asset
    for missing in ['/clean-route-missing', '/clean-route-missing.html', '/docs/file-organization.md',
                    '/Blog/first-month-after-quickbooks-cleanup-orlando.html']:
        assert request(missing)[0] == 404, missing
    for retired in ['/api/lead-log', '/google6fb6dbc31d8bbc9a.html', '/6e2bb6923e0d1808deab92ba79f8cef4.txt']:
        assert request(retired)[0] == 404, retired
finally:
    connection.close()
    server.shutdown()
    server.server_close()
print(f'HTTP checks passed for {len(preview.CONFIG["rewrites"])} clean pages, legacy redirects, queries, source aliases, verification files and missing pages.')

publisher = load('publisher', ROOT / '_scheduled/publish_due.py')
with tempfile.TemporaryDirectory(prefix='shea-clean-urls-') as directory:
    fixture = Path(directory).resolve()
    assert fixture.is_relative_to(Path(tempfile.gettempdir()).resolve())
    (fixture / '_scheduled').mkdir()
    (fixture / 'Blog').mkdir()
    for filename in ['sitemap.xml', 'vercel.json', 'Blog/index.html']:
        (fixture / filename).write_bytes((ROOT / filename).read_bytes())
    slug = 'fixture-clean-article.html'
    meta = {'slug': slug, 'publish_date': '2026-01-01', 'tag': 'Test', 'card_title': 'Fixture article',
            'card_desc': 'Temporary route test.', 'date_label': 'January 2026', 'readtime': '5 min read'}
    source = (ROOT / 'Blog/what-does-a-bookkeeper-do-orlando.html').read_text(encoding='utf-8')
    source = source.replace('/Blog/what-does-a-bookkeeper-do-orlando', '/Blog/fixture-clean-article')
    queued = fixture / '_scheduled' / slug
    queued.write_text(source, encoding='utf-8')
    (fixture / '_scheduled/manifest.json').write_text(json.dumps({'posts': [meta]}), encoding='utf-8')
    publisher.ROOT = str(fixture)
    publisher.SCHED = str(fixture / '_scheduled')

    def snapshot():
        return {str(file.relative_to(fixture)): hashlib.sha256(file.read_bytes()).hexdigest()
                for file in fixture.rglob('*') if file.is_file()}

    publisher.DRY = True
    before = snapshot()
    publisher.main()
    assert snapshot() == before, 'Dry run changed the fixture'
    publisher.DRY = False
    publisher.main()
    config = json.loads((fixture / 'vercel.json').read_text(encoding='utf-8'))
    assert {'source': '/Blog/fixture-clean-article', 'destination': '/Blog/' + slug} in config['rewrites']
    assert {'source': '/Blog/' + slug, 'destination': '/Blog/fixture-clean-article', 'permanent': True} in config['redirects']
    locs = [node.text for node in ElementTree.parse(fixture / 'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    assert locs.count(publisher.BASE + '/Blog/fixture-clean-article') == 1
    assert not any(value.endswith('.html') for value in locs)
    assert f'href="{publisher.BASE}/Blog/fixture-clean-article"' in (fixture / 'Blog/index.html').read_text(encoding='utf-8')
    before = snapshot()
    publisher.main()
    publisher.apply_routes(meta)
    publisher.apply_sitemap(meta)
    publisher.apply_index(meta)
    assert snapshot() == before, 'Repeated publication duplicated or changed output'
    invalid = source.replace('rel="canonical" href="' + publisher.BASE + '/Blog/fixture-clean-article"',
                             'rel="canonical" href="' + publisher.BASE + '/Blog/fixture-clean-article.html"')
    assert invalid != source
    queued.write_text(invalid, encoding='utf-8')
    try:
        publisher.validate_schema(str(queued), slug)
    except SystemExit as error:
        assert 'CANONICAL GATE FAIL' in str(error)
    else:
        raise AssertionError('Publisher accepted a legacy canonical')
    for invalid, expected in [
        (source.replace('"@context":', '"@context": "https://schema.org", "@context":', 1), 'Duplicate structured data property'),
        (source.replace('/assets/site-consent.js', '/assets/bv-attr.js'), 'PRIVACY GATE FAIL'),
        (source + '<script>fetch("/api/lead-log")</script>', 'PRIVACY GATE FAIL'),
        (source + '<label class="sbs-share"></label>', 'PRIVACY GATE FAIL')
    ]:
        assert invalid != source
        queued.write_text(invalid, encoding='utf-8')
        try:
            publisher.validate_schema(str(queued), slug)
        except SystemExit as error:
            assert expected in str(error), str(error)
        else:
            raise AssertionError(f'Publisher failed to detect {expected}')
print('Scheduled publisher checks passed: no dry run writes, clean article route, permanent legacy redirect, clean sitemap and card, repeat safety and canonical guard.')
