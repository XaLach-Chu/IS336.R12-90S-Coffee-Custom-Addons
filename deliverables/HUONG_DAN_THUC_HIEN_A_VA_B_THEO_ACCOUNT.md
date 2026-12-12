# HƯỚNG DẪN THỰC HIỆN ĐỒ ÁN ERP TỪ ĐẦU TỚI CUỐI (A1–A10 & B1–B15) THEO ĐÚNG ACCOUNT — NHÓM 01 (90S COFFEE)

Tài liệu này là **cẩm nang thao tác trên một Database sạch mới tinh (`https://www.odoo.com/trial?edu`)**, đồng thời đính kèm **bảng chứng từ đã chạy thử nghiệm thực tế** trên `https://edu-uit-erp-90s-coffee.odoo.com` và các lưu ý lỗi thực tế để nhóm làm lại nhanh, chuẩn và không bị mất điểm khi giảng viên kiểm tra log.

---

## 0. QUY TẮC KIỂM TRA LOG & PHÂN CÔNG ACCOUNT (BẮT BUỘC)

> [!CAUTION]
> **5 Quy tắc sống còn khi làm trên database mới (Giảng viên chấm trực tiếp qua database & log):**
> 1. **Không dùng chung tài khoản, không đăng nhập vào user của thành viên khác, không đổi mật khẩu người khác.** Ai phụ trách bước nào phải tự đăng nhập bằng email UIT của mình để Odoo ghi đúng `create_uid` / `write_uid`.
> 2. **Phân tách quyền (A1.4):** Tuyệt đối **không** cấp quyền Administrator tất cả app cho mọi thành viên (trên bản thử `edu-uit-erp-90s-coffee` trước đó có 3 bạn đều là Admin nhiều app — khi làm lại trên DB sạch cần phân đúng theo Bảng 0.1 bên dưới).
> 3. **User Giảng viên (`Văn Đức Sơn Hà`):** Mời email GV với quyền **Administration**. Không bao giờ xóa, Archive hay hạ quyền user của GV (vi phạm trừ `0,5` điểm phần nhóm).
> 4. **Đặt tên database:** Phải bắt đầu bằng `uit-erp-` (ví dụ `https://uit-erp-90scoffee.odoo.com`) và giữ tham số `?edu` khi tạo tại `https://www.odoo.com/trial?edu`.
> 5. **Bảo mật:** Không dán API key, Bot Token Telegram, Chat ID hay URL Webhook n8n vào file báo cáo, ảnh chụp, video hay Git.

### Bảng 0.1 — Phân công 4 Account & Phân quyền chuẩn (A1.4)

| Thành viên | MSSV | Account Odoo (Email UIT) | Quyền cần gán trên DB sạch (`Cài đặt → Người dùng`) | Nhiệm vụ chính |
|---|---|---|---|---|
| **Lê Phong Nhã** *(Admin / PM)* | `24521222` | `24521222@gm.uit.edu.vn` | **Administration (`Settings`)**, **Sales: Admin**, **Accounting: Admin**, Purchase: **User**, Inventory: **User**, Manufacturing: **User**, Studio/Dashboards: **Admin** | Khởi tạo DB, A1, cấu hình nền A6.3, **O2C (A4, B4)**, A7, A8, A9, rà soát **A10**, B1, B7 |
| **Châu Gia An** | `24520037` | `24520037@gm.uit.edu.vn` | **Purchase: Administrator**, **Accounting: Invoicing**, Inventory: **User** | Document Layout (A1.5), **P2P (A3, B3)** & duyệt đơn vượt ngưỡng, **n8n & Telegram (B9)** |
| **Nguyễn Phước An** | `24520064` | `24520064@gm.uit.edu.vn` | **Inventory: Administrator**, Purchase: **User**, Sales: **User**, Accounting: **User** | **Dữ liệu chủ (A2, B2)**, **Kho & Kiểm kê (A6)**, **Bút toán (B6)**, **Studio + Script B10**, **Test Automation (B12)** |
| **Nguyễn Vân Thụy Trang** | `24521818` | `24521818@gm.uit.edu.vn` | **Manufacturing: Administrator**, Inventory: **User**, Quality: **User**, Studio/Dashboards: **User** | **Sản xuất (A5, B5)**, **API Postman (B8)**, **Mẫu in & Dashboard (B11)**, **Quality Control (B13)**, biên tập báo cáo |

*(Kiểm tra điều kiện A1.4 với bảng trên: Purchase có 1 Admin + 2 User; Inventory có 1 Admin + 3 User; Manufacturing có 1 Admin + 1 User; Accounting có 1 Admin + 1 Invoicing → **đạt 100%, không bị trùng Admin mọi app**.)*

---

## PHẦN A — QUY TRÌNH THỰC HIỆN TRÊN DATABASE SẠCH (THEO THỨ TỰ BẮT BUỘC)

### Giai đoạn 1 · Khởi tạo hệ thống & A1 (Công ty, Người dùng, Phân quyền)

| Bước | Account thực hiện | Thao tác chi tiết trên Odoo 20.0+e |
|---|---|---|
| **1.1** | **Admin — Lê Phong Nhã** | Truy cập `https://www.odoo.com/trial?edu`, tạo DB tên `uit-erp-...`, chọn quốc gia **Vietnam**, ngôn ngữ mặc định, cài đủ app: **Sales, Purchase, Inventory, Manufacturing, Accounting, Contacts, Employees, Studio, Dashboards, Quality**. |
| **1.2** | **Admin — Lê Phong Nhã** | Vào `Cài đặt → Ngôn ngữ → Thêm ngôn ngữ`: cài thêm **Vietnamese / Tiếng Việt**. |
| **1.3** | **Admin — Lê Phong Nhã** | Vào `Cài đặt → Người dùng → Mời/Mới`: mời 3 thành viên (bằng email UIT) và **email Giảng viên** (quyền Administration). Gán đúng quyền cho 4 thành viên theo **Bảng 0.1**. |
| **1.4** | **Cả 4 thành viên** *(mỗi người tự đăng nhập)* | Bấm Avatar góc trên phải → **Tùy chọn (`My Preferences`)**: tải **Avatar** cá nhân, đặt Múi giờ **`Asia/Ho_Chi_Minh`**. Ít nhất 1 người (Admin) chọn ngôn ngữ **Tiếng Việt**. |
| **1.5** | **Admin — Lê Phong Nhã** | Vào `Nhân viên → Phòng ban`: tạo 5 phòng ban (`Ban Giám đốc`, `Kinh doanh`, `Mua hàng`, `Kho`, `Sản xuất` — tối thiểu `>= 4`). Vào `Nhân viên → Mới`: tạo 4 hồ sơ nhân viên cho 4 thành viên, gán đúng Phòng ban và mở tab **Cài đặt → Người dùng liên quan (`Related User`)** để liên kết đúng user của từng người. |
| **1.6** | **Admin — Lê Phong Nhã** | Vào `Cài đặt → Công ty`: nhập `90S TRADING INVESTMENT SERVICES CO.,LTD`, Quốc gia `Vietnam`, Tiền tệ **`VND`**, Địa chỉ (`130/12/4 Hiep Binh Street, Hiep Binh Chanh Ward`, `Thu Duc, TP Hồ Chí Minh`), Tax ID `0314796537`, Phone `+84926687868`, Email `quyenpham.vn@gmail.com`, Website `https://90scoffee.vn/`, tải Logo. |
| **1.7** | **Châu Gia An** *(hoặc Admin)* | Vào `Cài đặt → Bố cục tài liệu (`Document Layout`)`: chọn Layout **`Bubble`** (khác mặc định), Font `Lato`, Khổ `A4`, Màu chính `#afa586`, Màu phụ `#3c3215`, Tagline `Cà phê cho tất cả`, Footer Hotline & Email → **Lưu**. |

---

### Giai đoạn 2 · Cấu hình Nền Bắt Buộc TRƯỚC Dữ liệu & Giao dịch (A6.3, A3.1, A4.1, A5.1)

> [!IMPORTANT]
> Phải làm **Giai đoạn 2** trước khi import tồn đầu kỳ và trước khi tạo bất kỳ đơn mua/đơn bán nào!

| Bước | Account thực hiện | Thao tác chi tiết trên Odoo 20.0+e |
|---|---|---|
| **2.1 (A6.3)** | **Admin — Lê Phong Nhã** | Vào `Kế toán → Cấu hình → Cài đặt → Tiền tệ`: bật **VND**. Kéo xuống **Định giá tồn kho (`Inventory Accounting`)**: đặt Định giá tồn kho = **`Tự động (tại thời điểm xuất hóa đơn)` / Perpetual (at invoicing)** và Phương pháp tính chi phí = **`Average Cost (AVCO)`** (hoặc FIFO) → **Lưu**. |
| **2.2 (A2/A5/A6)** | **Admin — Lê Phong Nhã** | Vào `Tồn kho → Cấu hình → Cài đặt`: bật **Vị trí lưu kho (`Storage Locations`)**, **Số lô & sê-ri (`Lots & Serial Numbers`)**, **Đơn vị tính & Đóng gói (`Units of Measure & Packagings`)**, và **Bổ sung theo đơn đặt hàng (`Replenish on Order (MTO)`)** → **Lưu**. |
| **2.3 (A3.1)** | **Châu Gia An** *(Purchase Admin)* | Vào `Mua hàng → Cấu hình → Cài đặt`: bật **Phê duyệt đơn mua hàng (`Purchase Order Approval`)**, đặt Số tiền tối thiểu = **`10.000.000`** (`10.000.000 ₫`) → **Lưu**. |
| **2.4 (A4.1)** | **Admin — Lê Phong Nhã** | Vào `Bán hàng → Cấu hình → Cài đặt`: bật **Bảng giá (`Pricelists`)**, chọn Chính sách xuất hóa đơn mặc định = **`Lập hóa đơn những gì đã giao` (`Delivered quantities`)** → **Lưu**. |
| **2.5 (A5.1)** | **Nguyễn Vân Thụy Trang** *(MRP Admin)* | Vào `Sản xuất → Cấu hình → Cài đặt`: bật **Công đoạn (`Work Orders`)** (và đảm bảo *Lots & Serial Numbers* đã bật) → **Lưu**. |

---

### Giai đoạn 3 · A2 — Nhập Dữ liệu chủ (`master_data/*.csv`) & Cập nhật lại bằng Import

| Bước | Account thực hiện | Thao tác chi tiết & Lưu ý lỗi thực tế |
|---|---|---|
| **3.1** | **Nguyễn Phước An** *(Inventory Admin)* hoặc **Admin** | Import theo đúng thứ tự trong `master_data/` (hoặc dùng `api_scripts/import_all.py` với `BASE_URL` / `DATABASE` mới và `$env:ODOO_API_KEY`):<br>1. `01_product_categories.csv` (8 nhóm, không dùng `All`)<br>2. `01b_uom_purchase.csv` (`Bao 25 kg`)<br>3. `00_contact_tags.csv` (9 nhãn)<br>4. `04_vendors.csv` (6 NCC có `*.example.com`, MST, Payment Terms)<br>5. `07_customers.csv` (10 KH công ty có `*.example.com`, MST, Payment Terms)<br>6. `05_products.csv` (28 SP: `NVL-`, `QT-`, `BTP-`, `TP-`, `DV-`, có `External ID`, thuế 10%, `On received quantities`, `TP-0012` có MTO, `TP-0011` theo dõi theo Lô)<br>7. `03_work_centers.csv` (3 Work Centers)<br>8. `08_bom.csv` (14 BoM, gồm BoM nhiều cấp `BTP-0001 → TP-0001`)<br>9. `02_locations.csv` (4 vị trí con dưới `WH/Stock`: *Kho Nhân xanh, Kho Bao bì, Xưởng sản xuất, Kho Thành phẩm* — **Lưu ý:** kiểm tra Warehouse Short Name trên DB mới là `WH` hay `90S` để khớp cột `Parent Location`!)<br>10. `10_opening_stock.csv` (20 dòng tồn đầu kỳ tại `Tồn kho → Hoạt động → Kiểm kê thực tế`, sau khi import nhớ bấm **Áp dụng tất cả (`Apply All`)**)<br>11. `11_reordering_rules.csv` (9 quy tắc đặt hàng lại). |
| **3.2** | **Admin — Lê Phong Nhã** | **KIỂM TRA BẮT BUỘC SAU KHI IMPORT `05_products.csv`:** Mở `Bán hàng → Sản phẩm`, lọc 12 thành phẩm `TP-0001..TP-0012` và đảm bảo **toàn bộ 12 sản phẩm** đều có `Chính sách xuất hóa đơn` = **`Số lượng đã giao` (`Delivered quantities`)**. *(Khi chạy thử nghiệm, `TP-0001..TP-0010` bị mặc định `Ordered quantities` làm hóa đơn không tách theo đợt giao thiếu.)* |
| **3.3 (B2)** | **Nguyễn Phước An** *(Inventory Admin)* | Mở danh sách `Sản phẩm`, chọn vài bản ghi → **Hành động → Xuất (`Export`)**, bật **`Tôi muốn cập nhật dữ liệu (Import-Compatible Export)`**. Sửa 1 thông tin nhỏ (vd: giá bán tăng/giảm thử 1.000 ₫ rồi sửa lại) → bánh răng → **Nhập bản ghi (`Import records`)**. Chụp ảnh số lượng bản ghi trước và sau không tăng thêm để đưa vào Mục B2. |

---

### Giai đoạn 4 · Vận hành 4 Quy trình Lõi (A6, A3, A4, A5) theo Đúng Account

#### 4.1 · A6 — Kho và Kế toán (Thực hiện sớm trước khi chạy A3–A5 số lượng lớn)
1. **A6.1 Chuyển kho nội bộ (`Nguyễn Phước An` — Inventory Admin):**
   - `Tồn kho → Hoạt động → Chuyển kho → Mới`: Loại hoạt động `Chuyển kho nội bộ`, Nguồn `WH/Stock/Kho Nhân xanh`, Đích `WH/Stock/Xưởng sản xuất`, SP `[NVL-0001] Nhân xanh Robusta S18` (`10 kg`) → **Xác nhận (`Validate`)**.
2. **A6.2 Kiểm kê định kỳ (`Nguyễn Phước An` — Inventory Admin):**
   - `Tồn kho → Hoạt động → Kiểm kê thực tế`: Tìm `[NVL-0009] Thùng carton đóng gói` tại `WH/Stock/Kho Bao bì` (đang `300`), sửa cột *Số lượng đếm được* thành `298` → bấm **Áp dụng (`Apply`)** ở dòng đó.

#### 4.2 · A3 — Quy trình Procure-to-Pay (`>= 10` PO, `>= 3` NCC, `>= 8` Nhập, `>= 6` Bill, `>= 4` Thanh toán)
1. **Nhánh 1 — Duyệt đơn vượt ngưỡng `>= 10.000.000 ₫` bởi 2 USER KHÁC NHAU (BẮT BUỘC A3b):**
   - **Tạo đơn (`Lê Phong Nhã` hoặc `Nguyễn Phước An` — quyền Purchase User):** `Mua hàng → Mới`, chọn `Vựa Nhân Xanh Pleiku`, `5` **`Bao 25 kg`** `[NVL-0001] Nhân xanh Robusta S18` (`13.062.500 ₫ >= 10 triệu`) → bấm **Xác nhận đơn hàng**. Đơn sẽ dừng ở **`Cần phê duyệt (To Approve)`**.
   - **Duyệt đơn (`Châu Gia An` — Purchase Administrator):** Đăng nhập account `24520037@gm.uit.edu.vn`, mở đơn đó → bấm **Phê duyệt đơn hàng (`Approve Order`)**.
   - **Nhận hàng (`Nguyễn Phước An` — Inventory Admin):** Mở phiếu nhập → **Xác nhận (`Validate`)** (kiểm tra tồn kho tăng đúng `125 kg`).
   - **Hóa đơn & Thanh toán (`Châu Gia An` — Invoicing hoặc `Lê Phong Nhã` — Accounting Admin):**
     - *Mẹo UI Odoo 20:* Bên trong form PO có nút `Upload Bill`; để tạo hóa đơn từ PO, quay ra danh sách `Đơn mua hàng`, tick chọn PO đó → bấm **`Tạo hóa đơn`** ở thanh trên cùng → nhập *Ngày hóa đơn* → **Xác nhận** → **Thanh toán**.
2. **Nhánh 2 — Đơn dưới ngưỡng + Nhận thiếu & Backorder + Đối chiếu 3 bên (`Châu Gia An` & `Nguyễn Phước An`):**
   - `Châu Gia An` tạo PO dưới `10.000.000 ₫` (vd `20 kg` `[NVL-0003] Nhân xanh Culi Robusta`, `2.420.000 ₫`) → **Xác nhận** (tự chuyển thành `Đơn mua hàng` không cần duyệt).
   - `Nguyễn Phước An` nhận đợt 1 **`15 kg`** → **Xác nhận** → chọn **Tạo đơn hàng tách kiện (`Create Backorder`)**.
   - `Châu Gia An` lập hóa đơn đợt 1 (Odoo chỉ cho lập đúng **`15 kg`** theo *On received quantities*) → **Xác nhận** → **Thanh toán**.
   - `Nguyễn Phước An` mở phiếu Backorder nhận nốt **`5 kg`** → `Châu Gia An` lập hóa đơn & thanh toán nốt `5 kg`.
3. **Nhánh 3 — PO tự sinh từ Reordering Rule (`Nguyễn Phước An` & `Châu Gia An`):**
   - `Nguyễn Phước An` vào `Tồn kho → Hoạt động → Bổ sung`, chọn 1 dòng NVL (vd `Nhân xanh Moka S18 Cầu Đất`), nhập số lượng đặt `10` → bấm **Đặt hàng (`Order Once`)** → sinh RFQ có nguồn `OP/...`.
   - `Châu Gia An` mở RFQ đó → **Xác nhận** → `Nguyễn Phước An` nhận hàng → `Châu Gia An` lập & thanh toán hóa đơn.
4. **Hoàn thành đủ chỉ tiêu số lượng (`Châu Gia An`, `Nguyễn Phước An`, `Lê Phong Nhã`):**
   - Tạo & hoàn thành thêm 7 PO nữa từ các NCC khác (`HTX Cà Phê Đắk Lắk`, `Công ty TNHH Bao Bì Á Châu`, `Công ty TNHH In Nhãn Việt`, `Công ty TNHH Thủy Tinh Bình Minh`) để đạt tổng **`>= 10` PO xác nhận**, **`>= 8` phiếu nhập hoàn tất**, **`>= 6` hóa đơn NCC xác nhận**, **`>= 4` hóa đơn NCC đã thanh toán**.

#### 4.3 · A4 — Quy trình Order-to-Cash (`>= 15` Báo giá, `>= 5` KH, `>= 10` SO, `>= 8` Giao, `>= 8` HĐ, `>= 5` Thu tiền)
1. **Nhánh 1 — Đơn giao thiếu Backorder + Trả hàng & Credit Note (`Lê Phong Nhã` & `Nguyễn Phước An`):**
   - `Lê Phong Nhã` (Sales Admin): tạo đơn cho `Quán Cà Phê Hẻm Xưa`, `10` gói `[TP-0003] Cà phê Arabica 250g` → **Xác nhận**.
   - `Nguyễn Phước An` (Inventory Admin): giao trước **`8` gói** → **Xác nhận** → chọn **Tạo đơn hàng tách kiện (`Create Backorder`)** cho `2` gói còn lại.
   - `Lê Phong Nhã` (Accounting Admin): tạo hóa đơn đợt 1 (hệ thống tự lấy **`8` gói** theo *Delivered quantities*) → **Xác nhận** → **Thanh toán**.
   - `Nguyễn Phước An`: giao nốt `2` gói Backorder → `Lê Phong Nhã` tạo & thu tiền hóa đơn thứ 2 (`2` gói).
   - **Trả hàng & Credit Note:** `Nguyễn Phước An` mở phiếu giao `2` gói → bấm **Trả hàng (`Return`)** → xác nhận phiếu nhập trả `WH/IN/...`. Sau đó `Lê Phong Nhã` mở hóa đơn `2` gói → bấm **Giấy báo có (`Credit Note`)** → nhập lý do → **Đảo ngược** → **Xác nhận** (đối soát về `0 ₫`).
2. **Nhánh 2 — Đơn bán MTO nối sang Sản xuất (`Lê Phong Nhã`):**
   - `Lê Phong Nhã`: tạo đơn bán cho `Chuỗi Cà Phê Góc Phố`, `40` gói `[TP-0012] Cà phê Robusta Honey 250g` (route MTO + Manufacture) → **Xác nhận** → tự sinh nút **`1 Sản xuất` (`WH/MO/...`)**. Chờ `Nguyễn Vân Thụy Trang` sản xuất xong ở bước A5 rồi `Nguyễn Phước An` giao hàng và `Lê Phong Nhã` xuất hóa đơn + thu tiền.
3. **Hoàn thành đủ chỉ tiêu (`Lê Phong Nhã`, `Nguyễn Phước An`):**
   - Tạo thêm báo giá cho đủ **`>= 15` báo giá** trên **`>= 5` khách hàng** (giữ vài báo giá chưa xác nhận, xác nhận **`>= 10` đơn bán**), giao **`>= 8` phiếu giao**, xuất **`>= 8` hóa đơn bán**, thu tiền **`>= 5` hóa đơn**. *(Tạo thêm 1 đơn `>= 3.000.000 ₫` và 1 đơn `< 3.000.000 ₫` để test Automation Rule B12.)*

#### 4.4 · A5 — Quy trình Sản xuất (`>= 5` MO, Work Orders, Scrap, Lots, BoM nhiều cấp, MO Overview)
- **Account thực hiện toàn bộ A5:** **Nguyễn Vân Thụy Trang** (`24521818@gm.uit.edu.vn` — Manufacturing Administrator):
  1. **MO 1 (MTO từ đơn bán A4 + Work Orders + Scrap + MO Overview):** Mở lệnh sản xuất MTO tự sinh từ đơn bán `TP-0012` → sang tab **Công đoạn (`Work Orders`)** bấm **Bắt đầu → Hoàn tất** từng công đoạn (*Rang → Đóng gói → Kiểm tra chất lượng*) → bấm **Phế phẩm (`Scrap`)** hủy `1` `Túi cà phê 250g` → bấm **Sản xuất (`Produce All`)** → mở nút **Tổng quan (`MO Overview`)** chụp ảnh giá thành (NVL + Work Center).
  2. **MO 2 (Theo dõi theo Lô — A5.6):** Tạo MO mới cho `40` gói `[TP-0011] Cà phê Moka Cầu Đất 250g` → **Xác nhận** → tại ô *Số lô/sê-ri*, tạo lô **`LOT-MOKA-001`** → hoàn tất công đoạn & bấm **Sản xuất**.
  3. **MO 3 & MO 4 (BoM nhiều cấp — A5.3):** Tạo & hoàn tất MO cho `10 kg` `[BTP-0001] Nhân rang Robusta (bán thành phẩm)` (`BOM-BTP-ROB`), sau đó tạo & hoàn tất MO cho `40` gói `[TP-0001] Cà phê Robusta 250g` (`BOM-CF-ROB-250`, tiêu thụ `10 kg` `BTP-0001` vừa tạo).
  4. **MO 5 (Đủ `>= 5` MO + test QCP00002 B13):** Tạo & hoàn tất thêm ít nhất 1 MO nữa (vd `40` gói `[TP-0005] Cà phê Đỉnh Vị 250g`).

---

### Giai đoạn 5 · A7, A8, A9, B9, B10, B11, B12, B13 & A10

| Bước | Account thực hiện | Hướng dẫn chi tiết |
|---|---|---|
| **A7 (8 Favorite Shared)** | **Lê Phong Nhã** *(hoặc từng trưởng bộ phận tạo trong app mình)* | Tạo đủ 8 báo cáo ở 5 app (*Purchase: 2, Sales: 2, Inventory: 2, Manufacturing: 1, Accounting: 1*), gồm nhóm theo NCC, nhóm sản phẩm, tháng và ≥ 1 Pivot 2 chiều. Khi lưu trong `Yêu thích → Lưu tìm kiếm hiện tại`, **chỉ tick `Chia sẻ` (Shared)**, không tick Mặc định. |
| **A8a & B10 (Studio + Script)** | **Nguyễn Phước An** *(hoặc Admin)* | Bật **Studio**, tạo App/Model `Đánh giá NCC` (`x_anh_gia_nha_cung_cap`) gồm 6 field (`Nhà cung cấp` Many2one `res.partner`, `Đơn mua` Many2one `purchase.order`, `Ngày đánh giá` Date, `Điểm đúng hạn` Integer, `Điểm chất lượng` Integer, `Ghi chú` Text).<br>Sau đó `Nguyễn Phước An` tự tạo **API Key** của mình trong *Tùy chọn → Bảo mật tài khoản* và chạy `api_scripts/b10_vendor_rating.py --apply` để tự động chấm điểm các phiếu nhập hoàn tất. |
| **A8b & B11 (Mẫu in PDF)** | **Nguyễn Vân Thụy Trang** *(hoặc Admin)* | Vào `Mua hàng → Đơn mua hàng`, mở 1 đơn, bật **Studio → Báo cáo → Mới** (không sửa mẫu có sẵn!), chọn **External layout**, đặt tên `Phiếu đề nghị mua hàng 90S`, kéo thông tin đối tác + bảng `order_line` + `amount_total` → **Lưu**. Vào đơn mua bấm **In → Phiếu đề nghị mua hàng 90S** xuất thử PDF chụp ảnh cho B11. |
| **A8c & B11 (Dashboard)** | **Nguyễn Vân Thụy Trang** *(hoặc Admin)* | Từ các báo cáo ở A7 bấm **Chèn vào Bảng tính (`Insert in Spreadsheet`)** vào chung 1 bảng tính 4 ô lưới (`Mua hàng`, `Kho`, `Bán hàng`, `Sản xuất`), thêm Bộ lọc toàn cục `Thời gian`, rồi xuất bản thành Dashboard `90S Coffee - Điều hành ERP` trong **Trang tổng quan**. |
| **A9 & B9 (Automation + n8n)** | **Admin — Lê Phong Nhã** & **Châu Gia An** | 1) **Admin** bật `?debug=1`, vào `Cài đặt → Kỹ thuật → Tự động hóa → Quy tắc tự động hóa`, tạo **6 rule nghiệp vụ** (đều có Domain, ≥ 3 model, ≥ 3 trigger có trigger thời gian, ≥ 3 action, ≥ 1 multi-action, không Execute Code) + **1 rule Webhook** trên `mrp.production` (khi `State is set to: Done`, gửi `name, product_id, product_qty, user_id`).<br>2) **Châu Gia An** tạo bot Telegram (`@BotFather`), import 3 workflow `deliverables/integrations/n8n_workflow_*.json` lên n8n Cloud, gắn Credentials (không lộ token), Active workflow và đưa Production URL cho **Admin** dán vào Webhook Rule.<br>3) **Nguyễn Vân Thụy Trang** hoàn tất 1 MO mới để Telegram nhận tin nhắn và Odoo tự ghi log note `Đã gửi thông báo Telegram: ...` (**A9f**). |
| **B12 (Kiểm thử 6 rule)** | **Nguyễn Phước An** | Test lần lượt cả trường hợp **Thỏa điều kiện** và **Không thỏa điều kiện** cho 6 rule, chụp ảnh chatter/activity. *(Lưu ý: 2 rule theo ngày và `After last update` chạy qua cron của Odoo nên đặt ngày gần và đợi chu kỳ cron chạy rồi chụp ảnh.)* |
| **B13 (Quality Control)** | **Nguyễn Vân Thụy Trang** | Vào `Chất lượng → Điểm kiểm soát`, tạo `QCP00001` (`QC Đầu vào - Nhân xanh` trên Phiếu nhập kho) và `QCP00002` (`QC Sau Rang - Thành phẩm` trên Lệnh sản xuất). Chạy thử 1 lần Đạt và 1 lần Không đạt để chụp minh chứng cho B13. |
| **A10 (Vận hành sạch)** | **Admin — Lê Phong Nhã** *(cùng 3 bạn rà app mình)* | Kiểm tra trước giờ nộp: `Tồn kho → Chuyển kho` (lọc **Trễ**: 0), `Mua hàng` (lọc **Chờ hóa đơn**: 0), `Bán hàng` (lọc **Cần xuất hóa đơn**: 0), `Kế toán` (lọc **Nháp**: 0), `Tồn kho → Vị trí` (lọc **Vị trí nội bộ**: không có tồn âm), không có MO trễ quá 7 ngày. |

---

## BẢNG CHỨNG TỪ MẪU ĐÃ CHẠY THỬ THÀNH CÔNG TRÊN `edu-uit-erp-90s-coffee` (ĐỂ ĐỐI CHIẾU)

Nhóm có thể mở trực tiếp các chứng từ sau trên `https://edu-uit-erp-90s-coffee.odoo.com` để xem lại cách thao tác, màn hình kết quả và đối chiếu số liệu trong `deliverables/Nhom01_Report.docx`:

| Hạng mục | Số chứng từ / Mã kỹ thuật trên `edu-uit-erp-90s-coffee` |
|---|---|
| **A6 Kho & Kế toán** | `WH/INT/00001` (`10 kg` `NVL-0001`), Kiểm kê `NVL-0009` (`300 → 298`), Định giá `Perpetual at invoicing + AVCO` |
| **A3 Mua hàng (P2P)** | `P00001` (nhận thiếu `15 + 5 kg`: `WH/IN/00001`, `WH/IN/00002`, `BILL/2026/12/0001..0002`), `P00002` (`5 Bao 25 kg = 125 kg`, `WH/IN/00003`, `BILL/2026/12/0003`), `P00003` (nguồn `OP/00004`, `WH/IN/00004`, `BILL/2026/12/0004`), `P00004` (qua `QC00001`, `WH/IN/00006`, `BILL/2026/12/0005`) |
| **A4 Bán hàng (O2C)** | `S00002` (giao thiếu `8 + 2`: `WH/OUT/00001..00002`, `INV/2026/00001..00002`, trả hàng `WH/IN/00005` + Credit Note `RINV/2026/00001`), `S00003` (MTO → `WH/MO/00001` → `WH/OUT/00003` → `INV/2026/00003`, COGS `632/152` `1.800.692 ₫`, Margin `2.159.308 ₫`), `S00004` (`550.000 ₫`, test non-match Rule #4), `S00005` (`3.960.000 ₫`, test match Rule #4) |
| **A5 Sản xuất** | `WH/MO/00001` (MTO, 3 Work Orders, `SP/00001`, MO Overview `1.800.692 ₫`), `WH/MO/00002` (`TP-0011`, `LOT-MOKA-001`), `WH/MO/00003` (`BTP-0001`) → `WH/MO/00004` (`TP-0001` BoM nhiều cấp), `WH/MO/00005` (`TP-0005`, qua `QC00002`, trigger Rule #6) |
| **A7 / A8 / A9 / B13** | 8 Favorites `ir.filters/10..17`; Studio `x_anh_gia_nha_cung_cap`; PDF `Phiếu đề nghị mua hàng 90S`; Dashboard `90S Coffee - Điều hành ERP`; 7 Automation Rules (`base.automation/1..7`); Quality Control Points `QCP00001`, `QCP00002` |

---

## PHẦN B — BỔ SUNG BÁO CÁO, API POSTMAN, VIDEO & ĐÓNG GÓI NỘP BÀI

1. **B3–B5 (BPMN Camunda Modeler Desktop):**
   - Mở 3 file `deliverables/bpmn/Nhom01_QuyTrinh_{P2P,O2C,SanXuat}.bpmn` bằng **Camunda Modeler Desktop** (kiểm tra hiển thị) và có thể chọn `File → Export As → PNG`.
2. **B8 (Postman — Mỗi thành viên tự chạy bằng API Key của chính mình):**
   - Import `deliverables/api/Nhom01_Postman_Collection.json` & `Nhom01_Postman_Environment.json`.
   - Mỗi người vào Odoo → *Tùy chọn → Bảo mật tài khoản → Tạo API Key* (`RPC`, hạn `1 day`), dán vào biến **`{{api_key}}`** (type `secret`) trong Postman Environment.
   - Chạy đúng thư mục của mình: **Châu Gia An** (`1. P2P`), **Lê Phong Nhã** (`2. O2C` + `5. Error Handling`), **Nguyễn Vân Thụy Trang** (`3. Sản xuất`), **Nguyễn Phước An** (`4. Kho`). Chụp ảnh kết quả (**che API key**).
3. **B14 (Video báo cáo `<= 20` phút):**
   - Quay theo `deliverables/video/Nhom01_KichBan_Video_Nhom.md`, đủ 4 thành viên thuyết minh; che toàn bộ API key, Bot Token, Chat ID, Webhook URL. Upload YouTube *Unlisted* hoặc Google Drive *Anyone with the link*, dán link lên trang bìa `Nhom01_Report.docx`.
4. **B15 (Đóng gói nộp LMS):**
   - Chèn ảnh chụp thực tế từ database sạch vào các ô `[Chèn ảnh ...]` trong `deliverables/Nhom01_Report.docx`, xóa hết chữ `[Chèn ảnh ...]`, bấm chuột phải vào Mục lục → **Update Field → Update entire table**, xuất ra `Nhom01_Report.pdf`.
   - Nén đúng 7 file sau thành **`Nhom01_DoAnERP.zip`** (không dùng `.rar`):
     - `Nhom01_Report.docx`
     - `Nhom01_Report.pdf`
     - `Nhom01_QuyTrinh_P2P.bpmn`
     - `Nhom01_QuyTrinh_O2C.bpmn`
     - `Nhom01_QuyTrinh_SanXuat.bpmn`
     - `Nhom01_Import_DuLieuChu.xlsx`
     - `Nhom01_ThanhVien.xlsx`
