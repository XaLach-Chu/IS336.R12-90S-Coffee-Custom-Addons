# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class Coffee90sTraceController(http.Controller):
    """Cổng truy xuất nguồn gốc Farm-to-Cup công khai qua mã QR cho khách hàng 90S Coffee."""

    @http.route('/trace', type='http', auth='public', website=True)
    def trace_portal_home(self, code=None, **kwargs):
        if code:
            return request.redirect(f'/trace/{code.strip()}')
        recent_batches = request.env['coffee90s.roast.batch'].sudo().search(
            [('state', '=', 'approved')],
            order='roast_date desc',
            limit=12,
        )
        return request.render('coffee90s_roast_traceability.trace_home_template', {
            'recent_batches': recent_batches,
        })

    @http.route('/trace/<string:batch_code>', type='http', auth='public', website=True)
    def trace_batch_detail(self, batch_code, **kwargs):
        batch = request.env['coffee90s.roast.batch'].sudo().search(
            [('name', '=ilike', batch_code.strip())],
            limit=1,
        )
        if not batch:
            recent_batches = request.env['coffee90s.roast.batch'].sudo().search(
                [('state', '=', 'approved')], order='roast_date desc', limit=6
            )
            return request.render('coffee90s_roast_traceability.trace_not_found_template', {
                'searched_code': batch_code,
                'recent_batches': recent_batches,
            })

        latest_cupping = batch.cupping_ids.sorted(key=lambda c: (c.test_date or c.create_date, c.id), reverse=True)[:1]
        origin_labels = dict(batch._fields['origin_region']._description_selection(request.env))
        roast_labels = dict(batch._fields['roast_level']._description_selection(request.env))
        grade_labels = dict(batch._fields['quality_grade']._description_selection(request.env))

        return request.render('coffee90s_roast_traceability.trace_detail_template', {
            'batch': batch,
            'cupping': latest_cupping,
            'origin_label': origin_labels.get(batch.origin_region, batch.origin_region),
            'roast_label': roast_labels.get(batch.roast_level, batch.roast_level),
            'grade_label': grade_labels.get(batch.quality_grade, batch.quality_grade),
        })
