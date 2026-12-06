// Contact Angle Analyzer - command-line entry point (no Flutter).
//
//   contact_angle analyze <image|folder>... [options]
//   contact_angle selftest
//   contact_angle version
//
// Progress/log lines go to stderr; results go to stdout (human text, or one
// JSON object per line with --json) so a GUI or script can parse them safely.
import 'dart:io';

import 'package:contact_angle_engine/cli/result_io.dart';
import 'package:contact_angle_engine/core/analysis/image_processor.dart';
import 'package:contact_angle_engine/core/analysis/segmentation/silhouette_extractor.dart'
    show DropRoi;
import 'package:image/image.dart' as imglib;

const String kVersion = '1.0.0';
const _imageExt = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'};

const _usage = '''
Contact Angle Analyzer $kVersion  (sessile-drop water contact angle)

Usage:
  contact_angle analyze <image|folder>... [options]
  contact_angle selftest [--data-dir DIR]
  contact_angle version

Options for analyze:
  --roi L,T,R,B            Drop region box in pixels of the ORIGINAL image
  --scale-um-per-px V      Pixel size in micrometres (default: 10, uncalibrated)
  --scale-uncertainty F    Relative uncertainty of the scale, e.g. 0.02
  --max-width N            Downscale wider images first (default 1600, 0 = off)
  --no-calibration         Disable the ImageJ-matching angle calibration
  --calibration FILE       Use another calibration profile JSON
  --out-dir DIR            Folder for annotated PNGs (default: ./contact_angle_out)
  --csv FILE               Write/append results as CSV (34 columns)
  --json                   Print one JSON object per image on stdout
  --verbose                Print engine progress to stderr
  --quiet                  Print only the final angle per image
''';

Never _die(String m, [int code = 2]) {
  stderr.writeln('error: $m');
  exit(code);
}

Future<void> main(List<String> args) async {
  if (args.isEmpty || args.first == '-h' || args.first == '--help') {
    stdout.write(_usage);
    return;
  }
  final cmd = args.first;
  final rest = args.sublist(1);
  switch (cmd) {
    case 'version':
      stdout.writeln('contact_angle $kVersion');
      return;
    case 'analyze':
      exit(await _analyze(rest));
    case 'selftest':
      exit(await _selftest(rest));
    default:
      _die('unknown command "$cmd"\n\n$_usage');
  }
}

class _Opts {
  List<String> inputs = [];
  DropRoi? roi;
  double? umPerPx;
  double scaleUnc = 0;
  int maxWidth = 1600;
  bool noCal = false;
  String? calFile;
  String outDir = 'contact_angle_out';
  String? csv;
  bool json = false, verbose = false, quiet = false;
}

_Opts _parse(List<String> a) {
  final o = _Opts();
  String val(int i, String f) {
    if (i + 1 >= a.length) _die('$f needs a value');
    return a[i + 1];
  }

  for (var i = 0; i < a.length; i++) {
    final s = a[i];
    switch (s) {
      case '--roi':
        final p = val(i++, s).split(',').map((e) => int.tryParse(e.trim())).toList();
        if (p.length != 4 || p.contains(null)) _die('--roi expects L,T,R,B integers');
        o.roi = DropRoi(p[0]!, p[1]!, p[2]!, p[3]!);
        if (o.roi!.right <= o.roi!.left || o.roi!.bottom <= o.roi!.top) {
          _die('--roi must satisfy R>L and B>T');
        }
      case '--scale-um-per-px':
        o.umPerPx = double.tryParse(val(i++, s));
        if (o.umPerPx == null || o.umPerPx! <= 0) _die('bad --scale-um-per-px');
      case '--scale-uncertainty':
        o.scaleUnc = double.tryParse(val(i++, s)) ?? _die('bad --scale-uncertainty');
      case '--max-width':
        o.maxWidth = int.tryParse(val(i++, s)) ?? _die('bad --max-width');
      case '--no-calibration':
        o.noCal = true;
      case '--calibration':
        o.calFile = val(i++, s);
      case '--out-dir':
        o.outDir = val(i++, s);
      case '--csv':
        o.csv = val(i++, s);
      case '--json':
        o.json = true;
      case '--verbose':
        o.verbose = true;
      case '--quiet':
        o.quiet = true;
      default:
        if (s.startsWith('--')) _die('unknown option $s');
        o.inputs.add(s);
    }
  }
  return o;
}

List<File> _expand(List<String> inputs) {
  final files = <File>[];
  for (final p in inputs) {
    if (FileSystemEntity.isDirectorySync(p)) {
      final l = Directory(p)
          .listSync()
          .whereType<File>()
          .where((f) => _imageExt.contains(_ext(f.path)))
          .toList()
        ..sort((a, b) => a.path.compareTo(b.path));
      files.addAll(l);
    } else if (File(p).existsSync()) {
      files.add(File(p));
    } else {
      stderr.writeln('warning: not found: $p');
    }
  }
  return files;
}

String _ext(String p) {
  final i = p.lastIndexOf('.');
  return i < 0 ? '' : p.substring(i).toLowerCase();
}

String _stem(String p) {
  final base = p.split(Platform.pathSeparator).last;
  final i = base.lastIndexOf('.');
  return i <= 0 ? base : base.substring(0, i);
}

/// Runs one image. Returns the engine result map (with extra keys), or null.
Future<Map<String, dynamic>?> analyzeOne(File f, _Opts o) async {
  File work = f;
  DropRoi? roi = o.roi;
  double factor = 1.0;
  int origW = 0, origH = 0;
  File? tmp;
  final tmpDir = Directory('${o.outDir}${Platform.pathSeparator}.tmp');

  if (o.maxWidth > 0) {
    var im = imglib.decodeImage(await f.readAsBytes());
    if (im == null) return {'text': 'Failed to decode ${f.path}', 'angle_numeric': double.nan, 'filename': f.path.split(Platform.pathSeparator).last};
    im = imglib.bakeOrientation(im);
    origW = im.width;
    origH = im.height;
    if (im.width > o.maxWidth) {
      factor = o.maxWidth / im.width;
      im = imglib.copyResize(im,
          width: o.maxWidth, interpolation: imglib.Interpolation.average);
      if (roi != null) {
        roi = DropRoi(
          (roi.left * factor).round(),
          (roi.top * factor).round(),
          (roi.right * factor).round(),
          (roi.bottom * factor).round(),
        );
      }
      await tmpDir.create(recursive: true);
      tmp = File('${tmpDir.path}${Platform.pathSeparator}${_stem(f.path)}.png');
      await tmp.writeAsBytes(imglib.encodePng(im));
      work = tmp;
    }
  }

  ScaleCalibration? cal;
  if (o.umPerPx != null) {
    cal = ScaleCalibration(
      metersPerPixel: o.umPerPx! * 1e-6 / factor,
      relativeUncertainty: o.scaleUnc,
      source: 'cli',
    );
  }

  final r = await ImageProcessor.processImage(work, calibration: cal, roi: roi);
  r['filename'] = f.path.split(Platform.pathSeparator).last;
  r['source_path'] = f.path;
  r['analysis_scale_factor'] = factor;
  if (origW > 0) {
    r['original_width_px'] = origW;
    r['original_height_px'] = origH;
  }
  // Give the annotated PNG a readable, stable name.
  final ann = r['annotated'];
  if (ann is File && await ann.exists()) {
    final dest = '${o.outDir}${Platform.pathSeparator}${_stem(f.path)}_annotated.png';
    try {
      await ann.copy(dest);
      if (ann.path != dest) await ann.delete();
      r['annotated_path'] = dest;
    } catch (_) {
      r['annotated_path'] = ann.path;
    }
  }
  if (tmp != null) {
    try {
      await tmp.delete();
    } catch (_) {}
  }
  return r;
}

Future<int> _analyze(List<String> args) async {
  final o = _parse(args);
  if (o.inputs.isEmpty) _die('no input image or folder given\n\n$_usage');
  final files = _expand(o.inputs);
  if (files.isEmpty) _die('no images found', 1);

  ImageProcessor.outputDirectory = Directory(o.outDir);
  if (o.calFile != null) ImageProcessor.calibrationProfilePath = o.calFile;
  if (o.noCal) ImageProcessor.angleCalibrationEnabled = false;
  if (o.verbose) ImageProcessor.logListener = (m) => stderr.writeln(m);

  IOSink? csv;
  if (o.csv != null) {
    final cf = File(o.csv!);
    final fresh = !cf.existsSync() || cf.lengthSync() == 0;
    csv = cf.openWrite(mode: FileMode.append);
    if (fresh) csv.writeln(csvHeaderLine());
  }

  var failures = 0;
  for (var i = 0; i < files.length; i++) {
    final f = files[i];
    stderr.writeln('PROGRESS ${i + 1}/${files.length} ${f.path}');
    final sw = Stopwatch()..start();
    Map<String, dynamic>? r;
    try {
      r = await analyzeOne(f, o);
    } catch (e, st) {
      stderr.writeln('error analysing ${f.path}: $e\n$st');
    }
    sw.stop();
    if (r == null) {
      failures++;
      continue;
    }
    r['elapsed_seconds'] = sw.elapsedMilliseconds / 1000.0;
    final a = (r['angle_numeric'] as num?)?.toDouble() ?? double.nan;
    if (!a.isFinite) failures++;
    if (o.json) {
      stdout.writeln(resultToJson(r));
    } else if (o.quiet) {
      stdout.writeln('${r['filename']}\t${a.isFinite ? a.toStringAsFixed(2) : 'NA'}');
    } else {
      stdout.writeln('==== ${r['filename']} ====');
      stdout.writeln(r['text'] ?? '');
      stdout.writeln('(${(sw.elapsedMilliseconds / 1000).toStringAsFixed(1)} s)\n');
    }
    csv?.writeln(csvRow(r, sourceFile: r['filename'] as String?));
  }
  await csv?.flush();
  await csv?.close();
  final tmpDir = Directory('${o.outDir}${Platform.pathSeparator}.tmp');
  if (tmpDir.existsSync()) {
    try {
      tmpDir.deleteSync(recursive: true);
    } catch (_) {}
  }
  return failures == 0 ? 0 : 1;
}

Future<int> _selftest(List<String> args) async {
  String dir = 'data/selftest';
  for (var i = 0; i < args.length - 1; i++) {
    if (args[i] == '--data-dir') dir = args[i + 1];
  }
  final manifest = File('$dir${Platform.pathSeparator}expected.csv');
  if (!manifest.existsSync()) _die('selftest manifest not found: ${manifest.path}', 1);
  final o = _Opts()..outDir = Directory.systemTemp.createTempSync('ca_self').path;
  ImageProcessor.outputDirectory = Directory(o.outDir);
  var bad = 0, n = 0;
  for (final line in manifest.readAsLinesSync().skip(1)) {
    if (line.trim().isEmpty) continue;
    final p = line.split(',');
    final file = File('$dir${Platform.pathSeparator}${p[0]}');
    final expected = double.parse(p[1]);
    final tol = double.parse(p[2]);
    final r = await analyzeOne(file, o);
    final a = (r?['angle_numeric'] as num?)?.toDouble() ?? double.nan;
    final ok = a.isFinite && (a - expected).abs() <= tol;
    n++;
    if (!ok) bad++;
    stdout.writeln('${ok ? 'PASS' : 'FAIL'}  ${p[0]}  got ${a.toStringAsFixed(2)}  expected ${expected.toStringAsFixed(2)} +/- $tol');
  }
  stdout.writeln(bad == 0 ? '\nSelf-test OK ($n images).' : '\nSelf-test FAILED ($bad of $n).');
  return bad == 0 ? 0 : 1;
}
