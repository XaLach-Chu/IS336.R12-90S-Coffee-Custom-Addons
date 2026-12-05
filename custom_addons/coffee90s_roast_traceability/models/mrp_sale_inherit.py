# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class MrpProductionInherit(models.Model):
    _inherit = 'mrp.production'

    roast_batch_ids = fields.One2many(
        'coffee90s.roast.batch',
        'production_id',
        string='Mẻ Rang & QR Truy xuất',
    )
    roast_batch_count = fields.Integer(
        string='Số Mẻ Rang',
        compute='_compute_roast_batch_count',
    )

    def _compute_roast_batch_count(self):
        for rec in self:
            rec.roast_batch_count = len(rec.roast_batch_ids)

    def action_create_roast_batch(self):
        self.ensure_one()
        # Ước tính nhân xanh đầu vào từ BoM (tổng các dòng có mã NX-)
        green_kg = sum(
            mv.product_uom_qty
            for mv in self.move_raw_ids
            if (mv.product_id.default_code or '').startswith('NX-')
        ) or 12.0
        roasted_kg = round(green_kg * (10.0 / 12.0), 2)

        # Tự động chọn Roast Profile phù hợp tên sản phẩm
        pname = (self.product_id.name or '').lower()
        code_pref = 'PROF-BLD-OMNI'
        region = 'blend_taynguyen'
        if 'arabica' in pname:
            code_pref = 'PROF-ARA-MED'
            region = 'caudat'
        elif 'đỉnh vị' in pname:
            code_pref = 'PROF-ESP-DV'
            region = 'caudat'
        elif 'robusta' in pname:
            code_pref = 'PROF-ROB-MD'
            region = 'pleiku'
        profile = self.env['coffee90s.roast.profile'].search([('code', '=', code_pref)], limit=1) or \
            self.env['coffee90s.roast.profile'].search([], limit=1)

        batch = self.env['coffee90s.roast.batch'].create({
            'product_id': self.product_id.id,
            'production_id': self.id,
            'profile_id': profile.id,
            'origin_region': region,
            'roast_date': self.date_start or fields.Datetime.now(),
            'green_weight_kg': green_kg,
            'roasted_weight_kg': roasted_kg,
            'packed_units': int(self.product_qty),
            'roast_temp_c': profile.target_temp_c if profile else 208.0,
            'roast_duration_min': profile.target_duration_min if profile else 14.0,
            'notes': _('Tạo tự động từ Lệnh sản xuất %s (%s).') % (self.name, self.origin or ''),
        })
        return {
            'name': _('Mẻ Rang %s') % batch.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.roast.batch',
            'res_id': batch.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_roast_batches(self):
        self.ensure_one()
        return {
            'name': _('Mẻ Rang - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.roast.batch',
            'view_mode': 'tree,form',
            'domain': [('production_id', '=', self.id)],
            'context': {'default_production_id': self.id, 'default_product_id': self.product_id.id},
        }


class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'

    roast_batch_ids = fields.Many2many(
        'coffee90s.roast.batch',
        'coffee90s_roast_batch_sale_rel',
        'sale_order_id',
        'batch_id',
        string='Mã Lô Rang giao khách (QR Trace)',
    )
