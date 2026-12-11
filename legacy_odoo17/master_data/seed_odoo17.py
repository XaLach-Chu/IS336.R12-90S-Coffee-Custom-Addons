# -*- coding: utf-8 -*-
"""
90S Coffee — Odoo 17 Standardization & Transaction Seed Script (Idempotent)
Run inside Docker container:
    docker exec -i 90s-coffee-odoo odoo shell -d 90s_coffee --no-http < master_data/seed_odoo17.py
"""
import base64
import csv
import io
import logging
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

_logger = logging.getLogger('coffee90s.seed')


def _make_brand_image(title, subtitle='', bg=(62, 39, 35), accent=(212, 163, 115), size=(512, 512)):
    """Generate a clean branded PNG image (base64 encoded) using Pillow."""
    img = Image.new('RGB', size, bg)
    draw = ImageDraw.Draw(img)
    w, h = size

    # Outer & inner border frame
    draw.rectangle([16, 16, w - 16, h - 16], outline=accent, width=6)
    draw.rectangle([28, 28, w - 28, h - 28], outline=(141, 110, 99), width=2)

    # Stylized coffee bean / emblem circle
    cx, cy = w // 2, int(h * 0.34)
    r = int(min(w, h) * 0.16)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent)
    draw.ellipse([cx - int(r * 0.72), cy - int(r * 0.72), cx + int(r * 0.72), cy + int(r * 0.72)], fill=bg)
    draw.arc([cx - int(r * 0.4), cy - int(r * 0.55), cx + int(r * 0.4), cy + int(r * 0.55)], 60, 240, fill=accent, width=5)

    # Load font fallback
    font_lg = ImageFont.load_default()
    font_sm = ImageFont.load_default()
    for fpath in [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ]:
        try:
            font_lg = ImageFont.truetype(fpath, 34 if w >= 500 else 22)
            font_sm = ImageFont.truetype(fpath, 20 if w >= 500 else 14)
            break
        except Exception:
            pass

    # Title wrapped into lines if needed
    lines = title.split('\n')
    y_cursor = int(h * 0.58)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font_lg)
        tw = bbox[2] - bbox[0]
        draw.text(((w - tw) // 2, y_cursor), line, fill=(255, 248, 240), font=font_lg)
        y_cursor += (bbox[3] - bbox[1]) + 10

    if subtitle:
        bbox2 = draw.textbbox((0, 0), subtitle, font=font_sm)
        tw2 = bbox2[2] - bbox2[0]
        draw.text(((w - tw2) // 2, y_cursor + 8), subtitle, fill=accent, font=font_sm)

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('ascii')


def _read_csv(path):
    with open(path, 'r', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


print('=== [1/9] Consolidating Company 1 -> 90S Coffee & Branding ===')
company = env['res.company'].browse(1)
vn = env['res.country'].search([('code', '=', 'VN')], limit=1)
vnd = env['res.currency'].search([('name', '=', 'VND')], limit=1)

logo_b64 = _make_brand_image('90S COFFEE', 'COFFEE FOR ALL', bg=(58, 35, 28), accent=(214, 161, 92), size=(512, 260))
avatar_b64 = _make_brand_image('LE PHONG NHA', 'ADMIN - 90S ERP', bg=(43, 58, 85), accent=(229, 178, 93), size=(360, 360))

layout = env.ref('web.external_layout_striped', raise_if_not_found=False) or env.ref('web.external_layout_standard', raise_if_not_found=False)

company_vals = {
    'name': 'Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S (90S Coffee)',
    'street': '585/12/18 Quốc Lộ 13, Phường Hiệp Bình',
    'city': 'TP. Thủ Đức, TP. Hồ Chí Minh',
    'country_id': vn.id if vn else False,
    'phone': '1800 888 906',
    'email': 'info@90scoffee.vn',
    'website': 'https://90scoffee.vn',
    'vat': '0314796537',
    'logo': logo_b64,
    'primary_color': '#4E342E',
    'secondary_color': '#C68B59',
    'report_header': '90S COFFEE — Coffee for All | 100% Cà phê rang mộc nguyên chất',
    'report_footer': 'MST: 0314796537 | 585/12/18 QL13, TP. Thủ Đức, TP.HCM | Hotline: 1800 888 906 | https://90scoffee.vn',
}
if vnd:
    company_vals['currency_id'] = vnd.id
if layout:
    company_vals['external_report_layout_id'] = layout.id
company.write(company_vals)

# Set Admin user avatar & info
admin_user = env['res.users'].browse(2)
if admin_user.exists():
    admin_user.write({
        'name': 'Lê Phong Nhã (Admin)',
        'image_1920': avatar_b64,
        'company_id': company.id,
        'company_ids': [(6, 0, [company.id])],
    })

# Ensure all internal users point exclusively to company 1
all_internal = env['res.users'].search([('share', '=', False)])
for u in all_internal:
    if company.id not in u.company_ids.ids or len(u.company_ids) > 1 or u.company_id.id != company.id:
        u.write({'company_id': company.id, 'company_ids': [(6, 0, [company.id])]})

# Archive duplicate companies (id != 1)
extra_companies = env['res.company'].search([('id', '!=', company.id)])
for ec in extra_companies:
    # Archive warehouses & pricelists belonging to extra company
    env['stock.warehouse'].search([('company_id', '=', ec.id)]).write({'active': False})
    env['product.pricelist'].search([('company_id', '=', ec.id)]).write({'active': False})
    ec.write({'active': False})
    print(f'  Archived duplicate company id={ec.id}: {ec.name}')

# Rename main warehouse cleanly
wh1 = env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)
if wh1:
    wh1.write({'name': 'Kho 90S Coffee'})
    print(f'  Main warehouse: id={wh1.id}, name={wh1.name}, code={wh1.code}, stock_loc={wh1.lot_stock_id.complete_name}')

# Archive duplicate default pricelist if any
extra_pls = env['product.pricelist'].search([('name', 'ilike', 'Default VND pricelist'), ('id', '!=', 1)])
if extra_pls:
    extra_pls.write({'active': False})

env.cr.commit()

print('=== [2/9] Activating Bilingual Vietnamese (vi_VN) + English (en_US) ===')
vi_lang = env['res.lang'].with_context(active_test=False).search([('code', '=', 'vi_VN')], limit=1)
if vi_lang and not vi_lang.active:
    wiz = env['base.language.install'].create({'lang_ids': [(6, 0, [vi_lang.id])]})
    wiz.lang_install()
    print('  Installed & activated vi_VN!')
else:
    print('  vi_VN already active.')
env.cr.commit()

print('=== [3/9] Cleaning Duplicate Partners, Employees & Updating Realistic Addresses ===')
# Update vendors and customers from standardized CSVs
for csv_path in ['/mnt/master_data/04_vendors.csv', '/mnt/master_data/07_customers.csv']:
    for row in _read_csv(csv_path):
        p = env['res.partner'].search([('name', '=', row['Name'])], limit=1)
        if p:
            vals = {
                'street': row['Street'],
                'city': row['City'],
                'phone': row['Phone'],
                'email': row['Email'],
                'vat': row['Tax ID'] or False,
            }
            if vn:
                vals['country_id'] = vn.id
            if 'Pricelist' in row and row['Pricelist']:
                pl = env['product.pricelist'].search([('name', '=', row['Pricelist']), ('active', '=', True)], limit=1)
                if pl:
                    vals['property_product_pricelist'] = pl.id
            p.write(vals)

# Archive orphan duplicate partners matching internal user names
user_partner_ids = set(env['res.users'].with_context(active_test=False).search([]).mapped('partner_id').ids)
for u in env['res.users'].search([('share', '=', False), ('id', '!=', 2)]):
    dups = env['res.partner'].search([('name', '=', u.name), ('id', 'not in', list(user_partner_ids))])
    if dups:
        dups.write({'active': False})
        print(f'  Archived duplicate partner(s) for {u.name}: {dups.ids}')

# Clean hr.employee: ensure department users are cleanly linked & no exact duplicates
dept_map = {
    'Ban Giám đốc': 'Ban Giám đốc',
    'Kinh doanh': 'Kinh doanh',
    'Mua hàng': 'Mua hàng',
    'Kho': 'Kho',
    'Sản xuất': 'Sản xuất',
}
# Remove old dummy employees if user-mapped employees exist, or keep clean 5 team employees matching 09_employees.csv
emp_rows = _read_csv('/mnt/master_data/09_employees.csv')
expected_emp_names = [r['Employee Name'] for r in emp_rows]
# Archive/remove old unrelated dummy employees so hr.employee aligns cleanly with 09_employees.csv
old_dummy_names = [
    'Nguyễn Hoàng Long', 'Trần Thị Mai', 'Phạm Quốc Huy',
    'Lê Thanh Tùng', 'Võ Minh Khoa', 'Đặng Văn Hải', 'Huỳnh Ngọc Anh',
    'Purchase Management (Châu Gia An)', 'Manufacturing Management (Nguyễn Thụy Vân Trang)',
    'Sales Department (Lê Phong Nhã)', 'Warehouse Management (Nguyễn Phước An)',
]
old_emps = env['hr.employee'].with_context(active_test=False).search([('name', 'in', old_dummy_names)])
if old_emps:
    old_emps.write({'active': False, 'user_id': False})
    print(f'  Archived {len(old_emps)} redundant employee records.')

for r in emp_rows:
    dept = env['hr.department'].search([('name', '=', r['Department'])], limit=1)
    if not dept:
        dept = env['hr.department'].create({'name': r['Department']})
    user_rec = env['res.users'].search([('email', '=', r['Work Email'])], limit=1)
    if not user_rec and 'Nhã' in r['Employee Name'] and 'Sales' not in r['Employee Name']:
        user_rec = admin_user
    emp = env['hr.employee'].with_context(active_test=False).search([('name', '=', r['Employee Name'])], limit=1)
    vals = {
        'name': r['Employee Name'],
        'job_title': r['Job Position'],
        'department_id': dept.id,
        'work_email': r['Work Email'],
        'company_id': company.id,
        'active': True,
    }
    if user_rec and not env['hr.employee'].with_context(active_test=False).search([('user_id', '=', user_rec.id), ('id', '!=', emp.id if emp else 0)]):
        vals['user_id'] = user_rec.id
    if emp:
        emp.write(vals)
    else:
        env['hr.employee'].create(vals)
# Archive default Administrator employee if redundant
adm_emp = env['hr.employee'].with_context(active_test=False).search([('name', '=', 'Administrator')])
if adm_emp:
    adm_emp.write({'active': False, 'user_id': False})
env.cr.commit()

print('=== [4/9] Configuring Outgoing Mail Server (Mailpit SMTP) ===')
mail_srv = env['ir.mail_server'].search([('smtp_host', '=', 'mailpit')], limit=1)
mail_vals = {
    'name': '90S Coffee Outgoing SMTP (Mailpit Local)',
    'smtp_host': 'mailpit',
    'smtp_port': 1025,
    'smtp_encryption': 'none',
    'sequence': 10,
    'active': True,
}
if mail_srv:
    mail_srv.write(mail_vals)
else:
    mail_srv = env['ir.mail_server'].create(mail_vals)
env['ir.config_parameter'].sudo().set_param('mail.catchall.domain', '90scoffee.vn')
env['ir.config_parameter'].sudo().set_param('mail.default.from', 'info@90scoffee.vn')
env.cr.commit()

print('=== [5/9] Enhancing Products with Branded Images & eCommerce Publishing ===')
color_palettes = {
    'CF-ROB': ((78, 52, 46), (215, 168, 110)),
    'CF-ARA': ((46, 79, 79), (203, 228, 222)),
    'CF-DV': ((92, 44, 34), (242, 193, 78)),
    'CF-DM2': ((61, 43, 86), (216, 180, 226)),
    'CF-BQ3': ((39, 55, 77), (221, 230, 237)),
    'QT-LY': ((35, 78, 82), (178, 245, 234)),
    'DV-': ((62, 50, 50), (168, 124, 124)),
}
for pt in env['product.template'].search([]):
    code = pt.default_code or ''
    if pt.sale_ok:
        bg, acc = (62, 39, 35), (212, 163, 115)
        for pref, pal in color_palettes.items():
            if code.startswith(pref):
                bg, acc = pal
                break
        if not pt.image_1920:
            short_title = pt.name.replace('Cà phê ', '90S COFFEE\n').replace('Dịch vụ ', '90S OEM\n').replace('Thiết kế bao bì - ', 'PACKAGING\n')
            pt.image_1920 = _make_brand_image(short_title, code or '90S COFFEE', bg=bg, accent=acc, size=(512, 512))
        if hasattr(pt, 'website_published'):
            pt.website_published = True
        if not pt.description_sale:
            pt.description_sale = (
                f'{pt.name} ({code}) — Sản phẩm chính hãng 90S Coffee, 100% rang mộc nguyên chất tại xưởng Gò Dưa, TP. Thủ Đức. '
                f'Phù hợp pha máy Espresso, pha phin truyền thống và cung ứng sỉ B2B/OEM.'
            )
env.cr.commit()

print('=== [6/9] Applying Opening Stock (20 Quant Lines) ===')
quants_to_apply = env['stock.quant'].sudo().search([('inventory_quantity', '>', 0), ('quantity', '=', 0)])
if quants_to_apply:
    quants_to_apply.write({'inventory_quantity_set': True})
    quants_to_apply.with_context(inventory_name='Tồn kho đầu kỳ 01/07/2026 - 90S Coffee').action_apply_inventory()
    print(f'  Applied {len(quants_to_apply)} opening stock lines!')
else:
    pos_q = env['stock.quant'].sudo().search_count([('location_id.usage', '=', 'internal'), ('quantity', '>', 0)])
    print(f'  Opening stock check: {pos_q} internal quants already have positive quantity.')
env.cr.commit()

print('=== [7/9] Deduplicating & Completing 10 Purchase Orders (PO -> Receipt -> Vendor Bill -> Payment) ===')
# Deduplicate identical draft POs
all_pos = env['purchase.order'].search([], order='id asc')
seen_po_keys = set()
dup_po_ids = []
for po in all_pos:
    key = (po.partner_id.id, str(po.date_order)[:10], round(po.amount_untaxed, 0))
    if key in seen_po_keys and po.state in ('draft', 'cancel'):
        dup_po_ids.append(po.id)
    else:
        seen_po_keys.add(key)
if dup_po_ids:
    dup_recs = env['purchase.order'].browse(dup_po_ids)
    dup_recs.filtered(lambda r: r.state != 'cancel').button_cancel()
    dup_recs.unlink()
    print(f'  Removed {len(dup_po_ids)} duplicate draft POs.')

loc_nx = env['stock.location'].search([('complete_name', 'ilike', 'Kho Nhân xanh')], limit=1)
loc_bb = env['stock.location'].search([('complete_name', 'ilike', 'Kho Bao bì')], limit=1)
loc_tp = env['stock.location'].search([('complete_name', 'ilike', 'Kho Thành phẩm')], limit=1)
loc_stock = wh1.lot_stock_id

purchase_user = env['res.users'].search([('login', '=', '24520037@gm.uit.edu.vn')], limit=1)
sales_user = env['res.users'].search([('login', '=', '24521222@gm.uit.edu.vn')], limit=1)
mrp_user = env['res.users'].search([('login', '=', '24521818@gm.uit.edu.vn')], limit=1)

bank_journal = env['account.journal'].search([('type', '=', 'bank'), ('company_id', '=', company.id)], limit=1)

pos = env['purchase.order'].search([], order='date_order asc, id asc')
for idx, po in enumerate(pos, start=1):
    orig_date = po.date_order
    if purchase_user and po.user_id.id != purchase_user.id:
        po.user_id = purchase_user.id
    if po.state in ('draft', 'sent'):
        po.button_confirm()
        if orig_date:
            env.cr.execute("UPDATE purchase_order SET date_order=%s, date_approve=%s WHERE id=%s", (orig_date, orig_date, po.id))
            po.invalidate_recordset()
    # Validate incoming receipts into correct sub-location (Kho Nhân xanh / Kho Bao bì)
    for picking in po.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):
        for mv in picking.move_ids:
            code = mv.product_id.default_code or ''
            target_loc = loc_nx if code.startswith('NX-') else (loc_bb if code.startswith(('BB-', 'QT-')) else loc_stock)
            if target_loc:
                mv.location_dest_id = target_loc.id
                mv.move_line_ids.write({'location_dest_id': target_loc.id})
            mv.quantity = mv.product_uom_qty
        res = picking.with_context(skip_backorder=True, cancel_backorder=False).button_validate()
        if isinstance(res, dict) and res.get('res_model') == 'stock.immediate.transfer':
            env['stock.immediate.transfer'].browse(res['res_id']).process()
    # Create & post vendor bill
    if not po.invoice_ids:
        po.action_create_invoice()
    for bill in po.invoice_ids:
        if bill.state == 'draft':
            bill.write({
                'invoice_date': orig_date.date() if orig_date else datetime.today().date(),
                'ref': f'HD-NCC-{po.name}',
            })
            bill.action_post()
        # Pay first 8 of 10 vendor bills
        if idx <= 8 and bill.payment_state == 'not_paid' and bank_journal:
            pmt_wiz = env['account.payment.register'].with_context(
                active_model='account.move', active_ids=bill.ids
            ).create({
                'journal_id': bank_journal.id,
                'payment_date': orig_date.date() if orig_date else datetime.today().date(),
            })
            pmt_wiz.action_create_payments()
print(f'  Processed {len(pos)} Purchase Orders (Confirmed, Received, Billed, 8/10 Paid).')
env.cr.commit()

print('=== [8/9] Creating & Executing 12 Manufacturing Orders + 1 Active Demo MO ===')
mo_rows = _read_csv('/mnt/master_data/14_manufacturing_orders.csv')
for row in mo_rows:
    existing = env['mrp.production'].search([('origin', '=', row['Origin'])], limit=1)
    if existing:
        mo = existing
    else:
        prod = env['product.product'].search([('name', '=', row['Product'])], limit=1)
        bom = env['mrp.bom'].search([('code', '=', row['BoM Reference'])], limit=1) or env['mrp.bom'].search([('product_tmpl_id', '=', prod.product_tmpl_id.id)], limit=1)
        if not prod or not bom:
            print(f"  WARN: Missing product/bom for {row['Origin']}: {row['Product']}")
            continue
        mo = env['mrp.production'].create({
            'product_id': prod.id,
            'product_qty': float(row['Quantity']),
            'product_uom_id': prod.uom_id.id,
            'bom_id': bom.id,
            'origin': row['Origin'],
            'date_start': row['Scheduled Date'],
            'location_src_id': loc_stock.id,
            'location_dest_id': loc_tp.id if loc_tp else loc_stock.id,
            'user_id': mrp_user.id if mrp_user else admin_user.id,
        })
    if mo.state == 'draft':
        mo.action_confirm()
    if mo.state in ('confirmed', 'progress', 'to_close'):
        # Assign components from sub-locations automatically
        mo.action_assign()
        for mv in mo.move_raw_ids:
            if mv.quantity < mv.product_uom_qty:
                mv.quantity = mv.product_uom_qty
        for wo in mo.workorder_ids:
            if wo.state not in ('done', 'cancel'):
                wo.qty_produced = mo.product_qty
                wo.button_finish()
        mo.qty_producing = mo.product_qty
        mo.with_context(skip_consumption=True).button_mark_done()
        # Preserve scheduled date for reporting
        env.cr.execute("UPDATE mrp_production SET date_start=%s, date_finished=%s WHERE id=%s", (row['Scheduled Date'], row['Scheduled Date'], mo.id))
        mo.invalidate_recordset()

# Create 1 active December MO for live filter / WIP demo
active_origin = 'MO-2612001'
if not env['mrp.production'].search([('origin', '=', active_origin)]):
    prod_demo = env['product.product'].search([('default_code', '=', 'CF-DV-250')], limit=1)
    bom_demo = env['mrp.bom'].search([('code', '=', 'BOM-CF-DV-250')], limit=1)
    if prod_demo and bom_demo:
        mo_active = env['mrp.production'].create({
            'product_id': prod_demo.id,
            'product_qty': 200.0,
            'product_uom_id': prod_demo.uom_id.id,
            'bom_id': bom_demo.id,
            'origin': active_origin,
            'date_start': '2026-12-05 08:30:00',
            'location_src_id': loc_stock.id,
            'location_dest_id': loc_tp.id if loc_tp else loc_stock.id,
            'user_id': mrp_user.id if mrp_user else admin_user.id,
        })
        mo_active.action_confirm()
        mo_active.action_assign()
print(f"  Total Manufacturing Orders: {env['mrp.production'].search_count([])}")
env.cr.commit()

print('=== [9/9] Confirming & Completing 22 Sales Orders (SO -> Delivery -> Invoice -> Payment) ===')
sos = env['sale.order'].search([], order='date_order asc, id asc')
for idx, so in enumerate(sos, start=1):
    orig_date = so.date_order
    # Alternate salesperson between Sales Dept and Admin so Pivot-by-Salesperson has rich comparison
    target_user = sales_user if (sales_user and idx % 3 != 0) else admin_user
    if target_user and so.user_id.id != target_user.id:
        so.user_id = target_user.id
    if so.partner_id.property_product_pricelist and so.pricelist_id.id != so.partner_id.property_product_pricelist.id:
        so.pricelist_id = so.partner_id.property_product_pricelist.id
    if so.state in ('draft', 'sent'):
        so.action_confirm()
        if orig_date:
            env.cr.execute("UPDATE sale_order SET date_order=%s WHERE id=%s", (orig_date, so.id))
            so.invalidate_recordset()
    # Validate outgoing deliveries
    for picking in so.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):
        picking.action_assign()
        for mv in picking.move_ids:
            if mv.quantity < mv.product_uom_qty:
                mv.quantity = mv.product_uom_qty
        res = picking.with_context(skip_backorder=True, cancel_backorder=False).button_validate()
        if isinstance(res, dict) and res.get('res_model') == 'stock.immediate.transfer':
            env['stock.immediate.transfer'].browse(res['res_id']).process()
    # Create & post customer invoices
    if not so.invoice_ids:
        so._create_invoices()
    for inv in so.invoice_ids:
        if inv.state == 'draft':
            inv.write({'invoice_date': orig_date.date() if orig_date else datetime.today().date()})
            inv.action_post()
        # Pay 19 of 22 invoices fully, 1 partially paid (#20), 2 unpaid (#21, #22)
        if inv.payment_state == 'not_paid' and bank_journal:
            if idx <= 19:
                pmt_wiz = env['account.payment.register'].with_context(
                    active_model='account.move', active_ids=inv.ids
                ).create({
                    'journal_id': bank_journal.id,
                    'payment_date': orig_date.date() if orig_date else datetime.today().date(),
                })
                pmt_wiz.action_create_payments()
            elif idx == 20:
                pmt_wiz = env['account.payment.register'].with_context(
                    active_model='account.move', active_ids=inv.ids
                ).create({
                    'journal_id': bank_journal.id,
                    'amount': round(inv.amount_residual * 0.5, 0),
                    'payment_date': orig_date.date() if orig_date else datetime.today().date(),
                })
                pmt_wiz.action_create_payments()

env.cr.commit()
print('=== SEED & STANDARDIZATION COMPLETE ===')
print('Companies active:', env['res.company'].search_count([]))
print('Active Languages:', env['res.lang'].search([]).mapped('code'))
print('PO count / states:', env['purchase.order'].search_count([]), env['purchase.order'].search([]).mapped('state'))
print('MO count / states:', env['mrp.production'].search_count([]), set(env['mrp.production'].search([]).mapped('state')))
print('SO count / states:', env['sale.order'].search_count([]), set(env['sale.order'].search([]).mapped('state')))
print('Positive stock quant lines:', env['stock.quant'].search_count([('location_id.usage', '=', 'internal'), ('quantity', '>', 0)]))
