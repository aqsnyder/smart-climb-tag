import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../data/gym.dart';
import '../protocol/gym_share.dart';
import 'scan.dart';
import 'theme.dart';
import 'widgets.dart';

/// First launch: start a gym, or join one from another setter's phone.
class SetupScreen extends StatefulWidget {
  const SetupScreen({super.key, required this.onDemo});
  final VoidCallback onDemo;

  @override
  State<SetupScreen> createState() => _SetupScreenState();
}

class _SetupScreenState extends State<SetupScreen> {
  final _name = TextEditingController();
  final _initials = TextEditingController();

  @override
  void dispose() {
    _name.dispose();
    _initials.dispose();
    super.dispose();
  }

  String get _me => _initials.text.trim().toUpperCase();

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final leftover = app.leftoverKey;
    Future<void> start(Uint8List key) =>
        app.setGym(Gym(key: key, name: _name.text.trim().isEmpty ? 'My gym' : _name.text.trim(), me: _me));
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const SizedBox(height: 24),
            const Text('Set up your gym', style: TextStyle(fontSize: 34, fontWeight: FontWeight.w900)),
            const SizedBox(height: 8),
            const Text(
              'This phone makes a key that your tags will only answer to. Other setters join from this phone later.',
              style: TextStyle(color: C.dim, fontSize: 16),
            ),
            const SizedBox(height: 28),
            TextField(
              controller: _name,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Gym name'),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _initials,
              maxLength: 4,
              textCapitalization: TextCapitalization.characters,
              decoration: const InputDecoration(labelText: 'Your initials, shown on the tag'),
            ),
            const SizedBox(height: 14),
            if (leftover != null) ...[
              const Text(
                'This phone still has the key of a gym from before. Tags claimed with it only answer to that key.',
                style: TextStyle(color: C.warn, fontSize: 16),
              ),
              const SizedBox(height: 14),
              PrimaryButton(label: 'Carry on with that gym', onPressed: () => start(leftover)),
              const SizedBox(height: 14),
              QuietButton(
                label: 'Start a new gym',
                onPressed: () async {
                  final yes = await confirm(
                    context,
                    'Replace the old key?',
                    'Unless another phone has it, tags claimed with it must be factory reset by hand.',
                    'Start a new gym',
                  );
                  if (yes) await start(Gym.newKey());
                },
              ),
            ] else
              PrimaryButton(label: 'Start this gym', onPressed: () => start(Gym.newKey())),
            const SizedBox(height: 14),
            QuietButton(
              label: 'Join from another phone',
              onPressed: () async {
                final gym = await Navigator.push(context, MaterialPageRoute<Gym>(builder: (_) => const JoinScreen()));
                if (gym != null) await app.setGym(gym.copyWith(me: _me));
              },
            ),
            const SizedBox(height: 14),
            TextButton(onPressed: widget.onDemo, child: const Text('Look around with simulated tags')),
          ],
        ),
      ),
    );
  }
}

/// Scans the QR from Gym > Add a setter on another phone, then asks for its code.
class JoinScreen extends StatefulWidget {
  const JoinScreen({super.key});

  @override
  State<JoinScreen> createState() => _JoinScreenState();
}

class _JoinScreenState extends State<JoinScreen> {
  String? _qr;
  String? _error;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Join a gym')),
    body: SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: _qr == null
            ? Column(
                children: [
                  Expanded(
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(28),
                      child: QrCamera(
                        onText: (t) {
                          if (_qr == null && GymShare.looksLikeOne(t)) setState(() => _qr = t);
                        },
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'On the other phone, open Gym, then Add a setter.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 18),
                  ),
                ],
              )
            : Column(
                children: [
                  TextField(
                    autofocus: true,
                    keyboardType: TextInputType.number,
                    maxLength: 6,
                    style: const TextStyle(fontSize: 28, letterSpacing: 8),
                    decoration: InputDecoration(labelText: 'Code from the other phone', errorText: _error),
                    onChanged: (code) {
                      if (code.length != 6) return;
                      final gym = GymShare.decode(_qr!, code);
                      if (gym != null) {
                        Navigator.pop(context, gym);
                      } else {
                        setState(() => _error = 'That code does not match.');
                      }
                    },
                  ),
                ],
              ),
      ),
    ),
  );
}
