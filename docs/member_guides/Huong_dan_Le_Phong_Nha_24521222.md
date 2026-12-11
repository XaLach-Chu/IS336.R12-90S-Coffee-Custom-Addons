# HƯỚNG DẪN ĐỌC HIỂU, DEMO & QUAY VIDEO CÁ NHÂN — LÊ PHONG NHÃ (MSSV: 24521222)

- **Vai trò:** Nhóm trưởng (PM) / Trưởng phòng Kinh doanh (Sales) & Quản trị Kỹ thuật Odoo 17
- **Tài khoản Odoo phòng ban:** `24521222@gm.uit.edu.vn` (uid=28) | Admin chính chủ: `lephongnha269@gmail.com` (uid=2)
- **Các Task đảm nhận:** `T02`, `T03`, `T07`, `T08`, `T15 (Video)`, `T23`, `T24`, `T31`, `T35`, `T36`

---

## 1. Bản đồ File bạn Phụ trách trong Repo & Google Drive

| Task | Nội dung | Vị trí trong Repo (`IS336.R12-90S-Coffee-Custom-Addons`) | Thư mục Google Drive |
| :-: | :--- | :--- | :--- |
| T02–T03 | Setup Docker Odoo 17, VNĐ, Song ngữ, Avatar Admin, Phân quyền 4 Users | `docker-compose.yml`, `master_data/seed_odoo17.py`, `master_data/users.csv` | `01_Case_Study_va_Cai_dat_Odoo/` |
| T07–T08 | Quy trình Bán hàng (Sales - O2C) BPMN Camunda Desktop & Thực hiện | `bpmn/QT1_BanHang_O2C.bpmn` + `.png` | `02_Quy_trinh_Nghiep_vu_BPMN/2.1_Ban_hang_Sales_O2C/` |
| T23 | Khám phá API/Webhook Odoo 17 (Nhóm) | `api_scripts/common_explore_api/explore_odoo_api.py` | `05_API_va_Tich_hop_He_thong/` |
| T24 | API Cá nhân: Sales (`sale.order`) | `api_scripts/T24_sales_api_24521222/sales_api_demo.py`, `docs/apis/Sales API - 24521222 - Lê Phong Nhã.docx` | `05_API_va_Tich_hop_He_thong/` |
| T31 | **Custom Module API Gateway (Token & 14 RBAC Scopes)** | `custom_addons/coffee90s_api_gateway/`, `api_scripts/test_api_gateway_odoo17.py`, `exports/module_api_Nhom01.zip`, `docs/Module API - Nhóm 01.docx` | `06_Lap_trinh_Module_Moi/6.2_Module_API_Token_PhanQuyen/` |
| T35–T36 | Tóm tắt báo cáo ≤ 2 trang A4 (đầu Report) & Nghiệm thu nộp bài | `docs/Report - Nhóm 01.docx` | `08_Nop_bai_Chinh_thuc_Final/` |

---

## 2. Giải thích Chuyên sâu để Đọc hiểu & Trả lời Vấn đáp

### 2.1. Quy trình Bán hàng (Sales - O2C) — `QT1_BanHang_O2C.bpmn`
- **Luồng chuẩn (Happy Path):** Tiếp nhận yêu cầu đặt hàng → Tạo Báo giá (Quotation) tự áp Bảng giá khách (`Giá VIP -5%`, `Giá Đại lý -10%`, `Giá OEM 3 bậc`) → Gửi Email layout nhận diện 90S Coffee → Xác nhận Đơn hàng (`action_confirm`, chuyển trạng thái `sale`) → Kho xuất hàng (`Delivery Order WH/OUT`) kèm liên kết mã Lô rang QR → Kế toán tạo Hóa đơn (`Customer Invoice`) → Ghi nhận thanh toán (`Register Payment` hoặc tự động qua VietQR Webhook).
- **Ngoại lệ cần nhớ:** (1) Khách thương lượng giá hoặc từ chối báo giá (`Cancel`); (2) Không đủ thành phẩm giao ngay → tạo Backorder giao từng phần hoặc kích hoạt Sản xuất (MRP).

### 2.2. API Nhóm (T23) & API Cá nhân Sales `sale.order` (T24)
- **Cách khám phá API Odoo 17 (T23):**
  1. Bật Developer Mode trên UI để xem Model & Technical Field Name; hoặc gọi XML-RPC `ir.model.search_read` & `fields_get()`.
  2. Dùng **Odoo User RPC API Key** (`My Profile → Account Security → New API Key`) thay cho mật khẩu đăng nhập khi gọi `/xmlrpc/2/object` hoặc `/jsonrpc`.
- **Luồng chạy `sales_api_demo.py` (T24):**
  - Đăng nhập bằng tài khoản phòng Kinh doanh `24521222@gm.uit.edu.vn` (`uid=28`) chứng minh phân quyền SoD.
  - Tạo Báo giá mới trên `sale.order` với cú pháp ORM Command `(0, 0, {...})` cho `order_line` (10 gói `CF-ARA-250` + 5 gói `CF-DV-1K` chiết khấu 5%) → gọi `action_confirm()` → sinh đơn **`S00047` (`3.299.725 VNĐ`, `state=sale`)**.

### 2.3. Kiến trúc Custom Module API Gateway (`coffee90s_api_gateway` — T31)
Hãy nắm chắc 4 file quan trọng nhất trong `custom_addons/coffee90s_api_gateway/`:
1. **`models/api_token.py` (`coffee90s.api.token`):**
   - Hỗ trợ **2 chuẩn Token**: API Key (`90s_live_<random>`) và **JWT (HS256)** tự ký bằng `hmac.new(secret, header.payload, sha256)`.
   - **Bảo mật Zero-Plaintext:** Khi bấm `Phát hành Token` (`action_generate_token`), chuỗi gốc chỉ hiện **1 lần duy nhất** trên Popup Wizard (`coffee90s.api.token.wizard`). Trong PostgreSQL chỉ lưu mã băm **SHA-256** (`token_hash`) và phần đầu ẩn (`token_prefix`).
   - **Quản lý vòng đời:** Rotate (đổi khóa mới & vô hiệu khóa cũ), Renew/Extend (gia hạn ngày + ký lại JWT), Revoke (thu hồi ngay → HTTP `401 TOKEN_REVOKED`), và Cron Job `ir_cron_data.xml` chạy mỗi giờ tự chuyển token hết hạn sang `expired`.
   - **14 RBAC Scopes độc lập:** Read/Write riêng cho Products, Inventory, Sales, Purchase, Manufacturing, Partners, Roast Batches. Kiểm tra qua `verify_request_token()` theo thứ tự: Thiếu/Sai/Thu hồi/Hết hạn (`401`) → IP Whitelist / Thiếu Scope (`403`) → Vượt Rate Limit/phút (`429`).
2. **`models/api_access_log.py` (`coffee90s.api.log`):** Ghi nhận 100% lượt gọi (kể cả lỗi 4xx/5xx), thời lượng ms, IP và tự động ẩn trường `password/token/secret` trước khi lưu (`_sanitize_payload`).
3. **`controllers/api_controller.py`:** Chứa decorator `@api_auth_required(scope=...)` chuyển ngữ cảnh ORM về đúng user của token (`request.api_env = request.env(user=token.user_id.id)`) để tuân thủ cả RBAC Scope lẫn Access Rights của Odoo! Cung cấp toàn bộ `/api/v1/*` và `/api/v1/webhooks/vietqr-payment`.
4. **Lệnh chạy lại test 16/16 PASS khi bảo vệ:**
   ```powershell
   python api_scripts/test_api_gateway_odoo17.py
   ```

---

## 3. Kịch bản Quay Video Cá nhân (Task T15)
- **Tên file BẮT BUỘC:** `Thao tác ERP - 24521222 - Lê Phong Nhã.mp4`
- **Yêu cầu GV:** Quay toàn màn hình bằng OBS Studio, **có Webcam rõ mặt + giọng nói đồng bộ trực tiếp** (không lồng tiếng sau). Thời lượng đẹp: **7–10 phút**.
1. **[00:00 – 01:30] Chứng minh Odoo tự cài chính chủ:**
   - Mở PowerShell gõ `docker ps` cho thấy `90s-coffee-odoo` chạy trên `localhost:8069`.
   - Mở `http://localhost:8069` đăng nhập Admin `lephongnha269@gmail.com` → vào `Settings → Users & Companies → Users` chỉ vào tài khoản Admin có **Avatar cá nhân**, tên công ty 90S Coffee, tiền tệ **VND**, ngôn ngữ **English + Tiếng Việt**.
2. **[01:30 – 03:30] Thiết lập & Nhập liệu căn bản:**
   - Lướt nhanh: `Users & Access Rights` (4 user 4 phòng ban), `Settings → Document Layout` (Logo & màu 90S Coffee), `Settings → Technical → Outgoing Mail Servers` (Mailpit SMTP), và mở danh mục `Products` (24 sản phẩm) + `Contacts` (Khách hàng/NCC).
3. **[03:30 – 07:30] Thực hiện trọn vẹn Quy trình Bán hàng (Sales - O2C):**
   - Đăng nhập (hoặc thao tác) tạo 01 Báo giá mới cho `Quán Cà Phê Hẻm Xưa` (tự nhận bảng giá `Giá VIP -5%`), thêm 10 gói `Cà phê Đỉnh Vị 250g`.
   - Bấm **Send by Email** (mở tab `http://localhost:8025` Mailpit cho thấy email báo giá PDF layout 90S Coffee gửi đi thật!).
   - Bấm **Confirm** thành Sales Order → mở phiếu **Delivery** bấm **Validate** xuất kho → quay lại SO bấm **Create Invoice → Confirm → Register Payment** (trạng thái `Paid` xanh!).
4. **[07:30 – 08:30] Kết thúc & Chốt:** Tóm tắt ngắn gọn quy trình O2C khớp BPMN `QT1_BanHang_O2C.bpmn` và chào giảng viên.

---

## 4. Bộ Câu hỏi Vấn đáp Thường gặp (Lê Phong Nhã)
1. **Tại sao không lưu trực tiếp API Key dạng plaintext trong DB?** → Nếu DB bị lộ (SQL dump/backup), kẻ tấn công lấy được toàn bộ key. Lưu mã băm một chiều **SHA-256** giống cách lưu mật khẩu; mỗi khi client gửi request, server băm token gửi lên rồi so sánh hash.
2. **Sự khác nhau giữa API Key và JWT (HS256) trong module của em?** → API Key là chuỗi ngẫu nhiên (`90s_live_...`) tra cứu hoàn toàn ở DB; JWT có cấu trúc 3 phần `header.payload.signature` ký bằng HMAC-SHA256 chứa sẵn claims (`iss`, `uid`, `scopes`, `exp`), server xác minh cả chữ ký + thời hạn `exp` lẫn trạng thái thu hồi `revoked` trong DB (khắc phục nhược điểm khó thu hồi tức thì của JWT thuần!).
3. **Nếu token hợp lệ nhưng gọi nhầm endpoint ngoài quyền thì chuyện gì xảy ra?** → Decorator `@api_auth_required(scope='sale:write')` kiểm tra `token.has_scope()`, trả về ngay **HTTP 403 Forbidden** (`INSUFFICIENT_SCOPE`) và ghi log đỏ vào `coffee90s.api.log`.
4. **Điểm khác nhau khi viết module cho Odoo 17 so với Odoo 18/20?** → Odoo 17 dùng thẻ `<tree>` (`view_mode: tree,form`) thay vì `<list>`, phân quyền dùng `ir.module.category` và trường `users` trên `res.groups` (không dùng `res.groups.privilege` / `user_ids`).
