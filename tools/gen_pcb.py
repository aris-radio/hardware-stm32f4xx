#!/usr/bin/env python3
"""Builds arisr-module.kicad_pcb from the netlist. Run it with the Python of KiCad 8 (see build.sh).

  gen_pcb.py place     placement, hand-drawn RF lines, zones -> .kicad_pcb and work/board.dsn
  gen_pcb.py finish    imports work/board.ses, restores the RF lines, adds stitching vias, fills
"""
import json, math, os, sys
import pcbnew
from ksym import parse, get

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); WORK = ROOT + "/work"
PCB, PRO, NET = ROOT + "/arisr-module.kicad_pcb", ROOT + "/arisr-module.kicad_pro", ROOT + "/outputs/arisr-module.net"
FPS = os.environ.get("KICAD_SHARE", "/Applications/KiCad/KiCad.app/Contents/SharedSupport") + "/footprints/"
W, H, X0, Y0 = 78.5, 40.0, 100.0, 60.0
mm, F, B = pcbnew.FromMM, pcbnew.F_Cu, pcbnew.B_Cu
P = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
RF_W = 0.38                       # 50 ohm grounded coplanar, gap 0.2, 0.21 mm prepreg (JLC04161H-7628): rf_match.py

PLACE = {  # x, y, rotation
    "J1": (3.7, 20, 270), "U5": (11.6, 20, 0), "R1": (10, 16.4, 0), "R2": (10, 23.8, 0), "F1": (9.4, 10.2, 0), "D1": (15.4, 5, 180), "C1": (20.4, 5, 90),
    "U4": (15.4, 10.5, 0), "C2": (18.9, 10.5, 90), "C3": (20.4, 10.5, 90), "U3": (18.6, 20.3, 0), "C4": (23.2, 15.6, 90),
    "R4": (13.0, 29.5, 90), "Q1": (16, 29.5, 0), "Q2": (21, 29.5, 0), "R5": (24.2, 29.5, 90),
    "D2": (9.0, 37, 0), "D3": (13.4, 37, 0), "D4": (17.8, 37, 0), "D5": (22.2, 37, 0), "R3": (9.0, 34.8, 180), "R8": (13.4, 34.8, 180), "R9": (17.8, 34.8, 0), "R10": (22.2, 34.8, 0),
    "U1": (33, 20, 90), "C5": (30.0, 14.2, 90), "C8": (28.4, 14.2, 90), "C6": (38.6, 16.6, 0), "C11": (39.2, 18.3, 0), "C7": (27.6, 22.9, 180), "C9": (34.3, 26.0, 270), "C10": (35.4, 26.0, 270), "C12": (39.4, 28.0, 0),
    "X1": (30.4, 29.6, 0), "C13": (26.0, 30.8, 90), "C14": (34.8, 28.9, 270), "R6": (26.6, 24.6, 0), "R7": (40.2, 21.2, 0),
    "SW1": (27.6, 36.4, 0), "SW2": (33.4, 36.4, 0), "SW3": (39.2, 36.4, 0),
    "J2": (25.2, 5.2, 90), "J3": (39.6, 2.8, 90), "J4": (45, 37.4, 90), "U7": (29.4, 9.8, 90), "R11": (42.4, 34.0, 90), "R12": (42.4, 31.5, 90),
    "U2": (46, 19, 270), "X2": (43.4, 11.9, 90), "C15": (46.1, 11.4, 90), "C16": (40.9, 11.2, 90), "C22": (45.6, 14.0, 90), "C18": (46.7, 13.7, 90), "C21": (47.9, 14.0, 90),
    "C19": (41.6, 21.6, 270), "C20": (52.6, 20.48, 270), "R13": (39.6, 24.6, 0), "FB1": (49.6, 9.0, 0), "C17": (53.4, 9.0, 0),
    "L1": (50.6, 18.18, 90), "C24": (50.6, 20.48, 270), "C23": (51.6, 20.48, 270),
    "C27": (52.0, 17.7, 0), "L2": (54.0, 17.7, 0), "C28": (55.4, 17.22, 90), "L3": (56.8, 17.7, 0), "C29": (56.8, 16.55, 0), "C30": (58.2, 17.22, 90), "U6": (60.8, 18.35, 0),
    "C31": (49.4, 23.78, 270), "L4": (50.8, 23.3, 0), "C32": (52.2, 23.78, 270), "C33": (53.6, 23.3, 0),
    "C25": (62.2, 15.9, 90), "C26": (62.2, 20.8, 270), "R14": (63.6, 20.8, 90),
    "C34": (64.2, 18.35, 0), "C35": (65.6, 18.83, 270), "L5": (67.0, 18.35, 0), "C36": (68.4, 18.83, 270), "J5": (70.9, 18.35, 0),
    "H1": (3, 3, 0), "H2": (71, 3, 0), "H3": (3, 37, 0), "H4": (71, 37, 0)}
RF = [("PA_BOOST", [(48.99, 17.7), (51.52, 17.7)]), ("Net-(C27-Pad2)", [(52.48, 17.7), (53.52, 17.7)]),
      ("Net-(C28-Pad1)", [(54.48, 17.7), (56.32, 17.7), (56.32, 16.55)]), ("RF_TX", [(57.28, 16.55), (57.28, 17.7), (59.85, 17.7)]),
      ("RFI_HF", [(47.95, 21.99), (47.95, 22.7), (48.55, 23.3), (50.32, 23.3)]), ("Net-(C32-Pad1)", [(51.28, 23.3), (53.12, 23.3)]),
      ("RF_RX", [(54.08, 23.3), (55.2, 23.3), (58.9, 19.6), (58.9, 19.0), (59.85, 19.0)]),
      ("RF_COM", [(61.75, 18.35), (63.72, 18.35)]), ("Net-(C34-Pad2)", [(64.68, 18.35), (66.52, 18.35)]), ("ANT", [(67.48, 18.35), (69.85, 18.35)]),
      ("VR_PA", [(48.99, 19.0), (50.26, 19.0), (50.6, 18.66), (50.6, 20.0), (51.6, 20.0)])]

DX = 4.5                          # room for the bus between both chips: moves the whole radio section
for ref in "U2 X2 C15 C16 C22 C18 C21 C19 C20 R13 L1 C24 C23 C27 L2 C28 L3 C29 C30 U6 C31 L4 C32 C33 C25 C26 R14 C34 C35 L5 C36 J5 H2 H4".split():
    PLACE[ref] = (round(PLACE[ref][0] + DX, 4), *PLACE[ref][1:])
RF = [(n, [(round(x + DX, 4), y) for x, y in pts]) for n, pts in RF]
PAD_X, SW_L, SW_R = 48.99 + DX, 59.85 + DX, 61.75 + DX


def rf_tracks(b):
    codes = {n: b.FindNet(n if n.startswith("Net-") else "/" + n) for n, _ in RF}
    old = [t for t in b.GetTracks() if t.GetNetname().lstrip("/") in codes]
    for t in old: b.Delete(t)
    for name, pts in RF:
        code = codes[name]
        for p, q in zip(pts, pts[1:]):
            near = any(abs(z[0] - PAD_X) < .01 or abs(z[1] - 21.99) < .01 or abs(z[0] - SW_L) < .01 or abs(z[0] - SW_R) < .01 for z in (p, q))
            cuts = [(p, q, RF_W)]
            if near:                            # neck down in front of the 0.3 mm pads
                L = math.dist(p, q); s = min(0.8, L)
                a_pad = any(abs(p[0] - v) < .01 for v in (PAD_X, SW_L, SW_R)) or abs(p[1] - 21.99) < .01
                if s < L:
                    m = [p[i] + (q[i] - p[i]) * (s if a_pad else L - s) / L for i in (0, 1)]
                    cuts = [(p, m, .3 if a_pad else RF_W), (m, q, RF_W if a_pad else .3)]
                else: cuts = [(p, q, .3)]
            for a, c, w in cuts:
                t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(F); t.SetNet(code); t.SetLocked(True); b.Add(t)


V33 = [(.4, .4), (49.5, .4), (49.5, 10), (43.3, 10), (43.3, 27.5), (52, 27.5), (52, H - .4), (.4, H - .4)]      # +3V3 on the power layer


def plane(x, y):
    """Net of the power layer at a point, None close to the split."""
    edge = 49.5 if y < 10 else 43.3 if y < 27.5 else 52
    if min(abs(x - edge), abs(y - 10) if 43 < x < 50 else 9, abs(y - 27.5) if 43 < x < 52.3 else 9) < .55: return None
    return "+3V3" if x < edge else "/+3V3_RF"


class Vias:
    """Adds vias only where they touch nothing of another net."""

    def __init__(self, b): self.b, self.items, self.pads = b, list(b.GetTracks()), list(b.GetPads())

    def clear(self, shape, net, need, layers=(F, B)):
        for l in layers:
            for t in self.items:
                if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T: continue
                if (t.Type() == pcbnew.PCB_VIA_T or t.IsOnLayer(l)) and t.GetEffectiveShape(l).Collide(shape, mm(need)): return False
            for q in self.pads:
                if q.GetNetname() == net and len(layers) == 1: continue
                if (q.IsOnLayer(l) or q.GetDrillSize().x) and q.GetEffectiveShape(l).Collide(shape, mm(need)): return False
        return True

    def add(self, x, y, net, need=.21, force=False, d=.6):
        if not force:
            if not (.9 < x < W - .9 and .9 < y < H - .9) or (69.6 + DX < x < 72.6 + DX and 16.4 < y < 20.3): return False    # U.FL keepout
            if not self.clear(pcbnew.SHAPE_CIRCLE(P(x, y), mm(d / 2)), net, need): return False
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(P(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(.3)); v.SetNet(self.b.FindNet(net)); v.SetLocked(True); self.b.Add(v); self.items.append(v); return True

    def fanout(self):
        """Every surface pad on GND or +3V3 gets its own via to the plane."""
        for ref, step in (("U1", 1.5), ("U2", 1.45)):
            x, y, _ = PLACE[ref]
            for i in (-1, 0, 1):
                for j in (-1, 0, 1): self.add(x + i * step, y + j * step, "GND", force=True)
        failed = []
        for p in sorted(self.pads, key=lambda p: p.GetParentFootprint().GetReference() != "U2"):
            net, ref = p.GetNetname(), p.GetParentFootprint().GetReference()
            if net not in ("GND", "+3V3", "/+3V3_RF") or p.GetDrillSize().x or p.GetSize().x > mm(4): continue
            cx, cy = p.GetPosition().x / 1e6 - X0, p.GetPosition().y / 1e6 - Y0
            if ref == "U1" or ref == "U2" and net == "GND": continue                   # joined to the exposed pad by the pour
            done = False
            for d in (.65, .75, .85, 1.0, 1.15, 1.3, 1.5, 1.8, 2.2):
                for k in range(16):
                    a = k * math.pi / 8; x, y = cx + d * math.cos(a), cy + d * math.sin(a)
                    if net != "GND" and net != plane(x, y): continue
                    seg = pcbnew.SHAPE_SEGMENT(P(cx, cy), P(x, y), mm(.25))
                    if not self.clear(seg, net, .16, (F,)): continue
                    if self.add(x, y, net, .16, d=.55):
                        t = pcbnew.PCB_TRACK(self.b); t.SetStart(P(cx, cy)); t.SetEnd(P(x, y)); t.SetWidth(mm(.25)); t.SetLayer(F); t.SetNet(self.b.FindNet(net)); t.SetLocked(True)
                        self.b.Add(t); self.items.append(t); done = True; break
                if done: break
            if not done: failed.append("%s.%s %s" % (ref, p.GetNumber(), net))
        print("no room for a via at:", failed)


def zone(b, layers, net, prio, pts, clearance=0.2, name=""):
    z = pcbnew.ZONE(b); ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(X0 + x), mm(Y0 + y))
    z.SetLocalClearance(mm(clearance)); z.SetMinThickness(mm(0.2)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z); return z


def text(b, s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * .15)); t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)


def project():
    cls = lambda name, w, c, v=.6, d=.3: {"name": name, "track_width": w, "clearance": c, "via_diameter": v, "via_drill": d, "microvia_diameter": .3, "microvia_drill": .1, "diff_pair_width": .2, "diff_pair_gap": .15, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "diff_pair_via_gap": .25}
    pats = [{"netclass": "Power", "pattern": p} for p in ("+3V3", "/VIN", "/VBUS*", "/+3V3_RF")] + [{"netclass": "RF", "pattern": p} for p in ("/RF_TX", "/RF_RX", "/RF_COM", "/ANT", "/PA_BOOST", "/RFI_HF")]
    pro = {"board": {"design_settings": {"rules": {"min_clearance": .13, "min_track_width": .15, "min_via_diameter": .5, "min_through_hole_diameter": .3, "min_via_annular_width": .1, "min_hole_to_hole": .25, "min_hole_clearance": .19, "min_copper_edge_clearance": .3, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0.0}}},
           "meta": {"filename": "arisr-module.kicad_pro", "version": 1},
           "net_settings": {"classes": [cls("Default", .18, .15, .5, .3), cls("Power", .4, .15), cls("RF", RF_W, .2)], "meta": {"version": 3}, "netclass_patterns": pats}}
    json.dump(pro, open(PRO, "w"), indent=2)


def place():
    project()
    if os.path.exists(PCB): os.remove(PCB)
    b = pcbnew.NewBoard(PCB); b.SetCopperLayerCount(4)
    for l, nm in ((pcbnew.In1_Cu, "GND.Cu"), (pcbnew.In2_Cu, "PWR.Cu")): b.SetLayerName(l, nm); b.SetLayerType(l, pcbnew.LT_POWER)
    root = parse(open(NET, encoding="utf-8").read()); q = lambda s: s.strip('"')
    nets = {}
    for n in get(root, "nets")[1:]:
        name = q(get(n, "name")[1]); ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
        for x in n:
            if x[0] == "node": nets[q(get(x, "ref")[1]), q(get(x, "pin")[1])] = ni
    for c in get(root, "components")[1:]:
        ref, val = q(get(c, "ref")[1]), q(get(c, "value")[1]); lib, name = q(get(c, "footprint")[1]).split(":")
        fp = pcbnew.FootprintLoad(FPS + lib + ".pretty", name)
        for i, model in enumerate(fp.Models()):             # KiCad 8 has no 3D model for this variant; the body is the same
            if "QFN-48-1EP_7x7mm_P0.5mm_EP5.6" in model.m_Filename: model.m_Filename = model.m_Filename.replace("EP5.6x5.6", "EP5.15x5.15"); fp.Models()[i] = model
        fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(val)
        fp.SetPath(pcbnew.KIID_PATH("/" + q(get(c, "tstamps")[1])))
        props = [q(get(p, "name")[1]) for p in c if isinstance(p, list) and p[0] == "property"]
        a = fp.GetAttributes()
        if "dnp" in props: a |= pcbnew.FP_DNP
        if "exclude_from_bom" in props: a |= pcbnew.FP_EXCLUDE_FROM_BOM
        fp.SetAttributes(a)
        for fld in (get(c, "fields") or [])[1:]:
            k = q(get(fld, "name")[1])
            if k not in ("Footprint", "Datasheet", "Description"): fp.SetField(k, q(fld[-1]) if not isinstance(fld[-1], list) else ""); fl = fp.GetFieldByName(k); fl.SetVisible(False); fl.SetLayer(pcbnew.F_Fab)
        x, y, r = PLACE[ref]; b.Add(fp); fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(r)
        for p in fp.Pads():
            if (ref, p.GetNumber()) in nets: p.SetNet(nets[ref, p.GetNumber()])
        t = fp.Reference(); small = name.startswith(("C_0402", "R_0402", "L_0402"))
        t.SetTextSize(pcbnew.VECTOR2I(mm(.6 if small else .8), mm(.6 if small else .8))); t.SetTextThickness(mm(.1 if small else .12))
        fp.Reference().SetLayer(pcbnew.F_Fab if small or ref[0] in "HDFJ" or ref.startswith(("SW", "FB")) or ref in ("U2", "X2", "C1", "C2", "C8", "C11", "C17") else pcbnew.F_SilkS)
        for g in list(fp.GraphicalItems()):              # tidy: no silkscreen over the board edge
            if ref == "J1" and g.GetLayer() == pcbnew.F_SilkS and g.GetBoundingBox().GetLeft() < mm(X0 + .3): fp.Remove(g)
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); s.SetStart(P(0, 0)); s.SetEnd(P(W, H)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(.1)); b.Add(s)
    full = [(.4, .4), (W - .4, .4), (W - .4, H - .4), (.4, H - .4)]
    zone(b, [F], "GND", 0, full, name="GND top"); zone(b, [pcbnew.In1_Cu], "GND", 0, full, name="GND plane"); zone(b, [B], "GND", 0, full, name="GND bottom")
    zone(b, [pcbnew.In2_Cu], "+3V3", 1, V33, name="3V3"); zone(b, [pcbnew.In2_Cu], "/+3V3_RF", 0, full, name="3V3 RF")
    rf_tracks(b); Vias(b).fanout()
    for s, x, y, z, r in [("ARISR LoRa", 63.5, 5.2, 1.6, 0), ("STM32F411 + SX1276", 63.5, 7.4, .9, 0), ("rev A   CERN-OHL-S", 63.5, 9, .8, 0), ("ANT", 75.1, 14.8, .9, 0), ("HOST", 21.9, 1.5, .9, 0), ("SWD", 53.2, 2.8, .9, 0), ("RADIO2 / I2C", 51, 32.4, .8, 0),
                          ("RST", 27.6, 33.6, .8, 0), ("BOOT", 33.4, 33.6, .8, 0), ("USER", 39.2, 33.6, .8, 0), ("PWR", 9, 38.8, .8, 0), ("ST", 13.4, 38.8, .8, 0), ("TX", 17.8, 38.8, .8, 0), ("RX", 22.2, 38.8, .8, 0)]: text(b, s, x, y, z, rot=r)
    back = [("J2", "1 VIN  3 GND  5 NSS  7 MISO  9 RST", 29.6, 8.0), ("", "2 3V3  4 IRQ  6 SCK  8 MOSI  10 GND", 29.6, 9.4), ("J3", "3V3 DIO CLK RST GND", 44.7, 5.2), ("J4", "1 3V3 3 SCK 5 MOSI 7 RST 9 SCL", 50.2, 31), ("", "2 GND 4 MISO 6 NSS 8 DIO0 10 SDA", 50.2, 32.4), ("", "Connect an antenna before transmitting", 58, 25), ("", "github.com/aris-radio", 14, 20)]
    for _, s, x, y in back: text(b, s, x, y, .8, pcbnew.B_SilkS)
    pcbnew.SaveBoard(PCB, b)
    os.makedirs(WORK, exist_ok=True)
    b = pcbnew.LoadBoard(PCB); print("dsn", pcbnew.ExportSpecctraDSN(b, WORK + "/board.dsn"))


def finish():
    b = pcbnew.LoadBoard(PCB); print("ses", pcbnew.ImportSpecctraSES(b, WORK + "/" + (sys.argv[2] if len(sys.argv) > 2 else "board.ses"))); rf_tracks(b)
    vs = Vias(b); via = lambda x, y, need=.21: vs.add(x, y, "GND", need)
    k = 0
    for pts in [p for n, p in RF if n != "VR_PA"]:             # fence along the RF lines, < lambda/20 at the 3rd harmonic
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            L = math.dist((x1, y1), (x2, y2)); m = int(L / .5) + 1
            for i in range(m + 1):
                x, y = x1 + (x2 - x1) * i / m, y1 + (y2 - y1) * i / m; nx, ny = -(y2 - y1) / L, (x2 - x1) / L
                for s in (1, -1):
                    for d in (.75, .95, 1.2, 1.5): 
                        if via(x + nx * d * s, y + ny * d * s): k += 1; break
    for i in range(int(W / 2.5)):
        for j in range(int(H / 2.5)): k += via(1.25 + 2.5 * i, 1.25 + 2.5 * j, .25)
    print("stitching vias", k)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(PCB, b)


{"place": place, "finish": finish}[sys.argv[1]]()
