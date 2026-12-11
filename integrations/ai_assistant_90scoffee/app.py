#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Task T32 (Nguyễn Thụy Vân Trang - MSSV: 24521818):
Đề xuất & Hiện thực Khác biệt — Trợ lý AI Điều hành 90S Coffee (AI Executive Assistant)
- Gọi trực tiếp Custom Module coffee90s_api_gateway (READONLY_API_KEY - RBAC Least Privilege)
- Hỗ trợ 2 chế độ trả lời câu hỏi tiếng Việt tự nhiên:
  1) Live Gemini API (khi có GEMINI_API_KEY trong .env.tokens) với ngữ cảnh JSON live từ Odoo 17.
  2) Domain NLP Engine tích hợp sẵn (chạy tức thì 100% offline/không cần API key).
- Chạy Web App tại http://localhost:5052/
"""
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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
ODOO_BASE = os.environ.get('ODOO_URL', ENV.get('ODOO_URL', 'http://localhost:8069')).rstrip('/')
RO_KEY = os.environ.get('READONLY_API_KEY', ENV.get('READONLY_API_KEY', ''))
GEMINI_KEY = os.environ.get('GEMINI_API_KEY', ENV.get('GEMINI_API_KEY', ''))


def fetch_live_erp_context():
    def _get(path):
        req = urllib.request.Request(ODOO_BASE + path, headers={'Authorization': f'Bearer {RO_KEY}'})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode('utf-8'))['data']

    return {
        'summary': _get('/api/v1/summary'),
        'inventory': _get('/api/v1/inventory?limit=100'),
        'roast_batches': _get('/api/v1/roast-batches?limit=20'),
    }


def answer_with_gemini(question, ctx):
    if not GEMINI_KEY:
        return None
    prompt = (
        "Bạn là Trợ lý AI Điều hành ERP của công ty cà phê rang xay 90S Coffee (TP. Thủ Đức). "
        "Hãy trả lời ngắn gọn, chính xác bằng tiếng Việt dựa HOÀN TOÀN vào dữ liệu thực tế từ Odoo 17 ERP sau đây:\n"
        f"{json.dumps(ctx, ensure_ascii=False)[:10000]}\n\nCâu hỏi: {question}"
    )
    url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}'
    body = {'contents': [{'parts': [{'text': prompt}]}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            res = json.loads(r.read().decode('utf-8'))
            return res['candidates'][0]['content']['parts'][0]['text']
    except Exception:
        return None


def answer_rule_based(question, ctx):
    q = question.lower().strip()
    s = ctx['summary']
    inv = ctx['inventory']
    roasts = ctx['roast_batches']

    if any(k in q for k in ['doanh thu', 'bán hàng', 'revenue', 'sales', 'tháng']):
        months = '\n'.join(f"• Tháng {m}: {v:,.0f} VNĐ" for m, v in s['sales']['monthly_untaxed_vnd'].items())
        tops = '\n'.join(f"• {c['name']}: {c['revenue_vnd']:,.0f} VNĐ" for c in s['sales']['top_customers'][:3])
        return (
            f"📊 **Báo cáo Doanh thu Live từ Odoo 17 ERP (90S Coffee):**\n"
            f"- Tổng số đơn bán hàng đã xác nhận: **{s['sales']['order_count']} đơn**\n"
            f"- Tổng doanh thu chưa thuế: **{s['sales']['total_untaxed_vnd']:,.0f} VNĐ** (Gồm thuế: {s['sales']['total_incl_tax_vnd']:,.0f} VNĐ)\n\n"
            f"**Doanh thu theo tháng:**\n{months}\n\n"
            f"**Top 3 Khách hàng B2B dẫn đầu:**\n{tops}"
        )

    if any(k in q for k in ['tồn kho', 'kho', 'nhân xanh', 'arabica', 'robusta', 'bao bì', 'stock', 'cảnh báo']):
        # Filter if a specific keyword matches product name
        matched = [i for i in inv if any(tok in i['product_name'].lower() or tok in i['default_code'].lower() for tok in q.split() if len(tok) >= 3 and tok not in ('tồn', 'kho', 'còn', 'bao', 'nhiêu', 'hàng', 'của'))]
        target = matched if matched else [i for i in inv if 'Kho Nhân xanh' in i['location_name']]
        lines = '\n'.join(f"• [{i['default_code']}] {i['product_name']} ({i['location_name']}): **{i['quantity']:,.1f} {i['uom']}** (Khả dụng: {i['available_quantity']:,.1f})" for i in target[:10])
        return f"📦 **Tồn kho thực tế Live tại Kho 90S Coffee:**\n{lines}"

    if any(k in q for k in ['rang', 'mẻ', 'qc', 'cupping', 'sca', 'hao hụt', 'qr', 'truy xuất']):
        top_b = '\n'.join(
            f"• **{r['batch_code']}** — {r['product_name']} | Hao hụt: {r['loss_rate_pct']}% | SCA: **{r['latest_cupping_score']}/100** | Trạng thái: {r['state']} | QR: {r['qr_trace_url']}"
            for r in roasts[:5]
        )
        return (
            f"🔥 **Báo cáo Xưởng Rang & QC Cupping (Custom Module T30):**\n"
            f"- Tổng số mẻ rang: **{s['roast_qc']['total_batches']}** (Đạt chuẩn xuất kho: **{s['roast_qc']['approved_batches']}**)\n"
            f"- Tỷ lệ hao hụt nhiệt trung bình: **{s['roast_qc']['avg_loss_pct']}%** (Chuẩn định mức 15–18.5%)\n"
            f"- Điểm QC Cupping SCA trung bình: **{s['roast_qc']['avg_sca_score']}/100**\n\n"
            f"**5 Mẻ rang gần nhất:**\n{top_b}"
        )

    if any(k in q for k in ['nợ', 'công nợ', 'hóa đơn', 'thanh toán', 'vietqr']):
        invs = '\n'.join(f"• {i['name']} — {i['partner']}: còn nợ **{i['amount_residual']:,.0f} VNĐ** ({i['payment_state']})" for i in s['receivables']['unpaid_invoices'])
        return (
            f"💳 **Tình hình Công nợ Phải thu (AR) Live:**\n"
            f"- Hóa đơn chưa thu đủ: **{s['receivables']['unpaid_invoice_count']} hóa đơn**\n"
            f"- Tổng dư nợ phải thu: **{s['receivables']['total_residual_vnd']:,.0f} VNĐ**\n\n"
            f"{invs or 'Tất cả hóa đơn đã thanh toán 100%!'}"
        )

    if any(k in q for k in ['sản xuất', 'lệnh', 'mrp', 'mua hàng', 'purchase']):
        return (
            f"🏭 **Tình hình Thu mua & Sản xuất Live:**\n"
            f"- Mua hàng (Purchase): **{s['purchase']['order_count']} PO** — Tổng chi phí chưa thuế: **{s['purchase']['total_untaxed_vnd']:,.0f} VNĐ**\n"
            f"- Sản xuất (MRP): **{s['manufacturing']['total_orders']} lệnh SX** (**{s['manufacturing']['done_orders']}** hoàn tất, **{s['manufacturing']['active_orders']}** đang triển khai)\n"
            f"- Xưởng rang & QR: **{s['roast_qc']['approved_batches']}/{s['roast_qc']['total_batches']}** lô đạt chuẩn SCA."
        )

    return (
        f"☕ **Tổng quan Điều hành Live — 90S Coffee ERP:**\n"
        f"• Doanh thu chưa thuế: **{s['sales']['total_untaxed_vnd']:,.0f} VNĐ** ({s['sales']['order_count']} đơn)\n"
        f"• Chi phí thu mua NVL: **{s['purchase']['total_untaxed_vnd']:,.0f} VNĐ** ({s['purchase']['order_count']} PO)\n"
        f"• Lệnh sản xuất: **{s['manufacturing']['done_orders']} hoàn tất** / **{s['manufacturing']['active_orders']} đang chạy**\n"
        f"• Xưởng rang & QC: **{s['roast_qc']['approved_batches']} lô đạt chuẩn**, hao hụt TB **{s['roast_qc']['avg_loss_pct']}%**\n"
        f"• Công nợ cần thu: **{s['receivables']['total_residual_vnd']:,.0f} VNĐ**\n\n"
        f"*(Gợi ý hỏi: 'Doanh thu theo tháng?', 'Tồn kho nhân xanh Arabica?', 'Chất lượng mẻ rang QC?', 'Công nợ chưa thanh toán?')*"
    )


INDEX_HTML = """<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>90S Coffee — AI Executive Assistant (Odoo 17 Live ERP)</title>
<style>
  :root{--espresso:#3E2723;--roast:#5D4037;--crema:#D4A373;--cream:#FAF6F0;}
  body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:var(--cream);color:#2D1B14;display:flex;flex-direction:column;min-height:100vh}
  header{background:linear-gradient(135deg,var(--espresso),var(--roast));color:#FFF8F0;padding:18px 28px;display:flex;justify-content:space-between;align-items:center}
  .badge{background:var(--crema);color:#2D1B14;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:700}
  main{max-width:960px;width:100%;margin:24px auto;padding:0 16px;flex:1;display:flex;flex-direction:column;gap:16px}
  .chips{display:flex;flex-wrap:wrap;gap:8px}
  .chip{background:#fff;border:1px solid #d7c7b5;border-radius:20px;padding:7px 14px;cursor:pointer;font-size:13px;color:var(--espresso)}
  .chip:hover{background:var(--crema);border-color:var(--espresso)}
  #chat{background:#fff;border-radius:14px;padding:20px;box-shadow:0 6px 20px rgba(62,39,35,.08);min-height:380px;max-height:520px;overflow-y:auto;display:flex;flex-direction:column;gap:14px}
  .msg{padding:12px 16px;border-radius:12px;max-width:84%;white-space:pre-wrap;line-height:1.55;font-size:14.5px}
  .user{align-self:flex-end;background:var(--espresso);color:#FFF8F0}
  .bot{align-self:flex-start;background:#F5EFE6;border:1px solid #E6D9C8}
  form{display:flex;gap:10px}
  input{flex:1;padding:13px 16px;border-radius:10px;border:1px solid #cbb79f;font-size:15px}
  button{background:var(--espresso);color:#fff;border:none;padding:0 24px;border-radius:10px;font-weight:700;cursor:pointer}
  button:hover{background:var(--roast)}
</style>
</head>
<body>
<header>
  <div>
    <div style="font-size:20px;font-weight:800">☕ 90S COFFEE — AI EXECUTIVE ASSISTANT</div>
    <div style="font-size:13px;opacity:.85">Kết nối Live Odoo 17 ERP qua Custom Module API Gateway (Bearer Token • RBAC Read-Only)</div>
  </div>
  <span class="badge">TASK T32 • NHÓM 01</span>
</header>
<main>
  <div class="chips">
    <button class="chip" onclick="ask('Tổng quan tình hình kinh doanh 90S Coffee')">Tổng quan KPI</button>
    <button class="chip" onclick="ask('Doanh thu theo tháng và top khách hàng VIP?')">Doanh thu &amp; Top KH</button>
    <button class="chip" onclick="ask('Tồn kho hạt nhân xanh Arabica và Robusta hiện tại?')">Tồn kho Nhân xanh</button>
    <button class="chip" onclick="ask('Báo cáo chất lượng mẻ rang, hao hụt và điểm QC Cupping SCA?')">Mẻ rang &amp; QC SCA</button>
    <button class="chip" onclick="ask('Công nợ hóa đơn khách hàng chưa thanh toán?')">Công nợ &amp; VietQR</button>
  </div>
  <div id="chat">
    <div class="msg bot">Xin chào Ban Giám đốc 90S Coffee! Tôi là Trợ lý AI kết nối trực tiếp tới Odoo 17 ERP qua <code>coffee90s_api_gateway</code> (Token Read-Only). Hãy chọn câu hỏi nhanh phía trên hoặc nhập bất kỳ truy vấn nào về Doanh thu, Tồn kho, Sản xuất, Mẻ rang QR hay Công nợ!</div>
  </div>
  <form onsubmit="event.preventDefault(); ask(document.getElementById('q').value);">
    <input id="q" type="text" placeholder="Hỏi AI về dữ liệu thực tế trên Odoo 17..." autocomplete="off"/>
    <button type="submit">Gửi câu hỏi</button>
  </form>
</main>
<script>
async function ask(text){
  if(!text || !text.trim()) return;
  const chat=document.getElementById('chat');
  const inp=document.getElementById('q');
  inp.value='';
  chat.innerHTML += `<div class="msg user">${text.replace(/</g,'&lt;')}</div>`;
  const loading = document.createElement('div');
  loading.className='msg bot'; loading.textContent='Đang truy vấn trực tiếp Odoo 17 API Gateway...';
  chat.appendChild(loading); chat.scrollTop=chat.scrollHeight;
  try{
    const res = await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:text})});
    const data = await res.json();
    loading.innerHTML = (data.answer||'Không có phản hồi').replace(/\\*\\*(.*?)\\*\\*/g,'<strong>$1</strong>').replace(/\\n/g,'<br>');
  }catch(e){ loading.textContent='Lỗi kết nối: '+e; }
  chat.scrollTop=chat.scrollHeight;
}
</script>
</body></html>"""


class AiAssistantHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[AI-Assistant] {self.address_string()} - {fmt % args}", flush=True)

    def do_GET(self):
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"status":"ok","service":"90s-coffee-ai-assistant"}')
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(INDEX_HTML.encode('utf-8'))

    def do_POST(self):
        if self.path != '/api/ask':
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(length).decode('utf-8') or '{}')
        question = body.get('question', '')
        ctx = fetch_live_erp_context()
        ans = answer_with_gemini(question, ctx) or answer_rule_based(question, ctx)
        mode = 'gemini-live' if GEMINI_KEY else 'odoo17-live-nlp'
        out = json.dumps({'ok': True, 'mode': mode, 'question': question, 'answer': ans}, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(out)


if __name__ == '__main__':
    port = int(os.environ.get('AI_ASSISTANT_PORT', '5052'))
    print(f'=== 90S Coffee AI Executive Assistant running at http://localhost:{port} ===', flush=True)
    HTTPServer(('0.0.0.0', port), AiAssistantHandler).serve_forever()
