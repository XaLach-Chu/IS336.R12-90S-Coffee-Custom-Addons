#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T19 (Export Verification) & T21 (Pivot/Graph Analytics Extraction)
Pulls live records from Odoo 17 REST API Gateway & writes verified CSV (UTF-8-BOM) + Excel (.xlsx)
exports for Customers, Products, Inventory, Sales, Purchases, Manufacturing, and Roast Batches.
"""
import csv
import json
import os
import urllib.request
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parent.parent
EXPORTS_DIR = ROOT / 'exports'
EXPORTS_DIR.mkdir(exist_ok=True)


def load_env(path):
    cfg = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip() and not line.strip().startswith('#') and '=' in line:
                k, v = line.strip().split('=', 1)
                cfg[k.strip()] = v.strip()
    return cfg


ENV = load_env(ROOT / '.env.tokens')
BASE = os.environ.get('ODOO_URL', ENV.get('ODOO_URL', 'http://localhost:8069')).rstrip('/')
KEY = os.environ.get('FULL_API_KEY', ENV.get('FULL_API_KEY', ''))


def api_get(path):
    req = urllib.request.Request(BASE + path, headers={'Authorization': f'Bearer {KEY}'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode('utf-8'))


def save_csv(filepath, fieldnames, rows):
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fieldnames})


def save_xlsx(filepath, sheets):
    wb = openpyxl.Workbook()
    first = True
    header_fill = PatternFill('solid', fgColor='4E342E')
    header_font = Font(color='FFFFFF', bold=True)
    for title, headers, rows in sheets:
        ws = wb.active if first else wb.create_sheet(title=title)
        ws.title = title
        first = False
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=1, column=col_idx)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal='center')
        for r in rows:
            ws.append([r.get(h, '') for h in headers])
        for col in ws.columns:
            max_len = max((len(str(cell.value or '')) for cell in col), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)
    wb.save(filepath)


def main():
    products = api_get('/api/v1/products?limit=100')['data']
    partners = api_get('/api/v1/partners?limit=100')['data']
    inventory = api_get('/api/v1/inventory?limit=100')['data']
    sales = api_get('/api/v1/sales?limit=100')['data']
    purchases = api_get('/api/v1/purchases?limit=100')['data']
    mrps = api_get('/api/v1/manufacturing?limit=100')['data']
    roasts = api_get('/api/v1/roast-batches?limit=100')['data']
    summary = api_get('/api/v1/summary')['data']

    # 1. Export CSVs (T19 round-trip verification)
    save_csv(
        EXPORTS_DIR / 'export_products_odoo17.csv',
        ['id', 'default_code', 'name', 'category', 'uom', 'list_price', 'standard_price', 'qty_available', 'sale_ok', 'purchase_ok'],
        products,
    )
    save_csv(
        EXPORTS_DIR / 'export_customers_vendors_odoo17.csv',
        ['id', 'name', 'is_company', 'email', 'phone', 'street', 'city', 'vat'],
        partners,
    )
    save_csv(
        EXPORTS_DIR / 'export_inventory_by_location_odoo17.csv',
        ['product_id', 'default_code', 'product_name', 'location_name', 'uom', 'quantity', 'available_quantity'],
        inventory,
    )

    # Flatten sales & purchases for Excel workbook
    sales_rows = [
        {
            'name': s['name'],
            'date_order': (s['date_order'] or '')[:10],
            'customer': (s['partner'] or {}).get('name', ''),
            'salesperson': s.get('salesperson', ''),
            'state': s['state'],
            'amount_untaxed': s['amount_untaxed'],
            'amount_total': s['amount_total'],
            'invoice_status': s['invoice_status'],
        }
        for s in sales
    ]
    po_rows = [
        {
            'name': p['name'],
            'date_order': (p['date_order'] or '')[:10],
            'vendor': (p['vendor'] or {}).get('name', ''),
            'state': p['state'],
            'amount_untaxed': p['amount_untaxed'],
            'amount_total': p['amount_total'],
        }
        for p in purchases
    ]
    mrp_rows = [
        {
            'name': m['name'],
            'origin': m['origin'],
            'product': (m['product'] or {}).get('name', ''),
            'product_qty': m['product_qty'],
            'progress_percent': m['progress_percent'],
            'state': m['state'],
            'date_start': (m['date_start'] or '')[:10],
        }
        for m in mrps
    ]

    # 2. Combined Verified Excel Workbook
    save_xlsx(
        EXPORTS_DIR / '90S_Coffee_Export_Verification_T19_T21.xlsx',
        [
            ('Products', ['id', 'default_code', 'name', 'category', 'uom', 'list_price', 'standard_price', 'qty_available'], products),
            ('Customers_Vendors', ['id', 'name', 'email', 'phone', 'street', 'city', 'vat'], partners),
            ('Inventory_Stock', ['default_code', 'product_name', 'location_name', 'uom', 'quantity', 'available_quantity'], inventory),
            ('Sales_Orders', ['name', 'date_order', 'customer', 'salesperson', 'state', 'amount_untaxed', 'amount_total', 'invoice_status'], sales_rows),
            ('Purchase_Orders', ['name', 'date_order', 'vendor', 'state', 'amount_untaxed', 'amount_total'], po_rows),
            ('Manufacturing_MO', ['name', 'origin', 'product', 'product_qty', 'progress_percent', 'state', 'date_start'], mrp_rows),
            ('Roast_Batches_QC', ['batch_code', 'product_name', 'origin_region', 'green_weight_kg', 'roasted_weight_kg', 'loss_rate_pct', 'latest_cupping_score', 'quality_grade', 'state'], roasts),
        ],
    )

    # 3. Save live analytics JSON snapshot for Report & Charts
    (EXPORTS_DIR / 'live_analytics_snapshot.json').write_text(
        json.dumps({'summary': summary, 'inventory': inventory, 'roasts': roasts, 'sales_count': len(sales), 'po_count': len(purchases)}, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    print(f'Exported CSVs & XLSX to {EXPORTS_DIR}')
    print('Summary Sales untaxed VND:', f"{summary['sales']['total_untaxed_vnd']:,.0f}")
    print('Summary Purchase untaxed VND:', f"{summary['purchase']['total_untaxed_vnd']:,.0f}")
    print('Summary Roast avg loss %:', summary['roast_qc']['avg_loss_pct'], '| avg SCA:', summary['roast_qc']['avg_sca_score'])


if __name__ == '__main__':
    main()
