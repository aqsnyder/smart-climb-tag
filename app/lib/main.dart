import 'package:material_ui/material_ui.dart';

import 'ble/sim_radio.dart';
import 'ble/universal_radio.dart';
import 'data/app_state.dart';
import 'data/gym.dart';
import 'data/records.dart';
import 'data/store.dart';
import 'ui/home.dart';
import 'ui/setup.dart';
import 'ui/theme.dart';
import 'ui/widgets.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const SetterApp());
}

/// The app on a simulated wall. Nothing in it is saved, and the real gym is untouched.
AppState demoState() {
  final gym = Gym(key: Gym.newKey(), name: 'Demo wall', me: 'JR');
  final radio = demoWall(gym.key, gym.scaleLabels);
  final store = MemoryStore()
    ..gym = gym
    ..routes = [
      for (final t in radio.tags)
        if (t.route case final r?)
          RouteRecord(
            tagId: t.tagId,
            routeId: r.routeId,
            grade: r.grade,
            colour: r.colour,
            zone: r.zone,
            setter: r.initials,
            setDate: r.setDate,
            scaleId: gym.scaleId,
            scaleLabels: gym.scaleLabels,
            bins: t.bins.sublist(0, gym.scaleLabels.length),
            votes: t.bins.fold(0, (a, b) => a + b),
          ),
    ];
  return AppState(radio: radio, store: store, demo: true);
}

class SetterApp extends StatefulWidget {
  const SetterApp({super.key, this.initial});

  /// Tests pass their own state.
  final AppState? initial;

  @override
  State<SetterApp> createState() => _SetterAppState();
}

class _SetterAppState extends State<SetterApp> {
  late AppState _state;

  @override
  void initState() {
    super.initState();
    _use(
      widget.initial ??
          (const bool.fromEnvironment('DEMO') ? demoState() : AppState(radio: UniversalRadio(), store: PhoneStore())),
    );
  }

  void _use(AppState s) {
    _state = s;
    if (!s.loaded) s.load();
  }

  Future<void> _switchDemo(bool demo) async {
    final old = _state;
    await old.stopScan();
    setState(() => _use(demo ? demoState() : AppState(radio: UniversalRadio(), store: PhoneStore())));
    WidgetsBinding.instance.addPostFrameCallback((_) => old.dispose());
  }

  @override
  Widget build(BuildContext context) => AppScope(
    state: _state,
    child: MaterialApp(
      title: 'Smart Climb Setter',
      debugShowCheckedModeBanner: false,
      theme: buildTheme(),
      home: Builder(
        builder: (context) {
          final app = AppScope.of(context);
          if (!app.loaded) return const Scaffold(body: Center(child: CircularProgressIndicator()));
          if (app.gym == null) return SetupScreen(onDemo: () => _switchDemo(true));
          return HomeScreen(
            key: ObjectKey(app),
            onLeaveDemo: () => _switchDemo(false),
            onDemo: () => _switchDemo(true),
          );
        },
      ),
    ),
  );
}
