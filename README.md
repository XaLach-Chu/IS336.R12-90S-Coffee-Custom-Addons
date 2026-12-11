# 90S Coffee – Đồ án ERP (IS336.R12, Nhóm 01)

Triển khai Odoo 20.0+e (edu cloud) cho 90S Coffee: `https://edu-uit-erp-90s-coffee.odoo.com`, database `edu-uit-erp-90s-coffee`.

| Thành viên | MSSV | Phụ trách |
|---|---|---|
| Lê Phong Nhã (nhóm trưởng) | 24521222 | Bán hàng (O2C) |
| Châu Gia An | 24520037 | Mua hàng (P2P) |
| Nguyễn Phước An | 24520064 | Kho |
| Nguyễn Vân Thụy Trang | 24521818 | Sản xuất |

## Cấu trúc
- `master_data/`: dữ liệu nền (CSV) và `HUONG_DAN_IMPORT.md`.
- `api_scripts/import_all.py`: import dữ liệu nền qua JSON-2 (API key đặt trong biến môi trường `ODOO_API_KEY`, không ghi vào file).
- `deliverables/`: báo cáo, BPMN, kịch bản và hướng dẫn quay video; `deliverables/tools/` là script sinh ra chúng.
- `Yêu cầu đồ án môn học-20261211/`: đề bài và mẫu báo cáo.
