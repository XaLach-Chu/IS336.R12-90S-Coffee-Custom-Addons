#!/usr/bin/env python3
"""Import toàn bộ master_data/*.csv vào Odoo 20 qua JSON-2 API.

Dùng đúng hàm `load` mà nút Import trên giao diện gọi, nên CSV giữ nguyên định dạng.

Cách dùng (PowerShell):
    $env:ODOO_API_KEY = "<key>"         # key KHÔNG ghi vào file / chat / git
    python api_scripts/import_python api_scripts/import_all.py --apply --onlyall.py                 # chạy thử: kiểm tra file + kết nối, KHÔNG ghi gì
    python api_scripts/import_all.py --apply         # ghi thật
     05_products.csv 06_pricelists.csv
    python api_scripts/import_all.py --apply --force # chạy lại cả file đã đánh dấu hoàn tất

Mỗi file được nạp bằng MỘT lệnh `load`: nếu có lỗi dữ liệu thì Odoo không tạo gì của file đó.
"""
import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://edu-uit-erp-90s-coffee.odoo.com"
DATABASE = "edu-uit-erp-90s-coffee"
DATA_DIR = Path(__file__).resolve().parent.parent / "master_data"
STATE_FILE = Path(__file__).resolve().parent / ".import_state.json"

# Mỗi bước: file, model, {tiêu đề cột CSV: field kỹ thuật},
# key = (field kỹ thuật dùng để bỏ qua bản ghi đã tồn tại) hoặc None, extra = cột cố định
STEPS = [
    {"file": "company.csv", "model": "res.company", "key": None,
     "fixed_id": "base.main_company",
     "map": {"Company Name": "name", "Street": "street", "City": "city",
             "Country": "country_id", "Phone": "phone", "Email": "email",
             "Website": "website", "Tax ID": "vat", "Currency": "currency_id"}},
    {"file": "00_contact_tags.csv", "model": "res.partner.category", "key": "name",
     "map": {"Tag Name": "name"}},
    {"file": "01_product_categories.csv", "model": "product.category", "key": "name",
     "xmlid": True, "sequential": True,  # nhóm con tham chiếu nhóm cha vừa tạo -> nạp từng bản ghi một
     "map": {"External ID": "id", "Name": "name", "Parent Category": "parent_id"}},
    {"file": "01b_uom_purchase.csv", "model": "uom.uom", "key": "name", "xmlid": True,
     "map": {"External ID": "id", "Name": "name", "Reference Unit": "relative_uom_id",
             "Contains": "relative_factor"}},
    {"file": "02_locations.csv", "model": "stock.location", "key": "name",
     "map": {"Location Name": "name", "Parent Location": "location_id",
             "Location Type": "usage"}},
    {"file": "03_work_centers.csv", "model": "mrp.workcenter", "key": "name",
     "map": {"Work Center": "name", "Code": "code",
             "Time Efficiency": "time_efficiency", "Cost per hour": "costs_hour"}},
    {"file": "04_vendors.csv", "model": "res.partner", "key": "name", "xmlid": True,
     "map": {"External ID": "id", "Vendor Payment Terms": "property_supplier_payment_term_id", "Name": "name", "Is a Company": "is_company", "Street": "street",
             "City": "city", "Country": "country_id", "Phone": "phone",
             "Email": "email", "Tax ID": "vat", "Tags": "category_id"}},
    {"file": "05_products.csv", "model": "product.template", "key": "name", "xmlid": True,
     "prep": ["routes"], "clear": ["seller_ids"],
     "map": {"External ID": "id", "Tracking Method": "tracking", "Control Policy": "purchase_method",
             "Routes": "route_ids", "Vendors/Unit": "seller_ids/uom_id",
             "Vendors/Lead Time": "seller_ids/delay", "Name": "name", "Internal Reference": "default_code", "Product Type": "type",
             "Track Inventory": "is_storable", "Product Category": "categ_id",
             "Unit of Measure": "uom_id", "Sales Price": "list_price", "Cost": "standard_price",
             "Can be Sold": "sale_ok", "Can be Purchased": "purchase_ok",
             "Vendors/Vendor": "seller_ids/partner_id", "Vendors/Price": "seller_ids/price"}},
    {"file": "06_pricelists.csv", "model": "product.pricelist", "key": "name",
     "map": {"Pricelist Name": "name", "Price Rules/Apply On": "item_ids/applied_on",
             "Price Rules/Product Category": "item_ids/categ_id",
             "Price Rules/Product": "item_ids/product_tmpl_id",
             "Price Rules/Min. Quantity": "item_ids/min_quantity",
             "Price Rules/Compute Price": "item_ids/compute_price",
             "Price Rules/Fixed Price": "item_ids/fixed_price",
             "Price Rules/Price Discount": "item_ids/price_discount"}},
    {"file": "07_customers.csv", "model": "res.partner", "key": "name", "xmlid": True,
     "map": {"External ID": "id", "Customer Payment Terms": "property_payment_term_id", "Name": "name", "Is a Company": "is_company", "Street": "street",
             "City": "city", "Country": "country_id", "Phone": "phone",
             "Email": "email", "Tax ID": "vat", "Tags": "category_id"}},
    {"file": "08_bom.csv", "model": "mrp.bom", "key": "code",
     "replace": True,  # dòng con (thành phần, công đoạn) không cập nhật được tại chỗ -> xóa BoM cũ rồi nạp lại
     "map": {"External ID": "id", "Reference": "code", "Product": "product_tmpl_id", "BoM Type": "type",
             "Quantity": "product_qty", "Unit of Measure": "uom_id",
             "BoM Lines/Component": "bom_line_ids/product_id",
             "BoM Lines/Quantity": "bom_line_ids/product_qty",
             "Operations/Operation": "operation_ids/name",
             "Operations/Work Center": "operation_ids/workcenter_id",
             "Operations/Manual Duration": "operation_ids/time_cycle_manual"}},
    {"file": "10_opening_stock.csv", "model": "stock.quant", "key": None,
     "context": {"inventory_mode": True}, "apply_inventory": True,
     "map": {"Location": "location_id", "Product": "product_id",
             "Counted Quantity": "inventory_quantity"}},
    {"file": "11_reordering_rules.csv", "model": "stock.warehouse.orderpoint", "key": None,
     "map": {"Product": "product_id", "Location": "location_id",
             "Min Quantity": "product_min_qty", "Max Quantity": "product_max_qty"}},
]


class OdooError(Exception):
    pass


def call(api_key, model, method, body):
    # Ép ngữ cảnh tiếng Anh: CSV dùng tên "All", "Goods", "Units", "Buy"... nên phải khớp
    # với tên gốc, không phải bản dịch vi_VN của database.
    body = {**body, "context": {**body.get("context", {}), "lang": "en_US"}}
    req = urllib.request.Request(
        f"{BASE_URL}/json/2/{model}/{method}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8",
                 "Authorization": f"Bearer {api_key}",
                 "X-Odoo-Database": DATABASE},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8")).get("message", "")
        except Exception:
            detail = ""
        raise OdooError(f"HTTP {e.code} {model}.{method}: {detail}") from None


def read_csv(step):
    path = DATA_DIR / step["file"]
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def validate(step):
    """Kiểm tra offline: file tồn tại và mọi tiêu đề cột đều có field tương ứng."""
    path = DATA_DIR / step["file"]
    if not path.exists():
        return [f"thiếu file {path}"]
    header, rows = read_csv(step)
    problems = [f"cột '{h}' chưa có ánh xạ" for h in header if h not in step["map"]]
    problems += [f"dòng {i + 2}: {len(r)} cột, tiêu đề có {len(header)}"
                 for i, r in enumerate(rows) if len(r) != len(header)]
    return problems


def split_records(rows):
    """Một bản ghi bắt đầu ở dòng có cột đầu không rỗng; các dòng rỗng cột đầu là dòng con."""
    groups = []
    for r in rows:
        if r and r[0].strip():
            groups.append([r])
        elif groups:
            groups[-1].append(r)
    return groups


def ensure_names(api_key, model, names):
    for name in sorted({n for n in names if n}):
        found = call(api_key, model, "search", {"domain": [["name", "=", name]], "limit": 1})
        if not found:
            call(api_key, model, "create", {"vals_list": [{"name": name}]})
            print(f"    + tạo {model}: {name}")


def prepare(api_key, step, header, rows, key, key_idx):
    """Chuẩn bị trước khi nạp: gắn External ID cho bản ghi đã có, xóa dòng con cũ, bật route."""
    groups = split_records(rows)
    if "routes" in step.get("prep", []):  # Odoo 20: Buy/Manufacture mặc định không cho gán lên sản phẩm
        rids = call(api_key, "stock.route", "search", {"domain": [["name", "in", ["Buy", "Manufacture"]]]})
        call(api_key, "stock.route", "write", {"ids": rids, "vals": {"product_selectable": True}})
    found = {}
    for g in groups:
        ids = call(api_key, step["model"], "search",
                   {"domain": [[key, "=", g[0][key_idx]]], "context": {"active_test": False}})
        if ids:
            found[g[0][0]] = ids[0]
    if step.get("replace") and found:
        call(api_key, step["model"], "unlink", {"ids": list(found.values())})
        print(f"    - xóa {len(found)} bản ghi cũ của {step['model']} để nạp lại")
        return
    for xid, rid in found.items():
        if "." in xid:
            continue
        have = call(api_key, "ir.model.data", "search_count",
                    {"domain": [["module", "=", "__import__"], ["name", "=", xid]]})
        if not have:
            call(api_key, "ir.model.data", "create",
                 {"vals_list": [{"module": "__import__", "name": xid, "model": step["model"], "res_id": rid}]})
    for fld in step.get("clear", []):
        if found:
            call(api_key, step["model"], "write",
                 {"ids": list(found.values()), "vals": {fld: [[5, 0, 0]]}})


def run_step(api_key, step, state, force):
    name = step["file"]
    if state.get(name) and not force:
        print(f"[bỏ qua] {name}: đã hoàn tất trước đó (dùng --force để chạy lại)")
        return
    header, rows = read_csv(step)
    key = step["key"]
    key_label = next((h for h, f in step["map"].items() if f == key), None)
    key_idx = header.index(key_label) if key_label else None

    if step.get("xmlid") or step.get("replace"):
        prepare(api_key, step, header, rows, key, key_idx)

    for col, model in step.get("ensure", {}).items():
        ensure_names(api_key, model, [r[header.index(col)] for r in rows])

    groups = split_records(rows)
    kept, skipped = [], 0
    for g in groups:
        if key_idx is not None and not force and not step.get("xmlid") and not step.get("replace"):
            exists = call(api_key, step["model"], "search_count",
                          {"domain": [[key, "=", g[0][key_idx]]]})
            if exists:
                skipped += 1
                continue
        kept.append(g)
    if not kept:
        print(f"[bỏ qua] {name}: {skipped} bản ghi đều đã tồn tại")
        state[name] = True
        return

    fields = [step["map"][h] for h in header]
    data = [r for g in kept for r in g]
    if step.get("fixed_id"):  # cập nhật bản ghi có sẵn (công ty chính)
        fields = ["id"] + fields
        data = [[step["fixed_id"]] + data[0]]
    if step.get("sequential"):
        batches = kept  # mỗi bản ghi một lần load, theo đúng thứ tự trong file
    else:
        batches = [data]
    ids = []
    for batch in batches:
        body = {"fields": fields, "data": batch}
        if step.get("context"):
            body["context"] = step["context"]
        result = call(api_key, step["model"], "load", body)
        errors = [m for m in result.get("messages", []) if m.get("type") == "error"]
        if errors or not result.get("ids"):
            print(f"[LỖI] {name}: " + ("dừng ở bản ghi lỗi, các bản ghi trước đó đã tạo"
                                        if ids else "không tạo gì cả"))
            for m in result.get("messages", [])[:15]:
                print(f"    dòng {m.get('rows', {}).get('from', '?') + 2 if isinstance(m.get('rows'), dict) else '?'}: "
                      f"{m.get('field', '')} - {m.get('message', '')}")
            sys.exit(1)
        ids += result["ids"]
    result = {"ids": ids}

    if step.get("apply_inventory"):
        call(api_key, step["model"], "action_apply_inventory",
             {"ids": result["ids"], "context": step["context"]})
    print(f"[ok] {name}: tạo/cập nhật {len(result['ids'])} bản ghi"
          + (f", bỏ qua {skipped} đã có" if skipped else ""))
    state[name] = True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="ghi dữ liệu thật (mặc định: chạy thử)")
    ap.add_argument("--only", nargs="+", metavar="FILE", help="chỉ chạy các file này")
    ap.add_argument("--force", action="store_true", help="chạy lại cả file đã hoàn tất / bản ghi đã có")
    args = ap.parse_args()

    steps = [s for s in STEPS if not args.only or s["file"] in args.only]
    if args.only and len(steps) != len(args.only):
        sys.exit("Tên file trong --only không khớp: " + ", ".join(args.only))

    bad = False
    for s in steps:
        problems = validate(s)
        status = "OK" if not problems else "CÓ VẤN ĐỀ"
        print(f"{s['file']:28} -> {s['model']:28} {status}")
        for p in problems:
            print(f"    - {p}")
            bad = True
    if bad:
        sys.exit("Sửa các vấn đề trên trước khi chạy.")

    api_key = os.environ.get("ODOO_API_KEY", "").strip()
    if not api_key:
        if args.apply:
            sys.exit("Chưa đặt biến môi trường ODOO_API_KEY.")
        print("\nChưa có ODOO_API_KEY nên chỉ kiểm tra file, chưa kiểm tra kết nối.")
        return
    count = call(api_key, "res.users", "search_count", {"domain": []})
    print(f"\nKết nối Odoo OK ({count} user trong database {DATABASE}).")
    if not args.apply:
        print("Chạy thử xong, chưa ghi gì. Thêm --apply để import thật.")
        return

    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    try:
        for s in steps:
            run_step(api_key, s, state, args.force)
    except OdooError as e:
        print(f"[LỖI API] {e}")
        sys.exit(1)
    finally:
        STATE_FILE.write_text(json.dumps(state, indent=1))


if __name__ == "__main__":
    main()
