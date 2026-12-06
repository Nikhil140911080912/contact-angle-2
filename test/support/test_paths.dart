import 'dart:io';

/// Single source of truth for every file-system location the tests touch.
///
/// `dart test` runs with the project root as the working directory, so all
/// paths are derived from it and work on any machine (no hard-coded user
/// directories).
class TestPaths {
  TestPaths._();

  /// Project root (the folder that contains `pubspec.yaml`).
  static final String root = Directory.current.path;

  /// 12 PFOTES drops with LB-ADSA reference angles (`ground_truth.csv`).
  static String get pfotes => '$root/data/validation/pfotes';

  /// 19 back-lit superhydrophobic drops with ImageJ LB-ADSA references.
  static String get imagej18Aug => '$root/data/validation/imagej_18aug';

  /// Single-image regression cases (e.g. `19.jpg`).
  static String get regression => '$root/data/regression';

  /// Optional external dataset (images are downloaded separately).
  static String get dropletlab => '$root/data/datasets/dropletlab';

  /// Where tests write generated CSV/PNG reports (git-ignored under build/).
  static String get reports {
    final dir = Directory('$root/build/test_reports');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    return dir.path;
  }
}
