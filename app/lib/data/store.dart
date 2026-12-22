import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'gym.dart';
import 'records.dart';

/// Everything the phone keeps between launches.
abstract class Store {
  /// The gym key alone, even when the settings that belong to it are gone.
  Future<Uint8List?> loadKey();
  Future<Gym?> loadGym();
  Future<void> saveGym(Gym gym);
  Future<List<RouteRecord>> loadRoutes();
  Future<void> saveRoutes(List<RouteRecord> routes);
  Future<List<RouteRecord>> loadArchive();
  Future<void> saveArchive(List<RouteRecord> archive);
}

/// JSON in app preferences, with the gym key alone in the platform keystore. A pilot gym has tens of tags, so this is
/// enough; move to Drift/SQLite when history or multi-setter sync needs queries.
class PhoneStore implements Store {
  final _prefs = SharedPreferencesAsync();
  final _secure = const FlutterSecureStorage();

  static Uint8List _unhex(String s) =>
      Uint8List.fromList([for (var i = 0; i < s.length; i += 2) int.parse(s.substring(i, i + 2), radix: 16)]);

  @override
  Future<Uint8List?> loadKey() async {
    final key = await _secure.read(key: 'gymKey');
    return key == null ? null : _unhex(key);
  }

  @override
  Future<Gym?> loadGym() async {
    final json = await _prefs.getString('gym');
    final key = await loadKey();
    if (json == null || key == null) return null;
    return Gym.fromJson(jsonDecode(json) as Map<String, Object?>, key);
  }

  @override
  Future<void> saveGym(Gym gym) async {
    await _secure.write(key: 'gymKey', value: gym.key.map((b) => b.toRadixString(16).padLeft(2, '0')).join());
    await _prefs.setString('gym', jsonEncode(gym.toJson()));
  }

  Future<List<RouteRecord>> _load(String name) async {
    final s = await _prefs.getString(name);
    if (s == null) return [];
    return [for (final j in jsonDecode(s) as List) RouteRecord.fromJson(j as Map<String, Object?>)];
  }

  Future<void> _save(String name, List<RouteRecord> list) =>
      _prefs.setString(name, jsonEncode([for (final r in list) r.toJson()]));

  @override
  Future<List<RouteRecord>> loadRoutes() => _load('routes');
  @override
  Future<void> saveRoutes(List<RouteRecord> routes) => _save('routes', routes);
  @override
  Future<List<RouteRecord>> loadArchive() => _load('archive');
  @override
  Future<void> saveArchive(List<RouteRecord> archive) => _save('archive', archive);
}

/// Nothing is kept. Used by demo mode and tests, so a simulated wall never mixes with the real one.
class MemoryStore implements Store {
  Gym? gym;
  Uint8List? key;
  List<RouteRecord> routes = [], archive = [];

  @override
  Future<Uint8List?> loadKey() async => gym?.key ?? key;
  @override
  Future<Gym?> loadGym() async => gym;
  @override
  Future<void> saveGym(Gym g) async => gym = g;
  @override
  Future<List<RouteRecord>> loadRoutes() async => [...routes];
  @override
  Future<void> saveRoutes(List<RouteRecord> r) async => routes = [...r];
  @override
  Future<List<RouteRecord>> loadArchive() async => [...archive];
  @override
  Future<void> saveArchive(List<RouteRecord> a) async => archive = [...a];
}
