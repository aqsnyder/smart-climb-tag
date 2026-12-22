import 'dart:math';

import 'package:material_ui/material_ui.dart';

import '../data/app_state.dart';
import '../data/records.dart';
import '../protocol/advert.dart';
import 'edit.dart';
import 'theme.dart';
import 'widgets.dart';

/// Setter grade against the community's, and what to do about it.
class DetailScreen extends StatefulWidget {
  const DetailScreen(this.tagId, {super.key});
  final int tagId;

  @override
  State<DetailScreen> createState() => _DetailScreenState();
}

class _DetailScreenState extends State<DetailScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && AppScope.of(context).entry(widget.tagId).inRange) _refresh();
    });
  }

  Future<void> _refresh() => attempt(context, () => AppScope.of(context).refresh(widget.tagId));

  Future<void> _retire(AppState app, RouteRecord r) async {
    final messenger = ScaffoldMessenger.of(context);
    late RouteRecord gone;
    if (!await attempt(context, () async => gone = await app.retire(r.tagId))) return;
    showRetired(messenger, app, gone);
    if (mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final e = app.entry(widget.tagId);
    final r = e.record;
    final busy = app.busyTag != null;
    return Scaffold(
      appBar: AppBar(
        title: Text(
          r?.number ?? 'Tag ${tagShortId(widget.tagId)}',
          style: const TextStyle(fontWeight: FontWeight.w900),
        ),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(3),
          child: busy ? const LinearProgressIndicator(minHeight: 3) : const SizedBox(height: 3),
        ),
        actions: [
          PopupMenuButton<String>(
            onSelected: (v) => attempt(context, () async {
              v == 'find' ? await app.identify(widget.tagId) : await app.levelBase(widget.tagId);
              if (context.mounted) {
                say(context, v == 'find' ? 'The tag is flashing its screen.' : 'The tag shows how to turn the base.');
              }
            }),
            itemBuilder: (_) => const [
              PopupMenuItem(value: 'find', child: Text('Flash this tag')),
              PopupMenuItem(value: 'level', child: Text('Level the base')),
            ],
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: _refresh,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
            children: r == null
                ? [
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 80, horizontal: 16),
                      child: Text(
                        busy ? 'Reading the tag' : 'This phone has not read this tag yet. Pull down to read it.',
                        textAlign: TextAlign.center,
                        style: const TextStyle(color: C.dim, fontSize: 17),
                      ),
                    ),
                  ]
                : _body(context, app, e, r, busy),
          ),
        ),
      ),
    );
  }

  List<Widget> _body(BuildContext context, AppState app, WallEntry e, RouteRecord r, bool busy) {
    final days = app.now().difference(r.setDate).inDays;
    final median = r.medianX2;
    final drift = median == null ? null : (median - 2 * r.grade) / 2;
    return [
      Row(
        children: [
          Container(
            width: 18,
            height: 18,
            decoration: BoxDecoration(color: holdColour(r.colour), shape: BoxShape.circle),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              [
                r.colour,
                r.zone,
                if (r.setter.isNotEmpty) r.setter,
                days <= 0
                    ? 'today'
                    : days == 1
                    ? '1 day'
                    : '$days days',
              ].join(', '),
              style: const TextStyle(color: C.dim, fontSize: 16),
            ),
          ),
        ],
      ),
      const SizedBox(height: 18),
      Row(
        children: [
          Expanded(child: _Big(gradeLabel(r.scaleLabels, r.grade), 'Setter', C.text)),
          Container(width: 1, height: 90, color: C.line),
          Expanded(
            child: _Big(
              median == null ? '–' : halfGradeLabel(r.scaleLabels, median),
              r.votes == 1 ? 'Community, 1 vote' : 'Community, ${r.votes} votes',
              C.accent,
            ),
          ),
        ],
      ),
      const SizedBox(height: 18),
      Panel(child: _Histogram(r)),
      const SizedBox(height: 12),
      Row(
        children: [
          Expanded(
            child: _Stat(
              drift == null
                  ? '–'
                  : drift == 0
                  ? '0'
                  : '${drift > 0 ? '+' : '−'}${drift.abs().toStringAsFixed(1)}',
              'grades from setter',
              drift != null && drift.abs() >= 1 ? C.bad : C.text,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: _Stat(
              e.battery == null ? '–' : '${e.battery}%',
              e.lowBattery ? 'swap the CR2450' : 'battery',
              e.lowBattery ? C.warn : C.good,
            ),
          ),
        ],
      ),
      const SizedBox(height: 18),
      Row(
        children: [
          Expanded(
            child: QuietButton(
              label: 'Edit',
              onPressed: busy
                  ? null
                  : () => Navigator.push(
                      context,
                      MaterialPageRoute<void>(
                        builder: (_) => EditScreen(tagId: r.tagId, editing: r),
                      ),
                    ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: QuietButton(
              label: 'Clear votes',
              onPressed: busy || r.votes == 0
                  ? null
                  : () async {
                      final yes = await confirm(
                        context,
                        'Clear ${r.votes == 1 ? '1 vote' : '${r.votes} votes'}?',
                        'They are removed from the tag and not saved on this phone.',
                        'Clear votes',
                      );
                      if (yes && context.mounted) await attempt(context, () => app.clearVotes(r));
                    },
            ),
          ),
        ],
      ),
      const SizedBox(height: 12),
      QuietButton(label: 'Retire problem', colour: C.bad, onPressed: busy ? null : () => _retire(app, r)),
    ];
  }
}

/// Offers to put a retired problem back. The votes are already safe in the archive.
void showRetired(ScaffoldMessengerState messenger, AppState app, RouteRecord r) {
  messenger
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(
        persist: false,
        duration: const Duration(seconds: 10),
        content: Text('${r.number} retired. ${r.votes == 1 ? '1 vote' : '${r.votes} votes'} saved on this phone.'),
        action: SnackBarAction(
          label: 'Undo',
          onPressed: () async {
            try {
              await app.undoRetire(r);
              messenger.showSnackBar(SnackBar(content: Text('${r.number} is back, with no votes on the tag.')));
            } on Exception catch (e) {
              messenger.showSnackBar(SnackBar(content: Text('$e')));
            }
          },
        ),
      ),
    );
}

class _Big extends StatelessWidget {
  const _Big(this.value, this.label, this.colour);
  final String value, label;
  final Color colour;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      SizedBox(
        height: 72,
        child: FittedBox(
          child: Text(
            value,
            style: TextStyle(fontSize: 64, fontWeight: FontWeight.w900, color: colour, height: 1.1),
          ),
        ),
      ),
      Text(label, style: const TextStyle(color: C.dim, fontSize: 14)),
    ],
  );
}

class _Stat extends StatelessWidget {
  const _Stat(this.value, this.label, this.colour);
  final String value, label;
  final Color colour;

  @override
  Widget build(BuildContext context) => Panel(
    child: Column(
      children: [
        Text(
          value,
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.w900, color: colour),
        ),
        Text(label, style: const TextStyle(color: C.dim, fontSize: 13)),
      ],
    ),
  );
}

/// Votes per grade, centred on the setter grade like the tag's own screen, but wide enough to show every vote.
class _Histogram extends StatelessWidget {
  const _Histogram(this.r);
  final RouteRecord r;

  @override
  Widget build(BuildContext context) {
    var lo = max(0, r.grade - 3), hi = min(r.scaleLabels.length - 1, r.grade + 3);
    for (final (i, n) in r.bins.indexed) {
      if (n > 0) {
        lo = min(lo, i);
        hi = max(hi, i);
      }
    }
    final top = r.bins.fold(1, max);
    int at(int i) => i < r.bins.length ? r.bins[i] : 0;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        for (var i = lo; i <= hi; i++)
          Expanded(
            child: Semantics(
              label: '${r.scaleLabels[i]}: ${at(i)} votes',
              excludeSemantics: true,
              child: Column(
                children: [
                  Text(at(i) == 0 ? '' : '${at(i)}', style: const TextStyle(fontSize: 13, color: C.dim)),
                  const SizedBox(height: 4),
                  Container(
                    height: 4 + 96 * at(i) / top,
                    margin: const EdgeInsets.symmetric(horizontal: 4),
                    decoration: BoxDecoration(
                      color: at(i) == 0 ? C.line : C.accent,
                      borderRadius: BorderRadius.circular(5),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: i == r.grade ? C.text : Colors.transparent,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: FittedBox(
                      child: Text(
                        r.scaleLabels[i],
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w800,
                          color: i == r.grade ? Colors.black : C.dim,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}
