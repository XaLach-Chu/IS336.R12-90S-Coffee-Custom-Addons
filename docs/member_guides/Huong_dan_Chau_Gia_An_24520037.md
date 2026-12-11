# HƯỚNG DẪN ĐỌC HIỂU, DEMO & QUAY VIDEO CÁ NHÂN — CHÂU GIA AN (MSSV: 24520037)

- **Vai trò:** Trưởng phòng Mua hàng (Purchase) & Phụ trách TMĐT / Tích hợp Hệ thống ngoài
- **Tài khoản Odoo phòng ban:** `24520037@gm.uit.edu.vn` (uid=29 — `purchase.group_purchase_manager`)
- **Các Task đảm nhận:** `T04`, `T09`, `T10`, `T16 (Video)`, `T22`, `T25`, `T29`

---

## 1. Bản đồ File bạn Phụ trách trong Repo & Google Drive

| Task | Nội dung | Vị trí trong Repo (`IS336.R12-90S-Coffee-Custom-Addons`) | Thư mục Google Drive |
| :-: | :--- | :--- | :--- |
| T04 | Cấu hình Mail SMTP & Tùy chỉnh Document Layout 90S Coffee | `docker-compose.yml` (Mailpit `:8025/:1025`), `master_data/seed_odoo17.py` | `01_Case_Study_va_Cai_dat_Odoo/` |
| T09–T10 | Quy trình Mua hàng (Purchase - P2P) BPMN Camunda Desktop & Thực hiện | `bpmn/QT2_MuaHang_P2P.bpmn` + `.png` | `02_Quy_trinh_Nghiep_vu_BPMN/2.2_Mua_hang_Purchase_P2P/` |
| T22 | Website eCommerce 90S Coffee đồng bộ Sales | `master_data/setup_web_auto_filters.py`, `docs/screenshots/01_website_shop.png`, `02_website_about.png` | `04_Du_lieu_Bao_cao_Website_Automation/` |
| T25 | API Cá nhân: Purchase (`purchase.order`) | `api_scripts/T25_purchase_api_24520037/purchase_api_demo.py`, `docs/apis/Purchase API - 24520037 - Châu Gia An.docx` | `05_API_va_Tich_hop_He_thong/` |
| T29 | **Tích hợp 03 Hệ thống Ngoài qua API & Webhook** | `integrations/sys1_telegram_discord_webhook/`, `sys2_google_sheets_sync/`, `sys3_vietqr_payment_webhook/` | `05_API_va_Tich_hop_He_thong/` |

---

## 2. Giải thích Chuyên sâu để Đọc hiểu & Trả lời Vấn đáp

### 2.1. Quy trình Mua hàng (Purchase - P2P) — `QT2_MuaHang_P2P.bpmn`
- **2 Pool tương tác:** `Nhà cung cấp` (Vựa Nhân Xanh Pleiku, HTX Cầu Đất Xanh, HTX Đắk Lắk, Bao Bì Á Châu...) và `90S Coffee` (4 Lane: Kho/SX → Mua hàng → Kho & QC → Kế toán).
- **Luồng chuẩn:** Tồn dưới mức Min (`Reordering Rules`) hoặc thiếu NVL khi lập MO → Tạo **RFQ** & gửi Email cho NCC → NCC báo giá đạt → Duyệt & Xác nhận **PO** (`Confirm Order`) → Kho nhận hàng & đo độ ẩm hạt nhân xanh (QC) → **Validate Receipt** nhập đúng vị trí (`Kho Nhân xanh` / `Kho Bao bì`) → Kế toán đối chiếu 3 chiều (`PO – Receipt – Vendor Bill`) → Tạo & Post **Vendor Bill** → Thanh toán NCC (`Register Payment`).
- **2 Ngoại lệ:** (1) Giá NCC quá cao → Hủy RFQ (`Cancel`) chọn NCC khác; (2) NCC giao thiếu hoặc hạt lỗi → tạo **Backorder** cho phần giao thiếu hoặc bấm **Return** trả hàng lỗi.

### 2.2. Website Doanh nghiệp 90S Coffee (T22)
- Cài đặt module `website` + `website_sale` trên Odoo 17, đồng bộ Logo 90S Coffee, song ngữ Anh–Việt, tiền tệ VNĐ.
- Đã publish **15 sản phẩm & dịch vụ** vào 4 danh mục (`Cà phê Rang Xay 250g`, `1kg`, `Dịch vụ OEM & Thiết kế`, `Quà tặng 90S`).
- Các đường dẫn demo trực tiếp: `http://localhost:8069/shop`, `/ve-90s-coffee`, `/trace`, `/contactus`.
- Đơn đặt hàng mẫu từ Website đồng bộ thẳng vào phân hệ Sales: **`S00045`** (`website_id=1`, mua 4 gói Đỉnh Vị 250g + tặng 1 Ly thủy tinh 90S giá 0đ).

### 2.3. API Cá nhân Purchase `purchase.order` (T25)
- Chạy lệnh: `python api_scripts/T25_purchase_api_24520037/purchase_api_demo.py`
- Script xác thực qua XML-RPC bằng tài khoản `24520037@gm.uit.edu.vn` (`uid=29`), truy vấn `HTX Cà Phê Cầu Đất Xanh`, tạo RFQ mua 50kg `NX-ARA-S16` + 50kg `NX-MOKA-S18`, gọi `button_confirm()` chuyển sang `state=purchase` → sinh đơn **`P00041` (`25.850.000 VNĐ`)**, sau đó đọc đối chiếu qua JSON-RPC `/jsonrpc`.

### 2.4. Kiến trúc Tích hợp 03 Hệ thống Ngoài (T29 — Kết hợp CẢ API & Webhook!)
1. **Hệ thống #1 — Telegram / Discord Real-time Alert (`sys1_telegram_discord_webhook/webhook_relay_server.py`):**
   - **Cơ chế:** **Outgoing Webhook** từ Odoo 17 Automation Rule #2 (`http://host.docker.internal:5051/webhook/odoo`).
   - **Cách chạy demo:** Mở terminal chạy `python integrations/sys1_telegram_discord_webhook/webhook_relay_server.py` → vào Odoo xác nhận 1 Sales Order bất kỳ → mở `http://localhost:5051/` sẽ thấy ngay sự kiện JSON từ Odoo và tin nhắn tiếng Việt đã định dạng (nếu điền `TELEGRAM_BOT_TOKEN` hoặc `DISCORD_WEBHOOK_URL` vào `.env.tokens` sẽ bắn thẳng lên app Telegram/Discord thật!).
2. **Hệ thống #2 — Google Sheets Live Dashboard (`sys2_google_sheets_sync/sync_odoo_to_gsheets.py`):**
   - **Cơ chế:** **REST API Pull** gọi `coffee90s_api_gateway` (`/api/v1/summary`, `/api/v1/inventory`, `/api/v1/roast-batches`) bằng `READONLY_API_KEY`.
   - **Cách chạy demo:** `python integrations/sys2_google_sheets_sync/sync_odoo_to_gsheets.py` → xuất 4 bảng CSV/JSON và hỗ trợ đẩy tự động sang Google Sheets thông qua `apps_script_receiver.gs` (đã đồng bộ sẵn 01 Google Sheet Live trên Drive `05_API_va_Tich_hop_He_thong/`!).
3. **Hệ thống #3 — Cổng Thanh toán VietQR & Incoming Payment Webhook (`sys3_vietqr_payment_webhook/vietqr_gateway.py`):**
   - **Cơ chế:** **External API** (`img.vietqr.io`) + **Incoming Webhook** (`POST /api/v1/webhooks/vietqr-payment`).
   - **Cách chạy demo:** Chạy `python integrations/sys3_vietqr_payment_webhook/vietqr_gateway.py --simulate-paid --amount 1000000` → mở `vietqr_checkout.html` xem mã QR chuyển khoản thật, đồng thời vào Odoo mở hóa đơn `INV/2026/00022` thấy tự động gạch nợ 1.000.000 VNĐ và có dòng log `[VietQR Webhook]` trong Chatter!

---

## 3. Kịch bản Quay Video Cá nhân (Task T16)
- **Tên file BẮT BUỘC:** `Thao tác ERP - 24520037 - Châu Gia An.mp4`
- **Yêu cầu:** OBS Studio toàn màn hình, **rõ mặt (Webcam) + giọng nói đồng bộ**, chạy trên bản Odoo do chính bạn cài đặt (`docker compose up -d`).
1. **[00:00 – 01:30] Chứng minh Odoo tự cài:** Mở `docker ps`, đăng nhập Admin trên `localhost:8069`, mở `Settings → Users` cho thấy Avatar, Công ty 90S Coffee, tiền tệ VNĐ, Anh–Việt.
2. **[01:30 – 03:30] Thiết lập căn bản (nhấn mạnh phần bạn làm):** Mở `Settings → Document Layout` (Logo & màu 90S), `Technical → Outgoing Mail Servers` (SMTP Mailpit/Gmail), mở `Purchase → Products` và `Vendors`.
3. **[03:30 – 07:30] Thực hiện trọn vẹn Quy trình Mua hàng (Purchase - P2P):**
   - Tạo RFQ mới cho `Vựa Nhân Xanh Pleiku`, chọn `Nhân xanh Robusta S18` (SL: 100 kg, giá 95.000 đ/kg).
   - Bấm **Send by Email** (mở Mailpit `http://localhost:8025` chứng minh email RFQ gửi thành công).
   - Bấm **Confirm Order** thành PO → bấm **Receive Products (Receipt)** → chọn đích `90S/Stock/Kho Nhân xanh` → bấm **Validate** (có thể minh họa nhập 80 kg để tạo Backorder 20 kg hoặc nhập đủ 100 kg).
   - Quay lại PO bấm **Create Bill** → điền Bill Date → **Confirm** → **Register Payment** (`Paid`).
4. **[07:30 – 08:30] Show nhanh Website `/shop` & kết thúc chào giảng viên.**

---

## 4. Bộ Câu hỏi Vấn đáp Thường gặp (Châu Gia An)
1. **Đối chiếu 3 chiều (3-way matching) trong Mua hàng trên Odoo hoạt động thế nào?** → So khớp 3 chứng từ: Số lượng/Đơn giá đặt trên **PO** ↔ Số lượng thực nhận trên **Receipt** ↔ Số lượng/Số tiền trên **Vendor Bill** (đặt chính sách Control Policy = On Received Quantities để tránh thanh toán cho hàng chưa nhận).
2. **Phân biệt API và Webhook trong 3 hệ thống em tích hợp?** → **API (Pull/Push chủ động):** Google Sheets Sync chủ động gọi `GET /api/v1/summary` lấy dữ liệu định kỳ; VietQR gọi `img.vietqr.io`. **Webhook (Event-driven thời gian thực):** Odoo Automation Rule chủ động bắn HTTP POST sang Relay Telegram ngay khi đơn hàng xác nhận (Outgoing Webhook), và cổng ngân hàng bắn HTTP POST ngược vào `/api/v1/webhooks/vietqr-payment` khi khách chuyển khoản xong (Incoming Webhook).
3. **Tại sao đơn đặt từ Website `/shop` tự xuất hiện trong Sales?** → Vì `website_sale` kế thừa trực tiếp model `sale.order` (gắn `website_id=1`), chia sẻ chung bảng sản phẩm, tồn kho và bảng giá với phân hệ Sales mà không cần đồng bộ qua trung gian.
