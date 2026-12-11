# Hướng dẫn phần cá nhân C1–C10 – Lê Phong Nhã (24521222)

**Chỉ là hướng dẫn. Bạn phải tự tay tạo mọi bản ghi trên Odoo, không dùng import, không nhờ người khác làm hộ (làm hộ bị 0 điểm).**

## Quy ước bắt buộc
- Tên mọi bản ghi kết thúc bằng ` - 24521222`.
- Internal Reference: `24521222-NVL1`, `24521222-NVL2`, `24521222-TP1`.
- Email đối tác: `...@24521222.example.com`.

## Chuỗi số lượng phải khớp
Mua NVL1 30 và NVL2 15 → sản xuất 5 thành phẩm, hủy (scrap) 1 → bán 4 → khách trả 1 → đơn MTO 3 → còn 13 NVL1 ở kho → dưới Min 20 (Max 40) nên bộ đặt hàng lại sinh nhu cầu mua.
Làm theo đúng thứ tự C1 → C10 theo đề (thư mục `Yêu cầu đồ án môn học-20261211`), ghi lại số chứng từ của mình để trả lời vấn đáp.

## Các bước (đối chiếu đề để biết chi tiết từng mục)
| Mục | Việc cần làm | Kết quả phải thấy |
|---|---|---|
| C1–C2 | Tạo nhà cung cấp, khách hàng và 3 sản phẩm theo quy ước | Bản ghi có hậu tố `- 24521222` |
| C3 | Tạo BoM thành phẩm TP1 từ NVL1, NVL2 | BoM hiển thị đủ thành phần |
| C4 | Mua 30 NVL1 và 15 NVL2, nhận hàng, hóa đơn, thanh toán | Tồn NVL1 = 30, NVL2 = 15 |
| C5 | Lệnh sản xuất 5 TP1, scrap 1 | TP1 tồn = 4 |
| C6 | Bán 4 TP1, giao, hóa đơn, thu tiền | Tồn TP1 = 0 |
| C7 | Khách trả 1, credit note | Tồn TP1 = 1 |
| C8 | Đơn bán 3 TP1 theo MTO | MO tự tạo và chạy |
| C9 | Kiểm tra tồn NVL1 còn 13 | Dưới Min 20 |
| C10 | Reordering rule Min 20 / Max 40 | Nhu cầu mua sinh ra |

## Vai trò trong dự án nhóm
Nhóm trưởng; phụ trách quy trình bán hàng O2C (B4), B1, tóm tắt báo cáo. Trong video nhóm trình bày cảnh 1, 4, 7.

## Kịch bản video cá nhân (≤ 5 phút)
1. Giới thiệu (15 giây): tên, MSSV, vai trò.
2. Thao tác trực tiếp trên Odoo lần lượt C1 → C10, nói rõ mỗi bước làm gì và vì sao.
3. Kết (15 giây): tóm tắt tồn kho cuối và bút toán chính.
Không che tên và MSSV trên các bản ghi. Che API key nếu có hiện.

## Câu hỏi vấn đáp thường gặp
- Vì sao hóa đơn NCC chỉ lập theo số lượng đã nhận?
- Scrap ảnh hưởng tồn kho và giá thành thế nào?
- MTO khác reordering rule ở điểm nào?
- Credit note ảnh hưởng công nợ ra sao?
