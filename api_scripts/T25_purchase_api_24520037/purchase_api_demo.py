#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T25 (API Cá nhân - TV2: Châu Gia An - MSSV: 24520037):
Đọc hiểu & gọi API phân hệ Mua hàng (purchase.order & purchase.order.line) trên Odoo 17
sử dụng tài khoản Purchase Management (24520037@gm.uit.edu.vn) qua XML-RPC & JSON-RPC.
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
USER = os.environ.get('ODOO_PURCHASE_USER', ENV.get('ODOO_PURCHASE_USER', '24520037@gm.uit.edu.vn'))
KEY = os.environ.get('ODOO_PURCHASE_KEY', ENV.get('ODOO_PURCHASE_KEY', ''))


def main():
    print('=== [T25 - CHÂU GIA AN - 24520037] PURCHASE API (purchase.order) ===')
    common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common')
    uid = common.authenticate(DB, USER, KEY, {})
    assert uid, 'Xác thực Purchase User thất bại!'
    print(f'1) Đăng nhập thành công Purchase User: {USER} (uid={uid})')

    models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')

    # 2. Truy vấn Nhà cung cấp nhân xanh & Nguyên vật liệu
    vendors = models.execute_kw(DB, uid, KEY, 'res.partner', 'search_read', [[('name', 'ilike', 'Cầu Đất Xanh')]], {'fields': ['id', 'name', 'email'], 'limit': 1})
    prods = models.execute_kw(DB, uid, KEY, 'product.product', 'search_read', [[('default_code', 'in', ['NX-ARA-S16', 'NX-MOKA-S18'])]], {'fields': ['id', 'name', 'default_code', 'standard_price', 'uom_po_id']})
    vendor = vendors[0]
    print(f"2) Nhà cung cấp: {vendor['name']} (id={vendor['id']}) | {len(prods)} mã hạt nhân xanh")

    # 3. Tạo Yêu cầu Báo giá (RFQ) -> Cập nhật -> Xác nhận PO (button_confirm)
    ref = 'API-T25-24520037-RFQ'
    existing = models.execute_kw(DB, uid, KEY, 'purchase.order', 'search', [[('partner_ref', '=', ref)]])
    if existing:
        po_id = existing[0]
        print(f'3) Đã tồn tại PO demo T25: id={po_id}')
    else:
        po_lines = [
            (0, 0, {
                'product_id': p['id'],
                'name': p['name'],
                'product_qty': 50.0,
                'product_uom': p['uom_po_id'][0],
                'price_unit': p['standard_price'],
            })
            for p in prods
        ]
        po_id = models.execute_kw(DB, uid, KEY, 'purchase.order', 'create', [{
            'partner_id': vendor['id'],
            'partner_ref': ref,
            'notes': 'Đơn mua bổ sung hạt nhân xanh tạo bởi Purchase API T25 (Châu Gia An - 24520037).',
            'order_line': po_lines,
        }])
        print(f'3) Tạo mới RFQ thành công: purchase.order id={po_id}')

        # Cập nhật ghi chú & Xác nhận thành Purchase Order chính thức
        models.execute_kw(DB, uid, KEY, 'purchase.order', 'button_confirm', [[po_id]])
        print('4) Gọi button_confirm() chuyển RFQ -> Purchase Order (state=purchase)')

    # 5. Đọc đối chiếu qua JSON-RPC
    payload = {
        'jsonrpc': '2.0', 'method': 'call', 'id': 25,
        'params': {'service': 'object', 'method': 'execute_kw', 'args': [
            DB, uid, KEY, 'purchase.order', 'read', [[po_id]],
            {'fields': ['name', 'state', 'partner_id', 'amount_untaxed', 'amount_total', 'order_line']},
        ]},
    }
    req = urllib.request.Request(f'{URL}/jsonrpc', data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=15) as r:
        po = json.loads(r.read().decode('utf-8'))['result'][0]
    lines = models.execute_kw(DB, uid, KEY, 'purchase.order.line', 'read', [po['order_line']], {'fields': ['name', 'product_qty', 'price_unit', 'price_subtotal']})
    print(f"5) Đối chiếu trên Odoo: {po['name']} | State={po['state']} | Tổng tiền={po['amount_total']:,.0f} VNĐ")
    for ln in lines:
        print(f"   - {ln['name']} | SL={ln['product_qty']} kg | Đơn giá={ln['price_unit']:,.0f} | Thành tiền={ln['price_subtotal']:,.0f}")
    print('=== HOÀN TẤT T25 PURCHASE API ===')


if __name__ == '__main__':
    main()
