# 90S Coffee — RESTful API Gateway (`coffee90s_api_gateway`) — Odoo 17.0

Module Custom API cho **Odoo 17.0** — Đồ án môn học **IS336.R12 (ERP)** — **Nhóm 01** (Doanh nghiệp **90S Coffee**).
Sinh viên phụ trách chính: **Lê Phong Nhã (MSSV: 24521222)**.

## Tính năng cốt lõi
1. **Quản lý Token trực tiếp trên Odoo UI (`coffee90s.api.token`)**:
   - Hỗ trợ **API Key** (`90s_live_...`) và **JWT (HS256)**.
   - Chỉ hiển thị plaintext duy nhất 1 lần qua Wizard khi phát hành/xoay vòng; lưu trữ bảo mật bằng mã băm **SHA-256** trong PostgreSQL.
   - Đầy đủ thao tác: **Phát hành**, **Xoay vòng (Rotate)**, **Gia hạn (Renew)**, **Thu hồi tức thì (Revoke)**, **IP Whitelist**, **Rate Limiting** & Cron tự động đánh dấu hết hạn.
2. **Phân quyền chi tiết (14 RBAC Scopes)**:
   - `product:read/write`, `inventory:read/write`, `sale:read/write`, `purchase:read/write`, `mrp:read/write`, `partner:read/write`, `roast:read/write`.
3. **Nhật ký truy cập (`coffee90s.api.log`) & Chuẩn mã HTTP**:
   - Ghi nhận 100% request (thời gian, endpoint, method, IP, thời lượng ms, HTTP status, mã lỗi).
   - Chuẩn mã HTTP: `200`, `201`, `400`, `401`, `403`, `404`, `429`, `500`.

## Danh sách Endpoints (`/api/v1/*`)
- `GET /api/v1/health` (Public)
- `GET /api/v1/auth/me` (Any valid token)
- `GET /api/v1/products`, `GET /api/v1/products/<id>`, `POST /api/v1/products`
- `GET /api/v1/inventory`
- `GET /api/v1/sales`, `GET /api/v1/sales/<id>`, `POST /api/v1/sales`, `PUT /api/v1/sales/<id>`
- `GET /api/v1/purchases`, `GET /api/v1/purchases/<id>`, `POST /api/v1/purchases`
- `GET /api/v1/manufacturing`, `GET /api/v1/manufacturing/<id>`, `POST /api/v1/manufacturing`
- `GET /api/v1/partners`, `POST /api/v1/partners`
- `GET /api/v1/roast-batches`, `GET /api/v1/roast-batches/<id>`
- `GET /api/v1/summary` (KPI Dashboard & AI Executive Assistant)
- `POST /api/v1/webhooks/vietqr-payment` (Incoming VietQR Payment Reconciliation Webhook)
