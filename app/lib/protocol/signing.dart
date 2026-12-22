import 'dart:convert';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

/// Signing and key hand-over from docs/ble-protocol.md, "Security model".

Uint8List _hmac(Uint8List key, List<int> message) => Uint8List.fromList(Hmac(sha256, key).convert(message).bytes);

const signatureLength = 8;

Uint8List _le32(int v) => (ByteData(4)..setUint32(0, v, Endian.little)).buffer.asUint8List();

Uint8List signature(Uint8List key, Uint8List challenge, int tagId, int target, Uint8List payload) => _hmac(key, [
  ...ascii.encode('sct1'),
  ...challenge,
  ..._le32(tagId),
  target,
  ...payload,
]).sublist(0, signatureLength);

/// The bytes to write: [payload], then its signature.
Uint8List signed(Uint8List key, Uint8List challenge, int tagId, int target, Uint8List payload) =>
    Uint8List.fromList([...payload, ...signature(key, challenge, tagId, target, payload)]);

/// XORs a gym key with a one-time pad, so it never goes over the air in clear. Applying it twice unwraps.
/// [label] is "claim" (with the QR secret) or "rekey" (with the old gym key).
Uint8List wrapKey(Uint8List wrappingKey, String label, Uint8List challenge, Uint8List key) {
  final pad = _hmac(wrappingKey, [...ascii.encode(label), ...challenge]);
  return Uint8List.fromList([for (var i = 0; i < key.length; i++) key[i] ^ pad[i]]);
}

/// The gym's ID in every advert, so the app can skip other gyms' tags. 0 = unclaimed.
int gymHash(Uint8List gymKey) {
  final h = _hmac(gymKey, ascii.encode('gym-id'));
  return h[0] | h[1] << 8;
}
