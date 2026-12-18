import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from service import create_server


class ServiceTests(unittest.TestCase):
    def start(self, role, **kwargs):
        server = create_server(role, **kwargs)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_port}'

    def test_gateway_and_trace(self):
        catalog = self.start('catalog')
        gateway = self.start('gateway', upstream=catalog)
        request = Request(gateway + '/items', headers={'X-Request-ID': 'demo-123'})
        with urlopen(request) as response:
            self.assertEqual(response.headers['X-Request-ID'], 'demo-123')
            self.assertEqual(len(json.load(response)['items']), 2)

    def test_health_and_metrics(self):
        catalog = self.start('catalog')
        with urlopen(catalog + '/healthz') as response:
            self.assertEqual(json.load(response)['status'], 'ok')
        with urlopen(catalog + '/metrics') as response:
            self.assertEqual(json.load(response)['requests'], 2)

    def test_failure_returns_503_and_counts_retries(self):
        unavailable = self.start('catalog')
        # Endpoint inexistente gera falha previsível sem depender de serviços externos.
        gateway = self.start('gateway', upstream=unavailable + '/invalid', attempts=2)
        with self.assertRaises(HTTPError) as ctx:
            urlopen(gateway + '/items')
        self.assertEqual(ctx.exception.code, 503)
        ctx.exception.close()
        with urlopen(gateway + '/metrics') as response:
            self.assertEqual(json.load(response)['upstream_failures'], 2)

    def test_not_found(self):
        catalog = self.start('catalog')
        with self.assertRaises(HTTPError) as ctx:
            urlopen(catalog + '/unknown')
        self.assertEqual(ctx.exception.code, 404)
        ctx.exception.close()


if __name__ == '__main__':
    unittest.main()
