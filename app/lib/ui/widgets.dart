import 'package:material_ui/material_ui.dart';

import '../ble/transport.dart';
import '../data/app_state.dart';
import 'theme.dart';

/// Gives every screen the [AppState] and rebuilds it on change.
class AppScope extends InheritedNotifier<AppState> {
  const AppScope({super.key, required AppState state, required super.child}) : super(notifier: state);

  static AppState of(BuildContext context) => context.dependOnInheritedWidgetOfExactType<AppScope>()!.notifier!;
}

void say(BuildContext context, String message, {SnackBarAction? action, int seconds = 4}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(
        content: Text(message),
        action: action,
        duration: Duration(seconds: seconds),
        persist: false,
      ),
    );
}

/// Runs a tag operation and shows its error to the setter. Returns true when it worked.
Future<bool> attempt(BuildContext context, Future<void> Function() op) async {
  try {
    await op();
    return true;
  } on TagException catch (e) {
    if (context.mounted) say(context, e.message, seconds: 6);
    return false;
  }
}

/// The one orange action on a screen.
class PrimaryButton extends StatelessWidget {
  const PrimaryButton({super.key, required this.label, required this.onPressed, this.busy = false});
  final String label;
  final VoidCallback? onPressed;
  final bool busy;

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null && !busy;
    return Opacity(
      opacity: enabled || busy ? 1 : 0.4,
      child: DecoratedBox(
        decoration: BoxDecoration(
          gradient: const LinearGradient(colors: [C.accent, C.accentDeep]),
          borderRadius: BorderRadius.circular(18),
        ),
        child: SizedBox(
          width: double.infinity,
          height: 60,
          child: TextButton(
            onPressed: enabled ? onPressed : null,
            style: TextButton.styleFrom(
              foregroundColor: Colors.black,
              disabledForegroundColor: Colors.black,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
              textStyle: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
            ),
            child: busy
                ? const SizedBox.square(
                    dimension: 24,
                    child: CircularProgressIndicator(strokeWidth: 3, color: Colors.black),
                  )
                : Text(label),
          ),
        ),
      ),
    );
  }
}

class QuietButton extends StatelessWidget {
  const QuietButton({super.key, required this.label, required this.onPressed, this.colour = C.text});
  final String label;
  final VoidCallback? onPressed;
  final Color colour;

  @override
  Widget build(BuildContext context) => OutlinedButton(
    onPressed: onPressed,
    style: OutlinedButton.styleFrom(
      minimumSize: const Size.fromHeight(54),
      foregroundColor: colour,
      side: const BorderSide(color: C.line),
      backgroundColor: C.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
    ),
    child: Text(label),
  );
}

class Panel extends StatelessWidget {
  const Panel({super.key, required this.child, this.border, this.padding = const EdgeInsets.all(16)});
  final Widget child;
  final Color? border;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) => Container(
    padding: padding,
    decoration: BoxDecoration(
      color: C.surface,
      borderRadius: BorderRadius.circular(20),
      border: border == null ? null : Border.all(color: border!),
    ),
    child: child,
  );
}

class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key});
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(4, 20, 4, 10),
    child: Text(
      text,
      style: const TextStyle(color: C.dim, fontSize: 14, fontWeight: FontWeight.w700),
    ),
  );
}

/// Grade inside a ring of the hold colour, like the tag's bezel.
class GradeBadge extends StatelessWidget {
  const GradeBadge({super.key, required this.label, this.colour, this.size = 52});
  final String label;
  final Color? colour;
  final double size;

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    padding: const EdgeInsets.all(6),
    alignment: Alignment.center,
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      border: Border.all(color: colour ?? C.line, width: 5),
    ),
    child: FittedBox(
      child: Text(label, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w900)),
    ),
  );
}

class Pill extends StatelessWidget {
  const Pill(this.text, {super.key, required this.colour});
  final String text;
  final Color colour;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(color: colour.withValues(alpha: 0.16), borderRadius: BorderRadius.circular(99)),
    child: Text(
      text,
      style: TextStyle(color: colour, fontWeight: FontWeight.w700, fontSize: 13),
    ),
  );
}

/// A sheet that returns one of [options].
Future<T?> pickOne<T>(BuildContext context, String title, Map<T, String> options, {T? selected}) =>
    showModalBottomSheet<T>(
      context: context,
      backgroundColor: C.bgTop,
      isScrollControlled: true,
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
              const SizedBox(height: 16),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  for (final MapEntry(:key, :value) in options.entries)
                    ChoiceChip(
                      label: Text(value),
                      selected: key == selected,
                      showCheckmark: false,
                      padding: const EdgeInsets.all(12),
                      labelStyle: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: key == selected ? Colors.black : C.text,
                      ),
                      selectedColor: C.accent,
                      backgroundColor: C.surface,
                      onSelected: (_) => Navigator.pop(context, key),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );

Future<bool> confirm(BuildContext context, String title, String body, String yes) async =>
    await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: C.bgTop,
        title: Text(title),
        content: Text(body),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(yes, style: const TextStyle(color: C.bad)),
          ),
        ],
      ),
    ) ??
    false;
