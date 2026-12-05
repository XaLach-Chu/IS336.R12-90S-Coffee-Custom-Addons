#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T29 — Hệ thống ngoài #1: Telegram / Discord Real-time Alert Webhook Relay
- Lắng nghe Outgoing Webhook từ Odoo 17 Automation Rule tại POST http://0.0.0.0:5051/webhook/odoo
  (Docker Odoo gọi qua http://host.docker.internal:5051/webhook/odoo)
- Tự động định dạng thông báo tiếng Việt và chuyển tiếp sang Telegram Bot API & Discord Webhook
  (nếu có cấu hình TELEGRAM_BOT_TOKEN/CHAT_ID hoặc DISCORD_WEBHOOK_URL trong .env.tokens)
- Cung cấp giao diện Web Inspector trực quan tại http://localhost:5051/ để theo dõi & demo mọi sự kiện Webhook.
"""
import html
import json
import os
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVENTS_FILE = Path(__file__).resolve().parent / 'webhook_events.json'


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
TG_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', ENV.get('TELEGRAM_BOT_TOKEN', ''))
TG_CHAT = os.environ.get('TELEGRAM_CHAT_ID', ENV.get('TELEGRAM_CHAT_ID', ''))
DISCORD_URL = os.environ.get('DISCORD_WEBHOOK_URL', ENV.get('DISCORD_WEBHOOK_URL', ''))


def load_events():
    if EVENTS_FILE.exists():
        try:
            return json.loads(EVENTS_FILE.read_text(encoding='utf-8'))
        except Exception:
            return []
    return []


def save_events(events):
    EVENTS_FILE.write_text(json.dumps(events[-50:], ensure_ascii=False, indent=2), encoding='utf-8')


def format_alert(payload):
    order_name = payload.get('name') or f"Record #{payload.get('_id', '?')}"
    amount = payload.get('amount_total')
    amt_str = f"{float(amount):,.0f} VNĐ" if amount is not None else 'N/A'
    state = payload.get('state', 'updated')
    model = payload.get('_model', 'sale.order')
    ref = payload.get('client_order_ref') or ''
    return (
        f"☕ [90S COFFEE ERP — WEBHOOK REAL-TIME]\n"
        f"• Phân hệ: {model}\n"
        f"• Chứng từ: {order_name} ({state})\n"
        f"• Giá trị: {amt_str}\n"
        f"• Tham chiếu: {ref or 'Trực tiếp trên Odoo'}\n"
        f"• Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    )


def forward_external(message_text):
    dispatched = []
    if TG_TOKEN and TG_CHAT:
        try:
            req = urllib.request.Request(
                f'https://api.telegram.org/bot{TG_TOKEN}/sendMessage',
                data=json.dumps({'chat_id': TG_CHAT, 'text': message_text}).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
            )
            with urllib.request.urlopen(req, timeout=10) as r:
                dispatched.append(f'Telegram HTTP {r.status}')
        except Exception as exc:
            dispatched.append(f'Telegram ERR: {exc}')
    else:
        dispatched.append('Telegram: Sandbox Ready (set TELEGRAM_BOT_TOKEN in .env.tokens for live push)')

    if DISCORD_URL:
        try:
            req = urllib.request.Request(
                DISCORD_URL,
                data=json.dumps({'content': message_text}).encode('utf-8'),
                headers={'Content-Type': 'application/json', 'User-Agent': '90SCoffee-ERP-Webhook/1.0'},
            )
            with urllib.request.urlopen(req, timeout=10) as r:
                dispatched.append(f'Discord HTTP {r.status}')
        except Exception as exc:
            dispatched.append(f'Discord ERR: {exc}')
    else:
        dispatched.append('Discord: Sandbox Ready (set DISCORD_WEBHOOK_URL in .env.tokens for live push)')
    return dispatched


class WebhookRelayHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[WebhookRelay] {self.address_string()} - {fmt % args}", flush=True)

    def do_GET(self):
        events = list(reversed(load_events()))
        if self.path == '/api/events':
            body = json.dumps({'count': len(events), 'events': events}, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(body)
            return

        rows_html = ''
        for ev in events:
            rows_html += (
                f"<tr><td><code>{html.escape(ev['received_at'])}</code></td>"
                f"<td><strong>{html.escape(str(ev['payload'].get('name', ev['payload'].get('_id', ''))))}</strong></td>"
                f"<td><pre style='margin:0;white-space:pre-wrap;font-size:12px'>{html.escape(ev['formatted_message'])}</pre></td>"
                f"<td><small>{html.escape('; '.join(ev['dispatched']))}</small></td></tr>"
            )
        page = f"""<!doctype html><html lang='vi'><head><meta charset='utf-8'>
<title>90S Coffee — Webhook Relay Inspector (T29 - Hệ thống 1)</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;background:#faf6f0;color:#2d1b14;margin:0;padding:24px}}
.card{{background:#fff;border-radius:12px;padding:20px;box-shadow:0 4px 16px rgba(62,39,35,.08);max-width:1100px;margin:auto}}
h1{{color:#4e342e;margin-top:0}} .badge{{background:#4e342e;color:#fff;padding:4px 10px;border-radius:16px;font-size:12px}}
table{{width:100%;border-collapse:collapse;margin-top:16px}} th,td{{border:1px solid #e0d5c8;padding:10px;text-align:left;vertical-align:top}}
th{{background:#4e342e;color:#fff}}
</style></head><body><div class='card'>
<span class='badge'>T29 • HỆ THỐNG NGOÀI #1 • ODOO OUTGOING WEBHOOK → TELEGRAM / DISCORD</span>
<h1>90S Coffee — Webhook Relay Inspector</h1>
<p>Endpoint nhận từ Odoo 17 Automation Rule: <code>POST http://host.docker.internal:5051/webhook/odoo</code> | Tổng sự kiện đã nhận: <strong>{len(events)}</strong></p>
<table><thead><tr><th>Thời gian nhận</th><th>Chứng từ Odoo</th><th>Nội dung cảnh báo Telegram/Discord</th><th>Trạng thái chuyển tiếp</th></tr></thead>
<tbody>{rows_html or "<tr><td colspan='4'>Chưa có sự kiện webhook nào.</td></tr>"}</tbody></table>
</div></body></html>"""
        raw = page.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        raw_body = self.rfile.read(length).decode('utf-8', errors='replace') if length else '{}'
        try:
            payload = json.loads(raw_body)
        except Exception:
            payload = {'raw': raw_body}

        formatted = format_alert(payload)
        dispatched = forward_external(formatted)
        event = {
            'received_at': datetime.now().isoformat(timespec='seconds'),
            'path': self.path,
            'payload': payload,
            'formatted_message': formatted,
            'dispatched': dispatched,
        }
        events = load_events()
        events.append(event)
        save_events(events)
        print(f"[WebhookRelay] RECEIVED ODOO WEBHOOK -> {payload.get('name', payload.get('_id'))} | {dispatched}", flush=True)

        resp = json.dumps({'ok': True, 'received': True, 'dispatched': dispatched}, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(resp)


if __name__ == '__main__':
    port = int(os.environ.get('WEBHOOK_RELAY_PORT', '5051'))
    print(f'=== 90S Coffee Webhook Relay Server listening on http://0.0.0.0:{port} ===', flush=True)
    HTTPServer(('0.0.0.0', port), WebhookRelayHandler).serve_forever()
