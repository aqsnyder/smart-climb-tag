import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

import '../data/gym.dart';

/// Hands a gym to another setter's phone as a QR, encrypted with a 6-digit code said out loud.
///
/// The code stops someone who only photographs the QR from reading the key at a glance. It does not stop someone who
/// takes the photo home and tries all million codes on a fast machine, so show the QR only to the new setter.
abstract final class GymShare {
  static const _prefix = 'SCTGYM:1/';
  static const _rounds = 20000;

  static String newCode() => Random.secure().nextInt(1000000).toString().padLeft(6, '0');

  static List<int> _hmac(List<int> key, List<int> m) => Hmac(sha256, key).convert(m).bytes;

  /// PBKDF2-HMAC-SHA256, one block.
  static List<int> _stretch(String code, List<int> salt) {
    final mac = Hmac(sha256, utf8.encode(code));
    var u = mac.convert([...salt, 0, 0, 0, 1]).bytes;
    final out = [...u];
    for (var i = 1; i < _rounds; i++) {
      u = mac.convert(u).bytes;
      for (var j = 0; j < out.length; j++) {
        out[j] ^= u[j];
      }
    }
    return out;
  }

  /// XOR with an HMAC counter keystream; the same call encrypts and decrypts.
  static Uint8List _crypt(List<int> key, List<int> data) {
    final out = Uint8List.fromList(data);
    for (var block = 0; block * 32 < out.length; block++) {
      final pad = _hmac(key, [...ascii.encode('enc'), block]);
      for (var i = 0; i < 32 && block * 32 + i < out.length; i++) {
        out[block * 32 + i] ^= pad[i];
      }
    }
    return out;
  }

  static List<int> _tag(List<int> key, List<int> body) => _hmac(key, [...ascii.encode('mac'), ...body]).sublist(0, 16);

  static String encode(Gym gym, String code) {
    final r = Random.secure();
    final salt = List.generate(16, (_) => r.nextInt(256));
    final key = _stretch(code, salt);
    // The new setter fills in their own initials.
    final plain = utf8.encode(jsonEncode(gym.copyWith(me: '').toJson()));
    final body = _crypt(key, [...gym.key, ...plain]);
    return '$_prefix${base64Url.encode([...salt, ..._tag(key, body), ...body])}';
  }

  static bool looksLikeOne(String text) => text.startsWith(_prefix);

  /// Returns null when the code is wrong or the QR is damaged.
  static Gym? decode(String text, String code) {
    try {
      final b = base64Url.decode(text.substring(_prefix.length));
      final key = _stretch(code, b.sublist(0, 16));
      final body = b.sublist(32);
      final want = _tag(key, body);
      for (var i = 0; i < 16; i++) {
        if (b[16 + i] != want[i]) return null;
      }
      final plain = _crypt(key, body);
      final json = jsonDecode(utf8.decode(plain.sublist(16))) as Map<String, Object?>;
      return Gym.fromJson(json, plain.sublist(0, 16));
    } on Object {
      return null;
    }
  }
}
