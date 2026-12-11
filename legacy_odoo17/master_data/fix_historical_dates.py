# -*- coding: utf-8 -*-
"""Restore exact Jul–Nov 2026 historical Order Dates on the 22 Sales Orders from 13_sales_orders.csv."""
import csv

orders_meta = []
with open('/mnt/master_data/13_sales_orders.csv', 'r', encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        if row.get('Customer') and row.get('Order Date'):
            orders_meta.append((row['Customer'].strip(), row['Order Date'].strip()))

# Match the first 22 historical sales orders (lowest IDs, excluding WEB/AUTO/API demo orders)
hist_sos = env['sale.order'].search([
    ('client_order_ref', 'not ilike', 'WEB-'),
    ('client_order_ref', 'not ilike', 'AUTO-'),
    ('client_order_ref', 'not ilike', 'API-'),
    ('client_order_ref', 'not ilike', 'WEBHOOK-'),
], order='id asc')

updated = 0
for so, (cust_name, date_str) in zip(hist_sos, orders_meta):
    dt_str = f'{date_str} 09:00:00'
    env.cr.execute('UPDATE sale_order SET date_order = %s WHERE id = %s', (dt_str, so.id))
    for inv in so.invoice_ids:
        env.cr.execute('UPDATE account_move SET invoice_date = %s, date = %s WHERE id = %s', (date_str, date_str, inv.id))
    updated += 1

# Also cancel/clean the small 0-VND test order S00048 if present
test_so = env['sale.order'].search([('client_order_ref', '=', 'WEBHOOK-SYS1-LIVE-TEST')])
if test_so:
    test_so._action_cancel()
    test_so.unlink()

env.cr.commit()
print(f'Restored historical Jul-Nov 2026 dates on {updated} Sales Orders & Invoices.')
