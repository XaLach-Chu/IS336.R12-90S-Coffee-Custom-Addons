#!/usr/bin/env python3
"""Sinh 3 file BPMN 2.0 (kèm diagram interchange) và ảnh PNG cho đồ án ERP Nhóm 01.

Chạy:  python deliverables/tools/build_bpmn.py
Kết quả: deliverables/bpmn/Nhom01_QuyTrinh_{P2P,O2C,SanXuat}.bpmn + .png

PNG chỉ là bản xem nhanh dựng từ cùng tọa độ. Ảnh đưa vào báo cáo (tiêu chí B3a/B4a/B5a)
nên xuất lại từ Camunda Modeler: File > Export As > PNG.
"""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "bpmn"

# ---- kích thước ----
COL_W, LANE_H = 190, 140
TASK_W, TASK_H = 150, 76
EV, GW = 36, 50
X0 = 30 + 30            # nhãn pool + nhãn lane
POOL_GAP = 70


class Node:
    def __init__(self, nid, kind, name, lane, col, msg=False):
        self.id, self.kind, self.name, self.lane, self.col, self.msg = nid, kind, name, lane, col, msg
        self.x = self.y = self.w = self.h = 0
        self.inc, self.out = [], []
        self.lab = 'below'

    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2


class Pool:
    def __init__(self, pid, name, lanes):
        self.id, self.name, self.lanes = pid, name, lanes   # lanes: list[(laneId, laneName)]
        self.nodes, self.y, self.w = [], 0, 0

    def add(self, nid, kind, name, lane, col, msg=False):
        n = Node(nid, kind, name, lane, col, msg); self.nodes.append(n); return n


class Diagram:
    def __init__(self, key, title):
        self.key, self.title = key, title
        self.pools, self.flows, self.msgs = [], [], []   # flows: (id, src, dst, name)
        self.mode = {}

    def pool(self, *a):
        p = Pool(*a); self.pools.append(p); return p

    def flow(self, src, dst, name="", mode=None):
        self.flows.append((f"Flow_{src.id}_{dst.id}", src, dst, name))
        if mode: self.mode[self.flows[-1][0]] = mode
        src.out.append(self.flows[-1][0]); dst.inc.append(self.flows[-1][0])

    def msg(self, src, dst, name="", sdx=0, ddx=0):
        self.msgs.append((f"Msg_{src.id}_{dst.id}", src, dst, name, sdx, ddx))

    # ---------- layout ----------
    def layout(self):
        y = 20
        for p in self.pools:
            p.y = y
            maxcol = max(n.col for n in p.nodes)
            p.w = X0 + (maxcol + 1) * COL_W + 20
            for n in p.nodes:
                n.w, n.h = {"task": (TASK_W, TASK_H), "gw": (GW, GW)}.get(n.kind, (EV, EV))
                li = [l[0] for l in p.lanes].index(n.lane)
                n.x = X0 + n.col * COL_W + (COL_W - n.w) / 2
                n.y = p.y + li * LANE_H + (LANE_H - n.h) / 2
            y += len(p.lanes) * LANE_H + POOL_GAP
        self.width = max(p.w for p in self.pools) + 20
        self.height = y - POOL_GAP + 20
        for p in self.pools:
            p.w = self.width - 20 - 0

    def route(self, f):
        _, s, d, _ = f
        if abs(s.cy - d.cy) < 1:
            return [(s.x + s.w, s.cy), (d.x, d.cy)]
        if self.mode.get(f[0]) == "h":
            mx = d.x - 32
            return [(s.x + s.w, s.cy), (mx, s.cy), (mx, d.cy), (d.x, d.cy)]
        if abs(s.cx - d.cx) < 1:                  # cùng cột: đi thẳng dọc
            return [(s.cx, s.y + s.h if d.cy > s.cy else s.y), (d.cx, d.y if d.cy > s.cy else d.y + d.h)]
        if s.kind == "gw" and d.col > s.col:      # rẽ nhánh: ra đỉnh/đáy cổng rồi đi ngang
            sy = s.y if d.cy < s.cy else s.y + s.h
            return [(s.cx, sy), (s.cx, d.cy), (d.x, d.cy)]
        if d.kind == "gw" and s.col < d.col:      # nhập nhánh: đi ngang rồi vào đỉnh/đáy cổng
            dy = d.y if s.cy < d.cy else d.y + d.h
            return [(s.x + s.w, s.cy), (d.cx, s.cy), (d.cx, dy)]
        mx = d.x - 32
        return [(s.x + s.w, s.cy), (mx, s.cy), (mx, d.cy), (d.x, d.cy)]

    def route_msg(self, m):
        _, s, d, _, sdx, ddx = m
        sx, dx_ = s.cx + sdx, d.cx + ddx
        down = d.cy > s.cy
        sy = s.y + s.h if down else s.y
        dy = d.y if down else d.y + d.h
        # đi dọc qua khoảng trống giữa hai pool
        gap = (sy + dy) / 2
        # nếu hai pool kề nhau thì gap nằm ở POOL_GAP; tìm khoảng trống thực
        for a, b in zip(self.pools, self.pools[1:]):
            top_end = a.y + len(a.lanes) * LANE_H
            if min(sy, dy) <= top_end <= max(sy, dy):
                gap = top_end + POOL_GAP / 2
        if abs(sx - dx_) < 1:
            return [(sx, sy), (dx_, dy)]
        return [(sx, sy), (sx, gap), (dx_, gap), (dx_, dy)]

    # ---------- XML ----------
    def to_xml(self):
        self.layout()
        o = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
             'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
             'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
             'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
             f'id="Definitions_{self.key}" targetNamespace="http://bpmn.io/schema/bpmn" '
             'exporter="Camunda Modeler" exporterVersion="5.0.0">',
             f'  <bpmn:collaboration id="Collab_{self.key}">']
        for p in self.pools:
            o.append(f'    <bpmn:participant id="{p.id}" name={quoteattr(p.name)} processRef="Proc_{p.id}" />')
        for mid, s, d, name, _a, _b in self.msgs:
            n = f" name={quoteattr(name)}" if name else ""
            o.append(f'    <bpmn:messageFlow id="{mid}"{n} sourceRef="{s.id}" targetRef="{d.id}" />')
        o.append('  </bpmn:collaboration>')
        for p in self.pools:
            o.append(f'  <bpmn:process id="Proc_{p.id}" isExecutable="false">')
            if len(p.lanes) > 1:
                o.append('    <bpmn:laneSet id="LaneSet_%s">' % p.id)
                for lid, lname in p.lanes:
                    o.append(f'      <bpmn:lane id="{lid}" name={quoteattr(lname)}>')
                    for n in p.nodes:
                        if n.lane == lid:
                            o.append(f'        <bpmn:flowNodeRef>{n.id}</bpmn:flowNodeRef>')
                    o.append('      </bpmn:lane>')
                o.append('    </bpmn:laneSet>')
            for n in p.nodes:
                tag = {"task": "bpmn:task", "gw": "bpmn:exclusiveGateway",
                       "start": "bpmn:startEvent", "end": "bpmn:endEvent"}[n.kind]
                nm = f" name={quoteattr(n.name)}" if n.name else ""
                o.append(f'    <{tag} id="{n.id}"{nm}>')
                for i in n.inc: o.append(f'      <bpmn:incoming>{i}</bpmn:incoming>')
                for i in n.out: o.append(f'      <bpmn:outgoing>{i}</bpmn:outgoing>')
                if n.msg: o.append(f'      <bpmn:messageEventDefinition id="MsgDef_{n.id}" />')
                o.append(f'    </{tag}>')
            for fid, s, d, name in self.flows:
                if s in p.nodes:
                    nm = f" name={quoteattr(name)}" if name else ""
                    o.append(f'    <bpmn:sequenceFlow id="{fid}"{nm} sourceRef="{s.id}" targetRef="{d.id}" />')
            o.append('  </bpmn:process>')
        o.append(f'  <bpmndi:BPMNDiagram id="Diagram_{self.key}">')
        o.append(f'    <bpmndi:BPMNPlane id="Plane_{self.key}" bpmnElement="Collab_{self.key}">')
        for p in self.pools:
            h = len(p.lanes) * LANE_H
            o.append(f'      <bpmndi:BPMNShape id="Shape_{p.id}" bpmnElement="{p.id}" isHorizontal="true">')
            o.append(f'        <dc:Bounds x="30" y="{p.y}" width="{p.w - 30}" height="{h}" />')
            o.append('      </bpmndi:BPMNShape>')
            if len(p.lanes) > 1:
                for i, (lid, _) in enumerate(p.lanes):
                    o.append(f'      <bpmndi:BPMNShape id="Shape_{lid}" bpmnElement="{lid}" isHorizontal="true">')
                    o.append(f'        <dc:Bounds x="60" y="{p.y + i * LANE_H}" width="{p.w - 60}" height="{LANE_H}" />')
                    o.append('      </bpmndi:BPMNShape>')
            for n in p.nodes:
                ex = ' isMarkerVisible="true"' if n.kind == "gw" else ""
                o.append(f'      <bpmndi:BPMNShape id="Shape_{n.id}" bpmnElement="{n.id}"{ex}>')
                o.append(f'        <dc:Bounds x="{n.x:.0f}" y="{n.y:.0f}" width="{n.w}" height="{n.h}" />')
                if n.kind in ("gw", "start", "end") and n.name:
                    o.append('        <bpmndi:BPMNLabel>')
                    lw = 130
                    ly_ = n.y - 44 if n.lab == "above" else n.y + n.h + 4
                    o.append(f'          <dc:Bounds x="{n.cx - lw / 2:.0f}" y="{ly_:.0f}" width="{lw}" height="40" />')
                    o.append('        </bpmndi:BPMNLabel>')
                o.append('      </bpmndi:BPMNShape>')
        for f in self.flows:
            o.append(f'      <bpmndi:BPMNEdge id="Edge_{f[0]}" bpmnElement="{f[0]}">')
            for x, y in self.route(f): o.append(f'        <di:waypoint x="{x:.0f}" y="{y:.0f}" />')
            o.append('      </bpmndi:BPMNEdge>')
        for m in self.msgs:
            o.append(f'      <bpmndi:BPMNEdge id="Edge_{m[0]}" bpmnElement="{m[0]}">')
            for x, y in self.route_msg(m): o.append(f'        <di:waypoint x="{x:.0f}" y="{y:.0f}" />')
            o.append('      </bpmndi:BPMNEdge>')
        o += ['    </bpmndi:BPMNPlane>', '  </bpmndi:BPMNDiagram>', '</bpmn:definitions>']
        return "\n".join(o)

    # ---------- PNG ----------
    def to_png(self, path):
        S = 2
        img = Image.new("RGB", (int(self.width * S), int(self.height * S)), "white")
        g = ImageDraw.Draw(img)
        fnt = lambda sz, b=False: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf" if b else r"C:\Windows\Fonts\arial.ttf", int(sz * S))
        f_s, f_b = fnt(11), fnt(12, True)
        P = lambda pts: [(x * S, y * S) for x, y in pts]

        def wrap(text, font, width):
            words, lines, cur = text.split(), [], ""
            for w in words:
                t = (cur + " " + w).strip()
                if g.textlength(t, font=font) <= width * S: cur = t
                else: lines.append(cur); cur = w
            if cur: lines.append(cur)
            return lines

        def center_text(cx, cy, text, font, width, fill="black"):
            lines = wrap(text, font, width); lh = font.size * 1.2
            y = cy * S - lh * len(lines) / 2
            for ln in lines:
                g.text((cx * S - g.textlength(ln, font=font) / 2, y), ln, font=font, fill=fill); y += lh

        for p in self.pools:
            h = len(p.lanes) * LANE_H
            g.rectangle([30 * S, p.y * S, (p.w) * S, (p.y + h) * S], outline="black", width=2)
            g.rectangle([30 * S, p.y * S, 60 * S, (p.y + h) * S], outline="black", width=2)
            tmp = Image.new("RGBA", (int(h * S), 30 * S), (255, 255, 255, 0)); td = ImageDraw.Draw(tmp)
            tw = td.textlength(p.name, font=f_b)
            td.text(((h * S - tw) / 2, 4 * S), p.name, font=f_b, fill="black")
            img.paste(tmp.rotate(90, expand=True), (30 * S, int(p.y * S)), tmp.rotate(90, expand=True))
            for i, (lid, lname) in enumerate(p.lanes):
                ly = p.y + i * LANE_H
                if len(p.lanes) > 1:
                    g.rectangle([60 * S, ly * S, p.w * S, (ly + LANE_H) * S], outline="black", width=1)
                    t2 = Image.new("RGBA", (LANE_H * S, 30 * S), (255, 255, 255, 0)); d2 = ImageDraw.Draw(t2)
                    lw_ = d2.textlength(lname, font=f_s)
                    d2.text(((LANE_H * S - lw_) / 2, 8 * S), lname, font=f_s, fill="black")
                    r = t2.rotate(90, expand=True); img.paste(r, (60 * S, int(ly * S)), r)
        # luồng
        for f in self.flows:
            pts = self.route(f); g.line(P(pts), fill="black", width=2)
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            ux, uy = (x2 - x1), (y2 - y1); L = max((ux ** 2 + uy ** 2) ** .5, 1); ux, uy = ux / L, uy / L
            g.polygon(P([(x2, y2), (x2 - 9 * ux - 4 * uy, y2 - 9 * uy + 4 * ux), (x2 - 9 * ux + 4 * uy, y2 - 9 * uy - 4 * ux)]), fill="black")
            if f[3]:
                a, b = pts[0], pts[1]
                if abs(a[0] - b[0]) < 1:
                    g.text((a[0] * S + 6 * S, (a[1] + (6 if b[1] > a[1] else -20)) * S), f[3], font=f_s, fill="#b00000")
                else:
                    g.text(((a[0] + b[0]) / 2 * S, (a[1] - 16) * S), f[3], font=f_s, fill="#b00000")
        for m in self.msgs:
            pts = self.route_msg(m)
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                n = max(int(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5 // 8), 1)
                for k in range(0, n, 2):
                    g.line([((x1 + (x2 - x1) * k / n) * S, (y1 + (y2 - y1) * k / n) * S),
                            ((x1 + (x2 - x1) * min(k + 1, n) / n) * S, (y1 + (y2 - y1) * min(k + 1, n) / n) * S)], fill="#1f4e9c", width=2)
            x2, y2 = pts[-1]; x1, y1 = pts[-2]
            uy = 1 if y2 > y1 else -1
            g.polygon(P([(x2, y2), (x2 - 4, y2 - 9 * uy), (x2 + 4, y2 - 9 * uy)]), outline="#1f4e9c", fill="white")
        # nút
        for p in self.pools:
            for n in p.nodes:
                if n.kind == "task":
                    g.rounded_rectangle([n.x * S, n.y * S, (n.x + n.w) * S, (n.y + n.h) * S], radius=8 * S, outline="black", fill="#fffbe6", width=2)
                    center_text(n.cx, n.cy, n.name, f_s, n.w - 10)
                elif n.kind == "gw":
                    g.polygon(P([(n.cx, n.y), (n.x + n.w, n.cy), (n.cx, n.y + n.h), (n.x, n.cy)]), outline="black", fill="#fffbe6")
                    g.line(P([(n.cx - 8, n.cy - 8), (n.cx + 8, n.cy + 8)]), fill="black", width=3)
                    g.line(P([(n.cx - 8, n.cy + 8), (n.cx + 8, n.cy - 8)]), fill="black", width=3)
                    if n.name: center_text(n.cx, n.y - 22 if n.lab == "above" else n.y + n.h + 22, n.name, f_s, 130)
                else:
                    g.ellipse([n.x * S, n.y * S, (n.x + n.w) * S, (n.y + n.h) * S], outline="black", fill="#e8f5e9" if n.kind == "start" else "#fdecea", width=4 if n.kind == "end" else 2)
                    if n.msg:
                        g.rectangle([(n.cx - 8) * S, (n.cy - 5) * S, (n.cx + 8) * S, (n.cy + 5) * S], outline="black", width=2)
                        g.line(P([(n.cx - 8, n.cy - 5), (n.cx, n.cy + 1), (n.cx + 8, n.cy - 5)]), fill="black", width=2)
                    if n.name: center_text(n.cx, n.y - 22 if n.lab == "above" else n.y + n.h + 22, n.name, f_s, 130)
        g.text((40 * S, 4 * S), self.title, font=f_b, fill="#444444")
        img.save(path)


def build_p2p():
    d = Diagram("P2P", "Quy trình Procure-to-Pay - 90S Coffee")
    ncc = d.pool("Pool_NCC", "Nhà cung cấp", [("Lane_NCC", "Nhà cung cấp")])
    ent = d.pool("Pool_90S", "Doanh nghiệp 90S Coffee", [
        ("Lane_Kho", "Kho"), ("Lane_Mua", "Mua hàng"), ("Lane_QL", "Quản lý mua hàng"), ("Lane_KT", "Kế toán")])
    ns = ncc.add("N_Start", "start", "Nhận yêu cầu báo giá", "Lane_NCC", 1, msg=True)
    p09 = ncc.add("P09", "task", "P09 Lập báo giá", "Lane_NCC", 2)
    p10 = ncc.add("P10", "task", "P10 Giao hàng theo đơn mua", "Lane_NCC", 5)
    p11 = ncc.add("P11", "task", "P11 Ghi nhận thanh toán", "Lane_NCC", 9)
    ne = ncc.add("N_End", "end", "Hoàn tất đơn hàng", "Lane_NCC", 10)
    s = ent.add("Start", "start", "Tồn kho dưới Min hoặc thiếu NVL", "Lane_Kho", 0)
    p01 = ent.add("P01", "task", "P01 Xác định nhu cầu mua", "Lane_Kho", 1)
    p02 = ent.add("P02", "task", "P02 Lập yêu cầu báo giá", "Lane_Mua", 2)
    p03 = ent.add("P03", "task", "P03 Xác nhận đơn mua", "Lane_Mua", 3)
    g1 = ent.add("G1", "gw", "Đơn vượt ngưỡng duyệt?", "Lane_Mua", 4)
    p04 = ent.add("P04", "task", "P04 Duyệt đơn mua", "Lane_QL", 5)
    g1m = ent.add("G1m", "gw", "", "Lane_Mua", 6)
    p05 = ent.add("P05", "task", "P05 Nhận hàng vào kho", "Lane_Kho", 7)
    g1.lab = "above"
    g2 = ent.add("G2", "gw", "Nhận đủ hàng?", "Lane_Kho", 8)
    g2.lab = "above"
    p06 = ent.add("P06", "task", "P06 Tạo backorder, nhận phần còn lại", "Lane_Kho", 9)
    p07 = ent.add("P07", "task", "P07 Đối chiếu 3 bên và lập hóa đơn NCC", "Lane_KT", 10)
    p08 = ent.add("P08", "task", "P08 Thanh toán nhà cung cấp", "Lane_KT", 11)
    e = ent.add("End", "end", "Hoàn tất mua hàng", "Lane_KT", 12)
    for a, b, n in [(s, p01, ""), (p01, p02, ""), (p02, p03, ""), (p03, g1, ""), (g1, p04, "Có"), (g1, g1m, "Không"),
                    (p04, g1m, ""), (g1m, p05, ""), (p05, g2, ""), (g2, p07, "Đủ"), (g2, p06, "Thiếu"), (p06, p07, ""),
                    (p07, p08, ""), (p08, e, "")]:
        d.flow(a, b, n)
    for a, b, n in [(ns, p09, ""), (p09, p10, ""), (p10, p11, ""), (p11, ne, "")]:
        d.flow(a, b, n)
    d.msg(p02, ns, "Yêu cầu báo giá"); d.msg(p03, p10, "Đơn mua", 0, -30); d.msg(p10, p05, "Giao hàng", 30, 0); d.msg(p08, p11, "Thanh toán")
    return d


def build_o2c():
    d = Diagram("O2C", "Quy trình Order-to-Cash - 90S Coffee")
    kh = d.pool("Pool_KH", "Khách hàng", [("Lane_KH", "Khách hàng")])
    ent = d.pool("Pool_90S", "Doanh nghiệp 90S Coffee", [
        ("Lane_KD", "Kinh doanh"), ("Lane_SX", "Sản xuất"), ("Lane_Kho", "Kho"), ("Lane_KT", "Kế toán")])
    ks = kh.add("K_Start", "start", "Khách cần mua cà phê", "Lane_KH", 0)
    o10 = kh.add("O10", "task", "O10 Gửi yêu cầu đặt hàng", "Lane_KH", 1)
    o11 = kh.add("O11", "task", "O11 Xem xét báo giá", "Lane_KH", 3)
    o12 = kh.add("O12", "task", "O12 Nhận hàng và thanh toán", "Lane_KH", 10)
    o13 = kh.add("O13", "task", "O13 Trả hàng lỗi", "Lane_KH", 12)
    ke = kh.add("K_End", "end", "Hoàn tất mua hàng", "Lane_KH", 13)
    s = ent.add("Start", "start", "Nhận yêu cầu của khách", "Lane_KD", 0, msg=True)
    o01 = ent.add("O01", "task", "O01 Tiếp nhận yêu cầu khách", "Lane_KD", 1)
    o02 = ent.add("O02", "task", "O02 Lập và gửi báo giá", "Lane_KD", 2)
    g1 = ent.add("G1", "gw", "Khách chấp nhận báo giá?", "Lane_KD", 3)
    e1 = ent.add("E1", "end", "Hủy báo giá", "Lane_SX", 3)
    o03 = ent.add("O03", "task", "O03 Xác nhận đơn bán", "Lane_KD", 5)
    g2 = ent.add("G2", "gw", "Đủ tồn kho?", "Lane_KD", 6)
    o04 = ent.add("O04", "task", "O04 Sản xuất theo đơn (MTO)", "Lane_SX", 7)
    g2m = ent.add("G2m", "gw", "", "Lane_KD", 8)
    g1.lab = g2.lab = "above"
    o05 = ent.add("O05", "task", "O05 Giao hàng và xác nhận phiếu giao", "Lane_Kho", 9)
    o06 = ent.add("O06", "task", "O06 Lập và xác nhận hóa đơn", "Lane_KT", 9)
    o07 = ent.add("O07", "task", "O07 Ghi nhận thu tiền", "Lane_KT", 10)
    g3 = ent.add("G3", "gw", "Khách trả hàng?", "Lane_KT", 11)
    e3 = ent.add("E3", "end", "Hoàn tất đơn hàng", "Lane_KT", 12)
    o08 = ent.add("O08", "task", "O08 Nhận hàng trả về kho", "Lane_Kho", 12)
    o09 = ent.add("O09", "task", "O09 Lập credit note", "Lane_KT", 13)
    e2 = ent.add("E2", "end", "Hoàn tất xử lý trả hàng", "Lane_KT", 14)
    for a, b, n in [(s, o01, ""), (o01, o02, ""), (o02, g1, ""), (g1, o03, "Có"), (g1, e1, "Không"), (o03, g2, ""),
                    (g2, g2m, "Đủ"), (g2, o04, "Thiếu"), (o04, g2m, ""), (g2m, o05, ""), (o05, o06, ""), (o06, o07, ""),
                    (o07, g3, ""), (g3, e3, "Không"), (g3, o08, "Có"), (o08, o09, ""), (o09, e2, "")]:
        d.flow(a, b, n)
    for a, b, n in [(ks, o10, ""), (o10, o11, ""), (o11, o12, ""), (o12, o13, ""), (o13, ke, "")]:
        d.flow(a, b, n)
    d.msg(o10, s, "Yêu cầu đặt hàng"); d.msg(o02, o11, "Báo giá"); d.msg(o05, o12, "Giao hàng", 0, -25)
    d.msg(o12, o07, "Thanh toán", 25, 25); d.msg(o13, o08, "Hàng trả")
    return d


def build_mrp():
    d = Diagram("SanXuat", "Quy trình sản xuất - 90S Coffee")
    ent = d.pool("Pool_90S", "Doanh nghiệp 90S Coffee", [
        ("Lane_KH", "Kế hoạch sản xuất"), ("Lane_Kho", "Kho"), ("Lane_SX", "Xưởng sản xuất"), ("Lane_QC", "Kiểm soát chất lượng")])
    s = ent.add("Start", "start", "Có nhu cầu sản xuất", "Lane_KH", 0)
    m01 = ent.add("M01", "task", "M01 Xác định nhu cầu sản xuất", "Lane_KH", 1)
    m02 = ent.add("M02", "task", "M02 Kiểm tra BoM và nguyên vật liệu", "Lane_KH", 2)
    g1 = ent.add("G1", "gw", "Đủ nguyên vật liệu?", "Lane_KH", 3)
    g1.lab = "above"
    m03 = ent.add("M03", "task", "M03 Tạo nhu cầu mua NVL (sang P2P)", "Lane_Kho", 4)
    g1m = ent.add("G1m", "gw", "", "Lane_KH", 5)
    m04 = ent.add("M04", "task", "M04 Xác nhận lệnh sản xuất", "Lane_KH", 6)
    m05 = ent.add("M05", "task", "M05 Cấp phát nguyên vật liệu", "Lane_Kho", 7)
    m06 = ent.add("M06", "task", "M06 Thực hiện công đoạn (work order)", "Lane_SX", 8)
    m08 = ent.add("M08", "task", "M08 Kiểm tra chất lượng thành phẩm", "Lane_QC", 9)
    g2 = ent.add("G2", "gw", "Thành phẩm đạt?", "Lane_QC", 10)
    m07 = ent.add("M07", "task", "M07 Ghi nhận hao hụt (Scrap)", "Lane_SX", 11)
    g2m = ent.add("G2m", "gw", "", "Lane_QC", 12)
    m09 = ent.add("M09", "task", "M09 Nhập kho thành phẩm", "Lane_Kho", 13)
    m10 = ent.add("M10", "task", "M10 Tính giá thành (MO Overview)", "Lane_KH", 14)
    e = ent.add("End", "end", "Hoàn tất lệnh sản xuất", "Lane_KH", 15)
    for a, b, n in [(s, m01, ""), (m01, m02, ""), (m02, g1, ""), (g1, g1m, "Đủ"), (g1, m03, "Thiếu"), (m03, g1m, ""),
                    (g1m, m04, ""), (m04, m05, ""), (m05, m06, ""), (m06, m08, ""), (m08, g2, ""), (g2, g2m, "Đạt"),
                    (g2, m07, "Không đạt"), (m07, g2m, ""), (m09, m10, ""), (m10, e, "")]:
        d.flow(a, b, n)
    d.flow(g2m, m09, "", mode="h")
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    for name, fn in [("P2P", build_p2p), ("O2C", build_o2c), ("SanXuat", build_mrp)]:
        d = fn()
        xml = d.to_xml()
        (OUT / f"Nhom01_QuyTrinh_{name}.bpmn").write_text(xml, encoding="utf-8")
        d.to_png(OUT / f"Nhom01_QuyTrinh_{name}.png")
        stats[name] = {"nodes": sum(len(p.nodes) for p in d.pools), "flows": len(d.flows), "msgs": len(d.msgs)}
    print(json.dumps(stats))


if __name__ == "__main__":
    sys.exit(main())
