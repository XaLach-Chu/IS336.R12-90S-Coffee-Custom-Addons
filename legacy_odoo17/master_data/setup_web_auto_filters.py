# -*- coding: utf-8 -*-
"""
90S Coffee — Setup Website eCommerce (T22), Automation Rules (T28),
Saved Filters / Save Current Search (T20), and Live Analytics Dump (T19, T21).
"""
import json
from odoo import fields

print('=== [1/4] Configuring 90S Coffee Website & eCommerce (T22) ===')
website = env['website'].search([], limit=1)
company = env['res.company'].browse(1)
en_lang = env['res.lang'].search([('code', '=', 'en_US')], limit=1)
vi_lang = env['res.lang'].search([('code', '=', 'vi_VN')], limit=1)

if website:
    lang_ids = [l.id for l in (en_lang, vi_lang) if l]
    website.write({
        'name': '90S Coffee — Cà Phê Rang Mộc Nguyên Chất',
        'company_id': company.id,
        'logo': company.logo,
        'language_ids': [(6, 0, lang_ids)],
        'default_lang_id': vi_lang.id if vi_lang else en_lang.id,
    })

    # Public eCommerce categories
    PubCateg = env['product.public.category']
    cat_map = {}
    for cname in ['Cà phê Rang Xay 250g', 'Cà phê Rang Xay 1kg', 'Dịch vụ OEM & Thiết kế', 'Quà tặng 90S']:
        c = PubCateg.search([('name', '=', cname)], limit=1)
        if not c:
            c = PubCateg.create({'name': cname})
        cat_map[cname] = c

    for pt in env['product.template'].search([('sale_ok', '=', True)]):
        code = pt.default_code or ''
        if code.endswith('-250'):
            pub_cat = cat_map['Cà phê Rang Xay 250g']
        elif code.endswith('-1K'):
            pub_cat = cat_map['Cà phê Rang Xay 1kg']
        elif code.startswith('DV-'):
            pub_cat = cat_map['Dịch vụ OEM & Thiết kế']
        elif code.startswith('QT-'):
            pub_cat = cat_map['Quà tặng 90S']
        else:
            pub_cat = cat_map['Cà phê Rang Xay 250g']
        pt.write({
            'website_published': True,
            'public_categ_ids': [(6, 0, [pub_cat.id])],
        })

    # Create About 90S Coffee website page (/ve-90s-coffee)
    about_url = '/ve-90s-coffee'
    about_page = env['website.page'].search([('url', '=', about_url), ('website_id', '=', website.id)], limit=1)
    about_arch = """<?xml version="1.0"?>
<t name="Về 90S Coffee" t-name="website.ve_90s_coffee">
    <t t-call="website.layout">
        <div id="wrap" class="oe_structure">
            <section class="py-5 text-white" style="background: linear-gradient(135deg, #3E2723, #6D4C41);">
                <div class="container">
                    <span class="badge mb-2" style="background:#D4A373; color:#2D1B14;">COFFEE FOR ALL • SINCE 2017</span>
                    <h1 class="display-5 fw-bold">Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S (90S Coffee)</h1>
                    <p class="lead">100% Cà phê rang mộc nguyên chất — Kết nối nông trại Tây Nguyên (Pleiku, Đắk Lắk, Cầu Đất) đến ly cà phê chuẩn vị qua nền tảng quản trị Odoo ERP.</p>
                </div>
            </section>
            <section class="py-5">
                <div class="container">
                    <div class="row g-4">
                        <div class="col-md-4">
                            <div class="card h-100 shadow-sm border-0 p-4">
                                <h4 class="fw-bold" style="color:#4E342E;">Trụ sở &amp; Showroom</h4>
                                <p class="text-muted mb-0">585/12/18 Quốc Lộ 13, Phường Hiệp Bình, TP. Thủ Đức, TP. Hồ Chí Minh.<br/>Hotline: 1800 888 906 | MST: 0314796537</p>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="card h-100 shadow-sm border-0 p-4">
                                <h4 class="fw-bold" style="color:#4E342E;">Xưởng Rang Gia Công OEM</h4>
                                <p class="text-muted mb-0">191A Đường Gò Dưa, Phường Tam Bình, TP. Thủ Đức. Công suất rang chuẩn hóa định mức BoM, kiểm định QC Cupping chuẩn SCA ≥ 80 điểm.</p>
                            </div>
                        </div>
                        <div class="col-md-4">
                            <div class="card h-100 shadow-sm border-0 p-4">
                                <h4 class="fw-bold" style="color:#4E342E;">Truy xuất Farm-to-Cup QR</h4>
                                <p class="text-muted mb-2">Mỗi gói cà phê 90S Coffee đều tích hợp tem QR định danh lô rang.</p>
                                <a href="/trace" class="btn btn-dark btn-sm">Tra cứu lô rang ngay →</a>
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    </t>
</t>"""
    if not about_page:
        view = env['ir.ui.view'].create({
            'name': 'Về 90S Coffee',
            'type': 'qweb',
            'key': 'website.ve_90s_coffee',
            'arch': about_arch,
        })
        env['website.page'].create({
            'url': about_url,
            'view_id': view.id,
            'website_id': website.id,
            'is_published': True,
        })

    # Add menu items for /trace and /ve-90s-coffee if missing
    top_menu = website.menu_id
    for m_name, m_url, seq in [
        ('Truy xuất QR', '/trace', 35),
        ('Về 90S Coffee', '/ve-90s-coffee', 45),
    ]:
        if not env['website.menu'].search([('url', '=', m_url), ('website_id', '=', website.id)], limit=1):
            env['website.menu'].create({
                'name': m_name,
                'url': m_url,
                'parent_id': top_menu.id,
                'website_id': website.id,
                'sequence': seq,
            })

    # Ensure 1 real eCommerce website order exists synced into Sales
    web_ref = 'WEB-90S-20261205-01'
    if not env['sale.order'].search([('client_order_ref', '=', web_ref)], limit=1):
        online_partner = env['res.partner'].search([('name', 'ilike', 'Khách lẻ - Sàn TMĐT')], limit=1)
        p_dv = env['product.product'].search([('default_code', '=', 'CF-DV-250')], limit=1)
        p_ly = env['product.product'].search([('default_code', '=', 'QT-LY-90S')], limit=1)
        if online_partner and p_dv:
            lines = [(0, 0, {'product_id': p_dv.id, 'product_uom_qty': 4, 'price_unit': p_dv.list_price})]
            if p_ly:
                lines.append((0, 0, {'product_id': p_ly.id, 'product_uom_qty': 1, 'price_unit': 0.0}))
            so_web = env['sale.order'].create({
                'partner_id': online_partner.id,
                'website_id': website.id,
                'client_order_ref': web_ref,
                'note': 'Đơn hàng đặt trực tuyến từ Website eCommerce 90S Coffee (/shop) kèm quà tặng Ly thủy tinh 90S.',
                'order_line': lines,
            })
            so_web.action_confirm()
            print(f'  Created & confirmed live Website eCommerce order: {so_web.name}')
env.cr.commit()

print('=== [2/4] Configuring Automation Rules (base.automation) (T28) ===')
sale_model = env['ir.model'].search([('model', '=', 'sale.order')], limit=1)
mrp_user = env['res.users'].search([('login', '=', '24521818@gm.uit.edu.vn')], limit=1) or env['res.users'].browse(2)
todo_act_type = env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)

# Email template for High-Value B2B Order Alert
tpl_name = '90S Auto: Thông báo Đơn hàng B2B Giá trị cao (>= 30 triệu)'
email_tpl = env['mail.template'].search([('name', '=', tpl_name)], limit=1)
if not email_tpl:
    email_tpl = env['mail.template'].create({
        'name': tpl_name,
        'model_id': sale_model.id,
        'email_from': 'info@90scoffee.vn',
        'email_to': '{{ object.partner_id.email or "info@90scoffee.vn" }}',
        'email_cc': 'lephongnha269@gmail.com',
        'subject': '[90S Coffee VIP] Xác nhận Đơn hàng ưu tiên {{ object.name }} - {{ object.partner_id.name }}',
        'body_html': """
<div style="font-family: Arial, sans-serif; color: #2D1B14; padding: 16px; border: 2px solid #4E342E; border-radius: 8px;">
    <h2 style="color: #4E342E;">90S COFFEE — THÔNG BÁO ĐƠN HÀNG B2B ƯU TIÊN</h2>
    <p>Kính gửi <strong><t t-out="object.partner_id.name"/></strong>,</p>
    <p>Hệ thống ERP 90S Coffee tự động xác nhận đơn hàng giá trị cao <strong><t t-out="object.name"/></strong> đã được kích hoạt vào luồng ưu tiên sản xuất tại xưởng Gò Dưa:</p>
    <ul>
        <li><strong>Tổng giá trị đơn hàng:</strong> <t t-out="format_amount(object.amount_total, object.currency_id)"/></li>
        <li><strong>Nhân viên phụ trách:</strong> <t t-out="object.user_id.name"/></li>
        <li><strong>Trạng thái:</strong> Đã xác nhận (Sales Order) — Đã giao lịch ưu tiên Xưởng Rang</li>
    </ul>
    <p>Trân trọng,<br/><strong>Công ty TNHH TMDV Đầu Tư 90S (90S Coffee)</strong><br/>Hotline: 1800 888 906 | https://90scoffee.vn</p>
</div>
""",
    })

# Rule 1: High-value B2B Sales Order >= 30M VND -> Send Email + Create Activity + Chatter Note
rule1_name = '90S Auto Rule 1: Đơn B2B >= 30 triệu -> Email VIP + Giao việc Xưởng Rang'
rule1 = env['base.automation'].search([('name', '=', rule1_name)], limit=1)
if not rule1:
    rule1 = env['base.automation'].create({
        'name': rule1_name,
        'model_id': sale_model.id,
        'trigger': 'on_create_or_write',
        'filter_pre_domain': "[('state', '!=', 'sale')]",
        'filter_domain': "[('state', '=', 'sale'), ('amount_total', '>=', 30000000)]",
        'active': True,
    })
    # Action 1a: Send Email
    env['ir.actions.server'].create({
        'name': 'Gửi Email xác nhận Đơn VIP >= 30M',
        'model_id': sale_model.id,
        'base_automation_id': rule1.id,
        'state': 'mail_post',
        'template_id': email_tpl.id,
        'mail_post_method': 'email',
        'mail_post_autofollow': True,
    })
    # Action 1b: Create Next Activity for MRP Manager
    if todo_act_type:
        env['ir.actions.server'].create({
            'name': 'Tạo Activity ưu tiên lịch rang cho Quản đốc SX',
            'model_id': sale_model.id,
            'base_automation_id': rule1.id,
            'state': 'next_activity',
            'activity_type_id': todo_act_type.id,
            'activity_summary': 'ƯU TIÊN RANG XAY — Đơn hàng B2B >= 30 triệu VNĐ',
            'activity_note': 'Automation Rule tự động giao việc: kiểm tra tồn kho thành phẩm & bố trí mẻ rang ưu tiên trong 24h.',
            'activity_user_type': 'specific',
            'activity_user_id': mrp_user.id,
            'activity_date_deadline_range': 1,
            'activity_date_deadline_range_type': 'days',
        })
    # Action 1c: Python code adding priority tag in note/chatter
    env['ir.actions.server'].create({
        'name': 'Ghi nhận Chatter & gắn nhãn ưu tiên',
        'model_id': sale_model.id,
        'base_automation_id': rule1.id,
        'state': 'code',
        'code': (
            "for rec in records:\n"
            "    rec.message_post(body='<b>[Automation Rule #1]</b> Đơn hàng B2B giá trị cao (>= 30.000.000 VNĐ) đã tự động gửi Email VIP và tạo nhắc việc ưu tiên cho Quản đốc Sản xuất.')\n"
        ),
    })

# Rule 2: Outgoing Webhook on Sales Order Confirmation (for System 1: Telegram/Discord Webhook Relay)
rule2_name = '90S Auto Rule 2: Outgoing Webhook thông báo đơn hàng mới -> Telegram/Discord'
rule2 = env['base.automation'].search([('name', '=', rule2_name)], limit=1)
if not rule2:
    rule2 = env['base.automation'].create({
        'name': rule2_name,
        'model_id': sale_model.id,
        'trigger': 'on_create_or_write',
        'filter_pre_domain': "[('state', '!=', 'sale')]",
        'filter_domain': "[('state', '=', 'sale')]",
        'active': True,
    })
    field_ids = env['ir.model.fields'].search([
        ('model', '=', 'sale.order'),
        ('name', 'in', ['name', 'partner_id', 'amount_total', 'state', 'date_order', 'client_order_ref']),
    ])
    env['ir.actions.server'].create({
        'name': 'Bắn Outgoing Webhook sang Relay Telegram/Discord',
        'model_id': sale_model.id,
        'base_automation_id': rule2.id,
        'state': 'webhook',
        'webhook_url': 'http://host.docker.internal:5051/webhook/odoo',
        'webhook_field_ids': [(6, 0, field_ids.ids)],
    })
env.cr.commit()

# Test Rule 1 live on a dedicated Automation Demo Sales Order (>= 30M VND)
auto_ref = 'AUTO-DEMO-VIP-202612'
auto_so = env['sale.order'].search([('client_order_ref', '=', auto_ref)], limit=1)
if not auto_so:
    vip_cust = env['res.partner'].search([('name', 'ilike', 'Hẻm Xưa')], limit=1)
    p_dv1k = env['product.product'].search([('default_code', '=', 'CF-DV-1K')], limit=1)
    if vip_cust and p_dv1k:
        auto_so = env['sale.order'].create({
            'partner_id': vip_cust.id,
            'client_order_ref': auto_ref,
            'note': 'Đơn hàng B2B kiểm thử Automation Rule #1 (giá trị >= 30 triệu VNĐ).',
            'order_line': [(0, 0, {'product_id': p_dv1k.id, 'product_uom_qty': 100, 'price_unit': 400000})],
        })
        auto_so.action_confirm()
        # Flush email queue immediately so Mailpit captures it right now!
        env['mail.mail'].sudo().search([('state', '=', 'outgoing')]).send()
        print(f'  Triggered Automation Rule #1 on {auto_so.name} (amount={auto_so.amount_total:,.0f} VND), activities={len(auto_so.activity_ids)}')
env.cr.commit()

print('=== [3/4] Creating 6 Saved Filters (Save Current Search - ir.filters) (T20) ===')
Filter = env['ir.filters'].sudo()
saved_filters = [
    {
        'name': 'Đơn hàng B2B Giá trị cao (>= 30 triệu)',
        'model_id': 'sale.order',
        'domain': "[('state', '=', 'sale'), ('amount_total', '>=', 30000000)]",
        'context': "{'group_by': ['partner_id']}",
        'is_default': False,
    },
    {
        'name': 'Đơn hàng Tháng 11/2026 (Nhóm theo Nhân viên)',
        'model_id': 'sale.order',
        'domain': "[('date_order', '>=', '2026-11-01'), ('date_order', '<', '2026-12-01')]",
        'context': "{'group_by': ['user_id']}",
        'is_default': False,
    },
    {
        'name': 'Khách hàng VIP & Đại lý B2B (90S Coffee)',
        'model_id': 'res.partner',
        'domain': "[('category_id.name', 'in', ['VIP', 'Đại lý'])]",
        'context': "{'group_by': ['city']}",
        'is_default': False,
    },
    {
        'name': 'Tồn kho thực tế theo Vị trí Kho 90S',
        'model_id': 'stock.quant',
        'domain': "[('location_id.usage', '=', 'internal'), ('quantity', '>', 0)]",
        'context': "{'group_by': ['location_id']}",
        'is_default': False,
    },
    {
        'name': 'Lệnh Sản xuất Đang triển khai (Chưa hoàn tất)',
        'model_id': 'mrp.production',
        'domain': "[('state', 'in', ['confirmed', 'progress'])]",
        'context': "{'group_by': ['product_id']}",
        'is_default': False,
    },
    {
        'name': 'Mẻ Rang Hạng Specialty (SCA >= 80)',
        'model_id': 'coffee90s.roast.batch',
        'domain': "[('quality_grade', '=', 'specialty')]",
        'context': "{'group_by': ['origin_region']}",
        'is_default': False,
    },
]
for sf in saved_filters:
    existing = Filter.search([('name', '=', sf['name']), ('model_id', '=', sf['model_id'])], limit=1)
    vals = {
        'name': sf['name'],
        'model_id': sf['model_id'],
        'domain': sf['domain'],
        'context': sf['context'],
        'user_id': False,  # Shared with all users
        'is_default': sf['is_default'],
        'active': True,
    }
    if existing:
        existing.write(vals)
    else:
        Filter.create(vals)
print(f'  Created/verified {len(saved_filters)} Saved Current Search filters.')
env.cr.commit()

print('=== [4/4] Live Pivot & Graph Analytics Summary ===')
print('Website published products:', env['product.template'].search_count([('website_published', '=', True)]))
print('Automation rules active:', env['base.automation'].search_count([('active', '=', True)]))
print('Saved filters (shared):', Filter.search_count([('user_id', '=', False)]))
