#!/usr/bin/env python3
"""Tao 2 file Excel bat buoc nop kem bao cao (Muc 6 De_Bai_Nhom.pdf):
  1. deliverables/Nhom01_Import_DuLieuChu.xlsx
     - Sheet 1: 00_DuLieuCu_ChuaLamSach (du lieu he thong cu co loi co y cho muc B2)
     - Cac sheet con lai: toan bo file CSV sach trong master_data/ co External ID
  2. deliverables/Nhom01_ThanhVien.xlsx
     - Thong tin URL database + 4 thanh vien Nhom 01 (MSSV, User Odoo, vai tro, muc tham gia)

Chay: C:\\Users\\XaLach\\AppData\\Local\\Programs\\Python\\Python311\\python.exe deliverables/tools/build_excels.py
"""
import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "master_data"
OUT_DIR = ROOT / "deliverables"

HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
ERR_FILL = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")


def style_sheet(ws, highlight_rows=None):
    highlight_rows = highlight_rows or set()
    for col_idx, col in enumerate(ws.columns, start=1):
        max_len = 0
        col_letter = col[0].column_letter
        for row_idx, cell in enumerate(col, start=1):
            val = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(val))
            if row_idx == 1:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif row_idx in highlight_rows:
                cell.fill = ERR_FILL
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)
    ws.freeze_panes = "A2"


def build_master_data_xlsx():
    wb = Workbook()
    # Sheet 1: 00_DuLieuCu_ChuaLamSach (co loi co y phan tich trong B2)
    ws0 = wb.active
    ws0.title = "00_DuLieuCu_ChuaLamSach"
    legacy_rows = [
        ["Loai", "Ma cu", "Ten doi tuong", "Don vi tinh", "Ma so thue", "Email", "Ghi chu loi (he thong cu)"],
        ["San pham", "CF-ROB-S18", "Nhan xanh Robusta S18", "Kg", "", "", "Loi 1: Ma khong theo quy tac NVL-xxxx; Loi 2: Don vi 'Kg' sai chuan 'kg'"],
        ["San pham", "ROB250", "Ca phe Robusta 250g", "tui", "", "", "Loi 1: Ma thieu tien to TP-xxxx; Loi 2: Don vi 'tui' sai chuan 'Units'"],
        ["San pham", "BTP_ROB", "Nhan rang Robusta", "kilogram", "", "", "Loi 1: Ma khong theo BTP-xxxx; Loi 2: Don vi 'kilogram' khong dong nhat"],
        ["San pham", "NVL01", "Tui ca phe 250g", "cai", "", "", "Loi 1: Thieu dau gach ngang NVL-0006; Loi 2: Don vi 'cai' sai chuan 'Units'"],
        ["Nha cung cap", "NCC1", "Vua Nhan Xanh Pleiku", "", "0312000011", "vua.pleiku@example.com", "Hop le (ban ghi goc)"],
        ["Nha cung cap", "NCC1B", "Vựa Nhân Xanh Pleiku", "", "0312000011", "pleiku.coffee@example.com", "Loi 3: Trung doi tac (cung ten & trung MST 0312000011)"],
        ["Nha cung cap", "NCC4", "Cong ty TNHH Bao Bi A Chau", "", "", "baobi.achau@example.com", "Loi 4: Thieu Ma so thue (Tax ID)"],
        ["Khach hang", "KH1", "Quan Ca Phe Hem Xua", "", "0315000001", "sales@hemxua.example.com", "Hop le (ban ghi goc)"],
        ["Khach hang", "KH1_DUP", "Quán Cà Phê Hẻm Xưa (CN1)", "", "0315000001", "hem.xua@gmail.com", "Loi 3: Trung MST 0315000001; Loi 5: Dung email gmail thay vi *.example.com"],
        ["Khach hang", "KH10", "Khach le - San TMDT", "", "", "sales@santmdt.example.com", "Loi 4: Thieu Ma so thue cho doi tac cong ty"],
    ]
    for r in legacy_rows:
        ws0.append(r)
    style_sheet(ws0, highlight_rows={2, 3, 4, 5, 7, 8, 10, 11})

    # Cac sheet sach tu master_data/*.csv theo thu tu import B2
    csv_sheets = [
        ("01_product_categories", "01_product_categories.csv"),
        ("01b_uom_purchase", "01b_uom_purchase.csv"),
        ("00_contact_tags", "00_contact_tags.csv"),
        ("04_vendors", "04_vendors.csv"),
        ("07_customers", "07_customers.csv"),
        ("05_products", "05_products.csv"),
        ("03_work_centers", "03_work_centers.csv"),
        ("08_bom", "08_bom.csv"),
        ("02_locations", "02_locations.csv"),
        ("10_opening_stock", "10_opening_stock.csv"),
        ("11_reordering_rules", "11_reordering_rules.csv"),
    ]
    for sheet_name, filename in csv_sheets:
        path = DATA_DIR / filename
        if not path.exists():
            continue
        ws = wb.create_sheet(title=sheet_name[:31])
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                ws.append(row)
        style_sheet(ws)

    out_path = OUT_DIR / "Nhom01_Import_DuLieuChu.xlsx"
    wb.save(out_path)
    return out_path


def build_members_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "ThanhVien_Nhom01"

    ws.append(["Thong tin chung", "Gia tri"])
    ws.append(["Ten nhom", "Nhom 01 - Lop IS336.R12"])
    ws.append(["Doanh nghiep (Case study)", "90S Coffee - Cong ty TNHH TMDV Dau tu 90S"])
    ws.append(["URL Database Odoo", "https://edu-uit-erp-90s-coffee.odoo.com"])
    ws.append(["Giang vien huong dan", "Van Duc Son Ha"])
    ws.append([])

    header_row = 7
    ws.append([
        "STT",
        "MSSV",
        "Ho va ten",
        "User Odoo (Email truong cap)",
        "Vai tro / Quyen Odoo",
        "Trach nhiem chinh (Phan nhom & Demo)",
        "Muc tham gia",
    ])
    members = [
        [1, "24521222", "Lê Phong Nhã", "24521222@gm.uit.edu.vn",
         "Admin / Sales Administrator / Accounting Administrator",
         "Nhom truong; Cau hinh A1, A6-A10; Quy trinh Ban hang O2C (B4); B1, Tom tat, B7, Rà soát A10; Demo canh 1, 4, 7", "A"],
        [2, "24520037", "Châu Gia An", "24520037@gm.uit.edu.vn",
         "Purchase Administrator / Accounting Invoicing",
         "Quy trinh Mua hang P2P (B3); Document Layout; Tich hop n8n & Telegram (B9); Demo canh 3, 9", "A"],
        [3, "24520064", "Nguyễn Phước An", "24520064@gm.uit.edu.vn",
         "Inventory Administrator",
         "Du lieu chu & chuyen doi du lieu (B2); Chuoi lien thong & but toan (B6); Studio & Script JSON-2 (B10); Demo canh 2, 6, 10", "A"],
        [4, "24521818", "Nguyễn Vân Thụy Trang", "24521818@gm.uit.edu.vn",
         "Manufacturing Administrator",
         "Quy trinh San xuat (B5); API Postman (B8); Mau in & Dashboard (B11); Automation Rules (B12) & De xuat Quality (B13); Demo canh 5, 8, 11", "A"],
    ]
    for m in members:
        ws.append(m)

    for col_idx, col in enumerate(ws.columns, start=1):
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 55)
    for r_idx in (1, header_row):
        for cell in ws[r_idx]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")

    out_path = OUT_DIR / "Nhom01_ThanhVien.xlsx"
    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = build_master_data_xlsx()
    p2 = build_members_xlsx()
    print("Generated:", p1.name, "and", p2.name)
