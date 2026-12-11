# Kịch bản video nhóm (B14) – Nhóm 01, tối đa 20 phút

Tổng thời lượng dự kiến: **19 phút** (còn 1 phút dự phòng). Quay màn hình Odoo `edu-uit-erp-90s-coffee`, mỗi cảnh một người trình bày.
Chuẩn bị trước: các chứng từ đã chạy xong ở mỗi quy trình (để mở lại, không chờ thao tác dài), Postman và n8n đã cấu hình, bản đồ BPMN mở sẵn.

| # | Cảnh | Người trình bày | Phút | Màn hình | Lời thoại chính |
|---|---|---|---|---|---|
| 1 | B1 Giới thiệu case, pain point, KPI | Lê Phong Nhã | 1:30 | Slide hoặc báo cáo B1 | 90S Coffee rang xay cà phê; 4 vấn đề P1–P4, KPI trước/sau; 4 phòng ban và người phụ trách |
| 2 | B2 Dữ liệu chủ | Nguyễn Phước An | 1:30 | Products, BoM, Contacts; file import | Mã NVL-/BTP-/TP-, External ID, import cập nhật không trùng |
| 3 | B3 Mua hàng P2P | Châu Gia An | 2:30 | BPMN P2P rồi Odoo | Từ nhu cầu mua đến thanh toán; đơn vượt ngưỡng cần duyệt; đối chiếu 3 bên (Received quantities) |
| 4 | B4 Bán hàng O2C | Lê Phong Nhã | 2:30 | BPMN O2C rồi Odoo | Báo giá, đơn, giao, hóa đơn, thu tiền; nhánh MTO và trả hàng + credit note |
| 5 | B5 Sản xuất | Nguyễn Vân Thụy Trang | 2:30 | BPMN sản xuất rồi Odoo | BoM nhiều cấp, work order, scrap, giá thành ở MO Overview |
| 6 | B6 Chuỗi liên thông và bút toán | Nguyễn Phước An | 1:30 | Chuỗi chứng từ; Journal Entries | Đơn bán MTO → MO → PO → nhập → giao; bút toán Perpetual (at invoicing), lãi gộp |
| 7 | B7 Báo cáo | Lê Phong Nhã | 1:00 | 2–3 báo cáo Favorite | Chọn loại biểu đồ, nhận định, hành động |
| 8 | B8 API JSON-2 | Nguyễn Vân Thụy Trang | 1:30 | Postman | Header Bearer + database; tạo đơn mua; một lỗi cố ý và cách sửa |
| 9 | B9 n8n, Telegram | Châu Gia An | 2:00 | Rule, n8n, Telegram | Hoàn tất MO → webhook → Telegram + log note; **che URL, token** |
| 10 | B10–B11 Tùy biến, mẫu in, dashboard | Nguyễn Phước An | 1:30 | Studio, PDF, dashboard | Model đánh giá NCC; mẫu in; bộ lọc thời gian |
| 11 | B12–B13 Automation, đề xuất khác biệt | Nguyễn Vân Thụy Trang | 1:00 | Rule chạy, đề xuất | 6 rule; kiểm soát chất lượng tại nguồn |
| | **Tổng** | | **19:00** | | |

## Che thông tin nhạy cảm (kiểm tra trước khi đăng)
- API key, bot token Telegram, URL webhook n8n, mật khẩu: không để hiện trên màn hình (che hoặc cắt).
- Không mở trang Preferences › Account Security khi quay.

## Checklist quay
1. Chạy thử toàn bộ một lần, tổng thời lượng ≤ 20 phút.
2. Mỗi thành viên có ít nhất một cảnh (đã đủ ở bảng trên).
3. Tải lên YouTube Unlisted hoặc Google Drive (ai có link xem được), dán link vào bìa báo cáo.
