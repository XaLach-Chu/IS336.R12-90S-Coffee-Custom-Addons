#!/usr/bin/env python3
"""Điền báo cáo đồ án Nhóm 01 từ mẫu Tài liệu hướng dẫn/Mau_Bao_Cao_Do_An_ERP.docx.

Chạy:  C:\\Users\\XaLach\\AppData\\Local\\Programs\\Python\\Python311\\python.exe deliverables/tools/build_report.py
Kết quả: deliverables/Nhom01_Report.docx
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
TEMPLATE = ROOT / "Tài liệu hướng dẫn" / "Mau_Bao_Cao_Do_An_ERP.docx"
OUT = ROOT / "deliverables" / "Nhom01_Report.docx"
ORG_PNG = ROOT / "deliverables" / "tools" / "org_chart.png"
BPMN_DIR = ROOT / "deliverables" / "bpmn"
B10_SCRIPT = ROOT / "api_scripts" / "b10_vendor_rating.py"

TODO = "[bổ sung ảnh/số liệu sau khi chạy thêm]"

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
    full = p.text
    if old in full:
        set_text(p, full.replace(old, new))
        return True
    return False


def embed_img(p, img_path: Path, width_cm=15.8):
    set_text(p, "")
    to_normal(p)
    p.add_run().add_picture(str(img_path), width=Cm(width_cm))


def fill(tbl, rows):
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

    def box(cx, y, w, h, title, lines, fill_c):
        g.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + h], radius=14, fill=fill_c, outline="black", width=3)
        g.text((cx - g.textlength(title, font=fb) / 2, y + 12), title, font=fb, fill="black")
        for i, ln in enumerate(lines):
            g.text((cx - g.textlength(ln, font=fs) / 2, y + 52 + i * 28), ln, font=fs, fill="black")

    box(W / 2, 20, 560, 120, "Ban điều hành 90S Coffee", ["Nhóm trưởng: Lê Phong Nhã", "Chuyên môn: Quản trị ERP, QA"], "#fff3cd")
    deps = [
        ("Kinh doanh", ["Lê Phong Nhã", "Sales Administrator"]),
        ("Mua hàng", ["Châu Gia An", "Purchase Administrator"]),
        ("Kho", ["Nguyễn Phước An", "Inventory Administrator"]),
        ("Sản xuất", ["Nguyễn Vân Thụy Trang", "Manufacturing Admin"]),
        ("Kế toán", ["Hóa đơn, thanh toán", "Accounting (Admin/Invoicing)"]),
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
members = [
    ("24521222", "Lê Phong Nhã", "Nhóm trưởng"),
    ("24520037", "Châu Gia An", "Thành viên"),
    ("24520064", "Nguyễn Phước An", "Thành viên"),
    ("24521818", "Nguyễn Vân Thụy Trang", "Thành viên"),
]
fill(T[0], [[str(i), m, n, r] for i, (m, n, r) in enumerate(members, 1)])
T[1].rows[1].cells[1].text = "https://edu-uit-erp-90s-coffee.odoo.com"
T[1].rows[2].cells[1].text = "[Điền link video YouTube Unlisted hoặc Google Drive sau khi quay B14]"

# ------------------------------------------------------------------ tóm tắt & xóa trang hướng dẫn
delete(P[11])
fill(T[2], [
    ["B1–B2", "Mô tả case 90S Coffee (rang xay cà phê); thiết kế từ điển dữ liệu và quy tắc mã hóa NVL-/BTP-/TP-; "
              "đã làm sạch và import 28 sản phẩm, 16 đối tác, 14 BoM, 20 dòng tồn đầu kỳ có External ID."],
    ["B3–B6", "Vẽ 3 quy trình BPMN đơn sắc chuẩn Camunda Modeler đồng bộ với Odoo (P2P, O2C, Sản xuất); "
              "vận hành thực tế P00001–P00003, S00002–S00003, WH/MO/00001–00004, chuỗi MTO liên thông và đối chiếu bút toán Perpetual (at invoicing)."],
    ["B7–B9", "Tạo 8 báo cáo Favorite Shared phủ 5 app (A7), bộ request Postman JSON-2 API (B8), "
              "webhook hoàn tất sản xuất sang n8n/Telegram (A9e/B9) và 2 tích hợp Google Sheets, Email NCC."],
    ["B10–B13", "Tạo model Studio x_anh_gia_nha_cung_cap kèm script JSON-2 (B10), mẫu in Phiếu đề nghị mua hàng 90S và Dashboard 90S Coffee - Điều hành ERP (B11), "
                "6 Automation Rules có domain (B12) và đề xuất Quality Control Points QCP00001–QCP00002 (B13)."],
])
fill(T[3], [
    ["24521222", "Lê Phong Nhã", "O2C (B4); phần demo bán hàng, báo cáo B7", "B1, Tóm tắt, A1, A6–A10, rà soát vận hành sạch"],
    ["24520037", "Châu Gia An", "P2P (B3); phần demo mua hàng", "B9 (n8n, Telegram), Document Layout"],
    ["24520064", "Nguyễn Phước An", "Quản lý kho; B2, B6", "B10 (Studio + Script JSON-2), B12 (Automation)"],
    ["24521818", "Nguyễn Vân Thụy Trang", "Sản xuất (B5); phần demo sản xuất", "B7, B8 (Postman), B11 (Mẫu in & Dashboard), B13 (Quality)"],
])
delete(P[17])
for i in range(20, 28):
    delete(P[i])

# ------------------------------------------------------------------ B1
write(
    P[30],
    "90S Coffee (Công ty TNHH Thương Mại Dịch Vụ Đầu Tư 90S) là cơ sở rang xay cà phê tại TP. Thủ Đức, TP. Hồ Chí Minh. "
    "Doanh nghiệp mua cà phê nhân xanh từ các vựa và hợp tác xã tại Gia Lai, Đắk Lắk và Lâm Đồng, rang theo công thức phối trộn, "
    "đóng gói túi 250 g và 1 kg rồi bán cho quán cà phê, đại lý, nhà hàng, thương hiệu OEM và kênh thương mại điện tử.",
    "Case có đủ ba quy trình lõi: mua nguyên vật liệu (nhân xanh, bao bì, tem nhãn), sản xuất (rang, đóng gói, kiểm tra chất lượng) "
    "và bán thành phẩm. Số liệu quy mô bên dưới là dữ liệu hư cấu của nhóm.",
)
fill(T[4], [
    ["Tên doanh nghiệp", "90S TRADING INVESTMENT SERVICES CO.,LTD (90S Coffee – hư cấu theo case)"],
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
embed_img(P[35], ORG_PNG, width_cm=15.5)
fill(T[5], [
    ["Kinh doanh", "Báo giá, đơn bán, chăm sóc khách hàng, theo dõi công nợ", "Kinh doanh", "Lê Phong Nhã (24521222@gm.uit.edu.vn)",
     "Sales Administrator; Accounting Administrator; Purchase, Inventory, Manufacturing: User"],
    ["Mua hàng", "RFQ, đơn mua, duyệt đơn mua vượt ngưỡng, quan hệ nhà cung cấp", "Mua hàng", "Châu Gia An (24520037@gm.uit.edu.vn)",
     "Purchase Administrator; Accounting: Invoicing"],
    ["Kho", "Nhận hàng, giao hàng, tồn kho, kiểm kê, quy tắc đặt hàng lại", "Kho", "Nguyễn Phước An (24520064@gm.uit.edu.vn)",
     "Inventory Administrator; User ở các app liên quan"],
    ["Sản xuất", "BoM, lệnh sản xuất, work center, hao hụt, giá thành", "Sản xuất", "Nguyễn Vân Thụy Trang (24521818@gm.uit.edu.vn)",
     "Manufacturing Administrator; Inventory: User; Quality: User"],
    ["Kế toán", "Hóa đơn, thanh toán, bút toán, báo cáo tài chính", "Kế toán",
     "Lê Phong Nhã (Accountant/Admin), Châu Gia An (Invoicing)", "Accounting: Administrator & Invoicing"],
])

write(
    P[40],
    "Nhóm xác định bốn vấn đề, mỗi quy trình có ít nhất một vấn đề và một KPI đo bằng số. "
    "Giá trị \"Hiện tại\" là ước tính của nhóm cho case hư cấu, \"Mục tiêu\" là mức nhóm hướng tới sau khi dùng Odoo.",
)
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
    ["Sales", "Quản lý báo giá, đơn bán, bảng giá theo nhóm khách hàng, hóa đơn bán theo số lượng đã giao", "P2"],
    ["Purchase", "RFQ, đơn mua, duyệt đơn mua vượt ngưỡng 10.000.000 VND, đối chiếu 3 bên (On received quantities)", "P1"],
    ["Inventory", "Tồn kho, vị trí kho con (WH/Stock/...), quy tắc đặt hàng lại, kiểm kê, route MTO", "P1, P2"],
    ["Manufacturing", "BoM nhiều cấp, work center, lệnh sản xuất, work order, hao hụt (Scrap), giá thành MO Overview", "P3, P4"],
    ["Accounting", "Hóa đơn, thanh toán, định giá tồn kho Perpetual (at invoicing) với AVCO, giá vốn hàng bán", "P2, P3"],
    ["Studio, Dashboards, Automation Rules, Quality", "Model đánh giá nhà cung cấp, mẫu in PDF, dashboard 90S, 6 automation rule, điểm kiểm soát chất lượng", "P1–P4"],
])

# ------------------------------------------------------------------ B2
delete(P[48])
fill(T[8], [
    ["Internal Reference", "Có", "Tiền tố theo nhóm + 4 chữ số, duy nhất toàn hệ thống", "NVL-0001, BTP-0001, TP-0001", "Kho"],
    ["Name", "Có", "Tiếng Việt có dấu, không trùng tên", "Nhân xanh Robusta S18", "Kho"],
    ["Product Type, Track Inventory", "Có", "Hàng hóa: Goods và bật Track Inventory; dịch vụ: Service", "Goods, TRUE", "Kho"],
    ["Product Category", "Có", "Chọn nhóm tự tạo, không dùng nhóm mặc định All", "Nhân xanh", "Kho"],
    ["Unit of Measure", "Có", "kg cho nhân xanh và bán thành phẩm; Units cho bao bì và thành phẩm", "kg", "Kho"],
    ["Cost", "Có (Goods)", "Số dương, đơn vị VND", "95000", "Mua hàng"],
    ["Sales Price", "Có (hàng bán)", "Lớn hơn 0, đơn vị VND", "95000", "Kinh doanh"],
    ["Routes", "Có", "NVL: Buy; bán thành phẩm và thành phẩm: Manufacture; TP-0012 thêm MTO", "Buy", "Kho, Sản xuất"],
    ["Control Policy", "Có (hàng mua)", "On received quantities", "On received quantities", "Mua hàng"],
    ["Vendors (Vendor, Price, Unit, Lead Time)", "Có (hàng mua)", "Ít nhất một dòng; đơn vị mua có thể khác đơn vị tồn kho", "Vựa Nhân Xanh Pleiku, Bao 25 kg, 5 ngày", "Mua hàng"],
    ["Sales Taxes, Purchase Taxes", "Có", "Thuế GTGT theo hệ thống tài khoản Việt Nam (mặc định 10%)", "10%", "Kế toán"],
])
fill(T[9], [
    ["Name", "Có", "Tên đầy đủ của công ty, không trùng", "Công ty TNHH Bao Bì Á Châu", "Mua hàng, Kinh doanh"],
    ["Is a Company", "Có", "TRUE với nhà cung cấp và khách hàng doanh nghiệp", "TRUE", "Mua hàng, Kinh doanh"],
    ["Email", "Có", "Tên miền con của example.com (dữ liệu hư cấu)", "baobi.achau@example.com", "Mua hàng, Kinh doanh"],
    ["Phone, City", "Có", "Điện thoại, thành phố", "0274 000 0104, Bình Dương", "Mua hàng, Kinh doanh"],
    ["Tax ID", "Có", "Mã số thuế 10 chữ số, không trùng giữa các đối tác", "0312000014", "Kế toán"],
    ["Payment Terms", "Có", "Khách hàng: Customer Payment Terms; NCC: Vendor Payment Terms", "30 Days", "Kế toán"],
    ["Tags", "Không", "Nhãn phân loại từ danh sách đã tạo", "VIP, Quán cà phê", "Kinh doanh"],
])
fill(T[10], [
    ["Reference", "Có", "BOM-CF-<mã sản phẩm>, duy nhất", "BOM-CF-ROB-250", "Sản xuất"],
    ["Product, Quantity, Unit of Measure", "Có", "Sản phẩm có route Manufacture; số lượng thành phẩm cho mỗi mẻ", "Cà phê Robusta 250g, 40, Units", "Sản xuất"],
    ["BoM Type", "Có", "Manufacture this product", "Manufacture this product", "Sản xuất"],
    ["Components (Component, Quantity)", "Có", "Ít nhất một thành phần, số lượng > 0; thành phẩm dùng BTP làm thành phần", "BTP-0001, 10 kg", "Sản xuất"],
    ["Operations (Operation, Work Center, Duration)", "Có (BoM có công đoạn)", "Công đoạn gắn work center đã tạo, thời lượng tính bằng phút", "Đóng gói, Khu đóng gói, 20", "Sản xuất"],
    ["External ID", "Có", "bom_<chữ thường, gạch dưới>", "bom_cf_rob_250", "Sản xuất"],
])
fill(T[11], [
    ["Sản phẩm (Internal Reference)", "Tiền tố theo nhóm: NVL-, QT-, BTP-, TP-, DV- + 4 chữ số",
     "NVL-0001, TP-0001", "Nhìn mã biết nhóm hàng, dễ lọc và kiểm soát trùng"],
    ["External ID sản phẩm", "Chữ thường của Internal Reference, thay dấu gạch ngang bằng gạch dưới", "nvl_0001", "Import lại để cập nhật mà không sinh bản ghi trùng"],
    ["External ID đối tác", "ncc_<tên không dấu> cho nhà cung cấp, kh_<tên không dấu> cho khách hàng", "ncc_vuapleiku, kh_hemxua", "Phân biệt vai trò đối tác ngay từ mã"],
    ["Đơn vị tính", "Viết thống nhất: kg, Units; đơn vị mua tạo riêng, tên dạng Bao <số> kg", "Bao 25 kg", "Tránh nhiều cách viết cùng một đơn vị"],
    ["External ID BoM và nhóm sản phẩm", "bom_<mã>, cat_<tên không dấu>", "bom_cf_rob_250, cat_nhan_xanh", "Thống nhất quy tắc cho mọi đối tượng nhập bằng import"],
])
write(
    P[59],
    "Dữ liệu \"hệ thống cũ\" chưa làm sạch được lưu tại sheet đầu tiên (00_DuLieuCu_ChuaLamSach) của file Nhom01_Import_DuLieuChu.xlsx gồm 10 dòng mẫu chứa 8 dòng có lỗi phổ biến.",
)
fill(T[12], [
    ["1", "Đối tác trùng tên hoặc trùng mã số thuế", "2 dòng (NCC1B trùng MST 0312000011; KH1_DUP trùng MST 0315000001)", "Giữ một bản ghi gốc, loại bỏ dòng trùng; đối chiếu Tax ID trước khi import"],
    ["2", "Thiếu mã số thuế của đối tác công ty", "2 dòng (NCC4, KH10)", "Bổ sung MST giả lập 10 chữ số (0312000014, 0315000010) trước khi import"],
    ["3", "Sai đơn vị tính (Kg, tui, kilogram, cai)", "4 dòng sản phẩm", "Chuẩn hóa về đúng đơn vị hệ thống: kg và Units"],
    ["4", "Mã hàng không theo quy tắc tiền tố & dùng email Gmail", "4 dòng sản phẩm + 1 dòng KH1_DUP", "Cấp lại mã NVL-xxxx/BTP-xxxx/TP-xxxx; đổi email về miền *.example.com"],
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
write(
    P[74],
    "Quy trình Procure-to-Pay đi từ nhu cầu mua (tồn kho dưới Min hoặc lệnh sản xuất thiếu nguyên liệu) → tạo yêu cầu báo giá (RFQ) → xác nhận & duyệt đơn mua → nhận hàng vào kho (đủ/thiếu Backorder) → đối chiếu 3 bên & lập hóa đơn nhà cung cấp → thanh toán.",
    "Ngưỡng duyệt đơn mua hàng (Purchase › Configuration › Settings › Purchase Order Approval): Minimum Amount = 10.000.000 VND. Đơn dưới 10.000.000 VND (ví dụ P00001: 2.420.000 VND) tự động xác nhận; đơn từ 10.000.000 VND trở lên (ví dụ P00002: 13.062.500 VND) chuyển sang trạng thái To Approve khi user thường tạo và phải được Purchase Administrator bấm Approve Order.",
    "Đối chiếu 3 bên: Control Policy của toàn bộ 10/10 nguyên vật liệu mua ngoài đặt là On received quantities. Hóa đơn nhà cung cấp tạo từ đơn mua chỉ lấy theo số lượng đã thực nhận trên phiếu nhập (ví dụ P00001 nhận đợt 1 là 15 kg -> BILL/2026/12/0001 chỉ lập cho 15 kg, nhận tiếp Backorder 5 kg -> BILL/2026/12/0002 lập cho 5 kg). Hàng chưa nhận không thể lập hóa đơn hay thanh toán.",
)
delete(P[76])
embed_img(P[77], BPMN_DIR / "Nhom01_QuyTrinh_P2P.png", width_cm=16.0)
write(
    P[83],
    "Nhánh 1 của gateway \"Đơn >= 10 triệu?\": đơn P00001 (2.420.000 VND) và P00003 (2.860.000 VND) dưới ngưỡng tự động xác nhận. "
    "Nhánh 2: đơn >= 10.000.000 VND qua bước P04 Phê duyệt đơn mua (Approve Order). "
    "Gateway \"Nhận đủ hàng?\" chạy cả 2 nhánh trên P00001: nhận thiếu 15/20 kg (WH/IN/00001) tạo Backorder nhận nốt 5 kg (WH/IN/00002).",
)
p2p = [
    ("P01", "Kiểm tra tồn & kích hoạt bổ sung", "Kho", "Cảnh báo tồn kho dưới Min (OP/00004) hoặc lệnh sản xuất thiếu NVL", "Nhu cầu mua / RFQ tự động", "Inventory › Operations › Replenishment"),
    ("P02", "Tạo & gửi yêu cầu báo giá (RFQ)", "Mua hàng", "Nhu cầu mua, danh sách nhà cung cấp", "RFQ (P00001, P00002, P00003)", "Purchase › Orders › Requests for Quotation"),
    ("P03", "Xác nhận đơn mua hàng", "Mua hàng", "RFQ đã có giá & đơn vị mua (kg / Bao 25 kg)", "Đơn mua (Confirm Order)", "Purchase › Orders"),
    ("P04", "Phê duyệt đơn mua (Approve)", "Trưởng phòng Mua hàng", "Đơn mua >= 10.000.000 VND ở trạng thái To Approve", "Đơn mua đã duyệt (Approve Order)", "Purchase › Orders"),
    ("P05", "Kiểm đếm & xác nhận nhập kho", "Kho", "Đơn mua đã xác nhận, hàng từ NCC", "Phiếu nhập (WH/IN/00001..00004)", "Inventory › Receipts"),
    ("P06", "Tạo Backorder & nhận phần còn lại", "Kho", "Phiếu nhập nhận thiếu (15/20 kg ở WH/IN/00001)", "Phiếu Backorder (WH/IN/00002 - 5 kg)", "Inventory › Receipts"),
    ("P07", "Đối chiếu 3 bên & tạo hóa đơn NCC", "Kế toán", "PO + Phiếu nhập hoàn tất (On received quantities)", "Hóa đơn NCC nháp", "Purchase › Create Bill"),
    ("P08", "Xác nhận hóa đơn & ghi bút toán kho", "Kế toán", "Hóa đơn NCC đã kiểm tra đối chiếu 3 bên", "BILL/2026/12/0001..0004 (Đã vào sổ)", "Accounting › Vendors › Bills"),
    ("P09", "Ghi nhận thanh toán cho NCC", "Kế toán", "Hóa đơn NCC đã vào sổ", "Thanh toán PAY00001..00004 (Ngân hàng)", "Accounting › Payments"),
    ("P10", "Gửi báo giá cung ứng", "Nhà cung cấp", "Yêu cầu báo giá từ 90S", "Báo giá gửi lại 90S", "Bên ngoài hệ thống"),
    ("P11", "Giao hàng theo PO", "Nhà cung cấp", "Đơn mua hàng đã duyệt", "Hàng giao đến kho 90S", "Bên ngoài hệ thống"),
]
fill(T[15], [list(r) for r in p2p])
clone_pairs(P[84], P[85], P[87], [(c, n) for c, n, *_ in p2p[2:9]])
replace_in(P[85], "[tên task]", "Kiểm tra tồn & kích hoạt bổ sung")
replace_in(P[87], "[tên task]", "Tạo & gửi yêu cầu báo giá (RFQ)")
fill(T[16], [
    [None, "OP/00004 -> P00003 (2.860.000 VND)", "P01, P02"],
    [None, "P00001 (20 kg Culi - 2.420.000 VND, dưới ngưỡng)", "P03"],
    [None, "P00002 (5 Bao 25 kg Robusta S18 - 13.062.500 VND, >= 10 triệu)", "P03, P04"],
    [None, "WH/IN/00001 (15 kg) & Backorder WH/IN/00002 (5 kg); WH/IN/00003 (125 kg); WH/IN/00004 (10 kg)", "P05, P06"],
    [None, "BILL/2026/12/0001 (1.815.000 ₫), BILL/2026/12/0002 (605.000 ₫), BILL/2026/12/0003 (13.062.500 ₫), BILL/2026/12/0004 (2.860.000 ₫)", "P07, P08"],
    [None, "PAY00001..PAY00004 (Ngân hàng)", "P09"],
])

# ------------------------------------------------------------------ B4 – O2C
write(
    P[93],
    "Quy trình Order-to-Cash đi từ yêu cầu đặt hàng của khách → lập & thương lượng báo giá → xác nhận đơn bán → kiểm tra tồn kho (đủ giao ngay hoặc thiếu thì sản xuất theo đơn MTO) → xuất kho giao hàng (đủ/thiếu Backorder) → lập hóa đơn theo số lượng đã giao → thu tiền, kèm nhánh khách trả hàng & Giấy báo có (Credit Note).",
    "Chính sách xuất hóa đơn đặt là Delivered quantities (Số lượng đã giao), bảo đảm chỉ lập hóa đơn đúng phần hàng đã xuất kho giao cho khách.",
)
delete(P[95])
embed_img(P[96], BPMN_DIR / "Nhom01_QuyTrinh_O2C.png", width_cm=16.0)
write(
    P[102],
    "Gateway \"Đủ tồn kho?\": nhánh đủ hàng chạy trên S00002 (Quán Cà Phê Hẻm Xưa, 10 gói Arabica 250g -> giao thiếu 8 gói WH/OUT/00001 + Backorder 2 gói WH/OUT/00002, xuất hóa đơn INV/2026/00001 và INV/2026/00002 khớp số giao); "
    "nhánh thiếu hàng MTO chạy trên S00003 (Chuỗi Cà Phê Góc Phố, 40 gói Robusta Honey 250g -> tự tạo WH/MO/00001). "
    "Nhánh trả hàng chạy trên WH/OUT/00002: nhập trả 2 gói (WH/IN/00005) và lập Credit Note RINV/2026/00001 (220.000 VND).",
)
o2c = [
    ("O01", "Tạo & gửi báo giá", "Kinh doanh", "Yêu cầu đặt hàng của khách", "Báo giá (Quotation)", "Sales › Orders › Quotations"),
    ("O02", "Xem xét & cập nhật báo giá", "Kinh doanh", "Yêu cầu điều chỉnh giá từ khách", "Báo giá cập nhật hoặc hủy", "Sales › Quotations"),
    ("O03", "Xác nhận đơn bán hàng (SO)", "Kinh doanh", "Khách hàng đồng ý báo giá", "Đơn bán S00002, S00003", "Sales › Orders"),
    ("O04", "Kiểm tra khả năng đáp ứng kho", "Kho", "Đơn bán đã xác nhận", "Phiếu xuất kho hoặc nhu cầu MTO", "Inventory › Deliveries"),
    ("O05", "Sản xuất theo đơn (MTO - B5)", "Sản xuất", "Đơn bán S00003 hết hàng (TP-0012)", "Lệnh sản xuất tự tạo WH/MO/00001", "Manufacturing"),
    ("O06", "Xuất kho & xác nhận giao hàng", "Kho", "Hàng có sẵn / vừa sản xuất xong", "WH/OUT/00001 (8), WH/OUT/00003 (40)", "Inventory › Deliveries"),
    ("O07", "Tạo Backorder & giao phần còn lại", "Kho", "Phiếu giao thiếu WH/OUT/00001", "Phiếu Backorder WH/OUT/00002 (2)", "Inventory › Deliveries"),
    ("O08", "Tạo & xác nhận hóa đơn (theo SL giao)", "Kế toán", "Phiếu giao hàng đã hoàn tất", "INV/2026/00001..00003 (kèm COGS)", "Sales › Create Invoice; Accounting"),
    ("O09", "Ghi nhận thu tiền khách hàng", "Kế toán", "Hóa đơn đã vào sổ", "Thanh toán Ngân hàng (INV/00001..00003)", "Accounting › Payments"),
    ("O10", "Tạo phiếu trả hàng & nhập lại kho", "Kho", "Yêu cầu trả 2 gói lỗi từ WH/OUT/00002", "Phiếu trả hàng WH/IN/00005 (Hoàn tất)", "Inventory › Returns"),
    ("O11", "Lập & xác nhận Giấy báo có", "Kế toán", "Hóa đơn INV/2026/00002 + hàng đã trả", "RINV/2026/00001 (220.000 ₫, Đã thanh toán)", "Accounting › Credit Notes"),
    ("O12", "Gửi yêu cầu đặt hàng", "Khách hàng", "Nhu cầu mua cà phê", "Yêu cầu đặt hàng", "Bên ngoài hệ thống"),
    ("O13", "Yêu cầu điều chỉnh giá", "Khách hàng", "Báo giá chưa phù hợp", "Đề nghị thương lượng", "Bên ngoài hệ thống"),
    ("O14", "Xác nhận đặt hàng", "Khách hàng", "Báo giá đạt thỏa thuận", "Xác nhận đơn", "Bên ngoài hệ thống"),
    ("O15", "Thanh toán hóa đơn", "Khách hàng", "Hàng giao & hóa đơn", "Tiền thanh toán", "Bên ngoài hệ thống"),
    ("O16", "Yêu cầu & gửi trả hàng", "Khách hàng", "Hàng giao bị lỗi", "Hàng gửi trả lại kho", "Bên ngoài hệ thống"),
]
fill(T[17], [list(r) for r in o2c])
clone_pairs(P[103], P[104], P[106], [(c, n) for c, n, *_ in o2c[2:11]])
replace_in(P[104], "[tên task]", "Tạo & gửi báo giá")
replace_in(P[106], "[tên task]", "Xem xét & cập nhật báo giá")
fill(T[18], [
    [None, "S00002 (Quán Cà Phê Hẻm Xưa - 10 gói Arabica 250g, 1.100.000 ₫)", "O03, O04, O06, O07 (Backorder)"],
    [None, "S00003 (Chuỗi Cà Phê Góc Phố - 40 gói Robusta Honey 250g, 4.356.000 ₫)", "O03, O05 (MTO -> WH/MO/00001)"],
    [None, "WH/OUT/00001 (8), WH/OUT/00002 (2 - Backorder), WH/OUT/00003 (40)", "O06, O07"],
    [None, "INV/2026/00001 (880.000 ₫), INV/2026/00002 (220.000 ₫), INV/2026/00003 (4.356.000 ₫)", "O08"],
    [None, "Thanh toán Ngân hàng khớp đủ 3 hóa đơn", "O09"],
    [None, "WH/IN/00005 (trả 2 gói từ WH/OUT/00002)", "O10"],
    [None, "RINV/2026/00001 (220.000 ₫, đảo từ INV/2026/00002)", "O11"],
])

# ------------------------------------------------------------------ B5 – sản xuất
write(
    P[112],
    "Quy trình sản xuất đi từ nhu cầu sản xuất (đơn bán MTO, kế hoạch hoặc reordering rule) → tạo lệnh sản xuất & kiểm tra BoM/tồn NVL → (mua thêm nếu thiếu) → xác nhận MO & gán số lô → cấp phát NVL → chạy công đoạn Work Orders (Rang, Đóng gói) → ghi nhận hao hụt Scrap → kiểm tra QC → nhập kho thành phẩm → phân tích giá thành tại MO Overview.",
    "Case áp dụng BoM nhiều cấp thực tế: 12 kg Nhân xanh Robusta S18 rang thành 10 kg bán thành phẩm BTP-0001 (WH/MO/00003, BOM-BTP-ROB), sau đó 10 kg BTP-0001 cùng 40 túi 250g và 40 tem nhãn đóng gói thành 40 túi Cà phê Robusta 250g (WH/MO/00004, BOM-CF-ROB-250). Thành phẩm TP-0011 theo dõi theo số lô (LOT-MOKA-001 trên WH/MO/00002).",
)
delete(P[114])
embed_img(P[115], BPMN_DIR / "Nhom01_QuyTrinh_SanXuat.png", width_cm=16.0)
write(
    P[121],
    "Gateway \"Đủ NVL / Bán thành phẩm?\": nhánh đủ chạy trên WH/MO/00001–00004; nhánh thiếu nối sang P2P (M03 -> P01–P09, minh chứng bằng P00003 từ OP/00004). "
    "Gateway \"Có NVL hỏng / hao hụt?\" chạy nhánh có hao hụt trên WH/MO/00001 với phiếu phế phẩm SP/00001 (hủy 1 Túi cà phê 250g).",
)
mrp = [
    ("M01", "Tạo lệnh sản xuất & chọn BoM", "Kế hoạch sản xuất", "Đơn bán MTO (S00003) hoặc kế hoạch SX", "Lệnh sản xuất WH/MO/00001..00004", "Manufacturing › Operations › MO"),
    ("M02", "Kiểm tra định mức & tồn NVL", "Kế hoạch sản xuất", "BoM, tồn kho NVL / BTP", "Trạng thái thành phần (Có hàng / Thiếu)", "Manufacturing › MO › Components"),
    ("M03", "Mua bổ sung NVL (P2P - B3)", "Kho", "NVL thiếu (hoặc dưới Min)", "Yêu cầu mua chuyển sang quy trình P2P", "Inventory › Replenishment / Purchase"),
    ("M04", "Xác nhận MO & gán số lô (Lot)", "Kế hoạch sản xuất", "MO đủ thành phần", "MO Confirmed; gán LOT-MOKA-001 cho TP-0011", "Manufacturing › Orders"),
    ("M05", "Cấp phát NVL sang xưởng", "Kho", "MO đã xác nhận", "NVL giữ chỗ xuất sang sản xuất", "Manufacturing › Orders"),
    ("M06", "Chạy công đoạn Rang & Đóng gói", "Xưởng sản xuất", "Work Orders tại Máy rang & Khu đóng gói", "Work Orders Start -> Done", "Manufacturing › Work Orders"),
    ("M07", "Ghi nhận phiếu phế phẩm (Scrap)", "Xưởng sản xuất", "1 Túi cà phê 250g bị rách/hỏng", "Phiếu Scrap SP/00001 hoàn tất", "Manufacturing › MO › Scrap"),
    ("M08", "Thực hiện công đoạn kiểm tra QC", "Kiểm soát chất lượng (QC)", "Thành phẩm sau đóng gói", "Công đoạn QC Done (Đạt / Hủy mẻ lỗi M08b)", "Manufacturing › Work Orders / Quality"),
    ("M09", "Hoàn tất MO & nhập kho thành phẩm", "Kho", "Công đoạn hoàn tất & đạt QC", "Produce All -> Kho Thành phẩm tăng", "Manufacturing › Orders"),
    ("M10", "Phân tích giá thành (MO Overview)", "Kế hoạch sản xuất", "Chi phí NVL + chi phí giờ Work Center", "Bảng giá thành MO Overview", "Manufacturing › MO › Overview"),
]
fill(T[19], [list(r) for r in mrp])
clone_pairs(P[122], P[123], P[125], [(c, n) for c, n, *_ in mrp[2:]])
replace_in(P[123], "[tên task]", "Tạo lệnh sản xuất & chọn BoM")
replace_in(P[125], "[tên task]", "Kiểm tra định mức & tồn NVL")
fill(T[20], [
    [None, "BOM-BTP-ROB, BOM-CF-ROB-250, BOM-CF-HONEY-250, BOM-CF-MOKA-250, BOM-CF-DV-250", "M01, M02"],
    [None, "WH/MO/00001 (40 gói TP-0012, nguồn S00003, 3 Work Orders + Scrap SP/00001); WH/MO/00005 (40 gói TP-0005, qua QCP00002)", "M04–M10"],
    [None, "WH/MO/00002 (40 gói TP-0011 theo dõi lô LOT-MOKA-001)", "M04, M09"],
    [None, "WH/MO/00003 (10 kg BTP-0001) -> WH/MO/00004 (40 gói TP-0001 dùng BTP-0001) — BoM nhiều cấp", "M01–M09"],
    [None, "SP/00001 (1 Túi cà phê 250g trên WH/MO/00001)", "M07"],
    [None, "OP/00004 -> P00003 (nối sang P2P khi NVL-0004 cần bổ sung)", "M03"],
])
write(
    P[130],
    "Kết quả thực tế từ MO Overview của lệnh sản xuất MTO WH/MO/00001 (40 gói [TP-0012] Cà phê Robusta Honey 250g): "
    "Tổng giá thành lệnh sản xuất = 1.800.692 VND (45.017 VND/gói), bao gồm:",
    "1) Chi phí nguyên vật liệu = 1.800.000 VND (45.000 VND/gói): 12 kg Nhân xanh Robusta Honey × 140.000 = 1.680.000 VND; 40 Túi cà phê 250g × 2.500 = 100.000 VND; 40 Tem nhãn 90S × 500 = 20.000 VND.",
    "2) Chi phí công đoạn (Work Center, tổng thời gian thực tế 37 giây) = 692 VND (17 VND/gói): Máy rang cà phê (8s @ 120.000/h) = 267 VND; Khu đóng gói (8s @ 60.000/h) = 133 VND; Bàn QC (21s @ 50.000/h) = 292 VND.",
)

# ------------------------------------------------------------------ B6
write(
    P[135],
    "Chuỗi chứng từ liên thông thực tế trên database: Đơn bán MTO S00003 (40 gói TP-0012 cho Chuỗi Cà Phê Góc Phố, 4.356.000 VND) → Lệnh sản xuất tự tạo WH/MO/00001 (kèm phế phẩm SP/00001) → Hoàn tất sản xuất 40 gói → Phiếu giao hàng WH/OUT/00003 → Hóa đơn bán INV/2026/00003 → Thu tiền PAY00007. "
    "Đồng thời ở chiều mua NVL (P2P): Nhu cầu OP/00004 → Đơn mua P00001/P00003 → Phiếu nhập WH/IN/00001..00004 → Hóa đơn NCC BILL/2026/12/0001..0004 → Thanh toán PAY00001..00004.",
)
write(
    P[141],
    "Công ty cấu hình Định giá tồn kho Perpetual (at invoicing) kết hợp phương pháp Average Cost (AVCO). "
    "Do đó: (1) Tại bước Nhận hàng (WH/IN) và Giao hàng (WH/OUT), Odoo KHÔNG sinh bút toán tài chính; "
    "(2) Giá trị tồn kho được ghi nhận khi xác nhận Hóa đơn NCC (Nợ 152, 1331 / Có 3311) và giảm tồn + ghi nhận Giá vốn hàng bán COGS ngay khi xác nhận Hóa đơn bán (Nợ 632 / Có 152). "
    "Các bút toán dưới đây đã đối chiếu trực tiếp trên phân hệ Kế toán (Sổ cái chung & Bút toán) của database.",
)
fill(T[21], [
    ["Nhận hàng (P00001)", "WH/IN/00001 (15 kg), WH/IN/00002 (5 kg)", "Không sinh bút toán", "Không có", "Không có", "0",
     "Perpetual (at invoicing): chưa ghi nhận giá trị tồn kho tại bước phiếu nhập"],
    ["Hóa đơn NCC (P00001 đợt 1)", "BILL/2026/12/0001", "BILL/2026/12/0001",
     "152 Nguyên liệu, vật liệu (1.650.000)\n1331 Thuế GTGT mua vào (165.000)", "3311 Phải trả cho người bán - ngắn hạn", "1.815.000",
     "Ghi tăng giá trị tồn kho NVL, thuế GTGT được khấu trừ và công nợ NCC"],
    ["Thanh toán NCC (P00001 đợt 1)", "PAY00001 (Ngân hàng)", "PAY00001 (In Process chờ đối chiếu NH)",
     "3311 Phải trả cho người bán - ngắn hạn", "112 / Tài khoản trung gian chi tiền NH", "1.815.000",
     "Thanh toán công nợ nhà cung cấp qua Ngân hàng"],
    ["Xuất NVL & SX thành phẩm", "WH/MO/00001 (S00003)", "Không sinh bút toán riêng (xem MO Overview)", "Không có", "Không có", "1.800.692 (giá trị tính toán)",
     "Trên bản Odoo 20 Perpetual at invoicing, giá thành 1.800.692 VND được kết chuyển thẳng vào bút toán COGS khi xuất hóa đơn bán"],
    ["Giao hàng (S00003)", "WH/OUT/00003 (40 gói TP-0012)", "Không sinh bút toán", "Không có", "Không có", "0",
     "Perpetual (at invoicing): chưa ghi nhận giá vốn tại thời điểm xuất kho"],
    ["Hóa đơn bán (S00003)", "INV/2026/00003", "INV/2026/00003 (Tổng Nợ/Có = 6.156.692)",
     "1311 Phải thu KH (4.356.000)\n632 Giá vốn hàng bán (1.800.692)",
     "511 Doanh thu BH (3.960.000)\n33311 Thuế GTGT đầu ra (396.000)\n152 Định giá tồn kho (1.800.692)", "6.156.692",
     "Ghi nhận doanh thu, thuế đầu ra, công nợ khách hàng và đồng thời kết chuyển giá vốn hàng bán (COGS)"],
    ["Thu tiền (S00003)", "PAY00007 (Ngân hàng)", "PAY00007 (In Process chờ đối chiếu NH)",
     "112 / Tài khoản trung gian thu tiền NH", "1311 Phải thu của khách hàng", "4.356.000",
     "Ghi nhận khách hàng thanh toán đủ hóa đơn"],
])
fill(T[22], [
    [None, "1.800.692 VND (45.017 VND/gói: 1.800.000 NVL + 692 Work Center)", "MO Overview của WH/MO/00001"],
    [None, "1.800.692 VND (Nợ 632 / Có 152)", "Bút toán giá vốn trực tiếp trên INV/2026/00003 (khớp 100% MO Overview)"],
    [None, "3.960.000 VND (chưa VAT; tổng thanh toán có VAT = 4.356.000 VND)", "INV/2026/00003"],
    [None, "2.159.308 VND (= 3.960.000 − 1.800.692; biên lợi nhuận ≈ 54,5%)", "Khớp chỉ số Margin 2.159.308 ₫ hiển thị trên S00003"],
])

# ------------------------------------------------------------------ B7 – báo cáo
write(
    P[148],
    "Tám báo cáo Favorite dùng chung (Shared) đã lưu ở A7, phủ đủ 5 app Purchase, Sales, Inventory, Manufacturing, Accounting. "
    "Mỗi báo cáo có loại biểu đồ phù hợp, lý do chọn, nhận định từ số liệu thực trên database và hành động đề xuất.",
)
reports = [
    ("Mua hàng theo nhà cung cấp", "Biểu đồ cột (Purchase › Báo cáo › Mua hàng, Group by Nhà cung cấp)",
     "so sánh nhanh tổng giá trị mua giữa từng nhà cung cấp",
     "Vựa Nhân Xanh Pleiku chiếm tỷ trọng lớn nhất với 14.075.000 VND trước thuế (P00001 + P00002), tiếp theo là HTX Cà Phê Cầu Đất Xanh với 2.600.000 VND (P00003).",
     "Đàm phán hợp đồng khung theo sản lượng với Vựa Nhân Xanh Pleiku để giảm đơn giá Bao 25 kg."),
    ("Chi phí mua theo nhóm sản phẩm và tháng", "Bảng Pivot 2 chiều (Nhóm sản phẩm × Ngày đặt hàng: Tháng)",
     "bảng chéo 2 chiều giúp theo dõi chi phí mua từng nhóm hàng theo thời gian",
     "Toàn bộ 16.675.000 VND chi phí mua trước thuế trong tháng 12/2026 tập trung ở nhóm Nguyên vật liệu / Nhân xanh (100%).",
     "Bổ sung các đơn mua Bao bì - Phụ liệu theo kế hoạch quý để cân đối tồn kho túi 250g và tem nhãn."),
    ("Doanh số theo tháng", "Biểu đồ đường (Sales › Báo cáo › Bán hàng, Group by Ngày đặt hàng: Tháng)",
     "biểu đồ đường thể hiện xu hướng biến động doanh thu theo thời gian",
     "Doanh số trước thuế tháng 12/2026 đạt 4.960.000 VND (từ S00002 và S00003, đã trừ phần trả hàng RINV/2026/00001 200.000 VND).",
     "Mở rộng thêm báo giá và đơn hàng cho nhóm khách Đại lý và OEM để tăng độ phủ doanh số tháng."),
    ("Doanh số theo khách hàng", "Biểu đồ cột (Sales › Báo cáo › Bán hàng, Group by Khách hàng)",
     "so sánh mức đóng góp doanh thu giữa các khách hàng",
     "Chuỗi Cà Phê Góc Phố dẫn đầu với 3.960.000 VND (đơn MTO S00003), Quán Cà Phê Hẻm Xưa đạt 1.000.000 VND trước thuế (S00002).",
     "Áp dụng bảng giá VIP chiết khấu 5% cho Chuỗi Cà Phê Góc Phố nhằm duy trì đơn đặt định kỳ."),
    ("Tồn kho theo nhóm sản phẩm", "List / Biểu đồ cột (Inventory › Báo cáo › Tồn kho, Group by Danh mục sản phẩm)",
     "so sánh số lượng và giá trị tồn kho giữa các nhóm nguyên vật liệu và thành phẩm",
     "Nhóm Bao bì - Phụ liệu và Nhân xanh chiếm tỷ trọng tồn lớn (tổng tồn nội bộ dương 100%, không có vị trí âm); sau các lệnh sản xuất, kho Thành phẩm đã có thêm TP-0001 và TP-0011.",
     "Theo dõi sát các mặt hàng dưới mức Min như Nhân xanh Moka để kích hoạt Reordering Rule kịp thời."),
    ("Nhập xuất kho theo tháng", "Biểu đồ đường (Inventory › Báo cáo › Phân tích điều chuyển, Filter Hoàn tất, Group by Ngày: Tháng)",
     "theo dõi biến động lưu lượng nhập – xuất kho theo từng tháng",
     "Tháng 12/2026 ghi nhận 9 phiếu kho hoàn tất (WH/IN/00001..00005, WH/OUT/00001..00003, WH/INT/00001) cùng các dịch chuyển kiểm kê và sản xuất.",
     "Duy trì kiểm tra bộ lọc Trễ (Late) hằng ngày để giữ tỷ lệ giao/nhận đúng hạn >= 95%."),
    ("Sản lượng sản xuất theo sản phẩm", "Biểu đồ cột (Manufacturing › Báo cáo, Group by Sản phẩm)",
     "so sánh sản lượng hoàn tất giữa các thành phẩm và bán thành phẩm",
     "Đã hoàn tất 4 lệnh sản xuất: 40 gói TP-0012 (MTO), 40 gói TP-0011 (theo lô LOT-MOKA-001), 10 kg BTP-0001 và 40 gói TP-0001 (BoM nhiều cấp).",
     "Tối ưu thời gian chuyển đổi máy rang và đóng gói trên Work Center để giảm sai lệch giá thành."),
    ("Hóa đơn theo trạng thái và tháng", "Bảng Pivot 2 chiều (Accounting › Báo cáo › Phân tích hóa đơn, Trạng thái × Ngày: Tháng)",
     "bảng chéo giúp kế toán rà soát ngay hóa đơn nháp/đã vào sổ theo từng tháng",
     "Tháng 12/2026 có 8 bút toán đều ở trạng thái Đã vào sổ (4 hóa đơn NCC, 3 hóa đơn bán, 1 Credit Note), không còn hóa đơn nháp.",
     "Thực hiện đối chiếu sao kê ngân hàng cuối kỳ để chuyển các khoản PAY00001..00007 từ In Process sang Paid."),
]
idx_head = [149, 155, 161, 167, 173, 179, 185, 191]
for h, (name, kind, why, insight, action) in zip(idx_head, reports):
    replace_in(P[h], "[tên Favorite]", name)
    replace_in(P[h + 2], "[tên Favorite]", name)
    set_text(P[h + 3], f"Loại biểu đồ và lý do: {kind} — {why}.")
    set_text(P[h + 4], f"Nhận định: {insight}")
    set_text(P[h + 5], f"Hành động đề xuất: {action}")

# ------------------------------------------------------------------ B8 – API
write(
    P[199],
    "Để tìm model và field, nhóm bật Developer mode (?debug=1), xem Settings › Technical › Models và Fields; mở trang tài liệu /doc của database https://edu-uit-erp-90s-coffee.odoo.com/doc và đối chiếu tài liệu External API JSON-2 của Odoo 20. "
    "Bộ request chuẩn được đóng gói sẵn trong deliverables/api/Nhom01_Postman_Collection.json và Nhom01_Postman_Environment.json.",
)
fill(T[23], [
    ["Tạo API key", "Avatar › Preferences › Account Security › New API Key; đặt tên, chọn phạm vi RPC, chọn thời hạn; lưu ngay vào biến secret {{api_key}} của Postman Environment"],
    ["Thời hạn key", "Chọn khi tạo (1 ngày, 1 tuần, 1 tháng…); hết hạn cần tạo key mới"],
    ["Quyền của key", "Bằng đúng quyền của user tạo ra key (mỗi thành viên dùng API key từ tài khoản trường cấp của mình)"],
    [None, "https://edu-uit-erp-90s-coffee.odoo.com/json/2/<model>/<method>"],
    [None, "Authorization: bearer {{api_key}}, Content-Type: application/json, X-Odoo-Database: {{database}}"],
])
delete(P[204])
fill(T[24], [
    ["1", "Châu Gia An", "P2P: Tạo RFQ & Xác nhận PO", "purchase.order/create, button_confirm", "Request 1.1 & 1.2 trong Postman Collection"],
    ["2", "Lê Phong Nhã", "O2C: Tạo báo giá & Xác nhận SO", "sale.order/create, action_confirm", "Request 2.1 & 2.2 trong Postman Collection"],
    ["3", "Nguyễn Vân Thụy Trang", "Sản xuất: Tạo & Xác nhận MO", "mrp.production/create, action_confirm", "Request 3.1 & 3.2 trong Postman Collection"],
    ["4", "Nguyễn Phước An", "Kho: Đọc tồn kho sản phẩm", "stock.quant/search_read", "Request 4.1 trong Postman Collection"],
    ["5", "Lê Phong Nhã", "Cố ý gây lỗi (sai field / thiếu API key)", "product.supplierinfo/search_read; res.partner/search_read", "Request 5.1 (HTTP 500) & 5.2 (HTTP 401)"],
])
delete(P[210])
err_anchor = P[209]
e1 = insert_after(
    err_anchor,
    "Ví dụ 1 – sai tên field (Request 5.1): gọi product.supplierinfo/search_read với field product_uom_id. Odoo trả HTTP 500 với thông báo "
    "\"Invalid field 'product_uom_id' on 'product.supplierinfo'\". Nguyên nhân: ở Odoo 20 field đơn vị trên dòng nhà cung cấp là uom_id. "
    "Cách sửa: tra đúng tên field trong Settings › Technical › Fields.",
)
insert_after(
    e1,
    "Ví dụ 2 – thiếu hoặc sai API key (Request 5.2): gửi request không có header Authorization trả HTTP 401 với thông báo "
    "\"User not authenticated, use an API Key with a Bearer Authorization header\". Cách sửa: bật Bearer Token {{api_key}} và truyền đúng X-Odoo-Database.",
)

# ------------------------------------------------------------------ B9
write(
    P[213],
    "Luồng kết nối bắt buộc: Lệnh sản xuất chuyển sang Done → rule Automation \"Webhook - Báo lệnh sản xuất hoàn tất sang n8n Telegram\" (Send Webhook Notification gửi name, product_id, product_qty, user_id) → "
    "workflow n8n (deliverables/integrations/n8n_workflow_1_mo_telegram.json) gồm 3 node: Webhook (POST) → Telegram (Send Message) → HTTP Request gọi JSON-2 mrp.production/message_post ghi log note \"Đã gửi thông báo Telegram: …\" lên chính lệnh sản xuất. "
    "Bot token và API key lưu hoàn toàn trong Credentials của n8n. Giải quyết pain point P3 (bộ phận kinh doanh và kho nắm ngay thành phẩm vừa hoàn tất).",
)
delete(P[223])
fill(T[25], [
    ["product_id, location_id, quantity (stock.quant)", "Cột Sản phẩm, Vị trí, Số lượng trên Google Sheets", "Workflow n8n_workflow_2_stock_gsheets.json đọc định kỳ mỗi ngày"],
    ["location_id.usage = internal", "Lọc chỉ lấy vị trí kho nội bộ", "Tránh ghi nhầm vị trí ảo Vendors/Customers"],
    ["quantity", "Cột Tồn hiện có trên Sheet TonKho", "Bộ phận mua hàng theo dõi để lên kế hoạch đặt hàng sớm"],
])
fill(T[26], [
    ["name, partner_id, amount_total, date_planned (purchase.order)", "Nội dung email thông báo gửi nhà cung cấp", "Workflow n8n_workflow_3_po_email.json kích hoạt khi đơn mua được duyệt"],
    ["partner_email", "Địa chỉ người nhận", "Dùng email hư cấu *.example.com để kiểm thử an toàn"],
    ["date_planned", "Ngày giao dự kiến trong nội dung thư", "Giúp NCC xác nhận tiến độ giao hàng"],
])
replace_in(P[222], "[tên hệ thống]", "Google Sheets (đọc tồn kho hàng ngày cho bộ phận mua hàng)")
replace_in(P[228], "[tên hệ thống]", "Email nhà cung cấp khi đơn mua được duyệt")
fill(T[27], [
    ["1", None, None, "P3 (thông báo hoàn tất sản xuất tức thì lên Telegram & ghi log note)"],
    ["2", "n8n, Google Sheets", "n8n đọc stock.quant qua JSON-2 mỗi ngày, ghi vào Google Sheets", "P1 (theo dõi tồn kho để đặt hàng kịp thời)"],
    ["3", "n8n, Gmail / SMTP", "Webhook khi đơn mua được duyệt gửi email xác nhận cho NCC", "P1 (rút ngắn thời gian xác nhận đơn với nhà cung cấp)"],
])

# ------------------------------------------------------------------ B10
write(
    P[238],
    "Odoo chuẩn chưa có chức năng chấm điểm đánh giá nhà cung cấp sau mỗi lần giao hàng. Pain point P1 (thiếu NVL đột xuất) một phần do nhà cung cấp giao trễ hoặc thiếu nhưng chưa có lịch sử đánh giá để lựa chọn NCC tốt hơn.",
)
fill(T[28], [
    ["Mô tả (x_name)", "Char", "Tên phiếu đánh giá (ví dụ: Đánh giá Vựa Nhân Xanh Pleiku - P00001)"],
    ["Nhà cung cấp (x_studio_partner_id)", "Many2one → res.partner", "Nhà cung cấp được đánh giá"],
    ["Đơn mua (x_studio_purchase_order_id)", "Many2one → purchase.order", "Đơn mua hàng liên quan"],
    ["Ngày đánh giá (x_studio_ngay_danh_gia)", "Date", "Ngày nghiệm thu / nhận hàng"],
    ["Điểm đúng hạn (x_studio_diem_dung_han)", "Integer (1–5)", "Tính tự động từ chênh lệch date_done vs scheduled_date"],
    ["Điểm chất lượng (x_studio_diem_chat_luong)", "Integer (1–5)", "Điểm chất lượng hàng hóa khi nhập kho"],
    ["Ghi chú (x_studio_ghi_chu)", "Text", "Chi tiết phiếu nhập kho & nhận xét"],
])
fill(T[29], [
    [None, "Script ngoài gọi JSON-2 API: api_scripts/b10_vendor_rating.py (đầy đủ mã nguồn tại Phụ lục A)"],
    ["Trigger", "Chạy theo lệnh / lịch mỗi ngày (--apply) hoặc kiểm tra xem trước (--dry-run)"],
    ["Điều kiện", "Phiếu nhập kho (stock.picking) incoming ở trạng thái done, có purchase_id và chưa có đánh giá trong x_anh_gia_nha_cung_cap"],
    ["Hành động", "Tính điểm đúng hạn (5 nếu date_done <= scheduled_date) và gọi create trên model Studio x_anh_gia_nha_cung_cap"],
])
delete(P[245])

# ------------------------------------------------------------------ B11
fill(T[30], [
    ["Giá trị mua theo nhà cung cấp", "P2P", "Tổng amount_untaxed đơn mua đã xác nhận, nhóm theo nhà cung cấp", "P1: giảm số lần thiếu NVL"],
    ["Nhập xuất kho theo tháng", "Kho", "Biến động số lượng dịch chuyển kho (stock.move) hoàn tất theo tháng", "P1, P2: kiểm soát lưu chuyển kho"],
    ["Doanh số theo khách hàng", "O2C", "Tổng giá trị đơn bán đã xác nhận theo từng khách hàng", "P2: theo dõi tỷ lệ đơn hàng và tăng trưởng"],
    ["Sản lượng sản xuất theo sản phẩm", "Sản xuất", "Tổng số lượng hoàn tất từ các lệnh sản xuất (mrp.report)", "P3: kiểm soát sản lượng & giá thành"],
])
write(
    P[259],
    "Hướng dẫn sử dụng Dashboard '90S Coffee - Điều hành ERP' (dành cho người dùng cuối): "
    "1) Truy cập app Trang tổng quan (Dashboards), chọn '90S Coffee - Điều hành ERP' ở nhóm BÁN HÀNG. "
    "2) Sử dụng bộ lọc thời gian toàn cục 'Thời gian' ở đầu trang (mặc định Mọi lúc) để lọc đồng thời cả 4 biểu đồ theo tháng/quý/năm. "
    "3) Bấm trực tiếp vào từng cột hoặc thanh trên biểu đồ để xem danh sách chứng từ chi tiết phía sau (PO, phiếu kho, SO, MO). "
    "4) Khi phát hiện nhà cung cấp có giá trị mua cao nhưng điểm đánh giá giảm hoặc sản lượng sản xuất lệch kế hoạch, thông báo ngay cho trưởng bộ phận liên quan.",
)
set_text(P[251], "[Chèn hình: bản in thử PDF mẫu 'Phiếu đề nghị mua hàng 90S' tạo bằng Studio trên P00001 (có logo công ty, bảng order_line, dòng tổng)]")
set_text(P[254], "[Chèn hình: Dashboard '90S Coffee - Điều hành ERP' trong Trang tổng quan, thấy 4 biểu đồ & bộ lọc Thời gian]")

# ------------------------------------------------------------------ B12
fill(T[31], [
    ["Đơn mua vượt ngưỡng chờ duyệt - Báo quản lý", "Purchase Order (purchase.order)", "State is set to: To Approve",
     "[('state','=','to approve'), ('amount_total','>=',10000000)]", "Create Activity + Add Followers", "P1"],
    ["Đơn mua quá hạn nhận hàng - Nhắc mua hàng", "Purchase Order (purchase.order)", "Based on date field: Expected Arrival (+1 ngày)",
     "[('state','=','purchase'), ('receipt_status','!=','full')]", "Create Activity", "P1"],
    ["Hóa đơn NCC đến hạn - Nhắc kế toán", "Journal Entry (account.move)", "Based on date field: Due Date (0 ngày)",
     "[('move_type','=','in_invoice'), ('state','=','posted'), ('payment_state','!=','paid')]", "Create Activity + Send Message", "P1"],
    ["Đơn bán giá trị lớn - Báo kinh doanh và kho", "Sales Order (sale.order)", "State is set to: Sales Order",
     "[('state','=','sale'), ('amount_total','>=',3000000)]", "Add Followers + Send Message", "P2"],
    ["Phiếu kho trễ hạn - Tăng ưu tiên", "Transfer (stock.picking)", "After last update (0 giờ)",
     "[('state','not in',['done','cancel'])]", "Update Record (priority=1) + Create Activity", "P2"],
    ["Lệnh sản xuất hoàn tất - Báo kinh doanh", "Manufacturing Order (mrp.production)", "State is set to: Done",
     "[('state','=','done'), ('product_qty','>',0)]", "Send Message", "P3"],
])
delete(P[265])
cases = [
    ["Đơn mua vượt ngưỡng chờ duyệt - Báo quản lý", "Thỏa điều kiện", "Đơn mua >= 10.000.000 đ ở trạng thái To Approve", "Rule tạo Activity & thêm Follower cho Quản lý mua hàng", "[Chèn ảnh minh chứng]"],
    ["Đơn mua vượt ngưỡng chờ duyệt - Báo quản lý", "Không thỏa điều kiện", "P00001 (2.420.000 đ) & P00004 (3.432.000 đ) < 10.000.000 đ", "Rule không chạy; đơn xác nhận thẳng không qua To Approve", "[Chèn ảnh kiểm chứng]"],
    ["Đơn mua quá hạn nhận hàng - Nhắc mua hàng", "Thỏa điều kiện", "PO đã xác nhận, chưa nhận đủ sau Expected Arrival + 1 ngày (chạy theo cron)", "Rule tự tạo Activity nhắc bộ phận Mua hàng", "[Chèn ảnh minh chứng]"],
    ["Đơn mua quá hạn nhận hàng - Nhắc mua hàng", "Không thỏa điều kiện", "P00001..P00004 đã nhận đủ hàng (receipt_status = full)", "Rule không chạy, không tạo nhắc việc", "[Chèn ảnh kiểm chứng]"],
    ["Hóa đơn NCC đến hạn - Nhắc kế toán", "Thỏa điều kiện", "Bill đã vào sổ, chưa thanh toán, đến hạn Due Date (chạy theo cron)", "Rule tạo Activity & gửi thông báo nhắc Kế toán", "[Chèn ảnh minh chứng]"],
    ["Hóa đơn NCC đến hạn - Nhắc kế toán", "Không thỏa điều kiện", "BILL/2026/12/0001..0005 đã thanh toán (payment_state != not_paid)", "Rule không chạy", "[Chèn ảnh kiểm chứng]"],
    ["Đơn bán giá trị lớn - Báo kinh doanh và kho", "Thỏa điều kiện", "S00005 (Chuỗi Cà Phê Góc Phố, 3.960.000 đ >= 3.000.000 đ) khi Confirm", "Rule đã chạy, ghi log thông báo lên chatter của S00005", "[Chèn ảnh chatter S00005]"],
    ["Đơn bán giá trị lớn - Báo kinh doanh và kho", "Không thỏa điều kiện", "S00004 (Quán Cà Phê Hẻm Xưa, 550.000 đ < 3.000.000 đ) khi Confirm", "Rule không chạy, chatter S00004 chỉ có log xác nhận chuẩn", "[Chèn ảnh chatter S00004]"],
    ["Phiếu kho trễ hạn - Tăng ưu tiên", "Thỏa điều kiện", "Phiếu kho chưa Done/Cancel sau thời gian cron After last update", "Rule nâng Priority = Khẩn cấp (1) & tạo Activity nhắc Kho", "[Chèn ảnh minh chứng]"],
    ["Phiếu kho trễ hạn - Tăng ưu tiên", "Không thỏa điều kiện", "WH/OUT/00004 & WH/OUT/00005 hoàn tất (state = done) trước chu kỳ cron", "Rule không nâng ưu tiên (Priority = 0) & không tạo Activity", "[Chèn ảnh WH/OUT/00005]"],
    ["Lệnh sản xuất hoàn tất - Báo kinh doanh", "Thỏa điều kiện", "WH/MO/00005 (40 gói TP-0005) chuyển sang Hoàn tất (done)", "Rule đã chạy, ghi thông báo 'Lệnh sản xuất đã hoàn tất: WH/MO/00005' lên chatter", "[Chèn ảnh chatter WH/MO/00005]"],
    ["Lệnh sản xuất hoàn tất - Báo kinh doanh", "Không thỏa điều kiện", "Lệnh sản xuất đang ở trạng thái Nháp / Đã xác nhận (chưa Done)", "Rule không chạy, chưa có thông báo hoàn tất", "[Chèn ảnh kiểm chứng]"],
]
fill(T[32], cases)

# ------------------------------------------------------------------ B13
write(
    P[272],
    "Pain point P4: lô rang không đạt chuẩn chỉ bị phát hiện sau khi đã giao cho khách. Đề xuất khác biệt: bật phân hệ Chất lượng (Quality) và thiết lập 2 Điểm kiểm soát chất lượng (Quality Control Points) tại nguồn: "
    "1) QCP00001 'QC Đầu vào - Nhân xanh' kiểm tra Đạt/Không đạt ngay trên Phiếu nhập kho (Receipts) cho nhóm Nguyên vật liệu / Nhân xanh (đã kiểm thử thực tế trên WH/IN/00006 của P00004 -> sinh phiếu QC00001 = Đạt, đạt 100% Quality Rate); "
    "2) QCP00002 'QC Sau Rang - Thành phẩm' kiểm tra Đạt/Không đạt ngay trên Lệnh sản xuất (Manufacturing) cho nhóm Thành phẩm / Cà phê rang xay (đã kiểm thử thực tế trên WH/MO/00005 -> sinh phiếu QC00002 = Đạt trước khi nhập kho). "
    "Điểm khác biệt so với B9–B12: B9–B12 chỉ tự động hóa cảnh báo, nhắc việc và thống kê, còn đề xuất B13 chặn trực tiếp lô nguyên liệu và thành phẩm lỗi trước khi nhập kho hoặc giao cho khách hàng.",
)
fill(T[33], [
    ["Tỷ lệ lô không đạt bị phát hiện sau khi giao", "6%", "1%", "Giả định: kiểm tra tại QCP00001 và QCP00002 chặn được phần lớn lô lỗi trước khi xuất kho"],
    ["Số khiếu nại chất lượng mỗi tháng", "5 vụ", "1 vụ", "Giả định theo số liệu hư cấu của case sau khi áp dụng QC đầu vào và sau rang"],
])

# ------------------------------------------------------------------ phụ lục
script_text = B10_SCRIPT.read_text(encoding="utf-8") if B10_SCRIPT.exists() else ""
write(
    P[281],
    "Mã nguồn script B10 (api_scripts/b10_vendor_rating.py — đọc ODOO_API_KEY từ biến môi trường, không lưu khóa bí mật trong mã nguồn):",
    script_text,
)
delete(P[283])

OUT.parent.mkdir(parents=True, exist_ok=True)
d.save(str(OUT))
print("Saved report:", OUT)
