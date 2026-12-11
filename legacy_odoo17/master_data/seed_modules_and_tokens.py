# -*- coding: utf-8 -*-
"""
Seed sample Roast Batches + SCA Cupping Tests (T30) and API Tokens (T31) into Odoo 17 (90s_coffee).
Writes generated runtime demo tokens to /mnt/extra-addons/../.env.tokens (gitignored) for automated testing.
"""
import json
from datetime import timedelta
from odoo import fields

print('=== [1/3] Assigning Custom Module Security Groups to 4 Team Members ===')
grp_roast_mgr = env.ref('coffee90s_roast_traceability.group_roast_manager')
grp_roast_usr = env.ref('coffee90s_roast_traceability.group_roast_user')
grp_api_adm = env.ref('coffee90s_api_gateway.group_api_gateway_admin')
grp_api_usr = env.ref('coffee90s_api_gateway.group_api_gateway_user')

users = {
    'admin': env['res.users'].browse(2),
    'sales': env['res.users'].search([('login', '=', '24521222@gm.uit.edu.vn')], limit=1),
    'purchase': env['res.users'].search([('login', '=', '24520037@gm.uit.edu.vn')], limit=1),
    'warehouse': env['res.users'].search([('login', '=', '24520064@gm.uit.edu.vn')], limit=1),
    'mrp': env['res.users'].search([('login', '=', '24521818@gm.uit.edu.vn')], limit=1),
}
for key in ('admin', 'warehouse', 'mrp'):
    if users[key]:
        grp_roast_mgr.write({'users': [(4, users[key].id)]})
for key in ('sales', 'purchase'):
    if users[key]:
        grp_roast_usr.write({'users': [(4, users[key].id)]})
for key in ('admin', 'sales'):
    if users[key]:
        grp_api_adm.write({'users': [(4, users[key].id)]})
for key in ('purchase', 'warehouse', 'mrp'):
    if users[key]:
        grp_api_usr.write({'users': [(4, users[key].id)]})
env.cr.commit()

print('=== [2/3] Seeding Roast Batches & SCA Cupping Tests linked to 12 MOs ===')
Batch = env['coffee90s.roast.batch']
Cupping = env['coffee90s.cupping.test']
Profile = env['coffee90s.roast.profile']

v_pleiku = env['res.partner'].search([('name', 'ilike', 'Pleiku')], limit=1)
v_caudat = env['res.partner'].search([('name', 'ilike', 'Cầu Đất')], limit=1)
v_daklak = env['res.partner'].search([('name', 'ilike', 'Đắk Lắk')], limit=1)
oem_client = env['res.partner'].search([('name', 'ilike', 'Rừng Xanh')], limit=1)

mos = env['mrp.production'].search([('state', '=', 'done')], order='date_start asc, id asc')
sos = env['sale.order'].search([('state', '=', 'sale')], order='date_order asc, id asc')

for idx, mo in enumerate(mos, start=1):
    if Batch.search([('production_id', '=', mo.id)], limit=1):
        continue
    pname = (mo.product_id.name or '').lower()
    if 'arabica' in pname:
        prof = Profile.search([('code', '=', 'PROF-ARA-MED')], limit=1)
        region, vendor = 'caudat', v_caudat
        scores = (8.5, 8.5, 8.25, 8.5, 8.25, 8.5, 8.75, 8.75, 8.75, 8.5)
    elif 'đỉnh vị' in pname:
        prof = Profile.search([('code', '=', 'PROF-ESP-DV')], limit=1)
        region, vendor = 'caudat', v_caudat
        scores = (8.75, 8.75, 8.5, 8.25, 8.75, 8.5, 8.75, 8.75, 8.75, 8.75)
    elif 'robusta' in pname:
        prof = Profile.search([('code', '=', 'PROF-ROB-MD')], limit=1)
        region, vendor = 'pleiku', v_pleiku
        scores = (8.0, 8.0, 7.75, 7.5, 8.5, 8.0, 8.0, 8.25, 8.25, 8.0)
    else:
        prof = Profile.search([('code', '=', 'PROF-BLD-OMNI')], limit=1)
        region, vendor = 'blend_taynguyen', v_daklak
        scores = (8.25, 8.25, 8.0, 7.75, 8.5, 8.25, 8.25, 8.5, 8.5, 8.25)

    green_kg = sum(mv.product_uom_qty for mv in mo.move_raw_ids if (mv.product_id.default_code or '').startswith('NX-')) or 120.0
    # Typical loss ~16.5%, with batch #7 intentionally slightly higher (18.8%) to showcase loss monitoring
    loss_ratio = 0.188 if idx == 7 else (0.162 + (idx % 3) * 0.004)
    roasted_kg = round(green_kg * (1.0 - loss_ratio), 2)

    linked_so_ids = sos[(idx - 1) % len(sos)].ids if sos else []
    batch = Batch.create({
        'product_id': mo.product_id.id,
        'production_id': mo.id,
        'profile_id': prof.id,
        'origin_region': region,
        'vendor_id': vendor.id if vendor else False,
        'roaster_user_id': users['mrp'].id if users['mrp'] else users['admin'].id,
        'roast_date': mo.date_start or fields.Datetime.now(),
        'green_weight_kg': green_kg,
        'roasted_weight_kg': roasted_kg,
        'roast_temp_c': prof.target_temp_c + (2.5 if idx == 7 else 0.0),
        'roast_duration_min': prof.target_duration_min + (1.2 if idx == 7 else 0.0),
        'packed_units': int(mo.product_qty),
        'sale_order_ids': [(6, 0, linked_so_ids)],
        'notes': f'Mẻ rang chuẩn từ lệnh {mo.origin or mo.name}. ' + ('Lưu ý: Nhiệt độ cuối mẻ cao hơn chuẩn 2.5°C gây hao hụt nhẹ vượt 18.5%.' if idx == 7 else 'Đạt chuẩn Agtron màu rang & độ đồng đều hạt.'),
    })
    batch.action_start_roast()
    batch.action_submit_qc()

    Cupping.create({
        'batch_id': batch.id,
        'test_date': (mo.date_start or fields.Datetime.now()) + timedelta(hours=2),
        'tester_id': users['warehouse'].id if users['warehouse'] else users['admin'].id,
        'moisture_pct': 2.6 if idx != 7 else 2.1,
        'defect_count': 1 if idx != 7 else 2,
        'score_fragrance': scores[0],
        'score_flavor': scores[1],
        'score_aftertaste': scores[2],
        'score_acidity': scores[3],
        'score_body': scores[4],
        'score_balance': scores[5],
        'score_sweetness': scores[6],
        'score_uniformity': scores[7],
        'score_clean_cup': scores[8],
        'score_overall': scores[9],
        'tasting_notes': prof.tasting_notes,
    })
    batch.action_approve()

# Also add 1 OEM qc_pending batch for live workflow demo
if not Batch.search([('oem_partner_id', '!=', False)], limit=1):
    prof_oem = Profile.search([('code', '=', 'PROF-OEM-CUST')], limit=1)
    prod_dv = env['product.product'].search([('default_code', '=', 'CF-DV-1K')], limit=1)
    if prof_oem and prod_dv:
        b_oem = Batch.create({
            'product_id': prod_dv.id,
            'profile_id': prof_oem.id,
            'origin_region': 'blend_taynguyen',
            'vendor_id': v_caudat.id if v_caudat else False,
            'oem_partner_id': oem_client.id if oem_client else False,
            'roaster_user_id': users['mrp'].id if users['mrp'] else users['admin'].id,
            'green_weight_kg': 120.0,
            'roasted_weight_kg': 100.2,
            'roast_temp_c': 207.5,
            'roast_duration_min': 14.1,
            'packed_units': 100,
            'notes': 'Mẻ rang gia công OEM tháng 12 cho Thương hiệu Cà Phê Rừng Xanh — đang chờ QC Cupping phê duyệt.',
        })
        b_oem.action_start_roast()
        b_oem.action_submit_qc()

print(f'  Total Roast Batches: {Batch.search_count([])}, Cupping Tests: {Cupping.search_count([])}')
env.cr.commit()

print('=== [3/3] Creating & Issuing 4 Demo API Tokens (API Key, Read-Only, JWT, Revoked) ===')
Token = env['coffee90s.api.token'].sudo()
issued_secrets = {}

token_specs = [
    {
        'key': 'FULL_API_KEY',
        'name': '90S Master Integration (Full 14 Scopes - API Key)',
        'token_type': 'api_key',
        'rate_limit_per_min': 200,
        'scopes': {f: True for f in [
            'scope_product_read', 'scope_product_write',
            'scope_inventory_read', 'scope_inventory_write',
            'scope_sale_read', 'scope_sale_write',
            'scope_purchase_read', 'scope_purchase_write',
            'scope_mrp_read', 'scope_mrp_write',
            'scope_partner_read', 'scope_partner_write',
            'scope_roast_read', 'scope_roast_write',
        ]},
        'revoke': False,
    },
    {
        'key': 'READONLY_API_KEY',
        'name': 'AI Executive Assistant & BI (Read-Only Scopes)',
        'token_type': 'api_key',
        'rate_limit_per_min': 120,
        'scopes': {
            'scope_product_read': True, 'scope_product_write': False,
            'scope_inventory_read': True, 'scope_inventory_write': False,
            'scope_sale_read': True, 'scope_sale_write': False,
            'scope_purchase_read': True, 'scope_purchase_write': False,
            'scope_mrp_read': True, 'scope_mrp_write': False,
            'scope_partner_read': True, 'scope_partner_write': False,
            'scope_roast_read': True, 'scope_roast_write': False,
        },
        'revoke': False,
    },
    {
        'key': 'JWT_TOKEN',
        'name': 'Partner Portal & Mobile App (JWT HS256)',
        'token_type': 'jwt',
        'rate_limit_per_min': 100,
        'scopes': {
            'scope_product_read': True, 'scope_product_write': False,
            'scope_inventory_read': True, 'scope_inventory_write': False,
            'scope_sale_read': True, 'scope_sale_write': True,
            'scope_purchase_read': False, 'scope_purchase_write': False,
            'scope_mrp_read': True, 'scope_mrp_write': False,
            'scope_partner_read': True, 'scope_partner_write': False,
            'scope_roast_read': True, 'scope_roast_write': False,
        },
        'revoke': False,
    },
    {
        'key': 'REVOKED_KEY',
        'name': 'Legacy POS Client (Demo Revoked -> HTTP 401)',
        'token_type': 'api_key',
        'rate_limit_per_min': 60,
        'scopes': {'scope_product_read': True, 'scope_sale_read': True},
        'revoke': True,
    },
]

for spec in token_specs:
    rec = Token.search([('name', '=', spec['name'])], limit=1)
    vals = {
        'name': spec['name'],
        'user_id': users['admin'].id,
        'token_type': spec['token_type'],
        'rate_limit_per_min': spec['rate_limit_per_min'],
        'expires_at': fields.Datetime.now() + timedelta(days=90),
        **spec['scopes'],
    }
    if not rec:
        rec = Token.create(vals)
    else:
        rec.write(vals)
    # Generate fresh token so we capture plaintext for automated test suite
    res = rec.action_generate_token()
    wiz = env['coffee90s.api.token.wizard'].browse(res['res_id'])
    raw_val = wiz.plain_token
    if spec['revoke']:
        rec.write({'revoke_reason': 'Demo thu hồi token kiểm thử HTTP 401 TOKEN_REVOKED'})
        rec.action_revoke()
    issued_secrets[spec['key']] = raw_val
    print(f"  Issued {spec['key']} -> prefix={rec.token_prefix} state={rec.state}")

env.cr.commit()

# Output JSON markers so outer runner can capture tokens cleanly into local .env.tokens
print('===TOKENS_JSON_START===')
print(json.dumps(issued_secrets, ensure_ascii=False))
print('===TOKENS_JSON_END===')
