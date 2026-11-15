/// Libellés français des valeurs renvoyées par l'API.
const Map<String, String> damageTypeLabels = {
  'pothole': 'Nid-de-poule',
  'longitudinal_crack': 'Fissure longitudinale',
  'transverse_crack': 'Fissure transversale',
  'alligator_crack': 'Faïençage',
  'other': 'Autre',
};

const Map<String, String> severityLabels = {
  'low': 'Faible',
  'medium': 'Moyenne',
  'high': 'Élevée',
};

const Map<String, String> statusLabels = {
  'unverified': 'Non vérifié',
  'verified': 'Vérifié',
  'rejected': 'Rejeté',
};

const Map<String, String> sourceLabels = {
  'user': 'Signalement utilisateur',
  'ai': 'Détection IA',
};

String severityLabel(String? severity) => severity == null ? 'Non évaluée' : (severityLabels[severity] ?? severity);
