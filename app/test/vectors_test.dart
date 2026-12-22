// The app, the firmware and tools/tagproto.py must agree byte for byte. All three test against tools/vectors.json.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:smart_climb_setter/data/records.dart';
import 'package:smart_climb_setter/protocol/advert.dart';
import 'package:smart_climb_setter/protocol/gatt.dart';
import 'package:smart_climb_setter/protocol/messages.dart';
import 'package:smart_climb_setter/protocol/signing.dart';

Uint8List unhex(String s) =>
    Uint8List.fromList([for (var i = 0; i < s.length; i += 2) int.parse(s.substring(i, i + 2), radix: 16)]);
String hex(List<int> b) => b.map((x) => x.toRadixString(16).padLeft(2, '0')).join();

void main() {
  final v = jsonDecode(File('../tools/vectors.json').readAsStringSync()) as Map<String, dynamic>;
  final keys = v['keys'] as Map<String, dynamic>;
  final gymKey = unhex(keys['gym_key'] as String);
  final newKey = unhex(keys['new_gym_key'] as String);
  final secret = unhex(keys['qr_secret'] as String);
  final challenge = unhex(keys['challenge'] as String);
  final tagId = keys['tag_id'] as int;
  String write(Uint8List key, int target, Uint8List payload) => hex(signed(key, challenge, tagId, target, payload));

  test('UUIDs, opcodes, errors, states and flags', () {
    expect(v['uuid'], {
      'service': Gatt.service,
      'challenge': Gatt.challenge,
      'route': Gatt.route,
      'votes': Gatt.votes,
      'command': Gatt.command,
      'scale': Gatt.scale,
      'info': Gatt.info,
    });
    String name(String upper) => upper.toLowerCase().replaceAllMapped(RegExp('_(.)'), (m) => m[1]!.toUpperCase());
    Map<String, int> table(String k) => (v[k] as Map<String, dynamic>).map((n, code) => MapEntry(name(n), code as int));
    expect(table('opcode'), {for (final o in Op.values) o.name: o.code});
    expect(table('error'), {'ok': 0, for (final e in TagError.values) e.name: e.code});
    expect(table('state'), {for (final s in TagState.values) s.name: s.index});
    expect(table('flag'), {
      'pairing': TagFlag.pairing,
      'lowBattery': TagFlag.lowBattery,
      'drift': TagFlag.drift,
      'unclaimed': TagFlag.unclaimed,
      'tilted': TagFlag.tilted,
      'dfu': TagFlag.dfu,
    });
  });

  test('gym hash', () {
    for (final g in v['gym_hash'] as List) {
      expect(gymHash(unhex(g['gym_key'] as String)), g['gym_hash']);
    }
  });

  test('adverts', () {
    for (final a in v['advert'] as List) {
      final i = a['in'] as Map<String, dynamic>;
      int? opt(String k) => i[k] == 0xff ? null : i[k] as int;
      final p = TagAdvert.tryParse(unhex((a['hex'] as String).substring(4)))!;
      expect(
        [p.tagId, p.gymHash, p.routeId, p.scaleId, p.grade, p.medianX2, p.votes, p.battery, p.flags],
        [
          i['tag_id'],
          i['gym'],
          i['route_id'],
          opt('scale_id'),
          opt('grade'),
          opt('median_x2'),
          i['votes'],
          i['battery'],
          i['flags'],
        ], //
      );
      expect('ffff${hex(p.encode())}', a['hex']);
    }
    expect(TagAdvert.tryParse(Uint8List(16)), isNull, reason: 'version 0 is not ours');
    expect(TagAdvert.tryParse(Uint8List.fromList([1, 2])), isNull);
  });

  test('pairing QR', () {
    for (final q in v['qr'] as List) {
      final code = PairingCode.tryParse(q['text'] as String)!;
      expect(code.tagId, q['tag_id']);
      expect(hex(code.secret), q['secret']);
      expect(code.text, q['text']);
    }
    expect(PairingCode.tryParse('https://example.com'), isNull);
  });

  test('routes', () {
    for (final r in v['route'] as List) {
      final i = r['in'] as Map<String, dynamic>;
      final m = RouteMsg(
        routeId: i['route_id'] as int,
        scaleId: i['scale_id'] as int,
        grade: i['grade'] as int,
        colour: i['colour'] as String,
        zone: i['zone'] as String,
        initials: i['initials'] as String,
        setDate: DateTime(i['year'] as int, i['month'] as int, i['day'] as int),
        dayFirst: i['flags'] == 1,
      );
      expect(hex(m.encode()), r['payload']);
      expect(write(gymKey, Gatt.targetRoute, m.encode()), r['write']);
      final back = RouteMsg.decode(unhex(r['payload'] as String));
      expect(hex(back.encode()), r['payload']);
      expect([back.colour, back.zone, back.initials, back.setDate], [m.colour, m.zone, m.initials, m.setDate]);
    }
  });

  test('scales', () {
    for (final s in v['scale'] as List) {
      final m = ScaleMsg(s['in']['scale_id'] as int, (s['in']['labels'] as List).cast<String>());
      expect(hex(m.encode()), s['payload']);
      expect(write(gymKey, Gatt.targetScale, m.encode()), s['write']);
      expect(ScaleMsg.decode(m.encode()).labels, m.labels);
    }
  });

  test('commands', () {
    for (final c in v['command'] as List) {
      final op = Op.values.firstWhere((o) => o.code == (v['opcode'] as Map)[c['op']]);
      final i = c['in'] as Map<String, dynamic>;
      final payload = switch (op) {
        Op.retire || Op.clearVotes => Commands.forRoute(op, i['route_id'] as int),
        Op.setTime => Commands.setTimeRaw(i['unix_utc'] as int, i['tz_offset_min'] as int),
        Op.setConfig => Commands.setConfig(
          cooldownSeconds: i['cooldown_s'] as int,
          votesPerHour: i['hourly_cap'] as int,
          minVotes: i['min_votes'] as int,
          opensMinute: i['open_min'] as int,
          closesMinute: i['close_min'] as int,
        ),
        _ => Commands.simple(op),
      };
      expect(hex(payload), c['payload'], reason: c['op'] as String);
      expect(write(gymKey, op.code, payload), c['write'], reason: c['op'] as String);
    }
  });

  test('claim and rekey never send the key in clear', () {
    final claim = Commands.withKey(Op.claim, wrapKey(secret, 'claim', challenge, gymKey));
    expect(write(secret, Op.claim.code, claim), v['claim']['write']);
    final rekey = Commands.withKey(Op.rekey, wrapKey(gymKey, 'rekey', challenge, newKey));
    expect(write(gymKey, Op.rekey.code, rekey), v['rekey']['write']);
  });

  test('votes and the median rule', () {
    for (final x in v['votes'] as List) {
      final m = VotesMsg.decode(unhex(x['hex'] as String));
      expect([m.routeId, m.total, m.bins], [x['route_id'], x['total'], x['bins']]);
      expect(m.medianX2 ?? 0xff, x['median_x2']);
      expect(medianOfBins(m.bins) ?? 0xff, x['median_x2']);
    }
  });

  test('info and challenge', () {
    final i = v['info'][0]['in'] as Map<String, dynamic>;
    final m = InfoMsg.decode(unhex(v['info'][0]['hex'] as String));
    expect(
      [m.version, m.firmware, m.tagId, m.state!.index, m.battery, m.batteryMv, m.tiltTenths, m.flags],
      [1, '0.1.0', i['tag_id'], i['state'], i['battery'], i['battery_mv'], i['tilt'], i['flags']],
    );
    final c = ChallengeMsg.decode(unhex(v['challenge'][0]['hex'] as String));
    expect([hex(c.challenge), c.lastResult], [v['challenge'][0]['challenge'], v['challenge'][0]['last_result']]);
  });

  test('text is cut on a character boundary', () {
    expect(clipUtf8('SLAB LEFT 12Ü', 13), 'SLAB LEFT 12');
    expect(clipUtf8('ÜÜÜ', 4), 'ÜÜ');
  });
}
