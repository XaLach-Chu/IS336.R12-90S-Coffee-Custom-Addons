# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Coffee90sCuppingTest(models.Model):
    _name = 'coffee90s.cupping.test'
    _description = '90S Coffee - Phiếu Đánh giá Cảm quan QC Cupping (Chuẩn SCA)'
    _inherit = ['mail.thread']
    _order = 'test_date desc, id desc'

    name = fields.Char(
        string='Mã Phiếu QC',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Mới'),
    )
    batch_id = fields.Many2one(
        'coffee90s.roast.batch',
        string='Mẻ Rang kiểm định',
        required=True,
        ondelete='cascade',
        tracking=True,
    )
    product_id = fields.Many2one(
        related='batch_id.product_id',
        string='Sản phẩm',
        store=True,
        readonly=True,
    )
    test_date = fields.Datetime(string='Thời điểm thử nếm', default=fields.Datetime.now, required=True)
    tester_id = fields.Many2one('res.users', string='Chuyên viên QC (Q-Grader)', default=lambda self: self.env.user, required=True)

    # Thông số vật lý hạt
    moisture_pct = fields.Float(string='Độ ẩm hạt sau rang (%)', default=2.8, digits=(4, 2))
    defect_count = fields.Integer(string='Số hạt lỗi / 350g mẫu', default=1)

    # 10 tiêu chí cảm quan chuẩn SCA (thang 0 – 10 mỗi tiêu chí, tổng tối đa 100)
    score_fragrance = fields.Float(string='1. Hương thơm (Fragrance/Aroma)', default=8.25, digits=(4, 2))
    score_flavor = fields.Float(string='2. Hương vị (Flavor)', default=8.25, digits=(4, 2))
    score_aftertaste = fields.Float(string='3. Hậu vị (Aftertaste)', default=8.0, digits=(4, 2))
    score_acidity = fields.Float(string='4. Độ chua thanh (Acidity)', default=8.0, digits=(4, 2))
    score_body = fields.Float(string='5. Thể chất (Body)', default=8.25, digits=(4, 2))
    score_balance = fields.Float(string='6. Độ cân bằng (Balance)', default=8.25, digits=(4, 2))
    score_sweetness = fields.Float(string='7. Độ ngọt tự nhiên (Sweetness)', default=8.5, digits=(4, 2))
    score_uniformity = fields.Float(string='8. Độ đồng đều (Uniformity)', default=8.5, digits=(4, 2))
    score_clean_cup = fields.Float(string='9. Độ sạch vị (Clean Cup)', default=8.5, digits=(4, 2))
    score_overall = fields.Float(string='10. Tổng thể (Overall)', default=8.25, digits=(4, 2))

    total_score = fields.Float(
        string='Tổng điểm SCA (/100)',
        compute='_compute_total_score',
        store=True,
        digits=(5, 2),
        tracking=True,
    )
    grade = fields.Selection(
        [
            ('specialty', 'Specialty Grade (≥ 80)'),
            ('premium', 'Premium Grade (75–79.9)'),
            ('commercial', 'Commercial Grade (65–74.9)'),
            ('rejected', 'Không đạt (< 65)'),
        ],
        string='Xếp hạng chất lượng',
        compute='_compute_total_score',
        store=True,
    )
    passed = fields.Boolean(string='Đạt chuẩn QC', compute='_compute_total_score', store=True)
    tasting_notes = fields.Text(string='Nhận xét cảm quan & Đề xuất điều chỉnh')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Mới')) in (_('Mới'), 'New', False, ''):
                vals['name'] = self.env['ir.sequence'].next_by_code('coffee90s.cupping.test') or _('Mới')
        return super().create(vals_list)

    @api.depends(
        'score_fragrance', 'score_flavor', 'score_aftertaste', 'score_acidity',
        'score_body', 'score_balance', 'score_sweetness', 'score_uniformity',
        'score_clean_cup', 'score_overall', 'defect_count',
    )
    def _compute_total_score(self):
        for rec in self:
            raw = (
                rec.score_fragrance + rec.score_flavor + rec.score_aftertaste +
                rec.score_acidity + rec.score_body + rec.score_balance +
                rec.score_sweetness + rec.score_uniformity + rec.score_clean_cup +
                rec.score_overall
            )
            penalty = max(rec.defect_count - 2, 0) * 0.5
            score = round(max(min(raw - penalty, 100.0), 0.0), 2)
            rec.total_score = score
            if score >= 80.0:
                rec.grade = 'specialty'
                rec.passed = True
            elif score >= 75.0:
                rec.grade = 'premium'
                rec.passed = True
            elif score >= 65.0:
                rec.grade = 'commercial'
                rec.passed = True
            else:
                rec.grade = 'rejected'
                rec.passed = False

    @api.constrains(
        'score_fragrance', 'score_flavor', 'score_aftertaste', 'score_acidity',
        'score_body', 'score_balance', 'score_sweetness', 'score_uniformity',
        'score_clean_cup', 'score_overall',
    )
    def _check_scores(self):
        score_fields = [
            'score_fragrance', 'score_flavor', 'score_aftertaste', 'score_acidity',
            'score_body', 'score_balance', 'score_sweetness', 'score_uniformity',
            'score_clean_cup', 'score_overall',
        ]
        for rec in self:
            for fname in score_fields:
                val = getattr(rec, fname)
                if val < 0 or val > 10:
                    raise ValidationError(_('Mỗi điểm thành phần SCA phải nằm trong khoảng từ 0 đến 10.'))

    def action_apply_result_to_batch(self):
        for rec in self:
            if rec.passed:
                rec.batch_id.action_approve()
            else:
                rec.batch_id.action_reject()
        return True
