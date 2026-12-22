// Runs on a real iPhone simulator and Android emulator in CI (.github/workflows/app.yml), or on your own phone with
// `flutter test integration_test`. It overwrites the gym on that phone, key included.
// The emulators have no tags near them, so the BLE steps are in README.md, "Bring-up test with a real tag".
import 'package:flutter/widgets.dart' show UniqueKey;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:smart_climb_setter/data/gym.dart';
import 'package:smart_climb_setter/data/records.dart';
import 'package:smart_climb_setter/data/store.dart';
import 'package:smart_climb_setter/main.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  Future<void> waitFor(WidgetTester t, Finder f) async {
    for (var i = 0; i < 150 && f.evaluate().isEmpty; i++) {
      await t.pump(const Duration(milliseconds: 200));
    }
    expect(f, findsWidgets);
  }

  testWidgets('gym, key and history survive a restart', (t) async {
    final gym = Gym(key: Gym.newKey(), name: 'CI gym', me: 'CI');
    final route = RouteRecord(
      tagId: 1,
      routeId: 7,
      grade: 2,
      colour: 'Türkis',
      zone: 'Cave',
      setter: 'CI',
      setDate: DateTime(2026, 12, 22),
      scaleId: gym.scaleId,
      scaleLabels: gym.scaleLabels,
    );
    await PhoneStore().saveGym(gym);
    await PhoneStore().saveArchive([route]);
    final after = PhoneStore();
    expect((await after.loadGym())!.toJson(), gym.toJson());
    expect(await after.loadKey(), gym.key);
    expect((await after.loadArchive()).single.toJson(), route.toJson());
  });

  testWidgets('starts on the phone\'s own Bluetooth', (t) async {
    await t.pumpWidget(const SetterApp());
    await waitFor(t, find.text('Whole wall'));
    // Either it scans and hears nothing, or it says why it cannot.
    await waitFor(t, find.textContaining(RegExp('No tags heard yet|Bluetooth')));
    await t.tap(find.text('Gym'));
    await waitFor(t, find.text('CI gym'));
  });

  testWidgets('claims a simulated tag and writes a problem', (t) async {
    await t.pumpWidget(SetterApp(key: UniqueKey(), initial: demoState()));
    await waitFor(t, find.textContaining('5 tags'));
    await t.tap(find.byTooltip('Scan tag'));
    await waitFor(t, find.text('Tag E004, new'));
    await t.pump(const Duration(seconds: 1));
    await t.tap(find.text('Tag E004, new'));
    await waitFor(t, find.text('Write to tag'));
    await t.pump(const Duration(seconds: 1));
    await t.tap(find.text('Write to tag'));
    await waitFor(t, find.text('B-21, Orange'));
  });
}
