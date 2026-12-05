# -*- coding: utf-8 -*-
import functools
import json
import logging
import time
from datetime import datetime, timezone

from odoo import http
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)

CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, PATCH, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-API-Key, X-Odoo-Database',
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _get_client_ip() -> str:
    httpreq = request.httprequest
    forwarded = httpreq.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return httpreq.remote_addr or ''


def _extract_raw_token() -> str:
    headers = request.httprequest.headers
    auth_header = headers.get('Authorization', '').strip()
    if auth_header:
        parts = auth_header.split(None, 1)
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            return parts[1].strip()
        return auth_header
    api_key = headers.get('X-API-Key', '').strip()
    if api_key:
        return api_key
    return ''


def _parse_json_body():
    raw = request.httprequest.get_data(as_text=True) or ''
    if not raw.strip():
        return {}, None
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError) as exc:
        return None, f'JSON body không hợp lệ: {exc}'
    if not isinstance(parsed, dict):
        return None, 'JSON body phải là một JSON Object ({...}).'
    return parsed, None


def _sanitize_payload(raw_text: str, max_len: int = 1500) -> str:
    if not raw_text:
        return ''
    try:
        obj = json.loads(raw_text)
        if isinstance(obj, dict):
            for secret_key in ('password', 'token', 'api_key', 'secret'):
                if secret_key in obj:
                    obj[secret_key] = '***REDACTED***'
            raw_text = json.dumps(obj, ensure_ascii=False)
    except Exception:
        pass
    return raw_text[:max_len]


def _json_response(payload: dict, status: int = 200):
    return request.make_json_response(payload, headers=CORS_HEADERS, status=status)


def _ok(data, message: str = 'OK', status: int = 200, meta: dict = None):
    body = {
        'success': True,
        'status': status,
        'message': message,
        'data': data,
        'timestamp': _now_iso(),
    }
    if meta:
        body['meta'] = meta
    return _json_response(body, status=status)


def _err(status: int, code: str, message: str, details=None):
    error_obj = {'code': code, 'message': message}
    if details is not None:
        error_obj['details'] = details
    body = {
        'success': False,
        'status': status,
        'error': error_obj,
        'timestamp': _now_iso(),
    }
    return _json_response(body, status=status)


def _write_access_log(
    token_rec,
    required_scope: str,
    status_code: int,
    duration_ms: float,
    raw_body: str = '',
    response_summary: str = '',
    error_code: str = '',
    error_message: str = '',
):
    try:
        request.env['coffee90s.api.log'].sudo().create({
            'token_id': token_rec.id if token_rec else False,
            'token_prefix': token_rec.token_prefix if token_rec else 'anonymous',
            'user_id': token_rec.user_id.id if (token_rec and token_rec.user_id) else False,
            'http_method': request.httprequest.method,
            'endpoint': request.httprequest.path,
            'scope_required': required_scope or 'public',
            'status_code': status_code,
            'ip_address': _get_client_ip(),
            'duration_ms': round(duration_ms, 2),
            'request_payload': _sanitize_payload(raw_body),
            'response_summary': (response_summary or '')[:1000],
            'error_code': error_code or False,
            'error_message': (error_message or '')[:500] or False,
        })
    except Exception:
        _logger.exception('Không thể ghi API Access Log cho endpoint %s', request.httprequest.path)


def api_auth_required(scope: str = None):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            if request.httprequest.method == 'OPTIONS':
                return request.make_response('', headers=CORS_HEADERS, status=200)

            start_ts = time.perf_counter()
            raw_body = request.httprequest.get_data(as_text=True) or ''
            raw_token = _extract_raw_token()
            client_ip = _get_client_ip()

            TokenModel = request.env['coffee90s.api.token'].sudo()
            token_rec, http_status, err_code, err_msg = TokenModel.verify_request_token(
                raw_token=raw_token,
                required_scope=scope,
                client_ip=client_ip,
            )

            if http_status != 200:
                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                _write_access_log(
                    token_rec=token_rec,
                    required_scope=scope,
                    status_code=http_status,
                    duration_ms=elapsed_ms,
                    raw_body=raw_body,
                    error_code=err_code,
                    error_message=err_msg,
                )
                return _err(http_status, err_code, err_msg)

            request.api_token = token_rec
            request.api_env = request.env(user=token_rec.user_id.id)

            try:
                response = func(self, *args, **kwargs)
                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                status_code = getattr(response, 'status_code', 200)
                resp_text, err_c, err_m = '', '', ''
                try:
                    resp_obj = json.loads(response.get_data().decode('utf-8'))
                    if resp_obj.get('success'):
                        resp_text = resp_obj.get('message', 'OK')
                    else:
                        err_c = resp_obj.get('error', {}).get('code', '')
                        err_m = resp_obj.get('error', {}).get('message', '')
                        resp_text = f'{err_c}: {err_m}'
                except Exception:
                    resp_text = f'HTTP {status_code}'

                _write_access_log(
                    token_rec=token_rec,
                    required_scope=scope,
                    status_code=status_code,
                    duration_ms=elapsed_ms,
                    raw_body=raw_body,
                    response_summary=resp_text,
                    error_code=err_c,
                    error_message=err_m,
                )
                return response

            except (ValidationError, UserError) as exc:
                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                msg = str(exc)
                _write_access_log(token_rec, scope, 400, elapsed_ms, raw_body, error_code='VALIDATION_ERROR', error_message=msg)
                return _err(400, 'VALIDATION_ERROR', msg)

            except AccessError as exc:
                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                msg = f'Odoo User gắn với Token không có quyền thao tác model: {exc}'
                _write_access_log(token_rec, scope, 403, elapsed_ms, raw_body, error_code='ODOO_ACCESS_DENIED', error_message=msg)
                return _err(403, 'ODOO_ACCESS_DENIED', msg)

            except Exception as exc:
                _logger.exception('Lỗi không mong đợi tại API %s', request.httprequest.path)
                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                _write_access_log(token_rec, scope, 500, elapsed_ms, raw_body, error_code='INTERNAL_SERVER_ERROR', error_message=str(exc))
                return _err(500, 'INTERNAL_SERVER_ERROR', 'Lỗi nội bộ hệ thống.', details=str(exc))

        return wrapper
    return decorator


class Coffee90sApiController(http.Controller):
    """HTTP RESTful JSON API Gateway cho hệ thống Odoo 17 ERP — 90S Coffee."""

    @staticmethod
    def _parse_pagination(kwargs, default_limit=20, max_limit=100):
        try:
            limit = int(kwargs.get('limit', default_limit))
            offset = int(kwargs.get('offset', 0))
        except (ValueError, TypeError):
            return None, None, 'Tham số limit và offset phải là số nguyên.'
        if limit < 1 or limit > max_limit:
            return None, None, f'Tham số limit phải nằm trong khoảng 1..{max_limit}.'
        if offset < 0:
            return None, None, 'Tham số offset phải >= 0.'
        return limit, offset, None

    @staticmethod
    def _serialize_product(prod):
        return {
            'id': prod.id,
            'name': prod.name,
            'default_code': prod.default_code or '',
            'barcode': prod.barcode or '',
            'category': prod.categ_id.complete_name if prod.categ_id else '',
            'list_price': prod.list_price,
            'standard_price': prod.standard_price,
            'uom': prod.uom_id.name if prod.uom_id else '',
            'qty_available': prod.qty_available,
            'virtual_available': prod.virtual_available,
            'sale_ok': prod.sale_ok,
            'purchase_ok': prod.purchase_ok,
            'active': prod.active,
        }

    @staticmethod
    def _serialize_sale_order(order, include_lines=True):
        data = {
            'id': order.id,
            'name': order.name,
            'state': order.state,
            'date_order': order.date_order.isoformat() if order.date_order else None,
            'client_order_ref': order.client_order_ref or '',
            'partner': {
                'id': order.partner_id.id,
                'name': order.partner_id.name,
                'email': order.partner_id.email or '',
                'phone': order.partner_id.phone or '',
            } if order.partner_id else None,
            'salesperson': order.user_id.name if order.user_id else '',
            'currency': order.currency_id.name if order.currency_id else 'VND',
            'amount_untaxed': order.amount_untaxed,
            'amount_tax': order.amount_tax,
            'amount_total': order.amount_total,
            'invoice_status': order.invoice_status,
            'note': order.note or '',
        }
        if include_lines:
            data['order_line'] = [
                {
                    'id': line.id,
                    'product_id': line.product_id.id if line.product_id else None,
                    'product_name': line.product_id.name if line.product_id else line.name,
                    'default_code': line.product_id.default_code if line.product_id else '',
                    'quantity': line.product_uom_qty,
                    'uom': line.product_uom.name if line.product_uom else '',
                    'price_unit': line.price_unit,
                    'discount': line.discount,
                    'price_subtotal': line.price_subtotal,
                }
                for line in order.order_line
            ]
        return data

    @staticmethod
    def _serialize_purchase_order(po, include_lines=True):
        data = {
            'id': po.id,
            'name': po.name,
            'state': po.state,
            'date_order': po.date_order.isoformat() if po.date_order else None,
            'partner_ref': po.partner_ref or '',
            'vendor': {
                'id': po.partner_id.id,
                'name': po.partner_id.name,
                'email': po.partner_id.email or '',
                'phone': po.partner_id.phone or '',
            } if po.partner_id else None,
            'currency': po.currency_id.name if po.currency_id else 'VND',
            'amount_untaxed': po.amount_untaxed,
            'amount_tax': po.amount_tax,
            'amount_total': po.amount_total,
            'invoice_status': po.invoice_status,
        }
        if include_lines:
            data['order_line'] = [
                {
                    'id': line.id,
                    'product_id': line.product_id.id if line.product_id else None,
                    'product_name': line.product_id.name if line.product_id else line.name,
                    'default_code': line.product_id.default_code if line.product_id else '',
                    'quantity': line.product_qty,
                    'uom': line.product_uom.name if line.product_uom else '',
                    'price_unit': line.price_unit,
                    'price_subtotal': line.price_subtotal,
                }
                for line in po.order_line
            ]
        return data

    @staticmethod
    def _serialize_mrp_order(mo):
        qty_plan = mo.product_qty or 0.0
        qty_done = mo.qty_producing or 0.0
        progress_pct = 100.0 if mo.state == 'done' else (round((qty_done / qty_plan) * 100.0, 2) if qty_plan > 0 else 0.0)
        return {
            'id': mo.id,
            'name': mo.name,
            'state': mo.state,
            'origin': mo.origin or '',
            'product': {
                'id': mo.product_id.id,
                'name': mo.product_id.name,
                'default_code': mo.product_id.default_code or '',
            } if mo.product_id else None,
            'bom_id': mo.bom_id.id if mo.bom_id else None,
            'product_qty': qty_plan,
            'qty_producing': qty_done,
            'progress_percent': progress_pct,
            'uom': mo.product_uom_id.name if mo.product_uom_id else '',
            'components_availability_state': getattr(mo, 'components_availability_state', '') or '',
            'date_start': mo.date_start.isoformat() if mo.date_start else None,
            'date_finished': mo.date_finished.isoformat() if mo.date_finished else None,
        }

    @staticmethod
    def _serialize_roast_batch(batch):
        return {
            'id': batch.id,
            'batch_code': batch.name,
            'state': batch.state,
            'product_id': batch.product_id.id if batch.product_id else None,
            'product_name': batch.product_id.name if batch.product_id else '',
            'production_name': batch.production_id.name if batch.production_id else '',
            'profile_name': batch.profile_id.name if batch.profile_id else '',
            'origin_region': batch.origin_region,
            'roast_date': batch.roast_date.isoformat() if batch.roast_date else None,
            'expiry_date': batch.expiry_date.isoformat() if batch.expiry_date else None,
            'green_weight_kg': batch.green_weight_kg,
            'roasted_weight_kg': batch.roasted_weight_kg,
            'loss_weight_kg': batch.loss_weight_kg,
            'loss_rate_pct': batch.loss_rate_pct,
            'loss_status': batch.loss_status,
            'latest_cupping_score': batch.latest_cupping_score,
            'quality_grade': batch.quality_grade,
            'qr_trace_url': batch.qr_trace_url or '',
        }

    # ==================================================================
    # 1. PUBLIC HEALTHCHECK & TOKEN INTROSPECTION
    # ==================================================================
    @http.route('/api/v1/health', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    def health_check(self, **kwargs):
        if request.httprequest.method == 'OPTIONS':
            return request.make_response('', headers=CORS_HEADERS, status=200)
        return _ok(
            data={
                'service': '90S Coffee ERP RESTful API Gateway (Odoo 17)',
                'version': '17.0.1.0.0',
                'database': request.db,
                'status': 'healthy',
            },
            message='90S Coffee API Gateway is running.',
            status=200,
        )

    @http.route('/api/v1/auth/me', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope=None)
    def auth_me(self, **kwargs):
        token = request.api_token
        return _ok(
            data={
                'token_id': token.id,
                'token_name': token.name,
                'token_type': token.token_type,
                'token_prefix': token.token_prefix,
                'state': token.state,
                'expires_at': token.expires_at.isoformat() if token.expires_at else None,
                'usage_count': token.usage_count,
                'rate_limit_per_min': token.rate_limit_per_min,
                'odoo_user': {
                    'id': token.user_id.id,
                    'name': token.user_id.name,
                    'login': token.user_id.login,
                },
                'scopes': token.get_active_scopes(),
            },
            message='Token hợp lệ.',
            status=200,
        )

    # ==================================================================
    # 2. PRODUCTS API (product:read / product:write)
    # ==================================================================
    @http.route('/api/v1/products', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='product:read')
    def list_products(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=50)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = [('active', '=', True)]
        search = (kwargs.get('search') or '').strip()
        if search:
            domain.extend(['|', ('name', 'ilike', search), ('default_code', 'ilike', search)])
        if kwargs.get('sale_only') in ('1', 'true', 'True'):
            domain.append(('sale_ok', '=', True))
        Product = request.api_env['product.product']
        total = Product.search_count(domain)
        products = Product.search(domain, limit=limit, offset=offset, order='id asc')
        return _ok(
            data=[self._serialize_product(p) for p in products],
            message=f'Tìm thấy {len(products)} sản phẩm.',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    @http.route('/api/v1/products/<int:product_id>', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='product:read')
    def get_product(self, product_id, **kwargs):
        prod = request.api_env['product.product'].browse(product_id).exists()
        if not prod:
            return _err(404, 'PRODUCT_NOT_FOUND', f'Không tìm thấy sản phẩm với ID={product_id}.')
        return _ok(data=self._serialize_product(prod), message='Lấy chi tiết sản phẩm thành công.')

    @http.route('/api/v1/products', type='http', auth='public', methods=['POST'], csrf=False)
    @api_auth_required(scope='product:write')
    def create_product(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        name = (body.get('name') or '').strip()
        if not name:
            return _err(400, 'MISSING_FIELD', "Trường bắt buộc 'name' không được để trống.")
        try:
            list_price = float(body.get('list_price', 0.0))
        except (ValueError, TypeError):
            return _err(400, 'INVALID_FIELD', "Trường 'list_price' phải là số.")
        if list_price < 0:
            return _err(400, 'INVALID_FIELD', "Giá bán 'list_price' không được âm.")
        vals = {
            'name': name,
            'default_code': body.get('default_code') or False,
            'list_price': list_price,
            'sale_ok': bool(body.get('sale_ok', True)),
            'detailed_type': body.get('detailed_type', 'product'),
        }
        with request.api_env.cr.savepoint():
            prod = request.api_env['product.product'].create(vals)
        return _ok(data=self._serialize_product(prod), message='Tạo sản phẩm mới thành công.', status=201)

    # ==================================================================
    # 3. INVENTORY API (inventory:read)
    # ==================================================================
    @http.route('/api/v1/inventory', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='inventory:read')
    def list_inventory(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=50)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = [('location_id.usage', '=', 'internal'), ('quantity', '!=', 0)]
        if kwargs.get('product_id'):
            try:
                domain.append(('product_id', '=', int(kwargs['product_id'])))
            except ValueError:
                return _err(400, 'INVALID_PARAM', "Tham số 'product_id' phải là số nguyên.")
        if kwargs.get('search'):
            domain.append(('product_id.name', 'ilike', kwargs['search'].strip()))
        Quant = request.api_env['stock.quant']
        total = Quant.search_count(domain)
        quants = Quant.search(domain, limit=limit, offset=offset, order='location_id asc, product_id asc')
        items = [
            {
                'quant_id': q.id,
                'product_id': q.product_id.id,
                'product_name': q.product_id.name,
                'default_code': q.product_id.default_code or '',
                'location_id': q.location_id.id,
                'location_name': q.location_id.complete_name,
                'uom': q.product_id.uom_id.name if q.product_id.uom_id else '',
                'quantity': q.quantity,
                'reserved_quantity': q.reserved_quantity,
                'available_quantity': q.available_quantity,
            }
            for q in quants
        ]
        return _ok(
            data=items,
            message=f'Tra cứu tồn kho thành công ({len(items)} dòng).',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    # ==================================================================
    # 4. SALES ORDERS API (sale:read / sale:write)
    # ==================================================================
    @http.route('/api/v1/sales', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='sale:read')
    def list_sales(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=30)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = []
        state = (kwargs.get('state') or '').strip()
        if state:
            if state not in ('draft', 'sent', 'sale', 'done', 'cancel'):
                return _err(400, 'INVALID_STATE', "Tham số state phải thuộc: draft, sent, sale, done, cancel.")
            domain.append(('state', '=', state))
        if kwargs.get('partner_id'):
            try:
                domain.append(('partner_id', '=', int(kwargs['partner_id'])))
            except ValueError:
                return _err(400, 'INVALID_PARAM', "Tham số 'partner_id' phải là số nguyên.")
        SaleOrder = request.api_env['sale.order']
        total = SaleOrder.search_count(domain)
        orders = SaleOrder.search(domain, limit=limit, offset=offset, order='date_order desc, id desc')
        return _ok(
            data=[self._serialize_sale_order(o, include_lines=False) for o in orders],
            message=f'Lấy danh sách {len(orders)} đơn hàng thành công.',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    @http.route('/api/v1/sales/<int:order_id>', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='sale:read')
    def get_sale_order(self, order_id, **kwargs):
        order = request.api_env['sale.order'].browse(order_id).exists()
        if not order:
            return _err(404, 'ORDER_NOT_FOUND', f'Không tìm thấy đơn bán hàng ID={order_id}.')
        return _ok(data=self._serialize_sale_order(order, include_lines=True), message='Lấy chi tiết đơn hàng thành công.')

    @http.route('/api/v1/sales', type='http', auth='public', methods=['POST'], csrf=False)
    @api_auth_required(scope='sale:write')
    def create_sale_order(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        partner_id = body.get('partner_id')
        lines = body.get('lines') or body.get('order_line')
        if not partner_id:
            return _err(400, 'MISSING_FIELD', "Thiếu trường bắt buộc 'partner_id'.")
        if not isinstance(lines, list) or len(lines) == 0:
            return _err(400, 'MISSING_LINES', "Trường 'lines' bắt buộc là mảng không rỗng.")
        try:
            partner_id = int(partner_id)
        except (ValueError, TypeError):
            return _err(400, 'INVALID_FIELD', "'partner_id' phải là số nguyên.")
        env = request.api_env
        partner = env['res.partner'].browse(partner_id).exists()
        if not partner:
            return _err(400, 'INVALID_PARTNER', f'Khách hàng partner_id={partner_id} không tồn tại.')
        order_line_cmds = []
        for idx, item in enumerate(lines, start=1):
            if not isinstance(item, dict):
                return _err(400, 'INVALID_LINE', f'Dòng {idx} phải là JSON Object.')
            prod_id = item.get('product_id')
            qty = item.get('quantity', item.get('product_uom_qty'))
            if not prod_id or qty is None:
                return _err(400, 'INVALID_LINE', f"Dòng {idx}: bắt buộc có 'product_id' và 'quantity'.")
            try:
                prod_id, qty = int(prod_id), float(qty)
            except (ValueError, TypeError):
                return _err(400, 'INVALID_LINE', f'Dòng {idx}: product_id và quantity phải là số.')
            if qty <= 0:
                return _err(400, 'INVALID_QUANTITY', f'Dòng {idx}: quantity phải lớn hơn 0.')
            prod = env['product.product'].browse(prod_id).exists()
            if not prod:
                return _err(400, 'INVALID_PRODUCT', f'Dòng {idx}: sản phẩm product_id={prod_id} không tồn tại.')
            line_vals = {'product_id': prod.id, 'product_uom_qty': qty}
            if item.get('price_unit') is not None:
                price = float(item['price_unit'])
                if price < 0:
                    return _err(400, 'INVALID_PRICE', f'Dòng {idx}: price_unit không được âm.')
                line_vals['price_unit'] = price
            if item.get('discount') is not None:
                disc = float(item['discount'])
                if disc < 0 or disc > 100:
                    return _err(400, 'INVALID_DISCOUNT', f'Dòng {idx}: discount phải từ 0..100.')
                line_vals['discount'] = disc
            order_line_cmds.append((0, 0, line_vals))

        create_vals = {
            'partner_id': partner.id,
            'client_order_ref': body.get('client_order_ref') or '',
            'note': body.get('note') or '',
            'order_line': order_line_cmds,
        }
        with env.cr.savepoint():
            order = env['sale.order'].create(create_vals)
            if body.get('confirm') is True:
                order.action_confirm()
        return _ok(data=self._serialize_sale_order(order, include_lines=True), message='Tạo đơn bán hàng thành công.', status=201)

    @http.route('/api/v1/sales/<int:order_id>', type='http', auth='public', methods=['PUT', 'PATCH'], csrf=False)
    @api_auth_required(scope='sale:write')
    def update_sale_order(self, order_id, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        env = request.api_env
        order = env['sale.order'].browse(order_id).exists()
        if not order:
            return _err(404, 'ORDER_NOT_FOUND', f'Không tìm thấy đơn bán hàng ID={order_id}.')
        action = (body.get('action') or '').strip().lower()
        if action and action not in ('confirm', 'cancel'):
            return _err(400, 'INVALID_ACTION', "Tham số 'action' chỉ hỗ trợ: 'confirm' hoặc 'cancel'.")
        update_vals = {}
        if 'client_order_ref' in body:
            update_vals['client_order_ref'] = body['client_order_ref'] or ''
        if 'note' in body:
            update_vals['note'] = body['note'] or ''
        with env.cr.savepoint():
            if update_vals:
                order.write(update_vals)
            if action == 'confirm':
                if order.state not in ('draft', 'sent'):
                    return _err(400, 'INVALID_STATE_TRANSITION', f"Không thể xác nhận đơn ở trạng thái '{order.state}'.")
                order.action_confirm()
            elif action == 'cancel':
                if order.state == 'cancel':
                    return _err(400, 'ALREADY_CANCELLED', 'Đơn hàng đã bị hủy trước đó.')
                order.action_cancel()
        return _ok(data=self._serialize_sale_order(order, include_lines=True), message='Cập nhật đơn bán hàng thành công.')

    # ==================================================================
    # 5. PURCHASE ORDERS API (purchase:read / purchase:write)
    # ==================================================================
    @http.route('/api/v1/purchases', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='purchase:read')
    def list_purchases(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=30)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = []
        state = (kwargs.get('state') or '').strip()
        if state:
            domain.append(('state', '=', state))
        PO = request.api_env['purchase.order']
        total = PO.search_count(domain)
        pos = PO.search(domain, limit=limit, offset=offset, order='date_order desc, id desc')
        return _ok(
            data=[self._serialize_purchase_order(po, include_lines=False) for po in pos],
            message=f'Lấy danh sách {len(pos)} đơn mua hàng thành công.',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    @http.route('/api/v1/purchases/<int:po_id>', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='purchase:read')
    def get_purchase(self, po_id, **kwargs):
        po = request.api_env['purchase.order'].browse(po_id).exists()
        if not po:
            return _err(404, 'PO_NOT_FOUND', f'Không tìm thấy đơn mua hàng ID={po_id}.')
        return _ok(data=self._serialize_purchase_order(po, include_lines=True), message='Lấy chi tiết đơn mua hàng thành công.')

    @http.route('/api/v1/purchases', type='http', auth='public', methods=['POST'], csrf=False)
    @api_auth_required(scope='purchase:write')
    def create_purchase(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        partner_id = body.get('partner_id')
        lines = body.get('lines') or body.get('order_line')
        if not partner_id or not isinstance(lines, list) or not lines:
            return _err(400, 'MISSING_FIELD', "Bắt buộc truyền 'partner_id' (NCC) và mảng 'lines'.")
        env = request.api_env
        vendor = env['res.partner'].browse(int(partner_id)).exists()
        if not vendor:
            return _err(400, 'INVALID_VENDOR', f'Nhà cung cấp ID={partner_id} không tồn tại.')
        line_cmds = []
        for idx, item in enumerate(lines, start=1):
            prod = env['product.product'].browse(int(item['product_id'])).exists()
            qty = float(item.get('quantity', 0))
            if not prod or qty <= 0:
                return _err(400, 'INVALID_LINE', f'Dòng {idx}: product_id hoặc quantity không hợp lệ.')
            line_cmds.append((0, 0, {
                'product_id': prod.id,
                'name': prod.name,
                'product_qty': qty,
                'product_uom': prod.uom_po_id.id or prod.uom_id.id,
                'price_unit': float(item.get('price_unit', prod.standard_price)),
            }))
        with env.cr.savepoint():
            po = env['purchase.order'].create({
                'partner_id': vendor.id,
                'partner_ref': body.get('partner_ref') or '',
                'order_line': line_cmds,
            })
            if body.get('confirm') is True:
                po.button_confirm()
        return _ok(data=self._serialize_purchase_order(po, include_lines=True), message='Tạo đơn mua hàng (RFQ/PO) thành công.', status=201)

    # ==================================================================
    # 6. MANUFACTURING (MRP) API (mrp:read / mrp:write)
    # ==================================================================
    @http.route('/api/v1/manufacturing', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='mrp:read')
    def list_manufacturing(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=30)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = []
        state = (kwargs.get('state') or '').strip()
        if state:
            if state not in ('draft', 'confirmed', 'progress', 'to_close', 'done', 'cancel'):
                return _err(400, 'INVALID_STATE', 'state phải thuộc: draft, confirmed, progress, to_close, done, cancel.')
            domain.append(('state', '=', state))
        Mrp = request.api_env['mrp.production']
        total = Mrp.search_count(domain)
        orders = Mrp.search(domain, limit=limit, offset=offset, order='id desc')
        return _ok(
            data=[self._serialize_mrp_order(mo) for mo in orders],
            message=f'Lấy tiến độ {len(orders)} lệnh sản xuất thành công.',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    @http.route('/api/v1/manufacturing/<int:mo_id>', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='mrp:read')
    def get_manufacturing(self, mo_id, **kwargs):
        mo = request.api_env['mrp.production'].browse(mo_id).exists()
        if not mo:
            return _err(404, 'MO_NOT_FOUND', f'Không tìm thấy lệnh sản xuất ID={mo_id}.')
        return _ok(data=self._serialize_mrp_order(mo), message='Lấy chi tiết lệnh sản xuất thành công.')

    @http.route('/api/v1/manufacturing', type='http', auth='public', methods=['POST'], csrf=False)
    @api_auth_required(scope='mrp:write')
    def create_manufacturing(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        prod_id = body.get('product_id')
        qty = body.get('product_qty', body.get('quantity'))
        if not prod_id or qty is None:
            return _err(400, 'MISSING_FIELD', "Bắt buộc truyền 'product_id' và 'product_qty'.")
        try:
            prod_id, qty = int(prod_id), float(qty)
        except (ValueError, TypeError):
            return _err(400, 'INVALID_FIELD', "'product_id' và 'product_qty' phải đúng kiểu số.")
        if qty <= 0:
            return _err(400, 'INVALID_QUANTITY', "'product_qty' phải lớn hơn 0.")
        env = request.api_env
        prod = env['product.product'].browse(prod_id).exists()
        if not prod:
            return _err(400, 'INVALID_PRODUCT', f'Sản phẩm product_id={prod_id} không tồn tại.')
        vals = {'product_id': prod.id, 'product_qty': qty, 'origin': body.get('origin') or '90S-API-Gateway'}
        if body.get('bom_id'):
            vals['bom_id'] = int(body['bom_id'])
        with env.cr.savepoint():
            mo = env['mrp.production'].create(vals)
            if body.get('confirm') is True:
                mo.action_confirm()
        return _ok(data=self._serialize_mrp_order(mo), message='Tạo lệnh sản xuất thành công.', status=201)

    # ==================================================================
    # 7. PARTNERS API (partner:read / partner:write)
    # ==================================================================
    @http.route('/api/v1/partners', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='partner:read')
    def list_partners(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=30)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = [('active', '=', True)]
        search = (kwargs.get('search') or '').strip()
        if search:
            domain.extend(['|', ('name', 'ilike', search), ('email', 'ilike', search)])
        Partner = request.api_env['res.partner']
        total = Partner.search_count(domain)
        partners = Partner.search(domain, limit=limit, offset=offset, order='id desc')
        data = [
            {
                'id': p.id, 'name': p.name, 'is_company': p.is_company,
                'email': p.email or '', 'phone': p.phone or '',
                'street': p.street or '', 'city': p.city or '', 'vat': p.vat or '',
            }
            for p in partners
        ]
        return _ok(data=data, message=f'Tìm thấy {len(data)} khách hàng/đối tác.', meta={'total': total, 'limit': limit, 'offset': offset})

    @http.route('/api/v1/partners', type='http', auth='public', methods=['POST'], csrf=False)
    @api_auth_required(scope='partner:write')
    def create_partner(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)
        name = (body.get('name') or '').strip()
        if not name:
            return _err(400, 'MISSING_FIELD', "Trường bắt buộc 'name' không được để trống.")
        vals = {
            'name': name,
            'is_company': bool(body.get('is_company', False)),
            'email': body.get('email') or False,
            'phone': body.get('phone') or False,
            'street': body.get('street') or False,
            'city': body.get('city') or False,
        }
        with request.api_env.cr.savepoint():
            partner = request.api_env['res.partner'].create(vals)
        return _ok(
            data={'id': partner.id, 'name': partner.name, 'is_company': partner.is_company, 'email': partner.email or '', 'phone': partner.phone or ''},
            message='Tạo khách hàng/đối tác thành công.',
            status=201,
        )

    # ==================================================================
    # 8. ROAST BATCHES & QR TRACEABILITY API (roast:read)
    # ==================================================================
    @http.route('/api/v1/roast-batches', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='roast:read')
    def list_roast_batches(self, **kwargs):
        limit, offset, page_err = self._parse_pagination(kwargs, default_limit=30)
        if page_err:
            return _err(400, 'INVALID_PAGINATION', page_err)
        domain = []
        if kwargs.get('state'):
            domain.append(('state', '=', kwargs['state'].strip()))
        Batch = request.api_env['coffee90s.roast.batch']
        total = Batch.search_count(domain)
        batches = Batch.search(domain, limit=limit, offset=offset, order='roast_date desc, id desc')
        return _ok(
            data=[self._serialize_roast_batch(b) for b in batches],
            message=f'Lấy danh sách {len(batches)} mẻ rang thành công.',
            meta={'total': total, 'limit': limit, 'offset': offset},
        )

    @http.route('/api/v1/roast-batches/<int:batch_id>', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='roast:read')
    def get_roast_batch(self, batch_id, **kwargs):
        batch = request.api_env['coffee90s.roast.batch'].browse(batch_id).exists()
        if not batch:
            return _err(404, 'BATCH_NOT_FOUND', f'Không tìm thấy mẻ rang ID={batch_id}.')
        return _ok(data=self._serialize_roast_batch(batch), message='Lấy chi tiết mẻ rang thành công.')

    # ==================================================================
    # 9. EXECUTIVE KPI SUMMARY API (sale:read) — cho Google Sheets & AI Assistant
    # ==================================================================
    @http.route('/api/v1/summary', type='http', auth='public', methods=['GET', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='sale:read')
    def executive_summary(self, **kwargs):
        env = request.api_env(su=True)
        sos = env['sale.order'].search([('state', 'in', ('sale', 'done'))])
        pos = env['purchase.order'].search([('state', 'in', ('purchase', 'done'))])
        mos = env['mrp.production'].search([])
        batches = env['coffee90s.roast.batch'].search([])

        monthly_rev = {}
        customer_rev = {}
        for o in sos:
            mkey = o.date_order.strftime('%Y-%m') if o.date_order else 'unknown'
            monthly_rev[mkey] = monthly_rev.get(mkey, 0.0) + o.amount_untaxed
            cname = o.partner_id.name if o.partner_id else 'Khách lẻ'
            customer_rev[cname] = customer_rev.get(cname, 0.0) + o.amount_untaxed

        top_customers = sorted(customer_rev.items(), key=lambda x: x[1], reverse=True)[:5]

        # Kiểm tra cảnh báo tồn kho so với Reordering Rules
        low_stock_alerts = []
        for rule in env['stock.warehouse.orderpoint'].search([]):
            prod = rule.product_id
            if prod.qty_available <= rule.product_min_qty * 1.3:
                low_stock_alerts.append({
                    'default_code': prod.default_code or '',
                    'product_name': prod.name,
                    'qty_available': prod.qty_available,
                    'min_qty': rule.product_min_qty,
                    'max_qty': rule.product_max_qty,
                    'status': 'CRITICAL' if prod.qty_available < rule.product_min_qty else 'WATCH',
                })

        # Hóa đơn chưa thanh toán
        unpaid_invs = env['account.move'].search([
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('payment_state', 'in', ('not_paid', 'partial')),
        ])

        return _ok(
            data={
                'sales': {
                    'order_count': len(sos),
                    'total_untaxed_vnd': round(sum(sos.mapped('amount_untaxed')), 0),
                    'total_incl_tax_vnd': round(sum(sos.mapped('amount_total')), 0),
                    'monthly_untaxed_vnd': dict(sorted(monthly_rev.items())),
                    'top_customers': [{'name': k, 'revenue_vnd': round(v, 0)} for k, v in top_customers],
                },
                'purchase': {
                    'order_count': len(pos),
                    'total_untaxed_vnd': round(sum(pos.mapped('amount_untaxed')), 0),
                },
                'manufacturing': {
                    'total_orders': len(mos),
                    'done_orders': len(mos.filtered(lambda m: m.state == 'done')),
                    'active_orders': len(mos.filtered(lambda m: m.state in ('confirmed', 'progress'))),
                },
                'roast_qc': {
                    'total_batches': len(batches),
                    'approved_batches': len(batches.filtered(lambda b: b.state == 'approved')),
                    'avg_loss_pct': round(sum(batches.mapped('loss_rate_pct')) / len(batches), 2) if batches else 0.0,
                    'avg_sca_score': (
                        round(sum(b.latest_cupping_score for b in batches if b.latest_cupping_score > 0) /
                              len(batches.filtered(lambda b: b.latest_cupping_score > 0)), 2)
                        if batches.filtered(lambda b: b.latest_cupping_score > 0) else 0.0
                    ),
                },
                'receivables': {
                    'unpaid_invoice_count': len(unpaid_invs),
                    'total_residual_vnd': round(sum(unpaid_invs.mapped('amount_residual')), 0),
                    'unpaid_invoices': [
                        {
                            'id': inv.id,
                            'name': inv.name,
                            'partner': inv.partner_id.name,
                            'amount_total': inv.amount_total,
                            'amount_residual': inv.amount_residual,
                            'payment_state': inv.payment_state,
                        }
                        for inv in unpaid_invs[:10]
                    ],
                },
                'low_stock_watch': low_stock_alerts,
            },
            message='Tổng hợp KPI điều hành 90S Coffee thành công.',
        )

    # ==================================================================
    # 10. INCOMING VIETQR PAYMENT WEBHOOK (sale:write)
    # ==================================================================
    @http.route('/api/v1/webhooks/vietqr-payment', type='http', auth='public', methods=['POST', 'OPTIONS'], csrf=False)
    @api_auth_required(scope='sale:write')
    def vietqr_payment_webhook(self, **kwargs):
        body, err = _parse_json_body()
        if err:
            return _err(400, 'INVALID_JSON', err)

        invoice_id = body.get('invoice_id')
        invoice_name = (body.get('invoice_name') or '').strip()
        transaction_ref = (body.get('transaction_ref') or '').strip()
        amount = body.get('amount')

        if not (invoice_id or invoice_name) or not transaction_ref or amount is None:
            return _err(
                400,
                'MISSING_FIELD',
                "Webhook bắt buộc có ('invoice_id' hoặc 'invoice_name'), 'transaction_ref' và 'amount'.",
            )
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            return _err(400, 'INVALID_AMOUNT', "'amount' phải là kiểu số.")
        if amount <= 0:
            return _err(400, 'INVALID_AMOUNT', "'amount' phải lớn hơn 0.")

        env = request.api_env(su=True)
        Move = env['account.move']
        inv = Move.browse(int(invoice_id)).exists() if invoice_id else Move.search([('name', '=', invoice_name), ('move_type', '=', 'out_invoice')], limit=1)
        if not inv or inv.move_type != 'out_invoice':
            return _err(404, 'INVOICE_NOT_FOUND', 'Không tìm thấy hóa đơn khách hàng tương ứng.')
        if inv.state != 'posted':
            return _err(400, 'INVOICE_NOT_POSTED', f'Hóa đơn {inv.name} chưa được vào sổ (state={inv.state}).')

        payment_created = False
        if inv.payment_state != 'paid' and inv.amount_residual > 0:
            bank_journal = env['account.journal'].search([('type', '=', 'bank'), ('company_id', '=', inv.company_id.id)], limit=1)
            pay_amt = min(amount, inv.amount_residual)
            if bank_journal and pay_amt > 0:
                with env.cr.savepoint():
                    pmt_wiz = env['account.payment.register'].with_context(
                        active_model='account.move', active_ids=inv.ids
                    ).create({
                        'journal_id': bank_journal.id,
                        'amount': pay_amt,
                        'communication': f'VietQR {transaction_ref} - {inv.name}',
                    })
                    pmt_wiz.action_create_payments()
                    payment_created = True

        inv.message_post(
            body=(
                f'<b>[VietQR Webhook]</b> Ghi nhận giao dịch chuyển khoản <code>{transaction_ref}</code> '
                f'số tiền <b>{amount:,.0f} VNĐ</b>. Trạng thái thanh toán: <b>{inv.payment_state}</b> '
                f'(Còn nợ: {inv.amount_residual:,.0f} VNĐ).'
            )
        )
        return _ok(
            data={
                'invoice_id': inv.id,
                'invoice_name': inv.name,
                'partner_name': inv.partner_id.name,
                'transaction_ref': transaction_ref,
                'received_amount': amount,
                'payment_registered': payment_created,
                'payment_state': inv.payment_state,
                'amount_residual': inv.amount_residual,
            },
            message='Xử lý VietQR Payment Webhook thành công.',
            status=200,
        )
