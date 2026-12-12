#!/usr/bin/env python3
"""Sinh bộ file BPMN 2.0 (chuẩn Camunda Modeler Desktop) và ảnh PNG đơn sắc
đồng bộ 100% với luồng thao tác thực tế trên Odoo 20.0+e cho Nhóm 01 - 90S Coffee.

Chạy: python deliverables/tools/build_bpmn.py
Kết quả trong deliverables/bpmn/:
  - Nhom01_QuyTrinh_P2P.bpmn (+ .png)           [B3 - A3]
  - Nhom01_QuyTrinh_O2C.bpmn (+ .png)           [B4 - A4]
  - Nhom01_QuyTrinh_SanXuat.bpmn (+ .png)       [B5 - A5]
  - Nhom01_QuyTrinh_Kho_KeToan.bpmn (+ .png)    [A6]
  - Quy trình bán hàng.bpmn (+ .png)            [Bản đồng bộ từ O2C]
"""
import json
import math
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "bpmn"

# ---- Kích thước chuẩn Camunda Modeler (đơn sắc, thoáng, không chồng chữ) ----
COL_W = 185
LANE_H = 195
TASK_W, TASK_H = 136, 76
EV, GW = 36, 50
DO_W, DO_H = 34, 46
POOL_LABEL_W = 32
LANE_LABEL_W = 32
POOL_GAP = 75
MARGIN_X = 40
MARGIN_Y = 30


class Node:
    def __init__(self, nid, kind, name, lane, col, msg=False, lab="below", dy=0, data_out=None):
        """
        kind: 'start', 'end', 'catch', 'task', 'user', 'service', 'call', 'gw', 'pgw'
        data_out: optional tuple (do_id, do_name, pos) where pos in ('below', 'above', 'right')
        """
        self.id = nid
        self.kind = kind
        self.name = name
        self.lane = lane
        self.col = col
        self.msg = msg
        self.lab = lab
        self.dy = dy
        self.data_out = data_out
        self.x = self.y = self.w = self.h = 0.0
        self.inc = []
        self.out = []
        self.do_box = None  # (x, y, w, h, do_id, do_name, assoc_id)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2


class Pool:
    def __init__(self, pid, name, lanes, lane_heights=None):
        self.id = pid
        self.name = name
        self.lanes = lanes  # list[(laneId, laneName)]
        self.lane_heights = lane_heights or {lid: LANE_H for lid, _ in lanes}
        self.nodes = []
        self.y = 0.0
        self.w = 0.0
        self.lane_y = {}

    def add(self, nid, kind, name, lane, col, msg=False, lab="below", dy=0, data_out=None):
        n = Node(nid, kind, name, lane, col, msg=msg, lab=lab, dy=dy, data_out=data_out)
        self.nodes.append(n)
        return n

    @property
    def total_h(self):
        return sum(self.lane_heights[lid] for lid, _ in self.lanes)


class Diagram:
    def __init__(self, key, title):
        self.key = key
        self.title = title
        self.pools = []
        self.flows = []   # (fid, src, dst, name, opts)
        self.msgs = []    # (mid, src, dst, name, opts)
        self.width = 0.0
        self.height = 0.0

    def pool(self, pid, name, lanes, lane_heights=None):
        p = Pool(pid, name, lanes, lane_heights=lane_heights)
        self.pools.append(p)
        return p

    def flow(self, src, dst, name="", **opts):
        fid = f"Flow_{src.id}_{dst.id}"
        self.flows.append((fid, src, dst, name, opts))
        src.out.append(fid)
        dst.inc.append(fid)

    def msg(self, src, dst, name="", **opts):
        mid = f"Msg_{src.id}_{dst.id}"
        self.msgs.append((mid, src, dst, name, opts))

    # ---------- Layout ----------
    def layout(self):
        x0 = MARGIN_X + POOL_LABEL_W + LANE_LABEL_W
        y = MARGIN_Y
        max_col = max(n.col for p in self.pools for n in p.nodes)
        content_w = x0 + (max_col + 1) * COL_W + 40
        for p in self.pools:
            p.y = y
            cur_y = y
            for lid, _ in p.lanes:
                p.lane_y[lid] = cur_y
                cur_y += p.lane_heights[lid]
            p.w = content_w - MARGIN_X
            for n in p.nodes:
                if n.kind in ("task", "user", "service", "call"):
                    n.w, n.h = TASK_W, TASK_H
                elif n.kind in ("gw", "pgw"):
                    n.w, n.h = GW, GW
                else:
                    n.w, n.h = EV, EV
                lh = p.lane_heights[n.lane]
                ly = p.lane_y[n.lane]
                n.x = x0 + n.col * COL_W + (COL_W - n.w) / 2
                n.y = ly + (lh - n.h) / 2 + n.dy
                if n.data_out:
                    do_id, do_name, pos = n.data_out
                    if pos == "above":
                        dx = n.cx - DO_W / 2
                        dy_ = n.y - DO_H - 18
                    elif pos == "right":
                        dx = n.x + n.w + 18
                        dy_ = n.cy - DO_H / 2
                    else:  # below
                        dx = n.cx - DO_W / 2
                        dy_ = n.y + n.h + 16
                    n.do_box = (dx, dy_, DO_W, DO_H, do_id, do_name, f"Assoc_{n.id}_{do_id}")
            y += p.total_h + POOL_GAP
        self.width = content_w + MARGIN_X
        self.height = y - POOL_GAP + MARGIN_Y

    def _resolve_y(self, opts, default):
        if "y_lane" in opts:
            pool, lid, off = opts["y_lane"]
            return pool.lane_y[lid] + off
        return opts.get("y", default)

    # ---------- Sequence Flow Orthogonal Routing ----------
    def route(self, f):
        _, s, d, _, opts = f
        mode = opts.get("mode")

        # Explicit custom waypoints support
        if mode == "top_bypass":
            top_y = self._resolve_y(opts, min(s.y, d.y) - 34)
            return [(s.cx, s.y), (s.cx, top_y), (d.cx, top_y), (d.cx, d.y)]

        if mode == "bottom_bypass":
            bot_y = self._resolve_y(opts, max(s.y + s.h, d.y + d.h) + 34)
            return [(s.cx, s.y + s.h), (s.cx, bot_y), (d.cx, bot_y), (d.cx, d.y + d.h)]

        if mode == "back_loop_top":
            top_y = self._resolve_y(opts, min(s.y, d.y) - 42)
            return [(s.cx, s.y), (s.cx, top_y), (d.cx, top_y), (d.cx, d.y)]

        if mode == "down_right":
            return [(s.cx, s.y + s.h), (s.cx, d.cy), (d.x, d.cy)]

        if mode == "up_right":
            return [(s.cx, s.y), (s.cx, d.cy), (d.x, d.cy)]

        if mode == "right_down":
            return [(s.x + s.w, s.cy), (d.cx, s.cy), (d.cx, d.y)]

        if mode == "right_up":
            return [(s.x + s.w, s.cy), (d.cx, s.cy), (d.cx, d.y + d.h)]

        if mode == "right_mid":
            if "mx_from_dst" in opts:
                mx = d.x - opts["mx_from_dst"]
            else:
                mx = opts.get("mx", (s.x + s.w + d.x) / 2)
            return [(s.x + s.w, s.cy), (mx, s.cy), (mx, d.cy), (d.x, d.cy)]

        if mode == "left_mid":
            mx = opts.get("mx", s.x - 24)
            return [(s.x, s.cy), (mx, s.cy), (mx, d.cy), (d.x + d.w, d.cy)]

        # Same horizontal line (left -> right)
        if abs(s.cy - d.cy) < 2 and d.cx > s.cx:
            return [(s.x + s.w, s.cy), (d.x, d.cy)]

        # Same column (vertical)
        if abs(s.cx - d.cx) < 2:
            if d.cy > s.cy:
                return [(s.cx, s.y + s.h), (d.cx, d.y)]
            return [(s.cx, s.y), (d.cx, d.y + d.h)]

        # Branching from gateway to right column
        if s.kind in ("gw", "pgw") and d.col > s.col:
            sy = s.y if d.cy < s.cy else s.y + s.h
            return [(s.cx, sy), (s.cx, d.cy), (d.x, d.cy)]

        # Merging into gateway from left column
        if d.kind in ("gw", "pgw") and s.col < d.col:
            dy_ = d.y if s.cy < d.cy else d.y + d.h
            return [(s.x + s.w, s.cy), (d.cx, s.cy), (d.cx, dy_)]

        # General step routing
        mx = d.x - 26 if d.col > s.col else s.x + s.w + 26
        return [(s.x + s.w, s.cy), (mx, s.cy), (mx, d.cy), (d.x, d.cy)]

    # ---------- Message Flow Routing ----------
    def route_msg(self, m):
        _, s, d, _, opts = m
        sdx = opts.get("sdx", 0)
        ddx = opts.get("ddx", 0)
        sx = s.cx + sdx
        dx_ = d.cx + ddx
        down = d.cy > s.cy
        sy = s.y + s.h if down else s.y
        dy_ = d.y if down else d.y + d.h

        # Find inter-pool gap y
        gap_offset = opts.get("gap_dy", 0)
        gap = (sy + dy_) / 2 + gap_offset
        for a, b in zip(self.pools, self.pools[1:]):
            top_end = a.y + a.total_h
            if min(sy, dy_) <= top_end <= max(sy, dy_):
                gap = top_end + POOL_GAP / 2 + gap_offset
                break

        if abs(sx - dx_) < 2:
            return [(sx, sy), (dx_, dy_)]
        return [(sx, sy), (sx, gap), (dx_, gap), (dx_, dy_)]

    # ---------- BPMN 2.0 XML (Camunda Modeler Desktop compatible) ----------
    def to_xml(self):
        self.layout()
        o = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
            'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
            'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
            'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
            'xmlns:modeler="http://camunda.org/schema/modeler/1.0" '
            f'id="Definitions_{self.key}" targetNamespace="http://bpmn.io/schema/bpmn" '
            'exporter="Camunda Modeler" exporterVersion="5.51.1">',
            f'  <bpmn:collaboration id="Collab_{self.key}">',
        ]
        for p in self.pools:
            o.append(f'    <bpmn:participant id="{p.id}" name={quoteattr(p.name)} processRef="Proc_{p.id}" />')
        for mid, s, d, name, _ in self.msgs:
            nm = f' name={quoteattr(name)}' if name else ""
            o.append(f'    <bpmn:messageFlow id="{mid}"{nm} sourceRef="{s.id}" targetRef="{d.id}" />')
        o.append('  </bpmn:collaboration>')

        tag_map = {
            "start": "bpmn:startEvent",
            "end": "bpmn:endEvent",
            "catch": "bpmn:intermediateCatchEvent",
            "task": "bpmn:task",
            "user": "bpmn:userTask",
            "service": "bpmn:serviceTask",
            "call": "bpmn:callActivity",
            "gw": "bpmn:exclusiveGateway",
            "pgw": "bpmn:parallelGateway",
        }

        for p in self.pools:
            o.append(f'  <bpmn:process id="Proc_{p.id}" isExecutable="false">')
            if len(p.lanes) > 1:
                o.append(f'    <bpmn:laneSet id="LaneSet_{p.id}">')
                for lid, lname in p.lanes:
                    o.append(f'      <bpmn:lane id="{lid}" name={quoteattr(lname)}>')
                    for n in p.nodes:
                        if n.lane == lid:
                            o.append(f'        <bpmn:flowNodeRef>{n.id}</bpmn:flowNodeRef>')
                    o.append('      </bpmn:lane>')
                o.append('    </bpmn:laneSet>')

            for n in p.nodes:
                tag = tag_map[n.kind]
                nm = f' name={quoteattr(n.name)}' if n.name else ""
                o.append(f'    <{tag} id="{n.id}"{nm}>')
                for inc in n.inc:
                    o.append(f'      <bpmn:incoming>{inc}</bpmn:incoming>')
                for out_ in n.out:
                    o.append(f'      <bpmn:outgoing>{out_}</bpmn:outgoing>')
                if n.msg or n.kind == "catch":
                    o.append(f'      <bpmn:messageEventDefinition id="MsgDef_{n.id}" />')
                if n.do_box:
                    _, _, _, _, do_id, _, assoc_id = n.do_box
                    o.append(f'      <bpmn:dataOutputAssociation id="{assoc_id}">')
                    o.append(f'        <bpmn:targetRef>{do_id}</bpmn:targetRef>')
                    o.append('      </bpmn:dataOutputAssociation>')
                o.append(f'    </{tag}>')

                if n.do_box:
                    _, _, _, _, do_id, do_name, _ = n.do_box
                    o.append(f'    <bpmn:dataObjectReference id="{do_id}" name={quoteattr(do_name)} dataObjectRef="Obj_{do_id}" />')
                    o.append(f'    <bpmn:dataObject id="Obj_{do_id}" />')

            for fid, s, d, name, _ in self.flows:
                if s in p.nodes:
                    nm = f' name={quoteattr(name)}' if name else ""
                    o.append(f'    <bpmn:sequenceFlow id="{fid}"{nm} sourceRef="{s.id}" targetRef="{d.id}" />')
            o.append('  </bpmn:process>')

        # BPMNDI Diagram Interchange
        o.append(f'  <bpmndi:BPMNDiagram id="Diagram_{self.key}">')
        o.append(f'    <bpmndi:BPMNPlane id="Plane_{self.key}" bpmnElement="Collab_{self.key}">')

        for p in self.pools:
            o.append(f'      <bpmndi:BPMNShape id="Shape_{p.id}" bpmnElement="{p.id}" isHorizontal="true">')
            o.append(f'        <dc:Bounds x="{MARGIN_X}" y="{p.y:.0f}" width="{p.w:.0f}" height="{p.total_h:.0f}" />')
            o.append('        <bpmndi:BPMNLabel />')
            o.append('      </bpmndi:BPMNShape>')
            if len(p.lanes) > 1:
                for lid, _ in p.lanes:
                    ly = p.lane_y[lid]
                    lh = p.lane_heights[lid]
                    o.append(f'      <bpmndi:BPMNShape id="Shape_{lid}" bpmnElement="{lid}" isHorizontal="true">')
                    o.append(f'        <dc:Bounds x="{MARGIN_X + POOL_LABEL_W}" y="{ly:.0f}" width="{p.w - POOL_LABEL_W:.0f}" height="{lh:.0f}" />')
                    o.append('        <bpmndi:BPMNLabel />')
                    o.append('      </bpmndi:BPMNShape>')

            for n in p.nodes:
                ex = ' isMarkerVisible="true"' if n.kind == "gw" else ""
                o.append(f'      <bpmndi:BPMNShape id="Shape_{n.id}" bpmnElement="{n.id}"{ex}>')
                o.append(f'        <dc:Bounds x="{n.x:.0f}" y="{n.y:.0f}" width="{n.w:.0f}" height="{n.h:.0f}" />')
                if n.kind in ("gw", "pgw", "start", "end", "catch") and n.name:
                    lw, lh_ = 120, 32
                    ly_ = n.y - lh_ - 4 if n.lab == "above" else n.y + n.h + 4
                    o.append('        <bpmndi:BPMNLabel>')
                    o.append(f'          <dc:Bounds x="{n.cx - lw / 2:.0f}" y="{ly_:.0f}" width="{lw}" height="{lh_}" />')
                    o.append('        </bpmndi:BPMNLabel>')
                else:
                    o.append('        <bpmndi:BPMNLabel />')
                o.append('      </bpmndi:BPMNShape>')

                if n.do_box:
                    dx, dy_, dw, dh, do_id, _, _ = n.do_box
                    o.append(f'      <bpmndi:BPMNShape id="Shape_{do_id}" bpmnElement="{do_id}">')
                    o.append(f'        <dc:Bounds x="{dx:.0f}" y="{dy_:.0f}" width="{dw:.0f}" height="{dh:.0f}" />')
                    o.append('        <bpmndi:BPMNLabel>')
                    o.append(f'          <dc:Bounds x="{dx - 38:.0f}" y="{dy_ + dh + 3:.0f}" width="110" height="26" />')
                    o.append('        </bpmndi:BPMNLabel>')
                    o.append('      </bpmndi:BPMNShape>')

        for f in self.flows:
            fid, s, d, name, opts = f
            pts = self.route(f)
            o.append(f'      <bpmndi:BPMNEdge id="Edge_{fid}" bpmnElement="{fid}">')
            for x, y_ in pts:
                o.append(f'        <di:waypoint x="{x:.0f}" y="{y_:.0f}" />')
            if name:
                lx, ly = self._flow_label_pos(pts, opts)
                o.append('        <bpmndi:BPMNLabel>')
                o.append(f'          <dc:Bounds x="{lx - 45:.0f}" y="{ly - 10:.0f}" width="90" height="22" />')
                o.append('        </bpmndi:BPMNLabel>')
            o.append('      </bpmndi:BPMNEdge>')

        for p in self.pools:
            for n in p.nodes:
                if n.do_box:
                    dx, dy_, dw, dh, do_id, _, assoc_id = n.do_box
                    pos = n.data_out[2]
                    if pos == "above":
                        p1, p2 = (n.cx, n.y), (dx + dw / 2, dy_ + dh)
                    elif pos == "right":
                        p1, p2 = (n.x + n.w, n.cy), (dx, dy_ + dh / 2)
                    else:
                        p1, p2 = (n.cx, n.y + n.h), (dx + dw / 2, dy_)
                    o.append(f'      <bpmndi:BPMNEdge id="Edge_{assoc_id}" bpmnElement="{assoc_id}">')
                    o.append(f'        <di:waypoint x="{p1[0]:.0f}" y="{p1[1]:.0f}" />')
                    o.append(f'        <di:waypoint x="{p2[0]:.0f}" y="{p2[1]:.0f}" />')
                    o.append('      </bpmndi:BPMNEdge>')

        for m in self.msgs:
            mid, _, _, name, opts = m
            pts = self.route_msg(m)
            o.append(f'      <bpmndi:BPMNEdge id="Edge_{mid}" bpmnElement="{mid}">')
            for x, y_ in pts:
                o.append(f'        <di:waypoint x="{x:.0f}" y="{y_:.0f}" />')
            if name:
                lx, ly = self._msg_label_pos(pts, opts)
                o.append('        <bpmndi:BPMNLabel>')
                o.append(f'          <dc:Bounds x="{lx - 55:.0f}" y="{ly - 10:.0f}" width="110" height="22" />')
                o.append('        </bpmndi:BPMNLabel>')
            o.append('      </bpmndi:BPMNEdge>')

        o += ['    </bpmndi:BPMNPlane>', '  </bpmndi:BPMNDiagram>', '</bpmn:definitions>']
        return "\n".join(o)

    def _flow_label_pos(self, pts, opts):
        if "lx" in opts and "ly" in opts:
            return opts["lx"], opts["ly"]
        dx_off = opts.get("ldx", 0)
        dy_off = opts.get("ldy", 0)
        if len(pts) == 2:
            return (pts[0][0] + pts[1][0]) / 2 + dx_off, (pts[0][1] + pts[1][1]) / 2 - 12 + dy_off
        # Use middle segment or first bend
        seg = opts.get("lseg", 1)
        seg = min(seg, len(pts) - 2)
        p1, p2 = pts[seg], pts[seg + 1]
        if abs(p1[1] - p2[1]) < 2:  # horizontal segment
            return (p1[0] + p2[0]) / 2 + dx_off, p1[1] - 12 + dy_off
        return p1[0] + 34 + dx_off, (p1[1] + p2[1]) / 2 + dy_off

    def _msg_label_pos(self, pts, opts):
        dx_off = opts.get("ldx", 0)
        dy_off = opts.get("ldy", 0)
        if len(pts) >= 4:
            p1, p2 = pts[1], pts[2]
            return (p1[0] + p2[0]) / 2 + dx_off, p1[1] - 11 + dy_off
        return (pts[0][0] + pts[-1][0]) / 2 + 46 + dx_off, (pts[0][1] + pts[-1][1]) / 2 + dy_off

    # ---------- Monochrome Camunda-style PNG Renderer ----------
    def to_png(self, path):
        S = 2  # 2x HiDPI
        img = Image.new("RGB", (int(self.width * S), int(self.height * S)), "white")
        g = ImageDraw.Draw(img)

        def fnt(sz, bold=False):
            p = r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"
            return ImageFont.truetype(p, int(sz * S))

        f_xs = fnt(9.5)
        f_s = fnt(10.5)
        f_b = fnt(11.5, True)

        def P(pts):
            return [(x * S, y * S) for x, y in pts]

        def wrap(text, font, width):
            words, lines, cur = text.split(), [], ""
            for w in words:
                t = (cur + " " + w).strip()
                if g.textlength(t, font=font) <= width * S:
                    cur = t
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            return lines

        def center_text(cx, cy, text, font, width, bg=False):
            lines = wrap(text, font, width)
            lh = font.size * 1.22
            total_h = lh * len(lines)
            y0 = cy * S - total_h / 2
            if bg and lines:
                max_w = max(g.textlength(ln, font=font) for ln in lines)
                pad = 3 * S
                g.rectangle(
                    [cx * S - max_w / 2 - pad, y0 - pad / 2, cx * S + max_w / 2 + pad, y0 + total_h + pad / 2],
                    fill="white",
                )
            y = y0
            for ln in lines:
                g.text((cx * S - g.textlength(ln, font=font) / 2, y), ln, font=font, fill="black")
                y += lh

        def draw_dashed_poly(pts, dash=6, gap=5, width=1.6):
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                dist = math.hypot(x2 - x1, y2 - y1)
                if dist < 1:
                    continue
                ux, uy = (x2 - x1) / dist, (y2 - y1) / dist
                pos = 0.0
                while pos < dist:
                    end = min(pos + dash, dist)
                    g.line(
                        [((x1 + ux * pos) * S, (y1 + uy * pos) * S),
                         ((x1 + ux * end) * S, (y1 + uy * end) * S)],
                        fill="black",
                        width=max(1, int(width * S / 2 + 0.5)),
                    )
                    pos += dash + gap

        def draw_arrow(p1, p2, hollow=False, size=8):
            x1, y1 = p1
            x2, y2 = p2
            L = max(math.hypot(x2 - x1, y2 - y1), 1)
            ux, uy = (x2 - x1) / L, (y2 - y1) / L
            tri = [
                (x2, y2),
                (x2 - size * ux - (size * 0.48) * uy, y2 - size * uy + (size * 0.48) * ux),
                (x2 - size * ux + (size * 0.48) * uy, y2 - size * uy - (size * 0.48) * ux),
            ]
            if hollow:
                g.polygon(P(tri), fill="white", outline="black", width=2)
            else:
                g.polygon(P(tri), fill="black")

        def draw_gear(cx, cy):
            # Subtle Camunda Service Task gear icon in top-left corner
            r_in, r_out = 4.2, 6.4
            for i in range(8):
                ang = i * math.pi / 4
                g.line(
                    [((cx + math.cos(ang) * r_in) * S, (cy + math.sin(ang) * r_in) * S),
                     ((cx + math.cos(ang) * r_out) * S, (cy + math.sin(ang) * r_out) * S)],
                    fill="black", width=2,
                )
            g.ellipse([(cx - r_in) * S, (cy - r_in) * S, (cx + r_in) * S, (cy + r_in) * S],
                      outline="black", fill="white", width=2)
            g.ellipse([(cx - 1.8) * S, (cy - 1.8) * S, (cx + 1.8) * S, (cy + 1.8) * S],
                      outline="black", fill="white", width=1)

        def draw_user_icon(cx, cy):
            # Subtle Camunda User Task silhouette in top-left corner
            g.ellipse([(cx - 3.2) * S, (cy - 6) * S, (cx + 3.2) * S, (cy + 0.4) * S], outline="black", fill="white", width=2)
            g.arc([(cx - 6) * S, (cy + 0.5) * S, (cx + 6) * S, (cy + 10) * S], 180, 360, fill="black", width=2)
            g.line([((cx - 6) * S, (cy + 5.5) * S), ((cx + 6) * S, (cy + 5.5) * S)], fill="black", width=2)

        # 1. Pools & Lanes (Pure black/white)
        for p in self.pools:
            x1, y1 = MARGIN_X, p.y
            x2, y2 = MARGIN_X + p.w, p.y + p.total_h
            g.rectangle([x1 * S, y1 * S, x2 * S, y2 * S], outline="black", fill="white", width=2)
            g.rectangle([x1 * S, y1 * S, (x1 + POOL_LABEL_W) * S, y2 * S], outline="black", fill="white", width=2)
            tmp = Image.new("RGBA", (int(p.total_h * S), int(POOL_LABEL_W * S)), (255, 255, 255, 0))
            td = ImageDraw.Draw(tmp)
            tw = td.textlength(p.name, font=f_b)
            td.text(((p.total_h * S - tw) / 2, (POOL_LABEL_W * S - f_b.size) / 2 - 1), p.name, font=f_b, fill="black")
            rot = tmp.rotate(90, expand=True)
            img.paste(rot, (int(x1 * S), int(y1 * S)), rot)

            if len(p.lanes) > 1:
                for lid, lname in p.lanes:
                    ly = p.lane_y[lid]
                    lh = p.lane_heights[lid]
                    lx1 = x1 + POOL_LABEL_W
                    g.rectangle([lx1 * S, ly * S, x2 * S, (ly + lh) * S], outline="black", width=2)
                    g.rectangle([lx1 * S, ly * S, (lx1 + LANE_LABEL_W) * S, (ly + lh) * S], outline="black", width=1)
                    t2 = Image.new("RGBA", (int(lh * S), int(LANE_LABEL_W * S)), (255, 255, 255, 0))
                    d2 = ImageDraw.Draw(t2)
                    lw_ = d2.textlength(lname, font=f_s)
                    d2.text(((lh * S - lw_) / 2, (LANE_LABEL_W * S - f_s.size) / 2 - 1), lname, font=f_s, fill="black")
                    r2 = t2.rotate(90, expand=True)
                    img.paste(r2, (int(lx1 * S), int(ly * S)), r2)

        # 2. Data Objects & Associations
        for p in self.pools:
            for n in p.nodes:
                if not n.do_box:
                    continue
                    
                dx, dy_, dw, dh, _, do_name, _ = n.do_box
                pos = n.data_out[2]
                if pos == "above":
                    p1, p2 = (n.cx, n.y), (dx + dw / 2, dy_ + dh)
                elif pos == "right":
                    p1, p2 = (n.x + n.w, n.cy), (dx, dy_ + dh / 2)
                else:
                    p1, p2 = (n.cx, n.y + n.h), (dx + dw / 2, dy_)
                draw_dashed_poly([p1, p2], dash=3, gap=4, width=1.4)
                # Open chevron arrowhead
                L = max(math.hypot(p2[0] - p1[0], p2[1] - p1[1]), 1)
                ux, uy = (p2[0] - p1[0]) / L, (p2[1] - p1[1]) / L
                g.line(P([(p2[0] - 6 * ux - 3.5 * uy, p2[1] - 6 * uy + 3.5 * ux), p2,
                          (p2[0] - 6 * ux + 3.5 * uy, p2[1] - 6 * uy - 3.5 * ux)]), fill="black", width=2)
                # Folded paper shape
                fold = 10
                poly = [(dx, dy_), (dx + dw - fold, dy_), (dx + dw, dy_ + fold), (dx + dw, dy_ + dh), (dx, dy_ + dh)]
                g.polygon(P(poly), fill="white", outline="black", width=2)
                g.line(P([(dx + dw - fold, dy_), (dx + dw - fold, dy_ + fold), (dx + dw, dy_ + fold)]), fill="black", width=2)
                lab_y = dy_ - 12 if pos == "above" else dy_ + dh + 13
                center_text(dx + dw / 2, lab_y, do_name, f_xs, 115, bg=True)

        # 3. Sequence Flows (Solid black lines)
        for f in self.flows:
            _, _, _, name, opts = f
            pts = self.route(f)
            g.line(P(pts), fill="black", width=2)
            draw_arrow(pts[-2], pts[-1], hollow=False, size=8.5)
            if name:
                lx, ly = self._flow_label_pos(pts, opts)
                center_text(lx, ly, name, f_xs, 105, bg=True)

        # 4. Message Flows (Dashed black lines, circle start, hollow triangle end)
        for m in self.msgs:
            _, _, _, name, opts = m
            pts = self.route_msg(m)
            draw_dashed_poly(pts, dash=7, gap=5, width=1.8)
            sx, sy = pts[0]
            g.ellipse([(sx - 3.5) * S, (sy - 3.5) * S, (sx + 3.5) * S, (sy + 3.5) * S], fill="white", outline="black", width=2)
            draw_arrow(pts[-2], pts[-1], hollow=True, size=9)
            if name:
                lx, ly = self._msg_label_pos(pts, opts)
                center_text(lx, ly, name, f_xs, 120, bg=True)

        # 5. Nodes (Pure white fill, black stroke)
        for p in self.pools:
            for n in p.nodes:
                if n.kind in ("task", "user", "service", "call"):
                    bw = 4 if n.kind == "call" else 2
                    g.rounded_rectangle(
                        [n.x * S, n.y * S, (n.x + n.w) * S, (n.y + n.h) * S],
                        radius=9 * S, outline="black", fill="white", width=bw,
                    )
                    if n.kind == "service":
                        draw_gear(n.x + 12, n.y + 12)
                    elif n.kind == "user":
                        draw_user_icon(n.x + 12, n.y + 12)
                    elif n.kind == "call":
                        # Subprocess [+] box at bottom center
                        bx, by = n.cx, n.y + n.h - 11
                        g.rectangle([(bx - 6) * S, (by - 6) * S, (bx + 6) * S, (by + 6) * S], outline="black", fill="white", width=2)
                        g.line(P([(bx - 3.5, by), (bx + 3.5, by)]), fill="black", width=2)
                        g.line(P([(bx, by - 3.5), (bx, by + 3.5)]), fill="black", width=2)
                    ty_off = -3 if n.kind == "call" else 3
                    center_text(n.cx, n.cy + ty_off, n.name, f_s, n.w - 14)

                elif n.kind in ("gw", "pgw"):
                    poly = [(n.cx, n.y), (n.x + n.w, n.cy), (n.cx, n.y + n.h), (n.x, n.cy)]
                    g.polygon(P(poly), outline="black", fill="white", width=2)
                    if n.kind == "gw":
                        g.line(P([(n.cx - 8, n.cy - 8), (n.cx + 8, n.cy + 8)]), fill="black", width=3)
                        g.line(P([(n.cx - 8, n.cy + 8), (n.cx + 8, n.cy - 8)]), fill="black", width=3)
                    else:
                        g.line(P([(n.cx - 10, n.cy), (n.cx + 10, n.cy)]), fill="black", width=3)
                        g.line(P([(n.cx, n.cy - 10), (n.cx, n.cy + 10)]), fill="black", width=3)
                    if n.name:
                        ly_ = n.y - 18 if n.lab == "above" else n.y + n.h + 18
                        center_text(n.cx, ly_, n.name, f_xs, 125, bg=True)

                else:
                    bw = 4 if n.kind == "end" else 2
                    g.ellipse([n.x * S, n.y * S, (n.x + n.w) * S, (n.y + n.h) * S],
                              outline="black", fill="white", width=bw)
                    if n.kind == "catch":
                        g.ellipse([(n.x + 3.5) * S, (n.y + 3.5) * S, (n.x + n.w - 3.5) * S, (n.y + n.h - 3.5) * S],
                                  outline="black", fill="white", width=2)
                    if n.msg or n.kind == "catch":
                        g.rectangle([(n.cx - 8) * S, (n.cy - 5) * S, (n.cx + 8) * S, (n.cy + 5) * S],
                                    outline="black", fill="white", width=2)
                        g.line(P([(n.cx - 8, n.cy - 5), (n.cx, n.cy + 1), (n.cx + 8, n.cy - 5)]),
                               fill="black", width=2)
                    if n.name:
                        ly_ = n.y - 18 if n.lab == "above" else n.y + n.h + 18
                        center_text(n.cx, ly_, n.name, f_xs, 118, bg=True)

        img.save(path)


# ==============================================================================
# 1. B3 / A3: QUY TRÌNH MUA HÀNG (PROCURE-TO-PAY) — ĐỒNG BỘ ODOO 20.0+e
# ==============================================================================
def build_p2p():
    d = Diagram("P2P", "Quy trình Procure-to-Pay (Mua hàng) - 90S Coffee")
    ncc = d.pool("Pool_NCC", "Nhà cung cấp", [("Lane_NCC", "Nhà cung cấp")], {"Lane_NCC": 165})
    ent = d.pool(
        "Pool_90S",
        "90S Coffee",
        [
            ("Lane_Kho", "Kho"),
            ("Lane_Mua", "Mua hàng"),
            ("Lane_QL", "Trưởng phòng Mua hàng"),
            ("Lane_KT", "Kế toán"),
        ],
        {"Lane_Kho": 225, "Lane_Mua": 225, "Lane_QL": 175, "Lane_KT": 215},
    )

    # Pool Nhà cung cấp
    n_start = ncc.add("N_Start", "start", "Nhận yêu cầu báo giá", "Lane_NCC", 2, msg=True, lab="above")
    p10 = ncc.add("P10", "task", "P10 Gửi báo giá cung ứng", "Lane_NCC", 3)
    n_c_po = ncc.add("N_CatchPO", "catch", "Nhận đơn mua hàng", "Lane_NCC", 6, lab="above")
    p11 = ncc.add("P11", "task", "P11 Giao hàng theo PO", "Lane_NCC", 7)
    n_c_pay = ncc.add("N_CatchPay", "catch", "Nhận thanh toán", "Lane_NCC", 11, lab="above")
    n_end = ncc.add("N_End", "end", "Hoàn tất cung ứng", "Lane_NCC", 12, lab="above")

    # Pool 90S Coffee — Kho
    ent.lane_heights["Lane_Kho"] = 275
    s = ent.add("Start_P2P", "start", "Tồn kho dưới Min / Thiếu NVL", "Lane_Kho", 0, dy=-30)
    p01 = ent.add(
        "P01", "service", "P01 Kiểm tra tồn & kích hoạt bổ sung", "Lane_Kho", 1,
        dy=-30, data_out=("DO_OP", "Quy tắc bổ sung (OP)", "below"),
    )
    p05 = ent.add(
        "P05", "service", "P05 Kiểm đếm & xác nhận nhập kho", "Lane_Kho", 7,
        dy=-30, data_out=("DO_IN", "Phiếu nhập kho (WH/IN)", "below"),
    )
    g2 = ent.add("G2", "gw", "Nhận đủ hàng?", "Lane_Kho", 8, lab="above", dy=-30)
    p06 = ent.add(
        "P06", "service", "P06 Tạo Backorder & nhận phần còn lại", "Lane_Kho", 9,
        dy=18, data_out=("DO_BO", "Phiếu Backorder", "below"),
    )
    g2m = ent.add("G2m", "gw", "", "Lane_Kho", 10, dy=-30)

    # Pool 90S Coffee — Mua hàng
    p02 = ent.add(
        "P02", "service", "P02 Tạo & gửi yêu cầu báo giá (RFQ)", "Lane_Mua", 2,
        dy=-14, data_out=("DO_RFQ", "Yêu cầu báo giá (RFQ)", "below"),
    )
    c_q = ent.add("Catch_Q", "catch", "Nhận báo giá từ NCC", "Lane_Mua", 3, lab="below", dy=-14)
    p03 = ent.add(
        "P03", "service", "P03 Xác nhận đơn mua hàng", "Lane_Mua", 4,
        dy=-14, data_out=("DO_PO", "Đơn mua hàng (PO)", "below"),
    )
    g1 = ent.add("G1", "gw", "Đơn ≥ 10 triệu?", "Lane_Mua", 5, lab="above", dy=-14)
    g1m = ent.add("G1m", "gw", "", "Lane_Mua", 6, dy=-14)

    # Pool 90S Coffee — Trưởng phòng Mua hàng
    p04 = ent.add("P04", "user", "P04 Phê duyệt đơn mua (Approve)", "Lane_QL", 5, dy=0)

    # Pool 90S Coffee — Kế toán
    p07 = ent.add(
        "P07", "service", "P07 Đối chiếu 3 bên & tạo hóa đơn NCC", "Lane_KT", 10,
        dy=-14, data_out=("DO_BILL", "Hóa đơn NCC (BILL)", "below"),
    )
    p08 = ent.add(
        "P08", "service", "P08 Xác nhận hóa đơn & ghi bút toán kho", "Lane_KT", 11,
        dy=-14, data_out=("DO_JE_P", "Bút toán Nợ 152 / Có 331", "below"),
    )
    p09 = ent.add("P09", "service", "P09 Ghi nhận thanh toán cho NCC", "Lane_KT", 12, dy=-14)
    e = ent.add("End_P2P", "end", "Hoàn tất mua hàng", "Lane_KT", 13, dy=-14)

    # Sequence Flows — Nhà cung cấp
    d.flow(n_start, p10)
    d.flow(p10, n_c_po)
    d.flow(n_c_po, p11)
    d.flow(p11, n_c_pay)
    d.flow(n_c_pay, n_end)

    # Sequence Flows — 90S Coffee
    d.flow(s, p01)
    d.flow(p01, p02, mode="right_down")
    d.flow(p02, c_q)
    d.flow(c_q, p03)
    d.flow(p03, g1)
    d.flow(g1, p04, "Có (≥ 10 triệu)", ldx=42)
    d.flow(g1, g1m, "Không (< 10 triệu)", ldy=-6)
    d.flow(p04, g1m, mode="right_up")
    d.flow(g1m, p05, mode="right_mid")
    d.flow(p05, g2)
    d.flow(g2, g2m, "Đủ", ldy=-8)
    d.flow(g2, p06, "Thiếu", mode="down_right", ldx=24, ldy=-10)
    d.flow(p06, g2m, mode="right_up")
    d.flow(g2m, p07)
    d.flow(p07, p08)
    d.flow(p08, p09)
    d.flow(p09, e)

    # Message Flows
    d.msg(p02, n_start, "Gửi RFQ")
    d.msg(p10, c_q, "Báo giá NCC")
    d.msg(g1m, n_c_po, "Gửi PO xác nhận", gap_dy=-10)
    d.msg(p11, p05, "Giao hàng & chứng từ", gap_dy=10)
    d.msg(p09, n_c_pay, "Chuyển khoản thanh toán", sdx=0, ddx=0)
    return d


# ==============================================================================
# 2. B4 / A4: QUY TRÌNH BÁN HÀNG (ORDER-TO-CASH) — ĐỒNG BỘ ODOO 20.0+e
#    (Chỉnh chuẩn từ Quy trình bán hàng.bpmn: có mã O01..O16, Delivered Qty,
#     Backorder, MTO -> Sản xuất, Return + Credit Note)
# ==============================================================================
def build_o2c():
    d = Diagram("O2C", "Quy trình Order-to-Cash (Bán hàng) - 90S Coffee")
    kh = d.pool("Pool_KH", "Khách hàng", [("Lane_KH", "Khách hàng")], {"Lane_KH": 265})
    ent = d.pool(
        "Pool_90S",
        "90S Coffee",
        [
            ("Lane_KD", "Kinh doanh"),
            ("Lane_Kho", "Kho"),
            ("Lane_SX", "Sản xuất"),
            ("Lane_KT", "Kế toán"),
        ],
        {"Lane_KD": 265, "Lane_Kho": 280, "Lane_SX": 165, "Lane_KT": 245},
    )

    # Pool Khách hàng
    ks = kh.add("K_Start", "start", "Phát sinh nhu cầu mua", "Lane_KH", 0, dy=-12)
    o12 = kh.add("O12", "task", "O12 Gửi yêu cầu đặt hàng", "Lane_KH", 1, dy=-12)
    k_cq = kh.add("K_CatchQ", "catch", "Nhận báo giá", "Lane_KH", 2, lab="above", dy=-12)
    gk1 = kh.add("GK1", "gw", "Chấp nhận báo giá?", "Lane_KH", 3, lab="above", dy=-12)
    ke_rej = kh.add("K_EndRej", "end", "Hủy mua hàng", "Lane_KH", 4, lab="below", dy=-76)
    o13 = kh.add("O13", "task", "O13 Yêu cầu điều chỉnh giá", "Lane_KH", 3, dy=76)
    o14 = kh.add("O14", "task", "O14 Xác nhận đặt hàng", "Lane_KH", 6, dy=-12)
    k_cd = kh.add("K_CatchDel", "catch", "Nhận hàng & hóa đơn", "Lane_KH", 10, lab="above", dy=-12)
    gk2 = kh.add("GK2", "gw", "Hàng đạt yêu cầu?", "Lane_KH", 11, lab="above", dy=-12)
    o15 = kh.add("O15", "task", "O15 Thanh toán hóa đơn", "Lane_KH", 13, dy=-12)
    ke1 = kh.add("K_End1", "end", "Hoàn tất mua hàng", "Lane_KH", 14, lab="above", dy=-12)
    o16 = kh.add("O16", "task", "O16 Yêu cầu & gửi trả hàng", "Lane_KH", 15, dy=74)
    k_ccn = kh.add("K_CatchCN", "catch", "Nhận Giấy báo có", "Lane_KH", 16, lab="above", dy=74)
    ke2 = kh.add("K_End2", "end", "Hoàn tất trả hàng", "Lane_KH", 17, lab="above", dy=74)

    # Pool 90S Coffee — Kinh doanh
    s = ent.add("Start_O2C", "start", "Nhận yêu cầu đặt hàng", "Lane_KD", 1, msg=True, dy=-18)
    o01 = ent.add(
        "O01", "service", "O01 Tạo & gửi báo giá", "Lane_KD", 2,
        dy=-18, data_out=("DO_QT", "Báo giá (Quotation)", "below"),
    )
    c_neg = ent.add("C_Neg", "catch", "Nhận yêu cầu thương lượng", "Lane_KD", 3, lab="below", dy=48)
    o02 = ent.add("O02", "user", "O02 Xem xét & cập nhật báo giá", "Lane_KD", 4, dy=48)
    g_neg = ent.add("G_Neg", "gw", "Đồng ý điều chỉnh?", "Lane_KD", 5, lab="below", dy=48)
    e_rej = ent.add("End_Rej", "end", "Hủy báo giá", "Lane_KD", 6, lab="below", dy=48)
    c_ok = ent.add("C_OK", "catch", "Nhận xác nhận từ khách", "Lane_KD", 6, lab="above", dy=-34)
    o03 = ent.add(
        "O03", "service", "O03 Xác nhận đơn bán hàng (SO)", "Lane_KD", 7,
        dy=10, data_out=("DO_SO", "Đơn bán hàng (SO)", "above"),
    )

    # Pool 90S Coffee — Kho
    o04 = ent.add("O04", "service", "O04 Kiểm tra khả năng đáp ứng kho", "Lane_Kho", 7, dy=-34)
    g1 = ent.add("G1", "gw", "Đủ tồn kho?", "Lane_Kho", 8, lab="above", dy=-34)
    g1m = ent.add("G1m", "gw", "", "Lane_Kho", 9, dy=-34)
    o06 = ent.add(
        "O06", "service", "O06 Xuất kho & xác nhận giao hàng", "Lane_Kho", 10,
        dy=-34, data_out=("DO_OUT", "Phiếu xuất kho (WH/OUT)", "below"),
    )
    g2 = ent.add("G2", "gw", "Giao đủ hàng?", "Lane_Kho", 11, lab="above", dy=-34)
    o07 = ent.add(
        "O07", "service", "O07 Tạo Backorder & giao phần còn lại", "Lane_Kho", 12,
        dy=18, data_out=("DO_OBO", "Phiếu giao Backorder", "below"),
    )
    g2m = ent.add("G2m", "gw", "", "Lane_Kho", 13, dy=-34)
    o10 = ent.add(
        "O10", "service", "O10 Tạo phiếu trả hàng & nhập lại kho", "Lane_Kho", 15,
        dy=-34, data_out=("DO_RET", "Phiếu trả hàng (WH/IN)", "below"),
    )

    # Pool 90S Coffee — Sản xuất (MTO)
    o05 = ent.add("O05", "call", "O05 Sản xuất theo đơn (MTO - B5)", "Lane_SX", 8, dy=0)

    # Pool 90S Coffee — Kế toán
    o08 = ent.add(
        "O08", "service", "O08 Tạo & xác nhận hóa đơn (theo SL giao)", "Lane_KT", 12,
        dy=-24, data_out=("DO_INV", "Hóa đơn & Bút toán COGS", "below"),
    )
    o09 = ent.add("O09", "service", "O09 Ghi nhận thu tiền khách hàng", "Lane_KT", 13, dy=-24)
    g3 = ent.add("G3", "gw", "Khách trả hàng?", "Lane_KT", 14, lab="below", dy=-24)
    e_ok = ent.add("End_O2C_OK", "end", "Hoàn tất đơn bán", "Lane_KT", 15, dy=42)
    o11 = ent.add(
        "O11", "service", "O11 Lập & xác nhận Giấy báo có", "Lane_KT", 16,
        dy=-24, data_out=("DO_CN", "Giấy báo có (Credit Note)", "below"),
    )
    e_ret = ent.add("End_O2C_Ret", "end", "Hoàn tất xử lý trả hàng", "Lane_KT", 17, dy=-24)

    # Sequence Flows — Khách hàng
    d.flow(ks, o12)
    d.flow(o12, k_cq)
    d.flow(k_cq, gk1)
    d.flow(gk1, ke_rej, "Từ chối", mode="up_right", ldy=-8)
    d.flow(gk1, o13, "Thương lượng", ldx=46)
    d.flow(gk1, o14, "Đồng ý", ldy=-8)
    d.flow(o14, k_cd)
    d.flow(k_cd, gk2)
    d.flow(gk2, o15, "Đạt", ldy=-8)
    d.flow(o15, ke1)
    d.flow(gk2, o16, "Trả hàng", mode="down_right", ldx=42)
    d.flow(o16, k_ccn)
    d.flow(k_ccn, ke2)

    # Sequence Flows — 90S Coffee
    d.flow(s, o01)
    d.flow(c_neg, o02)
    d.flow(o02, g_neg)
    d.flow(g_neg, e_rej, "Không", ldy=-8)
    d.flow(g_neg, o01, "Có (Gửi lại)", mode="back_loop_top", y_lane=(ent, "Lane_KD", 18), ldx=-110, ldy=-8)
    d.flow(c_ok, o03, mode="right_mid")
    d.flow(o03, o04)
    d.flow(o04, g1)
    d.flow(g1, g1m, "Đủ", ldy=-8)
    d.flow(g1, o05, "Thiếu (MTO)", ldx=40)
    d.flow(o05, g1m, mode="right_up")
    d.flow(g1m, o06)
    d.flow(o06, g2)
    d.flow(g2, g2m, "Giao đủ", ldy=-8)
    d.flow(g2, o07, "Giao thiếu", mode="down_right", ldx=28, ldy=-10)
    d.flow(o07, g2m, mode="right_up")
    d.flow(g2m, o08, mode="bottom_bypass", y_lane=(ent, "Lane_KT", 18))
    d.flow(o08, o09)
    d.flow(o09, g3)
    d.flow(g3, e_ok, "Không", mode="down_right", ldx=22, ldy=-8)
    d.flow(g3, o10, "Có (Trả hàng)", mode="right_mid", mx_from_dst=22, ldx=42)
    d.flow(o10, o11, mode="right_mid", mx_from_dst=22)
    d.flow(o11, e_ret)

    # Message Flows
    d.msg(o12, s, "Yêu cầu đặt hàng")
    d.msg(o01, k_cq, "Báo giá")
    d.msg(o13, c_neg, "Thương lượng giá")
    d.msg(o14, c_ok, "Xác nhận đặt hàng")
    d.msg(o06, k_cd, "Giao hàng", gap_dy=-10)
    d.msg(o15, o09, "Thanh toán", gap_dy=12)
    d.msg(o16, o10, "Hàng trả lại", gap_dy=-10)
    d.msg(o11, k_ccn, "Gửi Giấy báo có", gap_dy=12)
    return d


# ==============================================================================
# 3. B5 / A5: QUY TRÌNH SẢN XUẤT (MANUFACTURING) — ĐỒNG BỘ ODOO 20.0+e
# ==============================================================================
def build_mrp():
    d = Diagram("SanXuat", "Quy trình Sản xuất (Manufacturing) - 90S Coffee")
    ent = d.pool(
        "Pool_90S",
        "90S Coffee",
        [
            ("Lane_KH", "Kế hoạch sản xuất"),
            ("Lane_Kho", "Kho"),
            ("Lane_SX", "Xưởng sản xuất"),
            ("Lane_QC", "Kiểm soát chất lượng (QC)"),
        ],
        {"Lane_KH": 225, "Lane_Kho": 225, "Lane_SX": 275, "Lane_QC": 215},
    )

    # Kế hoạch sản xuất
    s = ent.add("Start_MRP", "start", "Nhu cầu SX (MTO / Kế hoạch)", "Lane_KH", 0, dy=-14)
    m01 = ent.add(
        "M01", "service", "M01 Tạo lệnh sản xuất & chọn BoM", "Lane_KH", 1,
        dy=-14, data_out=("DO_MO", "Lệnh sản xuất (MO)", "below"),
    )
    m02 = ent.add("M02", "service", "M02 Kiểm tra định mức & tồn NVL", "Lane_KH", 2, dy=-14)
    g1 = ent.add("G1", "gw", "Đủ NVL / Bán thành phẩm?", "Lane_KH", 3, lab="above", dy=-14)
    g1m = ent.add("G1m", "gw", "", "Lane_KH", 5, dy=-14)
    m04 = ent.add(
        "M04", "service", "M04 Xác nhận MO & gán số lô (Lot)", "Lane_KH", 6,
        dy=-14, data_out=("DO_LOT", "Số lô (LOT-...)", "right"),
    )
    m10 = ent.add(
        "M10", "service", "M10 Phân tích giá thành (MO Overview)", "Lane_KH", 12,
        dy=-14, data_out=("DO_COST", "Bảng giá thành SX", "below"),
    )
    e = ent.add("End_MRP", "end", "Hoàn tất sản xuất", "Lane_KH", 13, dy=-14)

    # Kho
    m03 = ent.add("M03", "call", "M03 Mua bổ sung NVL (P2P - B3)", "Lane_Kho", 4, dy=-14)
    m05 = ent.add(
        "M05", "service", "M05 Cấp phát NVL sang xưởng", "Lane_Kho", 6,
        dy=-14, data_out=("DO_ISS", "Phiếu xuất NVL", "below"),
    )
    m09 = ent.add(
        "M09", "service", "M09 Hoàn tất MO & nhập kho thành phẩm", "Lane_Kho", 11,
        dy=14, data_out=("DO_FG", "Nhập kho Thành phẩm", "above"),
    )

    # Xưởng sản xuất
    m06 = ent.add(
        "M06", "user", "M06 Chạy công đoạn Rang & Đóng gói", "Lane_SX", 7,
        dy=-34, data_out=("DO_WO", "Work Orders (Start→Done)", "below"),
    )
    g_sc = ent.add("G_SC", "gw", "Có NVL hỏng / hao hụt?", "Lane_SX", 8, lab="above", dy=-34)
    m07 = ent.add(
        "M07", "service", "M07 Ghi nhận phiếu phế phẩm (Scrap)", "Lane_SX", 9,
        dy=18, data_out=("DO_SP", "Phiếu Scrap (SP)", "below"),
    )
    g_scm = ent.add("G_SCm", "gw", "", "Lane_SX", 10, dy=-34)

    # Kiểm soát chất lượng (QC)
    m08 = ent.add("M08", "user", "M08 Thực hiện công đoạn kiểm tra QC", "Lane_QC", 10, dy=-14)
    g2 = ent.add("G2", "gw", "Thành phẩm đạt QC?", "Lane_QC", 11, lab="below", dy=-14)
    m08b = ent.add("M08b", "service", "M08b Ghi nhận phế phẩm lỗi (Scrap)", "Lane_QC", 12, dy=-14)
    e_fail = ent.add("End_Fail", "end", "Hủy mẻ lỗi", "Lane_QC", 13, dy=-14)

    # Sequence Flows
    d.flow(s, m01)
    d.flow(m01, m02)
    d.flow(m02, g1)
    d.flow(g1, g1m, "Đủ", ldy=-8)
    d.flow(g1, m03, "Thiếu NVL", mode="down_right", ldx=32, ldy=-10)
    d.flow(m03, g1m, mode="right_up")
    d.flow(g1m, m04)
    d.flow(m04, m05)
    d.flow(m05, m06, mode="right_mid")
    d.flow(m06, g_sc)
    d.flow(g_sc, g_scm, "Không", ldy=-8)
    d.flow(g_sc, m07, "Có hao hụt", mode="down_right", ldx=32, ldy=-10)
    d.flow(m07, g_scm, mode="right_up")
    d.flow(g_scm, m08)
    d.flow(m08, g2)
    d.flow(g2, m09, "Đạt QC", ldx=32)
    d.flow(g2, m08b, "Không đạt", ldy=-8)
    d.flow(m08b, e_fail)
    d.flow(m09, m10, mode="right_mid")
    d.flow(m10, e)
    return d


# ==============================================================================
# 4. A6: QUY TRÌNH KHO VÀ KẾ TOÁN (INVENTORY & ACCOUNTING) — ĐỒNG BỘ ODOO 20.0+e
# ==============================================================================
def build_inv_acc():
    d = Diagram("Kho_KeToan", "Quy trình Kho và Kế toán (A6) - 90S Coffee")
    ent = d.pool(
        "Pool_90S",
        "90S Coffee",
        [
            ("Lane_KT", "Kế toán"),
            ("Lane_Kho", "Kho vận"),
            ("Lane_SX", "Xưởng sản xuất"),
        ],
        {"Lane_KT": 235, "Lane_Kho": 265, "Lane_SX": 230},
    )

    # Kế toán (setup + valuation + inventory adjustment entry)
    s = ent.add("Start_A6", "start", "Khởi tạo & vận hành kho - kế toán", "Lane_KT", 0, dy=-22)
    k01 = ent.add(
        "K01", "service", "K01 Cấu hình Perpetual (at invoicing) & AVCO", "Lane_KT", 1,
        dy=-22, data_out=("DO_CFG", "Cài đặt Định giá tồn kho", "below"),
    )
    g0 = ent.add("G0", "gw", "Loại nghiệp vụ?", "Lane_KT", 2, lab="above", dy=-22)

    # Nhánh 1: Hạch toán hóa đơn mua / bán (Lane Kế toán, col 3..5)
    k07 = ent.add("K07", "service", "K07 Xác nhận hóa đơn NCC / hóa đơn bán", "Lane_KT", 3, dy=-22)
    k08 = ent.add(
        "K08", "service", "K08 Tự động ghi sổ tồn kho & COGS", "Lane_KT", 4,
        dy=-22, data_out=("DO_COGS", "Bút toán 152/155 & 632", "below"),
    )
    e1 = ent.add("End_JE", "end", "Hoàn tất ghi sổ", "Lane_KT", 5, dy=-22)

    # Nhánh 2: Kiểm kê định kỳ (Lane Kho vận col 3..5 -> Kế toán col 6 -> End col 7)
    k04 = ent.add("K04", "user", "K04 Kiểm đếm tồn kho thực tế định kỳ", "Lane_Kho", 3, dy=-34)
    g2 = ent.add("G2", "gw", "Có chênh lệch tồn?", "Lane_Kho", 4, lab="above", dy=-34)
    k05 = ent.add(
        "K05", "service", "K05 Áp dụng điều chỉnh kiểm kê (Apply)", "Lane_Kho", 5,
        dy=-34, data_out=("DO_ADJ", "Phiếu điều chỉnh kho", "below"),
    )
    k06 = ent.add("K06", "service", "K06 Kiểm tra bút toán chênh lệch kho", "Lane_KT", 6, dy=-22)
    e2 = ent.add("End_Adj", "end", "Hoàn tất kiểm kê", "Lane_Kho", 7, dy=-34)

    # Nhánh 3: Chuyển kho nội bộ (Lane Xưởng sản xuất col 3..6)
    k02 = ent.add(
        "K02", "service", "K02 Tạo phiếu chuyển kho nội bộ", "Lane_SX", 3,
        dy=-26, data_out=("DO_INT", "Phiếu chuyển kho (WH/INT)", "below"),
    )
    k03 = ent.add("K03", "user", "K03 Xuất & xác nhận nhận hàng tại xưởng", "Lane_SX", 5, dy=-26)
    e3 = ent.add("End_Int", "end", "Hoàn tất chuyển kho", "Lane_SX", 6, dy=-26)

    # Flows
    d.flow(s, k01)
    d.flow(k01, g0)
    d.flow(g0, k07, "Hóa đơn mua / bán", ldy=-8)
    d.flow(k07, k08)
    d.flow(k08, e1)

    d.flow(g0, k04, "Kiểm kê định kỳ", mode="down_right", ldx=-8, ldy=-12)
    d.flow(k04, g2)
    d.flow(g2, k05, "Có chênh lệch", ldy=-8)
    d.flow(g2, e2, "Khớp tồn", mode="bottom_bypass", y_lane=(ent, "Lane_Kho", 242), ldy=-10)
    d.flow(k05, k06, mode="right_mid")
    d.flow(k06, e2, mode="right_mid")

    d.flow(g0, k02, "Chuyển kho nội bộ", mode="down_right", ldx=-8, ldy=-12)
    d.flow(k02, k03)
    d.flow(k03, e3)
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    targets = [
        ("P2P", build_p2p),
        ("O2C", build_o2c),
        ("SanXuat", build_mrp),
        ("Kho_KeToan", build_inv_acc),
    ]
    for name, fn in targets:
        d = fn()
        xml = d.to_xml()
        bpmn_path = OUT / f"Nhom01_QuyTrinh_{name}.bpmn"
        png_path = OUT / f"Nhom01_QuyTrinh_{name}.png"
        bpmn_path.write_text(xml, encoding="utf-8")
        d.to_png(png_path)
        stats[name] = {
            "nodes": sum(len(p.nodes) for p in d.pools),
            "flows": len(d.flows),
            "msgs": len(d.msgs),
            "size": f"{int(d.width)}x{int(d.height)}",
        }

    # Đồng bộ bản "Quy trình bán hàng.bpmn" & ".png" theo O2C mới
    shutil.copyfile(OUT / "Nhom01_QuyTrinh_O2C.bpmn", OUT / "Quy trình bán hàng.bpmn")
    shutil.copyfile(OUT / "Nhom01_QuyTrinh_O2C.png", OUT / "Quy trình bán hàng.png")

    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
