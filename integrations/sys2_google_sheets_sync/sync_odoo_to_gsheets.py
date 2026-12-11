#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T29 — Hệ thống ngoài #2: Đồng bộ Báo cáo Quản trị Odoo 17 -> Google Sheets (API Sync)
- Gọi live REST API của Custom Module coffee90s_api_gateway (/api/v1/summary, /api/v1/inventory, /api/v1/roast-batches)
- Chuẩn bị dữ liệu 4 bảng (KPI Tổng quan, Doanh thu theo tháng, Tồn kho theo vị trí, Chất lượng Mẻ Rang QC)
- Đẩy trực tiếp lên Google Sheets qua Apps Script Webhook (GSHEET_WEBHOOK_URL) hoặc xuất CSV/JSON đồng bộ.
"""
import csv
import json
import os
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent / 'synced_data'
OUT_DIR.mkdir(exist_ok=True)


def load_env():
    cfg = {}
    p = ROOT / '.env.tokens'
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            if line.strip() and not line.strip().startswith('#') and '=' in line:
                k, v = line.strip().split('=', 1)
                cfg[k.strip()] = v.strip()
    return cfg


ENV = load_env()
BASE = os.environ.get('ODOO_URL', ENV.get('ODOO_URL', 'http://localhost:8069')).rstrip('/')
TOKEN = os.environ.get('READONLY_API_KEY', ENV.get('READONLY_API_KEY', ''))
GSHEET_WEBHOOK = os.environ.get('GSHEET_WEBHOOK_URL', ENV.get('GSHEET_WEBHOOK_URL', ''))


def api_get(path):
    req = urllib.request.Request(BASE + path, headers={'Authorization': f'Bearer {TOKEN}'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))['data']


def write_csv(name, headers, rows):
    path = OUT_DIR / name
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    return path


def main():
    print('=== [T29 - HỆ THỐNG #2] ĐỒNG BỘ ODOO 17 -> GOOGLE SHEETS ===')
    summary = api_get('/api/v1/summary')
    inventory = api_get('/api/v1/inventory?limit=100')
    roasts = api_get('/api/v1/roast-batches?limit=50')
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Tab 1: KPI Tổng quan
    kpi_rows = [
        ['Thời điểm đồng bộ gần nhất', now_str, 'Odoo 17 REST API Gateway'],
        ['Tổng số đơn bán hàng (SO)', summary['sales']['order_count'], 'Đơn đã xác nhận'],
        ['Tổng doanh thu chưa thuế (VNĐ)', int(summary['sales']['total_untaxed_vnd']), 'VNĐ'],
        ['Tổng doanh thu gồm thuế (VNĐ)', int(summary['sales']['total_incl_tax_vnd']), 'VNĐ'],
        ['Tổng số đơn mua hàng (PO)', summary['purchase']['order_count'], 'Đơn đã xác nhận'],
        ['Tổng chi phí thu mua chưa thuế (VNĐ)', int(summary['purchase']['total_untaxed_vnd']), 'VNĐ'],
        ['Tổng Lệnh sản xuất (Hoàn tất / Đang chạy)', f"{summary['manufacturing']['done_orders']} / {summary['manufacturing']['active_orders']}", 'MO'],
        ['Mẻ rang đạt chuẩn QC / Tổng mẻ', f"{summary['roast_qc']['approved_batches']} / {summary['roast_qc']['total_batches']}", 'Roast Batches'],
        ['Tỷ lệ hao hụt nhiệt trung bình (%)', summary['roast_qc']['avg_loss_pct'], '%'],
        ['Điểm QC Cupping SCA trung bình', summary['roast_qc']['avg_sca_score'], '/100 điểm'],
        ['Công nợ khách hàng chưa thu (VNĐ)', int(summary['receivables']['total_residual_vnd']), f"{summary['receivables']['unpaid_invoice_count']} hóa đơn"],
    ]
    write_csv('01_KPI_TongQuan.csv', ['Chỉ số quản trị (KPI)', 'Giá trị thực tế', 'Ghi chú'], kpi_rows)

    # Tab 2: Doanh thu theo tháng
    month_rows = [[m, int(v)] for m, v in summary['sales']['monthly_untaxed_vnd'].items()]
    write_csv('02_DoanhThu_TheoThang.csv', ['Tháng', 'Doanh thu chưa thuế (VNĐ)'], month_rows)

    # Tab 3: Tồn kho thực tế theo vị trí
    inv_rows = [[i['default_code'], i['product_name'], i['location_name'], i['uom'], i['quantity'], i['available_quantity']] for i in inventory]
    write_csv('03_TonKho_HienTai.csv', ['Mã SKU', 'Tên sản phẩm', 'Vị trí kho', 'ĐVT', 'Tồn thực tế', 'Khả dụng'], inv_rows)

    # Tab 4: Chất lượng Mẻ Rang & QC Cupping
    roast_rows = [
        [r['batch_code'], r['product_name'], r['origin_region'], r['green_weight_kg'], r['roasted_weight_kg'], r['loss_rate_pct'], r['latest_cupping_score'], r['quality_grade'], r['state']]
        for r in roasts
    ]
    write_csv('04_MeRang_QC.csv', ['Mã lô', 'Thành phẩm', 'Vùng nguyên liệu', 'Nhân xanh (kg)', 'Sau rang (kg)', 'Hao hụt (%)', 'Điểm SCA', 'Hạng QC', 'Trạng thái'], roast_rows)

    payload = {
        'synced_at': now_str,
        'kpi': kpi_rows,
        'monthly_revenue': month_rows,
        'inventory': inv_rows,
        'roast_batches': roast_rows,
    }
    (OUT_DIR / 'gsheets_sync_payload.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'1) Đã trích xuất & lưu 4 bảng đồng bộ tại: {OUT_DIR}')

    if GSHEET_WEBHOOK:
        req = urllib.request.Request(
            GSHEET_WEBHOOK,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            print(f'2) Đẩy trực tiếp lên Google Apps Script Webhook: HTTP {r.status}')
    else:
        print('2) Chế độ đồng bộ trực tiếp qua Google Sheets CLI / Apps Script sẵn sàng (xem apps_script_receiver.gs).')
    print('=== HOÀN TẤT SYNC ODOO -> GOOGLE SHEETS ===')


if __name__ == '__main__':
    main()
