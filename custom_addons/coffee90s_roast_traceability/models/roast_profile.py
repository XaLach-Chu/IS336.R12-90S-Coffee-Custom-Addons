# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Coffee90sRoastProfile(models.Model):
    _name = 'coffee90s.roast.profile'
    _description = '90S Coffee - Hồ sơ Công thức Rang (Roast Profile)'
    _order = 'code asc, id asc'

    name = fields.Char(string='Tên Hồ sơ Rang', required=True)
    code = fields.Char(string='Mã Hồ sơ', required=True, copy=False)
    roast_level = fields.Selection(
        [
            ('light', 'Light Roast (Rang sáng)'),
            ('medium', 'Medium Roast (Rang vừa)'),
            ('medium_dark', 'Medium-Dark Roast (Rang vừa đậm)'),
            ('dark', 'Dark Roast (Rang đậm)'),
        ],
        string='Cấp độ rang',
        default='medium',
        required=True,
    )
    target_temp_c = fields.Float(string='Nhiệt độ mục tiêu (°C)', default=208.0, digits=(5, 1))
    target_duration_min = fields.Float(string='Thời gian mục tiêu (phút)', default=14.0, digits=(5, 1))
    min_loss_pct = fields.Float(
        string='Tỷ lệ hao hụt tối thiểu (%)',
        default=14.5,
        digits=(5, 2),
        help='Hao hụt thấp hơn mức này cảnh báo hạt rang chưa đạt độ chín nhiệt (Under-roasted).',
    )
    max_loss_pct = fields.Float(
        string='Tỷ lệ hao hụt tối đa (%)',
        default=18.5,
        digits=(5, 2),
        help='Hao hụt cao hơn mức này cảnh báo hao hụt nguyên liệu quá định mức / cháy khét (Over-roasted).',
    )
    oem_partner_id = fields.Many2one(
        'res.partner',
        string='Khách hàng OEM (nếu công thức riêng)',
        help='Để trống nếu là công thức tiêu chuẩn của 90S Coffee.',
    )
    tasting_notes = fields.Text(string='Ghi chú hương vị (Tasting Notes)')
    brewing_guide = fields.Text(string='Hướng dẫn pha chế chuẩn')
    active = fields.Boolean(default=True)
    batch_count = fields.Integer(string='Số mẻ đã rang', compute='_compute_batch_count')

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Mã hồ sơ rang (Code) phải là duy nhất!'),
    ]

    @api.constrains('min_loss_pct', 'max_loss_pct')
    def _check_loss_range(self):
        for rec in self:
            if rec.min_loss_pct < 0 or rec.max_loss_pct > 50 or rec.min_loss_pct >= rec.max_loss_pct:
                raise ValidationError(
                    _('Khoảng tỷ lệ hao hụt cho phép không hợp lệ (0 <= Min < Max <= 50%).')
                )

    def _compute_batch_count(self):
        Batch = self.env['coffee90s.roast.batch']
        for rec in self:
            rec.batch_count = Batch.search_count([('profile_id', '=', rec.id)])

    def action_view_batches(self):
        self.ensure_one()
        return {
            'name': _('Các mẻ rang theo hồ sơ %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.roast.batch',
            'view_mode': 'tree,kanban,form',
            'domain': [('profile_id', '=', self.id)],
            'context': {'default_profile_id': self.id},
        }
