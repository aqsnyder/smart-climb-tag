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
import math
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

    def part(self, ref, lib, value, fp, x, y, rot=0, fields=None, where='auto', dnp=False, mirror=None, in_bom=True,
             **kw):
        self.sh.add_symbol(ref, lib, value, fp, fields or {}, dnp=dnp, in_bom=in_bom)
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


def snap_up(v):
    """Round a length up to the 1.27 mm grid."""
    return round(math.ceil(v / D.GRID - 1e-6) * D.GRID, 2)


def co(sh, s, x, y, kind, w=None):
    """A callout sized to its text (about 1 mm a character, 1.95 mm a line). Returns its bottom edge."""
    lines = s.split('\n')
    bold = D.CALLOUT[kind][3]
    w = w or snap_up(max(len(ln) for ln in lines) * (1.2 if bold else 1.05) + 4.0)
    h = snap_up(len(lines) * 1.95 + 1.6)
    sh.callout(s, x, y, w, h, kind)
    return y + h


def comment(sh, text):
    """The title block's Comments cell (four lines of about 30 characters)."""
    import textwrap
    tb = sh._head('title_block')
    for i, ln in enumerate(textwrap.wrap(text, 30)[:4]):
        tb.append(D.S('comment', i + 1, ln))


def tp(d, ref, value, x, y, where='right'):
    """A test point with its pin on a wire at (x, y), circle above."""
    return d.part(ref, 'Connector:TestPoint', value, 'TestPoint:TestPoint_Pad_D1.0mm', x, y, 0, {}, where,
                  in_bom=False)


def hang(d, ref, value, x, rail, fp=C0402, fields=None, dnp=False, drop=3.81):
    """A capacitor hanging from a horizontal rail at y=rail: pin 1 wired up to it, pin 2 to GND."""
    c = d.part(ref, 'Device:C', value, fp, x, rail + drop + 3.81, 0, fields, 'right', dnp=dnp)
    d.sh.wire(c.pin('1'), (x, rail))
    d.pwr(c, '2', 'GND', 1)
    return c


# ---------------------------------------------------------------- Power
def draw_power(sh):
    d = Draw(sh)
    comment(sh, 'Cell contacts, current jumper, bulk caps, e-paper rail switch')
    sh.block(20.32, 27.94, 177.8, 93.98, 'CELL AND +BATT',
             'CR2450 on spring contacts under the board, through the current jumper to +BATT; no regulator')
    ry = 50.8
    jp = d.part('J2', 'Connector_Generic:Conn_01x01', 'BAT+ side finger',
                'sct_electromechanical:Keystone_122_CR2450_Pos', 43.18, ry, 0,
                mf('122', 'Keystone', 'Positive enclosure contact on the can wall, PCB bottom. Pad per Keystone '
                   'catalog p.38; 11.4 mm from the 112 pad (CR2450)'), 'left', mirror='y')
    a = jp.pin('1')
    j1 = d.part('JP1', 'Jumper:SolderJumper_2_Bridged', 'I_MEAS',
                'Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm', a[0] + 27.94, ry, 0,
                {'Notes': 'Bridged in copper; cut to measure the cell current (not in the BOM)'}, 'above',
                in_bom=False)
    sh.wire(a, j1.pin('1'))
    sh.label('VBAT', (a[0] + 2.54, ry), 'right')
    sh.flag((a[0] + 10.16, ry), 'up')
    tp(d, 'TP6', 'VBAT', a[0] + 15.24, ry)
    b = j1.pin('2')
    end = (b[0] + 45.72, ry)
    sh.wire(b, end)
    tp(d, 'TP1', '+BATT', b[0] + 5.08, ry)
    hang(d, 'C1', '47u', b[0] + 15.24, ry, C0805,
         mf('GRM21BR60J476ME15', 'Murata', 'Bulk for radio and e-paper refresh peaks. Board bottom (1.25 mm). '
            'Size is a GUESS until Q-13 (cell sag) is measured'))
    hang(d, 'C2', '47u', b[0] + 25.4, ry, C0805, mf('GRM21BR60J476ME15', 'Murata'))
    sh.flag((b[0] + 35.56, ry), 'up')
    sh.power('+BATT', end, 'up')
    sh.note('C1 and C2 sit on the board side of JP1, so the\nmeter reads what the cell supplies.',
            b[0] + 12.7, 68.58)
    jn = d.part('J3', 'Connector_Generic:Conn_01x01', 'BAT- centre spring',
                'sct_electromechanical:Keystone_112_CR2450_Neg', 43.18, 73.66, 0,
                mf('112', 'Keystone', 'Negative enclosure contact on the cell face, PCB bottom, centred on the '
                   'cell. Free height 1.0 mm: needs a cell-to-PCB gap under 1.0 mm for contact force'), 'left',
                mirror='y')
    a = jn.pin('1')
    sh.wire(a, (a[0] + 12.7, a[1]))
    sh.flag((a[0] + 2.54, a[1]), 'up')
    sh.power('GND', (a[0] + 7.62, a[1]), 'down')
    tp(d, 'TP2', 'GND', a[0] + 12.7, a[1])
    co(sh, 'No reverse-polarity FET: a reversed cell puts both contacts on its\ncan, so it cannot drive current '
       '(and the tag saves the FET drop).', 22.86, 83.82, 'critical')

    sh.block(20.32, 99.06, 177.8, 147.32, 'E-PAPER SUPPLY SWITCH',
             'the panel and its booster are off between refreshes (SSD1681 deep sleep is up to 2 uA)')
    q = d.part('Q1', 'Transistor_FET:Q_PMOS_GSD', 'DMG2305UX', 'Package_TO_SOT_SMD:SOT-23', 60.96, 124.46, 270,
               mf('DMG2305UX-7', 'Diodes Inc.', 'P-FET, Vgs(th) -0.9 V max, 1.0 mm tall'), 'above', mirror='x')
    src, drn, g = q.pin('S'), q.pin('D'), q.pin('G')
    ry = src[1]
    sh.wire(src, (40.64, ry))
    sh.power('+BATT', (40.64, ry), 'up')
    r = d.part('R1', 'Device:R', '1M', 'Resistor_SMD:R_0402_1005Metric', 45.72, ry + 7.62, 0,
               mf('RC0402FR-071ML', 'Yageo', 'Holds the switch off while the MCU is in reset'), 'left')
    sh.wire(r.pin('1'), (45.72, ry))
    gy = ry + 17.78
    sh.wire(r.pin('2'), (45.72, gy), (g[0], gy), g)
    sh.wire((g[0], gy), (91.44, gy))
    sh.glabel('EPD_PWR_N', (91.44, gy), 'right', 'input')
    sh.wire(drn, (101.6, ry))
    sh.glabel('+EPD', (101.6, ry), 'right', 'output')
    hang(d, 'C3', '4.7u', 78.74, ry, fields=mf('GRM155R60J475ME47', 'Murata'))
    tp(d, 'TP3', '+EPD', 88.9, ry)
    sh.note('R1 holds Q1 off while the MCU is in reset.\nEPD_PWR_N low = panel on.', 106.68, ry + 7.62)

    co(sh, 'BRING-UP: CELL CURRENT\nCut JP1 and put the meter across TP6 (VBAT) and TP1 (+BATT).\n'
       'Lock its range: nA or uA for System OFF, mA for refresh and radio.', 182.88, 27.94, 'bringup')
    co(sh, 'CAUTION: Firmware drives every EPD line low before it turns\nthe panel off (EPD_PWR_N high), or the SPI '
       'pins back-power it.', 182.88, 99.06, 'caution')


# ---------------------------------------------------------------- MCU
GPIO = {  # module pin name -> net (None: spare, no-connect)
    'P0.00': 'BTN_N', 'P0.01': 'BTN_E', 'P0.02': 'BTN_S', 'P0.03': 'BTN_W', 'P0.04': None,
    'P1.00/XL1': 'XL1', 'P1.01/XL2': 'XL2', 'P1.02/NFC1': None, 'P1.03/NFC2': None,
    # Layout (12/11): EPD_DC moved off P2.00 (pad 12) and ACC_INT2 off P1.14 (pad 36). Both are inner-row pads; pad 12
    # walled in P2.01/SCK (pad 17), which then had no way out, and pad 36 had no room for its via. P2.09 (pad 13) and
    # P1.10 (pad 41) are outer pads. DC is a plain GPIO (Zephyr's mipi-dbi-spi drives dc-gpios); SCK, MOSI and CSN
    # stay on SPIM00's dedicated P2.01, P2.02, P2.05.
    'P1.04': None, 'P1.05': None, 'P1.06': None, 'P1.07': None, 'P1.08': None, 'P1.09': None, 'P1.10': 'ACC_INT2',
    'P1.11': 'ACC_SCL', 'P1.12': 'ACC_SDA', 'P1.13': 'ACC_INT1', 'P1.14': None, 'P1.15': None,
    'P2.00': None, 'P2.01': 'EPD_SCK', 'P2.02': 'EPD_MOSI', 'P2.03': 'EPD_RST', 'P2.04': 'EPD_BUSY',
    'P2.05': 'EPD_CS', 'P2.06': 'EPD_PWR_N', 'P2.07': 'SWO', 'P2.08': None, 'P2.09': 'EPD_DC', 'P2.10': None,
    'SWDIO': 'SWDIO', 'SWDCLK': 'SWDCLK', 'NRESET': 'NRESET',
}
LOCAL = {'XL1', 'XL2', 'SWDIO', 'SWDCLK', 'NRESET', 'SWO'}


def draw_mcu(sh):
    d = Draw(sh)
    comment(sh, 'AN54LV-15 module, DC/DC inductor, 32 kHz crystal, SWD pads')
    sh.block(20.32, 27.94, 139.7, 152.4, 'AN54LV-15 MODULE',
             'nRF54L15 with chip antenna (D-18): DC/DC mode, runs from the cell')
    u = d.part('U1', 'sct_rf_communication:AN54LV-15', 'AN54LV-15', 'sct_rf_communication:Raytac_AN54LV-15',
               83.82, 95.25, 0, mf('AN54LV-15', 'Raytac', 'nRF54L15, chip antenna, top side at the board edge '
                                   '(D-18)'), 'tl', ref_at=(104.14, 59.69, 'left'), val_at=(104.14, 62.23, 'left'))
    for pin, net in GPIO.items():
        if net is None:
            d.nc(u, pin)
        else:
            d.lab(u, pin, net, 14 if net == 'SWO' else 2, glob=net not in LOCAL,
                  shape='input' if net.startswith(('BTN', 'ACC_INT', 'EPD_BUSY')) else 'output'
                  if net.startswith('EPD') else 'bidirectional')
    # supply: +BATT rail over the top, decoupling at VDD_NRF
    vdd = u.pin('VDD_NRF')
    ry = 48.26
    sh.wire((40.64, ry), (vdd[0], ry), vdd)
    sh.power('+BATT', (40.64, ry), 'up')
    hang(d, 'C4', '4.7u', 50.8, ry, fields=mf('GRM155R60J475ME47', 'Murata', 'VDD_NRF, next to pin 20'))
    hang(d, 'C5', '100n', 60.96, ry, fields=mf('GRM155R71C104KA88', 'Murata'))
    # DC/DC inductor DCC -> DECD (Raytac reference: 4.7 uH 0603); DECD's 2.2 uF is inside the module
    dcc, decd = u.pin('DCC'), u.pin('DECD')
    ly = 53.34
    l1 = d.part('L1', 'Device:L', '4.7u', 'Inductor_SMD:L_0603_1608Metric', dcc[0] + 3.81, ly, 90,
                mf('MLZ1608M4R7WT000', 'TDK', 'DC/DC inductor per the Raytac reference circuit (4.7 uH 0603). '
                   'Without it the nRF54L15 stays in LDO mode'), 'above')
    sh.wire(dcc, l1.pin('1'))
    sh.label('DCC', (dcc[0], 58.42), 'up')
    sh.wire(decd, (decd[0], 58.42), (decd[0] + 7.62, 58.42), (decd[0] + 7.62, ly), l1.pin('2'))
    sh.label('DECD', (decd[0] + 1.27, 58.42), 'right')
    sh.note('L1 is mandatory: U1 runs\nin DC/DC mode. The DECD\ncap (2.2 uF) is in U1.', 104.14, 45.72)
    d.pwr(u, 'GND', 'GND', 1)
    sh.note('Spare GPIOs are no-connect. P1.02/P1.03 are the NFC pins (unused).\n'
            'SPIM00 on its dedicated P2 pins drives the panel; DC is a GPIO (P2.09). P2 has no GPIOTE:\n'
            'firmware polls EPD_BUSY. Buttons (P0) and ACC_INT (P1) wake the SoC from System OFF.', 22.86, 132.08)
    co(sh, 'LAYOUT: U1 AT THE BOARD EDGE\nAntenna end out (import_netlist.py puts U1 at 25 deg, r 27.3). No '
       'copper under\nthe antenna on either layer (rule area in the footprint); keep the screws,\nthe cell can '
       'and the 122 contact away from it. L1 right at the DCC and DECD pins.', 22.86, 140.97, 'layout')

    # 32.768 kHz crystal; the nRF54L15 has internal load capacitors, the external ones are fitted only if needed
    sh.block(144.78, 27.94, 279.4, 81.28, 'LFXO', '32.768 kHz crystal on P1.00/P1.01')
    yy = 53.34
    y = d.part('Y1', 'Device:Crystal', '32.768k', 'Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm', 205.74, yy, 0,
               mf('FC-12M 32.768KHZ 9PF', 'Epson', 'LFXO, internal load caps (GUESS: check CL against the '
                  'nRF54L15 LFXO range)'), 'above')
    p1, p2 = y.pin('1'), y.pin('2')
    sh.wire(p1, (p1[0] - 10.16, yy))
    sh.label('XL1', (p1[0] - 10.16, yy), 'left')
    sh.wire(p2, (p2[0] + 10.16, yy))
    sh.label('XL2', (p2[0] + 10.16, yy), 'right')
    for ref, x in (('C6', p1[0] - 5.08), ('C7', p2[0] + 5.08)):
        hang(d, ref, 'DNP', x, yy, fields=mf('', '', 'Only if the internal load caps are not enough'), dnp=True)
    sh.note('U1\'s internal load capacitors are used (set in the devicetree).\nC6 and C7 are DNP footprints in '
            'case the oscillator margin is short.', 149.86, 71.12)

    # SWD: Tag-Connect TC2030-NL (no legs), pads on the board bottom
    sh.block(144.78, 86.36, 279.4, 152.4, 'SWD', 'Tag-Connect TC2030-NL pads for the nRF54L15-DK debugger')
    j = d.part('J5', 'Connector:Conn_ARM_SWD_TagConnect_TC2030-NL', 'TC2030-NL',
               'Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical', 190.5, 116.84, 0,
               {'Notes': 'Pads only, not fitted; board bottom'}, 'br', ref_at=(194.31, 128.27, 'left'),
               val_at=(194.31, 130.81, 'left'))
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
    sh.note('Pads on the board bottom; nothing\nis fitted and J5 is not in the BOM.\nVCC (+BATT) is the probe\'s '
            'level\nreference, not a supply.', 220.98, 106.68)


# ---------------------------------------------------------------- Display
def draw_display(sh):
    d = Draw(sh)
    comment(sh, 'FPC connector, panel rail caps, gate-voltage booster')
    # connector and the panel's rail capacitors (staircase: lower pins have the nearer caps)
    sh.block(101.6, 27.94, 279.4, 118.11, 'PANEL CONNECTOR AND RAILS',
             '1.54 in 200 x 200 SSD1681 panel (GDEY0154D67 class), 24-pin 0.5 mm FPC')
    jx = 248.92
    # The panel's tail folds back through the PCB slot into J1 on the board bottom. In the panel drawing (GDEY0154D67
    # p.6, front view, FPC at the bottom) pin 1 is on the left; the fold keeps it there, and J1's pad 1 is on the
    # right (front view). So J1 pin j carries panel pin 25 - j (12/12 review; v0.1 had them 1:1, mirrored). The
    # symbol is mirrored top to bottom, so the panel pins still read 1..24 down the page.
    j = d.part('J1', 'sct_connectors:FH34SRJ-24S-0.5SH50', 'FH34SRJ-24S-0.5SH(50)',
               'sct_connectors:CONN24x1_FH34SRJ-24S-0.5SH50_HIR', jx, 38.1 + 23 * 2.54, 0,
               mf('FH34SRJ-24S-0.5SH(50)', 'Hirose', '1.0 mm tall, top+bottom contact, board BOTTOM at the FPC '
                  'slot; placed by apply_to_kicad.py --place. Pin j = panel pin 25 - j (the tail folds back)'), 'tr',
               mirror='x')

    def jp(k):                                     # J1 pin carrying panel pin k (25, 26: the connector's tabs)
        return k if k in ('25', '26') else str(25 - int(k))
    pins = {'1': None, '2': 'GDR', '3': 'RESE', '4': None, '5': 'VSH2', '6': None, '7': None, '8': 'GND',
            '9': 'EPD_BUSY', '10': 'EPD_RST', '11': 'EPD_DC', '12': 'EPD_CS', '13': 'EPD_SCK', '14': 'EPD_MOSI',
            '15': '+EPD', '16': '+EPD', '17': 'GND', '18': 'VDD_EPD', '19': None, '20': 'VSH1',
            '21': 'VGH', '22': 'VSL', '23': 'VGL', '24': 'VCOM', '25': 'GND', '26': 'GND'}
    cy = 109.22                                    # the row of rail capacitors
    caps = {  # pin: (ref, x, value, rating, footprint, mpn)
        '24': ('C16', 233.68, '1u', '50 V', C0603, 'GRM188R61H105KAAL'),
        '23': ('C15', 223.52, '1u', '25 V', C0603, 'GRM188R61E105KA12'),
        '22': ('C13', 213.36, '1u', '25 V', C0603, 'GRM188R61E105KA12'),
        '21': ('C14', 203.2, '1u', '25 V', C0603, 'GRM188R61E105KA12'),
        '20': ('C11', 193.04, '1u', '25 V', C0603, 'GRM188R61E105KA12'),
        '18': ('C10', 182.88, '1u', '10 V', C0402, 'GRM155R61A105KE15'),
        '16': ('C17', 172.72, '4.7u', '6.3 V', C0402, 'GRM155R60J475ME47'),
        '5': ('C12', 154.94, '1u', '25 V', C0603, 'GRM188R61E105KA12'),
    }
    glob = {'EPD_BUSY', 'EPD_RST', 'EPD_DC', 'EPD_CS', 'EPD_SCK', 'EPD_MOSI'}
    for pin, net in pins.items():                  # keyed by PANEL pin; jp() gives J1's pin
        p = j.pin(jp(pin))
        if net is None:
            d.nc(j, jp(pin))
        elif pin in ('8', '17'):
            sh.wire(p, (p[0] - 2.54, p[1]))
            sh.power('GND', (p[0] - 2.54, p[1]), 'left')
        elif pin in ('25', '26', '15'):
            sh.wire(p, (p[0] - 2.54, p[1]))
        elif net in glob:
            d.lab(j, jp(pin), net, 12, glob=True, shape='output' if net == 'EPD_BUSY' else 'input')
        elif pin in ('2', '3'):
            d.lab(j, jp(pin), net, 2)
        if pin in caps:
            ref, x, val, volt, fp, mpn = caps[pin]
            c = d.part(ref, 'Device:C', val, fp, x, cy, 0, mf(mpn, 'Murata', '%s, as on the Waveshare e-Paper '
                                                                   'Driver HAT' % volt), 'right')
            sh.wire(p, (x, p[1]), c.pin('1'))
            d.pwr(c, '2', 'GND', 1)
            if pin == '16':
                sh.wire((x, p[1]), (x - 2.54, p[1]))
                sh.glabel('+EPD', (x - 2.54, p[1]), 'left', 'input')
            else:
                sh.label(net, (x + 2.54, p[1]), 'right')
    a, b = j.pin(jp('15')), j.pin(jp('16'))
    sh.wire((a[0] - 2.54, a[1]), (b[0] - 2.54, b[1]))
    a, b = j.pin('25'), j.pin('26')                # the tabs sit above the pin row (symbol mirrored)
    sh.wire((b[0] - 2.54, b[1]), (a[0] - 2.54, a[1]), (a[0] - 7.62, a[1]))
    sh.power('GND', (a[0] - 7.62, a[1]), 'down')
    sh.note('BS1 (panel pin 8) low = 4-wire SPI. TSCL/TSDA open:\nthe panel uses its internal temperature sensor.\n'
            'Pin names: Good Display GDEY0154D67 interface table.', 104.14, 38.1)

    sh.note('Caps from the Waveshare e-Paper Driver HAT:\nC10 10 V, C11 to C15 25 V, C16 (VCOM) 50 V.\n'
            'C17 decouples VCI and VDDIO.', 104.14, 88.9)

    # booster: L2 from +EPD to the switch node, Q2 low side with RESE sense, D1 -> VGH, pump -> VGL
    sh.block(20.32, 27.94, 99.06, 118.11, 'GATE-VOLTAGE BOOSTER', 'Good Display reference circuit')
    sy = 55.88                                     # the switch node row
    l2 = d.part('L2', 'Device:L', '10u', 'Inductor_SMD:L_TDK_MLZ2012_h1.25mm', 38.1, sy, 90,
                mf('MLZ2012N100LT000', 'TDK', '10 uH as on the Waveshare e-Paper Driver HAT; check Isat against '
                   'the RESE current limit'), 'above')
    sh.wire(l2.pin('1'), (27.94, sy))
    sh.glabel('+EPD', (27.94, sy), 'left', 'input')
    q = d.part('Q2', 'Transistor_FET:Si1308EDL', 'Si1308EDL', None, 48.26, sy + 5.08, 0,
               mf('SI1308EDL-T1-GE3', 'Vishay', 'Panel maker suggests Si1304BDL or Si1308EDL'), 'right')
    sw = q.pin('D')
    d1 = d.part('D1', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 80.01, sy, 180,
                mf('MBR0530T1G', 'onsemi'), 'above')
    sh.wire(l2.pin('2'), sw, d1.pin('A'))
    k = d1.pin('K')
    sh.wire(k, (96.52, sy))
    sh.label('VGH', (86.36, sy), 'right')
    tp(d, 'TP4', 'VGH', 96.52, sy, 'left')
    g, s = q.pin('G'), q.pin('S')
    sh.wire(g, (38.1, g[1]))
    sh.label('GDR', (38.1, g[1]), 'left')
    r5 = d.part('R5', 'Device:R', '10k', 'Resistor_SMD:R_0402_1005Metric', 40.64, g[1] + 3.81, 0,
                mf('RC0402FR-0710KL', 'Yageo', 'Holds Q2 off while the panel is unpowered (Waveshare HAT R3)'),
                'left')
    sh.wire(r5.pin('1'), (40.64, g[1]))
    d.pwr(r5, '2', 'GND', 1)
    r2 = d.part('R2', 'Device:R', '2.2', 'Resistor_SMD:R_0603_1608Metric', s[0], s[1] + 3.81, 0,
                mf('RC0603FR-072R2L', 'Yageo', 'RESE current sense: 2.2 ohm per the GDEY0154D67 reference circuit '
                   '(datasheet p.28; Waveshare HAT: 3 or 0.47 ohm)'), 'left')
    sh.wire(s, (s[0] + 5.08, s[1]))
    sh.label('RESE', (s[0] + 5.08, s[1]), 'right')
    d.pwr(r2, '2', 'GND', 1)
    # negative pump: C18 from the switch node to node N; D2 N -> GND; D3 VGL -> N
    c18 = d.part('C18', 'Device:C', '4.7u', C0805, 68.58, sy + 7.62, 0,
                 mf('GRM21BR61E475KA12', 'Murata', '25 V; 4.7 uF pump cap as on the Waveshare HAT (C3)'), 'right')
    ny = sy + 15.24
    sh.wire((68.58, sy), c18.pin('1'))
    sh.wire(c18.pin('2'), (68.58, ny))
    d2 = d.part('D2', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 73.66, ny + 3.81, 90,
                mf('MBR0530T1G', 'onsemi', 'anode at the pump node, cathode to GND'), 'right')
    d3 = d.part('D3', 'Diode:MBR0530', 'MBR0530', 'Diode_SMD:D_SOD-123', 82.55, ny, 0,
                mf('MBR0530T1G', 'onsemi', 'cathode at the pump node, anode to VGL'), 'above')
    sh.wire((68.58, ny), d2.pin('A'), d3.pin('K'))
    d.pwr(d2, 'K', 'GND', 1)
    sh.wire(d3.pin('A'), (96.52, ny))
    sh.label('VGL', (86.36, ny), 'right')
    tp(d, 'TP5', 'VGL', 96.52, ny, 'left')
    sh.note('Values from the Waveshare e-Paper Driver HAT.\nSW node: L2 to Q2 drain to D1 (VGH). C18 pumps\n'
            'node N negative: D2 clamps it, D3 charges VGL.\nR5 holds Q2 off while the panel is unpowered.',
            22.86, 92.71)

    x = 20.32
    for s_, kind in (('BRING-UP: GATE VOLTAGES\nDuring a full refresh, scope VGH at TP4 and VGL at TP5\n(about '
                      '+20 V and -20 V for SSD1681, guess). A slow or low\nVGH points at L2 saturating or at the R2 '
                      'value.', 'bringup'),
                     ('CAUTION: R2 (RESE) sets the booster current limit: 2.2 ohm\nper the GDEY0154D67 reference '
                      '(Good Display also fits\n47 uH there; L2 is the HAT\'s 10 uH). Scope TP4/TP5.', 'caution'),
                     ('LAYOUT: Keep the booster loop (L2, Q2, R2, D1,\nC14) tight and the SW node copper small. '
                      'J1 sits\non the board bottom at the FPC slot.', 'layout'),
                     ('CRITICAL: J1 PIN j = PANEL PIN 25 - j\nThe tail folds back through the slot: panel\npin 1 '
                      '(left in the GDEY0154D67 front view)\nlands on J1 pin 24. Nets follow panel pins.',
                      'critical')):
        lines = s_.split('\n')
        w = snap_up(max(len(ln) for ln in lines) * (1.2 if D.CALLOUT[kind][3] else 1.05) + 4.0)
        co(sh, s_, x, 121.92, kind, w)
        x = snap_up(x + w + 3.0)


# ---------------------------------------------------------------- Sensors and buttons
def draw_sensors(sh):
    d = Draw(sh)
    comment(sh, 'LIS2DS12 accelerometer, four snap domes')
    sh.block(20.32, 27.94, 177.8, 104.14, 'ACCELEROMETER',
             'screen and button roles in 90 deg steps (D-13), base tilt in install mode')
    u = d.part('U2', 'sct_sensors:LIS2DS12TR', 'LIS2DS12TR', 'sct_sensors:LGA-12_2X2X0P86_STM', 76.2, 76.2, 0,
               mf('LIS2DS12TR', 'STMicroelectronics', 'Aaron\'s pick 12/10. I2C at 0x1E (SA0 low). Ultra-low-power '
                  'mode below 1 uA at 1 Hz; 6D orientation interrupt for the 90 deg rotation'), 'tr',
               ref_at=(81.28, 58.42, 'left'), val_at=(81.28, 60.96, 'left'))
    names = {p['name']: p['number'] for p in u.pins.values()}
    ry = 50.8
    v, vio = u.pin(names['VDD']), u.pin(names['VDD_IO'])
    sh.wire((60.96, ry), (127.0, ry))
    sh.power('+BATT', (60.96, ry), 'up')
    sh.wire(v, (v[0], ry))
    sh.wire(vio, (vio[0], ry))
    hang(d, 'C20', '100n', 96.52, ry, fields=mf('GRM155R71C104KA88', 'Murata', 'Vdd'))
    hang(d, 'C21', '1u', 106.68, ry, fields=mf('GRM155R61A105KE15', 'Murata', 'Vdd_IO'))
    for ref, x, net in (('R3', 116.84, 'ACC_SCL'), ('R4', 127.0, 'ACC_SDA')):
        r = d.part(ref, 'Device:R', '10k', 'Resistor_SMD:R_0402_1005Metric', x, ry + 7.62, 0,
                   mf('RC0402FR-0710KL', 'Yageo', 'I2C pull-up'), 'right')
        sh.wire(r.pin('1'), (x, ry))
        d.lab(r, '2', net, 2, glob=True, shape='input' if net == 'ACC_SCL' else 'bidirectional')
    d.pwr(u, names['GND'], 'GND', 1)
    d.nc(u, names['NC'])
    rs = u.pin(names['RES'])
    sh.wire(rs, (rs[0] + 2.54, rs[1]))
    sh.power('GND', (rs[0] + 2.54, rs[1]), 'down')
    for nm, net, shape in (('SCL/SPC', 'ACC_SCL', 'input'), ('SDA/SDI', 'ACC_SDA', 'bidirectional')):
        p = u.pin(names[nm])
        sh.wire(p, (45.72, p[1]))
        sh.glabel(net, (45.72, p[1]), 'left', shape)
    d.lab(u, names['INT1'], 'ACC_INT1', 4, glob=True, shape='output')
    d.lab(u, names['INT2'], 'ACC_INT2', 4, glob=True, shape='output')
    p = u.pin(names['~{CS}'])
    sh.wire(p, (p[0] - 2.54, p[1]))
    sh.power('+BATT', (p[0] - 2.54, p[1]), 'up')
    p = u.pin(names['SDO/SA0'])
    sh.wire(p, (p[0] - 2.54, p[1]))
    sh.power('GND', (p[0] - 2.54, p[1]), 'down')
    sh.note('I2C at 0x1E: CS high selects I2C, SA0 low.\nR3, R4: the ACC bus pull-ups.\nINT1 carries the 6D '
            '(orientation) event,\nINT2 the wake-up.', 106.68, 78.74)

    sh.block(20.32, 109.22, 177.8, 152.4, 'BUTTONS',
             'metal snap domes N/E/S/W on the board top (D-16); active low, wake from System OFF')
    for i, (ref, net, where) in enumerate((('SW1', 'BTN_E', 'east'), ('SW2', 'BTN_N', 'north'),
                                           ('SW3', 'BTN_W', 'west'), ('SW4', 'BTN_S', 'south'))):
        x = 38.1 + 38.1 * i
        s = d.part(ref, 'Switch:SW_Push', 'GX05300', 'sct_electromechanical:SnapDome_Snaptron_GX05300_5mm_4Leg',
                   x, 127.0, 0, mf('GX05300', 'Snaptron', 'Dome %s at r 25.5; placed by apply_to_kicad.py '
                                   '--place. Held by a dome-retainer tape' % where), 'above')
        d.lab(s, '1', net, 2, glob=True, shape='output')
        d.pwr(s, '2', 'GND', 1)
    sh.note('No parts besides the domes: U1\'s internal pull-ups, debounce in firmware.', 22.86, 133.35)
    co(sh, 'LAYOUT: Domes are placed and locked by mechanical/ecad/apply_to_kicad.py --place\n(SW1 E, SW2 N, SW3 W, '
       'SW4 S). Roles rotate with the accelerometer, so the nets are\nnamed by position.', 22.86, 139.7, 'layout')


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
