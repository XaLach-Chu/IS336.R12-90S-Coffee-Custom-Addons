# 90S Coffee – Dữ liệu nền (master data) và hướng dẫn import

Tài liệu dành cho các thành viên trong nhóm. Dữ liệu dưới đây **đã được import** vào database
`edu-uit-erp-90s-coffee` (Odoo 20.0+e, bản cloud gói Education). Các file CSV trong thư mục này là
nguồn dữ liệu đã dùng, để đối chiếu, cập nhật hoặc nạp lại vào một database mới.

> Thư mục này thay cho `README-Setup-Guide.md` (hướng dẫn cũ viết cho Odoo 17 + Docker, không còn dùng).
> Odoo Online không cài được module Python tự viết, nên thư mục `custom_addons/` và Docker không dùng cho đồ án.

---

## 1. Trạng thái hiện tại

**Database đã có đủ dữ liệu nền. Đừng chạy lại `--apply` trên database này** (xem mục 5).

| File | Model Odoo | Nội dung | Số lượng |
|---|---|---|---|
| `company.csv` | `res.company` | Thông tin công ty (cập nhật công ty chính) | 1 |
| `00_contact_tags.csv` | `res.partner.category` | Nhãn liên hệ (VIP, Đại lý, OEM, nhà cung cấp…) | 9 |
| `01_product_categories.csv` | `product.category` | Nhóm sản phẩm | 8 |
| `01b_uom_purchase.csv` | `uom.uom` | Đơn vị mua `Bao 25 kg` (= 25 kg) | 1 |
| `02_locations.csv` | `stock.location` | Vị trí kho dưới `WH/Stock` | 4 |
| `03_work_centers.csv` | `mrp.workcenter` | Máy rang, Khu đóng gói, Bàn QC | 3 |
| `04_vendors.csv` | `res.partner` | Nhà cung cấp | 6 |
| `05_products.csv` | `product.template` | Sản phẩm (kèm dòng nhà cung cấp) | 28 |
| `06_pricelists.csv` | `product.pricelist` | Bảng giá (đang bị lưu trữ vì chưa bật tính năng Pricelists) | 4 |
| `07_customers.csv` | `res.partner` | Khách hàng | 10 |
| `08_bom.csv` | `mrp.bom` | Công thức sản xuất | 14 |
| `10_opening_stock.csv` | `stock.quant` | Tồn đầu kỳ (đã Apply) | 20 dòng |
| `11_reordering_rules.csv` | `stock.warehouse.orderpoint` | Quy tắc đặt hàng lại (min/max) | 9 |

Thư mục `bo/` chứa các file **không dùng** (users, employees, đơn mua, đơn bán nháp). User và nhân viên đã tạo
trực tiếp trên web; đơn mua, đơn bán do nhóm tự tạo khi chạy quy trình.

### Quy tắc mã hóa (dùng cho báo cáo mục B2)

| Tiền tố | Nhóm | Ví dụ | External ID |
|---|---|---|---|
| `NVL-` | Nguyên vật liệu (nhân xanh, bao bì) | `NVL-0001` | `nvl_0001` |
| `QT-` | Quà tặng khuyến mãi | `QT-0001` | `qt_0001` |
| `BTP-` | Bán thành phẩm | `BTP-0001` | `btp_0001` |
| `TP-` | Thành phẩm | `TP-0001` | `tp_0001` |
| `DV-` | Dịch vụ | `DV-0001` | `dv_0001` |

Đối tác: nhà cung cấp `ncc_<tên>` (vd `ncc_vuapleiku`), khách hàng `kh_<tên>` (vd `kh_hemxua`).
BoM: `bom_<…>` (vd `bom_cf_rob_250`). Nhóm sản phẩm: `cat_<…>`.
External ID nằm ở module `__import__`, cột đầu tiên `External ID` của các file CSV.

### Chuỗi sản xuất (BoM nhiều cấp)

`Nhân xanh Robusta S18` → (Rang) → `BTP-0001 Nhân rang Robusta` → (Đóng gói, QC) → `TP-0001/0002 Cà phê Robusta 250g/1kg`
Tương tự cho Arabica (`BTP-0002` → `TP-0003/0004`). Các sản phẩm phối trộn và `TP-0011`, `TP-0012` rang trực tiếp từ nhân xanh.

Hai sản phẩm gắn sẵn cho đề bài:
- `TP-0012 Cà phê Robusta Honey 250g`: route **MTO + Manufacture** (dùng cho A5, lệnh sản xuất tự tạo từ đơn bán).
- `TP-0011 Cà phê Moka Cầu Đất 250g`: **theo dõi theo lô** (dùng cho A5, số lô). Hai sản phẩm này chưa có tồn kho.

`NVL-0001 Nhân xanh Robusta S18` có 2 nhà cung cấp, trong đó một dòng mua theo đơn vị `Bao 25 kg`.

---

## 2. Cập nhật dữ liệu bằng import (đề bài B2)

Các file `04`, `05`, `07`, `01`, `01b` có cột `External ID`, nên import lại **cập nhật** bản ghi cũ thay vì tạo trùng.

Cách làm thủ công trên giao diện:
1. Mở danh sách (Inventory → Products, hoặc Contacts), chọn bản ghi, **Actions → Export**,
   bật **I want to update data (Import-Compatible Export)** để file có cột External ID.
2. Sửa giá hoặc thông tin trong Excel.
3. Bánh răng → **Import records**, chọn file, kiểm tra ánh xạ cột, **Import**.
4. Đối chiếu số bản ghi: không tăng thêm so với trước khi import.

---

## 3. Chạy script import (chỉ khi cần nạp vào database MỚI)

Script: [`../api_scripts/import_all.py`](../api_scripts/import_all.py). Nó đọc từng CSV, gọi hàm `load` của Odoo qua
JSON-2 API (cùng cơ chế nút Import trên giao diện), theo đúng thứ tự file.

### 3.1. Tạo API key
Odoo → ảnh đại diện → **Preferences** → **Account Security** → **New API Key**.
- Scope: **RPC**. Thời hạn: **1 day**. Tên key tùy ý.
- Key chỉ hiện **một lần**, copy ngay. Key có quyền bằng đúng user tạo ra nó.
- **Không dán key vào chat, file, ảnh hay commit lên git.** Lỡ lộ thì xóa key ngay trong Preferences.

### 3.2. Đặt key vào biến môi trường (key chỉ sống trong cửa sổ terminal đó)

Git Bash:
```bash
export ODOO_API_KEY="dán-key-vào-đây"
```
PowerShell:
```powershell
$env:ODOO_API_KEY = "dán-key-vào-đây"
```
Script **không** tự đọc file `.env`.

### 3.3. Chạy thử, rồi chạy thật
```bash
python api_scripts/import_all.py            # chạy thử: kiểm tra file + kết nối, KHÔNG ghi gì
python api_scripts/import_all.py --apply    # ghi thật
python api_scripts/import_all.py --apply --only 05_products.csv   # chỉ chạy một số file
```
Nếu một file lỗi, script in ra từng dòng lỗi và dừng. Mỗi file được nạp bằng một lệnh nên file lỗi không tạo gì
(riêng `01_product_categories.csv` nạp từng bản ghi một vì nhóm con tham chiếu nhóm cha).

Đổi URL hoặc tên database ở đầu file `import_all.py` (`BASE_URL`, `DATABASE`) nếu dùng database khác.

---

## 4. Những điểm khác biệt Odoo 20 đã được xử lý trong CSV

Nếu thêm dữ liệu mới, hãy theo các quy ước sau:

- Script gọi API với ngữ cảnh `en_US`, nên giá trị chọn viết **tiếng Anh**: `Goods`, `Internal`, `Units`, `kg`,
  `Manufacture this product`, `Discount`, `Fixed Price`, `On received quantities`, `By Lots`.
- Loại sản phẩm là `Goods`/`Service`; theo dõi tồn kho dùng cột `Track Inventory` (TRUE/FALSE). Không còn "Storable Product".
- Không có nhóm gốc `All`. Nhóm cấp trên để trống cột `Parent Category`.
- Nhóm sản phẩm tham chiếu bằng **tên ngắn** (vd `Nhân xanh`, không phải đường dẫn đầy đủ).
- Vị trí kho tham chiếu bằng tên đầy đủ, mã kho là `WH` (vd `WH/Stock/Kho Nhân xanh`).
- Route `Buy` và `Manufacture` mặc định không gán được lên sản phẩm; script bật `product_selectable` cho hai route này
  trước khi nạp sản phẩm.
- Đối tác dùng cột `Is a Company` (TRUE/FALSE) thay cho `Company Type`.
- Work center không còn cột Capacity (năng lực khai báo riêng theo sản phẩm).
- Không còn cột `Purchase UoM` trên sản phẩm; đơn vị mua đặt ở dòng nhà cung cấp (`Vendors/Unit`).
- Email đối tác dùng tên miền `*.example.com` (dữ liệu hư cấu theo đề).

---

## 5. Cảnh báo quan trọng

- **Không chạy lại `--apply` trên database đã import.** Các file có External ID (`01`, `01b`, `04`, `05`, `07`) và
  `08_bom.csv` cập nhật được tại chỗ. Riêng `10_opening_stock.csv` và `11_reordering_rules.csv` **không có khóa chống trùng**
  nên chạy lại sẽ tạo thêm tồn kho và quy tắc trùng. Script chỉ nhớ file đã chạy trong `api_scripts/.import_state.json`
  trên **máy của người đã chạy**, file này không có trên git.
- `08_bom.csv` khi chạy lại sẽ **xóa các BoM cũ cùng mã rồi tạo lại**; sẽ lỗi nếu BoM đã có lệnh sản xuất.
- Dữ liệu bảng giá (`06`) đang bị lưu trữ; muốn dùng, bật **Pricelists** trong Sales → Settings rồi bỏ lưu trữ các bảng giá.
- Không xóa dữ liệu dùng để chấm cho đến khi có điểm (đề bài, mục 2).
