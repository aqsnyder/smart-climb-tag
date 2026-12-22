import 'package:material_ui/material_ui.dart';

import '../data/app_state.dart';
import '../data/gym.dart';
import '../data/records.dart';
import '../protocol/advert.dart';
import 'detail.dart';
import 'edit.dart';
import 'scan.dart';
import 'theme.dart';
import 'widgets.dart';

enum _Filter { all, drift, battery, empty }

/// Every tag in range or remembered, built from adverts alone (F-11).
class WallScreen extends StatefulWidget {
  const WallScreen({super.key});

  @override
  State<WallScreen> createState() => _WallScreenState();
}

class _WallScreenState extends State<WallScreen> {
  _Filter _filter = _Filter.all;
  String? _zone;

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final gym = app.gym!;
    final all = [
      for (final e in app.wall)
        if (_zone == null || e.record?.zone == _zone) e,
    ];
    final shown = [
      for (final e in all)
        if (switch (_filter) {
          _Filter.all => true,
          _Filter.drift => e.drift,
          _Filter.battery => e.lowBattery,
          _Filter.empty => !e.hasRoute,
        })
          e,
    ];
    final attention = all.where((e) => e.needsAttention).length;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 140),
      children: [
        InkWell(
          onTap: () async {
            final z = await pickOne(context, 'Zone', {
              '': 'Whole wall',
              for (final z in gym.zones) z: z,
            }, selected: _zone ?? '');
            if (z != null) setState(() => _zone = z.isEmpty ? null : z);
          },
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_zone ?? 'Whole wall', style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w900)),
              const Icon(Icons.expand_more, size: 30, color: C.dim),
            ],
          ),
        ),
        Text.rich(
          TextSpan(
            text: all.length == 1 ? '1 tag' : '${all.length} tags',
            children: [
              if (attention > 0)
                TextSpan(
                  text: attention == 1 ? ', 1 needs you' : ', $attention need you',
                  style: const TextStyle(color: C.accent),
                ),
            ],
          ),
          style: const TextStyle(color: C.dim, fontSize: 16),
        ),
        const SizedBox(height: 14),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (final (f, label) in const [
                (_Filter.all, 'All'),
                (_Filter.drift, 'Grade drift'),
                (_Filter.battery, 'Low battery'),
                (_Filter.empty, 'No problem'),
              ])
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(label),
                    selected: _filter == f,
                    showCheckmark: false,
                    selectedColor: C.text,
                    backgroundColor: C.surface,
                    labelStyle: TextStyle(color: _filter == f ? Colors.black : C.text, fontWeight: FontWeight.w700),
                    onSelected: (_) => setState(() => _filter = f),
                  ),
                ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        if (app.scanProblem != null) ...[
          Panel(
            border: C.warn,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(app.scanProblem!, style: const TextStyle(fontSize: 16)),
                const SizedBox(height: 10),
                QuietButton(label: 'Try again', onPressed: app.startScan),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
        if (shown.isEmpty && app.scanProblem == null)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 60, horizontal: 20),
            child: Text(
              all.isEmpty
                  ? 'No tags heard yet. Hold ✓ on a tag for 2 seconds, then tap the orange button to scan its QR.'
                  : 'No tags match this filter.',
              textAlign: TextAlign.center,
              style: const TextStyle(color: C.dim, fontSize: 17),
            ),
          ),
        for (final e in shown) Padding(padding: const EdgeInsets.only(bottom: 10), child: _Row(e, gym)),
      ],
    );
  }
}

/// The grade to show for a wall entry: from this phone's record, else from the advert if we know its scale.
String entryGrade(WallEntry e, Gym gym) {
  final r = e.record;
  if (r != null) return gradeLabel(r.scaleLabels, r.grade);
  final a = e.sighting?.advert;
  if (a?.grade == null) return '';
  return a!.scaleId == gym.scaleId ? gradeLabel(gym.scaleLabels, a.grade!) : '?';
}

class _Row extends StatelessWidget {
  const _Row(this.e, this.gym);
  final WallEntry e;
  final Gym gym;

  @override
  Widget build(BuildContext context) {
    final r = e.record;
    final a = e.sighting?.advert;
    final String title, subtitle;
    if (e.unclaimed) {
      title = 'New tag ${tagShortId(e.tagId)}';
      subtitle = 'Hold ✓ on it for 2 s, then scan';
    } else if (!e.hasRoute) {
      title = 'Tag ${tagShortId(e.tagId)}';
      subtitle = 'No problem on it';
    } else {
      title = r != null ? '${r.number}, ${r.colour}' : 'B-${a!.routeId}, tag ${tagShortId(e.tagId)}';
      final median = a?.medianX2;
      final votes = a?.votes ?? r!.votes;
      final scale = r?.scaleLabels ?? (a?.scaleId == gym.scaleId ? gym.scaleLabels : const <String>[]);
      subtitle = !e.inRange
          ? 'Not in range'
          : median != null
          ? 'Community ${halfGradeLabel(scale, median)}, $votes votes'
          : votes == 1
          ? '1 vote so far'
          : '$votes votes so far';
    }
    return Opacity(
      opacity: e.inRange ? 1 : 0.5,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(20),
          onTap: () => openTag(context, e),
          child: Panel(
            border: e.drift && e.inRange ? C.bad : null,
            child: Row(
              children: [
                GradeBadge(label: entryGrade(e, gym), colour: r == null ? null : holdColour(r.colour)),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 2),
                      Text(subtitle, style: const TextStyle(color: C.dim, fontSize: 15)),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                if (e.battery != null && e.inRange)
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Pill('${e.battery}%', colour: e.lowBattery ? C.warn : C.good),
                      if (e.tilted) ...[const SizedBox(height: 4), const Pill('Crooked', colour: C.warn)],
                    ],
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Goes where this tag needs the setter next: scan it, give it a problem, or look at the one it has.
Future<void> openTag(BuildContext context, WallEntry e) async {
  if (e.unclaimed) return openScanner(context);
  await Navigator.push(
    context,
    MaterialPageRoute<void>(builder: (_) => e.hasRoute ? DetailScreen(e.tagId) : EditScreen(tagId: e.tagId)),
  );
}
