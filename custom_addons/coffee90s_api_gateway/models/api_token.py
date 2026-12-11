# -*- coding: utf-8 -*-
import base64
import hashlib
import hmac
import json
import secrets
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


SCOPE_FIELD_MAP = {
    'product:read': 'scope_product_read',
    'product:write': 'scope_product_write',
    'inventory:read': 'scope_inventory_read',
    'inventory:write': 'scope_inventory_write',
    'sale:read': 'scope_sale_read',
    'sale:write': 'scope_sale_write',
    'purchase:read': 'scope_purchase_read',
    'purchase:write': 'scope_purchase_write',
    'mrp:read': 'scope_mrp_read',
    'mrp:write': 'scope_mrp_write',
    'partner:read': 'scope_partner_read',
    'partner:write': 'scope_partner_write',
    'roast:read': 'scope_roast_read',
    'roast:write': 'scope_roast_write',
}


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _b64url_decode(segment: str) -> bytes:
    padding = '=' * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


class Coffee90sApiToken(models.Model):
    _name = 'coffee90s.api.token'
    _description = '90S Coffee API Token & RBAC Scope'
    _order = 'create_date desc, id desc'

    name = fields.Char(
        string='Tên Token / Hệ thống tích hợp',
        required=True,
        help='Ví dụ: Website 90scoffee.vn, AI Executive Assistant, Google Sheets Sync, VietQR Gateway...',
    )
    user_id = fields.Many2one(
        'res.users',
        string='Tài khoản thực thi (Odoo User)',
        required=True,
        default=lambda self: self.env.user,
        help='Mọi thao tác ORM qua token này sẽ chạy dưới ngữ cảnh tài khoản này.',
    )
    token_type = fields.Selection(
        [
            ('api_key', 'API Key (90s_live_...)'),
            ('jwt', 'JWT Token (HS256 Signed)'),
        ],
        string='Loại Token',
        required=True,
        default='api_key',
    )
    token_prefix = fields.Char(
        string='Định danh Token (Masked)',
        readonly=True,
        copy=False,
        index=True,
        help='Chỉ hiển thị phần đầu của token để nhận diện; giá trị thật được băm SHA-256.',
    )
    token_hash = fields.Char(
        string='Token Hash (SHA-256)',
        readonly=True,
        copy=False,
        index=True,
        groups='coffee90s_api_gateway.group_api_gateway_admin',
        help='Mã băm SHA-256 của token gốc. Không bao giờ lưu plaintext trong CSDL.',
    )
    jwt_jti = fields.Char(string='JWT ID (jti)', readonly=True, copy=False)
    state = fields.Selection(
        [
            ('draft', 'Nháp (Chưa phát hành)'),
            ('active', 'Đang hoạt động'),
            ('expired', 'Hết hạn'),
            ('revoked', 'Đã thu hồi'),
        ],
        string='Trạng thái',
        default='draft',
        required=True,
        readonly=True,
        copy=False,
        index=True,
    )
    issued_at = fields.Datetime(string='Thời điểm cấp phát', readonly=True, copy=False)
    expires_at = fields.Datetime(
        string='Thời điểm hết hạn',
        default=lambda self: fields.Datetime.now() + timedelta(days=30),
        required=True,
    )
    revoked_at = fields.Datetime(string='Thời điểm thu hồi', readonly=True, copy=False)
    revoke_reason = fields.Char(string='Lý do thu hồi', copy=False)
    last_used_at = fields.Datetime(string='Lần gọi gần nhất', readonly=True, copy=False)
    usage_count = fields.Integer(string='Tổng lượt gọi', default=0, readonly=True, copy=False)

    rate_limit_per_min = fields.Integer(
        string='Giới hạn gọi / phút (Rate Limit)',
        default=60,
        help='Đặt 0 để không giới hạn. Vượt ngưỡng sẽ trả HTTP 429 Too Many Requests.',
    )
    allowed_ips = fields.Char(
        string='IP được phép (Whitelist)',
        help='Danh sách IP cách nhau bằng dấu phẩy (VD: 127.0.0.1, 172.18.0.1). Để trống = cho phép mọi IP.',
    )
    notes = fields.Text(string='Ghi chú triển khai')

    # --- Ma trận phân quyền 14 RBAC / Scopes chi tiết ---
    scope_product_read = fields.Boolean(string='Products: Read (Xem SP & giá)', default=True)
    scope_product_write = fields.Boolean(string='Products: Write (Tạo/Sửa SP)', default=False)

    scope_inventory_read = fields.Boolean(string='Inventory: Read (Tra cứu tồn kho)', default=True)
    scope_inventory_write = fields.Boolean(string='Inventory: Write (Điều chuyển/Kho)', default=False)

    scope_sale_read = fields.Boolean(string='Sales: Read (Xem Báo giá/Đơn hàng)', default=True)
    scope_sale_write = fields.Boolean(string='Sales: Write (Tạo/Xác nhận ĐH & Webhook TT)', default=False)

    scope_purchase_read = fields.Boolean(string='Purchase: Read (Xem RFQ/PO)', default=False)
    scope_purchase_write = fields.Boolean(string='Purchase: Write (Tạo/Xác nhận PO)', default=False)

    scope_mrp_read = fields.Boolean(string='Manufacturing: Read (Xem tiến độ SX)', default=False)
    scope_mrp_write = fields.Boolean(string='Manufacturing: Write (Tạo Lệnh SX)', default=False)

    scope_partner_read = fields.Boolean(string='Partners: Read (Xem Khách hàng/NCC)', default=True)
    scope_partner_write = fields.Boolean(string='Partners: Write (Tạo Khách hàng/NCC)', default=False)

    scope_roast_read = fields.Boolean(string='Roast & QC: Read (Xem Mẻ rang & Cupping)', default=True)
    scope_roast_write = fields.Boolean(string='Roast & QC: Write (Tạo Mẻ rang)', default=False)

    scopes_summary = fields.Char(string='Phạm vi quyền (Scopes)', compute='_compute_scopes_summary', store=False)
    log_ids = fields.One2many('coffee90s.api.log', 'token_id', string='Nhật ký truy cập')
    log_count = fields.Integer(string='Số lượt ghi log', compute='_compute_log_count')

    @api.depends(*SCOPE_FIELD_MAP.values())
    def _compute_scopes_summary(self):
        for rec in self:
            active_scopes = rec.get_active_scopes()
            rec.scopes_summary = ', '.join(active_scopes) if active_scopes else 'Không có quyền'

    def _compute_log_count(self):
        log_model = self.env['coffee90s.api.log'].sudo()
        for rec in self:
            rec.log_count = log_model.search_count([('token_id', '=', rec.id)])

    @api.constrains('rate_limit_per_min')
    def _check_rate_limit(self):
        for rec in self:
            if rec.rate_limit_per_min < 0:
                raise ValidationError(_('Giới hạn gọi / phút không được là số âm.'))

    def get_active_scopes(self):
        self.ensure_one()
        return [
            scope_name
            for scope_name, field_name in SCOPE_FIELD_MAP.items()
            if getattr(self, field_name)
        ]

    def has_scope(self, required_scope: str) -> bool:
        self.ensure_one()
        if not required_scope:
            return True
        field_name = SCOPE_FIELD_MAP.get(required_scope)
        if not field_name:
            return False
        return bool(getattr(self, field_name))

    @api.model
    def _get_jwt_secret(self) -> str:
        param = self.env['ir.config_parameter'].sudo()
        secret = param.get_param('coffee90s_api_gateway.jwt_secret')
        if not secret:
            secret = secrets.token_hex(32)
            param.set_param('coffee90s_api_gateway.jwt_secret', secret)
        return secret

    @api.model
    def _hash_token(self, raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode('utf-8')).hexdigest()

    def _generate_raw_token(self):
        self.ensure_one()
        now_dt = fields.Datetime.now()
        exp_dt = self.expires_at or (now_dt + timedelta(days=30))
        if exp_dt <= now_dt:
            exp_dt = now_dt + timedelta(days=30)
            self.expires_at = exp_dt

        if self.token_type == 'jwt':
            jti = secrets.token_hex(12)
            header = {'alg': 'HS256', 'typ': 'JWT'}
            payload = {
                'iss': '90scoffee-odoo17-erp',
                'sub': f'token:{self.id}',
                'jti': jti,
                'uid': self.user_id.id,
                'name': self.name,
                'scopes': self.get_active_scopes(),
                'iat': int(now_dt.timestamp()),
                'exp': int(exp_dt.timestamp()),
            }
            h_b64 = _b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))
            p_b64 = _b64url_encode(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
            signing_input = f'{h_b64}.{p_b64}'.encode('ascii')
            secret = self._get_jwt_secret().encode('utf-8')
            sig = hmac.new(secret, signing_input, hashlib.sha256).digest()
            raw_token = f'{h_b64}.{p_b64}.{_b64url_encode(sig)}'
            prefix = f'jwt_{jti[:10]}...'
            return raw_token, prefix, jti

        raw_token = f'90s_live_{secrets.token_urlsafe(32)}'
        prefix = f'{raw_token[:16]}...'
        return raw_token, prefix, False

    def _verify_jwt_signature_and_exp(self, raw_token: str):
        parts = raw_token.split('.')
        if len(parts) != 3:
            return None, 'Token JWT không đúng định dạng 3 phần (header.payload.signature).'
        h_b64, p_b64, sig_b64 = parts
        try:
            signing_input = f'{h_b64}.{p_b64}'.encode('ascii')
            secret = self._get_jwt_secret().encode('utf-8')
            expected_sig = _b64url_encode(hmac.new(secret, signing_input, hashlib.sha256).digest())
            if not hmac.compare_digest(expected_sig, sig_b64):
                return None, 'Chữ ký JWT không hợp lệ (Invalid JWT Signature).'
            payload = json.loads(_b64url_decode(p_b64).decode('utf-8'))
        except Exception:
            return None, 'Không thể giải mã nội dung JWT.'

        exp_ts = payload.get('exp')
        if exp_ts and int(fields.Datetime.now().timestamp()) > int(exp_ts):
            return None, 'JWT Token đã hết hạn (Token Expired).'
        return payload, None

    def action_generate_token(self):
        self.ensure_one()
        raw_token, prefix, jti = self._generate_raw_token()
        self.sudo().write({
            'token_prefix': prefix,
            'token_hash': self._hash_token(raw_token),
            'jwt_jti': jti,
            'state': 'active',
            'issued_at': fields.Datetime.now(),
            'revoked_at': False,
            'revoke_reason': False,
        })
        wizard = self.env['coffee90s.api.token.wizard'].create({
            'token_id': self.id,
            'mode': 'reveal',
            'plain_token': raw_token,
        })
        return {
            'name': _('Token đã được phát hành (Sao chép ngay)'),
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.api.token.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_open_extend_wizard(self):
        self.ensure_one()
        if self.state == 'revoked':
            raise UserError(_('Token đã bị thu hồi vĩnh viễn. Vui lòng phát hành lại (Rotate Token).'))
        wizard = self.env['coffee90s.api.token.wizard'].create({
            'token_id': self.id,
            'mode': 'extend',
            'extend_days': 30,
        })
        return {
            'name': _('Gia hạn thời gian hiệu lực Token'),
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.api.token.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_extend_days(self, days: int = 30):
        self.ensure_one()
        if days <= 0:
            raise ValidationError(_('Số ngày gia hạn phải lớn hơn 0.'))
        if self.state == 'revoked':
            raise UserError(_('Không thể gia hạn token đã bị thu hồi.'))

        now_dt = fields.Datetime.now()
        base_dt = self.expires_at if (self.expires_at and self.expires_at > now_dt) else now_dt
        new_expiry = base_dt + timedelta(days=days)

        vals = {'expires_at': new_expiry}
        if self.state == 'expired':
            vals['state'] = 'active'
        self.sudo().write(vals)

        if self.token_type == 'jwt' and self.token_hash:
            return self.action_generate_token()
        return True

    def action_revoke(self):
        for rec in self:
            rec.sudo().write({
                'state': 'revoked',
                'revoked_at': fields.Datetime.now(),
                'revoke_reason': rec.revoke_reason or 'Thu hồi thủ công bởi quản trị viên trên Odoo UI',
            })
        return True

    def action_view_logs(self):
        self.ensure_one()
        return {
            'name': _('Nhật ký truy cập - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.api.log',
            'view_mode': 'tree,form',
            'domain': [('token_id', '=', self.id)],
            'context': {'default_token_id': self.id},
        }

    @api.model
    def _cron_expire_tokens(self):
        now_dt = fields.Datetime.now()
        expired_tokens = self.sudo().search([
            ('state', '=', 'active'),
            ('expires_at', '<=', now_dt),
        ])
        if expired_tokens:
            expired_tokens.write({'state': 'expired'})

    @api.model
    def verify_request_token(self, raw_token: str, required_scope: str = None, client_ip: str = ''):
        if not raw_token or not raw_token.strip():
            return None, 401, 'MISSING_TOKEN', 'Thiếu token xác thực (Authorization: Bearer <token> hoặc X-API-Key).'

        raw_token = raw_token.strip()
        token_hash = self._hash_token(raw_token)
        token_rec = self.sudo().search([('token_hash', '=', token_hash)], limit=1)

        if not token_rec:
            return None, 401, 'INVALID_TOKEN', 'Token không tồn tại hoặc không hợp lệ.'
        if token_rec.state == 'revoked':
            return token_rec, 401, 'TOKEN_REVOKED', 'Token đã bị thu hồi bởi quản trị viên.'
        if token_rec.state == 'draft':
            return token_rec, 401, 'TOKEN_INACTIVE', 'Token chưa được kích hoạt.'

        now_dt = fields.Datetime.now()
        if token_rec.state == 'expired' or (token_rec.expires_at and token_rec.expires_at <= now_dt):
            if token_rec.state != 'expired':
                token_rec.sudo().write({'state': 'expired'})
            return token_rec, 401, 'TOKEN_EXPIRED', 'Token đã hết hạn sử dụng. Vui lòng gia hạn trong Odoo UI.'

        if token_rec.token_type == 'jwt':
            _payload, jwt_err = token_rec._verify_jwt_signature_and_exp(raw_token)
            if jwt_err:
                return token_rec, 401, 'INVALID_JWT', jwt_err

        if not token_rec.user_id or not token_rec.user_id.active:
            return token_rec, 401, 'USER_INACTIVE', 'Tài khoản Odoo gắn với Token đã bị vô hiệu hóa.'

        if token_rec.allowed_ips:
            allowed_list = [ip.strip() for ip in token_rec.allowed_ips.split(',') if ip.strip()]
            if allowed_list and client_ip and client_ip not in allowed_list:
                return token_rec, 403, 'IP_FORBIDDEN', f'Địa chỉ IP {client_ip} không nằm trong IP Whitelist.'

        if required_scope and not token_rec.has_scope(required_scope):
            return token_rec, 403, 'INSUFFICIENT_SCOPE', f"Token không có quyền '{required_scope}' để truy cập tài nguyên này."

        if token_rec.rate_limit_per_min > 0:
            one_min_ago = now_dt - timedelta(minutes=1)
            recent_calls = self.env['coffee90s.api.log'].sudo().search_count([
                ('token_id', '=', token_rec.id),
                ('request_time', '>=', one_min_ago),
            ])
            if recent_calls >= token_rec.rate_limit_per_min:
                return token_rec, 429, 'RATE_LIMIT_EXCEEDED', f'Vượt quá giới hạn {token_rec.rate_limit_per_min} lượt gọi/phút.'

        token_rec.sudo().write({
            'last_used_at': now_dt,
            'usage_count': token_rec.usage_count + 1,
        })
        return token_rec, 200, None, None
