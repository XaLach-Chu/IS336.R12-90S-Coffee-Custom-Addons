# -*- coding: utf-8 -*-
from odoo import api, fields, models


class Coffee90sApiLog(models.Model):
    _name = 'coffee90s.api.log'
    _description = '90S Coffee API Access Log'
    _order = 'request_time desc, id desc'

    request_time = fields.Datetime(string='Thời điểm gọi', default=fields.Datetime.now, required=True, readonly=True, index=True)
    token_id = fields.Many2one('coffee90s.api.token', string='API Token', ondelete='set null', readonly=True, index=True)
    token_prefix = fields.Char(string='Token (Masked)', readonly=True)
    user_id = fields.Many2one('res.users', string='Odoo User', readonly=True)
    http_method = fields.Selection(
        [('GET', 'GET'), ('POST', 'POST'), ('PUT', 'PUT'), ('PATCH', 'PATCH'), ('DELETE', 'DELETE'), ('OPTIONS', 'OPTIONS')],
        string='Method',
        readonly=True,
        index=True,
    )
    endpoint = fields.Char(string='Endpoint', readonly=True, index=True)
    scope_required = fields.Char(string='Scope yêu cầu', readonly=True)
    status_code = fields.Integer(string='HTTP Status', readonly=True, index=True)
    status_category = fields.Selection(
        [('success', '2xx Thành công'), ('client_error', '4xx Lỗi Client / Auth / Scope'), ('server_error', '5xx Lỗi Server')],
        string='Nhóm kết quả',
        compute='_compute_status_category',
        store=True,
    )
    ip_address = fields.Char(string='Client IP', readonly=True)
    duration_ms = fields.Float(string='Thời gian xử lý (ms)', readonly=True)
    request_payload = fields.Text(string='Request Body (Sanitized)', readonly=True)
    response_summary = fields.Text(string='Tóm tắt Response', readonly=True)
    error_code = fields.Char(string='Mã lỗi', readonly=True)
    error_message = fields.Char(string='Chi tiết lỗi', readonly=True)

    @api.depends('status_code')
    def _compute_status_category(self):
        for rec in self:
            if 200 <= (rec.status_code or 0) < 300:
                rec.status_category = 'success'
            elif 400 <= (rec.status_code or 0) < 500:
                rec.status_category = 'client_error'
            else:
                rec.status_category = 'server_error'
