# -*- coding: utf-8 -*-
import base64
import io
from datetime import timedelta

import qrcode
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class Coffee90sRoastBatch(models.Model):
    _name = 'coffee90s.roast.batch'
    _description = '90S Coffee - Mẻ Rang & Truy xuất Nguồn gốc QR'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'roast_date desc, id desc'

    name = fields.Char(
        string='Mã Mẻ Rang (Batch Code)',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _('Mới'),
        tracking=True,
        index=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True,
    )
    product_id = fields.Many2one(
        'product.product',
        string='Thành phẩm Cà phê',
        required=True,
        tracking=True,
        domain=[('sale_ok', '=', True)],
    )
    production_id = fields.Many2one(
        'mrp.production',
        string='Lệnh Sản xuất (MO)',
        tracking=True,
        help='Liên kết trực tiếp tới Lệnh sản xuất trong phân hệ Manufacturing (MRP).',
    )
    profile_id = fields.Many2one(
        'coffee90s.roast.profile',
        string='Hồ sơ Công thức Rang',
        required=True,
        tracking=True,
    )
    roast_level = fields.Selection(
        related='profile_id.roast_level',
        string='Cấp độ rang',
        store=True,
        readonly=True,
    )
    origin_region = fields.Selection(
        [
            ('pleiku', 'Pleiku — Gia Lai (Robusta / Culi S18)'),
            ('daklak', 'Buôn Ma Thuột — Đắk Lắk (Robusta Honey)'),
            ('caudat', 'Cầu Đất — Đà Lạt, Lâm Đồng (Arabica / Moka)'),
            ('blend_taynguyen', 'Phối trộn Đặc tuyển Tây Nguyên (Lâm Đồng & Gia Lai)'),
        ],
        string='Vùng nguyên liệu (Farm Origin)',
        default='blend_taynguyen',
        required=True,
        tracking=True,
    )
    vendor_id = fields.Many2one(
        'res.partner',
        string='Nông trại / Nhà cung cấp nhân xanh',
        tracking=True,
    )
    oem_partner_id = fields.Many2one(
        'res.partner',
        string='Đối tác Gia công OEM (nếu có)',
        tracking=True,
    )
    roaster_user_id = fields.Many2one(
        'res.users',
        string='Thợ rang / Phụ trách xưởng',
        default=lambda self: self.env.user,
        tracking=True,
    )
    roast_date = fields.Datetime(
        string='Ngày giờ rang',
        default=fields.Datetime.now,
        required=True,
        tracking=True,
    )
    expiry_date = fields.Date(
        string='Hạn sử dụng khuyến nghị',
        compute='_compute_expiry_date',
        store=True,
        readonly=False,
    )

    # Thông số kỹ thuật mẻ rang & kiểm soát hao hụt nhiệt
    green_weight_kg = fields.Float(
        string='Khối lượng nhân xanh đầu vào (kg)',
        default=120.0,
        digits=(10, 2),
        required=True,
        tracking=True,
    )
    roasted_weight_kg = fields.Float(
        string='Khối lượng cà phê sau rang (kg)',
        default=100.0,
        digits=(10, 2),
        required=True,
        tracking=True,
    )
    loss_weight_kg = fields.Float(
        string='Khối lượng hao hụt (kg)',
        compute='_compute_loss_metrics',
        store=True,
        digits=(10, 2),
    )
    loss_rate_pct = fields.Float(
        string='Tỷ lệ hao hụt nhiệt (%)',
        compute='_compute_loss_metrics',
        store=True,
        digits=(5, 2),
    )
    loss_status = fields.Selection(
        [
            ('normal', 'Đạt định mức (Chuẩn 14.5–18.5%)'),
            ('low_loss', 'Cảnh báo: Hao hụt thấp (Chưa đủ nhiệt)'),
            ('high_loss', 'Cảnh báo: Hao hụt vượt định mức'),
        ],
        string='Đánh giá hao hụt',
        compute='_compute_loss_metrics',
        store=True,
        tracking=True,
    )
    roast_temp_c = fields.Float(string='Nhiệt độ xả hạt thực tế (°C)', default=208.0, digits=(5, 1))
    roast_duration_min = fields.Float(string='Thời gian rang thực tế (phút)', default=14.2, digits=(5, 1))
    packed_units = fields.Integer(string='Số gói thành phẩm đóng gói', default=0)

    # Trạng thái vận hành
    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('roasting', 'Đang rang'),
            ('qc_pending', 'Chờ QC Cupping'),
            ('approved', 'Đạt chuẩn xuất kho'),
            ('rejected', 'Không đạt (Tái chế/Hủy)'),
        ],
        string='Trạng thái',
        default='draft',
        required=True,
        tracking=True,
        index=True,
    )

    # Liên kết QC Cupping
    cupping_ids = fields.One2many('coffee90s.cupping.test', 'batch_id', string='Phiếu QC Cupping')
    cupping_count = fields.Integer(string='Số phiếu QC', compute='_compute_cupping_count')
    latest_cupping_score = fields.Float(
        string='Điểm Cupping SCA',
        compute='_compute_cupping_summary',
        store=True,
        digits=(5, 2),
    )
    quality_grade = fields.Selection(
        [
            ('pending', 'Chưa chấm điểm'),
            ('specialty', 'Specialty Grade (≥ 80)'),
            ('premium', 'Premium Grade (75–79.9)'),
            ('commercial', 'Commercial Grade (65–74.9)'),
            ('rejected', 'Không đạt (< 65)'),
        ],
        string='Phân hạng chất lượng',
        compute='_compute_cupping_summary',
        store=True,
    )

    # Liên kết Đơn bán hàng giao cho khách
    sale_order_ids = fields.Many2many(
        'sale.order',
        'coffee90s_roast_batch_sale_rel',
        'batch_id',
        'sale_order_id',
        string='Đơn bán hàng đã phân phối',
    )

    # QR Code Truy xuất nguồn gốc công khai
    qr_trace_url = fields.Char(
        string='Đường dẫn Truy xuất QR',
        compute='_compute_qr_trace_url',
    )
    qr_code_image = fields.Binary(
        string='Mã QR Truy xuất',
        compute='_compute_qr_code',
        store=True,
        attachment=True,
    )
    notes = fields.Text(string='Ghi chú kỹ thuật mẻ rang')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Mới')) in (_('Mới'), 'New', False, ''):
                vals['name'] = self.env['ir.sequence'].next_by_code('coffee90s.roast.batch') or _('Mới')
        return super().create(vals_list)

    @api.depends('roast_date')
    def _compute_expiry_date(self):
        for rec in self:
            if rec.roast_date:
                rec.expiry_date = (rec.roast_date + timedelta(days=365)).date()
            else:
                rec.expiry_date = False

    @api.depends('green_weight_kg', 'roasted_weight_kg', 'profile_id.min_loss_pct', 'profile_id.max_loss_pct')
    def _compute_loss_metrics(self):
        for rec in self:
            green = rec.green_weight_kg or 0.0
            roasted = rec.roasted_weight_kg or 0.0
            loss_kg = max(green - roasted, 0.0)
            loss_pct = round((loss_kg / green) * 100.0, 2) if green > 0 else 0.0
            rec.loss_weight_kg = round(loss_kg, 2)
            rec.loss_rate_pct = loss_pct

            min_p = rec.profile_id.min_loss_pct if rec.profile_id else 14.5
            max_p = rec.profile_id.max_loss_pct if rec.profile_id else 18.5
            if loss_pct < min_p:
                rec.loss_status = 'low_loss'
            elif loss_pct > max_p:
                rec.loss_status = 'high_loss'
            else:
                rec.loss_status = 'normal'

    def _compute_cupping_count(self):
        for rec in self:
            rec.cupping_count = len(rec.cupping_ids)

    @api.depends('cupping_ids.total_score', 'cupping_ids.grade', 'cupping_ids.test_date')
    def _compute_cupping_summary(self):
        for rec in self:
            if rec.cupping_ids:
                latest = rec.cupping_ids.sorted(key=lambda c: (c.test_date or fields.Datetime.now(), c.id), reverse=True)[0]
                rec.latest_cupping_score = latest.total_score
                rec.quality_grade = latest.grade
            else:
                rec.latest_cupping_score = 0.0
                rec.quality_grade = 'pending'

    @api.depends('name')
    def _compute_qr_trace_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', 'http://localhost:8069').rstrip('/')
        for rec in self:
            if rec.name and rec.name not in (_('Mới'), 'New'):
                rec.qr_trace_url = f'{base_url}/trace/{rec.name}'
            else:
                rec.qr_trace_url = False

    @api.depends('name')
    def _compute_qr_code(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', 'http://localhost:8069').rstrip('/')
        for rec in self:
            if rec.name and rec.name not in (_('Mới'), 'New'):
                url = f'{base_url}/trace/{rec.name}'
                qr = qrcode.QRCode(version=2, box_size=8, border=2)
                qr.add_data(url)
                qr.make(fit=True)
                img = qr.make_image(fill_color='#3E2723', back_color='white')
                buf = io.BytesIO()
                img.save(buf, format='PNG')
                rec.qr_code_image = base64.b64encode(buf.getvalue())
            else:
                rec.qr_code_image = False

    @api.constrains('green_weight_kg', 'roasted_weight_kg')
    def _check_weights(self):
        for rec in self:
            if rec.green_weight_kg <= 0:
                raise ValidationError(_('Khối lượng nhân xanh đầu vào phải lớn hơn 0 kg.'))
            if rec.roasted_weight_kg < 0 or rec.roasted_weight_kg > rec.green_weight_kg:
                raise ValidationError(_('Khối lượng sau rang phải nằm trong khoảng từ 0 đến khối lượng nhân xanh đầu vào.'))

    @api.onchange('profile_id')
    def _onchange_profile_id(self):
        if self.profile_id:
            self.roast_temp_c = self.profile_id.target_temp_c
            self.roast_duration_min = self.profile_id.target_duration_min
            if self.profile_id.oem_partner_id:
                self.oem_partner_id = self.profile_id.oem_partner_id

    # --- Workflow Actions ---
    def action_start_roast(self):
        for rec in self:
            rec.state = 'roasting'
            rec.message_post(body=_('Bắt đầu vận hành mẻ rang tại xưởng Gò Dưa (Nhiệt độ mục tiêu: %s°C).') % rec.roast_temp_c)

    def action_submit_qc(self):
        for rec in self:
            if rec.roasted_weight_kg <= 0:
                raise UserError(_('Vui lòng nhập khối lượng cà phê thành phẩm sau rang (> 0 kg) trước khi chuyển QC.'))
            rec.state = 'qc_pending'
            msg = _(
                'Hoàn tất rang: Đầu vào <b>%.2f kg</b> → Sau rang <b>%.2f kg</b> (Hao hụt: <b>%.2f%%</b>). Đã chuyển bộ phận QC Cupping.'
            ) % (rec.green_weight_kg, rec.roasted_weight_kg, rec.loss_rate_pct)
            if rec.loss_status != 'normal':
                msg += _('<br/><span class="text-danger"><b>CẢNH BÁO HAO HỤT:</b> Tỷ lệ hao hụt nằm ngoài khung định mức (%.1f%% – %.1f%%)!</span>') % (
                    rec.profile_id.min_loss_pct, rec.profile_id.max_loss_pct
                )
            rec.message_post(body=msg)

    def action_approve(self):
        for rec in self:
            if not rec.cupping_ids:
                raise UserError(_('Cần ít nhất 01 phiếu chấm điểm QC Cupping trước khi phê duyệt xuất kho.'))
            if rec.latest_cupping_score < 65.0:
                raise UserError(_('Điểm QC Cupping dưới 65 điểm không đủ chuẩn xuất kho!'))
            rec.state = 'approved'
            rec.message_post(
                body=_('Lô rang <b>%s</b> ĐẠT CHUẨN XUẤT KHO (Điểm SCA: <b>%.2f/100</b>). Sẵn sàng in tem QR truy xuất.') % (
                    rec.name, rec.latest_cupping_score
                )
            )

    def action_reject(self):
        for rec in self:
            rec.state = 'rejected'
            rec.message_post(body=_('Lô rang <b>%s</b> KHÔNG ĐẠT chuẩn chất lượng — chuyển xử lý tách lô/phế phẩm.') % rec.name)

    def action_reset_draft(self):
        for rec in self:
            rec.state = 'draft'

    def action_create_cupping(self):
        self.ensure_one()
        return {
            'name': _('Tạo Phiếu QC Cupping - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.cupping.test',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_batch_id': self.id,
                'default_tester_id': self.env.user.id,
            },
        }

    def action_view_cuppings(self):
        self.ensure_one()
        return {
            'name': _('Phiếu QC Cupping - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'coffee90s.cupping.test',
            'view_mode': 'tree,form',
            'domain': [('batch_id', '=', self.id)],
            'context': {'default_batch_id': self.id},
        }

    def action_open_trace_url(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/trace/{self.name}',
            'target': 'new',
        }

    def action_print_qr_label(self):
        self.ensure_one()
        return self.env.ref('coffee90s_roast_traceability.action_report_roast_qr_label').report_action(self)
