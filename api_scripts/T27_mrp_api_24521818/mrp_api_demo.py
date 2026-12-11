#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T27 (API Cá nhân - TV4: Nguyễn Thụy Vân Trang - MSSV: 24521818):
Đọc hiểu & gọi API phân hệ Sản xuất (mrp.bom & mrp.production) trên Odoo 17
sử dụng tài khoản Manufacturing Management (24521818@gm.uit.edu.vn) qua XML-RPC.
"""
import os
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
USER = os.environ.get('ODOO_MRP_USER', ENV.get('ODOO_MRP_USER', '24521818@gm.uit.edu.vn'))
KEY = os.environ.get('ODOO_MRP_KEY', ENV.get('ODOO_MRP_KEY', ''))


def main():
    print('=== [T27 - NGUYỄN THỤY VÂN TRANG - 24521818] MRP API (mrp.bom / mrp.production) ===')
    common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common')
    uid = common.authenticate(DB, USER, KEY, {})
    assert uid, 'Xác thực MRP User thất bại!'
    print(f'1) Đăng nhập thành công MRP User: {USER} (uid={uid})')

    models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')

    # 2. Đọc định mức nguyên vật liệu (mrp.bom & mrp.bom.line) của Cà phê Đỉnh Vị 250g
    boms = models.execute_kw(
        DB, uid, KEY, 'mrp.bom', 'search_read',
        [[('code', '=', 'BOM-CF-DV-250')]],
        {'fields': ['id', 'code', 'product_tmpl_id', 'product_qty', 'bom_line_ids', 'operation_ids'], 'limit': 1},
    )
    bom = boms[0]
    bom_lines = models.execute_kw(DB, uid, KEY, 'mrp.bom.line', 'read', [bom['bom_line_ids']], {'fields': ['product_id', 'product_qty', 'product_uom_id']})
    print(f"2) Đọc BoM [{bom['code']}] — {bom['product_tmpl_id'][1]} (Mẻ chuẩn = {bom['product_qty']} gói):")
    for bl in bom_lines:
        print(f"   - Thành phần: {bl['product_id'][1]:28s} | Định mức: {bl['product_qty']} {bl['product_uom_id'][1]}")

    # 3. Tạo & Xác nhận Lệnh sản xuất (mrp.production) cho 80 gói (2 mẻ chuẩn)
    prod = models.execute_kw(DB, uid, KEY, 'product.product', 'search_read', [[('default_code', '=', 'CF-DV-250')]], {'fields': ['id', 'name', 'uom_id'], 'limit': 1})[0]
    origin = 'API-T27-24521818-MO'
    existing = models.execute_kw(DB, uid, KEY, 'mrp.production', 'search', [[('origin', '=', origin)]])
    if existing:
        mo_id = existing[0]
        print(f'3) Đã tồn tại Lệnh SX demo T27: id={mo_id}')
    else:
        mo_id = models.execute_kw(DB, uid, KEY, 'mrp.production', 'create', [{
            'product_id': prod['id'],
            'product_qty': 80.0,
            'product_uom_id': prod['uom_id'][0],
            'bom_id': bom['id'],
            'origin': origin,
        }])
        models.execute_kw(DB, uid, KEY, 'mrp.production', 'action_confirm', [[mo_id]])
        models.execute_kw(DB, uid, KEY, 'mrp.production', 'action_assign', [[mo_id]])
        print(f'3) Tạo & xác nhận Lệnh sản xuất thành công: mrp.production id={mo_id}')

    # 4. Đọc đối chiếu Lệnh SX & các Công đoạn Work Orders (mrp.workorder)
    mo = models.execute_kw(DB, uid, KEY, 'mrp.production', 'read', [[mo_id]], {'fields': ['name', 'state', 'product_id', 'product_qty', 'components_availability_state', 'workorder_ids']})[0]
    wos = models.execute_kw(DB, uid, KEY, 'mrp.workorder', 'read', [mo['workorder_ids']], {'fields': ['name', 'workcenter_id', 'duration_expected', 'state']})
    print(f"4) Đối chiếu MO: {mo['name']} | State={mo['state']} | SL={mo['product_qty']} | NVL={mo['components_availability_state']}")
    for wo in wos:
        print(f"   - Công đoạn: {wo['name']:22s} | Trạm: {wo['workcenter_id'][1]:28s} | Dự kiến: {wo['duration_expected']} phút | {wo['state']}")
    print('=== HOÀN TẤT T27 MRP API ===')


if __name__ == '__main__':
    main()
