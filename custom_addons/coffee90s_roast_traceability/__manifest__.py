# -*- coding: utf-8 -*-
{
    'name': '90S Coffee - Quản lý Mẻ Rang, QC Cupping & Truy xuất QR',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Quality',
    'summary': 'Quản lý Lô/Mẻ rang, kiểm soát hao hụt nhiệt, chấm điểm QC Cupping chuẩn SCA, in tem QR PDF và cổng Truy xuất nguồn gốc Farm-to-Cup cho 90S Coffee',
    'description': """
90S Coffee — Roast Batch Management, QC Cupping & Farm-to-Cup QR Traceability (Task T30 - IS336.R12 - Nhóm 01)
=============================================================================================================
Custom Module chức năng chuyên biệt cho doanh nghiệp sản xuất và rang xay cà phê 90S Coffee:

1. Quản lý Hồ sơ Rang (Roast Profile):
   - Lưu trữ công thức nhiệt độ, thời gian, ngưỡng hao hụt chuẩn (14%-19%), ghi chú hương vị và hướng dẫn pha chế (kể cả công thức riêng của khách gia công OEM/ODM).
2. Quản lý Mẻ Rang (Roast Batch - coffee90s.roast.batch):
   - Liên kết trực tiếp với Lệnh sản xuất (mrp.production) và Đơn bán hàng (sale.order).
   - Tự động tính trọng lượng hao hụt (kg), tỷ lệ hao hụt nhiệt (%) và cảnh báo tức thì nếu vượt ngưỡng định mức.
   - Quy trình phê duyệt chặt chẽ: Nháp -> Đang rang -> Chờ QC -> Đạt chuẩn / Không đạt.
   - Tự động sinh mã QR Code truy xuất nguồn gốc gắn trên từng lô rang.
3. Kiểm soát chất lượng Cupping chuẩn SCA (coffee90s.cupping.test):
   - Chấm điểm 10 tiêu chí cảm quan (thang điểm 100), kiểm soát độ ẩm hạt & số hạt lỗi, tự động phân hạng Specialty / Premium / Commercial / Rejected.
4. Báo cáo PDF Tem QR Code & Cổng Web Truy xuất nguồn gốc (/trace/<batch_code>):
   - In tem nhãn QR trực tiếp từ Odoo (QWeb PDF).
   - Khách hàng B2B/B2C quét QR để tra cứu minh bạch nguồn gốc nông trại, ngày rang, điểm Cupping và hướng dẫn pha chế.
    """,
    'author': 'Nhóm 01 - IS336.R12 (Nguyễn Phước An - 24520064)',
    'website': 'https://90scoffee.vn/',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'mrp',
        'stock',
        'sale_management',
        'website',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/roast_profile_data.xml',
        'report/roast_qr_label_report.xml',
        'views/roast_profile_views.xml',
        'views/cupping_test_views.xml',
        'views/roast_batch_views.xml',
        'views/mrp_sale_inherit_views.xml',
        'views/trace_templates.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
