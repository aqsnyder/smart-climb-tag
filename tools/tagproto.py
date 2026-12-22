#!/usr/bin/env python3
"""Reference codec for the tag's BLE protocol, version 1 (docs/ble-protocol.md).

Standard library only. The firmware (firmware/src/core/proto.c) and the app are both tested against the
vectors this file writes:

    python3 tools/tagproto.py vectors     # rewrite tools/vectors.json and firmware/tests/core/src/vectors.h
    python3 tools/tagproto.py check       # exit 1 if either file is stale

All integers are little-endian. Text is UTF-8, zero-padded to a fixed size.
"""
import hashlib
import hmac
import json
import os
import struct
import sys

PROTO_VERSION = 1
COMPANY_ID = 0xFFFF             # development only; a real Bluetooth SIG id is needed before selling

UUID_BASE = 'd9bd%04x-9bb1-4bb4-b442-86f6ee48ead6'
UUID = {name: UUID_BASE % n for name, n in {
    'service': 0x0001, 'challenge': 0x0002, 'route': 0x0003, 'votes': 0x0004, 'command': 0x0005,
    'scale': 0x0006, 'info': 0x0007}.items()}

# The byte that binds a signature to its characteristic. Commands use their opcode instead.
TARGET_ROUTE, TARGET_SCALE = 0x81, 0x82

OP = {'IDENTIFY': 0x01, 'RETIRE': 0x02, 'CLEAR_VOTES': 0x03, 'SET_TIME': 0x04, 'SET_CONFIG': 0x05, 'CLAIM': 0x06,
      'REKEY': 0x07, 'FACTORY_RESET': 0x08, 'DFU_ENABLE': 0x09, 'SHIP_MODE': 0x0A, 'LEVEL_BASE': 0x0B}

ERR = {'OK': 0x00, 'BAD_LENGTH': 0x80, 'BAD_SIGNATURE': 0x81, 'WRONG_STATE': 0x82, 'NOT_PAIRING': 0x83,
       'BAD_VERSION': 0x84, 'BAD_VALUE': 0x85, 'ROUTE_MISMATCH': 0x86, 'UNKNOWN_OPCODE': 0x87, 'STORAGE': 0x88}

STATE = {'UNCLAIMED': 0, 'IDLE': 1, 'LIVE': 2, 'VOTING': 3, 'PAIRING': 4, 'LEVEL': 5}

FLAG = {'PAIRING': 0x01, 'LOW_BATTERY': 0x02, 'DRIFT': 0x04, 'UNCLAIMED': 0x08, 'TILTED': 0x10, 'DFU': 0x20}

NONE8, TILT_NONE = 0xFF, 0x7FFF
SCALE_LABELS, LABEL_LEN = 16, 10


# ---------------------------------------------------------------- crypto
def _hmac(key, *parts):
    return hmac.new(key, b''.join(parts), hashlib.sha256).digest()


def sign(key, challenge, tag_id, target, payload):
    """8-byte signature. `target` is TARGET_ROUTE, TARGET_SCALE or the command's opcode."""
    assert len(key) == 16 and len(challenge) == 8
    return _hmac(key, b'sct1', challenge, struct.pack('<IB', tag_id, target), payload)[:8]


def signed(key, challenge, tag_id, target, payload):
    """The bytes to write: payload then signature."""
    return payload + sign(key, challenge, tag_id, target, payload)


def wrap_key(wrapping_key, label, challenge, new_key):
    """XOR `new_key` with a one-time pad from the QR secret (label b'claim') or the old gym key (b'rekey')."""
    pad = _hmac(wrapping_key, label, challenge)[:16]
    return bytes(a ^ b for a, b in zip(new_key, pad))


def gym_hash(gym_key):
    """The 2-byte gym id in the advert, so an app can skip other gyms' tags."""
    return struct.unpack('<H', _hmac(gym_key, b'gym-id')[:2])[0]


# ---------------------------------------------------------------- fields
def text(s, n):
    b = s.encode('utf-8')
    if len(b) > n:
        raise ValueError('%r is over %d bytes' % (s, n))
    return b.ljust(n, b'\0')


def untext(b):
    return b.split(b'\0', 1)[0].decode('utf-8')


ADVERT = struct.Struct('<HBIHHBBBHBB')          # 18 bytes, company id first


def advert(tag_id, gym, route_id, scale_id, grade, median_x2, votes, battery, flags):
    return ADVERT.pack(COMPANY_ID, PROTO_VERSION, tag_id, gym, route_id, scale_id, grade, median_x2, votes, battery,
                       flags)


def parse_advert(b):
    k = ('company', 'version', 'tag_id', 'gym_hash', 'route_id', 'scale_id', 'grade', 'median_x2', 'votes',
         'battery', 'flags')
    return dict(zip(k, ADVERT.unpack(b[:ADVERT.size])))


ROUTE = struct.Struct('<HBB12s12s4sBBBB')       # 36 bytes


def route(route_id, scale_id, grade, colour, zone, initials, year, month, day, flags=0):
    return ROUTE.pack(route_id, scale_id, grade, text(colour, 12), text(zone, 12), text(initials, 4), year - 2000,
                      month, day, flags)


def parse_route(b):
    r = ROUTE.unpack(b)
    return dict(route_id=r[0], scale_id=r[1], grade=r[2], colour=untext(r[3]), zone=untext(r[4]),
                initials=untext(r[5]), year=2000 + r[6], month=r[7], day=r[8], flags=r[9])


def scale(scale_id, labels):                    # 162 bytes
    if not 1 <= len(labels) <= SCALE_LABELS:
        raise ValueError('1 to 16 labels')
    return struct.pack('<BB', scale_id, len(labels)) + b''.join(
        text(s, LABEL_LEN) for s in list(labels) + [''] * (SCALE_LABELS - len(labels)))


def parse_scale(b):
    return dict(scale_id=b[0], labels=[untext(b[2 + i * LABEL_LEN:][:LABEL_LEN]) for i in range(b[1])])


VOTES = struct.Struct('<HBBHBB16H')             # 40 bytes


def votes(route_id, scale_id, grade, bins):
    bins = list(bins) + [0] * (16 - len(bins))
    return VOTES.pack(route_id, scale_id, grade, min(sum(bins), 0xFFFF), median_x2(bins), 0, *bins)


def parse_votes(b):
    v = VOTES.unpack(b)
    return dict(route_id=v[0], scale_id=v[1], grade=v[2], total=v[3], median_x2=v[4], bins=list(v[6:]))


def median_x2(bins):
    """Twice the median bin index (so 9 is "4.5"), or 0xFF with no votes."""
    n = sum(bins)
    if not n:
        return NONE8

    def at(k):                                  # the k-th vote, counted from 0
        for i, c in enumerate(bins):
            if k < c:
                return i
            k -= c
    return at((n - 1) // 2) + at(n // 2)


INFO = struct.Struct('<BBBBIBBHhBBI')           # 20 bytes


def info(fw, tag_id, state, battery, battery_mv, tilt, rotation, flags, uptime):
    return INFO.pack(PROTO_VERSION, fw[0], fw[1], fw[2], tag_id, state, battery, battery_mv, tilt, rotation, flags,
                     uptime)


def parse_info(b):
    v = INFO.unpack(b)
    return dict(version=v[0], fw=list(v[1:4]), tag_id=v[4], state=v[5], battery=v[6], battery_mv=v[7],
                tilt_tenths=v[8], rotation=v[9], flags=v[10], uptime_s=v[11])


def qr(tag_id, secret):
    return 'SCT:1/%08X/%s' % (tag_id, secret.hex().upper())


# Command arguments (what follows the opcode)
def cmd(name, args=b''):
    return bytes([OP[name]]) + args


def set_config(cooldown_s=10, hourly_cap=120, min_votes=5, open_min=0, close_min=0):
    return struct.pack('<BHBHH', cooldown_s, hourly_cap, min_votes, open_min, close_min)


def set_time(unix_utc, tz_offset_min):
    return struct.pack('<Ih', unix_utc, tz_offset_min)


# ---------------------------------------------------------------- vectors
def make_vectors():
    key = bytes(range(0x00, 0x10))
    key2 = bytes(range(0xF0, 0x100))
    secret = bytes(range(0xA0, 0xB0))
    chal = bytes.fromhex('0123456789abcdef')
    tag = 0x12AB3F9A
    v = {'about': 'BLE protocol v1 test vectors, written by tools/tagproto.py. Do not edit by hand. Bytes are hex.',
         'uuid': UUID, 'error': ERR, 'state': STATE, 'opcode': OP, 'flag': FLAG,
         'keys': {'gym_key': key.hex(), 'new_gym_key': key2.hex(), 'qr_secret': secret.hex(),
                  'challenge': chal.hex(), 'tag_id': tag},
         'gym_hash': [{'gym_key': k.hex(), 'gym_hash': gym_hash(k)} for k in (key, key2)]}

    ads = [dict(tag_id=tag, gym=gym_hash(key), route_id=1234, scale_id=1, grade=5, median_x2=11, votes=23,
                battery=87, flags=0),
           dict(tag_id=tag, gym=0, route_id=0, scale_id=NONE8, grade=NONE8, median_x2=NONE8, votes=0, battery=100,
                flags=FLAG['UNCLAIMED'] | FLAG['PAIRING'])]
    v['advert'] = [{'in': a, 'hex': advert(**a).hex()} for a in ads]
    v['qr'] = [{'tag_id': tag, 'secret': secret.hex(), 'text': qr(tag, secret)}]

    r = dict(route_id=1234, scale_id=1, grade=5, colour='ORANGE', zone='CAVE', initials='JR', year=2026, month=12,
             day=8, flags=0)
    r2 = dict(route_id=65535, scale_id=3, grade=0, colour='TÜRKIS', zone='SLAB LEFT 12', initials='ABCD', year=2027,
              month=1, day=31, flags=1)
    v['route'] = [{'in': x, 'payload': route(**x).hex(),
                   'write': signed(key, chal, tag, TARGET_ROUTE, route(**x)).hex()} for x in (r, r2)]
    vscale = dict(scale_id=1, labels=['VB'] + ['V%d' % i for i in range(11)])
    circuit = dict(scale_id=3, labels=['Yellow', 'Green', 'Blue', 'Red', 'Black'])
    full = dict(scale_id=2, labels=['4', '5', '5+', '6A', '6A+', '6B', '6B+', '6C', '6C+', '7A', '7A+', '7B', '7B+',
                                    '7C', '7C+', '8A'])
    v['scale'] = [{'in': x, 'payload': scale(**x).hex(),
                   'write': signed(key, chal, tag, TARGET_SCALE, scale(**x)).hex()} for x in (vscale, circuit, full)]

    cmds = [('IDENTIFY', {}, b''), ('RETIRE', {'route_id': 1234}, struct.pack('<H', 1234)),
            ('CLEAR_VOTES', {'route_id': 1234}, struct.pack('<H', 1234)),
            ('SET_TIME', {'unix_utc': 1798000000, 'tz_offset_min': -300}, set_time(1798000000, -300)),
            ('SET_CONFIG', dict(cooldown_s=10, hourly_cap=120, min_votes=5, open_min=360, close_min=1380),
             set_config(10, 120, 5, 360, 1380)),
            ('FACTORY_RESET', {}, b''), ('DFU_ENABLE', {}, b''), ('SHIP_MODE', {}, b''), ('LEVEL_BASE', {}, b'')]
    v['command'] = [{'op': n, 'in': i, 'payload': cmd(n, a).hex(),
                     'write': signed(key, chal, tag, OP[n], cmd(n, a)).hex()} for n, i, a in cmds]
    claim = cmd('CLAIM', wrap_key(secret, b'claim', chal, key))
    rekey = cmd('REKEY', wrap_key(key, b'rekey', chal, key2))
    v['claim'] = {'signed_with': 'qr_secret', 'new_key': key.hex(), 'payload': claim.hex(),
                  'write': signed(secret, chal, tag, OP['CLAIM'], claim).hex()}
    v['rekey'] = {'signed_with': 'gym_key', 'new_key': key2.hex(), 'payload': rekey.hex(),
                  'write': signed(key, chal, tag, OP['REKEY'], rekey).hex()}

    hists = [[0, 0, 0, 1, 4, 9, 6, 2, 1], [], [0, 0, 1, 1], [3], [0] * 15 + [7], [2, 0, 0, 0, 2]]
    v['votes'] = [{'route_id': 1234, 'scale_id': 1, 'grade': 5, 'bins': h + [0] * (16 - len(h)),
                   'total': sum(h), 'median_x2': median_x2(h), 'hex': votes(1234, 1, 5, h).hex()} for h in hists]
    i = dict(fw=(0, 1, 0), tag_id=tag, state=STATE['LIVE'], battery=87, battery_mv=2950, tilt=-35, rotation=1,
             flags=0, uptime=86400)
    v['info'] = [{'in': i, 'hex': info(**i).hex()}]
    v['challenge'] = [{'challenge': chal.hex(), 'last_result': ERR['BAD_SIGNATURE'],
                       'hex': (chal + bytes([ERR['BAD_SIGNATURE']])).hex()}]
    return v


def c_header(v):
    out = ['/* Written by tools/tagproto.py from the same data as tools/vectors.json. Do not edit. */', '#pragma once',
           '#include <stdint.h>', '']

    def arr(name, hexstr):
        b = bytes.fromhex(hexstr)
        rows = [', '.join('0x%02x' % x for x in b[i:i + 16]) for i in range(0, len(b), 16)]
        out.append('static const uint8_t %s[] = {\n\t%s\n};' % (name, ',\n\t'.join(rows)))
    for k in ('gym_key', 'new_gym_key', 'qr_secret', 'challenge'):
        arr('VEC_' + k.upper(), v['keys'][k])
    out.append('#define VEC_TAG_ID 0x%08xU' % v['keys']['tag_id'])
    out.append('#define VEC_GYM_HASH 0x%04x' % v['gym_hash'][0]['gym_hash'])
    out.append('#define VEC_QR_TEXT "%s"' % v['qr'][0]['text'])
    for i, a in enumerate(v['advert']):
        arr('VEC_ADVERT_%d' % i, a['hex'])
    for i, a in enumerate(v['route']):
        arr('VEC_ROUTE_%d' % i, a['write'])
    for i, a in enumerate(v['scale']):
        arr('VEC_SCALE_%d' % i, a['write'])
    for a in v['command']:
        arr('VEC_CMD_' + a['op'], a['write'])
    arr('VEC_CLAIM', v['claim']['write'])
    arr('VEC_REKEY', v['rekey']['write'])
    arr('VEC_INFO', v['info'][0]['hex'])
    out.append('struct vec_votes { uint16_t bins[16]; uint8_t median_x2; uint8_t hex[40]; };')
    out.append('static const struct vec_votes VEC_VOTES[] = {')
    for a in v['votes']:
        out.append('\t{ { %s }, %d,\n\t  { %s } },' % (', '.join(map(str, a['bins'])), a['median_x2'], ', '.join(
            '0x%02x' % x for x in bytes.fromhex(a['hex']))))
    out.append('};')
    return '\n'.join(out) + '\n'


def outputs():
    here = os.path.dirname(os.path.abspath(__file__))
    v = make_vectors()
    return {os.path.join(here, 'vectors.json'): json.dumps(v, indent=2, ensure_ascii=False) + '\n',
            os.path.join(here, '..', 'firmware', 'tests', 'core', 'src', 'vectors.h'): c_header(v)}


def main(argv):
    if argv[1:] == ['vectors']:
        for p, s in outputs().items():
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(s)
        return 0
    if argv[1:] == ['check']:
        stale = [p for p, s in outputs().items() if not os.path.exists(p) or open(p, encoding='utf-8').read() != s]
        for p in stale:
            print('stale: %s (run tools/tagproto.py vectors)' % os.path.relpath(p))
        return 1 if stale else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
