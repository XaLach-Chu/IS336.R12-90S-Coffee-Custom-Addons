#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T24 (API Cá nhân - TV1: Lê Phong Nhã - MSSV: 24521222):
Đọc hiểu & gọi API phân hệ Bán hàng (sale.order & sale.order.line) trên Odoo 17
sử dụng tài khoản Sales Department (24521222@gm.uit.edu.vn) qua giao thức JSON-RPC & XML-RPC.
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
USER = os.environ.get('ODOO_SALES_USER', ENV.get('ODOO_SALES_USER', '24521222@gm.uit.edu.vn'))
KEY = os.environ.get('ODOO_SALES_KEY', ENV.get('ODOO_SALES_KEY', ''))


def jsonrpc(service, method, args):
    payload = {'jsonrpc': '2.0', 'method': 'call', 'params': {'service': service, 'method': method, 'args': args}, 'id': 24}
    req = urllib.request.Request(f'{URL}/jsonrpc', data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode('utf-8'))
        if 'error' in data:
            raise RuntimeError(data['error'])
        return data['result']


def main():
    print('=== [T24 - LÊ PHONG NHÃ - 24521222] SALES API (sale.order) ===')
    uid = jsonrpc('common', 'authenticate', [DB, USER, KEY, {}])
    assert uid, 'Xác thực Sales User thất bại!'
    print(f'1) Đăng nhập thành công Sales User: {USER} (uid={uid})')

    # 2. Tra cứu khách hàng VIP và sản phẩm bán chạy
    partners = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'res.partner', 'search_read', [[('name', 'ilike', 'Góc Phố')]], {'fields': ['id', 'name'], 'limit': 1}])
    products = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'product.product', 'search_read', [[('default_code', 'in', ['CF-ARA-250', 'CF-DV-1K'])]], {'fields': ['id', 'name', 'default_code', 'list_price']}])
    partner = partners[0]
    p1, p2 = products[0], products[-1]
    print(f"2) Chọn khách hàng: {partner['name']} (id={partner['id']}) | SP: {p1['default_code']}, {p2['default_code']}")

    # 3. Tạo Báo giá (Quotation) trên sale.order kèm sale.order.line
    ref = 'API-T24-24521222-DEMO'
    existing = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'sale.order', 'search', [[('client_order_ref', '=', ref)]]])
    if existing:
        so_id = existing[0]
        print(f'3) Đã tồn tại đơn demo T24: id={so_id}')
    else:
        so_id = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'sale.order', 'create', [{
            'partner_id': partner['id'],
            'client_order_ref': ref,
            'note': 'Báo giá tạo tự động bởi Sales API T24 (Lê Phong Nhã - 24521222).',
            'order_line': [
                (0, 0, {'product_id': p1['id'], 'product_uom_qty': 10, 'price_unit': p1['list_price']}),
                (0, 0, {'product_id': p2['id'], 'product_uom_qty': 5, 'price_unit': p2['list_price'], 'discount': 5.0}),
            ],
        }]])
        print(f'3) Tạo mới Báo giá (Quotation) thành công: sale.order id={so_id}')

        # 4. Cập nhật ghi chú qua XML-RPC & xác nhận đơn (action_confirm)
        models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')
        models.execute_kw(DB, uid, KEY, 'sale.order', 'write', [[so_id], {'note': 'Đã cập nhật qua XML-RPC & xác nhận thành Sales Order (T24).'}])
        models.execute_kw(DB, uid, KEY, 'sale.order', 'action_confirm', [[so_id]])
        print(f'4) Đã gọi action_confirm() xác nhận Báo giá -> Đơn bán hàng (SO)')

    # 5. Đối chiếu đọc lại chi tiết đơn hàng + các dòng order_line
    so = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'sale.order', 'read', [[so_id]], {'fields': ['name', 'state', 'partner_id', 'amount_untaxed', 'amount_tax', 'amount_total', 'order_line']}])[0]
    lines = jsonrpc('object', 'execute_kw', [DB, uid, KEY, 'sale.order.line', 'read', [so['order_line']], {'fields': ['name', 'product_uom_qty', 'price_unit', 'discount', 'price_subtotal']}])
    print(f"5) Đối chiếu trên Odoo: {so['name']} | State={so['state']} | Tổng tiền={so['amount_total']:,.0f} VNĐ")
    for ln in lines:
        print(f"   - {ln['name']} | SL={ln['product_uom_qty']} | Đơn giá={ln['price_unit']:,.0f} | CK={ln['discount']}% | Thành tiền={ln['price_subtotal']:,.0f}")
    print('=== HOÀN TẤT T24 SALES API ===')


if __name__ == '__main__':
    main()
