/// The label of a grade index, or "?" when the scale has no such grade.
String gradeLabel(List<String> scale, int index) => index >= 0 && index < scale.length ? scale[index] : '?';

/// A half-grade index as text: "V4", or "V4.5" between two grades.
String halfGradeLabel(List<String> scale, int x2) {
  final low = gradeLabel(scale, x2 ~/ 2);
  if (x2.isEven) return low;
  // "V4.5" only reads right when labels count up in plain numbers; other scales show both neighbours.
  return RegExp(r'^V\d+$').hasMatch(low) ? '$low.5' : '$low/${gradeLabel(scale, x2 ~/ 2 + 1)}';
}

/// What this phone remembers about the problem on one tag. The tag itself is the source of truth; this is refreshed
/// on every connection.
class RouteRecord {
  const RouteRecord({
    required this.tagId,
    required this.routeId,
    required this.grade,
    required this.colour,
    required this.zone,
    required this.setter,
    required this.setDate,
    required this.scaleId,
    required this.scaleLabels,
    this.bins = const [],
    this.votes = 0,
    this.retiredAt,
    this.provisional = false,
  });

  final int tagId;
  final int routeId;

  /// Index into [scaleLabels].
  final int grade;
  final String colour;
  final String zone;
  final String setter;
  final DateTime setDate;

  /// The scale the route was graded on, so old records still read correctly after the gym changes its scale.
  final List<String> scaleLabels;
  final int scaleId;
  final List<int> bins;
  final int votes;
  final DateTime? retiredAt;

  /// Archived, but the tag has not confirmed letting go of it. A later attempt replaces this copy.
  final bool provisional;

  String get number => 'B-$routeId';

  /// Median vote ×2 (half-grade steps), or null with no votes. Same rule as the tag, see docs/ble-protocol.md.
  int? get medianX2 => medianOfBins(bins);

  RouteRecord copyWith({List<int>? bins, int? votes, DateTime? retiredAt, bool? provisional}) => RouteRecord(
    tagId: tagId,
    routeId: routeId,
    grade: grade,
    colour: colour,
    zone: zone,
    setter: setter,
    setDate: setDate,
    scaleId: scaleId,
    scaleLabels: scaleLabels,
    bins: bins ?? this.bins,
    votes: votes ?? this.votes,
    retiredAt: retiredAt ?? this.retiredAt,
    provisional: provisional ?? this.provisional,
  );

  Map<String, Object?> toJson() => {
    'tag': tagId,
    'route': routeId,
    'grade': grade,
    'colour': colour,
    'zone': zone,
    'setter': setter,
    'set': setDate.toIso8601String(),
    'scaleId': scaleId,
    'scale': scaleLabels,
    'bins': bins,
    'votes': votes,
    if (retiredAt != null) 'retired': retiredAt!.toIso8601String(),
    if (provisional) 'provisional': true,
  };

  factory RouteRecord.fromJson(Map<String, Object?> j) => RouteRecord(
    tagId: j['tag'] as int,
    routeId: j['route'] as int,
    grade: j['grade'] as int,
    colour: j['colour'] as String,
    zone: j['zone'] as String,
    setter: j['setter'] as String,
    setDate: DateTime.parse(j['set'] as String),
    scaleId: j['scaleId'] as int,
    scaleLabels: (j['scale'] as List).cast<String>(),
    bins: (j['bins'] as List).cast<int>(),
    votes: j['votes'] as int,
    retiredAt: j['retired'] == null ? null : DateTime.parse(j['retired'] as String),
    provisional: j['provisional'] == true,
  );
}

/// Median of a vote histogram, doubled so halves stay whole. With an even count it is the sum of the two middle
/// votes, which is the half grade between them.
int? medianOfBins(List<int> bins) {
  final total = bins.fold(0, (a, b) => a + b);
  if (total == 0) return null;
  int at(int n) {
    var seen = 0;
    for (var i = 0; i < bins.length; i++) {
      seen += bins[i];
      if (seen > n) return i;
    }
    return bins.length - 1;
  }

  return at((total - 1) ~/ 2) + at(total ~/ 2);
}

/// Route and vote history as CSV (S-5): one row per route, then one column per grade in the longest scale.
String recordsToCsv(List<RouteRecord> records) {
  String cell(Object? v) {
    var s = '${v ?? ''}';
    // A leading = + - @ would run as a formula when the file is opened in a spreadsheet.
    if (v is String && s.startsWith(RegExp(r'[=+\-@]'))) s = "'$s";
    return s.contains(RegExp('[",\r\n]')) ? '"${s.replaceAll('"', '""')}"' : s;
  }

  String day(DateTime? d) => d == null ? '' : d.toIso8601String().substring(0, 10);
  final width = records.fold(0, (w, r) => r.bins.length > w ? r.bins.length : w);
  final rows = [
    [
      'problem', 'tag', 'zone', 'colour', 'setter', 'set', 'retired', 'setter grade', 'community median', 'votes',
      'scale', for (var i = 0; i < width; i++) 'bin $i', //
    ],
    for (final r in records)
      [
        r.number, r.tagId.toRadixString(16).padLeft(8, '0').toUpperCase(), r.zone, r.colour, r.setter, day(r.setDate),
        day(r.retiredAt), gradeLabel(r.scaleLabels, r.grade), //
        r.medianX2 == null ? '' : halfGradeLabel(r.scaleLabels, r.medianX2!), r.votes, r.scaleLabels.join(' '), //
        ...r.bins,
      ],
  ];
  return '${rows.map((r) => r.map(cell).join(',')).join('\r\n')}\r\n';
}
