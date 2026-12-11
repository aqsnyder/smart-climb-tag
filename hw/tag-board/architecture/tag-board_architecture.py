#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tag board: the architecture diagram for the schematic's Architecture page.

    python3 hw/tools/archdiagram.py hw/tag-board/architecture/tag-board_architecture.py      the SVG beside this file
    python3 hw/tools/frontpages.py hw/tag-board                                              and onto the page

Canvas: 380 x 252 mm, drawn 1:1 on the A3 Architecture page, its top left corner at (20, 32) mm of the page. The
title block covers the bottom right (nothing at x >= 200, y >= 204); the footnotes sit to its left.

Every block, part number, pin and net here comes from the sheets drawn by scripts/draw_schematic.py. After a
schematic change, change this file with it, then run frontpages.py. Coordinates are mm.
"""
import os

from archdiagram import Diagram, paged, project_vars, sheet_pages

W, H = 380.0, 252.0
SPLIT = (200.0, 204.0)
KEEPOUT = (SPLIT[0], SPLIT[1], W, H)
REGION_SHEET = {'POWER': 'Power', 'MCU': 'MCU', 'DISPLAY': 'Display', 'SENSORS AND BUTTONS': 'Sensors and buttons'}


def build():
    here = os.path.dirname(os.path.abspath(__file__))
    var = project_vars('tag-board', here, BOARD_NAME='Tag board', REVISION='0.1')
    pages = sheet_pages('tag-board', here)
    d = Diagram('tag-board_architecture', 'Smart climb tag %s, Rev %s: architecture' % (var['BOARD_NAME'],
                                                                                         var['REVISION']),
                W, H, keepout=KEEPOUT)
    d.split = SPLIT
    d.rail_sample = ('+BATT', 'power')

    def title(name):
        return paged(name, pages, REGION_SHEET[name])

    LX, LW = 1.0, 36.0            # off-board column on the left: the cell, the legend
    RX, RW = 343.0, 36.0          # off-board column on the right: phone, panel, debugger
    U1X, U1W = 152.0, 58.0
    CH = 227.0                    # the channel between U1 and the right-hand regions: line labels sit there
    VX = 143.0                    # +BATT down to U1, between POWER and MCU

    d.board(41.0, 1.5, 297.5, 199.0, 'Smart climb tag · %s · Rev %s · 66 mm round, 2 layers, 1.0 mm · '
            'clamped between the shells, no screws into it' % (var['BOARD_NAME'], var['REVISION']))

    # ------------------------------------------------------------------------------------------ regions
    d.region(44, 5, 93, 56, title('POWER'))
    d.region(148, 5, 66, 190, title('MCU'))
    d.region(240, 42, 95, 92, title('DISPLAY'))
    d.region(240, 138, 95, 46, title('SENSORS AND BUTTONS'))

    # -------------------------------------------------------------------------------------------- power
    cell = d.block('CELL', LX, 12, LW, 'CR2450 cell', ['off-board, in the', 'battery door, 3.0 V'], kind='off')
    jc = d.block('JC', 48, 13, 46, 'Cell contacts', ['J2 Keystone 122 (+), side finger',
                                                     'J3 Keystone 112 (−), centre'], note=1)
    jp1 = d.pill('JP1', 110, jc.cy, 'JP1')
    bulk = d.block('BULK', 98, 26, 36, 'Bulk capacitors', ['C1, C2 47 µF, 0805'])
    d.line('power', [cell.R(jc.cy), jc.L()])
    d.line('power', [jc.R(), jp1.L()], arrow='none', label={'s': 'VBAT', 'at': 'above', 'x': 100.5})
    d.line('power', [(124, jc.cy), bulk.T(124)], arrow='none', dot='s')
    d.table(46.5, 40, [17, 71], [
        ['TP6, TP1', 'VBAT, +BATT: the meter, with JP1 cut'],
        ['TP2', 'GND'],
        ['TP3–TP5', '+EPD, VGH, VGL'],
    ], head=False, rowpad=0.8)

    # ---------------------------------------------------------------------------------------------- MCU
    dcdc = d.block('DCDC', 150, 12, 31, 'DC/DC, decoupling', ['L1 4.7 µH, DCC–DECD', 'C4 4.7 µF · C5 100 nF'])
    y1 = d.block('Y1', 184, 12, 28, 'LFXO crystal', ['Y1 FC-12M 32.768k', 'C6, C7 (DNP)'])
    u1 = d.block('U1', U1X, 31, U1W, 'U1 Raytac AN54LV-15',
                 ['nRF54L15 module with', 'chip antenna (D-18)', 'no regulator: runs from', 'the cell, DC/DC mode'],
                 h=142, align='c')
    d.note(5, 206.0, 27.4)
    facts = ['SPI: SPIM00 on P2', 'I2C: P1.11, P1.12', 'Buttons on P0:', 'wake from System OFF',
             'LFXO load caps: internal', 'Spare: P0.04, P1.02–P1.10,', 'P1.15, P2.08–P2.10']
    for i, s in enumerate(facts):
        u1.text(U1X + U1W / 2.0, 96 + 3.3 * i, s, anchor='middle')
    d.line('power_local', [dcdc.B(165.5), u1.T(165.5)], arrow='none', label={'s': 'DCC, DECD', 'at': 'right',
                                                                               'dx': 0.7})
    d.line('clock', [y1.B(198), u1.T(198)], arrow='none', label={'s': 'XL1, XL2', 'at': 'left', 'dx': -0.7})
    d.line('power', [jp1.R(), (VX, jc.cy), (VX, 46), u1.pin('l', 46, 'VDD_NRF', bold=True)],
           label={'s': '+BATT', 'at': 'above', 'seg': 0, 'x': 128.0})
    j5 = d.block('J5', U1X, 179, U1W, 'J5 Tag-Connect TC2030-NL', ['SWD pads on the bottom, not fitted'])
    d.line('debug', [u1.B(181), j5.T(181)], arrow='both', label={'s': 'SWD, NRESET, SWO', 'at': 'right',
                                                                     'dx': 0.7})
    phone = d.block('PHONE', RX, 30, RW, 'Phone', ['setter and climber', 'apps, over BLE'], kind='off')
    d.line('rf', [u1.pin('r', phone.cy, 'antenna'), phone.L()], air=True, arrow='both')
    dk = d.block('DK', RX, 180, RW, 'nRF54L15 DK', ['off-board debugger,', 'TC2030 cable'], kind='off')
    d.line('cable', [j5.R(dk.cy), dk.L()])

    # ------------------------------------------------------------------------------------------ display
    q1 = d.block('Q1', 244, 48, 54, 'E-paper supply switch', ['Q1 DMG2305UX · R1 1 MΩ', 'drawn on the Power sheet'],
                 tag='+BATT', note=2)
    boost = d.block('BOOST', 244, 69, 54, 'Gate-voltage booster',
                    ['L2 10 µH · Q2 Si1308EDL · R2 3 Ω', 'D1–D3 MBR0530 · C18 4.7 µF', 'R5 10 kΩ holds Q2 off'],
                    note=3)
    caps = d.block('CAPS', 244, 95, 54, 'Panel rail capacitors', ['C10–C16 1 µF, 10 to 50 V', 'C17 4.7 µF on +EPD'])
    j1 = d.block('J1', 318, 48, 14, 'J1', ['FPC', '24-pin', '0.5 mm', 'board', 'bottom'], h=82, align='c')
    d.line('ctl', [u1.pin('r', q1.cy, 'P2.06'), q1.L()], label={'s': 'EPD_PWR_N', 'x': CH})
    d.line('power', [q1.R(), j1.L(q1.cy)], label={'s': '+EPD', 'at': 'above', 'x': 310.0})
    d.line('power', [(302, q1.cy), (302, 72.5), boost.R(72.5)], dot='s')
    d.line('power_local', [boost.R(78.5), j1.L(78.5)], arrow='none', label={'s': 'VGH, VGL', 'at': 'above',
                                                                            'x': 310.0}, n=2)
    d.line('ctl', [j1.L(83.5), boost.R(83.5)], label={'s': 'GDR, RESE', 'at': 'below', 'x': 307.0}, arrow='both')
    d.line('power_local', [j1.L(caps.cy), caps.R()], arrow='none', label={'s': 'rails', 'at': 'above',
                                                                          'x': 310.0})
    d.line('bus', [u1.pin('r', 120, 'P2.01–P2.05, P2.09'), j1.L(120)], label={'s': 'EPD SPI, control', 'x': CH},
           n={'n': 6, 't': 0.6})
    panel = d.block('PANEL', RX, 68, RW, 'E-paper panel', ['1.54 in, 200 × 200', 'SSD1681 controller',
                                                           'GDEY0154D67 class'], kind='off')
    d.line('cable', [j1.R(panel.cy), panel.L()])

    # -------------------------------------------------------------------------------- sensors and buttons
    u2 = d.block('U2', 244, 146, 54, 'Accelerometer', ['U2 LIS2DS12TR · I2C 0x1E', 'R3, R4 10 kΩ · C20, C21'],
                 tag='+BATT')
    sw = d.block('SW', 244, 161, 54, 'Snap domes', ['SW1–SW4 Snaptron GX05300', 'N, E, S, W on the top, to GND'],
                 note=4)
    d.line('bus', [u1.pin('r', 149.5, 'P1.11, P1.12'), u2.L(149.5)], label={'s': 'ACC I2C', 'x': CH})
    d.line('ctl', [u2.L(154.5), u1.pin('r', 154.5, 'P1.10, P1.13')], label={'s': 'ACC_INT1, INT2', 'x': CH})
    d.line('ctl', [sw.L(), u1.pin('r', sw.cy, 'P0.00–P0.03')], label={'s': 'BTN_N, E, S, W', 'x': CH})

    # ------------------------------------------------------------------------------- legend and footnotes
    d.legend(LX, 66, LW, max_y=203.4)
    d.footnotes(LX, 204.6, 198, {
        1: 'No reverse-polarity FET: a reversed cell puts both contacts on its can, so it cannot drive current.',
        2: 'Before EPD_PWR_N goes high (panel off), firmware drives every EPD line low, or the SPI pins back-power '
           'the panel.',
        3: 'R2 sets the booster current limit: 3 Ω (Waveshare setting A) or 0.47 Ω (B), chosen per panel. To '
           'confirm for this panel.',
        4: 'Domes are named by position. Their roles rotate with the screen in 90° steps, from the '
           'accelerometer (D-13).',
        5: 'U1 sits at the board edge, antenna end out, with no copper under the antenna on either layer.',
    }, max_y=251.6, between=0.55, lead=5.0, mark_r=1.6)
    return d


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
    import archdiagram
    sys.exit(archdiagram.main([os.path.abspath(__file__)] + sys.argv[1:]))
