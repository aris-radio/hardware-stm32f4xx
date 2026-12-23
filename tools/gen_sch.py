#!/usr/bin/env python3
"""Writes arisr-module.kicad_sch. The schematic is generated so that the pin map, the BOM and the firmware stay in step."""
import math, os, sys, uuid
from ksym import Library, dump

HERE = os.path.dirname(os.path.abspath(__file__))
SHARE = os.environ.get("KICAD_SHARE", "/Applications/KiCad/KiCad.app/Contents/SharedSupport")
LIB = Library(SHARE + "/symbols")
NAME, ROOT = "arisr-module", str(uuid.uuid5(uuid.NAMESPACE_URL, "aris-radio/hardware-stm32f4xx"))
uid = lambda *a: str(uuid.uuid5(uuid.UUID(ROOT), "/".join(map(str, a))))
C4, R4, L4 = "Capacitor_SMD:C_0402_1005Metric", "Resistor_SMD:R_0402_1005Metric", "Inductor_SMD:L_0402_1005Metric"
C6 = "Capacitor_SMD:C_0603_1608Metric"

out, libs, pos, count = [], {}, {}, [0]
f = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")
n = lambda: count.__setitem__(0, count[0] + 1) or count[0]


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        out.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))' % (*map(f, a + b), uid("w", n())))


def junction(p): out.append('(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (f(p[0]), f(p[1]), uid("j", n())))


def label(net, p, angle):
    just = "right" if angle in (180, 270) else "left"
    out.append('(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))' % (net, f(p[0]), f(p[1]), angle, just, uid("l", n())))


def text(s, x, y, size=2.5):
    out.append('(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s) bold) (justify left bottom)) (uuid "%s"))' % (s, f(x), f(y), size, size, uid("t", n())))


def symbol(ref, lib_id, value, x, y, rot=0, fp="", mpn="", dnp=False, bom=True, hide_ref=False, ds=None):
    folder = HERE + "/.." if lib_id.startswith("aris:") else None
    s = libs.setdefault(lib_id, LIB.symbol(lib_id, folder))
    pins = LIB.pins(s)
    c, sn = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    pos[ref] = {k: (x + v[2] * c - v[3] * sn, y - (v[2] * sn + v[3] * c), (v[4] + 180 + rot) % 360) for k, v in pins.items()}
    props = {p[1].strip('"'): p for p in s if p[0] == "property"}
    two = len(pins) == 2 and lib_id.split(":")[0] == "Device"
    def place(key, dy):
        if two and rot % 180 == 0: return (x + 2.54, y + dy * 1.27, "left") if "LED" not in lib_id and "D_" not in lib_id else (x, y + dy * 3.0, None)
        if two: return (x, y + dy * 2.9, None)
        ys = [v[3] for v in pins.values()]
        i = 0 if dy < 0 else 2.2
        if ref[0] == "U": return (x - 2.0, y - min(ys) - 1.0 + i, "right")
        if ref[0] == "Q": return (x + 4.2, y - 1.0 + i, "left")
        if ref[0] == "X": return (x + 2.2, y + 4.4 + i, "left")
        if ref[0:2] == "SW": return (x, y - 3.4 if dy < 0 else y + 2.6, None)
        at = next(q for q in props[key] if q[0] == "at")
        return (x + float(at[1]), y - float(at[2]), None)
    def prop(k, v, px, py, hide, just=None):
        ang = 90 if two and rot % 180 else 0
        return '(property "%s" "%s" (at %s %s %d) (effects (font (size 1.27 1.27))%s%s))' % (k, v, f(px), f(py), ang, " (justify %s)" % just if just else "", " hide" if hide else "")
    a, b = place("Reference", -1), place("Value", 1)
    power = lib_id.startswith("power:")
    datasheet = ds if ds is not None else (props.get("Datasheet", [0, 0, '"~"'])[2].strip('"') or "~")
    out.append('(symbol (lib_id "%s") (at %s %s %d) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s) (uuid "%s")\n  %s\n  %s\n  %s\n  %s\n  %s\n  %s\n  (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))' % (
        lib_id, f(x), f(y), rot, "yes" if bom and not power else "no", "yes" if dnp else "no", uid("s", ref),
        prop("Reference", ref, a[0], a[1], power or hide_ref, a[2]), prop("Value", value, b[0], b[1], lib_id == "power:PWR_FLAG", b[2]),
        prop("Footprint", fp, x, y, True), prop("Datasheet", datasheet, x, y, True), prop("MPN", mpn, x, y, True) if mpn else "",
        " ".join('(pin "%s" (uuid "%s"))' % (k, uid("p", ref, k)) for k in pins), NAME, ROOT, ref))
    return pos[ref]


def tap(p, ang, net, stub=2.54):
    """Ends a pin that points towards ang with a power symbol, a label or a no-connect mark."""
    if net is None:
        out.append('(no_connect (at %s %s) (uuid "%s"))' % (f(p[0]), f(p[1]), uid("n", n()))); return
    q = (p[0] + stub * round(math.cos(math.radians(ang))), p[1] - stub * round(math.sin(math.radians(ang))))
    if stub: wire(p, q)
    if net == "GND": symbol("#PWR%03d" % n(), "power:GND", "GND", *q, rot=(ang + 90) % 360)
    elif net == "+3V3": symbol("#PWR%03d" % n(), "power:+3V3", "+3V3", *q, rot=(ang - 90) % 360)
    else: label(net, q, ang)


def comp(ref, lib_id, value, x, y, nets, rot=0, stub=2.54, **kw):
    pins = symbol(ref, lib_id, value, x, y, rot, **kw)
    done, types = {}, {k: v[1] for k, v in LIB.pins(libs[lib_id]).items()}
    for want, ang in (("+3V3", 90), ("GND", 270)):         # neighbouring supply pins share one symbol
        row = sorted({(p[0], p[1]) for k, p in pins.items() if p[2] == ang and nets.get(k, nets.get("*")) == want})
        if ref in ("U1", "U3") and len(row) > 1:
            ends = [(a, b - 2.54 if ang == 90 else b + 2.54) for a, b in row]
            for a, b in zip(row, ends): wire(a, b); done[a] = want
            wire(*ends)
            for e in ends[1:-1]: junction(e)
            tap(ends[0], ang, want, 0)
    for k, (px, py, ang) in pins.items():
        net = nets.get(k, nets.get("*", "?"))
        if net == "?": sys.exit("%s pin %s has no net" % (ref, k))
        if net == "-" or (net is None and types[k] == "no_connect"): continue
        if (px, py) in done: assert done[(px, py)] == net, (ref, k); continue
        done[(px, py)] = net
        tap((px, py), ang, net, stub)


def cap(ref, val, x, y, a, b="GND", fp=C4, **kw): comp(ref, "Device:C", val, x, y, {"1": a, "2": b}, stub=1.27, fp=fp, **kw)
def res(ref, val, x, y, a, b, **kw): comp(ref, "Device:R", val, x, y, {"1": a, "2": b}, stub=1.27, fp=R4, **kw)


# ---- supply -----------------------------------------------------------------
text("USB-C, 5 V input and 3.3 V regulator", 20, 22)
comp("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", 38.1, 55.88, {"A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
     "A7": "USB_DM", "B7": "USB_DM", "A8": None, "B8": None, "*": "GND"}, fp="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", mpn="USB4105-GF-A")
res("R1", "5.1k", 68.58, 81.28, "CC1", "GND"); res("R2", "5.1k", 81.28, 81.28, "CC2", "GND")
comp("U5", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", 101.6, 78.74, {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "5": "VBUS", "2": "GND"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="USBLC6-2SC6")
comp("F1", "Device:Polyfuse", "500mA", 73.66, 38.1, {"1": "VBUS", "2": "VBUS_F"}, rot=90, fp="Fuse:Fuse_1206_3216Metric", mpn="1206L050YR")
comp("D1", "Device:D_Schottky", "SS14", 96.52, 38.1, {"2": "VBUS_F", "1": "VIN"}, rot=180, fp="Diode_SMD:D_SMA", mpn="SS14")
cap("C1", "10u", 113.03, 43.18, "VIN", fp=C6)
comp("U4", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", 129.54, 40.64, {"1": "VIN", "3": "VIN", "2": "GND", "4": None, "5": "+3V3"}, fp="Package_TO_SOT_SMD:SOT-23-5", mpn="AP2112K-3.3TRG1")
cap("C2", "10u", 148.59, 43.18, "+3V3", fp=C6); cap("C3", "100n", 158.75, 43.18, "+3V3")
comp("D2", "Device:LED", "green", 173.99, 38.1, {"2": "PWR_LED", "1": "GND"}, fp="LED_SMD:LED_0603_1608Metric", mpn="19-217/GHC-YR1S2/3T")
res("R3", "1k", 173.99, 55.88, "+3V3", "PWR_LED")
for i, net in enumerate(["GND", "VIN", "+3V3_RF", "VR_ANA", "VR_DIG"]):
    r = symbol("#FLG%02d" % (i + 1), "power:PWR_FLAG", "PWR_FLAG", 119.38 + 15.24 * i, 68.58); tap(r["1"][:2], 270, net)

# ---- usb serial -------------------------------------------------------------
text("USB to serial, with automatic reset and bootloader entry", 20, 107)
comp("U3", "aris:CH340C_3V3", "CH340C", 45.72, 132.08, {"1": "GND", "2": "UART_RX", "3": "UART_TX", "4": "+3V3", "16": "+3V3", "5": "USB_DP", "6": "USB_DM", "13": "DTR", "14": "RTS", "*": None},
     fp="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", mpn="CH340C")
cap("C4", "100n", 22.86, 121.92, "+3V3")
comp("Q1", "Transistor_BJT:MMBT3904", "MMBT3904", 96.52, 121.92, {"1": "Q1_B", "2": "RTS", "3": "NRST"}, fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904")
comp("Q2", "Transistor_BJT:MMBT3906", "MMBT3906", 96.52, 147.32, {"1": "Q2_B", "2": "RTS", "3": "BOOT0"}, fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3906")
res("R4", "10k", 76.2, 121.92, "DTR", "Q1_B"); res("R5", "10k", 76.2, 147.32, "DTR", "Q2_B")

# ---- microcontroller ---------------------------------------------------------
text("Microcontroller", 130, 88)
M = {"1": "+3V3", "24": "+3V3", "36": "+3V3", "48": "+3V3", "9": "+3V3", "23": "GND", "35": "GND", "47": "GND", "49": "GND", "8": "GND",
     "10": "USER", "11": "RADIO2_RST", "12": "RADIO2_NSS", "13": "RADIO1_RST", "14": "RADIO1_NSS", "15": "SCK", "16": "MISO", "17": "MOSI",
     "18": "RADIO1_DIO0", "19": "RADIO2_DIO0", "41": "RADIO1_DIO1", "20": "BOOT1", "42": "SCL", "43": "SDA", "45": "LED_TX", "46": "LED_RX", "2": "LED_STATUS",
     "21": "HOST_IRQ", "25": "HOST_NSS", "26": "HOST_SCK", "27": "HOST_MISO", "28": "HOST_MOSI", "30": "UART_TX", "31": "UART_RX", "34": "SWDIO", "37": "SWCLK",
     "5": "HSE_IN", "6": "HSE_OUT", "7": "NRST", "44": "BOOT0", "22": "VCAP", "*": None}
comp("U1", "MCU_ST_STM32F4:STM32F411CEUx", "STM32F411CEU6", 157.48, 142.24, M, fp="Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm", mpn="STM32F411CEU6")
for i, (r, v, p) in enumerate([("C5", "100n", C4), ("C6", "100n", C4), ("C7", "100n", C4), ("C8", "4.7u", C6), ("C9", "100n", C4), ("C10", "1u", C4)]): cap(r, v, 121.92 + 11.43 * i, 208.28, "+3V3", fp=p)
cap("C11", "4.7u", 190.5, 208.28, "VCAP", fp=C6); cap("C12", "100n", 201.93, 208.28, "NRST")
comp("X1", "Device:Crystal_GND24", "8MHz", 129.54, 233.68, {"1": "HSE_IN", "3": "HSE_OUT", "2": "GND", "4": "GND"}, fp="Crystal:Crystal_SMD_5032-4Pin_5.0x3.2mm", mpn="ABM3B-8.000MHZ-B2-T")
cap("C13", "27p", 146.05, 233.68, "HSE_IN"); cap("C14", "27p", 157.48, 233.68, "HSE_OUT")
res("R6", "10k", 168.91, 233.68, "BOOT0", "GND"); res("R7", "10k", 180.34, 233.68, "BOOT1", "GND")
B = dict(fp="Button_Switch_SMD:SW_SPST_B3U-1000P", mpn="B3U-1000P")
comp("SW1", "Switch:SW_Push", "RESET", 129.54, 259.08, {"1": "NRST", "2": "GND"}, **B)
comp("SW2", "Switch:SW_Push", "BOOT", 157.48, 259.08, {"1": "BOOT0", "2": "+3V3"}, **B)
comp("SW3", "Switch:SW_Push", "USER", 185.42, 259.08, {"1": "USER", "2": "GND"}, **B)
LD = "LED_SMD:LED_0603_1608Metric"
comp("D3", "Device:LED", "yellow", 33.02, 233.68, {"1": "LED_STATUS", "2": "ST_A"}, fp=LD, mpn="19-213/Y2C-CQ2R2L/3T"); res("R8", "1k", 52.07, 233.68, "+3V3", "ST_A")
comp("D4", "Device:LED", "red", 33.02, 246.38, {"1": "TX_K", "2": "LED_TX"}, fp=LD, mpn="19-217/R6C-AL1M2VY/3T"); res("R9", "1k", 64.77, 233.68, "TX_K", "GND")
comp("D5", "Device:LED", "blue", 33.02, 259.08, {"1": "RX_K", "2": "LED_RX"}, fp=LD, mpn="19-217/BHC-ZL1M2RY/3T"); res("R10", "1k", 77.47, 233.68, "RX_K", "GND")
text("Indicators", 20, 225); text("Clock, boot straps and buttons", 121, 273)

# ---- connectors ---------------------------------------------------------------
text("Host SPI, second radio and I2C, debug", 20, 172)
H = "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical"
comp("J2", "Connector_Generic:Conn_02x05_Odd_Even", "HOST", 38.1, 190.5, {"1": "VIN", "2": "+3V3", "3": "GND", "4": "HOST_IRQ", "5": "HOST_NSS", "6": "HOST_SCK", "7": "HOST_MISO", "8": "HOST_MOSI", "9": "NRST", "10": "GND"}, fp=H, mpn="generic 2x5 2.54 mm")
comp("J4", "Connector_Generic:Conn_02x05_Odd_Even", "RADIO2 / I2C", 81.28, 190.5, {"1": "+3V3", "2": "GND", "3": "SCK", "4": "MISO", "5": "MOSI", "6": "RADIO2_NSS", "7": "RADIO2_RST", "8": "RADIO2_DIO0", "9": "SCL", "10": "SDA"}, fp=H, mpn="generic 2x5 2.54 mm")
comp("J3", "Connector_Generic:Conn_01x05", "SWD", 38.1, 212.09, {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "GND"}, fp="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", mpn="generic 1x5 2.54 mm")
comp("U7", "Power_Protection:SRV05-4", "SRV05-4", 218.44, 236.22, {"1": "HOST_NSS", "3": "HOST_SCK", "4": "HOST_MISO", "6": "HOST_MOSI", "5": "+3V3", "2": "GND"}, fp="Package_TO_SOT_SMD:SOT-23-6", mpn="SRV05-4.TCT")
text("ESD of the host bus", 206, 214)
res("R11", "4.7k", 100.33, 212.09, "+3V3", "SCL"); res("R12", "4.7k", 110.49, 212.09, "+3V3", "SDA")

# ---- radio --------------------------------------------------------------------
text("LoRa transceiver", 215, 22)
comp("U2", "RF:SX1276", "SX1276", 238.76, 71.12, {"3": "+3V3_RF", "14": "+3V3_RF", "24": "+3V3_RF", "2": "VR_ANA", "4": "VR_DIG", "25": "VR_PA", "27": "PA_BOOST", "21": "RFI_HF", "20": "RXTX",
     "5": "XTA", "6": "XTB", "7": "RADIO1_RST", "8": "RADIO1_DIO0", "9": "RADIO1_DIO1", "16": "SCK", "17": "MISO", "18": "MOSI", "19": "RADIO1_NSS", "15": "GND", "23": "GND", "26": "GND", "29": "GND", "*": None},
     fp="Package_DFN_QFN:QFN-28-1EP_6x6mm_P0.65mm_EP4.8x4.8mm", mpn="SX1276IMLTRT")
comp("X2", "Device:Crystal_GND24", "32MHz", 287.02, 33.02, {"1": "XTA", "3": "XTB", "2": "GND", "4": "GND"}, fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", mpn="32 MHz 10 ppm CL 10 pF 3225")
cap("C15", "15p", 304.8, 33.02, "XTA"); cap("C16", "15p", 316.23, 33.02, "XTB")
comp("FB1", "Device:FerriteBead", "600R@100MHz", 331.47, 33.02, {"1": "+3V3", "2": "+3V3_RF"}, stub=1.27, fp="Inductor_SMD:L_0603_1608Metric", mpn="BLM18KG601SN1D")
cap("C17", "10u", 350.52, 33.02, "+3V3_RF", fp=C6)
for i, r in enumerate(["C18", "C19", "C20"]): cap(r, "100n", 361.95 + 11.43 * i, 33.02, "+3V3_RF")
cap("C21", "100n", 281.94, 60.96, "VR_ANA"); cap("C22", "100n", 293.37, 60.96, "VR_DIG"); cap("C23", "47n", 304.8, 60.96, "VR_PA"); cap("C24", "47p", 316.23, 60.96, "VR_PA")
comp("L1", "Device:L", "33n", 331.47, 60.96, {"1": "VR_PA", "2": "PA_BOOST"}, stub=1.27, fp=L4, mpn="LQG15HS33NJ02D")
res("R13", "100k", 347.98, 60.96, "+3V3", "RADIO1_NSS")
cap("C25", "100n", 368.3, 60.96, "+3V3_RF")
res("R14", "1k", 382.27, 60.96, "RXTX", "RF_CTRL"); cap("C26", "1n", 393.7, 60.96, "RF_CTRL")


def chain(x, y, start, parts, end):
    """RF line drawn from left to right: series parts on the line, shunt parts below it."""
    label(start, (x, y), 0); prev = (x, y)
    for i, (kind, ref, val, lib, mpn, dnp) in enumerate(parts):
        fp = {"C": C4, "L": L4, "R": R4}[lib]
        if kind == "s":
            symbol(ref, "Device:" + lib, val, prev[0] + 11.43, y, 90, fp=fp, mpn=mpn, dnp=dnp)
            a, b = sorted(pos[ref].values())
            wire(prev, a[:2]); prev = b[:2]
        elif kind == "t":                      # capacitor in parallel with the last inductor: a notch
            a, b = prev[0] - 7.62, prev[0]
            symbol(ref, "Device:" + lib, val, a + 3.81, y - 10.16, 90, fp=fp, mpn=mpn, dnp=dnp)
            wire((a, y), (a, y - 10.16)); wire((b, y), (b, y - 10.16)); junction((a, y)); junction((b, y))
        else:
            q = (prev[0] + 6.35, y)
            wire(prev, q); symbol(ref, "Device:" + lib, val, q[0], y + 3.81, 0, fp=fp, mpn=mpn, dnp=dnp); junction(q)
            tap(pos[ref]["2"][:2], 270, "GND", 1.27); prev = q
    q = (prev[0] + 7.62, y); wire(prev, q); label(end, q, 0)


text("Transmit path: match 14 to 50 ohm and harmonic filter (starting values, tools/rf_match.py)", 225, 113, 2)
c0g = lambda v: "GRM1555C1H%s 50V C0G" % v
chain(228.6, 132.08, "PA_BOOST", [("s", "C27", "47p", "C", c0g("470JA01D"), 0), ("s", "L2", "2.7n", "L", "LQG15HS2N7S02D", 0), ("p", "C28", "8.2p", "C", "8.2 pF 0402 C0G", 0),
      ("s", "L3", "4.3n", "L", "LQG15HS4N3S02D", 0), ("t", "C29", "1.8p", "C", "1.8 pF 0402 C0G", 0), ("p", "C30", "3.9p", "C", "3.9 pF 0402 C0G", 0)], "RF_TX")
text("Receive path: positions for the match, fitted as a through line", 225, 152, 2)
chain(228.6, 162.56, "RFI_HF", [("p", "C31", "DNP", "C", "", 1), ("s", "L4", "0R", "L", "0 ohm 0402 (tune)", 0), ("p", "C32", "DNP", "C", "", 1), ("s", "C33", "47p", "C", c0g("470JA01D"), 0)], "RF_RX")
text("Antenna switch and connector", 225, 176, 2)
comp("U6", "aris:PE4259", "PE4259", 259.08, 199.39, {"1": "RF_TX", "3": "RF_RX", "2": "GND", "6": "+3V3_RF", "4": "RF_CTRL", "5": "RF_COM"}, fp="Package_TO_SOT_SMD:SOT-363_SC-70-6", mpn="4259-63")
chain(294.64, 199.39, "RF_COM", [("s", "C34", "47p", "C", c0g("470JA01D"), 0), ("p", "C35", "DNP", "C", "", 1), ("s", "L5", "0R", "L", "0 ohm 0402 (tune)", 0), ("p", "C36", "DNP", "C", "", 1)], "ANT")
comp("J5", "Connector:Conn_Coaxial", "U.FL", 386.08, 199.39, {"1": "ANT", "2": "GND"}, fp="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", mpn="U.FL-R-SMT-1(10)")
for i in range(4): symbol("H%d" % (i + 1), "Mechanical:MountingHole", "M2.5", 259.08 + 20.32 * i, 236.22, fp="MountingHole:MountingHole_2.7mm_M2.5", bom=False)

with open(HERE + "/../%s.kicad_sch" % NAME, "w", encoding="utf-8") as fh:
    fh.write('(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")\n(uuid "%s")\n(paper "A3")\n(title_block (title "ARISR LoRa module, STM32F411 + SX1276") (date "2026-12-23") (rev "A") (company "ARIS Alliance") (comment 1 "CERN-OHL-S-2.0") (comment 2 "Not built or measured yet: the RF values are starting points"))\n(lib_symbols\n%s)\n%s\n(sheet_instances (path "/" (page "1"))))\n' % (
        ROOT, "\n".join(dump(s) for s in libs.values()), "\n".join(out)))
print(len(pos), "symbols")
