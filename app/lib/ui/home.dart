import 'package:material_ui/material_ui.dart';

import 'gym_screen.dart';
import 'reset.dart';
import 'scan.dart';
import 'theme.dart';
import 'wall.dart';
import 'widgets.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.onDemo, required this.onLeaveDemo});
  final VoidCallback onDemo, onLeaveDemo;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  int _tab = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState s) {
    final app = AppScope.of(context);
    // Scan only while someone looks: it costs battery, and phones throttle scans in the background anyway.
    if (s == AppLifecycleState.resumed) app.startScan();
    if (s == AppLifecycleState.paused) app.stopScan();
  }

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            if (app.demo)
              Material(
                color: C.accent.withValues(alpha: 0.16),
                child: Padding(
                  padding: const EdgeInsets.only(left: 20, right: 8),
                  child: Row(
                    children: [
                      const Expanded(child: Text('Demo wall: simulated tags, nothing is saved')),
                      TextButton(onPressed: widget.onLeaveDemo, child: const Text('Leave')),
                    ],
                  ),
                ),
              ),
            Expanded(
              child: IndexedStack(
                index: _tab,
                children: [
                  const WallScreen(),
                  const ResetScreen(),
                  GymScreen(onDemo: widget.onDemo),
                ],
              ),
            ),
          ],
        ),
      ),
      floatingActionButton: _tab != 0
          ? null
          : FloatingActionButton.large(
              tooltip: 'Scan tag',
              backgroundColor: C.accent,
              foregroundColor: Colors.black,
              shape: const CircleBorder(),
              onPressed: () => openScanner(context),
              child: const Icon(Icons.qr_code_scanner),
            ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.grid_view_rounded), label: 'Wall'),
          NavigationDestination(icon: Icon(Icons.cleaning_services_rounded), label: 'Reset night'),
          NavigationDestination(icon: Icon(Icons.tune_rounded), label: 'Gym'),
        ],
      ),
    );
  }
}
