// Serialisation helpers for the command-line tool: JSON (NaN/Inf-safe) and the
// 34-column CSV that the original Flutter app exported.
import 'dart:convert';
import 'dart:io';

/// Converts an engine result map into something `jsonEncode` accepts:
/// NaN/Infinity -> null, File -> path, nested maps/lists handled recursively.
Object? jsonSafe(Object? v) {
  if (v == null) return null;
  if (v is double) return v.isFinite ? v : null;
  if (v is num || v is bool || v is String) return v;
  if (v is File) return v.path;
  if (v is Map) {
    return {for (final e in v.entries) e.key.toString(): jsonSafe(e.value)};
  }
  if (v is Iterable) return v.map(jsonSafe).toList();
  return v.toString();
}

String resultToJson(Map<String, dynamic> result, {bool pretty = false}) {
  final safe = jsonSafe(result);
  return pretty
      ? const JsonEncoder.withIndent('  ').convert(safe)
      : jsonEncode(safe);
}

const List<String> csvHeaders = [
  'timestamp',
  'source_file',
  'angle_deg',
  'angle_scientific',
  'uncertainty_deg',
  'uncertainty_scientific',
  'circle_deg',
  'ellipse_deg',
  'poly_deg',
  'young_laplace_deg',
  'angle_left_deg',
  'angle_right_deg',
  'hysteresis_deg',
  'r2_circle',
  'r2_ellipse',
  'r2_young_laplace',
  'uncertainty_bootstrap_deg',
  'uncertainty_method_deg',
  'uncertainty_edge_deg',
  'bond_number_fit',
  'bond_number_physical',
  'bond_number_physical_uncertainty',
  'drop_radius_px',
  'drop_radius_mm',
  'scale_calibrated',
  'scale_relative_uncertainty',
  'scale_source',
  'pixel_size_um',
  'meters_per_pixel',
  'surface_type',
  'contour_points',
  'baseline_y',
  'baseline_tilt_deg',
  'annotated_path',
];

String _q(String v) => '"${v.replaceAll('"', '""')}"';

String csvHeaderLine() => csvHeaders.map(_q).join(',');

/// One CSV row, formatted exactly like the Flutter app's export.
String csvRow(Map<String, dynamic> r, {String? sourceFile, DateTime? when}) {
  double n(String k) => (r[k] as num?)?.toDouble() ?? double.nan;
  String fixed(double v) => v.isFinite ? v.toStringAsFixed(6) : '';
  String sci3(double v) => v.isFinite ? v.toStringAsExponential(3) : '';
  String sci6(double v) => v.isFinite ? v.toStringAsExponential(6) : '';

  final angle = n('angle_numeric');
  final unc = n('uncertainty_numeric');
  final left = n('angle_left');
  final right = n('angle_right');
  final hyst = (left.isFinite && right.isFinite) ? (left - right).abs() : double.nan;
  final calibrated = (r['scale_is_calibrated'] as bool?) ??
      ((r['scale_is_calibrated'] as num?) == 1);

  final cells = <String>[
    (when ?? DateTime.now()).toIso8601String(),
    sourceFile ?? (r['filename'] as String? ?? ''),
    fixed(angle),
    sci3(angle),
    fixed(unc),
    sci3(unc),
    fixed(n('theta_circle')),
    fixed(n('theta_ellipse')),
    fixed(n('theta_poly')),
    fixed(n('theta_young_laplace')),
    fixed(left),
    fixed(right),
    fixed(hyst),
    fixed(n('r_squared_circle')),
    fixed(n('r_squared_ellipse')),
    fixed(n('r_squared_young_laplace')),
    fixed(n('uncertainty_bootstrap')),
    fixed(n('uncertainty_method')),
    fixed(n('uncertainty_edge')),
    sci6(n('bond_number_fit')),
    sci6(n('bond_number_physical')),
    sci6(n('bond_number_physical_uncertainty')),
    fixed(n('drop_radius_px')),
    fixed(n('drop_radius_mm')),
    calibrated ? 'true' : 'false',
    fixed(n('scale_relative_uncertainty')),
    (r['scale_source'] as String?) ?? '',
    fixed(n('pixel_size_um')),
    sci6(n('meters_per_pixel')),
    (r['surface_type'] as String?) ?? '',
    ((r['contour_count'] as num?)?.toInt() ?? 0).toString(),
    fixed(n('baseline_y')),
    fixed(n('baseline_tilt')),
    (r['annotated_path'] as String?) ?? '',
  ];
  return cells.map(_q).join(',');
}
