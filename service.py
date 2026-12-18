"""Dois microsserviços HTTP: catálogo e gateway resiliente."""
import argparse
import json
import logging
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ITEMS = [{'id': 1, 'name': 'Sensor demonstrativo'}, {'id': 2, 'name': 'Estação fictícia'}]


def build_handler(role, upstream='', timeout=0.5, attempts=2):
    counts = {'requests': 0, 'upstream_failures': 0}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, payload, trace):
            raw = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('X-Request-ID', trace)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            incoming = self.headers.get('X-Request-ID', '')
            trace = incoming if re.fullmatch(r'[A-Za-z0-9._-]{1,64}', incoming) else str(uuid4())
            with lock:
                counts['requests'] += 1
            if self.path in ('/healthz', '/readyz'):
                return self.reply(200, {'status': 'ok', 'service': role}, trace)
            if self.path == '/metrics':
                with lock:
                    data = dict(counts)
                return self.reply(200, data, trace)
            if self.path != '/items':
                return self.reply(404, {'error': 'not_found'}, trace)
            if role == 'catalog':
                return self.reply(200, {'items': ITEMS}, trace)
            # GET é idempotente; retentativas são limitadas e não propagam detalhes internos.
            for attempt in range(attempts):
                try:
                    request = Request(upstream.rstrip('/') + '/items',
                                      headers={'X-Request-ID': trace})
                    with urlopen(request, timeout=timeout) as response:
                        data = json.load(response)
                    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
                        raise ValueError('Resposta inválida do catálogo')
                    return self.reply(200, data, trace)
                except (URLError, HTTPError, TimeoutError, OSError, ValueError):
                    with lock:
                        counts['upstream_failures'] += 1
                    logging.warning('trace=%s upstream_failure attempt=%s', trace, attempt + 1)
                    if attempt + 1 < attempts:
                        time.sleep(0.05 * (2 ** attempt))
            return self.reply(503, {'error': 'catalog_unavailable'}, trace)

    return Handler


def create_server(role, host='127.0.0.1', port=0, upstream='', timeout=0.5, attempts=2):
    return ThreadingHTTPServer((host, port), build_handler(role, upstream, timeout, attempts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['catalog', 'gateway'])
    p.add_argument('--port', type=int, default=8080)
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO)
    with create_server(args.role, '0.0.0.0', args.port,
                       os.environ.get('CATALOG_URL', 'http://catalog:8080')) as server:
        server.serve_forever()


if __name__ == '__main__':
    main()
