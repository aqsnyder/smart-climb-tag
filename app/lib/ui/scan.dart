import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../ble/sim_radio.dart';
import '../ble/transport.dart';
import '../protocol/advert.dart';
import 'theme.dart';
import 'wall.dart';
import 'widgets.dart';

Future<void> openScanner(BuildContext context) =>
    Navigator.push(context, MaterialPageRoute<void>(builder: (_) => const ScanScreen()));

/// Point at the tag's QR, and the app opens exactly that tag (D-14).
class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen> {
  PairingCode? _found;
  String? _error;

  /// The last QR that failed. The camera reports it many times a second while it is in view.
  String? _ignore;

  Future<void> _onText(String text) async {
    if (_found != null || text == _ignore) return;
    final code = PairingCode.tryParse(text);
    if (code == null) {
      setState(() {
        _ignore = text;
        _error = 'That is not a tag QR. Hold ✓ on the tag for 2 seconds to show it.';
      });
      return;
    }
    HapticFeedback.mediumImpact();
    setState(() {
      _found = code;
      _error = null;
    });
    final app = AppScope.of(context);
    try {
      await app.openScanned(code);
      if (!mounted) return;
      final entry = app.entry(code.tagId);
      Navigator.pop(context);
      await openTag(context, entry);
    } on TagException catch (e) {
      if (!mounted) return;
      setState(() {
        _found = null;
        _ignore = text;
        _error = e.message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final found = _found;
    return Scaffold(
      appBar: AppBar(title: const Text('Scan tag')),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(28),
                  child: app.demo ? _DemoTags(app.radio as SimRadio, _onText) : QrCamera(onText: _onText),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
              child: Column(
                children: [
                  if (found != null) ...[
                    const CircularProgressIndicator(),
                    const SizedBox(height: 14),
                    Text(
                      'Tag ${tagShortId(found.tagId)} found, connecting',
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                    ),
                  ] else ...[
                    const Text(
                      'Hold ✓ on the tag for 2 s',
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _error ?? 'then point the camera at its QR',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 16, color: _error == null ? C.dim : C.warn),
                    ),
                  ],
                  const SizedBox(height: 18),
                  QuietButton(label: 'Pick from the wall list instead', onPressed: () => Navigator.pop(context)),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// The camera, reporting any QR text it sees.
class QrCamera extends StatefulWidget {
  const QrCamera({super.key, required this.onText});
  final void Function(String) onText;

  @override
  State<QrCamera> createState() => _QrCameraState();
}

class _QrCameraState extends State<QrCamera> {
  final _controller = MobileScannerController(formats: const [BarcodeFormat.qrCode]);

  @override
  void dispose() {
    unawaited(_controller.dispose());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MobileScanner(
    controller: _controller,
    onDetect: (capture) {
      final text = capture.barcodes.firstOrNull?.rawValue;
      if (text != null) widget.onText(text);
    },
    errorBuilder: (context, error) => ColoredBox(
      color: C.surface,
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            error.errorCode == MobileScannerErrorCode.permissionDenied
                ? 'Allow the camera for this app in the phone settings to scan tags.'
                : 'The camera did not start. Go back and try again.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 17),
          ),
        ),
      ),
    ),
  );
}

/// Demo mode has no wall to point at, so holding ✓ on a simulated tag hands over its QR text.
class _DemoTags extends StatelessWidget {
  const _DemoTags(this.radio, this.onText);
  final SimRadio radio;
  final void Function(String) onText;

  @override
  Widget build(BuildContext context) => ColoredBox(
    color: C.surface,
    child: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        const Text('Demo: tap a tag to hold its ✓ button', style: TextStyle(color: C.dim, fontSize: 16)),
        const SizedBox(height: 12),
        for (final t in radio.tags)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: QuietButton(
              label: 'Tag ${tagShortId(t.tagId)}${t.gymKey == null ? ', new' : ''}',
              onPressed: () => onText(t.showQr()),
            ),
          ),
      ],
    ),
  );
}
