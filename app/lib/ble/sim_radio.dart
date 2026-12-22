import 'dart:async';
import 'dart:math';
import 'dart:typed_data';

import '../data/records.dart';
import '../protocol/advert.dart';
import '../protocol/gatt.dart';
import '../protocol/messages.dart';
import '../protocol/signing.dart';
import 'transport.dart';

/// A tag that follows docs/ble-protocol.md byte for byte, including the refusals. Drives demo mode and the tests, so
/// the whole app can run before there is hardware.
class SimTag {
  SimTag(this.tagId, {this.battery = 90, this.rssi = -60, Random? random}) : _random = random ?? Random.secure();

  final int tagId;
  final Random _random;
  int battery;
  int rssi;

  Uint8List? gymKey;
  Uint8List? _secret;
  ScaleMsg scale = const ScaleMsg(1, ['V0']);
  RouteMsg? route;
  List<int> bins = List.filled(16, 0);
  int minVotes = 5;
  bool levelling = false;
  int identified = 0;

  Uint8List _challenge = Uint8List(8);
  int _lastResult = 0;

  /// Test hook: the link dies after this many more writes have been carried out.
  int? dropAfterWrites;

  Uint8List _bytes(int n) => Uint8List.fromList(List.generate(n, (_) => _random.nextInt(256)));

  /// Holding ✓ for 2 s: shows a QR and returns its text.
  String showQr() => PairingCode(tagId, _secret = _bytes(16)).text;

  /// The QR times out after 60 s.
  void hideQr() => _secret = null;

  void vote(int grade) => bins[grade]++;

  int get _flags {
    final median = medianOfBins(bins);
    final drift = route != null && median != null && _votes >= minVotes && (median - 2 * route!.grade).abs() >= 2;
    return (_secret != null ? TagFlag.pairing : 0) |
        (battery < 15 ? TagFlag.lowBattery : 0) |
        (drift ? TagFlag.drift : 0) |
        (gymKey == null ? TagFlag.unclaimed : 0);
  }

  int get _votes => bins.fold(0, (a, b) => a + b);

  TagAdvert get advert => TagAdvert(
    tagId: tagId,
    gymHash: gymKey == null ? 0 : gymHash(gymKey!),
    routeId: route?.routeId ?? 0,
    scaleId: route?.scaleId,
    grade: route?.grade,
    medianX2: route != null && _votes >= minVotes ? medianOfBins(bins) : null,
    votes: _votes,
    battery: battery,
    flags: _flags,
  );

  void _connected() {
    _challenge = _bytes(8);
    _lastResult = 0;
  }

  Uint8List _read(String c) {
    switch (c) {
      case Gatt.challenge:
        return Uint8List.fromList([..._challenge, _lastResult]);
      case Gatt.route:
        return route?.encode() ?? Uint8List(RouteMsg.length);
      case Gatt.scale:
        return scale.encode();
      case Gatt.votes:
        final d = ByteData(VotesMsg.length)
          ..setUint16(0, route?.routeId ?? 0, Endian.little)
          ..setUint8(2, route?.scaleId ?? 0xff)
          ..setUint8(3, route?.grade ?? 0xff)
          ..setUint16(4, _votes, Endian.little)
          ..setUint8(6, medianOfBins(bins) ?? 0xff);
        for (final (i, n) in bins.indexed) {
          d.setUint16(8 + 2 * i, n, Endian.little);
        }
        return d.buffer.asUint8List();
      case Gatt.info:
        final state = gymKey == null
            ? TagState.unclaimed
            : _secret != null
            ? TagState.pairing
            : levelling
            ? TagState.level
            : route == null
            ? TagState.idle
            : TagState.live;
        final d = ByteData(InfoMsg.length)
          ..setUint8(0, Gatt.version)
          ..setUint8(2, 1)
          ..setUint32(4, tagId, Endian.little)
          ..setUint8(8, state.index)
          ..setUint8(9, battery)
          ..setUint16(10, 2400 + 6 * battery, Endian.little)
          ..setInt16(12, 4, Endian.little)
          ..setUint8(15, _flags);
        return d.buffer.asUint8List();
    }
    throw StateError('no characteristic $c');
  }

  int _handle(String c, Uint8List b) {
    if (b.length <= signatureLength) return TagError.badLength.code;
    final payload = b.sublist(0, b.length - signatureLength);
    final target = switch (c) {
      Gatt.route => Gatt.targetRoute,
      Gatt.scale => Gatt.targetScale,
      _ => payload[0],
    };
    final op = c == Gatt.command ? Op.values.where((o) => o.code == target).firstOrNull : null;
    if (c == Gatt.command && op == null) return TagError.unknownOpcode.code;

    final claiming = op == Op.claim;
    if (claiming && gymKey != null) return TagError.wrongState.code;
    if (claiming && _secret == null) return TagError.notPairing.code;
    final key = claiming ? _secret : gymKey;
    if (key == null) return TagError.wrongState.code;
    final expected = signed(key, _challenge, tagId, target, payload);
    for (var i = 0; i < b.length; i++) {
      if (b[i] != expected[i]) return TagError.badSignature.code;
    }

    final args = ByteData.sublistView(payload);
    if (c == Gatt.scale) {
      if (payload.length != ScaleMsg.length) return TagError.badLength.code;
      final s = ScaleMsg.decode(payload);
      if (route != null && (s.scaleId != scale.scaleId || s.labels.length <= route!.grade)) {
        return TagError.wrongState.code;
      }
      scale = s;
      return 0;
    }
    if (c == Gatt.route) {
      if (payload.length != RouteMsg.length) return TagError.badLength.code;
      final r = RouteMsg.decode(payload);
      if (r.routeId == 0 || r.scaleId != scale.scaleId || r.grade >= scale.labels.length) {
        return TagError.badValue.code;
      }
      if (r.routeId != route?.routeId) bins = List.filled(16, 0);
      route = r;
      _secret = null;
      return 0;
    }
    switch (op!) {
      case Op.claim || Op.rekey:
        gymKey = wrapKey(key, claiming ? 'claim' : 'rekey', _challenge, payload.sublist(1));
        _secret = null;
      case Op.retire || Op.clearVotes:
        if (route == null) return TagError.wrongState.code;
        if (args.getUint16(1, Endian.little) != route!.routeId) return TagError.routeMismatch.code;
        bins = List.filled(16, 0);
        if (op == Op.retire) route = null;
      case Op.setConfig:
        minVotes = args.getUint8(4);
      case Op.identify:
        identified++;
      case Op.levelBase:
        levelling = true;
      case Op.factoryReset:
        gymKey = null;
        route = null;
        bins = List.filled(16, 0);
      case Op.setTime || Op.dfuEnable || Op.shipMode:
        break;
    }
    return 0;
  }

  void _write(String c, Uint8List b) {
    _lastResult = _handle(c, b);
    _challenge = _bytes(8);
    if (_lastResult != 0) throw const TagException('Failed to write');
  }
}

class SimRadio implements TagRadio {
  SimRadio(this.tags, {this.latency = Duration.zero});

  final List<SimTag> tags;

  /// Time per GATT operation, so demo mode feels like a real tag.
  final Duration latency;
  final _out = StreamController<Sighting>.broadcast();
  Timer? _timer;

  @override
  Stream<Sighting> get sightings => _out.stream;

  final _power = StreamController<bool>.broadcast();

  @override
  Stream<bool> get power => _power.stream;

  /// Test hook: the setter switches Bluetooth off or on.
  Future<void> setPower(bool on) async {
    powered = on;
    if (!on) await stopScan();
    _power.add(on);
  }

  bool powered = true;

  void advertise() {
    for (final t in tags) {
      // Through bytes and back, so the demo exercises the real parser.
      _out.add(
        Sighting(
          deviceId: 'sim-${t.tagId}',
          advert: TagAdvert.tryParse(t.advert.encode())!,
          rssi: t.rssi,
          at: DateTime.now(),
        ),
      );
    }
  }

  @override
  Future<void> startScan() async {
    if (!powered) throw const TagException('Bluetooth is off. Turn it on to see tags.');
    _timer ??= Timer.periodic(const Duration(seconds: 1), (_) => advertise());
    advertise();
  }

  @override
  Future<void> stopScan() async {
    _timer?.cancel();
    _timer = null;
  }

  @override
  Future<TagLink> connect(String deviceId) async {
    await Future<void>.delayed(latency * 3);
    return _SimLink(tags.firstWhere((t) => 'sim-${t.tagId}' == deviceId).._connected(), latency);
  }
}

class _SimLink implements TagLink {
  _SimLink(this._tag, this._latency);
  final SimTag _tag;
  final Duration _latency;
  bool _open = true;

  void _check() {
    if (!_open) throw const TagException('The tag stopped answering. Stand closer and try again.');
  }

  @override
  Future<Uint8List> read(String characteristic) async {
    await Future<void>.delayed(_latency);
    _check();
    return _tag._read(characteristic);
  }

  @override
  Future<void> write(String characteristic, Uint8List value) async {
    await Future<void>.delayed(_latency);
    _check();
    final left = _tag.dropAfterWrites;
    if (left != null) {
      _tag.dropAfterWrites = left - 1;
      if (left <= 1) {
        _tag.dropAfterWrites = null;
        _open = false;
      }
    }
    _tag._write(characteristic, value);
  }

  @override
  Future<void> close() async => _open = false;
}

/// A small wall in different states for demo mode, already claimed by [gymKey] except one new tag.
SimRadio demoWall(Uint8List gymKey, List<String> scaleLabels) {
  final today = DateTime.now();
  SimTag tag(
    int id,
    int routeId,
    int grade,
    String colour,
    String zone,
    String who,
    int days,
    List<int> bins, {
    int battery = 82,
    int rssi = -60,
  }) {
    final t = SimTag(id, battery: battery, rssi: rssi)
      ..gymKey = gymKey
      ..scale = ScaleMsg(1, scaleLabels)
      ..route = RouteMsg(
        routeId: routeId,
        scaleId: 1,
        grade: grade,
        colour: colour,
        zone: zone,
        initials: who,
        setDate: today.subtract(Duration(days: days)),
      );
    t.bins.setAll(0, bins);
    return t;
  }

  return SimRadio([
    tag(0x12ab3f9a, 17, 5, 'Orange', 'Cave', 'JR', 9, [0, 0, 0, 1, 4, 7, 7, 3, 1], rssi: -48),
    tag(0x12ab41c2, 18, 7, 'Blue', 'Cave', 'AS', 9, [0, 0, 0, 1, 7, 11, 9, 3], rssi: -57),
    tag(0x12ab5520, 19, 3, 'Green', 'Slab', 'JR', 4, [0, 0, 3, 7, 2], battery: 9, rssi: -66),
    tag(0x12ab77d1, 20, 9, 'Purple', 'Cave', 'MK', 2, [0, 0, 0, 0, 0, 0, 0, 1, 1], rssi: -71),
    SimTag(0x12abe004, battery: 100, rssi: -52),
  ], latency: const Duration(milliseconds: 60));
}
