// Regression test against ImageJ LB-ADSA reference angles (18Aug set).
// Put the 19 photos (1.jpg ... 19.jpg) in data/validation/imagej_18aug/ next to
// imagej_reference.csv. Skips cleanly if the photos are absent.
import 'dart:io';
import 'package:test/test.dart';
import 'package:contact_angle_engine/core/analysis/image_processor.dart';
import '../support/test_paths.dart';

void main() {
  final dir = Directory(TestPaths.imagej18Aug);
  final csv = File('${TestPaths.imagej18Aug}/imagej_reference.csv');

  test('matches ImageJ LB-ADSA on the 18Aug set', () async {
    if (!csv.existsSync()) return;
    final lines =
        csv.readAsLinesSync().skip(1).where((l) => l.trim().isNotEmpty);
    double sumAbs = 0, worst = 0;
    int n = 0;
    for (final l in lines) {
      final parts = l.split(',');
      final img = File('${dir.path}/${parts[0]}');
      if (!img.existsSync()) continue;
      final ref = double.parse(parts[1]);
      final r = await ImageProcessor.processImage(img);
      final a = (r['angle_numeric'] as num?)?.toDouble();
      expect(a, isNotNull, reason: '${parts[0]} produced no angle');
      final err = (a! - ref).abs();
      sumAbs += err;
      if (err > worst) worst = err;
      final l1 = (r['angle_left'] as num?)?.toDouble();
      final r1 = (r['angle_right'] as num?)?.toDouble();
      if (l1 != null && r1 != null) {
        expect((l1 - r1).abs(), lessThan(6.0),
            reason: '${parts[0]}: left/right disagree (wrong object traced?)');
      }
      n++;
    }
    if (n == 0) return;
    // ImageJ itself scatters ~2.4 deg on these near-identical drops.
    expect(sumAbs / n, lessThan(4.5));
    expect(worst, lessThan(9.0));
  });
}
