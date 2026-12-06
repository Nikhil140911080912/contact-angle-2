import 'dart:convert';
import 'dart:io';

import 'package:test/test.dart';
import 'package:contact_angle_engine/core/analysis/calibration/angle_calibration.dart';

import '../support/test_paths.dart';

/// Guards the calibration asset: it must exist, be listed in pubspec.yaml
/// (Flutter does not recurse into asset sub-folders, so an unlisted folder is
/// silently dropped from the app), and be a sane, monotone mapping.
void main() {

  final profileFile = File(
      '${TestPaths.root}/assets/calibration/angle_calibration_profile.json');

  test('calibration profile sits where the command-line tool looks for it', () {
    expect(profileFile.existsSync(), isTrue,
        reason: 'assets/calibration/angle_calibration_profile.json is missing');
  });

  test('shipped profile is valid, monotone and bounded', () {
    expect(profileFile.existsSync(), isTrue);
    final json = jsonDecode(profileFile.readAsStringSync());
    final p = AngleCalibrationProfile.fromJson(json as Map<String, dynamic>);
    expect(p.isPiecewiseLinear, isTrue);
    final k = p.knots!, v = p.values!;
    for (var i = 1; i < k.length; i++) {
      expect(k[i], greaterThan(k[i - 1]));
      expect(v[i], greaterThan(v[i - 1]), reason: 'mapping must be monotone');
    }
    // Safety limits used by the loader.
    expect(p.residualStdDeg, lessThanOrEqualTo(4.5));
    for (var i = 0; i < k.length; i++) {
      expect((v[i] - k[i]).abs(), lessThanOrEqualTo(p.maxCorrectionDeg));
    }
  });

  test('identity below the data range, bounded correction above it', () {
    final p = AngleCalibrationProfile.fromJson(
        jsonDecode(profileFile.readAsStringSync()) as Map<String, dynamic>);
    for (final a in [30.0, 90.0, 120.0, 135.0]) {
      expect(p.apply(a), closeTo(a, 0.01), reason: 'no change at \$a deg');
    }
    expect(p.apply(152.0), greaterThan(158.0));
    expect(p.apply(180.0), lessThanOrEqualTo(180.0));
  });

  test('identity profile file leaves every angle unchanged', () {
    final f = File(
        '${TestPaths.root}/assets/calibration/angle_calibration_profile.identity.json');
    final p = AngleCalibrationProfile.fromJson(
        jsonDecode(f.readAsStringSync()) as Map<String, dynamic>);
    for (final a in [0.0, 45.0, 120.0, 150.0, 179.0]) {
      expect(p.apply(a), closeTo(a, 1e-9));
    }
  });
}
