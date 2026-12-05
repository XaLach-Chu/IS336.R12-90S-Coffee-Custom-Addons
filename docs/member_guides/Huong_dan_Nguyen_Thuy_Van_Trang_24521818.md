# HƯỚNG DẪN ĐỌC HIỂU, DEMO & QUAY VIDEO CÁ NHÂN — NGUYỄN THỤY VÂN TRANG (MSSV: 24521818)

- **Vai trò:** Quản đốc Sản xuất (Manufacturing - MRP), Phân tích Báo cáo BI, Đề xuất Khác biệt & Biên tập Báo cáo Tổng hợp
- **Tài khoản Odoo phòng ban:** `24521818@gm.uit.edu.vn` (uid=31 — `mrp.group_mrp_manager`, `stock.group_stock_user`, `group_roast_manager`)
- **Các Task đảm nhận:** `T13`, `T14`, `T18 (Video)`, `T20`, `T21`, `T27`, `T32`, `T34`

---

## 1. Bản đồ File bạn Phụ trách trong Repo & Google Drive

| Task | Nội dung | Vị trí trong Repo (`IS336.R12-90S-Coffee-Custom-Addons`) | Thư mục Google Drive |
| :-: | :--- | :--- | :--- |
| T13–T14 | Quy trình Sản xuất (Manufacturing - MRP) BPMN Camunda Desktop & Thực hiện | `bpmn/QT4_SanXuat_MRP.bpmn` + `.png` | `02_Quy_trinh_Nghiep_vu_BPMN/2.4_San_xuat_Manufacturing_MRP/` |
| T20–T21 | Bộ lọc `Save Current Search` (6 bộ lọc) & Báo cáo Pivot/Graph 4 phân hệ | `master_data/setup_web_auto_filters.py`, `docs/charts/chart_01..04.png`, `exports/90S_Coffee_Export_Verification_T19_T21.xlsx` | `04_Du_lieu_Bao_cao_Website_Automation/` |
| T27 | API Cá nhân: Manufacturing (`mrp.bom` & `mrp.production`) | `api_scripts/T27_mrp_api_24521818/mrp_api_demo.py`, `docs/apis/Manufacturing API - 24521818 - Nguyễn Thụy Vân Trang.docx` | `05_API_va_Tich_hop_He_thong/` |
| T32 | **Đề xuất & Hiện thực Khác biệt: Trợ lý AI Điều hành + Farm-to-Cup QR** | `integrations/ai_assistant_90scoffee/app.py`, `docs/screenshots/07_t32_ai_assistant.png`, `03_qr_trace_portal.png` | `07_De_xuat_Khac_biet_va_Gia_tri/` |
| T34 | Biên tập hoàn chỉnh Báo cáo tổng hợp `Report - Nhóm 01.docx` | `docs/Report - Nhóm 01.docx` | `08_Nop_bai_Chinh_thuc_Final/` |

---

## 2. Giải thích Chuyên sâu để Đọc hiểu & Trả lời Vấn đáp

### 2.1. Quy trình Sản xuất Rang Xay (Manufacturing - MRP) — `QT4_SanXuat_MRP.bpmn`
- **Đặc thù ngành cà phê 90S Coffee:** Mỗi mẻ tiêu chuẩn đưa **12 kg hạt nhân xanh** vào lò rang, sau khi bốc ẩm và tách vỏ lụa thu được **10 kg cà phê rang mộc** (tỷ lệ hao hụt chuẩn **16,7%**), đóng thành **40 gói 250g** hoặc **10 gói 1kg** (kèm 1 túi zip + 1 tem nhãn/gói).
- **3 Work Centers (Trạm làm việc):**
  1. `Máy rang cà phê (WC-RANG)`: 30 phút/mẻ — 120.000 VNĐ/giờ.
  2. `Khu đóng gói (WC-DONGGOI)`: 20 phút (250g) hoặc 10 phút (1kg) — 60.000 VNĐ/giờ.
  3. `Bàn kiểm tra chất lượng (WC-QC)`: 10 phút/mẻ — 50.000 VNĐ/giờ.
- **Luồng chuẩn & Ngoại lệ:** Lập MO theo BoM → Check Availability (nếu thiếu NVL → Ngoại lệ 1 báo đỏ kích hoạt Purchase mua bổ sung) → Chạy 03 Work Orders tuần tự → Bấm **"Tạo Mẻ Rang & QR"** (tích hợp Custom Module T30) kiểm soát hao hụt & chấm điểm SCA → **Produce All** nhập `Kho Thành phẩm` (nếu mẻ lỗi/cháy → Ngoại lệ 2 bấm **Scrap** ghi nhận phế phẩm).

### 2.2. Kỹ năng Bộ lọc `Save Current Search` (T20) & Phân tích Pivot/Graph (T21)
- **6 Bộ lọc đã lưu sẵn chia sẻ toàn công ty (`ir.filters`):** Khi demo chỉ cần mở thanh Search Bar → bấm mũi tên thả xuống → cột **Favorites** thấy ngay các bộ lọc đã lưu (VD: `Đơn hàng B2B Giá trị cao (>= 30 triệu)`, `Đơn hàng Tháng 11/2026 (Nhóm theo NV)`, `Khách hàng VIP & Đại lý B2B`, `Tồn kho thực tế theo Vị trí Kho 90S`, `Lệnh Sản xuất Đang triển khai`, `Mẻ Rang Hạng Specialty`).
- **Số liệu phân tích quản trị nổi bật (dữ liệu live từ 90s_coffee):**
  - Tổng doanh thu chưa thuế: **~1,005 tỷ VNĐ** (đỉnh tháng 09/2026 đạt **289,0 triệu VNĐ**).
  - Top 3 khách hàng B2B (`Đại lý Thành Đạt` 209,7M; `Chuỗi Góc Phố` 194,8M; `Nhà hàng Hương Việt` 168,4M) chiếm >57% doanh thu.
  - Chi phí mua NVL: **508,7 triệu VNĐ** (11 PO). Tỷ lệ hao hụt rang trung bình 12 mẻ đạt **16,76%**, điểm chất lượng SCA trung bình **83,4/100** (Specialty Grade).

### 2.3. API Cá nhân Manufacturing `mrp.bom` & `mrp.production` (T27)
- Chạy lệnh: `python api_scripts/T27_mrp_api_24521818/mrp_api_demo.py`
- Script xác thực bằng tài khoản Quản đốc SX `24521818@gm.uit.edu.vn` (`uid=31`), đọc cấu trúc 5 thành phần của `BOM-CF-DV-250` (`Cà phê Đỉnh Vị 250g`: 6kg Arabica + 3.6kg Moka + 2.4kg Honey + 40 túi + 40 tem), tạo & xác nhận lệnh SX cho 80 gói (2 mẻ chuẩn) → sinh **`WH/MO/00014`** (`state=confirmed`, `NVL=available`, đủ 3 Work Orders).

### 2.4. Hiện thực Đề xuất Khác biệt: Trợ lý AI Điều hành (T32)
- **Cách chạy demo trực tiếp:**
  ```powershell
  python integrations/ai_assistant_90scoffee/app.py
  ```
  Sau đó mở trình duyệt tại **`http://localhost:5052/`**.
- **Cách hoạt động (cực ăn điểm khi thuyết trình!):**
  - Ứng dụng Web KHÔNG kết nối trực tiếp vào PostgreSQL, mà gọi live qua **Custom Module API Gateway (`coffee90s_api_gateway`)** bằng **`READONLY_API_KEY`** (chỉ có quyền đọc, đảm bảo bảo mật tối đa cho ERP).
  - Bấm các nút gợi ý nhanh hoặc gõ câu hỏi tiếng Việt (VD: *"Doanh thu theo tháng?"*, *"Tồn kho nhân xanh Arabica?"*, *"Chất lượng mẻ rang QC SCA?"*, *"Công nợ chưa thanh toán?"*) → Trợ lý lấy dữ liệu live tức thời từ Odoo 17 và trả lời chi tiết (hỗ trợ cả Gemini API nếu cấu hình `GEMINI_API_KEY`, lẫn bộ phân tích ngữ nghĩa tiếng Việt chạy ngay không cần key ngoài!).

---

## 3. Kịch bản Quay Video Cá nhân (Task T18)
- **Tên file BẮT BUỘC:** `Thao tác ERP - 24521818 - Nguyễn Thụy Vân Trang.mp4`
1. **[00:00 – 01:30] Chứng minh Odoo tự cài:** Mở `docker ps`, đăng nhập Admin trên `localhost:8069`, mở `Users` (Avatar), Công ty 90S Coffee, tiền tệ VNĐ, ngôn ngữ Anh–Việt.
2. **[01:30 – 03:30] Thiết lập & Nhập liệu căn bản:** Mở `Manufacturing → Configuration → Settings` (đã bật Work Orders), mở `Work Centers` (3 trạm), `Bills of Materials` (10 BoM, mở `BOM-CF-DV-250` giải thích tỷ lệ hao hụt 12kg → 10kg).
3. **[03:30 – 07:30] Thực hiện trọn vẹn Quy trình Sản xuất (Manufacturing - MRP):**
   - Vào `Manufacturing → Operations → Manufacturing Orders → New`, chọn `Cà phê Đỉnh Vị 250g`, số lượng `40` gói (1 mẻ chuẩn), BoM `BOM-CF-DV-250` tự nạp 5 thành phần & 3 Work Orders.
   - Bấm **Confirm** → kiểm tra `Component Status` xanh (`Available`) → chuyển sang tab **Work Orders** bấm **Start / Done** lần lượt 3 công đoạn (Rang → Đóng gói → QC).
   - Bấm nút **Tạo Mẻ Rang & QR** (nếu đã cài Module T30) hoặc bấm **Produce All** hoàn tất MO → bấm **Overview / Cost Analysis** xem chi phí sản xuất & đối chiếu tồn kho thành phẩm tăng +40 gói.
4. **[07:30 – 08:30] Show nhanh 1 bộ lọc Favorites (`Save Current Search`) & 1 biểu đồ Pivot/Graph trong Sales/MRP → chào giảng viên.**

---

## 4. Bộ Câu hỏi Vấn đáp Thường gặp (Nguyễn Thụy Vân Trang)
1. **BoM của 90S Coffee thể hiện tỷ lệ hao hụt nhiệt 16,7% như thế nào trên Odoo?** → Đặt `Quantity` đầu ra của BoM = 40 gói 250g (= 10 kg cà phê rang), nhưng tổng thành phần hạt nhân xanh đầu vào khai báo = 12 kg. Khi hoàn tất 1 mẻ MO, Odoo tự trừ 12 kg nhân xanh và cộng 10 kg thành phẩm, tự động phản ánh chính xác hao hụt 2 kg (16,7%) vào giá vốn sản xuất!
2. **Trợ lý AI Điều hành của em có rủi ro làm lộ hay sửa nhầm dữ liệu ERP không?** → Không, vì ứng dụng chỉ được cấp `READONLY_API_KEY` từ Module API Gateway (chỉ bật các scope `:read`, tắt hoàn toàn `:write`), mọi lượt truy vấn của AI đều được ghi nhận trong bảng `coffee90s.api.log` để kiểm toán.
3. **Điểm khác biệt của Trợ lý AI & QR Farm-to-Cup so với triển khai Odoo tiêu chuẩn là gì?** → Odoo chuẩn đòi hỏi người quản lý phải biết vào từng phân hệ để lọc Pivot/Graph và không có cổng tra cứu chất lượng SCA công khai cho khách uống cà phê. Hai tính năng này vừa giúp lãnh đạo hỏi đáp bằng tiếng Việt tự nhiên trong 3 giây, vừa nâng cao niềm tin thương hiệu cho khách B2B/OEM của 90S Coffee.
