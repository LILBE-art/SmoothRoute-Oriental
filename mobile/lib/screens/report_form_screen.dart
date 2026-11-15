import 'dart:io';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';

import '../models/labels.dart';
import '../models/report.dart';
import '../services/api_client.dart';

class ReportFormScreen extends StatefulWidget {
  const ReportFormScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<ReportFormScreen> createState() => _ReportFormScreenState();
}

class _ReportFormScreenState extends State<ReportFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _descriptionController = TextEditingController();
  final _picker = ImagePicker();

  File? _photo;
  Position? _position;
  String? _damageType;
  String? _severity;
  bool _locating = false;
  bool _submitting = false;
  bool _analyzing = false;
  List<Detection>? _detections;
  String? _aiMessage;

  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }

  void _toast(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final picked = await _picker.pickImage(source: source, maxWidth: 1920, imageQuality: 85);
      if (picked == null) return;
      setState(() {
        _photo = File(picked.path);
        _detections = null;
        _aiMessage = null;
      });
    } catch (e) {
      _toast('Impossible d\'accéder à la photo : $e');
    }
  }

  Future<void> _locate() async {
    final consent = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Utiliser votre position ?'),
        content: const Text(
            'Votre position GPS sera enregistrée avec ce signalement afin de le placer sur la carte. '
            'Elle n\'est lue qu\'à cette action.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Refuser')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Autoriser')),
        ],
      ),
    );
    if (consent != true) return;

    setState(() => _locating = true);
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        _toast('Activez la localisation de votre téléphone.');
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
        _toast('Permission de localisation refusée. Vous pouvez l\'activer dans les paramètres du téléphone.');
        return;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 20)),
      );
      if (mounted) setState(() => _position = position);
    } catch (e) {
      _toast('Position indisponible : $e');
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  Future<void> _analyze() async {
    final photo = _photo;
    if (photo == null) return;
    setState(() {
      _analyzing = true;
      _aiMessage = null;
    });
    try {
      final detections = await widget.api.detect(photo);
      if (!mounted) return;
      setState(() {
        _detections = detections;
        if (detections.isEmpty) {
          _aiMessage = 'Aucune dégradation détectée par le modèle (cela ne prouve pas son absence).';
        } else if (_damageType == null) {
          _damageType = detections.first.damageType; // suggestion modifiable
        }
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _aiMessage = e.message);
    } finally {
      if (mounted) setState(() => _analyzing = false);
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final position = _position;
    if (position == null) {
      _toast('Ajoutez d\'abord votre position GPS.');
      return;
    }
    setState(() => _submitting = true);
    try {
      await widget.api.createReport(
        latitude: position.latitude,
        longitude: position.longitude,
        damageType: _damageType!,
        severity: _severity,
        description: _descriptionController.text,
        photo: _photo,
      );
      if (!mounted) return;
      _toast('Signalement envoyé. Merci !');
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      _toast(e.message);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Signaler une dégradation')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Photo
            Container(
              height: 200,
              decoration: BoxDecoration(
                color: theme.colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(12),
              ),
              clipBehavior: Clip.antiAlias,
              child: _photo == null
                  ? const Center(child: Text('Aucune photo'))
                  : Image.file(_photo!, fit: BoxFit.cover, width: double.infinity),
            ),
            const SizedBox(height: 8),
            Row(children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _pickPhoto(ImageSource.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: const Text('Prendre'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _pickPhoto(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: const Text('Galerie'),
                ),
              ),
            ]),
            if (_photo != null) ...[
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: _analyzing ? null : _analyze,
                icon: _analyzing
                    ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.auto_awesome_outlined),
                label: const Text('Analyser avec l\'IA (expérimental)'),
              ),
              if (_aiMessage != null) Text(_aiMessage!, style: theme.textTheme.bodySmall),
              if (_detections != null && _detections!.isNotEmpty)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Suggestions du modèle (à vérifier par vous) :', style: theme.textTheme.labelLarge),
                        for (final d in _detections!)
                          Text('• ${damageTypeLabels[d.damageType] ?? d.damageType} — confiance ${(d.confidence * 100).toStringAsFixed(0)} %'),
                      ],
                    ),
                  ),
                ),
            ],
            const SizedBox(height: 16),

            // Type
            DropdownButtonFormField<String>(
              initialValue: _damageType,
              key: ValueKey(_damageType),
              decoration: const InputDecoration(labelText: 'Type de dégradation *', border: OutlineInputBorder()),
              items: [
                for (final e in damageTypeLabels.entries) DropdownMenuItem(value: e.key, child: Text(e.value)),
              ],
              onChanged: (v) => setState(() => _damageType = v),
              validator: (v) => v == null ? 'Choisissez un type.' : null,
            ),
            const SizedBox(height: 16),

            // Gravité estimée
            DropdownButtonFormField<String?>(
              initialValue: _severity,
              decoration: const InputDecoration(labelText: 'Gravité estimée (facultatif)', border: OutlineInputBorder()),
              items: [
                const DropdownMenuItem<String?>(value: null, child: Text('Non évaluée')),
                for (final e in severityLabels.entries) DropdownMenuItem<String?>(value: e.key, child: Text(e.value)),
              ],
              onChanged: (v) => setState(() => _severity = v),
            ),
            const SizedBox(height: 16),

            TextFormField(
              controller: _descriptionController,
              maxLines: 3,
              maxLength: 1000,
              decoration: const InputDecoration(labelText: 'Description (facultatif)', border: OutlineInputBorder()),
            ),
            const SizedBox(height: 8),

            // GPS
            Card(
              child: ListTile(
                leading: const Icon(Icons.my_location),
                title: Text(_position == null
                    ? 'Position non renseignée'
                    : '${_position!.latitude.toStringAsFixed(5)}, ${_position!.longitude.toStringAsFixed(5)}'),
                subtitle: const Text('Votre consentement est demandé avant la lecture du GPS.'),
                trailing: _locating
                    ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                    : TextButton(onPressed: _locate, child: Text(_position == null ? 'Ajouter' : 'Actualiser')),
              ),
            ),
            const SizedBox(height: 16),

            FilledButton.icon(
              onPressed: _submitting ? null : _submit,
              icon: _submitting
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.send),
              label: const Text('Envoyer le signalement'),
            ),
          ],
        ),
      ),
    );
  }
}
