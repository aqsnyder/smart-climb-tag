import 'dart:typed_data';

import '../protocol/advert.dart';

/// One advert heard from a tag.
class Sighting {
  const Sighting({required this.deviceId, required this.advert, required this.rssi, required this.at});

  /// Platform handle: a MAC address on Android, an opaque UUID on iOS. Only the tag ID in the advert is stable
  /// across phones, so nothing outside the radio should store this.
  final String deviceId;
  final TagAdvert advert;
  final int rssi;
  final DateTime at;
}

/// Something went wrong talking to a tag. [message] is written for the setter.
class TagException implements Exception {
  const TagException(this.message, {this.code});
  final String message;

  /// The tag's own error code (see docs/ble-protocol.md), when it gave one.
  final int? code;

  @override
  String toString() => message;
}

/// An open GATT connection. Characteristics are the full UUIDs in protocol/gatt.dart.
abstract class TagLink {
  Future<Uint8List> read(String characteristic);
  Future<void> write(String characteristic, Uint8List value);
  Future<void> close();
}

/// The phone's BLE radio, or a simulated wall. The rest of the app only sees this interface, so the BLE plugin can
/// be swapped without touching anything else.
abstract class TagRadio {
  Stream<Sighting> get sightings;

  /// True when Bluetooth comes on, false when it goes off. Both phones drop a running scan with it.
  Stream<bool> get power;

  /// Asks for permissions if needed. Throws [TagException] with a message the setter can act on.
  Future<void> startScan();
  Future<void> stopScan();
  Future<TagLink> connect(String deviceId);
}
