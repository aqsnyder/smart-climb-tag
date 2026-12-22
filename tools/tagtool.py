#!/usr/bin/env python3
"""Talk to a tag from a laptop, without the app: claim, assign, read, retire. Needs `pip install bleak`.

    python3 tools/tagtool.py scan
    python3 tools/tagtool.py claim 'SCT:1/3F9A21C4/...'     # the text of the pairing QR (hold OK for 2 s)
    python3 tools/tagtool.py assign 3F9A21C4 V5 --colour ORANGE --zone CAVE --initials AS
    python3 tools/tagtool.py read 3F9A21C4
    python3 tools/tagtool.py command 3F9A21C4 IDENTIFY      # or RETIRE, CLEAR_VOTES, LEVEL_BASE, DFU_ENABLE, ...
    python3 tools/tagtool.py badsig 3F9A21C4                # passes if the tag refuses a wrong key

The gym key is made on first use and kept in ~/.sct-bench-key: a bench key, not the gym's.
"""
import argparse
import asyncio
import datetime
import os
import sys
import time

import tagproto as p

KEY_FILE = os.path.expanduser('~/.sct-bench-key')
V_SCALE = ['VB'] + ['V%d' % i for i in range(11)]
SCALE_ID = 1
ERR_NAME = {v: k for k, v in p.ERR.items()}
STATE_NAME = {v: k for k, v in p.STATE.items()}


class Refused(Exception):
    pass


def bench_key():
    if not os.path.exists(KEY_FILE):
        with os.fdopen(os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
            f.write(os.urandom(16).hex())
    with open(KEY_FILE) as f:
        return bytes.fromhex(f.read().strip())


async def scan(seconds):
    """{tag id: (device, advert fields, rssi)}"""
    from bleak import BleakScanner

    found = {}
    for dev, adv in (await BleakScanner.discover(timeout=seconds, return_adv=True)).values():
        data = adv.manufacturer_data.get(p.COMPANY_ID)
        if data is not None and len(data) == p.ADVERT.size - 2:
            a = p.parse_advert(p.COMPANY_ID.to_bytes(2, 'little') + data)
            if a['version'] == p.PROTO_VERSION:
                found[a['tag_id']] = (dev, a, adv.rssi)
    return found


class Tag:
    """One connection. `client` is a connected bleak client."""

    def __init__(self, client, tag_id):
        self.client, self.tag_id = client, tag_id

    async def read(self, name):
        return bytes(await self.client.read_gatt_char(p.UUID[name]))

    async def write(self, name, key, payload):
        """Signed write. `payload` is bytes, or a function of the challenge (CLAIM and REKEY wrap a key with it)."""
        challenge = (await self.read('challenge'))[:8]
        if callable(payload):
            payload = payload(challenge)
        target = {'route': p.TARGET_ROUTE, 'scale': p.TARGET_SCALE}.get(name, payload[0])
        failure = None
        try:
            await self.client.write_gatt_char(p.UUID[name], p.signed(key, challenge, self.tag_id, target, payload),
                                              response=True)
        except Exception as e:  # the reason is in Challenge: BLE stacks report ATT application errors differently
            failure = e
        after = await self.read('challenge')
        if after[:8] == challenge:
            raise failure or RuntimeError('the write never reached the tag')
        if after[8] != p.ERR['OK']:
            raise Refused(ERR_NAME.get(after[8], hex(after[8])))

    async def command(self, name, key, args=b''):
        await self.write('command', key, p.cmd(name, args))

    async def set_time(self, key):
        offset = datetime.datetime.now().astimezone().utcoffset()
        await self.command('SET_TIME', key, p.set_time(int(time.time()), int(offset.total_seconds() // 60)))

    async def claim(self, secret, gym_key):
        await self.write('command', secret,
                         lambda c: p.cmd('CLAIM', p.wrap_key(secret, b'claim', c, gym_key)))
        await self.set_time(gym_key)

    async def assign(self, key, grade, colour, zone, initials):
        await self.set_time(key)
        old = p.parse_route(await self.read('route'))['route_id']
        scale = p.scale(SCALE_ID, V_SCALE)
        if await self.read('scale') != scale:
            if old:
                await self.command('RETIRE', key, old.to_bytes(2, 'little'))
            await self.write('scale', key, scale)
        d = datetime.date.today()
        await self.write('route', key, p.route(old % 0xFFFF + 1, SCALE_ID, V_SCALE.index(grade), colour, zone,
                                               initials, d.year, d.month, d.day))

    async def show(self):
        i = p.parse_info(await self.read('info'))
        print('state %s, battery %d mV (%d%%), tilt %s, firmware %s' % (
            STATE_NAME.get(i['state'], i['state']), i['battery_mv'], i['battery'],
            'unknown' if i['tilt_tenths'] == p.TILT_NONE else '%.1f deg' % (i['tilt_tenths'] / 10), '.'.join(map(str, i['fw']))))
        r = p.parse_route(await self.read('route'))
        if r['route_id']:
            labels = p.parse_scale(await self.read('scale'))['labels']
            v = p.parse_votes(await self.read('votes'))
            print('route %d: %s %s %s, set by %s' % (r['route_id'], labels[r['grade']], r['colour'], r['zone'],
                                                   r['initials']))
            print('votes %d: %s' % (v['total'], ', '.join('%s x%d' % (labels[n], c)
                                                        for n, c in enumerate(v['bins']) if c) or 'none'))


async def act(tag, a):
    if a.action == 'claim':
        await tag.claim(bytes.fromhex(a.qr.split('/')[2]), bench_key())
    elif a.action == 'assign':
        await tag.assign(bench_key(), a.grade, a.colour, a.zone, a.initials)
    elif a.action == 'command':
        args = await tag.read('route') if a.name in ('RETIRE', 'CLEAR_VOTES') else b''
        await tag.command(a.name, bench_key(), args[:2])
        if a.name in ('SHIP_MODE', 'FACTORY_RESET'):
            return
    elif a.action == 'badsig':
        try:
            await tag.command('IDENTIFY', os.urandom(16))
        except Refused as e:
            if str(e) == 'BAD_SIGNATURE':
                print('refused with BAD_SIGNATURE, as it should be')
                return
            raise
        raise SystemExit('FAIL: the tag took a write signed with a random key')
    await tag.show()


async def run(a):
    from bleak import BleakClient

    tags = await scan(a.seconds)
    if a.action == 'scan':
        for tag_id, (_, adv, rssi) in sorted(tags.items(), key=lambda t: -t[1][2]):
            print('%08X  %d dBm  %s' % (tag_id, rssi, {k: v for k, v in adv.items() if k not in ('company', 'tag_id')}))
        print('%d tags' % len(tags))
        return
    tag_id = int(a.qr.split('/')[1] if a.action == 'claim' else a.tag, 16)
    if tag_id not in tags:
        raise SystemExit('tag %08X not heard in %g s' % (tag_id, a.seconds))
    async with BleakClient(tags[tag_id][0]) as client:
        await act(Tag(client, tag_id), a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seconds', type=float, default=8, help='how long to scan')
    sub = ap.add_subparsers(dest='action', required=True)
    sub.add_parser('scan')
    sub.add_parser('claim').add_argument('qr')
    s = sub.add_parser('assign')
    s.add_argument('tag')
    s.add_argument('grade', choices=V_SCALE)
    s.add_argument('--colour', default='ORANGE')
    s.add_argument('--zone', default='BENCH')
    s.add_argument('--initials', default='AS')
    sub.add_parser('read').add_argument('tag')
    sub.add_parser('badsig').add_argument('tag')
    s = sub.add_parser('command')
    s.add_argument('tag')
    s.add_argument('name', choices=[o for o in p.OP if o not in ('CLAIM', 'REKEY', 'SET_TIME', 'SET_CONFIG')])
    try:
        asyncio.run(run(ap.parse_args()))
    except Refused as e:
        sys.exit('the tag refused: %s' % e)


if __name__ == '__main__':
    main()
