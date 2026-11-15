import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models/labels.dart';
import '../theme.dart';
import '../models/report.dart';
import '../services/api_client.dart';

class ReportDetailScreen extends StatelessWidget {
  const ReportDetailScreen({super.key, required this.api, required this.report});

  final ApiClient api;
  final Report report;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final date = DateFormat('d MMMM y à HH:mm', 'fr_FR').format(report.createdAt);

    return Scaffold(
      appBar: AppBar(title: Text('Signalement n° ${report.id}')),
      body: ListView(
        children: [
          if (report.photoUrl != null)
            Image.network(
              report.photoUrl!,
              height: 260,
              fit: BoxFit.cover,
              errorBuilder: (_, __, ___) => const SizedBox(
                height: 120,
                child: Center(child: Text('Photo indisponible')),
              ),
            )
          else
            Container(
              height: 120,
              color: theme.colorScheme.surfaceContainerHighest,
              alignment: Alignment.center,
              child: const Text('Aucune photo'),
            ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(damageTypeLabels[report.damageType] ?? report.damageType, style: theme.textTheme.headlineSmall),
                const SizedBox(height: 12),
                Wrap(spacing: 8, runSpacing: 8, children: [
                  Chip(
                    avatar: Icon(Icons.warning_amber, color: severityColor(report.severity)),
                    label: Text('Gravité estimée : ${severityLabel(report.severity)}'),
                  ),
                  Chip(label: Text(statusLabels[report.status] ?? report.status)),
                  Chip(label: Text(sourceLabels[report.source] ?? report.source)),
                  if (report.isDemo) const Chip(label: Text('Exemple de démonstration')),
                ]),
                const Divider(height: 32),
                _row('Date', date),
                _row('Latitude', report.latitude.toStringAsFixed(6)),
                _row('Longitude', report.longitude.toStringAsFixed(6)),
                if (report.aiConfidence != null)
                  _row('Confiance du modèle IA', '${(report.aiConfidence! * 100).toStringAsFixed(0)} %'),
                if (report.description != null && report.description!.isNotEmpty) _row('Description', report.description!),
                if (report.aiConfidence != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      'La confiance du modèle mesure sa certitude de détection, pas la gravité de la dégradation.',
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _row(String label, String value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 4),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          SizedBox(width: 150, child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
          Expanded(child: Text(value)),
        ]),
      );
}
