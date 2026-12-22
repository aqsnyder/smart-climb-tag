import 'dart:async';
import 'dart:typed_data';

import 'package:universal_ble/universal_ble.dart';

import '../protocol/advert.dart';
import '../protocol/gatt.dart';
import 'transport.dart';

/// [TagRadio] on the phone's own Bluetooth, through universal_ble.
class UniversalRadio implements TagRadio {
  @override
  Stream<Sighting> get sightings => UniversalBle.scanStream.expand((d) {
    for (final m in d.manufacturerDataList) {
      if (m.companyId != TagAdvert.companyId) continue;
      final advert = TagAdvert.tryParse(m.payload);
      if (advert == null) continue;
      return [Sighting(deviceId: d.deviceId, advert: advert, rssi: d.rssi ?? -127, at: DateTime.now())];
    }
    return const [];
  });

  @override
  Stream<bool> get power => UniversalBle.availabilityStream
      .where((s) => s == AvailabilityState.poweredOn || s == AvailabilityState.poweredOff)
      .map((s) => s == AvailabilityState.poweredOn);

  @override
  Future<void> startScan() async {
    // Right after launch iOS reports "unknown" until the Bluetooth stack is up, so only act on definite answers.
    final state = await UniversalBle.getBluetoothAvailabilityState();
    if (state == AvailabilityState.poweredOff) throw const TagException('Bluetooth is off. Turn it on to see tags.');
    if (state == AvailabilityState.unsupported) throw const TagException('This device has no Bluetooth LE.');
    try {
      await UniversalBle.requestPermissions();
    } on UniversalBleException {
      throw const TagException('Allow Bluetooth for this app in the phone settings to see tags.');
    }
    try {
      await UniversalBle.startScan(scanFilter: ScanFilter(withServices: [Gatt.service]));
    } on UniversalBleException catch (e) {
      throw TagException('Could not start scanning: ${e.message}');
    }
  }

  @override
  Future<void> stopScan() => UniversalBle.stopScan();

  @override
  Future<TagLink> connect(String deviceId) async {
    try {
      await UniversalBle.connect(deviceId, timeout: const Duration(seconds: 10));
      // Every write fits in 180 bytes; ask for enough MTU that Android sends it in one packet. iOS picks its own.
      try {
        await UniversalBle.requestMtu(deviceId, 247);
      } on UniversalBleException {
        // The tag still works at a smaller MTU, using long writes.
      }
      await UniversalBle.discoverServices(deviceId, timeout: const Duration(seconds: 10));
      return _UniversalLink(deviceId);
    } on Exception {
      await _drop(deviceId);
      throw const TagException('Could not connect. Stand closer to the tag and try again.');
    }
  }
}

Future<void> _drop(String deviceId) async {
  try {
    await UniversalBle.disconnect(deviceId);
  } on Exception {
    // Already gone, which is what we wanted.
  }
}

class _UniversalLink implements TagLink {
  _UniversalLink(this._id);
  final String _id;
  static const _timeout = Duration(seconds: 8);

  Future<T> _guard<T>(Future<T> Function() op) async {
    try {
      return await op();
    } on UniversalBleException catch (e) {
      throw TagException('The tag did not answer: ${e.message}');
    } on TimeoutException {
      throw const TagException('The tag stopped answering. Stand closer and try again.');
    }
  }

  @override
  Future<Uint8List> read(String c) => _guard(() => UniversalBle.read(_id, Gatt.service, c, timeout: _timeout));

  @override
  Future<void> write(String c, Uint8List value) =>
      _guard(() => UniversalBle.write(_id, Gatt.service, c, value, timeout: _timeout));

  @override
  Future<void> close() => _drop(_id);
}
