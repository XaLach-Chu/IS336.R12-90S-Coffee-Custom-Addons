# -*- coding: utf-8 -*-
from odoo import fields, models


class Coffee90sApiTokenWizard(models.TransientModel):
    _name = 'coffee90s.api.token.wizard'
    _description = '90S Coffee API Token Reveal & Extend Wizard'

    token_id = fields.Many2one('coffee90s.api.token', string='Token', required=True, readonly=True)
    mode = fields.Selection(
        [('reveal', 'Hiển thị Token mới phát hành'), ('extend', 'Gia hạn thời gian hiệu lực')],
        default='reveal',
        required=True,
    )
    plain_token = fields.Char(string='Giá trị Token (Chỉ hiển thị 1 lần duy nhất)', readonly=True)
    extend_days = fields.Integer(string='Gia hạn thêm (số ngày)', default=30, required=True)

    def action_confirm_extend(self):
        self.ensure_one()
        res = self.token_id.action_extend_days(self.extend_days)
        if isinstance(res, dict):
            return res
        return {'type': 'ir.actions.act_window_close'}
