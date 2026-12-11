# HƯỚNG DẪN ĐỌC HIỂU, DEMO & QUAY VIDEO CÁ NHÂN — NGUYỄN PHƯỚC AN (MSSV: 24520064)

- **Vai trò:** Trưởng bộ phận Kho vận (Inventory) & Kỹ sư Phát triển Custom Module Chức năng
- **Tài khoản Odoo phòng ban:** `24520064@gm.uit.edu.vn` (uid=30 — `stock.group_stock_manager`, `group_roast_manager`)
- **Các Task đảm nhận:** `T05`, `T06`, `T11`, `T12`, `T17 (Video)`, `T19`, `T26`, `T28`, `T30`

---

## 1. Bản đồ File bạn Phụ trách trong Repo & Google Drive

| Task | Nội dung | Vị trí trong Repo (`IS336.R12-90S-Coffee-Custom-Addons`) | Thư mục Google Drive |
| :-: | :--- | :--- | :--- |
| T05–T06 | Chuẩn hóa 15 file Master Data CSV & Nhập liệu đa phân hệ | `master_data/00..14*.csv`, `master_data/seed_odoo17.py`, `reconcile_stock.py` | `01_Case_Study_va_Cai_dat_Odoo/` |
| T11–T12 | Quy trình Quản lý Kho (Inventory) BPMN Camunda Desktop & Thực hiện | `bpmn/QT3_QuanLyKho_Inventory.bpmn` + `.png` | `02_Quy_trinh_Nghiep_vu_BPMN/2.3_Quan_ly_Kho_Inventory/` |
| T19 | Kỹ năng Import/Export CSV–Excel (KH, SP, Bảng giá) | `master_data/*.csv`, `master_data/export_verification.py`, `exports/90S_Coffee_Export_Verification_T19_T21.xlsx` | `04_Du_lieu_Bao_cao_Website_Automation/` |
| T26 | API Cá nhân: Inventory (`stock.quant` & `stock.picking`) | `api_scripts/T26_inventory_api_24520064/inventory_api_demo.py`, `docs/apis/Inventory API - 24520064 - Nguyễn Phước An.docx` | `05_API_va_Tich_hop_He_thong/` |
| T28 | Tự động hóa Quy trình bằng Automation Rules (`base_automation`) | `master_data/setup_web_auto_filters.py` (Rule #1 Email+Activity VIP & Rule #2 Webhook) | `04_Du_lieu_Bao_cao_Website_Automation/` |
| T30 | **Custom Module Chức năng Hữu ích: Quản lý Mẻ Rang, QC SCA & Truy xuất QR** | `custom_addons/coffee90s_roast_traceability/`, `exports/coffee90s_roast_traceability_Nhom01.zip`, `docs/Module Quan ly Me rang va Truy xuat QR - Nhóm 01.docx` | `06_Lap_trinh_Module_Moi/6.1_Module_Chuc_nang_Huu_ich/` |

---

## 2. Giải thích Chuyên sâu để Đọc hiểu & Trả lời Vấn đáp

### 2.1. Quy trình Quản lý Kho Đa vị trí (Inventory) — `QT3_QuanLyKho_Inventory.bpmn`
- **Cấu trúc 4 vị trí dưới `90S/Stock`:** `Kho Nhân xanh` (5 loại hạt nhân xanh), `Kho Bao bì` (túi 250g/1kg, tem nhãn, thùng carton, ly quà tặng), `Xưởng sản xuất` (trung chuyển rang xay) và `Kho Thành phẩm` (10 mã cà phê đóng gói).
- **5 nghiệp vụ cốt lõi trong 1 quy trình mạch lạc:** (1) Nhập kho từ PO/MO (`Receipt`); (2) Điều chuyển nội bộ (`Internal Transfer` cấp phát NVL sang Xưởng); (3) Xuất kho bán hàng (`Delivery`); (4) Quy tắc tái đặt hàng (`Reordering Rules` — 9 quy tắc Min/Max tự đề xuất mua bổ sung khi tồn dưới Min); (5) **2 Ngoại lệ:** Kiểm kê định kỳ phát hiện lệch số lượng (`Physical Inventory → Inventory Adjustment`) và Xử lý hàng hư/bao bì rách (`Scrap Order`).

### 2.2. Kỹ năng Import/Export CSV (T19) & API Kho `stock.quant`/`stock.picking` (T26)
- **Lưu ý quan trọng khi Import CSV vào Odoo (thường bị hỏi!):**
  - Phải lưu định dạng **UTF-8 (hoặc UTF-8-BOM)** để không lỗi dấu tiếng Việt.
  - Phải import đúng **thứ tự phụ thuộc khóa ngoại** (`00 Tags → 01 Categories → 02 Locations → 03 Work Centers → 04 Vendors → 05 Products → 06 Pricelists → 07 Customers → 08 BoM → 10 Opening Stock`).
  - Với `10_opening_stock.csv`: sau khi Import xong, Odoo mới điền cột `Counted Quantity` (`inventory_quantity`), **BẮT BUỘC phải bấm `Apply All`** để cập nhật tồn thực tế (`On Hand`).
- **Luồng `inventory_api_demo.py` (T26):** Đăng nhập bằng tài khoản Thủ kho `24520064@gm.uit.edu.vn` (`uid=30`), đọc tồn 5 mã hạt nhân xanh trên `stock.quant`, sau đó tạo & giữ chỗ (`action_confirm` + `action_assign`) phiếu điều chuyển nội bộ 24 kg `NX-ROB-S18` từ `Kho Nhân xanh → Xưởng sản xuất` → sinh phiếu **`WH/INT/00001` (`state=assigned`)**.

### 2.3. Automation Rules (`base_automation` — T28)
- **Rule #1 (`90S Auto Rule 1: Đơn B2B >= 30 triệu → Email VIP + Giao việc Xưởng Rang`):**
  - Model: `sale.order` | Trigger: `On Create or Write`
  - Before Update Domain: `[('state', '!=', 'sale')]` (để chỉ chạy ĐÚNG 1 lần lúc xác nhận đơn, tránh gửi spam mail mỗi lần sửa ghi chú!)
  - Apply On Domain: `[('state', '=', 'sale'), ('amount_total', '>=', 30000000)]`
  - 3 Hành động tự động: (1) Gửi Email VIP theo QWeb Template qua Mailpit SMTP; (2) Tạo Activity `To-Do` (hạn +1 ngày) giao Quản đốc SX Vân Trang; (3) Ghi Chatter log. Đã test sống trên đơn **`S00046` (44.000.000 VNĐ)**.
- **Rule #2:** Bắn **Outgoing Webhook** (`state='webhook'`) sang `http://host.docker.internal:5051/webhook/odoo` mỗi khi đơn bán hàng chuyển sang `sale` (đã test sống trên **`S00049`**).

### 2.4. Kiến trúc Custom Module `coffee90s_roast_traceability` (T30 — Điểm nhấn lớn nhất của bạn!)
Nắm chắc 5 thành phần trong `custom_addons/coffee90s_roast_traceability/`:
1. **`models/roast_profile.py` (`coffee90s.roast.profile`):** Lưu 5 hồ sơ rang chuẩn (nhiệt độ °C, thời gian phút, khoảng hao hụt chuẩn `min_loss_pct` – `max_loss_pct`, tasting notes, hướng dẫn pha chế & công thức OEM).
2. **`models/roast_batch.py` (`coffee90s.roast.batch`):**
   - Kế thừa `mail.thread`, `mail.activity.mixin` (có Chatter & Activity đầy đủ).
   - Tự cấp mã sequence `ROAST-2026-XXXX`.
   - Computed fields tự động tính: `loss_weight_kg = green - roasted`, `loss_rate_pct = (loss / green) * 100`, và bật `loss_status` (`normal` / `low_loss` / `high_loss`) hiện banner cảnh báo đỏ trên Form khi vượt ngưỡng (minh họa thực tế: mẻ `ROAST-2026-0007` hao hụt `18.8%` > `18.5%` bật cảnh báo đỏ!).
   - Tự động sinh ảnh **QR Code PNG** (`qrcode` library) mã hóa đường dẫn `http://localhost:8069/trace/ROAST-2026-XXXX`.
   - Workflow 5 trạng thái: `draft → roasting → qc_pending → approved / rejected` (có kiểm tra bắt buộc có phiếu QC ≥ 65 điểm mới cho phép `Approve`).
3. **`models/cupping_test.py` (`coffee90s.cupping.test`):** Phiếu chấm điểm QC chuẩn SCA 10 tiêu chí (mỗi tiêu chí 0–10, trừ phạt 0.5 điểm cho mỗi hạt lỗi > 2), tự phân hạng `Specialty (≥80)`, `Premium (75–79.9)`, `Commercial (65–74.9)`, `Rejected (<65)`.
4. **`models/mrp_sale_inherit.py`:** Mở rộng `mrp.production` (thêm nút `"Tạo Mẻ Rang & QR"` + Smart Button ngay trên Lệnh SX) và `sale.order` (gắn `roast_batch_ids` để truy xuất đơn hàng đã giao lô rang nào).
5. **`report/roast_qr_label_report.xml` & `controllers/trace_controller.py`:** In Tem Nhãn QR dạng PDF QWeb và cung cấp trang Web công khai `http://localhost:8069/trace` & `/trace/ROAST-2026-0012`.

---

## 3. Kịch bản Quay Video Cá nhân (Task T17)
- **Tên file BẮT BUỘC:** `Thao tác ERP - 24520064 - Nguyễn Phước An.mp4`
1. **[00:00 – 01:30] Chứng minh Odoo tự cài:** Mở `docker ps`, đăng nhập Admin trên `localhost:8069`, mở trang `Users` (Avatar), Công ty 90S Coffee, tiền tệ VNĐ, Anh–Việt.
2. **[01:30 – 03:30] Thiết lập & Nhập liệu căn bản:** Mở `Inventory → Configuration → Settings` (đã bật Storage Locations), `Locations` (4 kho con), `Products` (24 SP) và `Replenishment` (9 Reordering Rules).
3. **[03:30 – 07:30] Thực hiện trọn vẹn Quy trình Quản lý Kho (Inventory):**
   - Tạo 01 **Internal Transfer** (`Inventory → Operations → Transfers → New`): chuyển 12 kg `Nhân xanh Robusta S18` từ `90S/Stock/Kho Nhân xanh` → `90S/Stock/Xưởng sản xuất` → bấm **Mark as Todo → Validate**.
   - Vào **Physical Inventory** kiểm kê 01 sản phẩm (chỉnh lệch ±1 gói) và bấm **Apply** (Ngoại lệ 1).
   - Vào **Operations → Scrap** tạo 01 phiếu hủy 2 `Túi cà phê 250g` bị rách → bấm **Validate** (Ngoại lệ 2).
   - Mở `Reporting → Stock` & `Moves History` chứng minh số lượng cập nhật tức thời & truy vết đầy đủ.
4. **[07:30 – 08:30] Show nhanh menu `90S Xưởng Rang & QR` & kết thúc chào giảng viên.**

---

## 4. Bộ Câu hỏi Vấn đáp Thường gặp (Nguyễn Phước An)
1. **Tại sao trong Automation Rule #1 lại cần cả `Before Update Domain` lẫn `Apply On Domain`?** → Nếu chỉ có `Apply On (state='sale' & total>=30M)`, mỗi khi nhân viên sửa ghi chú hay gắn tag trên đơn đã xác nhận, rule sẽ chạy lại và gửi trùng email! Nhờ `Before Update (state != 'sale')`, rule chỉ kích hoạt ĐÚNG 1 lần tại thời điểm chuyển trạng thái sang `sale`.
2. **Làm sao Custom Module T30 liên kết với phân hệ chuẩn Odoo mà không sửa mã nguồn gốc (core)?** → Sử dụng cơ chế kế thừa `_inherit = 'mrp.production'` và `_inherit = 'sale.order'` kèm XPath view inheritance (`inherit_id`) để chèn nút bấm và trường mới sạch sẽ, nâng cấp Odoo không bị mất code.
3. **Trang `/trace/ROAST-2026-0012` có cần đăng nhập Odoo không? Bảo mật thế nào?** → Route dùng `auth='public', website=True` để khách hàng quét QR xem trực tiếp, nhưng Controller chỉ dùng `.sudo()` đọc duy nhất các trường công khai (tên SP, vùng nguyên liệu, ngày rang, điểm SCA, hướng dẫn pha) — tuyệt đối không lộ giá vốn, đơn giá B2B hay thông tin khách hàng.
