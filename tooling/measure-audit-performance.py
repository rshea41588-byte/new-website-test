"""Compare three original and three edited local mobile Lighthouse runs."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'docs/previews/seo-2026-12-04'
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(Path.home() / '.codex/skills/seo/ms-playwright'))
CACHE = Path.home() / 'scoop/persist/nodejs/cache/_npx'
CLI = next(file.parent / 'cli/index.js' for file in CACHE.glob('*/node_modules/lighthouse/package.json')
           if json.loads(file.read_text(encoding='utf-8'))['version'] == '13.5.0')
spec = importlib.util.spec_from_file_location('preview', ROOT / 'tooling/preview-site.py')
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)
baseline = subprocess.check_output(['git', 'show', 'HEAD:pages/services/bookkeeping-services-orlando.html'], cwd=ROOT)


class ComparisonPreview(preview.Preview):
    def do_GET(self):
        if self.path.startswith('/audit-baseline.html'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(baseline)))
            self.end_headers()
            self.wfile.write(baseline)
            return
        return super().do_GET()


server = preview.ThreadingHTTPServer(('127.0.0.1', 8767), ComparisonPreview)
Thread(target=server.serve_forever, daemon=True).start()
results = {'lighthouse_version': '13.5.0', 'scope': 'Local preview; original HEAD versus edited bookkeeping page; simulated mobile defaults; browser sandbox enabled; no consent acceptance or form submission.', 'runs': []}
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, chromium_sandbox=True, args=['--remote-debugging-port=9227'])
    with tempfile.TemporaryDirectory(prefix='shea-lighthouse-') as temp:
        for group, route in [('baseline', 'audit-baseline.html'), ('edited', 'bookkeeping-services-orlando.html')]:
            for index in range(3):
                print(f'Measuring {group} run {index + 1} of 3', flush=True)
                target = Path(temp) / f'{group}-{index}.json'
                subprocess.run([shutil.which('node'), str(CLI), 'http://127.0.0.1:8767/' + route,
                                '--port=9227', '--only-categories=performance', '--output=json',
                                '--output-path=' + str(target), '--quiet'], check=True, timeout=100)
                data = json.loads(target.read_text(encoding='utf-8'))
                assert not data.get('runtimeError'), data.get('runtimeError')
                audits = data['audits']
                results['runs'].append({'group': group, 'run': index + 1,
                                        'score': round(data['categories']['performance']['score'] * 100),
                                        'lcp_ms': audits['largest-contentful-paint']['numericValue'],
                                        'cls': audits['cumulative-layout-shift']['numericValue'],
                                        'tbt_ms': audits['total-blocking-time']['numericValue'],
                                        'long_tasks': audits.get('long-tasks', {}).get('details', {}).get('items', []),
                                        'settings': data['configSettings'], 'warnings': data.get('runWarnings', [])})
    browser.close()
for group in ['baseline', 'edited']:
    runs = [run for run in results['runs'] if run['group'] == group]
    results[group + '_median'] = {metric: statistics.median(run[metric] for run in runs)
                                 for metric in ['score', 'lcp_ms', 'cls', 'tbt_ms']}
OUTPUT.mkdir(parents=True, exist_ok=True)
(OUTPUT / 'performance-checks.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print(json.dumps({key: value for key, value in results.items() if key.endswith('_median')}, indent=2), flush=True)
