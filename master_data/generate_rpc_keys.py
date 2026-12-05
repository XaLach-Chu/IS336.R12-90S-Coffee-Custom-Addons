# -*- coding: utf-8 -*-
"""Generate official Odoo 17 RPC API Keys (res.users.apikeys) for Admin and 4 department users."""
import json

user_specs = [
    ('ADMIN', 'lephongnha269@gmail.com'),
    ('SALES', '24521222@gm.uit.edu.vn'),
    ('PURCHASE', '24520037@gm.uit.edu.vn'),
    ('WAREHOUSE', '24520064@gm.uit.edu.vn'),
    ('MRP', '24521818@gm.uit.edu.vn'),
]

keys = {}
for role, login in user_specs:
    u = env['res.users'].search([('login', '=', login)], limit=1)
    if not u:
        continue
    # Remove old test key with same name to stay clean
    env['res.users.apikeys'].sudo().search([('user_id', '=', u.id), ('name', '=', 'IS336-RPC-Demo')]).unlink()
    raw_key = env['res.users.apikeys'].with_user(u)._generate(scope='rpc', name='IS336-RPC-Demo')
    keys[role] = {'uid': u.id, 'login': u.login, 'api_key': raw_key}

env.cr.commit()
print('===RPC_KEYS_START===')
print(json.dumps(keys, ensure_ascii=False))
print('===RPC_KEYS_END===')
