import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:smart_climb_setter/ble/sim_radio.dart';
import 'package:smart_climb_setter/ble/transport.dart';
import 'package:smart_climb_setter/data/app_state.dart';
import 'package:smart_climb_setter/data/gym.dart';
import 'package:smart_climb_setter/data/records.dart';
import 'package:smart_climb_setter/data/store.dart';
import 'package:smart_climb_setter/protocol/advert.dart';
import 'package:smart_climb_setter/protocol/gatt.dart';

final key = Uint8List.fromList(List.generate(16, (i) => i));
const id = 0x12ab3f9a;

Matcher failsWith(TagError? e) => throwsA(isA<TagException>().having((x) => x.code, 'code', e?.code));

void main() {
  late SimTag tag;
  late SimRadio radio;
  late MemoryStore store;
  late AppState app;

  setUp(() async {
    tag = SimTag(id);
    radio = SimRadio([tag]);
    store = MemoryStore()..gym = Gym(key: key, me: 'JR');
    app = AppState(radio: radio, store: store);
    await app.load();
    await pumpEventQueue();
  });
  tearDown(() async {
    await radio.stopScan();
    app.dispose();
  });

  RouteRecord problem(int routeId, {int grade = 5, Gym? gym}) => RouteRecord(
    tagId: id,
    routeId: routeId,
    grade: grade,
    colour: 'Orange',
    zone: 'Cave',
    setter: 'JR',
    setDate: DateTime(2026, 12, 8),
    scaleId: (gym ?? app.gym!).scaleId,
    scaleLabels: (gym ?? app.gym!).scaleLabels,
  );
  Future<void> claim() async {
    await app.openScanned(PairingCode.tryParse(tag.showQr())!);
    radio.advertise();
    await pumpEventQueue();
  }

  test('claim, assign, vote, edit, retire', () async {
    expect(app.wall.single.unclaimed, isTrue);
    await claim();
    expect(tag.gymKey, key);
    expect(app.wall.single.unclaimed, isFalse);

    await app.writeRoute(problem(17));
    expect(tag.route!.colour, 'Orange');
    expect(tag.scale.labels, Gym.vScale);

    for (final g in [5, 5, 6, 6, 6]) {
      tag.vote(g);
    }
    expect((await app.refresh(id))!.votes, 5);

    await app.writeRoute(problem(17, grade: 6));
    expect(tag.route!.grade, 6);
    expect(app.routes[id]!.votes, 5, reason: 'an edit keeps the votes');

    final gone = await app.retire(id);
    expect(gone.votes, 5);
    expect(tag.route, isNull);
    expect(app.routes, isEmpty);
    expect(store.archive.single.provisional, isFalse);
    expect(app.history.single.medianX2, 12);
  });

  test('replacing a problem archives its votes first', () async {
    await claim();
    await app.writeRoute(problem(17));
    tag.vote(4);
    await app.writeRoute(problem(18));
    expect(app.archive.single.routeId, 17);
    expect(app.archive.single.votes, 1);
    expect(app.routes[id]!.votes, 0);
  });

  test('changing the grade scale works on a live tag', () async {
    await claim();
    await app.writeRoute(problem(17));
    tag.vote(4);
    await app.setGym(app.gym!.withScale(Gym.fontScale));
    await app.writeRoute(problem(18, grade: 15));
    expect(tag.scale.labels, Gym.fontScale);
    expect(app.archive.single.votes, 1);
  });

  test('votes survive a link that drops during retire', () async {
    await claim();
    await app.writeRoute(problem(17));
    tag.vote(4);
    tag.dropAfterWrites = 1;
    await expectLater(app.retire(id), failsWith(null));
    expect(app.archive.single.votes, 1, reason: 'the tag may already have forgotten them');
    expect(app.busyTag, isNull);
  });

  test('undo keeps the archived votes when the problem is retired again', () async {
    await claim();
    await app.writeRoute(problem(17));
    tag.vote(4);
    await app.undoRetire(await app.retire(id));
    tag.vote(5);
    tag.vote(5);
    await app.retire(id);
    expect(app.archive.map((r) => r.votes), [1, 2]);
  });

  test("another gym's tag is hidden and refuses writes", () async {
    tag.gymKey = Uint8List(16);
    radio.advertise();
    await pumpEventQueue();
    expect(app.wall, isEmpty);
    await expectLater(app.writeRoute(problem(17)), failsWith(TagError.badSignature));
    expect(tag.route, isNull);
  });

  test('switching Bluetooth off and on brings the wall back', () async {
    await radio.setPower(false);
    await pumpEventQueue();
    expect(app.scanProblem, contains('Bluetooth is off'));
    app.seen.clear();
    await radio.setPower(true);
    await pumpEventQueue();
    expect(app.scanProblem, isNull);
    expect(app.wall, hasLength(1));
  });

  test('an expired QR cannot claim', () async {
    final code = PairingCode.tryParse(tag.showQr())!;
    tag.hideQr();
    await expectLater(app.openScanned(code), failsWith(TagError.notPairing));
    final old = PairingCode.tryParse(tag.showQr())!;
    tag.showQr();
    await expectLater(app.openScanned(old), failsWith(TagError.badSignature));
    expect(tag.gymKey, isNull);
  });

  test('a problem another phone changed is not shown as ours', () async {
    await claim();
    await app.writeRoute(problem(17));
    tag.route = null;
    radio.advertise();
    await pumpEventQueue();
    expect(app.wall.single.record, isNull);
    expect(app.wall.single.hasRoute, isFalse);
    await expectLater(app.clearVotes(problem(17)), failsWith(TagError.wrongState));
  });

  test('new problem numbers skip the archive', () async {
    await claim();
    await app.writeRoute(problem(17));
    await app.retire(id);
    expect(app.nextRouteId(), 18);
  });

  test('records survive storage, and CSV is safe to open', () async {
    final r = problem(17).copyWith(bins: [0, 0, 0, 0, 1, 1], votes: 2, retiredAt: DateTime(2026, 12, 20));
    expect(RouteRecord.fromJson(r.toJson()).toJson(), r.toJson());
    final gym = app.gym!.copyWith(me: 'AS');
    expect(Gym.fromJson(gym.toJson(), key).toJson(), gym.toJson());
    final evil = RouteRecord.fromJson({...r.toJson(), 'zone': '=HYPERLINK("x")', 'colour': 'Red, dark'});
    final line = recordsToCsv([evil]).split('\r\n')[1];
    expect(line, startsWith('B-17,12AB3F9A,"\'=HYPERLINK(""x"")","Red, dark",JR,2026-12-08,2026-12-20,V4,V3.5,2,'));
  });
}
