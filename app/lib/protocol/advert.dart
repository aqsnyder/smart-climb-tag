import 'dart:typed_data';

import 'gatt.dart';

String tagIdHex(int tagId) => tagId.toRadixString(16).toUpperCase().padLeft(8, '0');

/// The short form setters see, also in the tag's Bluetooth name: "3F9A".
String tagShortId(int tagId) => tagIdHex(tagId).substring(4);

int? _orNull(int byte) => byte == 0xff ? null : byte;

/// The advertised summary of a tag (docs/ble-protocol.md, "Advertising").
class TagAdvert {
  const TagAdvert({
    required this.tagId,
    required this.gymHash,
    required this.routeId,
    required this.scaleId,
    required this.grade,
    required this.medianX2,
    required this.votes,
    required this.battery,
    required this.flags,
  });

  /// Development only; the real product needs its own Bluetooth SIG ID.
  static const companyId = 0xffff;

  final int tagId;
  final int gymHash;

  /// 0 = no route.
  final int routeId;
  final int? scaleId;
  final int? grade;

  /// Null until the tag has enough votes to show it.
  final int? medianX2;
  final int votes;
  final int battery;
  final int flags;

  bool has(int flag) => flags & flag != 0;

  /// This advert as it will look after a write we know went through, until the tag is heard again.
  TagAdvert after({required int gymHash, required int routeId, int? scaleId, int? grade, int votes = 0}) => TagAdvert(
    tagId: tagId,
    gymHash: gymHash,
    routeId: routeId,
    scaleId: scaleId,
    grade: grade,
    medianX2: null,
    votes: votes,
    battery: battery,
    flags: flags & ~(TagFlag.pairing | TagFlag.unclaimed | TagFlag.drift),
  );

  /// [payload] is the manufacturer data after the company ID. Returns null for anything that is not a v1 tag: other
  /// development hardware shares company ID 0xFFFF.
  static TagAdvert? tryParse(Uint8List payload) {
    if (payload.length < 16 || payload[0] != Gatt.version) return null;
    final d = ByteData.sublistView(payload);
    return TagAdvert(
      tagId: d.getUint32(1, Endian.little),
      gymHash: d.getUint16(5, Endian.little),
      routeId: d.getUint16(7, Endian.little),
      scaleId: _orNull(d.getUint8(9)),
      grade: _orNull(d.getUint8(10)),
      medianX2: _orNull(d.getUint8(11)),
      votes: d.getUint16(12, Endian.little),
      battery: d.getUint8(14),
      flags: d.getUint8(15),
    );
  }

  /// Manufacturer data without the company ID. Used by the simulated tag.
  Uint8List encode() {
    final d = ByteData(16)
      ..setUint8(0, Gatt.version)
      ..setUint32(1, tagId, Endian.little)
      ..setUint16(5, gymHash, Endian.little)
      ..setUint16(7, routeId, Endian.little)
      ..setUint8(9, scaleId ?? 0xff)
      ..setUint8(10, grade ?? 0xff)
      ..setUint8(11, medianX2 ?? 0xff)
      ..setUint16(12, votes, Endian.little)
      ..setUint8(14, battery)
      ..setUint8(15, flags);
    return d.buffer.asUint8List();
  }
}

/// The QR a tag shows after holding ✓ for 2 s.
class PairingCode {
  const PairingCode(this.tagId, this.secret);
  final int tagId;

  /// One-time secret, dead 60 s after the QR appears. Only needed to claim a tag.
  final Uint8List secret;

  static PairingCode? tryParse(String text) {
    final m = RegExp(r'^SCT:1/([0-9A-F]{8})/([0-9A-F]{32})$').firstMatch(text.trim());
    if (m == null) return null;
    final hex = m[2]!;
    return PairingCode(
      int.parse(m[1]!, radix: 16),
      Uint8List.fromList([for (var i = 0; i < 32; i += 2) int.parse(hex.substring(i, i + 2), radix: 16)]),
    );
  }

  String get text =>
      'SCT:1/${tagIdHex(tagId)}/${secret.map((b) => b.toRadixString(16).padLeft(2, '0')).join().toUpperCase()}';
}
