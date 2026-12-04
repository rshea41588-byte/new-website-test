"""Local preview of the static public routes. Does not publish or submit anything."""
import json
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / 'vercel.json').read_text(encoding='utf-8'))
REWRITES = {item['source']: item['destination'] for item in CONFIG['rewrites']}
REDIRECTS = {item['source']: item['destination'] for item in CONFIG['redirects'] if ':' not in item['source']}
EXCLUDED = [line.strip() for line in (ROOT / '.vercelignore').read_text().splitlines()
            if line.strip() and not line.startswith('#')]


def redirect_for(path):
    for rule in CONFIG['redirects']:
        names = re.findall(r':([a-zA-Z_][a-zA-Z_0-9]*)', rule['source'])
        pattern = re.escape(rule['source'])
        for name in names:
            pattern = pattern.replace(':' + name, '(?P<' + name + '>[^/]+)')
        match = re.fullmatch(pattern, path)
        if match:
            destination = rule['destination']
            for name in names:
                destination = destination.replace(':' + name, match.group(name))
            return destination
    return None


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        self.serve_route(False)

    def do_HEAD(self):
        self.serve_route(True)

    def serve_route(self, head):
        route = urlsplit(self.path)
        destination = redirect_for(route.path)
        if destination is not None:
            target = urlsplit(destination)
            query = '&'.join(part for part in [target.query, route.query] if part)
            self.send_response(308)
            self.send_header('Location', urlunsplit((target.scheme, target.netloc, target.path, query, target.fragment)))
            self.end_headers()
            return
        if route.path in REWRITES:
            self.path = REWRITES[route.path]
        relative = Path(self.translate_path(self.path)).relative_to(ROOT).as_posix()
        if any(relative == item.rstrip('/') or (item.endswith('/') and relative.startswith(item)) for item in EXCLUDED):
            self.send_error(404)
            return
        return super().do_HEAD() if head else super().do_GET()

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
