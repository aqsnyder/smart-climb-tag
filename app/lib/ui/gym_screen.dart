import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'package:share_plus/share_plus.dart';

import '../data/gym.dart';
import '../data/records.dart';
import '../protocol/gym_share.dart';
import '../protocol/messages.dart';
import 'theme.dart';
import 'widgets.dart';

class GymScreen extends StatelessWidget {
  const GymScreen({super.key, required this.onDemo});
  final VoidCallback onDemo;

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final gym = app.gym!;

    Future<void> text(String title, String value, int maxBytes, Gym Function(String) apply) async {
      final v = await _editText(context, title, value, maxBytes);
      if (v != null) await app.setGym(apply(v));
    }

    Future<void> list(
      String title,
      List<String> value,
      int maxBytes,
      Gym Function(List<String>) apply, {
      int? max,
    }) async {
      final v = await _editList(context, title, value, maxBytes, max);
      if (v != null) await app.setGym(apply(v));
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(gym.name, style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w900)),
        const SectionLabel('You'),
        _Item('Your initials', gym.me.isEmpty ? 'Not set' : gym.me, () {
          text('Your initials', gym.me, RouteMsg.initialsBytes, (v) => gym.copyWith(me: v.toUpperCase()));
        }),
        const SectionLabel('Setting'),
        _Item('Grade scale', '${gym.scaleLabels.first} to ${gym.scaleLabels.last}', () async {
          final pick = await pickOne(
            context,
            'Grade scale',
            {'v': 'V-scale', 'font': 'Font', 'own': 'Your own'},
            selected: gym.scaleId == 1
                ? 'v'
                : gym.scaleId == 2
                ? 'font'
                : 'own',
          );
          if (pick == 'v') await app.setGym(gym.withScale(Gym.vScale));
          if (pick == 'font') await app.setGym(gym.withScale(Gym.fontScale));
          if (pick == 'own') {
            await list(
              'Grades, easiest first',
              gym.scaleLabels,
              ScaleMsg.labelBytes,
              gym.withScale,
              max: ScaleMsg.maxLabels,
            );
          }
        }),
        _Item('Zones', gym.zones.join(', '), () {
          list('Zones', gym.zones, RouteMsg.zoneBytes, (v) => gym.copyWith(zones: v));
        }),
        _Item('Hold colours', gym.colours.join(', '), () {
          list('Hold colours', gym.colours, RouteMsg.colourBytes, (v) => gym.copyWith(colours: v));
        }),
        const SectionLabel('Voting (sent to a tag when you next write to it)'),
        _Item('Wait between votes', '${gym.cooldownSeconds} s', () async {
          final v = await pickOne(context, 'Wait between votes', {
            for (final s in [5, 10, 15, 30, 60]) s: '$s s',
          }, selected: gym.cooldownSeconds);
          if (v != null) await app.setGym(gym.copyWith(cooldownSeconds: v));
        }),
        _Item('Most votes per hour', '${gym.votesPerHour}', () async {
          final v = await pickOne(context, 'Most votes per hour', {
            for (final n in [60, 120, 240, 480]) n: '$n',
          }, selected: gym.votesPerHour);
          if (v != null) await app.setGym(gym.copyWith(votesPerHour: v));
        }),
        _Item('Votes before the community grade shows', '${gym.minVotes}', () async {
          final v = await pickOne(context, 'Votes before the community grade shows', {
            for (final n in [1, 3, 5, 10]) n: '$n',
          }, selected: gym.minVotes);
          if (v != null) await app.setGym(gym.copyWith(minVotes: v));
        }),
        _Item(
          'Tags on the air',
          gym.opensMinute == gym.closesMinute
              ? 'Always'
              : '${_clock(context, gym.opensMinute)} to ${_clock(context, gym.closesMinute)}',
          () async {
            final pick = await pickOne(context, 'Tags on the air', {'always': 'Always', 'hours': 'Open hours only'});
            if (pick == 'always') await app.setGym(gym.copyWith(opensMinute: 0, closesMinute: 0));
            if (pick != 'hours' || !context.mounted) return;
            final from = await showTimePicker(
              context: context,
              initialTime: const TimeOfDay(hour: 6, minute: 0),
              helpText: 'Tags wake up at',
            );
            if (from == null || !context.mounted) return;
            final to = await showTimePicker(
              context: context,
              initialTime: const TimeOfDay(hour: 23, minute: 0),
              helpText: 'Tags go quiet at',
            );
            if (to == null) return;
            await app.setGym(
              gym.copyWith(opensMinute: from.hour * 60 + from.minute, closesMinute: to.hour * 60 + to.minute),
            );
          },
        ),
        const SectionLabel('Share'),
        _Item('Add a setter', 'Shows a QR with the gym key', () {
          Navigator.push(context, MaterialPageRoute<void>(builder: (_) => ShareGymScreen(gym)));
        }),
        _Item('Export problems and votes', '${app.history.length} problems, CSV', () {
          final box = context.findRenderObject()! as RenderBox;
          SharePlus.instance.share(
            ShareParams(
              files: [XFile.fromData(utf8.encode(recordsToCsv(app.history)), mimeType: 'text/csv')],
              fileNameOverrides: ['problems-${app.now().toIso8601String().substring(0, 10)}.csv'],
              // iPads need to know where the share sheet points.
              sharePositionOrigin: box.localToGlobal(Offset.zero) & const Size(1, 1),
            ),
          );
        }),
        if (!app.demo) ...[
          const SizedBox(height: 16),
          TextButton(onPressed: onDemo, child: const Text('Try the app with simulated tags')),
        ],
      ],
    );
  }
}

String _clock(BuildContext context, int minutes) =>
    TimeOfDay(hour: minutes ~/ 60, minute: minutes % 60).format(context);

class _Item extends StatelessWidget {
  const _Item(this.title, this.value, this.onTap);
  final String title, value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: ListTile(
      tileColor: C.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      title: Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
      subtitle: Text(
        value,
        maxLines: 2,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(color: C.dim),
      ),
      trailing: const Icon(Icons.chevron_right, color: C.dim),
      onTap: onTap,
    ),
  );
}

/// Stops text at the size of its field on the tag, counted in UTF-8 bytes.
class Utf8Limit extends TextInputFormatter {
  Utf8Limit(this.bytes);
  final int bytes;

  @override
  TextEditingValue formatEditUpdate(TextEditingValue old, TextEditingValue v) =>
      utf8.encode(v.text).length > bytes ? old : v;
}

Future<String?> _editText(BuildContext context, String title, String value, int maxBytes) {
  final c = TextEditingController(text: value);
  return showDialog<String>(
    context: context,
    builder: (context) => AlertDialog(
      backgroundColor: C.bgTop,
      title: Text(title),
      content: TextField(controller: c, autofocus: true, inputFormatters: [Utf8Limit(maxBytes)]),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
        TextButton(onPressed: () => Navigator.pop(context, c.text.trim()), child: const Text('Save')),
      ],
    ),
  );
}

/// One entry per line: quicker to reorder and retype on a phone than a row of dialogs.
Future<List<String>?> _editList(BuildContext context, String title, List<String> value, int maxBytes, int? max) {
  final c = TextEditingController(text: value.join('\n'));
  String? error;
  return showDialog<List<String>>(
    context: context,
    builder: (context) => StatefulBuilder(
      builder: (context, setState) => AlertDialog(
        backgroundColor: C.bgTop,
        title: Text(title),
        content: TextField(
          controller: c,
          autofocus: true,
          minLines: 5,
          maxLines: 12,
          decoration: InputDecoration(helperText: 'One per line', errorText: error, errorMaxLines: 3),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          TextButton(
            onPressed: () {
              final lines = [
                for (final l in c.text.split('\n'))
                  if (l.trim().isNotEmpty) l.trim(),
              ];
              final long = lines.where((l) => utf8.encode(l).length > maxBytes).firstOrNull;
              final problem = lines.isEmpty
                  ? 'Add at least one.'
                  : max != null && lines.length > max
                  ? 'A tag holds $max at most; this is ${lines.length}.'
                  : lines.toSet().length != lines.length
                  ? 'Each line must be different.'
                  : long != null
                  ? '"$long" is too long for the tag. Keep it to $maxBytes letters.'
                  : null;
              if (problem == null) {
                Navigator.pop(context, lines);
              } else {
                setState(() => error = problem);
              }
            },
            child: const Text('Save'),
          ),
        ],
      ),
    ),
  );
}

class ShareGymScreen extends StatefulWidget {
  const ShareGymScreen(this.gym, {super.key});
  final Gym gym;

  @override
  State<ShareGymScreen> createState() => _ShareGymScreenState();
}

class _ShareGymScreenState extends State<ShareGymScreen> {
  late final String _code = GymShare.newCode();
  late final String _qr = GymShare.encode(widget.gym, _code);

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Add a setter')),
    body: ListView(
      padding: const EdgeInsets.all(24),
      children: [
        const Text(
          'On the new phone, choose Join from another phone, scan this, then type the code.',
          style: TextStyle(fontSize: 17),
        ),
        const SizedBox(height: 24),
        Center(
          child: Container(
            constraints: const BoxConstraints(maxWidth: 360),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20)),
            padding: const EdgeInsets.all(12),
            child: QrImageView(data: _qr, errorCorrectionLevel: QrErrorCorrectLevel.L),
          ),
        ),
        const SizedBox(height: 24),
        Text(
          '${_code.substring(0, 3)} ${_code.substring(3)}',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 44, fontWeight: FontWeight.w900, letterSpacing: 4),
        ),
        const SizedBox(height: 16),
        const Text(
          'Anyone with both can change every tag in the gym, so only show this to the new setter.',
          textAlign: TextAlign.center,
          style: TextStyle(color: C.dim, fontSize: 15),
        ),
      ],
    ),
  );
}
