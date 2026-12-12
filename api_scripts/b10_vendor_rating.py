#!/usr/bin/env python3
"""B10 - Tu dong danh gia nha cung cap sau moi lan nhan hang (Odoo 20 JSON-2 API).

Doc cac phieu nhap kho da hoan tat (`stock.picking`, `picking_type_code='incoming'`,
`state='done'`) co gan don mua (`purchase_id`), tinh diem dung han dua tren
`date_done` so voi `scheduled_date`, va tao ban ghi vao model Studio `x_anh_gia_nha_cung_cap`
neu don mua do chua duoc danh gia.

Cach chay (PowerShell):
    $env:ODOO_API_KEY = "<API_KEY_CUA_BAN>"
    python api_scripts/b10_vendor_rating.py           # Che do xem truoc (khong ghi)
    python api_scripts/b10_vendor_rating.py --apply   # Ghi ban ghi danh gia len Odoo
"""
import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = "https://edu-uit-erp-90s-coffee.odoo.com"
DATABASE = "edu-uit-erp-90s-coffee"
STUDIO_MODEL = "x_anh_gia_nha_cung_cap"


def call_json2(model: str, method: str, payload: dict, api_key: str):
    url = f"{BASE_URL}/json/2/{model}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"bearer {api_key}",
            "Content-Type": "application/json",
            "X-Odoo-Database": DATABASE,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} on {model}/{method}: {body}") from e


def compute_on_time_score(date_done: str, scheduled_date: str) -> tuple[int, str]:
    if not date_done or not scheduled_date:
        return 4, "Khong du du lieu ngay du kien de so sanh; mac dinh 4/5."
    dt_done = datetime.datetime.fromisoformat(date_done.replace("Z", "+00:00"))
    dt_sched = datetime.datetime.fromisoformat(scheduled_date.replace("Z", "+00:00"))
    delay_days = (dt_done - dt_sched).total_seconds() / 86400.0
    if delay_days <= 0:
        return 5, f"Giao dung han ({dt_done.date()} <= {dt_sched.date()})."
    if delay_days <= 1:
        return 4, f"Tre nhe {delay_days:.1f} ngay so voi du kien."
    if delay_days <= 3:
        return 3, f"Tre {delay_days:.1f} ngay so voi du kien."
    return 2, f"Tre nhieu ({delay_days:.1f} ngay) so voi du kien."


def main():
    parser = argparse.ArgumentParser(description="Tu dong danh gia nha cung cap qua Odoo JSON-2 API.")
    parser.add_argument("--apply", action="store_true", help="Ghi ban ghi danh gia len Odoo (mac dinh chi dry-run).")
    parser.add_argument("--quality-score", type=int, default=5, help="Diem chat luong mac dinh (1-5).")
    args = parser.parse_args()

    api_key = os.environ.get("ODOO_API_KEY", "").strip()
    if not api_key:
        print("LOI: Chua dat bien moi truong ODOO_API_KEY.", file=sys.stderr)
        return 1

    # 1. Lay danh sach cac phieu nhap kho da hoan tat co gan PO
    pickings = call_json2(
        "stock.picking",
        "search_read",
        {
            "domain": [
                ["picking_type_code", "=", "incoming"],
                ["state", "=", "done"],
                ["purchase_id", "!=", False],
            ],
            "fields": ["name", "partner_id", "purchase_id", "scheduled_date", "date_done"],
            "order": "id asc",
        },
        api_key,
    )

    # 2. Lay cac don mua da duoc danh gia trong model Studio de tranh tao trung
    existing = call_json2(
        STUDIO_MODEL,
        "search_read",
        {
            "domain": [],
            "fields": ["x_studio_purchase_order_id"],
        },
        api_key,
    )
    rated_po_ids = {
        r["x_studio_purchase_order_id"][0]
        for r in existing
        if r.get("x_studio_purchase_order_id")
    }

    created = 0
    for pk in pickings:
        po = pk.get("purchase_id")
        partner = pk.get("partner_id")
        if not po or not partner:
            continue
        po_id, po_name = po[0], po[1]
        partner_id, partner_name = partner[0], partner[1]
        if po_id in rated_po_ids:
            print(f"[BO QUA] {po_name} ({pk['name']}) da co ban ghi danh gia.")
            continue

        score, note = compute_on_time_score(pk.get("date_done"), pk.get("scheduled_date"))
        eval_date = (pk.get("date_done") or "")[:10] or datetime.date.today().isoformat()
        vals = {
            "x_name": f"Đánh giá {partner_name} - {po_name}",
            "x_studio_partner_id": partner_id,
            "x_studio_purchase_order_id": po_id,
            "x_studio_ngay_danh_gia": eval_date,
            "x_studio_diem_dung_han": score,
            "x_studio_diem_chat_luong": max(1, min(5, args.quality_score)),
            "x_studio_ghi_chu": f"[{pk['name']}] {note}",
        }
        if args.apply:
            new_ids = call_json2(STUDIO_MODEL, "create", {"vals_list": [vals]}, api_key)
            print(f"[DA TAO] ID={new_ids} -> {vals['x_name']} (Dung han: {score}/5)")
            rated_po_ids.add(po_id)
            created += 1
        else:
            print(f"[DRY-RUN] Se tao -> {vals}")
            rated_po_ids.add(po_id)

    print(f"Hoan tat. Tong phieu nhap kiem tra: {len(pickings)}; da tao moi: {created}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
