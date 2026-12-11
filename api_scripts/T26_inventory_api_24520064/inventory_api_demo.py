#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T26 (API Cá nhân - TV3: Nguyễn Phước An - MSSV: 24520064):
Đọc hiểu & gọi API phân hệ Quản lý Kho (stock.quant & stock.picking) trên Odoo 17
sử dụng tài khoản Warehouse Management (24520064@gm.uit.edu.vn) qua XML-RPC.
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
USER = os.environ.get('ODOO_WAREHOUSE_USER', ENV.get('ODOO_WAREHOUSE_USER', '24520064@gm.uit.edu.vn'))
KEY = os.environ.get('ODOO_WAREHOUSE_KEY', ENV.get('ODOO_WAREHOUSE_KEY', ''))


def main():
    print('=== [T26 - NGUYỄN PHƯỚC AN - 24520064] INVENTORY API (stock.quant / stock.picking) ===')
    common = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common')
    uid = common.authenticate(DB, USER, KEY, {})
    assert uid, 'Xác thực Warehouse User thất bại!'
    print(f'1) Đăng nhập thành công Warehouse User: {USER} (uid={uid})')

    models = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object')

    # 2. Tra cứu tồn kho thực tế theo vị trí lưu trữ trên stock.quant
    quants = models.execute_kw(
        DB, uid, KEY, 'stock.quant', 'search_read',
        [[('location_id.complete_name', 'ilike', 'Kho Nhân xanh'), ('quantity', '>', 0)]],
        {'fields': ['product_id', 'location_id', 'quantity', 'reserved_quantity', 'available_quantity']},
    )
    print(f'2) Tồn kho tại Kho Nhân xanh ({len(quants)} mã hạt nhân xanh):')
    for q in quants:
        print(f"   - {q['product_id'][1]:30s} | OnHand={q['quantity']:7.1f} | Available={q['available_quantity']:7.1f}")

    # 3. Tìm vị trí Kho Nhân xanh, Xưởng sản xuất & Loại phiếu Điều chuyển nội bộ (Internal Transfer)
    loc_src = models.execute_kw(DB, uid, KEY, 'stock.location', 'search', [[('complete_name', 'ilike', 'Kho Nhân xanh')]], {'limit': 1})[0]
    loc_dst = models.execute_kw(DB, uid, KEY, 'stock.location', 'search', [[('complete_name', 'ilike', 'Xưởng sản xuất')]], {'limit': 1})[0]
    ptype = models.execute_kw(DB, uid, KEY, 'stock.picking.type', 'search', [[('code', '=', 'internal')]], {'limit': 1})[0]
    prod = models.execute_kw(DB, uid, KEY, 'product.product', 'search_read', [[('default_code', '=', 'NX-ROB-S18')]], {'fields': ['id', 'name', 'uom_id'], 'limit': 1})[0]

    # 4. Tạo Phiếu Điều chuyển nội bộ (stock.picking + stock.move) cấp phát 24kg Robusta từ Kho Nhân xanh -> Xưởng SX
    origin = 'API-T26-24520064-TRANSFER'
    existing = models.execute_kw(DB, uid, KEY, 'stock.picking', 'search', [[('origin', '=', origin)]])
    if existing:
        pick_id = existing[0]
        print(f'3) Đã tồn tại phiếu điều chuyển demo T26: id={pick_id}')
    else:
        pick_id = models.execute_kw(DB, uid, KEY, 'stock.picking', 'create', [{
            'picking_type_id': ptype,
            'location_id': loc_src,
            'location_dest_id': loc_dst,
            'origin': origin,
            'move_ids': [(0, 0, {
                'name': f"Cấp phát {prod['name']} cho xưởng rang",
                'product_id': prod['id'],
                'product_uom_qty': 24.0,
                'product_uom': prod['uom_id'][0],
                'location_id': loc_src,
                'location_dest_id': loc_dst,
            })],
        }])
        models.execute_kw(DB, uid, KEY, 'stock.picking', 'action_confirm', [[pick_id]])
        models.execute_kw(DB, uid, KEY, 'stock.picking', 'action_assign', [[pick_id]])
        print(f'3) Tạo & xác nhận (Reserve) phiếu điều chuyển nội bộ thành công: stock.picking id={pick_id}')

    # 5. Đọc đối chiếu phiếu kho
    pick = models.execute_kw(DB, uid, KEY, 'stock.picking', 'read', [[pick_id]], {'fields': ['name', 'state', 'origin', 'location_id', 'location_dest_id']})[0]
    print(f"4) Đối chiếu phiếu kho: {pick['name']} | State={pick['state']} | {pick['location_id'][1]} -> {pick['location_dest_id'][1]}")
    print('=== HOÀN TẤT T26 INVENTORY API ===')


if __name__ == '__main__':
    main()
