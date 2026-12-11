#!/usr/bin/env python3
"""Draw the tag board's design sheets from this script (hw/tools/schdraw.py).

    python3 hw/tag-board/scripts/draw_schematic.py      # in KiCad's Python env: needs KiCad's stock symbols
    python3 hw/tools/frontpages.py hw/tag-board          # then: page numbers, headings, cover contents

The script is the source of the first draft: it writes power, mcu, display and sensors .kicad_sch from
nothing, with stable uuids, and registers them on the cover sheet. Once Aaron edits a sheet in KiCad, stop
regenerating that sheet (or port the edit here first), or the edit is lost.

Part choices and why: hw/tag-board/README.md. Values marked GUESS in a part's Notes field are not checked
against a datasheet yet.
"""
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BOARD, '..', 'tools'))
import schdraw as D  # noqa: E402

NS = uuid.UUID('6d1b0a52-3c1e-4bb1-9a1e-5c7a2f0d7a11')
ROOT = os.path.join(BOARD, 'tag-board.kicad_sch')
PROJECT = 'tag-board'

SHEETS = [  # name, file, paper, page
    ('Power', 'power.kicad_sch', 'A4', 3),
    ('MCU', 'mcu.kicad_sch', 'A4', 4),
    ('Display', 'display.kicad_sch', 'A4', 5),
    ('Sensors and buttons', 'sensors.kicad_sch', 'A4', 6),
]


def uid(s):
    return str(uuid.uuid5(NS, s))


# ---------------------------------------------------------------- cover: register the sheets
SHEET_NODE = '''	(sheet
		(at -43.18 {y})
		(size 35.56 5.08)
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(dnp no)
		(stroke
			(width 0.1524)
			(type solid)
		)
		(fill
			(color 0 0 0 0)
		)
		(uuid "{uuid}")
		(property "Sheetname" "{name}"
			(at -43.18 {yn} 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left bottom)
			)
		)
		(property "Sheetfile" "{file}"
			(at -43.18 {yf} 0)
			(show_name no)
			(do_not_autoplace no)
			(effects
				(font
					(size 1.27 1.27)
				)
				(justify left top)
			)
		)
		(instances
			(project "{project}"
				(path "/{root}"
					(page "{page}")
				)
			)
		)
	)
'''


def register_sheets():
    txt = open(ROOT, encoding='utf-8').read()
    root = re.search(r'\(uuid "([^"]+)"\)', txt).group(1)
    for i, (name, fn, paper, page) in enumerate(SHEETS):
        if '"Sheetfile" "%s"' % fn in txt:
            continue
        y = 45.72 + 11.43 * i
        node = SHEET_NODE.format(y=y, yn=round(y - 0.7116, 4), yf=round(y + 5.6646, 4), uuid=uid('sheet:' + fn),
                                 name=name, file=fn, project=PROJECT, root=root, page=page)
        k = txt.rindex('\t(sheet_instances')
        txt = txt[:k] + node + txt[k:]
    open(ROOT, 'w', encoding='utf-8', newline='\n').write(txt)
    return root


def new_sheet(root, name, fn, paper, page):
    path = os.path.join(BOARD, fn)
    sh = D.Sheet.new(path, uid('file:' + fn), PROJECT, '/%s/%s' % (root, uid('sheet:' + fn)), page, paper, name)
    sh._uid = lambda what, _fn=fn: uid(_fn + ':' + what)
    return sh


# ---------------------------------------------------------------- helpers
class Draw:
    def __init__(self, sh):
        self.sh = sh

    def part(self, ref, lib, value, fp, x, y, rot=0, fields=None, where='auto', dnp=False, mirror=None, **kw):
        self.sh.add_symbol(ref, lib, value, fp, fields or {}, dnp=dnp)
        return self.sh.place(ref, x, y, rot, mirror=mirror, fields=where, **kw)

    def lab(self, p, pin, name, n=2, glob=False, shape='bidirectional'):
        end = p.out(pin, n)
        self.sh.wire(p.pin(pin), end)
        if glob:
            self.sh.glabel(name, end, p.side(pin), shape)
        else:
            self.sh.label(name, end, p.side(pin))
        return end

    def pwr(self, p, pin, name, n=1):
        end = p.out(pin, n)
        self.sh.wire(p.pin(pin), end)
        side = p.side(pin)
        ground = name.startswith('GND')
        self.sh.power(name, end, 'down' if ground else 'up')
        return end

    def nc(self, p, pin):
        self.sh.nc(p.pin(pin))

    def cap(self, ref, value, x, y, top, bottom='GND', fp='Capacitor_SMD:C_0402_1005Metric', fields=None,
            glob=False, dnp=False):
        """A vertical capacitor at (x, y): pin 1 up to `top` (power symbol, or label), pin 2 down to `bottom`."""
        c = self.part(ref, 'Device:C', value, fp, x, y, 0, fields, 'right', dnp=dnp)
        self.end(c, '1', top, glob)
        self.end(c, '2', bottom, glob)
        return c

    def res(self, ref, value, x, y, top, bottom, fp='Resistor_SMD:R_0402_1005Metric', fields=None, glob=False):
        r = self.part(ref, 'Device:R', value, fp, x, y, 0, fields, 'right')
        self.end(r, '1', top, glob)
        self.end(r, '2', bottom, glob)
        return r

    def end(self, p, pin, net, glob=False):
        if net is None:
            return
        if net in POWER:
            return self.pwr(p, pin, net)
        return self.lab(p, pin, net, 2, glob)


POWER = {'GND', '+BATT'}
C0402 = 'Capacitor_SMD:C_0402_1005Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'


def mf(mpn, mfr, notes=''):
    d = {'MPN': mpn, 'Manufacturer': mfr}
    if notes:
        d['Notes'] = notes
    return d


# ---------------------------------------------------------------- Power
def draw_power(sh):
    d = Draw(sh)
    sh.block(20.32, 30.48, 135.89, 101.6, 'CR2450 CELL', 'spring contacts on the board bottom; no holder')
    jp = d.part('J2', 'Connector_Generic:Conn_01x01', 'BAT+ side finger', 'sct_electromechanical:Keystone_122_CR2450_Pos', 38.1, 60.96, 0,
                mf('122', 'Keystone', 'Positive enclosure contact on the can wall, PCB bottom. Pad per Keystone '
                   'catalog p.38; 11.4 mm from the 112 pad (CR2450)'), 'left', mirror='y')
    jn = d.part('J3', 'Connector_Generic:Conn_01x01', 'BAT- centre spring', 'sct_electromechanical:Keystone_112_CR2450_Neg', 38.1, 76.2, 0,
                mf('112', 'Keystone', 'Negative enclosure contact on the cell face, PCB bottom, centred on the cell. '
                   'Free height 1.0 mm: needs a cell-to-PCB gap under 1.0 mm for contact force'), 'left', mirror='y')
    for j, net, fy in ((jp, '+BATT', 'up'), (jn, 'GND', 'down')):
        a = j.pin('1')
        sh.wire(a, (a[0] + 7.62, a[1]), (a[0] + 15.24, a[1]))
        sh.power(net, (a[0] + 7.62, a[1]), 'down' if net == 'GND' else 'up')
        sh.flag((a[0] + 15.24, a[1]), fy)
    sh.note('A reversed cell touches only the positive can with both contacts,\nso it cannot short: no '
            'reverse-polarity FET (saves its drop and a part).', 24.13, 88.9)
    d.cap('C1', '47u', 76.2, 60.96, '+BATT', fp=C0805,
          fields=mf('GRM21BR60J476ME15', 'Murata', 'Bulk for radio and e-paper refresh peaks. Board bottom '
                    '(1.25 mm). Size is a GUESS until Q-13 (cell sag) is measured'))
    d.cap('C2', '47u', 91.44, 60.96, '+BATT', fp=C0805, fields=mf('GRM21BR60J476ME15', 'Murata'))
    tp = d.part('TP1', 'Connector:TestPoint', '+BATT', 'TestPoint:TestPoint_Pad_D1.0mm', 109.22, 66.04, 180,
                {}, 'right')
    d.pwr(tp, '1', '+BATT', 2)
    tp = d.part('TP2', 'Connector:TestPoint', 'GND', 'TestPoint:TestPoint_Pad_D1.0mm', 124.46, 58.42, 0,
                {}, 'right')
    d.pwr(tp, '1', 'GND', 2)

    sh.block(20.32, 106.68, 135.89, 154.94, 'E-PAPER SUPPLY SWITCH',
             'the panel and its booster are off between refreshes (SSD1681 deep sleep is up to 2 uA)')
    q = d.part('Q1', 'Device:Q_PMOS', 'DMG2305UX', 'Package_TO_SOT_SMD:SOT-23', 66.04, 129.54, 270,
               mf('DMG2305UX-7', 'Diodes Inc.', 'P-FET, Vgs(th) -0.9 V max, 1.0 mm tall'), 'above', mirror='x')
    src = q.pin('S')
    drn = q.pin('D')
    sh.wire(src, (src[0] - 10.16, src[1]))
    sh.power('+BATT', (src[0] - 10.16, src[1]), 'up')
    sh.wire(drn, (106.68, drn[1]))
    sh.glabel('+EPD', (106.68, drn[1]), 'right', 'output')
    r = d.part('R1', 'Device:R', '1M', 'Resistor_SMD:R_0402_1005Metric', 50.8, 142.24, 0,
               mf('RC0402FR-071ML', 'Yageo', 'Holds the switch off while the MCU is in reset'), 'left')
    sh.wire(r.pin('1'), (50.8, src[1]))
    g = q.pin('G')
    sh.wire(g, (g[0], 147.32), (50.8, 147.32), r.pin('2'))
    sh.wire((g[0], 147.32), (g[0] + 20.32, 147.32))
    sh.glabel('EPD_PWR_N', (g[0] + 20.32, 147.32), 'right', 'input')
    c3 = d.cap('C3', '4.7u', 86.36, drn[1] + 6.35, None, fp=C0402, fields=mf('GRM155R60J475ME47', 'Murata'))
    sh.wire(c3.pin('1'), (86.36, drn[1]))
    tp = d.part('TP3', 'Connector:TestPoint', '+EPD', 'TestPoint:TestPoint_Pad_D1.0mm', 96.52, drn[1] - 5.08,
                0, {}, 'right')
    sh.wire(tp.pin('1'), (96.52, drn[1]))
    sh.note('EPD_PWR_N low = panel on. Firmware drives every EPD line low before\nturning the panel off, so the '
            'SPI pins do not back-power it.', 24.13, 149.86)


# ---------------------------------------------------------------- MCU
GPIO = {  # module pin name -> net (None: spare, no-connect)
    'P0.00': 'BTN_N', 'P0.01': 'BTN_E', 'P0.02': 'BTN_S', 'P0.03': 'BTN_W', 'P0.04': None,
    'P1.00/XL1': 'XL1', 'P1.01/XL2': 'XL2', 'P1.02/NFC1': None, 'P1.03/NFC2': None,
    'P1.04': None, 'P1.05': None, 'P1.06': None, 'P1.07': None, 'P1.08': None, 'P1.09': None, 'P1.10': None,
    'P1.11': 'ACC_SCL', 'P1.12': 'ACC_SDA', 'P1.13': 'ACC_INT1', 'P1.14': 'ACC_INT2', 'P1.15': None,
    'P2.00': 'EPD_DC', 'P2.01': 'EPD_SCK', 'P2.02': 'EPD_MOSI', 'P2.03': 'EPD_RST', 'P2.04': 'EPD_BUSY',
    'P2.05': 'EPD_CS', 'P2.06': 'EPD_PWR_N', 'P2.07': 'SWO', 'P2.08': None, 'P2.09': None, 'P2.10': None,
    'SWDIO': 'SWDIO', 'SWDCLK': 'SWDCLK', 'NRESET': 'NRESET',
}
LOCAL = {'XL1', 'XL2', 'SWDIO', 'SWDCLK', 'NRESET', 'SWO', 'DCC', 'DECD'}


def draw_mcu(sh):
    d = Draw(sh)
    u = d.part('U1', 'sct_rf_communication:AN54LV-15', 'AN54LV-15', 'sct_rf_communication:Raytac_AN54LV-15',
               88.9, 95.25, 0, mf('AN54LV-15', 'Raytac', 'nRF54L15, chip antenna, top side at the board edge '
                                  '(D-18)'), 'tl')
    for pin, net in GPIO.items():
        if net is None:
            d.nc(u, pin)
        else:
            d.lab(u, pin, net, 12 if net == 'SWO' else 2, glob=net not in LOCAL,
                  shape='input' if net.startswith(('BTN', 'ACC_INT', 'EPD_BUSY')) else 'output'
                  if net.startswith('EPD') else 'bidirectional')
    d.pwr(u, 'VDD_NRF', '+BATT', 2)
    d.lab(u, 'DCC', 'DCC', 4)
    d.lab(u, 'DECD', 'DECD', 2)
    d.pwr(u, 'GND', 'GND', 1)
    # DC/DC inductor DCC -> DECD (Raytac reference: 4.7 uH 0603); DECD's 2.2 uF is inside the module
    d.part('L1', 'Device:L', '4.7u', 'Inductor_SMD:L_0603_1608Metric', 147.32, 40.64, 90,
           mf('MLZ1608M4R7WT000', 'TDK', 'DC/DC inductor per the Raytac reference circuit (4.7 uH 0603). Without '
              'it the nRF54L15 stays in LDO mode'), 'above')
    lp = sh.parts[-1]
    d.lab(lp, '1', 'DCC', 2)
    d.lab(lp, '2', 'DECD', 2)
    d.cap('C4', '4.7u', 147.32, 58.42, '+BATT', fields=mf('GRM155R60J475ME47', 'Murata', 'VDD_NRF, next to pin 20'))
    d.cap('C5', '100n', 160.02, 58.42, '+BATT', fields=mf('GRM155R71C104KA88', 'Murata'))
    # 32.768 kHz crystal; the nRF54L15 has internal load capacitors, the external ones are fitted only if needed
    y = d.part('Y1', 'Device:Crystal', '32.768k', 'Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm', 154.94, 88.9, 0,
               mf('FC-12M 32.768KHZ 9PF', 'Epson', 'LFXO, internal load caps (GUESS: check CL against the '
                  'nRF54L15 LFXO range)'), 'above')
    d.lab(y, '1', 'XL1', 2)
    d.lab(y, '2', 'XL2', 2)
    for ref, pin, x in (('C6', '1', 147.32), ('C7', '2', 162.56)):
        c = d.part(ref, 'Device:C', 'DNP', C0402, x, 99.06, 0, mf('', '', 'Only if the internal load caps are '
                                                                     'not enough'), 'right', dnp=True)
        sh.wire(c.pin('1'), (x, 88.9), y.pin(pin))
        d.pwr(c, '2', 'GND')
    # SWD: Tag-Connect TC2030-NL (no legs), pads on the board bottom
    j = d.part('J5', 'Connector:Conn_ARM_SWD_TagConnect_TC2030-NL', 'TC2030-NL',
               'Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical', 160.02, 132.08, 0,
               {'Notes': 'Pads only, not fitted; board bottom'}, 'br')
    node = sh.kept[('J5', 1)]
    for prop in node:
        if isinstance(prop, list) and prop[0] == 'in_bom':
            prop[1] = D.Sym('no')
    for pin in j.pins.values():
        nm = pin['name']
        if nm in ('VCC', 'VTref', 'VTREF'):
            d.pwr(j, pin['number'], '+BATT', 1)
        elif nm == 'GND':
            d.pwr(j, pin['number'], 'GND', 1)
        elif 'SWDIO' in nm:
            d.lab(j, pin['number'], 'SWDIO', 2)
        elif 'SWCLK' in nm or 'SWDCLK' in nm:
            d.lab(j, pin['number'], 'SWDCLK', 2)
        elif 'RESET' in nm.upper():
            d.lab(j, pin['number'], 'NRESET', 2)
        elif 'SWO' in nm:
            d.lab(j, pin['number'], 'SWO', 2)
        else:
            d.nc(j, pin['number'])
    sh.note('Spare GPIOs are marked no-connect. P1.02/P1.03 are the NFC pins (unused).\n'
            'SPIM00 on its dedicated P2 pins drives the panel (DCX in hardware on P2.00).\n'
            'Buttons sit on P0 (low-power domain) and wake the SoC from System OFF.', 25.4, 132.08)


# ---------------------------------------------------------------- Display
def draw_display(sh):
    d = Draw(sh)
    j = d.part('J1', 'sct_connectors:FH34SRJ-24S-0.5SH50', 'FH34SRJ-24S-0.5SH(50)',
               'sct_connectors:CONN24x1_FH34SRJ-24S-0.5SH50_HIR', 121.92, 45.72, 0,
               mf('FH34SRJ-24S-0.5SH(50)', 'Hirose', '1.0 mm tall, top+bottom contact, board BOTTOM at the FPC '
                  'slot; placed by apply_to_kicad.py --place'), 'tr')
    # pin: net
    pins = {'1': None, '2': 'GDR', '3': 'RESE', '4': None, '5': 'VSH2', '6': None, '7': None, '8': 'GND',
            '9': 'EPD_BUSY', '10': 'EPD_RST', '11': 'EPD_DC', '12': 'EPD_CS', '13': 'EPD_SCK', '14': 'EPD_MOSI',
            '15': '+EPD', '16': '+EPD', '17': 'GND', '18': 'VDD_EPD', '19': None, '20': 'VSH1',
            '21': 'VGH', '22': 'VSL', '23': 'VGL', '24': 'VCOM', '25': 'GND', '26': 'GND'}
    glob = {'EPD_BUSY', 'EPD_RST', 'EPD_DC', 'EPD_CS', 'EPD_SCK', 'EPD_MOSI', '+EPD'}
    for pin, net in pins.items():
        if net is None:
            d.nc(j, pin)
        elif net == 'GND' and pin in ('25', '26'):
            sh.wire(j.pin(pin), (j.pin(pin)[0] - 2.54, j.pin(pin)[1]))
        elif net == 'GND':
            end = j.out(pin, 2)
            sh.wire(j.pin(pin), end)
            sh.power('GND', end, 'left')
        else:
            d.lab(j, pin, net, 6 if net in glob else 2, glob=net in glob,
                  shape='output' if net == 'EPD_BUSY' else 'input')
    a, b = j.pin('25'), j.pin('26')
    sh.wire((a[0] - 2.54, a[1]), (b[0] - 2.54, b[1] + 2.54))
    sh.power('GND', (b[0] - 2.54, b[1] + 2.54), 'down')
    sh.note('1.54" 200x200 SSD1681 panel (GDEY0154D67 class), 24-pin 0.5 mm FPC.\nBS1 (pin 8) low = '
            '4-wire SPI. TSCL/TSDA open: internal temperature sensor.\nPin names: Good Display / Waveshare '
            'interface table.', 25.4, 33.02)
    # decoupling and driving-voltage caps, 1 uF; 25 V on the high-voltage rails
    caps = [('C10', 'VDD_EPD', '1u', '10 V'), ('C11', 'VSH1', '1u', '25 V'), ('C12', 'VSH2', '1u', '25 V'),
            ('C13', 'VSL', '1u', '25 V'), ('C14', 'VGH', '1u', '25 V'), ('C15', 'VGL', '1u', '25 V'),
            ('C16', 'VCOM', '1u', '25 V')]
    x = 22.86
    for ref, net, val, volt in caps:
        mpn = 'GRM188R61E105KA12' if volt == '25 V' else 'GRM155R61A105KE15'
        d.cap(ref, val, x, 63.5, net, fp=C0603 if volt == '25 V' else C0402,
              fields=mf(mpn, 'Murata', 'Value per Good Display reference (GUESS until the reference image is checked)'))
        x += 10.16
    d.cap('C17', '4.7u', 93.98, 63.5, '+EPD', glob=True, fields=mf('GRM155R60J475ME47', 'Murata', 'VCI/VDDIO'))
    # booster: L2 from +EPD to the switch node SW, Q2 low side with RESE sense, D1 -> VGH, pump -> VGL
    sh.block(20.32, 91.44, 190.5, 152.4, 'GATE-VOLTAGE BOOSTER', 'Good Display reference circuit')
    l2 = d.part('L2', 'Device:L', '10u', 'Inductor_SMD:L_TDK_MLZ2012_h1.25mm', 50.8, 116.84, 90,
                mf('MLZ2012N100LT000', 'TDK', 'GUESS: value per Good Display reference, check Isat vs RESE limit'),
                'above')
    d.lab(l2, '1', '+EPD', 2, glob=True, shape='input')
    sw = (68.58, 116.84)
    sh.wire(l2.pin('2'), sw)
    q = d.part('Q2', 'Transistor_FET:Si1308EDL', 'Si1308EDL', None, 66.04, 127.0, 0,
               mf('SI1308EDL-T1-GE3', 'Vishay', 'Panel maker suggests Si1304BDL or Si1308EDL'), 'right')
    sh.wire(sw, q.pin('D'))
    d.lab(q, 'G', 'GDR', 2)
    r = d.part('R2', 'Device:R', '2.2', 'Resistor_SMD:R_0402_1005Metric', 68.58, 140.97, 0,
               mf('RC0402FR-072R2L', 'Yageo', 'RESE current sense. GUESS: Good Display uses 2.2 or 0.47 ohm '
                  'depending on panel; check the reference image'), 'right')
    sh.wire(q.pin('S'), r.pin('1'))
    sh.wire((68.58, 134.62), (76.2, 134.62))
    sh.label('RESE', (76.2, 134.62), 'right')
    d.pwr(r, '2', 'GND')
    # D1: switch node -> VGH
    d1 = d.part('D1', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 82.55, 116.84, 180,
                mf('MBR0530T1G', 'onsemi'), 'below')
    sh.wire(sw, d1.pin('A'))
    d.lab(d1, 'K', 'VGH', 2)
    # negative pump from the D1 anode wire: C18 to node N; D2 N -> GND; D3 VGL -> N
    c18 = d.part('C18', 'Device:C', '1u', C0603, 80.01, 101.6, 90, mf('GRM188R61E105KA12', 'Murata', '25 V'),
                 'above')
    sh.wire((73.66, 116.84), (73.66, 101.6), c18.pin('1'))
    n = c18.pin('2')
    d2 = d.part('D2', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 87.63, 106.68, 90,
                mf('MBR0530T1G', 'onsemi', 'anode at the pump node, cathode to GND'), 'right')
    sh.wire(n, (87.63, 101.6), d2.pin('A'))
    d.pwr(d2, 'K', 'GND')
    d3 = d.part('D3', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 99.06, 101.6, 0,
                mf('MBR0530T1G', 'onsemi', 'cathode at the pump node, anode to VGL'), 'above')
    sh.wire((87.63, 101.6), d3.pin('K'))
    d.lab(d3, 'A', 'VGL', 2)
    sh.note('SW node: L2 -> Q2 drain -> D1 anode. The pump cap C18 swings\nthe node N negative; D3 charges VGL.',
            96.52, 132.08)
    tp = d.part('TP4', 'Connector:TestPoint', 'VGH', 'TestPoint:TestPoint_Pad_D1.0mm', 147.32, 109.22, 180, {},
                'right')
    d.lab(tp, '1', 'VGH', 2)
    tp = d.part('TP5', 'Connector:TestPoint', 'VGL', 'TestPoint:TestPoint_Pad_D1.0mm', 162.56, 109.22, 180, {},
                'right')
    d.lab(tp, '1', 'VGL', 2)


# ---------------------------------------------------------------- Sensors and buttons
def draw_sensors(sh):
    d = Draw(sh)
    sh.block(20.32, 30.48, 144.78, 101.6, 'ACCELEROMETER',
             'screen and button roles in 90 deg steps (D-13), base tilt in install mode')
    u = d.part('U2', 'sct_sensors:LIS2DS12TR', 'LIS2DS12TR', 'sct_sensors:LGA-12_2X2X0P86_STM', 66.04, 66.04, 0,
               mf('LIS2DS12TR', 'STMicroelectronics', 'Aaron\'s pick 12/10. I2C at 0x1E (SA0 low). Ultra-low-power '
                  'mode below 1 uA at 1 Hz; 6D orientation interrupt for the 90 deg rotation'), 'tr',
               ref_at=(78.74, 49.53, 'left'), val_at=(78.74, 52.07, 'left'))
    names = {p['name']: p['number'] for p in u.pins.values()}
    seen = set()
    for p in u.pins.values():
        nm = p['name']
        if nm in ('GND', 'RES') and p['at'] not in seen:
            seen.add(p['at'])
            d.pwr(u, p['number'], 'GND', 1)
    d.nc(u, names['NC'])
    d.pwr(u, names['VDD'], '+BATT', 2)
    v, vio = u.pin(names['VDD']), u.pin(names['VDD_IO'])
    sh.wire(vio, (vio[0], v[1] - 2.54), (v[0], v[1] - 2.54))
    d.lab(u, names['SCL/SPC'], 'ACC_SCL', 4, glob=True, shape='input')
    d.lab(u, names['SDA/SDI'], 'ACC_SDA', 4, glob=True)
    d.lab(u, names['INT1'], 'ACC_INT1', 4, glob=True, shape='output')
    d.lab(u, names['INT2'], 'ACC_INT2', 4, glob=True, shape='output')
    d.pwr(u, names['SDO/SA0'], 'GND', 1)
    d.pwr(u, names['~{CS}'], '+BATT', 1)
    d.cap('C20', '100n', 101.6, 50.8, '+BATT', fields=mf('GRM155R71C104KA88', 'Murata', 'Vdd'))
    d.cap('C21', '1u', 114.3, 50.8, '+BATT', fields=mf('GRM155R61A105KE15', 'Murata', 'Vdd_IO'))
    r3 = d.res('R3', '10k', 101.6, 81.28, '+BATT', None, fields=mf('RC0402FR-0710KL', 'Yageo', 'I2C pull-up'))
    d.lab(r3, '2', 'ACC_SCL', 2, glob=True, shape='input')
    r4 = d.res('R4', '10k', 121.92, 81.28, '+BATT', None, fields=mf('RC0402FR-0710KL', 'Yageo', 'I2C pull-up'))
    d.lab(r4, '2', 'ACC_SDA', 2, glob=True)

    sh.block(20.32, 109.22, 190.5, 152.4, 'BUTTONS',
             'metal snap domes N/E/S/W on the board top (D-16); internal pull-ups, active low, wake from System OFF')
    for i, (ref, net, where) in enumerate((('SW1', 'BTN_E', 'east'), ('SW2', 'BTN_N', 'north'),
                                           ('SW3', 'BTN_W', 'west'), ('SW4', 'BTN_S', 'south'))):
        x = 38.1 + 38.1 * i
        s = d.part(ref, 'Switch:SW_Push', 'GX05300', 'sct_electromechanical:SnapDome_Snaptron_GX05300_5mm_4Leg',
                   x, 132.08, 0, mf('GX05300', 'Snaptron', 'Dome %s at r 25.5; placed by apply_to_kicad.py '
                                    '--place. Held by a dome-retainer tape' % where), 'above')
        d.lab(s, '1', net, 2, glob=True, shape='output')
        d.pwr(s, '2', 'GND', 1)
    sh.note('Domes are placed and locked by mechanical/ecad/apply_to_kicad.py --place (SW1 E, SW2 N, SW3 W, '
            'SW4 S).\nRoles rotate with the accelerometer, so the nets are named by position.', 25.4, 142.24)


def main():
    root = register_sheets()
    draw = {'power.kicad_sch': draw_power, 'mcu.kicad_sch': draw_mcu, 'display.kicad_sch': draw_display,
            'sensors.kicad_sch': draw_sensors}
    for name, fn, paper, page in SHEETS:
        sh = new_sheet(root, name, fn, paper, page)
        draw[fn](sh)
        sh.save()


if __name__ == '__main__':
    main()
