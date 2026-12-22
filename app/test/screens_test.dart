// Drives the real screens against simulated tags.
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:smart_climb_setter/ble/sim_radio.dart';
import 'package:smart_climb_setter/data/app_state.dart';
import 'package:smart_climb_setter/data/gym.dart';
import 'package:smart_climb_setter/data/store.dart';
import 'package:smart_climb_setter/main.dart';
import 'package:smart_climb_setter/protocol/gym_share.dart';

void main() {
  final key = Uint8List.fromList(List.generate(16, (i) => i));

  AppState demo() => AppState(
    radio: demoWall(key, Gym.vScale),
    store: MemoryStore()..gym = Gym(key: key, me: 'JR'),
    demo: true,
  );

  Future<void> start(WidgetTester t, AppState app) async {
    t.view.physicalSize = const Size(1170, 2532);
    t.view.devicePixelRatio = 3;
    addTearDown(t.view.reset);
    await t.pumpWidget(SetterApp(initial: app));
    await t.pump(const Duration(seconds: 2));
  }

  // Spinners never settle while a tag is busy, so step through a fixed stretch of time.
  Future<void> run(WidgetTester t, [int seconds = 4]) async {
    for (var i = 0; i < seconds * 10; i++) {
      await t.pump(const Duration(milliseconds: 100));
    }
  }

  Future<void> finish(WidgetTester t, AppState app) async {
    await app.stopScan();
    await t.pumpWidget(const SizedBox());
    await t.pump(const Duration(seconds: 15));
  }

  testWidgets('scan a new tag, give it a problem, retire it', (t) async {
    final app = demo();
    final tag = (app.radio as SimRadio).tags.last;
    await start(t, app);
    expect(find.text('5 tags'), findsNothing);
    expect(find.textContaining('5 tags'), findsOneWidget);

    await t.tap(find.byTooltip('Scan tag'));
    await run(t, 1);
    await t.tap(find.text('Tag E004, new'));
    await run(t);
    expect(tag.gymKey, key);
    expect(find.text('New problem'), findsOneWidget);

    await t.tap(find.byTooltip('Harder'));
    await t.tap(find.text('Blue'));
    await t.pump();
    await t.tap(find.text('Write to tag'));
    await run(t);
    expect(tag.route!.colour, 'Blue');
    expect(tag.route!.grade, (Gym.vScale.length - 1) ~/ 3 + 1);
    expect(tag.route!.routeId, 21);

    await t.tap(find.text('B-21, Blue'));
    await run(t);
    await t.ensureVisible(find.text('Retire problem'));
    await t.tap(find.text('Retire problem'));
    await run(t);
    expect(tag.route, isNull);
    await t.tap(find.text('Undo'));
    await run(t);
    expect(tag.route!.routeId, 21);
    await finish(t, app);
  });

  testWidgets('reset night retires a zone', (t) async {
    final app = demo();
    await start(t, app);
    await t.tap(find.text('Reset night'));
    await t.pump();
    await t.tap(find.text('Read 4 tags'));
    await run(t, 6);
    await t.tap(find.text('Cave (3)'));
    await t.pump();
    await t.tap(find.text('Retire 3 in range'));
    await run(t, 1);
    await t.tap(find.text('Retire 3'));
    await run(t, 6);
    expect(find.text('3 of 3'), findsOneWidget);
    expect(app.archive.map((r) => r.routeId), unorderedEquals([17, 18, 20]));
    expect(app.routes.keys, [0x12ab5520], reason: 'the slab stays up');
    await finish(t, app);
  });

  testWidgets('first launch starts a gym', (t) async {
    final store = MemoryStore();
    final app = AppState(radio: SimRadio([]), store: store);
    await start(t, app);
    await t.enterText(find.byType(TextField).first, 'Crux');
    await t.enterText(find.byType(TextField).last, 'jr');
    await t.tap(find.text('Start this gym'));
    await run(t, 1);
    expect(store.gym!.name, 'Crux');
    expect(store.gym!.me, 'JR');
    expect(find.textContaining('No tags heard yet'), findsOneWidget);
    await finish(t, app);
  });

  testWidgets('a gym key left from a deleted app is offered, not overwritten', (t) async {
    final store = MemoryStore()..key = key;
    final app = AppState(radio: SimRadio([]), store: store);
    await start(t, app);
    expect(find.text('Start this gym'), findsNothing);
    await t.tap(find.text('Start a new gym'));
    await run(t, 1);
    await t.tap(find.text('Cancel'));
    await run(t, 1);
    expect(store.gym, isNull);
    await t.tap(find.text('Carry on with that gym'));
    await run(t, 1);
    expect(store.gym!.key, key);
    await finish(t, app);
  });

  test('a gym moves to another phone only with the right code', () {
    final gym = Gym(key: key, name: 'Crux', me: 'AS', zones: const ['Cave', 'Höhle']);
    final qr = GymShare.encode(gym, '012345');
    expect(qr.length, lessThan(1200), reason: 'must stay easy to scan from a phone screen');
    final joined = GymShare.decode(qr, '012345')!;
    expect(joined.key, key);
    expect(joined.zones, gym.zones);
    expect(joined.me, '');
    expect(GymShare.decode(qr, '012346'), isNull);
    expect(GymShare.decode('SCTGYM:1/garbage', '012345'), isNull);
  });
}
