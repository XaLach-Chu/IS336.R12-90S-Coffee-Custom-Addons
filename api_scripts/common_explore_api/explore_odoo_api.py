#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T23 (Nhóm 01 - Lê Phong Nhã điều phối):
Khám phá API & Webhook của Odoo 17 ERP (XML-RPC, JSON-RPC, Metadata ir.model/ir.model.fields)
và gọi thành công 01 API mẫu chung của nhóm (tra cứu danh mục sản phẩm 90S Coffee).
"""
import json
import os
import urllib.request
import xmlrpc.client
from pathlib import Path


def load_env():
    p = Path(__file__).resolve().parents[2] / '.env.tokens'
    cfg = {}
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            if line.strip() and not line.strip().startswith('#') and '=' in line:
                k, v = line.strip().split('=', 1)
                cfg[k.strip()] = v.strip()
    return cfg


ENV = load_env()
URL = os.environ.get('ODOO_URL', ENV.get('ODOO_URL', 'http://localhost:8069')).rstrip('/')
DB = os.environ.get('ODOO_DB', ENV.get('ODOO_DB', '90s_coffee'))
USER = os.environ.get('ODOO_ADMIN_USER', ENV.get('ODOO_ADMIN_USER', 'lephongnha269@gmail.com'))
KEY = os.environ.get('ODOO_ADMIN_KEY', ENV.get('ODOO_ADMIN_KEY', ''))


def jsonrpc_call(service, method, args):
    payload = {
        'jsonrpc': '2.0',
        'method': 'call',
        'params': {'service': service, 'method': method, 'args': args},
        'id': 1,
    }
    req = urllib.request.Request(
        f'{URL}/jsonrpc',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        if 'error' in res:
            raise RuntimeError(res['error'])
        return res['result']


def main():
    print('=== [T23 - NHÓM 01] KHÁM PHÁ API & WEBHOOK ODOO 17 ===')
    # 1. XML-RPC Common Endpoint: Version & Authentication
    common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common')
    version_info = common.version()
    print('1) Odoo Server Version (XML-RPC /xmlrpc/2/common):', version_info.get('server_version'))

    uid = common.authenticate(DB, USER, KEY, {})
    assert uid, 'Xác thực XML-RPC thất bại!'
    print(f'2) Authenticate thành công: uid={uid} ({USER})')

    models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')

    # 2. Khám phá danh sách Model lõi (ir.model)
    core_models = models.execute_kw(
        DB, uid, KEY, 'ir.model', 'search_read',
        [[('model', 'in', ['sale.order', 'purchase.order', 'stock.quant', 'mrp.production', 'coffee90s.roast.batch'])]],
        {'fields': ['model', 'name', 'transient']},
    )
    print('3) Khám phá 5 Model nghiệp vụ chính (ir.model):')
    for m in core_models:
        print(f"   - {m['model']:24s} : {m['name']}")

    # 3. Khám phá cấu trúc trường (fields_get) của model product.product
    fields_meta = models.execute_kw(
        DB, uid, KEY, 'product.product', 'fields_get',
        [['name', 'default_code', 'list_price', 'standard_price', 'qty_available']],
        {'attributes': ['string', 'type', 'required']},
    )
    print('4) Khám phá metadata fields_get(product.product):')
    for fname, meta in fields_meta.items():
        print(f"   - {fname:16s} ({meta['type']:8s}): {meta['string']}")

    # 4. Khám phá cấu hình Outgoing Webhook hiện có trên Odoo (base.automation / ir.actions.server)
    webhooks = models.execute_kw(
        DB, uid, KEY, 'ir.actions.server', 'search_read',
        [[('state', '=', 'webhook')]],
        {'fields': ['name', 'model_name', 'webhook_url']},
    )
    print(f'5) Khám phá Outgoing Webhooks đã cấu hình ({len(webhooks)} rule):')
    for wh in webhooks:
        print(f"   - {wh['name']} -> {wh['webhook_url']} (model={wh['model_name']})")

    # 5. Ví dụ gọi 1 API mẫu chung của nhóm qua JSON-RPC (/jsonrpc): Đọc sản phẩm 90S Coffee
    sample_products = jsonrpc_call(
        'object', 'execute_kw',
        [DB, uid, KEY, 'product.product', 'search_read',
         [[('default_code', 'ilike', 'CF-')]],
         {'fields': ['default_code', 'name', 'list_price', 'qty_available'], 'limit': 5}],
    )
    print('6) Ví dụ gọi JSON-RPC API mẫu (/jsonrpc -> product.product):')
    for p in sample_products:
        print(f"   - [{p['default_code']}] {p['name']:28s} | Giá: {p['list_price']:>9,.0f} VNĐ | Tồn: {p['qty_available']}")
    print('=== HOÀN TẤT T23 ===')


if __name__ == '__main__':
    main()
