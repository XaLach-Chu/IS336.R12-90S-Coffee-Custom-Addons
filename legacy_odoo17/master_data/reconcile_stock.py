# -*- coding: utf-8 -*-
"""Reconcile internal stock quants to exact expected post-transaction balances (Report Table 3.15)."""

Quant = env['stock.quant'].sudo()
wh_stock = env['stock.location'].search([('complete_name', '=', '90S/Stock')], limit=1)
loc_nx = env['stock.location'].search([('complete_name', 'ilike', 'Kho Nhân xanh')], limit=1)
loc_bb = env['stock.location'].search([('complete_name', 'ilike', 'Kho Bao bì')], limit=1)
loc_tp = env['stock.location'].search([('complete_name', 'ilike', 'Kho Thành phẩm')], limit=1)

# Zero out any leftover quants directly at parent 90S/Stock
for q in Quant.search([('location_id', '=', wh_stock.id)]):
    if q.quantity != 0:
        q.write({'inventory_quantity': 0.0, 'inventory_quantity_set': True})
        q.with_context(inventory_name='Cân đối vị trí kho tổng 90S/Stock').action_apply_inventory()

expected_stock = [
    (loc_nx, 'NX-ROB-S18', 2248),
    (loc_nx, 'NX-ARA-S16', 628),
    (loc_nx, 'NX-CULI', 366),
    (loc_nx, 'NX-MOKA-S18', 222),
    (loc_nx, 'NX-ROB-HONEY', 456),
    (loc_bb, 'BB-TUI-250', 3000),
    (loc_bb, 'BB-TUI-1KG', 1400),
    (loc_bb, 'BB-TEM-90S', 5200),
    (loc_bb, 'BB-THUNG-12', 500),
    (loc_bb, 'QT-LY-90S', 1099),
    (loc_tp, 'CF-ROB-250', 1220),
    (loc_tp, 'CF-ROB-1K', 170),
    (loc_tp, 'CF-ARA-250', 50),
    (loc_tp, 'CF-ARA-1K', 40),
    (loc_tp, 'CF-DV-250', 137),
    (loc_tp, 'CF-DV-1K', 120),
    (loc_tp, 'CF-DM2-250', 130),
    (loc_tp, 'CF-DM2-1K', 180),
    (loc_tp, 'CF-BQ3-250', 116),
    (loc_tp, 'CF-BQ3-1K', 40),
]

for loc, code, target_qty in expected_stock:
    prod = env['product.product'].search([('default_code', '=', code)], limit=1)
    if not prod or not loc:
        continue
    q = Quant.search([('product_id', '=', prod.id), ('location_id', '=', loc.id)], limit=1)
    if not q:
        q = Quant.create({
            'product_id': prod.id,
            'location_id': loc.id,
            'inventory_quantity': float(target_qty),
            'inventory_quantity_set': True,
        })
    else:
        q.write({'inventory_quantity': float(target_qty), 'inventory_quantity_set': True})
    q.with_context(inventory_name='Áp dụng tồn kho chuẩn 90S Coffee').action_apply_inventory()

env.cr.commit()
print('=== Reconciled Internal Stock Quants ===')
for q in Quant.search([('location_id.usage', '=', 'internal'), ('quantity', '!=', 0)], order='location_id, product_id'):
    print(f'  {q.location_id.complete_name:28s} | {q.product_id.default_code:12s} | OnHand={q.quantity:8.1f}')
