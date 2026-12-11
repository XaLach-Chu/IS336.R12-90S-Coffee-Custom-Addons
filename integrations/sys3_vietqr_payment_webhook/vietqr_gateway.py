#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T29 — Hệ thống ngoài #3: Cổng Thanh toán VietQR & Incoming Payment Webhook về Odoo 17
1) Gọi GET /api/v1/summary để lấy danh sách Hóa đơn khách hàng chưa thanh toán (Unpaid/Partial).
2) Sinh mã QR chuyển khoản chuẩn VietQR (https://img.vietqr.io/image/...) kèm số tiền & nội dung hóa đơn
   và xuất trang Checkout HTML cho khách hàng B2B/B2C.
3) Khi chạy với cờ --simulate-paid: giả lập callback ngân hàng gọi POST /api/v1/webhooks/vietqr-payment
   vào Odoo 17 để tự động gạch nợ hóa đơn & ghi log Chatter!
"""
import argparse
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_HTML = Path(__file__).resolve().parent / 'vietqr_checkout.html'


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
FULL_KEY = os.environ.get('FULL_API_KEY', ENV.get('FULL_API_KEY', ''))

BANK_ID = 'VCB'
ACCOUNT_NO = '0071001234567'
ACCOUNT_NAME = 'CONG TY TNHH TMDV DAU TU 90S'


def api_call(method, path, body=None):
    headers = {'Authorization': f'Bearer {FULL_KEY}', 'Accept': 'application/json'}
    data = None
    if body is not None:
        data = json.dumps(body).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, json.loads(r.read().decode('utf-8'))


def build_vietqr_url(amount, add_info):
    qs = urllib.parse.urlencode({
        'amount': int(amount),
        'addInfo': add_info,
        'accountName': ACCOUNT_NAME,
    })
    return f'https://img.vietqr.io/image/{BANK_ID}-{ACCOUNT_NO}-compact2.png?{qs}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--simulate-paid', action='store_true', help='Gửi Incoming Webhook VietQR xác nhận thanh toán một phần/toàn phần về Odoo 17')
    parser.add_argument('--amount', type=float, default=1000000.0, help='Số tiền giả lập chuyển khoản (VNĐ)')
    args = parser.parse_args()

    print('=== [T29 - HỆ THỐNG #3] CỔNG VIETQR & PAYMENT WEBHOOK ===')
    _, summary_resp = api_call('GET', '/api/v1/summary')
    unpaid = summary_resp['data']['receivables']['unpaid_invoices']
    print(f'1) Lấy danh sách hóa đơn chưa thanh toán từ Odoo 17: {len(unpaid)} hóa đơn')
    if not unpaid:
        print('   Không còn hóa đơn chưa thanh toán.')
        return

    cards_html = ''
    for inv in unpaid:
        info = f"90S {inv['name'].replace('/', '-')}"
        qr_url = build_vietqr_url(inv['amount_residual'], info)
        print(f"   - {inv['name']} | {inv['partner']} | Còn nợ: {inv['amount_residual']:,.0f} VNĐ | VietQR: {qr_url}")
        cards_html += f"""
        <div class='inv-card'>
          <div>
            <span class='badge'>{inv['payment_state'].upper()}</span>
            <h3>{inv['name']} — {inv['partner']}</h3>
            <p>Tổng hóa đơn: <strong>{inv['amount_total']:,.0f} VNĐ</strong></p>
            <p>Số tiền cần thanh toán: <strong style='color:#b71c1c;font-size:18px'>{inv['amount_residual']:,.0f} VNĐ</strong></p>
            <p>Nội dung CK tự động đối soát: <code>{info}</code></p>
            <p><small>Ngân hàng: Vietcombank ({ACCOUNT_NO}) — {ACCOUNT_NAME}</small></p>
          </div>
          <img src='{qr_url}' alt='VietQR {inv["name"]}' width='210'/>
        </div>"""

    html_doc = f"""<!doctype html><html lang='vi'><head><meta charset='utf-8'>
<title>90S Coffee — Cổng Thanh Toán VietQR (T29 - Hệ thống #3)</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;background:#faf6f0;color:#2d1b14;padding:24px}}
.wrap{{max-width:920px;margin:auto}}
.inv-card{{display:flex;justify-content:space-between;align-items:center;background:#fff;border-radius:12px;padding:20px;margin-bottom:16px;box-shadow:0 4px 14px rgba(62,39,35,.08);border-left:6px solid #4e342e}}
.badge{{background:#d4a373;color:#2d1b14;padding:3px 10px;border-radius:12px;font-weight:700;font-size:12px}}
</style></head><body><div class='wrap'>
<h1>☕ 90S Coffee — Cổng Thanh Toán Tự Động VietQR</h1>
<p>Tạo lúc {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} — Liên kết trực tiếp Odoo 17 ERP qua REST API &amp; Incoming Webhook <code>/api/v1/webhooks/vietqr-payment</code>.</p>
{cards_html}
</div></body></html>"""
    OUT_HTML.write_text(html_doc, encoding='utf-8')
    print(f'2) Đã xuất trang thanh toán VietQR HTML tại: {OUT_HTML}')

    if args.simulate_paid:
        target = unpaid[0]
        tx_ref = f"VCB90S{datetime.now().strftime('%Y%m%d%H%M%S')}"
        pay_amt = min(args.amount, float(target['amount_residual']))
        payload = {
            'invoice_id': target['id'],
            'invoice_name': target['name'],
            'transaction_ref': tx_ref,
            'amount': pay_amt,
        }
        st, resp = api_call('POST', '/api/v1/webhooks/vietqr-payment', body=payload)
        print(f'3) Gửi Incoming VietQR Webhook ({tx_ref}, {pay_amt:,.0f} VNĐ) -> HTTP {st}')
        print('   Odoo Response:', json.dumps(resp['data'], ensure_ascii=False))
    print('=== HOÀN TẤT HỆ THỐNG #3 VIETQR ===')


if __name__ == '__main__':
    main()
