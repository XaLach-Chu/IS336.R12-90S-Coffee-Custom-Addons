# IS336.R12 — Đồ án ERP Nhóm 01: Triển khai Odoo 17 ERP cho 90S Coffee

- **Môn học:** Hoạch định Nguồn lực Doanh nghiệp (ERP — Mã lớp `IS336.R12`)
- **Giảng viên hướng dẫn:** ThS. Văn Đức Sơn Hà
- **Doanh nghiệp Case Study:** Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S (**90S Coffee** — `https://90scoffee.vn/`)
- **Nền tảng triển khai:** **Odoo Community 17.0** + **PostgreSQL 15** + **Mailpit SMTP** (Docker Compose)

## Thành viên Nhóm 01 & Phân công chính

| STT | MSSV | Họ và tên | Quy trình phụ trách | API Cá nhân | Hạng mục Kỹ thuật chính |
| :-: | :---: | :--- | :--- | :--- | :--- |
| 1 | `24521222` | **Lê Phong Nhã** *(Nhóm trưởng)* | QT1: Bán hàng (Sales O2C) | `sale.order` (T24) | Setup Odoo/Users/Avatar, Khám phá API nhóm (T23), **Module API Gateway — Token & 14 RBAC Scopes** (T31), Tóm tắt ≤ 2 trang & QA |
| 2 | `24520037` | **Châu Gia An** | QT2: Mua hàng (Purchase P2P) | `purchase.order` (T25) | Mail SMTP & Document Layout, **Website eCommerce 90S Coffee** (T22), **Tích hợp 3 hệ thống ngoài qua API & Webhook** (T29) |
| 3 | `24520064` | **Nguyễn Phước An** | QT3: Quản lý Kho (Inventory) | `stock.quant` / `stock.picking` (T26) | Master Data & Import/Export CSV–Excel (T19), **Automation Rules** (T28), **Custom Module Quản lý Mẻ Rang, QC Cupping & Truy xuất QR** (T30) |
| 4 | `24521818` | **Nguyễn Thụy Vân Trang** | QT4: Sản xuất (Manufacturing MRP) | `mrp.bom` / `mrp.production` (T27) | Bộ lọc `Save Current Search` (T20), Báo cáo Pivot/Graph (T21), **Trợ lý AI Điều hành + Farm-to-Cup QR** (T32), Biên tập `Report - Nhóm 01.docx` |

## Cấu trúc Thư mục Repository

```text
IS336.R12-90S-Coffee-Custom-Addons/
├── docker-compose.yml                  # Odoo 17.0 (:8069) + PostgreSQL 15 + Mailpit SMTP (:8025/:1025)
├── .env.tokens.example                 # Mẫu cấu hình API Key / Token / Webhook
├── master_data/                        # Bộ CSV chuẩn hóa 00..14 + script tự động hóa seed_odoo17.py
├── custom_addons/                      # Mount trực tiếp vào /mnt/extra-addons của Odoo 17 Docker
│   ├── coffee90s_roast_traceability/   # [T30] Custom Module chức năng: Mẻ Rang, Hao hụt, QC SCA & QR (/trace)
│   └── coffee90s_api_gateway/          # [T31] Custom Module API: API Key/JWT, 14 RBAC Scopes, Logs & VietQR Webhook
├── api_scripts/                        # [T23–T27] Script khám phá API nhóm + 4 API cá nhân + Postman Collections
├── integrations/                       # [T29 & T32] Tích hợp 3 hệ thống ngoài & Trợ lý AI Điều hành
│   ├── sys1_telegram_discord_webhook/  # Hệ thống #1: Odoo Outgoing Webhook -> Telegram/Discord Relay (:5051)
│   ├── sys2_google_sheets_sync/        # Hệ thống #2: Đồng bộ KPI & Tồn kho Odoo 17 -> Google Sheets
│   ├── sys3_vietqr_payment_webhook/    # Hệ thống #3: Sinh VietQR & Incoming Payment Webhook gạch nợ hóa đơn
│   └── ai_assistant_90scoffee/         # [T32] Web App Trợ lý AI hỏi đáp tiếng Việt gọi live API Gateway (:5052)
├── bpmn/                               # [T07–T14] 5 sơ đồ BPMN 2.0 chuẩn Camunda Modeler Desktop (.bpmn + .png)
├── docs/                               # Báo cáo .docx, biểu đồ, ảnh chụp minh chứng & 4 hướng dẫn cá nhân
│   └── member_guides/                  # Hướng dẫn đọc hiểu code, vấn đáp & kịch bản quay Video cho từng thành viên
└── exports/                            # File CSV/XLSX kiểm chứng Export (T19) & 2 file .zip đóng gói Module (T30, T31)
```

## Hướng dẫn Khởi chạy Nhanh (Docker)

```powershell
# 1. Tạo file .env (POSTGRES_PASSWORD=12345) và khởi chạy Odoo 17 + PostgreSQL 15 + Mailpit
docker compose up -d

# 2. Cài đặt 2 Custom Modules (sau khi đã tạo DB 90s_coffee)
docker exec 90s-coffee-odoo /entrypoint.sh odoo -d 90s_coffee -i website,website_sale,base_automation,coffee90s_roast_traceability,coffee90s_api_gateway --stop-after-init --no-http
docker restart 90s-coffee-odoo

# 3. Truy cập các giao diện:
#    - Odoo 17 ERP & Website Shop: http://localhost:8069  |  http://localhost:8069/shop
#    - Cổng Truy xuất Nguồn gốc QR: http://localhost:8069/trace
#    - Hộp thư Mailpit SMTP Local: http://localhost:8025
#    - Kiểm thử API Gateway (16/16 test cases): python api_scripts/test_api_gateway_odoo17.py
#    - Chạy Webhook Relay (#1): python integrations/sys1_telegram_discord_webhook/webhook_relay_server.py
#    - Chạy Trợ lý AI Điều hành (T32): python integrations/ai_assistant_90scoffee/app.py
```

Xem chi tiết hướng dẫn từng cá nhân tại thư mục [`docs/member_guides/`](docs/member_guides/).
