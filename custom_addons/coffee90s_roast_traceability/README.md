# 90S Coffee — Quản lý Mẻ Rang, QC Cupping & Truy xuất QR (`coffee90s_roast_traceability`)

Custom Module chức năng hữu ích cho **Odoo 17.0** — Đồ án môn học **IS336.R12 (ERP)** — **Nhóm 01** (Doanh nghiệp **90S Coffee**).
Sinh viên phụ trách chính: **Nguyễn Phước An (MSSV: 24520064)**.

## Tính năng cốt lõi
1. **Hồ sơ Công thức Rang (`coffee90s.roast.profile`)**: Quản lý nhiệt độ, thời gian, biên độ hao hụt chuẩn (14.5%–18.5%), công thức riêng của đối tác gia công OEM, ghi chú hương vị & hướng dẫn pha chế.
2. **Quản lý Mẻ Rang & Kiểm soát Hao hụt (`coffee90s.roast.batch`)**:
   - Liên kết trực tiếp với Lệnh sản xuất (`mrp.production`) và Đơn bán hàng (`sale.order`).
   - Tự động tính hao hụt nhiệt (kg & %) và cảnh báo lệch định mức (Under-roasted / Over-roasted).
   - Quy trình trạng thái `draft → roasting → qc_pending → approved / rejected` kèm Chatter & Activity.
   - Tự động tạo mã **QR Code** dẫn đến trang truy xuất công khai `/trace/<batch_code>`.
3. **Phiếu QC Cupping chuẩn SCA (`coffee90s.cupping.test`)**: Chấm điểm 10 tiêu chí cảm quan (thang 100), kiểm tra độ ẩm & hạt lỗi, tự động xếp hạng Specialty / Premium / Commercial / Rejected.
4. **Tem QR PDF & Cổng Truy xuất Farm-to-Cup**: Báo cáo QWeb PDF in tem nhãn QR + trang công khai `http://localhost:8069/trace`.
