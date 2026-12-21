import unittest
from datetime import date
from app import compare, calculate, anniversary, fraction, Handler, ThreadingHTTPServer
import threading
import json
from urllib.request import urlopen
from urllib.error import HTTPError


def sample(**params):
    return compare({'start':'2026-12-31','amount':'500000','term':'12',**params})


class Checks(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(sample(sort='rate')[0]['income'], '75000.00')

    def test_monthly(self):
        result = sample()[0]
        self.assertEqual(result['income'], '77517.27')
        self.assertEqual(len(result['rows']), 12)
        self.assertEqual(result['rows'][1][-1], '511787.67')

    def test_february(self):
        self.assertEqual(anniversary(date(2028,1,31),1), date(2028,2,29))
        self.assertEqual(anniversary(date(2028,1,31),2), date(2028,3,31))

    def test_year(self):
        self.assertEqual(fraction(date(2027,12,31),date(2028,12,31)),1)
        self.assertEqual(calculate(10000,date(2026,12,31),24,10,False)['income'],'2000.00')

    def test_minimum(self):
        self.assertEqual(len(sample(amount='999999')),5)
        self.assertEqual(len(sample(amount='1000000')),6)
        self.assertEqual(sample(amount='999'),[])

    def test_filters(self):
        self.assertEqual(len(sample(add='on',take='on')),1)
        self.assertEqual(len(sample(cap='on')),3)

    def test_custom(self):
        self.assertEqual(sample(own='18')[0]['income'],'90000.00')
        self.assertEqual(len(sample()),5)

    def test_invalid(self):
        for bad in [dict(amount='0'),dict(term='7'),dict(start='2027-02-29'),dict(own='-2')]:
            with self.assertRaises(ValueError):
                sample(**bad)

    def test_http(self):
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            base = 'http://127.0.0.1:%s' % server.server_port
            try:
                for path in ['/','/main.js','/style.css']:
                    with urlopen(base+path) as response:
                        self.assertTrue(response.read())
                with urlopen(base+'/api/compare?amount=500000&term=6&start=2026-12-31') as response:
                    self.assertEqual(json.load(response)[0]['income'],'37687.67')
                with self.assertRaises(HTTPError) as err:
                    urlopen(base+'/api/compare')
                self.assertEqual(err.exception.code,400)
            finally:
                server.shutdown()
