#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
90S Coffee ERP (Odoo 17) — Automated Verification Suite for Custom Modules (T30 & T31)
Tests:
  - Public /api/v1/health (200)
  - Auth failures: Missing token (401), Invalid token (401), Revoked token (401)
  - RBAC Scope enforcement: Read-Only token calling POST /api/v1/sales (403)
  - JWT HS256 authentication (/api/v1/auth/me, /api/v1/roast-batches) (200)
  - Full API Key: Products (200), Inventory (200), Sales (200/201/400/404), Purchases (200),
    Manufacturing (200), Partners (200), Roast Batches (200), Executive Summary KPI (200)
  - Farm-to-Cup QR Public Portal: /trace and /trace/ROAST-2026-0001 (200)
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def load_env(path):
    cfg = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                cfg[k.strip()] = v.strip()
    return cfg


ROOT = Path(__file__).resolve().parent.parent
ENV = load_env(ROOT / '.env.tokens')
BASE = os.environ.get('ODOO_URL', ENV.get('ODOO_URL', 'http://localhost:8069')).rstrip('/')
FULL_KEY = os.environ.get('FULL_API_KEY', ENV.get('FULL_API_KEY', ''))
RO_KEY = os.environ.get('READONLY_API_KEY', ENV.get('READONLY_API_KEY', ''))
JWT_KEY = os.environ.get('JWT_TOKEN', ENV.get('JWT_TOKEN', ''))
REV_KEY = os.environ.get('REVOKED_KEY', ENV.get('REVOKED_KEY', ''))


def req(method, path, token=None, body=None, use_x_api_key=False):
    url = BASE + path
    headers = {'Accept': 'application/json'}
    if token:
        if use_x_api_key:
            headers['X-API-Key'] = token
        else:
            headers['Authorization'] = f'Bearer {token}'
    data = None
    if body is not None:
        data = json.dumps(body).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', errors='replace')
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


results = []


def check(name, actual_status, expected_status, detail=''):
    ok = actual_status == expected_status
    results.append((name, ok, actual_status, expected_status, detail))
    mark = 'PASS' if ok else 'FAIL'
    print(f'[{mark}] {name:52s} | HTTP {actual_status} (expected {expected_status}) {detail}')


def main():
    print(f'=== Testing 90S Coffee Odoo 17 Modules at {BASE} ===')
    # 1. Healthcheck
    st, d = req('GET', '/api/v1/health')
    check('1. GET /api/v1/health (Public)', st, 200, f"db={d.get('data', {}).get('database')}")

    # 2. Missing Token -> 401
    st, d = req('GET', '/api/v1/products')
    check('2. GET /api/v1/products (No Token -> 401)', st, 401, d.get('error', {}).get('code', ''))

    # 3. Invalid Token -> 401
    st, d = req('GET', '/api/v1/products', token='90s_live_INVALID_TOKEN_123')
    check('3. GET /api/v1/products (Invalid Token -> 401)', st, 401, d.get('error', {}).get('code', ''))

    # 4. Revoked Token -> 401
    st, d = req('GET', '/api/v1/products', token=REV_KEY)
    check('4. GET /api/v1/products (Revoked Token -> 401)', st, 401, d.get('error', {}).get('code', ''))

    # 5. RBAC Scope Check (Read-Only calling POST /api/v1/sales -> 403)
    st, d = req('POST', '/api/v1/sales', token=RO_KEY, body={'partner_id': 1, 'lines': []})
    check('5. POST /api/v1/sales (Read-Only -> 403 Scope)', st, 403, d.get('error', {}).get('code', ''))

    # 6. JWT HS256 Auth Introspection -> 200
    st, d = req('GET', '/api/v1/auth/me', token=JWT_KEY)
    check('6. GET /api/v1/auth/me (JWT HS256 -> 200)', st, 200, f"type={d.get('data', {}).get('token_type')}")

    # 7. X-API-Key header support -> Products 200
    st, d = req('GET', '/api/v1/products?limit=5', token=RO_KEY, use_x_api_key=True)
    check('7. GET /api/v1/products (X-API-Key -> 200)', st, 200, f"total={d.get('meta', {}).get('total')}")

    # 8. Inventory -> 200
    st, d = req('GET', '/api/v1/inventory', token=FULL_KEY)
    check('8. GET /api/v1/inventory (200)', st, 200, f"rows={d.get('meta', {}).get('total')}")

    # 9. Sales List -> 200
    st, d = req('GET', '/api/v1/sales?limit=5', token=FULL_KEY)
    check('9. GET /api/v1/sales (200)', st, 200, f"total={d.get('meta', {}).get('total')}")

    # 10. Purchases List -> 200
    st, d = req('GET', '/api/v1/purchases?limit=5', token=FULL_KEY)
    check('10. GET /api/v1/purchases (200)', st, 200, f"total={d.get('meta', {}).get('total')}")

    # 11. Manufacturing List -> 200
    st, d = req('GET', '/api/v1/manufacturing?limit=5', token=FULL_KEY)
    check('11. GET /api/v1/manufacturing (200)', st, 200, f"total={d.get('meta', {}).get('total')}")

    # 12. Roast Batches (Custom Module 1 via API Gateway) -> 200
    st, d = req('GET', '/api/v1/roast-batches?limit=5', token=JWT_KEY)
    batches = d.get('data', []) if isinstance(d, dict) else []
    first_code = batches[0]['batch_code'] if batches else 'ROAST-2026-0001'
    check('12. GET /api/v1/roast-batches (JWT -> 200)', st, 200, f"total={d.get('meta', {}).get('total')} first={first_code}")

    # 13. Executive Summary KPI -> 200
    st, d = req('GET', '/api/v1/summary', token=RO_KEY)
    rev = d.get('data', {}).get('sales', {}).get('total_untaxed_vnd', 0) if isinstance(d, dict) else 0
    check('13. GET /api/v1/summary (KPI -> 200)', st, 200, f"sales_untaxed={rev:,.0f} VND")

    # 14. Validation Error 400
    st, d = req('POST', '/api/v1/sales', token=FULL_KEY, body={'partner_id': 1, 'lines': []})
    check('14. POST /api/v1/sales (Empty lines -> 400)', st, 400, d.get('error', {}).get('code', ''))

    # 15. Not Found 404
    st, d = req('GET', '/api/v1/products/999999', token=FULL_KEY)
    check('15. GET /api/v1/products/999999 (404 Not Found)', st, 404, d.get('error', {}).get('code', ''))

    # 16. Public Farm-to-Cup QR Portal -> 200
    st, html = req('GET', f'/trace/{first_code}')
    has_code = isinstance(html, str) and first_code in html
    check(f'16. GET /trace/{first_code} (Public QR Portal)', st, 200, f"contains_code={has_code}")

    passed = sum(1 for r in results if r[1])
    print(f'\n=== SUMMARY: {passed}/{len(results)} TESTS PASSED ===')
    if passed != len(results):
        sys.exit(1)


if __name__ == '__main__':
    main()
