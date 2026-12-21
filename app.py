"""Локальный сервис сравнения срочных вкладов."""
import calendar
import json
import re
import sys
import webbrowser
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
OFFERS = json.loads((ROOT / 'offers.json').read_text(encoding='utf8'))
TERMS = ['3', '6', '12', '24']


def anniversary(start, offset):
    year, m = divmod(start.month - 1 + offset, 12)
    year += start.year
    return date(year, m + 1, min(start.day, calendar.monthrange(year, m + 1)[1]))


def fraction(left, right):
    """Доля года на интервале (left, right], отдельно для каждого года."""
    result = D(0)
    while left < right:
        year = left.year + int((left.month, left.day) == (12, 31))
        end = min(right, date(year, 12, 31))
        result += D((end - left).days) / (365 + calendar.isleap(year))
        left = end
    return result


def calculate(amount, start, months, rate, cap):
    balance = D(amount)
    rows = []
    left = start
    for i in range(1, months + 1) if cap else [months]:
        right = anniversary(start, i)
        interest = (balance * D(str(rate)) / 100 * fraction(left, right)).quantize(
            D('0.01'), rounding=ROUND_HALF_UP)
        balance += interest
        rows.append([right.isoformat(), (right-left).days, str(interest), str(balance)])
        left = right
    return dict(income=str(balance-amount), total=str(balance), rows=rows)


def compare(q):
    if not re.fullmatch('[0-9]{1,9}', q.get('amount', '')) or int(q['amount']) < 1:
        raise ValueError('Укажите от 1 до 999 999 999 целых рублей.')
    amount = int(q['amount'])
    if q.get('term') not in TERMS or q.get('sort','income') not in ('income','rate'):
        raise ValueError('Проверьте срок и сортировку.')
    try:
        start = date.fromisoformat(q.get('start',''))
        if not 2000 <= start.year <= 2099:
            raise ValueError
    except ValueError:
        raise ValueError('Выберите дату в пределах 2000–2099 гг.') from None
    idx = TERMS.index(q['term'])
    offers = OFFERS.copy()
    if q.get('own'):
        if not re.fullmatch(r'[0-9]{1,2}(?:[.][0-9]{1,2})?', q['own']):
            raise ValueError('Ставка от 0 до 99,99 %, до двух знаков после запятой.')
        offers.append(dict(name='Мой вклад', min=1, rates=[float(q['own'])]*4,
                           cap='monthly' in q, add='ownadd' in q, take='owntake' in q))
    results = []
    for offer in offers:
        if amount < offer['min'] or any(k in q and not offer[k] for k in ('cap','add','take')):
            continue
        rate = offer['rates'][idx]
        data = calculate(amount, start, int(q['term']), rate, offer['cap'])
        results.append(dict(**offer, rate=rate, **data))
    results.sort(key=lambda x: D(str(x[q.get('sort','income')])), reverse=True)
    return results


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == '/api/compare':
            try:
                params = parse_qs(url.query, max_num_fields=20)
                result = compare({k:v[0] for k,v in params.items()})
                status = 200
            except ValueError as err:
                result, status = {'error':str(err)}, 400
            body = json.dumps(result, ensure_ascii=False).encode()
            mime = 'application/json'
        elif url.path in ('/', '/style.css', '/main.js'):
            body = (ROOT / (url.path[1:] or 'index.html')).read_bytes()
            mime = {'/':'text/html','/style.css':'text/css','/main.js':'text/javascript'}[url.path]
            status = 200
        else:
            return self.send_error(404)
        self.send_response(status)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 8765), Handler) as server:
        url = 'http://127.0.0.1:8765/'
        print(url, '— для остановки нажмите Ctrl+C', flush=True)
        if '--no-browser' not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
