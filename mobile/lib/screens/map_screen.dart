import 'package:flutter/material.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../config.dart';
import '../models/labels.dart';
import '../models/report.dart';
import '../services/api_client.dart';
import '../theme.dart';
import 'report_detail_screen.dart';
import 'report_form_screen.dart';

class MapScreen extends StatefulWidget {
  const MapScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  List<Report> _reports = [];
  ReportFilters _filters = const ReportFilters();
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final reports = await widget.api.fetchReports(_filters);
      if (!mounted) return;
      setState(() => _reports = reports);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Set<Marker> get _markers => {
        for (final r in _reports)
          Marker(
            markerId: MarkerId('report_${r.id}'),
            position: LatLng(r.latitude, r.longitude),
            icon: BitmapDescriptor.defaultMarkerWithHue(markerHue(severity: r.severity, isDemo: r.isDemo)),
            infoWindow: InfoWindow(
              title: damageTypeLabels[r.damageType] ?? r.damageType,
              snippet: '${r.isDemo ? 'EXEMPLE · ' : ''}${severityLabel(r.severity)} · ${statusLabels[r.status] ?? r.status}',
              onTap: () => _openDetail(r),
            ),
          ),
      };

  void _openDetail(Report report) {
    Navigator.of(context).push(MaterialPageRoute(builder: (_) => ReportDetailScreen(api: widget.api, report: report)));
  }

  Future<void> _openReportForm() async {
    final created = await Navigator.of(context)
        .push<bool>(MaterialPageRoute(builder: (_) => ReportFormScreen(api: widget.api)));
    if (created == true) _load();
  }

  Future<void> _openFilters() async {
    final result = await showModalBottomSheet<ReportFilters>(
      context: context,
      isScrollControlled: true,
      builder: (_) => _FilterSheet(initial: _filters),
    );
    if (result != null) {
      setState(() => _filters = result);
      _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Carte des signalements'),
        actions: [
          IconButton(
            tooltip: 'Filtres',
            onPressed: _openFilters,
            icon: Badge(isLabelVisible: !_filters.isEmpty, child: const Icon(Icons.filter_list)),
          ),
          IconButton(tooltip: 'Actualiser', onPressed: _load, icon: const Icon(Icons.refresh)),
        ],
      ),
      body: Stack(
        children: [
          GoogleMap(
            initialCameraPosition: const CameraPosition(target: AppConfig.initialCenter, zoom: AppConfig.initialZoom),
            markers: _markers,
            mapToolbarEnabled: false,
          ),
          if (_loading) const Positioned(top: 0, left: 0, right: 0, child: LinearProgressIndicator()),
          if (_error != null)
            Positioned(
              left: 12,
              right: 12,
              top: 12,
              child: Card(
                color: Theme.of(context).colorScheme.errorContainer,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(children: [
                    const Icon(Icons.error_outline),
                    const SizedBox(width: 8),
                    Expanded(child: Text(_error!)),
                    TextButton(onPressed: _load, child: const Text('Réessayer')),
                  ]),
                ),
              ),
            ),
          if (!_loading && _error == null)
            Positioned(
              left: 12,
              bottom: 12,
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  child: Text(_reports.isEmpty
                      ? 'Aucun signalement pour le moment.'
                      : '${_reports.length} signalement(s)'),
                ),
              ),
            ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openReportForm,
        icon: const Icon(Icons.add_a_photo_outlined),
        label: const Text('Signaler'),
      ),
    );
  }
}

class _FilterSheet extends StatefulWidget {
  const _FilterSheet({required this.initial});

  final ReportFilters initial;

  @override
  State<_FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends State<_FilterSheet> {
  String? _type;
  String? _severity;
  String? _status;
  bool _includeDemo = false;

  @override
  void initState() {
    super.initState();
    _type = widget.initial.damageType;
    _severity = widget.initial.severity;
    _status = widget.initial.status;
    _includeDemo = widget.initial.includeDemo;
  }

  Widget _dropdown(String label, String? value, Map<String, String> options, ValueChanged<String?> onChanged) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: DropdownButtonFormField<String?>(
        initialValue: value,
        decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
        items: [
          const DropdownMenuItem<String?>(value: null, child: Text('Tous')),
          for (final e in options.entries) DropdownMenuItem<String?>(value: e.key, child: Text(e.value)),
        ],
        onChanged: onChanged,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(16, 16, 16, 16 + MediaQuery.of(context).viewInsets.bottom),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Filtres', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 16),
            _dropdown('Type de dégradation', _type, damageTypeLabels, (v) => setState(() => _type = v)),
            _dropdown('Gravité estimée', _severity, {...severityLabels, 'unknown': 'Non évaluée'}, (v) => setState(() => _severity = v)),
            _dropdown('Statut', _status, statusLabels, (v) => setState(() => _status = v)),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Afficher les exemples de démonstration'),
              subtitle: const Text('Données fictives, jamais de vraies dégradations.'),
              value: _includeDemo,
              onChanged: (v) => setState(() => _includeDemo = v),
            ),
            Row(children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: () => Navigator.pop(context, const ReportFilters()),
                  child: const Text('Réinitialiser'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: FilledButton(
                  onPressed: () => Navigator.pop(
                      context, ReportFilters(damageType: _type, severity: _severity, status: _status, includeDemo: _includeDemo)),
                  child: const Text('Appliquer'),
                ),
              ),
            ]),
          ],
        ),
      ),
    );
  }
}
