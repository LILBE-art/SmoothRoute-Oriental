class Report {
  Report({
    required this.id,
    required this.latitude,
    required this.longitude,
    required this.createdAt,
    required this.damageType,
    required this.status,
    required this.source,
    this.severity,
    this.aiConfidence,
    this.description,
    this.photoUrl,
    this.isDemo = false,
  });

  final int id;
  final double latitude;
  final double longitude;
  final DateTime createdAt;
  final String damageType;
  final String? severity; // gravité estimée (null = non évaluée)
  final String status;
  final String source;
  final double? aiConfidence; // confiance du modèle, différente de la gravité
  final String? description;
  final String? photoUrl; // URL absolue renvoyée par l'API
  final bool isDemo; // exemple de démonstration, pas une dégradation réelle

  factory Report.fromJson(Map<String, dynamic> json) => Report(
        id: json['id'] as int,
        latitude: (json['latitude'] as num).toDouble(),
        longitude: (json['longitude'] as num).toDouble(),
        createdAt: DateTime.parse(json['created_at'] as String).toLocal(),
        damageType: json['damage_type'] as String,
        severity: json['severity'] as String?,
        status: json['status'] as String,
        source: json['source'] as String,
        aiConfidence: (json['ai_confidence'] as num?)?.toDouble(),
        description: json['description'] as String?,
        photoUrl: json['photo_url'] as String?,
        isDemo: json['is_demo'] as bool? ?? false,
      );
}

class Detection {
  Detection({required this.className, required this.damageType, required this.confidence, required this.bbox});

  final String className;
  final String damageType;
  final double confidence;
  final List<double> bbox;

  factory Detection.fromJson(Map<String, dynamic> json) => Detection(
        className: json['class_name'] as String,
        damageType: json['damage_type'] as String,
        confidence: (json['confidence'] as num).toDouble(),
        bbox: [
          for (final k in ['x1', 'y1', 'x2', 'y2']) ((json['box'] as Map<String, dynamic>)[k] as num).toDouble(),
        ],
      );
}

class ReportFilters {
  const ReportFilters({this.damageType, this.severity, this.status, this.includeDemo = false});

  final String? damageType;
  final String? severity; // low / medium / high / unknown (non évaluée)
  final String? status;
  final bool includeDemo;

  bool get isEmpty => damageType == null && severity == null && status == null && !includeDemo;

  Map<String, String> toQuery() => {
        if (damageType != null) 'damage_type': damageType!,
        if (severity != null) 'severity': severity!,
        if (status != null) 'status': status!,
        if (includeDemo) 'include_demo': 'true',
      };
}
