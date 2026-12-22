import 'dart:convert';
import 'dart:typed_data';

import 'gatt.dart';

/// Cuts [text] to at most [bytes] of UTF-8 without splitting a character.
String clipUtf8(String text, int bytes) {
  final out = StringBuffer();
  var used = 0;
  for (final rune in text.runes) {
    final ch = String.fromCharCode(rune);
    used += utf8.encode(ch).length;
    if (used > bytes) break;
    out.write(ch);
  }
  return out.toString();
}

void _putText(Uint8List into, int offset, int size, String text) =>
    into.setAll(offset, utf8.encode(clipUtf8(text, size)));

String _getText(Uint8List from, int offset, int size) {
  final field = from.sublist(offset, offset + size);
  final end = field.indexOf(0);
  return utf8.decode(end < 0 ? field : field.sublist(0, end), allowMalformed: true);
}

void _need(Uint8List b, int length, String what) {
  if (b.length < length) throw FormatException('$what is ${b.length} bytes, expected $length');
}

/// The Route characteristic.
class RouteMsg {
  const RouteMsg({
    required this.routeId,
    required this.scaleId,
    required this.grade,
    required this.colour,
    required this.zone,
    required this.initials,
    required this.setDate,
    this.dayFirst = false,
  });

  static const length = 36, colourBytes = 12, zoneBytes = 12, initialsBytes = 4;

  /// 0 = no route on the tag.
  final int routeId;
  final int scaleId;
  final int grade;
  final String colour;
  final String zone;
  final String initials;
  final DateTime setDate;
  final bool dayFirst;

  Uint8List encode() {
    final b = Uint8List(length);
    ByteData.sublistView(b).setUint16(0, routeId, Endian.little);
    b[2] = scaleId;
    b[3] = grade;
    _putText(b, 4, colourBytes, colour);
    _putText(b, 16, zoneBytes, zone);
    _putText(b, 28, initialsBytes, initials);
    b[32] = setDate.year - 2000;
    b[33] = setDate.month;
    b[34] = setDate.day;
    b[35] = dayFirst ? 1 : 0;
    return b;
  }

  factory RouteMsg.decode(Uint8List b) {
    _need(b, length, 'Route');
    return RouteMsg(
      routeId: ByteData.sublistView(b).getUint16(0, Endian.little),
      scaleId: b[2],
      grade: b[3],
      colour: _getText(b, 4, colourBytes),
      zone: _getText(b, 16, zoneBytes),
      initials: _getText(b, 28, initialsBytes),
      setDate: DateTime(2000 + b[32], b[33], b[34]),
      dayFirst: b[35] & 1 != 0,
    );
  }
}

/// The Scale characteristic: up to 16 grade labels.
class ScaleMsg {
  const ScaleMsg(this.scaleId, this.labels);

  static const length = 162, maxLabels = 16, labelBytes = 10;

  final int scaleId;
  final List<String> labels;

  Uint8List encode() {
    if (labels.isEmpty || labels.length > maxLabels) throw ArgumentError('A scale has 1 to 16 grades');
    final b = Uint8List(length);
    b[0] = scaleId;
    b[1] = labels.length;
    for (final (i, label) in labels.indexed) {
      _putText(b, 2 + i * labelBytes, labelBytes, label);
    }
    return b;
  }

  factory ScaleMsg.decode(Uint8List b) {
    _need(b, length, 'Scale');
    return ScaleMsg(b[0], [
      for (var i = 0; i < b[1].clamp(0, maxLabels); i++) _getText(b, 2 + i * labelBytes, labelBytes),
    ]);
  }
}

/// The Votes characteristic.
class VotesMsg {
  const VotesMsg({required this.routeId, required this.total, required this.medianX2, required this.bins});

  static const length = 40;

  final int routeId;
  final int total;
  final int? medianX2;
  final List<int> bins;

  factory VotesMsg.decode(Uint8List b) {
    _need(b, length, 'Votes');
    final d = ByteData.sublistView(b);
    return VotesMsg(
      routeId: d.getUint16(0, Endian.little),
      total: d.getUint16(4, Endian.little),
      medianX2: b[6] == 0xff ? null : b[6],
      bins: [for (var i = 0; i < 16; i++) d.getUint16(8 + 2 * i, Endian.little)],
    );
  }
}

enum TagState { unclaimed, idle, live, voting, pairing, level }

/// The Info characteristic.
class InfoMsg {
  const InfoMsg({
    required this.version,
    required this.firmware,
    required this.tagId,
    required this.state,
    required this.battery,
    required this.batteryMv,
    required this.tiltTenths,
    required this.flags,
  });

  static const length = 20;

  final int version;
  final String firmware;
  final int tagId;

  /// Null for a state this app does not know.
  final TagState? state;
  final int battery;
  final int batteryMv;

  /// Tenths of a degree; positive = turn the base anticlockwise. Null = unknown (tag lying flat).
  final int? tiltTenths;
  final int flags;

  factory InfoMsg.decode(Uint8List b) {
    _need(b, length, 'Info');
    final d = ByteData.sublistView(b);
    final tilt = d.getInt16(12, Endian.little);
    return InfoMsg(
      version: b[0],
      firmware: '${b[1]}.${b[2]}.${b[3]}',
      tagId: d.getUint32(4, Endian.little),
      state: b[8] < TagState.values.length ? TagState.values[b[8]] : null,
      battery: b[9],
      batteryMv: d.getUint16(10, Endian.little),
      tiltTenths: tilt == 0x7fff ? null : tilt,
      flags: b[15],
    );
  }
}

/// The Challenge characteristic: what to sign next, and how the last write went.
class ChallengeMsg {
  const ChallengeMsg(this.challenge, this.lastResult);
  final Uint8List challenge;

  /// 0 = OK, else a [TagError] code.
  final int lastResult;

  factory ChallengeMsg.decode(Uint8List b) {
    _need(b, 9, 'Challenge');
    return ChallengeMsg(b.sublist(0, 8), b[8]);
  }
}

/// Command payloads: the opcode, then its arguments.
abstract final class Commands {
  static Uint8List simple(Op op) => Uint8List.fromList([op.code]);

  /// RETIRE and CLEAR_VOTES name the route, so a stale phone cannot wipe a problem it has not seen.
  static Uint8List forRoute(Op op, int routeId) {
    final b = ByteData(3)
      ..setUint8(0, op.code)
      ..setUint16(1, routeId, Endian.little);
    return b.buffer.asUint8List();
  }

  static Uint8List setTime(DateTime now) =>
      setTimeRaw(now.millisecondsSinceEpoch ~/ 1000, now.timeZoneOffset.inMinutes);

  static Uint8List setTimeRaw(int unixUtc, int offsetMinutes) {
    final b = ByteData(7)
      ..setUint8(0, Op.setTime.code)
      ..setUint32(1, unixUtc, Endian.little)
      ..setInt16(5, offsetMinutes, Endian.little);
    return b.buffer.asUint8List();
  }

  static Uint8List setConfig({
    required int cooldownSeconds,
    required int votesPerHour,
    required int minVotes,
    required int opensMinute,
    required int closesMinute,
  }) {
    final b = ByteData(9)
      ..setUint8(0, Op.setConfig.code)
      ..setUint8(1, cooldownSeconds)
      ..setUint16(2, votesPerHour, Endian.little)
      ..setUint8(4, minVotes)
      ..setUint16(5, opensMinute, Endian.little)
      ..setUint16(7, closesMinute, Endian.little);
    return b.buffer.asUint8List();
  }

  /// CLAIM and REKEY: [wrapped] comes from wrapKey.
  static Uint8List withKey(Op op, Uint8List wrapped) => Uint8List.fromList([op.code, ...wrapped]);
}
