"""Local preview of the static public routes. Does not publish or submit anything."""
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / 'vercel.json').read_text(encoding='utf-8'))
REWRITES = {item['source']: item['destination'] for item in CONFIG['rewrites']}
REDIRECTS = {item['source']: item['destination'] for item in CONFIG['redirects'] if ':' not in item['source']}


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        route = urlsplit(self.path)
        if route.path in REDIRECTS:
            self.send_response(308)
            self.send_header('Location', REDIRECTS[route.path] + ('?' + route.query if route.query else ''))
            self.end_headers()
            return
        if route.path in REWRITES:
            self.path = REWRITES[route.path]
        return super().do_GET()

    def translate_path(self, path):
        resolved = Path(super().translate_path(path)).resolve()
        if not resolved.is_relative_to(ROOT):
            return str(ROOT / 'not-found')
        return str(resolved)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    print('Preview available at http://127.0.0.1:8765', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8765), Preview).serve_forever()
