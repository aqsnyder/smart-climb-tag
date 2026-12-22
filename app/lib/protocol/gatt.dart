/// UUIDs, opcodes and error codes of docs/ble-protocol.md, version 1. Checked against tools/vectors.json.
abstract final class Gatt {
  static const version = 1;

  static const service = 'd9bd0001-9bb1-4bb4-b442-86f6ee48ead6';
  static const challenge = 'd9bd0002-9bb1-4bb4-b442-86f6ee48ead6';
  static const route = 'd9bd0003-9bb1-4bb4-b442-86f6ee48ead6';
  static const votes = 'd9bd0004-9bb1-4bb4-b442-86f6ee48ead6';
  static const command = 'd9bd0005-9bb1-4bb4-b442-86f6ee48ead6';
  static const scale = 'd9bd0006-9bb1-4bb4-b442-86f6ee48ead6';
  static const info = 'd9bd0007-9bb1-4bb4-b442-86f6ee48ead6';

  /// The byte that binds a signature to its characteristic. Commands use their opcode.
  static const targetRoute = 0x81;
  static const targetScale = 0x82;
}

enum Op {
  identify(0x01),
  retire(0x02),
  clearVotes(0x03),
  setTime(0x04),
  setConfig(0x05),
  claim(0x06),
  rekey(0x07),
  factoryReset(0x08),
  dfuEnable(0x09),
  shipMode(0x0a),
  levelBase(0x0b);

  const Op(this.code);
  final int code;
}

enum TagError {
  badLength(0x80, 'The tag refused the message (bad length). Check the app and tag versions.'),
  badSignature(0x81, "This tag belongs to another gym, or this phone has an old gym key."),
  wrongState(0x82, 'The tag cannot do that right now.'),
  notPairing(0x83, 'The QR has expired. Hold ✓ on the tag for 2 s and scan again.'),
  badVersion(0x84, 'The app and the tag use different versions. Update both.'),
  badValue(0x85, 'The tag refused one of the values.'),
  routeMismatch(0x86, 'The tag has a different problem than this phone thinks. Pull to refresh and try again.'),
  unknownOpcode(0x87, "This tag's firmware does not know that command. Update the tag."),
  storage(0x88, 'The tag could not save it. Try again.');

  const TagError(this.code, this.message);
  final int code;
  final String message;

  static String describe(int code) =>
      values.where((e) => e.code == code).firstOrNull?.message ??
      'The tag refused it (error 0x${code.toRadixString(16)}).';
}

abstract final class TagFlag {
  static const pairing = 0x01;
  static const lowBattery = 0x02;
  static const drift = 0x04;
  static const unclaimed = 0x08;
  static const tilted = 0x10;
  static const dfu = 0x20;
}
