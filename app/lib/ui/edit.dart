import 'package:material_ui/material_ui.dart';

import '../data/records.dart';
import '../protocol/advert.dart';
import 'theme.dart';
import 'widgets.dart';

/// New problem, or edit the one on the tag. Under 30 s from scan to written (S-3).
class EditScreen extends StatefulWidget {
  const EditScreen({super.key, required this.tagId, this.editing});
  final int tagId;

  /// The problem to change, or null for a new one.
  final RouteRecord? editing;

  @override
  State<EditScreen> createState() => _EditScreenState();
}

class _EditScreenState extends State<EditScreen> {
  RouteRecord? _draft;
  bool _busy = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_draft != null) return;
    final app = AppScope.of(context);
    final gym = app.gym!;
    // A setter usually does several problems in one zone in a row, so start from the last one.
    final last = app.routes.values
        .where((r) => r.setter == gym.me)
        .fold<RouteRecord?>(null, (a, b) => a == null || b.routeId > a.routeId ? b : a);
    _draft =
        widget.editing ??
        RouteRecord(
          tagId: widget.tagId,
          routeId: app.nextRouteId(),
          grade: (gym.scaleLabels.length - 1) ~/ 3,
          colour: gym.colours.first,
          zone: last != null && gym.zones.contains(last.zone) ? last.zone : gym.zones.first,
          setter: gym.me,
          setDate: app.now(),
          scaleId: gym.scaleId,
          scaleLabels: gym.scaleLabels,
        );
  }

  void _set({int? grade, String? colour, String? zone}) {
    final d = _draft!;
    setState(
      () => _draft = RouteRecord(
        tagId: d.tagId,
        routeId: d.routeId,
        grade: grade ?? d.grade,
        colour: colour ?? d.colour,
        zone: zone ?? d.zone,
        setter: d.setter,
        setDate: d.setDate,
        scaleId: d.scaleId,
        scaleLabels: d.scaleLabels,
      ),
    );
  }

  Future<void> _write() async {
    setState(() => _busy = true);
    final app = AppScope.of(context);
    final ok = await attempt(context, () => app.writeRoute(_draft!));
    if (!mounted) return;
    setState(() => _busy = false);
    if (!ok) return;
    say(context, '${_draft!.number} is on the tag.');
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final gym = AppScope.of(context).gym!;
    final d = _draft!;
    final labels = d.scaleLabels;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          widget.editing == null ? 'New problem' : 'Edit ${d.number}',
          style: const TextStyle(fontWeight: FontWeight.w900),
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16),
            child: Pill('Tag ${tagShortId(d.tagId)}', colour: C.good),
          ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                children: [
                  Panel(
                    child: Row(
                      children: [
                        _Step(Icons.remove, 'Easier', d.grade > 0 ? () => _set(grade: d.grade - 1) : null),
                        Expanded(
                          child: InkWell(
                            onTap: () async {
                              final g = await pickOne(context, 'Setter grade', labels.asMap(), selected: d.grade);
                              if (g != null) _set(grade: g);
                            },
                            child: Column(
                              children: [
                                SizedBox(
                                  height: 104,
                                  child: FittedBox(
                                    child: Text(
                                      gradeLabel(labels, d.grade),
                                      style: const TextStyle(fontSize: 88, fontWeight: FontWeight.w900, height: 1.1),
                                    ),
                                  ),
                                ),
                                const Text('Tap for all grades', style: TextStyle(color: C.dim, fontSize: 14)),
                              ],
                            ),
                          ),
                        ),
                        _Step(Icons.add, 'Harder', d.grade < labels.length - 1 ? () => _set(grade: d.grade + 1) : null),
                      ],
                    ),
                  ),
                  const SectionLabel('Hold colour'),
                  Wrap(
                    spacing: 6,
                    runSpacing: 10,
                    children: [
                      for (final c in gym.colours)
                        Semantics(
                          button: true,
                          selected: c == d.colour,
                          label: c,
                          excludeSemantics: true,
                          child: InkWell(
                            borderRadius: BorderRadius.circular(16),
                            onTap: () => _set(colour: c),
                            child: SizedBox(
                              width: 66,
                              child: Column(
                                children: [
                                  Container(
                                    width: 48,
                                    height: 48,
                                    decoration: BoxDecoration(
                                      color: holdColour(c),
                                      shape: BoxShape.circle,
                                      border: Border.all(
                                        color: c == d.colour ? C.text : Colors.transparent,
                                        width: 4,
                                        strokeAlign: BorderSide.strokeAlignOutside,
                                      ),
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    c,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(fontSize: 13, color: c == d.colour ? C.text : C.dim),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SectionLabel('Zone'),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      for (final z in {...gym.zones, d.zone})
                        ChoiceChip(
                          label: Text(z),
                          selected: z == d.zone,
                          showCheckmark: false,
                          padding: const EdgeInsets.all(12),
                          selectedColor: C.text,
                          backgroundColor: C.surface,
                          labelStyle: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                            color: z == d.zone ? Colors.black : C.text,
                          ),
                          onSelected: (_) => _set(zone: z),
                        ),
                    ],
                  ),
                  const SizedBox(height: 18),
                  Text(
                    '${d.number}${d.setter.isEmpty ? '' : ', set by ${d.setter}'}, '
                    '${MaterialLocalizations.of(context).formatMediumDate(d.setDate)}',
                    style: const TextStyle(color: C.dim, fontSize: 15),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
              child: PrimaryButton(label: 'Write to tag', busy: _busy, onPressed: _write),
            ),
          ],
        ),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  const _Step(this.icon, this.tip, this.onTap);
  final IconData icon;
  final String tip;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => IconButton.filled(
    tooltip: tip,
    onPressed: onTap,
    iconSize: 32,
    style: IconButton.styleFrom(
      fixedSize: const Size(64, 64),
      backgroundColor: C.line,
      foregroundColor: C.text,
      disabledBackgroundColor: C.surface,
    ),
    icon: Icon(icon),
  );
}
