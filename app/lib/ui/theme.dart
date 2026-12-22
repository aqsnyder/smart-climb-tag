import 'package:material_ui/material_ui.dart';

/// Tokens from docs/app-ux.md, "Visual style".
abstract final class C {
  static const bg = Color(0xff0b0d10);
  static const bgTop = Color(0xff14171c);
  static const surface = Color(0xff171a20);
  static const line = Color(0xff262a32);
  static const text = Color(0xfff5f5f4);
  static const dim = Color(0xff8b93a1);
  static const accent = Color(0xffff8a2a);
  static const accentDeep = Color(0xfff05d0e);
  static const good = Color(0xff3ddc84);
  static const warn = Color(0xfffbbf24);
  static const bad = Color(0xffff6b6d);
}

const _holdColours = {
  'orange': Color(0xfff07c1c),
  'yellow': Color(0xfff5c518),
  'green': Color(0xff2fae5b),
  'blue': Color(0xff2f7fdc),
  'purple': Color(0xff7f4cc9),
  'white': Color(0xffe5e7eb),
  'red': Color(0xffdc3b3b),
  'pink': Color(0xffec5fa3),
  'black': Color(0xff3a3f4a),
  'grey': Color(0xff8b93a1),
};

/// Swatch for a colour name. Unknown names (the gym can add any) get grey; the name is always shown as text too.
Color holdColour(String name) => _holdColours[name.toLowerCase()] ?? C.dim;

ThemeData buildTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: C.accent,
    brightness: Brightness.dark,
  ).copyWith(primary: C.accent, onPrimary: Colors.black, surface: C.bg, onSurface: C.text, error: C.bad);
  return ThemeData(
    colorScheme: scheme,
    scaffoldBackgroundColor: C.bg,
    appBarTheme: const AppBarTheme(backgroundColor: C.bg, surfaceTintColor: Colors.transparent),
    snackBarTheme: const SnackBarThemeData(
      backgroundColor: C.line,
      contentTextStyle: TextStyle(color: C.text, fontSize: 15),
      actionTextColor: C.accent,
      behavior: SnackBarBehavior.floating,
    ),
    inputDecorationTheme: const InputDecorationThemeData(
      filled: true,
      fillColor: C.surface,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14)), borderSide: BorderSide.none),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: C.bg,
      indicatorColor: C.accent.withValues(alpha: 0.18),
      iconTheme: WidgetStateProperty.resolveWith(
        (s) => IconThemeData(color: s.contains(WidgetState.selected) ? C.accent : C.dim),
      ),
    ),
  );
}
