import 'dart:typed_data';

import '../protocol/gatt.dart';
import '../protocol/messages.dart';
import '../protocol/signing.dart';
import 'transport.dart';

/// One connection to one tag, speaking docs/ble-protocol.md.
class TagSession {
  TagSession._(this._link, this.info, this._challenge);

  final TagLink _link;
  final InfoMsg info;
  Uint8List _challenge;

  /// Connects and checks that this really is [tagId]. The caller must [close] the session.
  static Future<TagSession> open(TagRadio radio, String deviceId, int tagId) async {
    final link = await radio.connect(deviceId);
    try {
      final info = await _decode(link, Gatt.info, InfoMsg.decode);
      if (info.version != Gatt.version) throw TagException(TagError.badVersion.message);
      if (info.tagId != tagId) throw const TagException('Another tag answered. Try again.');
      final c = await _decode(link, Gatt.challenge, ChallengeMsg.decode);
      return TagSession._(link, info, c.challenge);
    } on Object {
      await link.close();
      rethrow;
    }
  }

  static Future<T> _decode<T>(TagLink link, String characteristic, T Function(Uint8List) decode) async {
    try {
      return decode(await link.read(characteristic));
    } on FormatException {
      throw TagException(TagError.badVersion.message);
    }
  }

  Future<RouteMsg> readRoute() => _decode(_link, Gatt.route, RouteMsg.decode);
  Future<ScaleMsg> readScale() => _decode(_link, Gatt.scale, ScaleMsg.decode);
  Future<VotesMsg> readVotes() => _decode(_link, Gatt.votes, VotesMsg.decode);

  /// Signs and writes, then reads the challenge back: its last byte says what the tag did, which phone BLE stacks do
  /// not report reliably, and its first eight are needed for the next write.
  Future<void> _write(String characteristic, int target, Uint8List key, Uint8List payload) async {
    TagException? failure;
    try {
      await _link.write(characteristic, signed(key, _challenge, info.tagId, target, payload));
    } on TagException catch (e) {
      failure = e;
    }
    final ChallengeMsg after;
    try {
      after = await _decode(_link, Gatt.challenge, ChallengeMsg.decode);
    } on TagException {
      throw const TagException('Lost the tag before it confirmed. Check its screen, then try again.');
    }
    final arrived = !_same(after.challenge, _challenge);
    _challenge = after.challenge;
    if (!arrived) throw failure ?? const TagException('The tag did not get the message. Try again.');
    if (after.lastResult != 0) throw TagException(TagError.describe(after.lastResult), code: after.lastResult);
  }

  static bool _same(Uint8List a, Uint8List b) {
    for (var i = 0; i < a.length; i++) {
      if (a[i] != b[i]) return false;
    }
    return true;
  }

  Future<void> writeRoute(Uint8List gymKey, RouteMsg route) =>
      _write(Gatt.route, Gatt.targetRoute, gymKey, route.encode());

  Future<void> writeScale(Uint8List gymKey, ScaleMsg scale) =>
      _write(Gatt.scale, Gatt.targetScale, gymKey, scale.encode());

  /// [payload] is from [Commands]; its first byte is the opcode.
  Future<void> command(Uint8List key, Uint8List payload) => _write(Gatt.command, payload[0], key, payload);

  /// Gives an unclaimed tag the gym key, wrapped with the one-time [secret] from its QR.
  Future<void> claim(Uint8List secret, Uint8List gymKey) =>
      command(secret, Commands.withKey(Op.claim, wrapKey(secret, 'claim', _challenge, gymKey)));

  Future<void> close() => _link.close();
}
