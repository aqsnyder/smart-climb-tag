import 'dart:async';

import 'package:flutter/foundation.dart';

import '../ble/tag_session.dart';
import '../ble/transport.dart';
import '../protocol/advert.dart';
import '../protocol/gatt.dart';
import '../protocol/messages.dart';
import '../protocol/signing.dart';
import 'gym.dart';
import 'records.dart';
import 'store.dart';

/// One tag as the wall list shows it: what it advertises now, and what this phone remembers about it.
class WallEntry {
  const WallEntry(this.tagId, this.sighting, this.record, this.inRange);
  final int tagId;
  final Sighting? sighting;

  /// Null when this phone has not read the problem yet (for example, another setter assigned it).
  final RouteRecord? record;
  final bool inRange;

  TagAdvert? get _ad => sighting?.advert;
  bool get unclaimed => _ad?.has(TagFlag.unclaimed) ?? false;
  bool get hasRoute => _ad != null ? _ad!.routeId != 0 : record != null;
  bool get lowBattery => _ad?.has(TagFlag.lowBattery) ?? false;
  bool get drift => _ad?.has(TagFlag.drift) ?? false;
  bool get tilted => _ad?.has(TagFlag.tilted) ?? false;
  int? get battery => _ad?.battery;
  bool get needsAttention => lowBattery || drift || tilted || !hasRoute;
}

/// Everything the screens show and do. One tag operation runs at a time: phones handle one connection well.
class AppState extends ChangeNotifier {
  AppState({required this.radio, required this.store, this.demo = false, DateTime Function()? now})
    : now = now ?? DateTime.now;

  final TagRadio radio;
  final Store store;
  final bool demo;
  final DateTime Function() now;

  Gym? gym;
  bool loaded = false;

  /// A gym key left on this phone without its settings. iPhones keep it when the app is deleted, and the gym's tags
  /// answer to nothing else, so the setup screen offers it before a new key would replace it.
  Uint8List? leftoverKey;

  /// Why the wall list is not updating, when it is not.
  String? scanProblem;
  final Map<int, Sighting> seen = {};
  final Map<int, RouteRecord> routes = {};
  List<RouteRecord> archive = [];

  /// The tag being talked to, or null.
  int? busyTag;

  StreamSubscription<Sighting>? _sub;
  StreamSubscription<bool>? _power;
  Timer? _tick;
  int _hash = 0;
  bool _dirty = false;

  /// Tags advertise every 2 s and phones miss some, so allow a good many misses before calling one out of range.
  static const inRangeFor = Duration(seconds: 20);

  Future<void> load() async {
    gym = await store.loadGym();
    if (gym != null) _hash = gymHash(gym!.key);
    if (gym == null) leftoverKey = await store.loadKey();
    routes.addEntries((await store.loadRoutes()).map((r) => MapEntry(r.tagId, r)));
    archive = await store.loadArchive();
    loaded = true;
    notifyListeners();
    if (gym != null) await startScan();
  }

  Future<void> startScan() async {
    _sub ??= radio.sightings.listen((s) {
      seen[s.advert.tagId] = s;
      _dirty = true;
    });
    // Whichever way it went, trying again either restarts the scan or says that Bluetooth is off.
    _power ??= radio.power.listen((_) {
      if (_tick != null) startScan();
    });
    // Adverts from a full wall arrive many times a second; redraw once a second at most.
    _tick ??= Timer.periodic(const Duration(seconds: 1), (_) {
      if (_dirty || seen.isNotEmpty) notifyListeners();
      _dirty = false;
    });
    try {
      await radio.startScan();
      scanProblem = null;
    } on TagException catch (e) {
      scanProblem = e.message;
    }
    notifyListeners();
  }

  Future<void> stopScan() async {
    _tick?.cancel();
    _tick = null;
    await radio.stopScan();
  }

  @override
  void dispose() {
    _tick?.cancel();
    _sub?.cancel();
    _power?.cancel();
    super.dispose();
  }

  Future<void> setGym(Gym g) async {
    final first = gym == null;
    await store.saveGym(g);
    gym = g;
    _hash = gymHash(g.key);
    notifyListeners();
    if (first) await startScan();
  }

  bool isOurs(TagAdvert a) => a.has(TagFlag.unclaimed) || a.gymHash == _hash;
  bool inRange(Sighting? s) => s != null && now().difference(s.at) < inRangeFor;

  /// Our tags and unclaimed ones: in range first, then by signal strength.
  List<WallEntry> get wall {
    final ids = {
      for (final s in seen.values)
        if (isOurs(s.advert)) s.advert.tagId,
      ...routes.keys,
    };
    return [for (final id in ids) entry(id)]..sort((a, b) {
      if (a.inRange != b.inRange) return a.inRange ? -1 : 1;
      if (a.inRange) return b.sighting!.rssi.compareTo(a.sighting!.rssi);
      return (a.record?.routeId ?? 0).compareTo(b.record?.routeId ?? 0);
    });
  }

  WallEntry entry(int tagId) {
    final s = seen[tagId];
    var r = routes[tagId];
    // Another phone may have changed the tag since we last read it.
    if (s != null && r != null && s.advert.routeId != r.routeId) r = null;
    return WallEntry(tagId, s, r, inRange(s));
  }

  /// The next free problem number. IDs also in range or in the archive are skipped, so history never mixes two
  /// problems.
  int nextRouteId() {
    final used = {
      for (final s in seen.values) s.advert.routeId,
      for (final r in routes.values) r.routeId,
      for (final r in archive) r.routeId,
    };
    final top = used.fold(0, (a, b) => a > b ? a : b);
    if (top < 0xffff) return top + 1;
    var id = 1;
    while (used.contains(id)) {
      id++;
    }
    return id;
  }

  // ---------------------------------------------------------------- tag operations

  Future<Sighting> _find(int tagId) async {
    final known = seen[tagId];
    if (inRange(known)) return known!;
    try {
      return await radio.sightings.firstWhere((s) => s.advert.tagId == tagId).timeout(const Duration(seconds: 12));
    } on TimeoutException {
      throw TagException("Can't hear tag ${tagShortId(tagId)}. Stand closer and try again.");
    }
  }

  Future<T> _with<T>(int tagId, Future<T> Function(TagSession s) op) async {
    if (busyTag != null) throw TagException('Still talking to tag ${tagShortId(busyTag!)}.');
    busyTag = tagId;
    notifyListeners();
    try {
      final at = await _find(tagId);
      TagSession session;
      try {
        session = await TagSession.open(radio, at.deviceId, tagId);
      } on TagException {
        // The first connection attempt fails now and then on Android for no lasting reason.
        session = await TagSession.open(radio, at.deviceId, tagId);
      }
      try {
        return await op(session);
      } finally {
        await session.close();
      }
    } finally {
      busyTag = null;
      notifyListeners();
    }
  }

  Uint8List get _key => gym!.key;

  /// After scanning a pairing QR: claims the tag if it is new. Throws if it belongs to another gym.
  Future<void> openScanned(PairingCode code) async {
    final at = await _find(code.tagId);
    if (!at.advert.has(TagFlag.unclaimed)) {
      if (!isOurs(at.advert)) throw TagException(TagError.badSignature.message);
      return;
    }
    await _with(code.tagId, (s) async {
      // The advert may be older than a claim that just went through.
      if (s.info.state == TagState.unclaimed || s.info.flags & TagFlag.unclaimed != 0) {
        await s.claim(code.secret, _key);
      }
      await _housekeeping(s);
    });
    _expect(code.tagId, null);
  }

  /// Shows [r] (or no problem) on this tag right away instead of waiting for its next advert.
  void _expect(int tagId, RouteRecord? r) {
    final s = seen[tagId];
    if (s == null) return;
    seen[tagId] = Sighting(
      deviceId: s.deviceId,
      rssi: s.rssi,
      at: now(),
      advert: s.advert.after(
        gymHash: _hash,
        routeId: r?.routeId ?? 0,
        scaleId: r?.scaleId,
        grade: r?.grade,
        votes: r?.votes ?? 0,
      ),
    );
    notifyListeners();
  }

  /// The tag loses its clock with its battery and may hold old settings, so both go along with every visit.
  Future<void> _housekeeping(TagSession s) async {
    await s.command(_key, Commands.setTime(now()));
    await s.command(
      _key,
      Commands.setConfig(
        cooldownSeconds: gym!.cooldownSeconds,
        votesPerHour: gym!.votesPerHour,
        minVotes: gym!.minVotes,
        opensMinute: gym!.opensMinute,
        closesMinute: gym!.closesMinute,
      ),
    );
  }

  Future<RouteRecord?> _pull(TagSession s) async {
    final route = await s.readRoute();
    if (route.routeId == 0) return null;
    final scale = await s.readScale();
    final votes = await s.readVotes();
    return RouteRecord(
      tagId: s.info.tagId,
      routeId: route.routeId,
      grade: route.grade,
      colour: route.colour,
      zone: route.zone,
      setter: route.initials,
      setDate: route.setDate,
      scaleId: scale.scaleId,
      scaleLabels: scale.labels,
      bins: votes.bins.sublist(0, scale.labels.length),
      votes: votes.total,
    );
  }

  Future<void> _remember(int tagId, RouteRecord? r) async {
    r == null ? routes.remove(tagId) : routes[tagId] = r;
    await store.saveRoutes([...routes.values]);
    notifyListeners();
  }

  bool _isDraftOf(RouteRecord a, RouteRecord r) => a.provisional && a.tagId == r.tagId && a.routeId == r.routeId;

  /// Saves a problem before the tag is told to forget it. Provisional until [_settle].
  Future<void> _archive(RouteRecord r) async {
    archive = [...archive.where((a) => !_isDraftOf(a, r)), r.copyWith(retiredAt: now(), provisional: true)];
    await store.saveArchive(archive);
  }

  /// The tag let go of [r] ([gone]), or refused and still has it.
  Future<void> _settle(RouteRecord r, {required bool gone}) async {
    archive = [
      for (final a in archive)
        if (!_isDraftOf(a, r)) a else if (gone) a.copyWith(provisional: false),
    ];
    await store.saveArchive(archive);
  }

  /// Finished problems, then the ones on the wall as last read. For the CSV export.
  List<RouteRecord> get history => [
    ...archive.where((a) => !a.provisional || routes[a.tagId]?.routeId != a.routeId),
    ...routes.values,
  ];

  /// Reads the problem and its votes from the tag.
  Future<RouteRecord?> refresh(int tagId) => _with(tagId, (s) async {
    final r = await _pull(s);
    await _remember(tagId, r);
    return r;
  });

  /// Puts [r] on its tag. The same route ID as the tag has now is an edit and keeps the votes; anything else replaces
  /// the problem, whose votes are archived first.
  Future<void> writeRoute(RouteRecord r) => _with(r.tagId, (s) async {
    await _housekeeping(s);
    final old = await _pull(s);
    final replacing = old != null && old.routeId != r.routeId;
    if (replacing) await _archive(old);

    final scale = await s.readScale();
    if (scale.scaleId != r.scaleId || !listEquals(scale.labels, r.scaleLabels)) {
      // The tag only takes another scale while it has no problem on it.
      if (old != null && scale.scaleId != r.scaleId) {
        if (!replacing) await _archive(old);
        await s.command(_key, Commands.forRoute(Op.retire, old.routeId));
        await _settle(old, gone: true);
      }
      await s.writeScale(_key, ScaleMsg(r.scaleId, r.scaleLabels));
    }
    await s.writeRoute(
      _key,
      RouteMsg(
        routeId: r.routeId,
        scaleId: r.scaleId,
        grade: r.grade,
        colour: r.colour,
        zone: r.zone,
        initials: r.setter,
        setDate: r.setDate,
      ),
    );
    if (replacing) await _settle(old, gone: true);
    final written = await _pull(s);
    _expect(r.tagId, written);
    await _remember(r.tagId, written);
  });

  Future<void> clearVotes(RouteRecord r) => _with(r.tagId, (s) async {
    await s.command(_key, Commands.forRoute(Op.clearVotes, r.routeId));
    await _remember(r.tagId, await _pull(s));
  });

  /// Archives the votes on the phone, then clears the tag. Returns what was archived.
  Future<RouteRecord> retire(int tagId) => _with(tagId, (s) async {
    final r = await _pull(s);
    if (r == null) {
      await _remember(tagId, null);
      throw const TagException('There is no problem on this tag.');
    }
    await _archive(r);
    try {
      await s.command(_key, Commands.forRoute(Op.retire, r.routeId));
    } on TagException catch (e) {
      // Refused, so it is still live. After a lost connection we cannot know, and keep the votes.
      if (e.code != null) await _settle(r, gone: false);
      rethrow;
    }
    await _settle(r, gone: true);
    _expect(tagId, null);
    await _remember(tagId, null);
    return r;
  });

  /// Puts a problem back after [retire]. The tag starts its votes from zero; the old ones stay in the archive.
  Future<void> undoRetire(RouteRecord r) => writeRoute(r);

  Future<void> identify(int tagId) => _with(tagId, (s) => s.command(_key, Commands.simple(Op.identify)));

  Future<void> levelBase(int tagId) => _with(tagId, (s) => s.command(_key, Commands.simple(Op.levelBase)));
}
