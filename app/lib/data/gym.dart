import 'dart:math';

import 'package:flutter/foundation.dart';

/// The gym's own setup: shared by every setter phone that has imported the gym key.
class Gym {
  Gym({
    required this.key,
    this.name = 'My gym',
    this.scaleId = 1,
    this.scaleLabels = vScale,
    this.colours = defaultColours,
    this.zones = const ['Cave', 'Slab', 'Main wall'],
    this.me = '',
    this.cooldownSeconds = 10,
    this.votesPerHour = 120,
    this.minVotes = 5,
    this.opensMinute = 0,
    this.closesMinute = 0,
  });

  static const vScale = ['VB', 'V0', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6', 'V7', 'V8', 'V9', 'V10'];
  static const fontScale = [
    '4', '5', '5+', '6A', '6A+', '6B', '6B+', '6C', '6C+', '7A', '7A+', '7B', '7B+', '7C', '7C+', '8A', //
  ];
  static const defaultColours = ['Orange', 'Yellow', 'Green', 'Blue', 'Purple', 'White', 'Red', 'Pink', 'Black'];

  /// 128-bit gym key. Kept in the phone's keystore, never in [toJson].
  final Uint8List key;
  final String name;
  final List<String> scaleLabels;

  /// Names [scaleLabels] on the air. Every edit of the labels takes a new ID, because a tag and another setter's phone
  /// may still hold the old ones.
  final int scaleId;
  final List<String> colours;
  final List<String> zones;

  /// This setter's initials.
  final String me;
  final int cooldownSeconds;
  final int votesPerHour;

  /// Votes before a tag shows the community grade (D-5).
  final int minVotes;

  /// Tags only advertise between these minutes after midnight. Equal = always.
  final int opensMinute, closesMinute;

  static Uint8List newKey() {
    final r = Random.secure();
    return Uint8List.fromList(List.generate(16, (_) => r.nextInt(256)));
  }

  Gym copyWith({
    Uint8List? key,
    String? name,
    int? scaleId,
    List<String>? scaleLabels,
    List<String>? colours,
    List<String>? zones,
    String? me,
    int? cooldownSeconds,
    int? votesPerHour,
    int? minVotes,
    int? opensMinute,
    int? closesMinute,
  }) => Gym(
    key: key ?? this.key,
    name: name ?? this.name,
    scaleId: scaleId ?? this.scaleId,
    scaleLabels: scaleLabels ?? this.scaleLabels,
    colours: colours ?? this.colours,
    zones: zones ?? this.zones,
    me: me ?? this.me,
    cooldownSeconds: cooldownSeconds ?? this.cooldownSeconds,
    votesPerHour: votesPerHour ?? this.votesPerHour,
    minVotes: minVotes ?? this.minVotes,
    opensMinute: opensMinute ?? this.opensMinute,
    closesMinute: closesMinute ?? this.closesMinute,
  );

  Map<String, Object?> toJson() => {
    'name': name,
    'scaleId': scaleId,
    'scale': scaleLabels,
    'colours': colours,
    'zones': zones,
    'me': me,
    'cooldown': cooldownSeconds,
    'perHour': votesPerHour,
    'minVotes': minVotes,
    'opens': opensMinute,
    'closes': closesMinute,
  };

  factory Gym.fromJson(Map<String, Object?> j, Uint8List key) => Gym(
    key: key,
    name: j['name'] as String,
    scaleId: j['scaleId'] as int,
    scaleLabels: (j['scale'] as List).cast<String>(),
    colours: (j['colours'] as List).cast<String>(),
    zones: (j['zones'] as List).cast<String>(),
    me: j['me'] as String,
    cooldownSeconds: j['cooldown'] as int,
    votesPerHour: j['perHour'] as int,
    minVotes: j['minVotes'] as int,
    opensMinute: j['opens'] as int,
    closesMinute: j['closes'] as int,
  );

  /// The same gym on another scale. IDs 1 and 2 are the V and Font presets on every phone; custom ones count up from 3.
  Gym withScale(List<String> labels) {
    if (listEquals(labels, scaleLabels)) return this;
    final id = listEquals(labels, vScale)
        ? 1
        : listEquals(labels, fontScale)
        ? 2
        : scaleId < 3 || scaleId >= 254
        ? 3
        : scaleId + 1;
    return copyWith(scaleId: id, scaleLabels: labels);
  }
}
