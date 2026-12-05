# -*- coding: utf-8 -*-
{
    'name': '90S Coffee - RESTful API Gateway (Token & RBAC)',
    'version': '17.0.1.0.0',
    'category': 'Technical/API',
    'summary': 'RESTful JSON API Gateway with API Key/JWT Token Management, 14 Granular RBAC Scopes, Access Logging & VietQR Payment Webhook for 90S Coffee (Odoo 17)',
    'description': """
90S Coffee RESTful API Gateway (Task T31 - IS336.R12 - Nhóm 01 - Odoo 17.0)
===========================================================================
Module cung cấp hệ thống HTTP RESTful JSON API cho các hệ thống bên ngoài
(Website TMĐT, AI Executive Assistant, Google Sheets Dashboard, VietQR Payment Gateway, POS/Mobile App)
tích hợp an toàn với Odoo 17 ERP của 90S Coffee:

- Quản lý Token trực tiếp trên giao diện Odoo UI:
  * Hỗ trợ 2 chuẩn xác thực: API Key (90s_live_...) và JWT (HS256).
  * Lưu trữ bảo mật bằng hàm băm SHA-256 (chỉ hiển thị plaintext duy nhất 1 lần qua Wizard).
  * Xoay vòng (Rotate), Gia hạn (Renew/Extend) và Thu hồi tức thì (Revoke).
  * Giới hạn tốc độ gọi (Rate Limit/phút) và danh sách IP được phép (IP Whitelist).
- Phân quyền chi tiết theo vai trò/phạm vi (14 RBAC Scopes):
  * Read/Write tách biệt cho: Products, Inventory, Sales, Purchase, Manufacturing (MRP), Partners, Roast Batches.
- Nhật ký truy cập (Access Logging) & Chuẩn mã HTTP RESTful:
  * Ghi nhận 100% request (kể cả 400, 401, 403, 404, 429, 500) kèm thời gian phản hồi (ms).
- Cổng Incoming Webhook VietQR (/api/v1/webhooks/vietqr-payment) tự động đối soát thanh toán hóa đơn.
    """,
    'author': 'Nhóm 01 - IS336.R12 (Lê Phong Nhã - 24521222)',
    'website': 'https://90scoffee.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'sale_management',
        'purchase',
        'stock',
        'mrp',
        'account',
        'coffee90s_roast_traceability',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/api_token_wizard_views.xml',
        'views/api_access_log_views.xml',
        'views/api_token_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
