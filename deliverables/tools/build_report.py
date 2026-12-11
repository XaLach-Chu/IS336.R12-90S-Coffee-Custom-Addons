#!/usr/bin/env python3
"""Điền báo cáo đồ án Nhóm 01 từ mẫu Mau_Bao_Cao_Do_An_ERP.docx.

Chạy:  python deliverables/tools/build_report.py
Kết quả: deliverables/Nhom01_Report.docx

Nguyên tắc: chỉ điền nội dung đã có thật (dữ liệu nền trên database, cấu hình, thiết kế quy trình).
Những gì chỉ có sau khi nhóm chạy quy trình (ảnh chụp, số chứng từ, kết quả kiểm thử, nhận định báo cáo)
được để lại dạng [điền ...] để nhóm bổ sung, không bịa số liệu.
"""
import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Cm
from docx.text.paragraph import Paragraph
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = next((ROOT / "Yêu cầu đồ án môn học-20261211").glob("Mau_Bao_Cao_Do_An_ERP.docx"))
OUT = ROOT / "deliverables" / "Nhom01_Report.docx"
ORG_PNG = ROOT / "deliverables" / "tools" / "org_chart.png"

TODO = "[điền sau khi chạy]"

d = Document(str(TEMPLATE))
P = list(d.paragraphs)
T = list(d.tables)


# ------------------------------------------------------------------ helpers
def set_text(p, text):
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(text)


def to_normal(p):
    p.style = d.styles["Normal"]


def insert_after(p, text, style="Normal"):
    new = OxmlElement("w:p")
    p._p.addnext(new)
    np_ = Paragraph(new, p._parent)
    np_.style = d.styles[style]
    np_.add_run(text)
    return np_


def delete(p):
    p._p.getparent().remove(p._p)


def write(p, *texts):
    """Thay đoạn hướng dẫn bằng một hoặc nhiều đoạn nội dung (style Normal)."""
    set_text(p, texts[0])
    to_normal(p)
    last = p
    for t in texts[1:]:
        last = insert_after(last, t)
    return last


def replace_in(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    return False


def fill(tbl, rows, labels=False):
    """Điền bảng. rows: danh sách dòng dữ liệu (không gồm tiêu đề). None = giữ nguyên ô đó.
    Tự thêm dòng nếu thiếu, xóa dòng thừa."""
    need = len(rows) + 1
    while len(tbl.rows) < need:
        tr = copy.deepcopy(tbl.rows[-1]._tr)
        tbl._tbl.append(tr)
        for c in tbl.rows[-1].cells:
            c.text = ""
    while len(tbl.rows) > need:
        tbl._tbl.remove(tbl.rows[-1]._tr)
    for ri, row in enumerate(rows, start=1):
        cells = tbl.rows[ri].cells
        for ci, val in enumerate(row):
            if val is not None:
                cells[ci].text = val


def clone_pairs(ph, cap, anchor, items):
    """Nhân đôi cặp (khung ảnh, chú thích) cho các task còn thiếu. items: [(mã, tên)]."""
    last = anchor
    for code, name in items:
        ph2, cap2 = copy.deepcopy(ph._p), copy.deepcopy(cap._p)
        last._p.addnext(ph2)
        ph2.addnext(cap2)
        php, capp = Paragraph(ph2, ph._parent), Paragraph(cap2, cap._parent)
        old = re.search(r"\b([POM]\d{2})\b", php.text).group(1)
        for par in (php, capp):
            for r in par.runs:
                r.text = r.text.replace(old, code)
        replace_in(capp, "[tên task]", name)
        last = capp


# ------------------------------------------------------------------ ảnh sơ đồ tổ chức
def draw_org(path):
    W, H = 1500, 640
    img = Image.new("RGB", (W, H), "white")
    g = ImageDraw.Draw(img)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26)
    fs = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22)

    def box(cx, y, w, h, title, lines, fill):
        g.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + h], radius=14, fill=fill, outline="black", width=3)
        g.text((cx - g.textlength(title, font=fb) / 2, y + 12), title, font=fb, fill="black")
        for i, ln in enumerate(lines):
            g.text((cx - g.textlength(ln, font=fs) / 2, y + 52 + i * 28), ln, font=fs, fill="black")

    box(W / 2, 20, 560, 120, "Ban điều hành 90S Coffee", ["Nhóm trưởng: Lê Phong Nhã", "Chuyên môn: quản trị ERP, QA"], "#fff3cd")
    deps = [
        ("Kinh doanh", ["Lê Phong Nhã", "Sales Administrator"]),
        ("Mua hàng", ["Châu Gia An", "Purchase Administrator"]),
        ("Kho", ["Nguyễn Phước An", "Inventory Administrator"]),
        ("Sản xuất", ["Nguyễn Vân Thụy Trang", "Manufacturing Administrator"]),
        ("Kế toán", ["Hóa đơn, thanh toán", "Accounting (các user có quyền)"]),
    ]
    n, bw = len(deps), 270
    gap = (W - n * bw) / (n + 1)
    g.line([(W / 2, 140), (W / 2, 220)], fill="black", width=3)
    g.line([(gap + bw / 2, 220), (W - gap - bw / 2, 220)], fill="black", width=3)
    for i, (t, ls) in enumerate(deps):
        cx = gap + bw / 2 + i * (bw + gap)
        g.line([(cx, 220), (cx, 300)], fill="black", width=3)
        box(cx, 300, bw, 150, t, ls, "#e3f2fd" if t != "Kế toán" else "#e8f5e9")
    g.text((20, H - 40), "Hình minh họa: các phòng ban và người phụ trách theo cấu hình trên database Odoo", font=fs, fill="#555555")
    img.save(path)


# ------------------------------------------------------------------ bìa
set_text(P[0], "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN – ĐHQG-HCM")
set_text(P[1], "KHOA HỆ THỐNG THÔNG TIN")
set_text(P[4], "Triển khai Odoo ERP cho 90S Coffee")
set_text(P[5], "Nhóm 01")
set_text(P[9], "TP. Hồ Chí Minh, tháng 12 năm 2026")
members = [("24521222", "Lê Phong Nhã", "Nhóm trưởng"), ("24520037", "Châu Gia An", "Thành viên"),
           ("24520064", "Nguyễn Phước An", "Thành viên"), ("24521818", "Nguyễn Vân Thụy Trang", "Thành viên")]
fill(T[0], [[str(i), m, n, r] for i, (m, n, r) in enumerate(members, 1)])
T[1].rows[1].cells[1].text = "https://edu-uit-erp-90s-coffee.odoo.com"
T[1].rows[2].cells[1].text = "[điền link video YouTube Unlisted hoặc Google Drive sau khi quay xong]"

# ------------------------------------------------------------------ tóm tắt
delete(P[11])
fill(T[2], [
    ["B1–B2", "Mô tả case 90S Coffee (rang xay cà phê: mua nhân xanh, rang, đóng gói, bán cho quán, đại lý, OEM); thiết kế từ điển dữ liệu "
              "và quy tắc mã hóa NVL-/BTP-/TP-; đã nhập 28 sản phẩm, 16 đối tác, 14 BoM, 20 dòng tồn đầu kỳ bằng import có External ID."],
    ["B3–B6", "Vẽ 3 quy trình BPMN (P2P, O2C, sản xuất) có pool, lane, gateway, message flow và mã task; thực hiện trên Odoo; "
              "tích hợp chuỗi MTO → sản xuất → mua → giao → hóa đơn và đối chiếu bút toán. " + TODO],
    ["B7–B9", "8 báo cáo Favorite dùng chung, bộ request JSON-2 bằng Postman, tích hợp n8n/Telegram báo lệnh sản xuất hoàn thành và 2 kết nối khác. " + TODO],
    ["B10–B13", "Model Studio đánh giá nhà cung cấp kèm script JSON-2, mẫu in và dashboard, 6 automation rule và đề xuất Quality (kiểm tra chất lượng). " + TODO],
])
fill(T[3], [
    ["24521222", "Lê Phong Nhã", "O2C (B4); phần demo bán hàng", "B1, tóm tắt, A1, rà soát A10"],
    ["24520037", "Châu Gia An", "P2P (B3); phần demo mua hàng", "B9 (n8n, Telegram), Document Layout"],
    ["24520064", "Nguyễn Phước An", "Quản lý kho; B2, B6", "B10, B12 (automation)"],
    ["24521818", "Nguyễn Vân Thụy Trang", "Sản xuất (B5); phần demo sản xuất", "B7, B8 (Postman), B11, B13, biên tập báo cáo"],
])
delete(P[17])
for i in range(20, 28):
    delete(P[i])

# ------------------------------------------------------------------ B1
write(P[30],
      "90S Coffee (Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S) là cơ sở rang xay cà phê tại TP. Thủ Đức, TP. Hồ Chí Minh. "
      "Doanh nghiệp mua cà phê nhân xanh từ các vựa và hợp tác xã tại Gia Lai, Đắk Lắk và Lâm Đồng, rang theo công thức phối trộn, "
      "đóng gói túi 250 g và 1 kg rồi bán cho quán cà phê, đại lý, nhà hàng, thương hiệu OEM và kênh thương mại điện tử.",
      "Case có đủ ba quy trình lõi: mua nguyên vật liệu (nhân xanh, bao bì, tem nhãn), sản xuất (rang, đóng gói, kiểm tra chất lượng) "
      "và bán thành phẩm. Số liệu quy mô bên dưới là dữ liệu hư cấu của nhóm.")
fill(T[4], [
    ["Tên doanh nghiệp", "90S Coffee – Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S (hư cấu theo case)"],
    ["Ngành", "Sản xuất và kinh doanh cà phê rang xay"],
    ["Quy mô (nhân sự, doanh thu, số khách hàng)", "Khoảng 25 nhân sự; doanh thu ước tính 12 tỷ VND/năm; 10 khách hàng doanh nghiệp chính (số liệu hư cấu)"],
    ["Sản phẩm chính", "12 sản phẩm cà phê rang xay 250 g và 1 kg (Robusta, Arabica, Đỉnh Vị, Đam Mê 2, Bí Quyết 3, Moka Cầu Đất, Robusta Honey); "
                       "dịch vụ rang gia công OEM và thiết kế bao bì"],
    ["Nguyên vật liệu chính và nhà cung cấp", "Nhân xanh: Vựa Nhân Xanh Pleiku, HTX Cà Phê Đắk Lắk, HTX Cà Phê Cầu Đất Xanh. "
                                              "Bao bì, tem nhãn, ly quà tặng: Công ty TNHH Bao Bì Á Châu, Công ty TNHH In Nhãn Việt, Công ty TNHH Thủy Tinh Bình Minh"],
    ["Kênh bán hàng", "Quán cà phê, đại lý, nhà hàng (HoReCa), thương hiệu OEM, sàn thương mại điện tử"],
])

delete(P[34])
draw_org(ORG_PNG)
set_text(P[35], "")
P[35].style = d.styles["Normal"]
P[35].add_run().add_picture(str(ORG_PNG), width=Cm(15.5))
fill(T[5], [
    ["Kinh doanh", "Báo giá, đơn bán, chăm sóc khách hàng, theo dõi công nợ", "Kinh doanh", "Lê Phong Nhã (24521222@gm.uit.edu.vn)",
     "Sales Administrator; Accounting Administrator; Purchase, Inventory, Manufacturing: User"],
    ["Mua hàng", "RFQ, đơn mua, duyệt đơn mua vượt ngưỡng, quan hệ nhà cung cấp", "Mua hàng", "Châu Gia An (24520037@gm.uit.edu.vn)",
     "Purchase Administrator; Accounting: Invoicing"],
    ["Kho", "Nhận hàng, giao hàng, tồn kho, kiểm kê, quy tắc đặt hàng lại", "Kho", "Nguyễn Phước An (24520064@gm.uit.edu.vn)",
     "Inventory Administrator; Administrator các app còn lại"],
    ["Sản xuất", "BoM, lệnh sản xuất, work center, hao hụt, giá thành", "Sản xuất", "Nguyễn Vân Thụy Trang (24521818@gm.uit.edu.vn)",
     "Manufacturing Administrator; Administrator các app còn lại"],
    ["Kế toán", "Hóa đơn, thanh toán, bút toán, báo cáo tài chính", "Kế toán (phòng cần tạo thêm trên Odoo)",
     "Châu Gia An (Invoicing), Lê Phong Nhã (Accounting Administrator)", "Accounting: Invoicing và Administrator"],
])
write(P[37], "Bảng . Vai trò và phân quyền các bộ phận") if False else None

write(P[40],
      "Nhóm xác định bốn vấn đề, mỗi quy trình có ít nhất một vấn đề và một KPI đo bằng số. "
      "Giá trị \"Hiện tại\" là ước tính của nhóm cho case hư cấu, \"Mục tiêu\" là mức nhóm hướng tới sau khi dùng Odoo.")
fill(T[6], [
    ["P1", "P2P", "Thiếu nhân xanh và bao bì đột xuất vì không có điểm đặt hàng lại; đơn mua giá trị lớn chưa có bước duyệt",
     "Số lần thiếu NVL làm dừng sản xuất mỗi tháng", "3 lần", "0 lần"],
    ["P2", "O2C", "Giao hàng chậm, dễ sót hóa đơn, công nợ khách hàng theo dõi thủ công",
     "Tỷ lệ đơn giao đủ và đúng hạn", "80%", "95%"],
    ["P3", "Sản xuất", "Không biết giá thành thực tế của từng mẻ rang; hao hụt khi rang không được ghi nhận",
     "Sai lệch giá thành thực tế so với định mức", "Khoảng 15%", "Không quá 5%"],
    ["P4", "Sản xuất (chất lượng)", "Lô rang không đạt chuẩn chỉ bị phát hiện sau khi đã giao cho khách",
     "Tỷ lệ lô không đạt bị phát hiện sau khi giao", "6%", "1%"],
])
fill(T[7], [
    ["Sales", "Quản lý báo giá, đơn bán, bảng giá theo nhóm khách hàng, hóa đơn bán", "P2"],
    ["Purchase", "RFQ, đơn mua, duyệt đơn mua theo ngưỡng, đối chiếu 3 bên với Bill Control = Received quantities", "P1"],
    ["Inventory", "Tồn kho, vị trí kho, quy tắc đặt hàng lại, kiểm kê, route MTO", "P1, P2"],
    ["Manufacturing", "BoM nhiều cấp, work center, lệnh sản xuất, work order, hao hụt, giá thành", "P3, P4"],
    ["Accounting", "Hóa đơn, thanh toán, định giá tồn kho Perpetual (at invoicing), giá vốn hàng bán", "P2, P3"],
    ["Studio, Dashboards, Automation Rules", "Model đánh giá nhà cung cấp, mẫu in, dashboard KPI, tự động nhắc việc", "P1–P4"],
])

# ------------------------------------------------------------------ B2
delete(P[48])
fill(T[8], [
    ["Internal Reference", "Có", "Tiền tố theo nhóm + 4 chữ số, duy nhất toàn hệ thống", "NVL-0001, BTP-0001, TP-0001", "Kho"],
    ["Name", "Có", "Tiếng Việt có dấu, không trùng tên", "Nhân xanh Robusta S18", "Kho"],
    ["Product Type, Track Inventory", "Có", "Hàng hóa: Goods và bật Track Inventory; dịch vụ: Service", "Goods, TRUE", "Kho"],
    ["Product Category", "Có", "Chọn nhóm tự tạo, không dùng nhóm mặc định Goods", "Nhân xanh", "Kho"],
    ["Unit of Measure", "Có", "kg cho nhân xanh và bán thành phẩm; Units cho bao bì và thành phẩm", "kg", "Kho"],
    ["Cost", "Có (Goods)", "Số dương, đơn vị VND", "95000", "Mua hàng"],
    ["Sales Price", "Có (hàng bán)", "Lớn hơn 0, đơn vị VND", "95000", "Kinh doanh"],
    ["Routes", "Có", "NVL: Buy; bán thành phẩm và thành phẩm: Manufacture; thành phẩm làm theo đơn thêm MTO", "Buy", "Kho, Sản xuất"],
    ["Control Policy", "Có (hàng mua)", "On received quantities", "On received quantities", "Mua hàng"],
    ["Vendors (Vendor, Price, Unit, Lead Time)", "Có (hàng mua)", "Ít nhất một dòng; đơn vị mua có thể khác đơn vị tồn kho", "Vựa Pleiku, Bao 25 kg, 5 ngày", "Mua hàng"],
    ["Sales Taxes, Purchase Taxes", "Có", "Thuế GTGT theo hệ thống tài khoản Việt Nam (mặc định 10%)", "10%", "Kế toán"],
])
fill(T[9], [
    ["Name", "Có", "Tên đầy đủ của công ty, không trùng", "Công ty TNHH Bao Bì Á Châu", "Mua hàng, Kinh doanh"],
    ["Is a Company", "Có", "TRUE với nhà cung cấp và khách hàng doanh nghiệp", "TRUE", "Mua hàng, Kinh doanh"],
    ["Email", "Có", "Tên miền con của example.com (dữ liệu hư cấu)", "sales@baobiachau.example.com", "Mua hàng, Kinh doanh"],
    ["Phone, City", "Có", "Điện thoại, thành phố", "0274 000 0104, Bình Dương", "Mua hàng, Kinh doanh"],
    ["Tax ID", "Có", "Mã số thuế 10 chữ số, không trùng giữa các đối tác", "0312000014", "Kế toán"],
    ["Payment Terms", "Có", "Khách hàng: điều khoản bán (Customer Payment Terms); nhà cung cấp: điều khoản mua (Vendor Payment Terms)", "30 Days", "Kế toán"],
    ["Tags", "Không", "Nhãn phân loại từ danh sách đã tạo", "VIP, Quán cà phê", "Kinh doanh"],
])
fill(T[10], [
    ["Reference", "Có", "BOM-CF-<mã sản phẩm>, duy nhất", "BOM-CF-ROB-250", "Sản xuất"],
    ["Product, Quantity, Unit of Measure", "Có", "Sản phẩm có route Manufacture; số lượng thành phẩm cho mỗi mẻ", "Cà phê Robusta 250g, 40, Units", "Sản xuất"],
    ["BoM Type", "Có", "Manufacture this product", "Manufacture this product", "Sản xuất"],
    ["Components (Component, Quantity)", "Có", "Ít nhất một thành phần, số lượng lớn hơn 0; thành phẩm dùng bán thành phẩm làm thành phần", "BTP-0001, 10 kg", "Sản xuất"],
    ["Operations (Operation, Work Center, Duration)", "Có (BoM có công đoạn)", "Công đoạn gắn work center đã tạo, thời lượng tính bằng phút", "Đóng gói, Khu đóng gói, 20", "Sản xuất"],
    ["External ID", "Có", "bom_<chữ thường, gạch dưới>", "bom_cf_rob_250", "Sản xuất"],
])
fill(T[11], [
    ["Sản phẩm (Internal Reference)", "Tiền tố theo nhóm: NVL- (nguyên vật liệu), QT- (quà tặng), BTP- (bán thành phẩm), TP- (thành phẩm), DV- (dịch vụ) + 4 chữ số",
     "NVL-0001, TP-0001", "Nhìn mã biết nhóm hàng, dễ lọc và kiểm soát trùng"],
    ["External ID sản phẩm", "Chữ thường của Internal Reference, thay dấu gạch ngang bằng gạch dưới", "nvl_0001", "Import lại để cập nhật mà không sinh bản ghi trùng"],
    ["External ID đối tác", "ncc_<tên không dấu> cho nhà cung cấp, kh_<tên không dấu> cho khách hàng", "ncc_vuapleiku, kh_hemxua", "Phân biệt vai trò đối tác ngay từ mã"],
    ["Đơn vị tính", "Viết thống nhất: kg, Units; đơn vị mua tạo riêng, tên theo dạng Bao <số> kg", "Bao 25 kg", "Tránh nhiều cách viết cùng một đơn vị"],
    ["External ID BoM và nhóm sản phẩm", "bom_<mã>, cat_<tên không dấu>", "bom_cf_rob_250, cat_nhan_xanh", "Thống nhất quy tắc cho mọi đối tượng nhập bằng import"],
])
write(P[59],
      "Phần dữ liệu \"hệ thống cũ\" (file Excel có lỗi cố ý) và file NhomXX_Import_DuLieuChu.xlsx do nhóm soạn riêng; "
      "các số bản ghi ở bảng lỗi dưới đây cần điền theo file đó.")
fill(T[12], [
    ["1", "Đối tác trùng tên hoặc trùng mã số thuế", "[điền]", "Giữ một bản ghi, gộp thông tin; kiểm tra bằng Tax ID trước khi import"],
    ["2", "Thiếu mã số thuế của đối tác công ty", "[điền]", "Bổ sung từ hồ sơ; khách lẻ dùng mã số thuế giả lập"],
    ["3", "Sai đơn vị tính (kg, Kg, kilogram)", "[điền]", "Chuẩn hóa về kg và Units"],
    ["4", "Mã hàng không theo quy tắc tiền tố", "[điền]", "Cấp lại mã theo nhóm NVL-/BTP-/TP-"],
])
fill(T[13], [
    ["1", "Nhóm sản phẩm", "01_product_categories", "Sản phẩm tham chiếu nhóm nên phải có nhóm trước", "8", "8 (không tính 3 nhóm mặc định)"],
    ["2", "Đối tác", "04_vendors, 07_customers", "Dòng nhà cung cấp tham chiếu nhà cung cấp nên phải có đối tác trước", "16", "16"],
    ["3", "Sản phẩm", "05_products", "BoM và tồn kho tham chiếu sản phẩm", "28", "28"],
    ["4", "Dòng nhà cung cấp", "05_products (cột Vendors)", "Nhập cùng sản phẩm vì thuộc về sản phẩm", "11", "11"],
    ["5", "BoM", "08_bom", "Cần sản phẩm (thành phần và thành phẩm) và work center", "14", "14 (50 dòng thành phần, 34 công đoạn)"],
    ["6", "Tồn đầu kỳ", "10_opening_stock", "Cần sản phẩm và vị trí kho; áp dụng trước đơn mua và đơn bán đầu tiên", "20 dòng", "20 dòng"],
])
delete(P[69])
fill(T[14], [
    ["Yêu cầu tạo mới", "Bộ phận có nhu cầu (Mua hàng, Kinh doanh, Sản xuất) gửi yêu cầu kèm thông tin theo từ điển dữ liệu", "User thường của app liên quan"],
    ["Tạo", "Kho tạo mã hàng; Mua hàng tạo nhà cung cấp; Kinh doanh tạo khách hàng", "Inventory Administrator; Purchase Administrator; Sales Administrator"],
    ["Duyệt", "Nhóm trưởng kiểm tra mã, đơn vị tính, mã số thuế và trùng lặp trước khi dùng cho đơn hàng", "Administrator của app tương ứng"],
])

# ------------------------------------------------------------------ B3 – P2P
write(P[74],
      "Quy trình đi từ nhu cầu mua (tồn kho dưới mức tối thiểu hoặc lệnh sản xuất thiếu nguyên liệu) đến yêu cầu báo giá, "
      "xác nhận và duyệt đơn mua, nhận hàng, hóa đơn nhà cung cấp và thanh toán.",
      "Đơn mua vượt ngưỡng phải được Purchase Administrator duyệt (Purchase › Configuration › Settings, bật Purchase Order Approval). "
      "Ngưỡng chính thức: [điền ngưỡng đã cấu hình, ví dụ 20.000.000 VND].",
      "Đối chiếu 3 bên: Bill Control đặt là Received quantities, nên hóa đơn nhà cung cấp tạo từ đơn mua chỉ lập theo số lượng đã nhận trên phiếu nhập. "
      "Hàng chưa nhận thì chưa có dòng hóa đơn tương ứng, kế toán không thể thanh toán cho phần hàng chưa giao. Ba chứng từ phải khớp nhau: đơn mua (đặt), phiếu nhập (nhận), hóa đơn nhà cung cấp (thanh toán).")
delete(P[76])
write(P[83], "Nhánh 1 của gateway \"Đơn vượt ngưỡng duyệt?\": đơn nhỏ không cần duyệt. Nhánh 2: đơn vượt ngưỡng do Purchase Administrator duyệt. "
             "Gateway \"Nhận đủ hàng?\" chạy cả nhánh nhận đủ và nhánh nhận thiếu có backorder.")
p2p = [
    ("P01", "Xác định nhu cầu mua", "Kho", "Cảnh báo tồn kho dưới Min hoặc lệnh sản xuất thiếu NVL", "Nhu cầu mua", "Inventory › Replenishment"),
    ("P02", "Lập yêu cầu báo giá", "Mua hàng", "Nhu cầu mua, danh sách nhà cung cấp", "RFQ (đơn mua nháp)", "Purchase › Orders › RFQ"),
    ("P03", "Xác nhận đơn mua", "Mua hàng", "RFQ đã có giá", "Đơn mua (Confirm Order)", "Purchase › Orders"),
    ("P04", "Duyệt đơn mua", "Quản lý mua hàng", "Đơn mua ở trạng thái To Approve", "Đơn mua đã duyệt (Approve Order)", "Purchase › Orders"),
    ("P05", "Nhận hàng vào kho", "Kho", "Đơn mua đã xác nhận, hàng của nhà cung cấp", "Phiếu nhập (Receipt) hoàn tất", "Inventory › Receipts"),
    ("P06", "Tạo backorder, nhận phần còn lại", "Kho", "Phiếu nhập nhận thiếu", "Phiếu backorder hoàn tất", "Inventory › Receipts"),
    ("P07", "Đối chiếu 3 bên và lập hóa đơn NCC", "Kế toán", "Đơn mua, phiếu nhập, hóa đơn của nhà cung cấp", "Hóa đơn nhà cung cấp đã xác nhận", "Purchase › Create Bill; Accounting › Vendor Bills"),
    ("P08", "Thanh toán nhà cung cấp", "Kế toán", "Hóa đơn đã xác nhận", "Thanh toán (Register Payment)", "Accounting › Payments"),
    ("P09", "Lập báo giá", "Nhà cung cấp", "Yêu cầu báo giá", "Báo giá gửi 90S", "Bên ngoài hệ thống"),
    ("P10", "Giao hàng theo đơn mua", "Nhà cung cấp", "Đơn mua", "Hàng giao đến kho 90S", "Bên ngoài hệ thống"),
    ("P11", "Ghi nhận thanh toán", "Nhà cung cấp", "Tiền thanh toán", "Xác nhận đã nhận tiền", "Bên ngoài hệ thống"),
]
fill(T[15], [list(r) for r in p2p])
clone_pairs(P[84], P[85], P[87], [(c, n) for c, n, *_ in p2p[2:]])
replace_in(P[85], "[tên task]", "Xác định nhu cầu mua")
replace_in(P[87], "[tên task]", "Lập yêu cầu báo giá")
fill(T[16], [[None, TODO, "P01"], [None, TODO, "P03 (không qua duyệt)"], [None, TODO, "P03, P04 (vượt ngưỡng)"],
             [None, TODO, "P05, P06"], [None, TODO, "P07"], [None, TODO, "P08"]])

# ------------------------------------------------------------------ B4 – O2C
write(P[93],
      "Quy trình đi từ yêu cầu của khách đến báo giá, xác nhận đơn, kiểm tra khả năng đáp ứng (giao từ kho hoặc sản xuất theo đơn MTO), "
      "giao hàng, hóa đơn và thu tiền, kèm nhánh khách trả hàng và giảm trừ công nợ bằng credit note.",
      "Sản phẩm tồn kho dùng Invoicing Policy là Delivered quantities, nên hóa đơn chỉ lập theo số lượng đã giao.")
delete(P[95])
write(P[102], "Nhánh 1 của gateway \"Đủ tồn kho?\": giao từ kho. Nhánh 2: thiếu hàng, sản xuất theo đơn (sản phẩm Cà phê Robusta Honey 250g có route MTO + Manufacture). "
              "Gateway \"Khách trả hàng?\" chạy cả hai nhánh.")
o2c = [
    ("O01", "Tiếp nhận yêu cầu khách", "Kinh doanh", "Yêu cầu đặt hàng của khách", "Thông tin đơn hàng", "Sales"),
    ("O02", "Lập và gửi báo giá", "Kinh doanh", "Thông tin đơn hàng, bảng giá", "Báo giá (Send by Email)", "Sales › Quotations"),
    ("O03", "Xác nhận đơn bán", "Kinh doanh", "Báo giá khách chấp nhận", "Đơn bán (Confirm)", "Sales › Orders"),
    ("O04", "Sản xuất theo đơn (MTO)", "Sản xuất", "Đơn bán thiếu hàng", "Lệnh sản xuất tự tạo, Source là đơn bán", "Manufacturing"),
    ("O05", "Giao hàng và xác nhận phiếu giao", "Kho", "Đơn bán, tồn kho", "Phiếu giao (Delivery) hoàn tất", "Inventory › Deliveries"),
    ("O06", "Lập và xác nhận hóa đơn", "Kế toán", "Đơn bán đã giao", "Hóa đơn khách hàng đã xác nhận", "Sales › Create Invoice; Accounting › Invoices"),
    ("O07", "Ghi nhận thu tiền", "Kế toán", "Hóa đơn, tiền khách trả", "Thanh toán (Register Payment)", "Accounting › Payments"),
    ("O08", "Nhận hàng trả về kho", "Kho", "Phiếu giao, hàng khách trả", "Phiếu trả hàng (Return) hoàn tất", "Inventory › Returns"),
    ("O09", "Lập credit note", "Kế toán", "Hóa đơn gốc, phiếu trả hàng", "Credit note đã xác nhận", "Accounting › Credit Notes"),
    ("O10", "Gửi yêu cầu đặt hàng", "Khách hàng", "Nhu cầu mua cà phê", "Yêu cầu đặt hàng", "Bên ngoài hệ thống"),
    ("O11", "Xem xét báo giá", "Khách hàng", "Báo giá", "Chấp nhận hoặc từ chối", "Bên ngoài hệ thống"),
    ("O12", "Nhận hàng và thanh toán", "Khách hàng", "Hàng giao, hóa đơn", "Tiền thanh toán", "Bên ngoài hệ thống"),
    ("O13", "Trả hàng lỗi", "Khách hàng", "Hàng bị lỗi", "Hàng trả về", "Bên ngoài hệ thống"),
]
fill(T[17], [list(r) for r in o2c])
clone_pairs(P[103], P[104], P[106], [(c, n) for c, n, *_ in o2c[2:9]])
replace_in(P[104], "[tên task]", "Tiếp nhận yêu cầu khách")
replace_in(P[106], "[tên task]", "Lập và gửi báo giá")
fill(T[18], [[None, TODO, "O03, O05 (giao từ kho)"], [None, TODO, "O03, O04 (MTO)"], [None, TODO, "O05"],
             [None, TODO, "O06"], [None, TODO, "O07"], [None, TODO, "O08"], [None, TODO, "O09"]])

# ------------------------------------------------------------------ B5 – sản xuất
write(P[112],
      "Quy trình đi từ nhu cầu sản xuất (đơn bán MTO, reordering rule hoặc kế hoạch) đến kiểm tra BoM và nguyên vật liệu, lệnh sản xuất, "
      "cấp phát nguyên liệu, thực hiện các work order, ghi nhận hao hụt, nhập kho thành phẩm và tính giá thành.",
      "Dữ liệu thực tế của case: BoM nhiều cấp. Nhân xanh Robusta (12 kg) rang thành 10 kg bán thành phẩm BTP-0001; BTP-0001 cùng bao bì và tem nhãn "
      "đóng gói thành 40 túi Cà phê Robusta 250g (BOM-CF-ROB-250). Công đoạn: Rang (Máy rang cà phê), Đóng gói (Khu đóng gói), Kiểm tra chất lượng (Bàn QC).")
delete(P[114])
write(P[121], "Nhánh 1 của gateway \"Đủ nguyên vật liệu?\": sản xuất ngay. Nhánh 2: thiếu NVL, tạo nhu cầu mua và sang quy trình P2P (B3). "
              "Gateway \"Thành phẩm đạt?\" chạy cả nhánh đạt và nhánh không đạt (scrap).")
mrp = [
    ("M01", "Xác định nhu cầu sản xuất", "Kế hoạch sản xuất", "Đơn bán MTO, reordering rule hoặc kế hoạch", "Nhu cầu sản xuất", "Manufacturing"),
    ("M02", "Kiểm tra BoM và nguyên vật liệu", "Kế hoạch sản xuất", "BoM, tồn kho NVL", "Kết quả kiểm tra", "Manufacturing › Bills of Materials; Inventory"),
    ("M03", "Tạo nhu cầu mua NVL (sang P2P)", "Kho", "Danh sách NVL thiếu", "RFQ hoặc đơn mua bổ sung", "Purchase"),
    ("M04", "Xác nhận lệnh sản xuất", "Kế hoạch sản xuất", "BoM, số lượng cần sản xuất", "Lệnh sản xuất (Confirm)", "Manufacturing › Orders"),
    ("M05", "Cấp phát nguyên vật liệu", "Kho", "Lệnh sản xuất đã xác nhận", "NVL được giữ chỗ (Check availability)", "Manufacturing › Orders"),
    ("M06", "Thực hiện công đoạn (work order)", "Xưởng sản xuất", "Lệnh sản xuất, work center", "Work order Start → Done", "Manufacturing › Work Orders"),
    ("M07", "Ghi nhận hao hụt (Scrap)", "Xưởng sản xuất", "NVL hoặc bán thành phẩm hỏng", "Phiếu Scrap gắn với lệnh sản xuất", "Manufacturing › Scrap"),
    ("M08", "Kiểm tra chất lượng thành phẩm", "Kiểm soát chất lượng", "Thành phẩm sau đóng gói", "Kết quả đạt hoặc không đạt", "Manufacturing (Quality)"),
    ("M09", "Nhập kho thành phẩm", "Kho", "Thành phẩm đạt", "Tồn kho thành phẩm tăng (Produce All)", "Manufacturing › Orders; Inventory"),
    ("M10", "Tính giá thành (MO Overview)", "Kế hoạch sản xuất", "Chi phí NVL và công đoạn", "Giá thành lệnh sản xuất", "Manufacturing › MO Overview"),
]
fill(T[19], [list(r) for r in mrp])
clone_pairs(P[122], P[123], P[125], [(c, n) for c, n, *_ in mrp[2:]])
replace_in(P[123], "[tên task]", "Xác định nhu cầu sản xuất")
replace_in(P[125], "[tên task]", "Kiểm tra BoM và nguyên vật liệu")
fill(T[20], [[None, "BOM-BTP-ROB, BOM-CF-ROB-250 (đã có trên database)", "M02"], [None, TODO, "M04–M09 (nhánh đạt)"],
             [None, TODO, "M04–M09 (nhánh không đạt, có scrap)"], [None, TODO, "M06"], [None, TODO, "M07"], [None, TODO, "M03"]])
write(P[130],
      "Giá thành lệnh sản xuất gồm chi phí nguyên vật liệu (số lượng × giá vốn) và chi phí công đoạn (thời gian × chi phí giờ của work center). "
      "Ví dụ tính tay theo định mức: 12 kg nhân xanh Robusta × 95.000 = 1.140.000 VND; công đoạn Rang 30 phút × 120.000 VND/giờ = 60.000 VND; "
      "BTP-0001 (10 kg) = 1.200.000 VND, tức 120.000 VND/kg. Đóng gói 40 túi Robusta 250g: 10 kg BTP = 1.200.000; 40 túi × 2.500 = 100.000; "
      "40 tem × 500 = 20.000; Đóng gói 20 phút × 60.000/giờ = 20.000; QC 10 phút × 50.000/giờ ≈ 8.333; tổng ≈ 1.348.333 VND, "
      "khoảng 33.708 VND/túi. Số liệu thực tế lấy từ MO Overview của lệnh sản xuất đã hoàn tất.")

# ------------------------------------------------------------------ B6
write(P[135],
      "Chuỗi chứng từ liên thông: đơn bán MTO → lệnh sản xuất → (nếu thiếu NVL) đơn mua → nhận hàng → hóa đơn NCC → thanh toán → "
      "sản xuất xong → giao hàng → hóa đơn bán → thu tiền. Số chứng từ: " + TODO)
write(P[141],
      "Định giá tồn kho là Perpetual (at invoicing): nhận hàng và giao hàng chưa ghi bút toán giá trị tồn; giá trị tồn kho cập nhật khi hóa đơn nhà cung cấp "
      "và hóa đơn bán được xác nhận, giá vốn hàng bán ghi khi xác nhận hóa đơn bán. Cột tài khoản dưới đây là dự kiến theo hệ thống tài khoản Việt Nam, "
      "cần đối chiếu và điền theo bút toán thực trên database.")
fill(T[21], [
    ["Nhận hàng", "Phiếu nhập", "Không có", "Không có", "Không có", "Không có", "Perpetual (at invoicing): chưa ghi giá trị tồn khi nhận hàng"],
    ["Hóa đơn NCC", TODO, TODO, "Dự kiến: 152 (NVL), 1331 (VAT đầu vào)", "Dự kiến: 331 (Phải trả người bán)", TODO, "Ghi nhận tồn kho NVL và công nợ nhà cung cấp"],
    ["Thanh toán NCC", TODO, TODO, "Dự kiến: 331", "Dự kiến: 112 hoặc 111", TODO, "Giảm công nợ, giảm tiền"],
    ["Xuất NVL sản xuất", "Lệnh sản xuất", TODO, TODO, TODO, TODO, "Kiểm tra thực tế trên database có bút toán hay không"],
    ["Nhập kho thành phẩm", "Lệnh sản xuất", TODO, TODO, TODO, TODO, "Kiểm tra thực tế trên database có bút toán hay không"],
    ["Giao hàng", "Phiếu giao", "Không có", "Không có", "Không có", "Không có", "Chưa ghi giá vốn khi giao hàng"],
    ["Hóa đơn bán", TODO, TODO, "Dự kiến: 632 (giá vốn), 131 (phải thu)", "Dự kiến: 155 (thành phẩm), 511 (doanh thu), 3331 (VAT phải nộp)", TODO, "Ghi doanh thu, công nợ khách và giá vốn hàng bán"],
    ["Thu tiền", TODO, TODO, "Dự kiến: 112 hoặc 111", "Dự kiến: 131", TODO, "Giảm công nợ khách hàng"],
])
fill(T[22], [
    [None, TODO, "MO Overview của lệnh sản xuất"],
    [None, TODO, "Bút toán giá vốn của hóa đơn bán"],
    [None, TODO, "Hóa đơn bán"],
    [None, "= Doanh thu − Giá vốn hàng bán", "Tính từ hai dòng trên"],
])

# ------------------------------------------------------------------ B7 – báo cáo
write(P[148],
      "Tám báo cáo Favorite dùng chung (Shared) ở A7, phủ 5 app Purchase, Sales, Inventory, Manufacturing, Accounting. "
      "Mỗi báo cáo có loại biểu đồ, lý do chọn và nhận định kèm hành động đề xuất sau khi có dữ liệu.")
reports = [
    ("Mua hàng theo nhà cung cấp", "Cột ngang (Purchase › Reporting, nhóm theo Vendor)", "so sánh giá trị mua giữa các nhà cung cấp"),
    ("Chi phí mua theo nhóm sản phẩm và tháng", "Pivot (nhóm sản phẩm × tháng)", "cần bảng chéo hai chiều"),
    ("Doanh số theo tháng", "Đường (Sales › Reporting)", "thể hiện xu hướng theo thời gian"),
    ("Doanh số theo khách hàng", "Cột hoặc tròn (không quá 6 phần)", "so sánh đóng góp của khách hàng"),
    ("Tồn kho theo nhóm sản phẩm", "Cột (Inventory › Reporting › Stock)", "so sánh giá trị tồn giữa các nhóm"),
    ("Nhập xuất kho theo tháng", "Đường (Moves Analysis)", "theo dõi biến động theo thời gian"),
    ("Sản lượng sản xuất theo sản phẩm", "Cột (Manufacturing › Reporting)", "so sánh sản lượng giữa các sản phẩm"),
    ("Hóa đơn theo trạng thái và tháng", "Pivot (Accounting › Reporting)", "bảng chéo trạng thái thanh toán × tháng"),
]
idx_head = [149, 155, 161, 167, 173, 179, 185, 191]
for h, (name, kind, why) in zip(idx_head, reports):
    replace_in(P[h], "[tên Favorite]", name)
    replace_in(P[h + 2], "[tên Favorite]", name)
    set_text(P[h + 3], f"Loại biểu đồ và lý do: {kind}; {why}.")
    set_text(P[h + 4], "Nhận định: [điền 2–3 câu từ số liệu thực]")
    set_text(P[h + 5], "Hành động đề xuất: [điền 1 hành động]")

# ------------------------------------------------------------------ B8 – API
write(P[199],
      "Để tìm model và field, nhóm bật Developer mode, xem Settings › Technical › Models và Fields; mở trang tài liệu /doc của database để xem model, "
      "method và tham số; đối chiếu với tài liệu External API chính thức của Odoo. Model chính dùng trong đồ án: purchase.order, sale.order, "
      "mrp.production, stock.quant, product.template, res.partner.")
fill(T[23], [
    ["Tạo API key", "Avatar › Preferences › Account Security › New API Key; đặt tên, chọn phạm vi RPC, chọn thời hạn; key chỉ hiện một lần nên lưu ngay vào biến môi trường"],
    ["Thời hạn key", "Chọn khi tạo (1 ngày, 1 tuần, 1 tháng…); hết hạn thì key tự vô hiệu, cần tạo key mới"],
    ["Quyền của key", "Bằng đúng quyền của user tạo ra key; user chỉ có quyền User thì không tạo được bản ghi cần Administrator"],
    [None, None],
    [None, None],
])
delete(P[204])
fill(T[24], [
    ["1", "Châu Gia An", None, None, TODO],
    ["2", "Lê Phong Nhã", None, None, TODO],
    ["3", "Nguyễn Vân Thụy Trang", None, None, TODO],
    ["4", "Nguyễn Phước An", None, None, TODO],
    ["5", "Lê Phong Nhã", "Gọi sai tên field hoặc sai API key", None, TODO],
])
delete(P[210])
write(P[210] if False else P[209], "Lỗi và giải thích") if False else None
err_anchor = P[209]
e1 = insert_after(err_anchor,
                  "Ví dụ 1 – sai tên field: gọi product.supplierinfo/search_read với field product_uom_id. Odoo trả HTTP 500 với thông báo "
                  "\"Invalid field 'product_uom_id' on 'product.supplierinfo'\". Nguyên nhân: ở Odoo 20 field đơn vị trên dòng nhà cung cấp tên là uom_id. "
                  "Cách sửa: tra tên field đúng bằng fields_get hoặc Settings › Technical › Fields.")
e2 = insert_after(e1,
                  "Ví dụ 2 – thiếu hoặc sai API key: gọi mà không có header Authorization trả HTTP 401 với thông báo "
                  "\"User not authenticated, use an API Key with a Bearer Authorization header\". Cách sửa: gửi header Authorization: bearer <API key> "
                  "và đúng database.")

# ------------------------------------------------------------------ B9
write(P[213],
      "Luồng: lệnh sản xuất chuyển sang Done → rule Send Webhook Notification gửi name, product_id, product_qty, user_id sang n8n → "
      "workflow n8n gồm ba node: Webhook (POST) → Telegram (Send Message vào nhóm) → HTTP Request gọi JSON-2 "
      "mrp.production/message_post để ghi log note \"Đã gửi thông báo Telegram: …\" lên chính lệnh sản xuất. Bot token và API key lưu trong Credentials của n8n. "
      "Pain point giải quyết: P3, bộ phận kinh doanh và kho biết ngay hàng đã sản xuất xong.")
delete(P[223])
write(P[222] if False else P[223], "") if False else None
fill(T[25], [["name, product_id, product_qty (stock.quant)", "Cột Sản phẩm, Vị trí, Số lượng trên Google Sheets", "n8n đọc tồn kho mỗi ngày bằng stock.quant/search_read"],
             ["location_id", "Cột Vị trí", "Chỉ lấy vị trí nội bộ"],
             ["quantity", "Cột Tồn kho", "Bộ phận mua hàng xem để quyết định đặt hàng"]])
fill(T[26], [["name, partner_id, amount_total, date_planned (purchase.order)", "Nội dung email gửi nhà cung cấp", "Gửi khi đơn mua được duyệt"],
             ["partner_id.email", "Địa chỉ nhận", "Email hư cấu *.example.com nên chỉ kiểm thử"],
             ["order_line", "Bảng sản phẩm trong email", "Sản phẩm, số lượng, đơn vị"]])
replace_in(P[222], "[tên hệ thống]", "Google Sheets (đọc tồn kho hàng ngày cho bộ phận mua hàng)")
replace_in(P[228], "[tên hệ thống]", "Email nhà cung cấp khi đơn mua được duyệt")
fill(T[27], [
    ["1", None, None, "P3 (báo hoàn thành, kinh doanh và kho biết ngay)"],
    ["2", "n8n, Google Sheets", "n8n đọc stock.quant qua JSON-2 mỗi ngày, ghi vào Google Sheets", "P1 (theo dõi tồn kho để đặt hàng kịp)"],
    ["3", "n8n, Gmail hoặc SMTP", "Rule webhook khi đơn mua ở trạng thái Purchase Order gọi n8n gửi email", "P1 (nhà cung cấp biết đơn đã duyệt)"],
])

# ------------------------------------------------------------------ B10
write(P[238],
      "Odoo chuẩn chưa có chức năng đánh giá nhà cung cấp sau mỗi lần giao hàng. Pain point P1 (thiếu NVL đột xuất) một phần do nhà cung cấp giao trễ hoặc sai chất lượng "
      "nhưng không có dữ liệu để chọn nhà cung cấp tốt hơn.")
fill(T[28], [
    ["Nhà cung cấp", "Many2one → Contact (res.partner)", "Nhà cung cấp được đánh giá"],
    ["Đơn mua", "Many2one → Purchase Order", "Đơn mua liên quan"],
    ["Ngày đánh giá", "Date", "Ngày nhận hàng"],
    ["Điểm đúng hạn", "Integer (1–5)", "So ngày nhận thực tế với ngày dự kiến"],
    ["Điểm chất lượng", "Integer (1–5)", "Do Kho nhập sau khi kiểm tra hàng"],
])
fill(T[29], [
    [None, "Script ngoài gọi JSON-2 (mã nguồn ở Phụ lục A): " + TODO],
    ["Trigger", "Chạy hằng ngày (hoặc sau khi phiếu nhập hoàn tất)"],
    ["Điều kiện", "Phiếu nhập từ đơn mua ở trạng thái Done, chưa có bản đánh giá"],
    ["Hành động", "Tính điểm đúng hạn từ stock.picking (date_done so với scheduled_date) và tạo bản ghi trong model Studio"],
])
delete(P[245])

# ------------------------------------------------------------------ B11
fill(T[30], [
    ["Giá trị mua theo nhà cung cấp", "P2P", "Tổng amount_total đơn mua đã xác nhận, nhóm theo nhà cung cấp", "P1: số lần thiếu NVL"],
    ["Tỷ lệ giao hàng đúng hạn", "O2C", "Số phiếu giao Done có date_done ≤ scheduled_date / tổng phiếu giao Done", "P2: tỷ lệ đơn giao đủ và đúng hạn"],
    ["Sản lượng theo work center", "Sản xuất", "Tổng số lượng lệnh sản xuất Done, nhóm theo work center", "P3: sai lệch giá thành"],
    ["Giá trị tồn kho", "Kho và sản xuất", "Tổng giá trị tồn kho theo nhóm sản phẩm", "P1: thiếu NVL"],
])
write(P[259],
      "Dashboard dành cho trưởng phòng và nhân viên các bộ phận. Mở app Dashboards, chọn dashboard của 90S Coffee. Dùng bộ lọc thời gian ở đầu trang để chọn tháng hoặc quý. "
      "Bốn thẻ hiển thị: giá trị mua theo nhà cung cấp, tỷ lệ giao hàng đúng hạn, sản lượng theo work center và giá trị tồn kho. "
      "Bấm vào một cột hoặc thẻ để xem danh sách chứng từ phía sau con số. Khi số liệu bất thường, báo cho trưởng phòng liên quan.")
set_text(P[251], "[Chèn hình: bản in thử PDF của mẫu in tạo bằng Studio (ví dụ Phiếu đề nghị mua hàng, có logo, bảng dữ liệu, dòng tổng)]")

# ------------------------------------------------------------------ B12
fill(T[31], [
    ["Đơn mua chờ duyệt - báo quản lý mua hàng", "Purchase Order", "State is set to: To Approve", "Giá trị vượt ngưỡng duyệt",
     "Create Activity; Add Followers", "P1"],
    ["Nhắc đơn mua trễ nhận hàng", "Purchase Order", "Based on date field: Expected Arrival (sau 1 ngày)", "Đơn đã xác nhận, chưa nhận đủ",
     "Create Activity", "P1"],
    ["Nhắc hóa đơn nhà cung cấp đến hạn", "Journal Entry", "Based on date field: Due Date", "Hóa đơn nhà cung cấp, chưa thanh toán",
     "Create Activity; Send Message", "P1"],
    ["Đơn bán giá trị lớn - báo kinh doanh và kho", "Sales Order", "State is set to: Sales Order", "Giá trị đơn từ 50.000.000 VND",
     "Add Followers; Send Message", "P2"],
    ["Phiếu giao trễ hạn - tăng ưu tiên", "Transfer", "After last update", "Phiếu giao chưa hoàn tất, quá hạn",
     "Update Record; Create Activity", "P2"],
    ["Lệnh sản xuất hoàn tất - báo kinh doanh", "Manufacturing Order", "State is set to: Done", "Mọi lệnh sản xuất",
     "Send Message; Update Record", "P3"],
])
delete(P[265])
cases = []
for name in ["Đơn mua chờ duyệt", "Đơn mua trễ nhận hàng", "Hóa đơn NCC đến hạn", "Đơn bán giá trị lớn", "Phiếu giao trễ hạn", "Lệnh sản xuất hoàn tất"]:
    cases.append([name, "Thỏa điều kiện", TODO, "Rule chạy", TODO])
    cases.append([name, "Không thỏa điều kiện", TODO, "Rule không chạy", TODO])
fill(T[32], cases)

# ------------------------------------------------------------------ B13
write(P[272],
      "Pain point P4: lô rang không đạt chuẩn chỉ bị phát hiện sau khi giao cho khách. Đề xuất: bật app Quality, tạo điểm kiểm tra khi nhận nhân xanh "
      "(độ ẩm, tạp chất) và sau công đoạn rang trong BoM (màu rang, mùi). Lô không đạt bị chặn ở bước kiểm tra, không đến được kho thành phẩm. "
      "Khác B9–B12: các phần đó tự động hóa thông báo, nhắc việc và báo cáo, còn đề xuất này kiểm soát chất lượng tại nguồn.")
fill(T[33], [
    ["Tỷ lệ lô không đạt bị phát hiện sau khi giao", "6%", "1%", "Giả định: kiểm tra tại nguồn bắt được phần lớn lô lỗi"],
    ["Số khiếu nại chất lượng mỗi tháng", "5", "1", "Giả định theo số liệu hư cấu của case"],
])

# ------------------------------------------------------------------ phụ lục
write(P[281], "Mã nguồn script JSON-2 của B10 và các thành phần liên quan B9: " + TODO + " Không ghi API key, bot token hay mật khẩu.")
delete(P[283])

OUT.parent.mkdir(parents=True, exist_ok=True)
d.save(str(OUT))
print("saved", OUT.name)
