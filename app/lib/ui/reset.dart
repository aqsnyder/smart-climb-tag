import 'package:material_ui/material_ui.dart';

import '../ble/transport.dart';
import '../data/app_state.dart';
import '../data/records.dart';
import 'detail.dart';
import 'theme.dart';
import 'wall.dart';
import 'widgets.dart';

/// Strip a zone: walk the wall, retire what is in range (S-4). Votes go to the phone's archive.
class ResetScreen extends StatefulWidget {
  const ResetScreen({super.key});

  @override
  State<ResetScreen> createState() => _ResetScreenState();
}

class _ResetScreenState extends State<ResetScreen> {
  String? _zone;
  DateTime? _started;
  bool _running = false;

  List<RouteRecord> _done(AppState app) => [
    for (final r in app.archive)
      if (_started != null && !r.provisional && r.zone == _zone && !r.retiredAt!.isBefore(_started!)) r,
  ];

  Future<void> _readAll(AppState app, List<WallEntry> unread) async {
    setState(() => _running = true);
    var missed = 0;
    for (final e in unread) {
      try {
        await app.refresh(e.tagId);
      } on TagException {
        missed++;
      }
      if (!mounted) return;
    }
    setState(() => _running = false);
    if (missed > 0) say(context, 'Could not read $missed of ${unread.length}. Stand closer and try again.');
  }

  Future<void> _retireAll(AppState app, List<WallEntry> near) async {
    final n = near.length;
    final yes = await confirm(
      context,
      'Retire $n ${n == 1 ? 'problem' : 'problems'} in $_zone?',
      'Votes are saved on this phone first.',
      n == 1 ? 'Retire' : 'Retire $n',
    );
    if (!yes || !mounted) return;
    setState(() => _running = true);
    final failed = <String>[];
    for (final e in near) {
      try {
        await app.retire(e.tagId);
      } on TagException {
        failed.add(e.record!.number);
      }
      if (!mounted) return;
    }
    setState(() => _running = false);
    if (failed.isNotEmpty) say(context, 'Still to do: ${failed.join(', ')}. Stand closer and try again.', seconds: 8);
  }

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final gym = app.gym!;
    final zone = _zone;
    if (zone == null) {
      final unread = [
        for (final e in app.wall)
          if (e.inRange && !e.unclaimed && e.hasRoute && e.record == null) e,
      ];
      return ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('Reset night', style: TextStyle(fontSize: 32, fontWeight: FontWeight.w900)),
          const SizedBox(height: 4),
          const Text('Which zone are you stripping?', style: TextStyle(color: C.dim, fontSize: 16)),
          const SizedBox(height: 20),
          for (final z in {...gym.zones, for (final r in app.routes.values) r.zone})
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: QuietButton(
                label: '$z (${app.routes.values.where((r) => r.zone == z).length})',
                onPressed: () => setState(() {
                  _zone = z;
                  _started = app.now();
                }),
              ),
            ),
          if (unread.isNotEmpty) ...[
            const SizedBox(height: 14),
            Text(
              unread.length == 1
                  ? '1 tag in range was set from another phone. Read it to see its zone.'
                  : '${unread.length} tags in range were set from another phone. Read them to see their zones.',
              style: const TextStyle(color: C.dim, fontSize: 15),
            ),
            const SizedBox(height: 10),
            PrimaryButton(
              label: unread.length == 1 ? 'Read 1 tag' : 'Read ${unread.length} tags',
              busy: _running,
              onPressed: app.busyTag != null ? null : () => _readAll(app, unread),
            ),
          ],
        ],
      );
    }

    final left = [
      for (final e in app.wall)
        if (e.record?.zone == zone) e,
    ];
    final near = [
      for (final e in left)
        if (e.inRange) e,
    ];
    final done = _done(app);
    final total = done.length + left.length;
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 100),
      children: [
        Row(
          children: [
            Expanded(
              child: Text(zone, style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w900)),
            ),
            TextButton(
              onPressed: _running ? null : () => setState(() => _zone = null),
              child: const Text('Change zone'),
            ),
          ],
        ),
        const SizedBox(height: 16),
        Center(
          child: SizedBox.square(
            dimension: 170,
            child: Stack(
              fit: StackFit.expand,
              children: [
                CircularProgressIndicator(
                  value: total == 0 ? 0 : done.length / total,
                  strokeWidth: 14,
                  strokeCap: StrokeCap.round,
                  backgroundColor: C.line,
                ),
                Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        '${done.length} of $total',
                        style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w900),
                      ),
                      const Text('retired', style: TextStyle(color: C.dim, fontSize: 15)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 20),
        // Above the list, not at the bottom: the Undo message would cover it there.
        PrimaryButton(
          label: near.isEmpty ? 'Walk closer to a tag' : 'Retire ${near.length} in range',
          busy: _running,
          onPressed: near.isEmpty || app.busyTag != null ? null : () => _retireAll(app, near),
        ),
        const SizedBox(height: 20),
        for (final e in left)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Opacity(
              opacity: e.inRange ? 1 : 0.5,
              child: Panel(
                border: e.lowBattery ? C.warn : null,
                padding: const EdgeInsets.fromLTRB(14, 10, 8, 10),
                child: Row(
                  children: [
                    GradeBadge(label: entryGrade(e, gym), colour: holdColour(e.record!.colour), size: 44),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${e.record!.number}, ${e.record!.colour}',
                            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                          ),
                          Text(
                            e.lowBattery
                                ? '${e.battery}%, swap the CR2450'
                                : e.inRange
                                ? 'In range'
                                : 'Not in range yet',
                            style: TextStyle(color: e.lowBattery ? C.warn : C.dim, fontSize: 14),
                          ),
                        ],
                      ),
                    ),
                    if (app.busyTag == e.tagId)
                      const Padding(padding: EdgeInsets.all(12), child: CircularProgressIndicator())
                    else
                      TextButton(
                        onPressed: e.inRange && !_running && app.busyTag == null
                            ? () async {
                                final m = ScaffoldMessenger.of(context);
                                await attempt(context, () async => showRetired(m, app, await app.retire(e.tagId)));
                              }
                            : null,
                        child: const Text('Retire', style: TextStyle(fontSize: 16)),
                      ),
                  ],
                ),
              ),
            ),
          ),
        for (final r in done.reversed)
          ListTile(
            leading: const Icon(Icons.check_circle, color: C.good),
            title: Text('${r.number}, ${r.colour}'),
            subtitle: Text(
              'Set at ${gradeLabel(r.scaleLabels, r.grade)}'
              '${r.medianX2 == null ? '' : ', community said ${halfGradeLabel(r.scaleLabels, r.medianX2!)}'}',
              style: const TextStyle(color: C.dim),
            ),
          ),
      ],
    );
  }
}
