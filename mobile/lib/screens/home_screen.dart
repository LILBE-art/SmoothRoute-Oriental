import 'package:flutter/material.dart';

import '../config.dart';
import '../services/api_client.dart';
import 'map_screen.dart';
import 'report_form_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.api});

  final ApiClient api;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late Future<bool> _health = widget.api.health();

  void _recheck() => setState(() => _health = widget.api.health());

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const SizedBox(height: 16),
                Icon(Icons.add_road, size: 64, color: theme.colorScheme.primary),
                const SizedBox(height: 12),
                Text('SmoothRoad Oriental',
                    textAlign: TextAlign.center, style: theme.textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                Text(
                  'Signalez et visualisez les dégradations routières de la région de l\'Oriental.',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodyLarge,
                ),
                const SizedBox(height: 28),
                FilledButton.icon(
                  icon: const Icon(Icons.map_outlined),
                  label: const Text('Ouvrir la carte'),
                  onPressed: () => Navigator.of(context)
                      .push(MaterialPageRoute(builder: (_) => MapScreen(api: widget.api))),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  icon: const Icon(Icons.add_a_photo_outlined),
                  label: const Text('Signaler une dégradation'),
                  onPressed: () => Navigator.of(context)
                      .push(MaterialPageRoute(builder: (_) => ReportFormScreen(api: widget.api))),
                ),
                const SizedBox(height: 24),
                FutureBuilder<bool>(
                  future: _health,
                  builder: (context, snapshot) {
                    if (snapshot.connectionState != ConnectionState.done) {
                      return const ListTile(
                        leading: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)),
                        title: Text('Connexion au serveur…'),
                      );
                    }
                    final ok = snapshot.data == true;
                    return Card(
                      color: ok ? theme.colorScheme.primaryContainer : theme.colorScheme.errorContainer,
                      child: ListTile(
                        leading: Icon(ok ? Icons.cloud_done_outlined : Icons.cloud_off_outlined),
                        title: Text(ok ? 'Serveur connecté' : 'Serveur injoignable'),
                        subtitle: Text(AppConfig.apiBaseUrl),
                        trailing: IconButton(icon: const Icon(Icons.refresh), onPressed: _recheck),
                      ),
                    );
                  },
                ),
                const SizedBox(height: 24),
                Text(
                  'Les signalements affichés proviennent de la base de données du serveur. '
                  'Un signalement « Non vérifié » n\'a pas encore été confirmé par une personne.',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodySmall,
                ),
                const SizedBox(height: 8),
                Text('Données routières : © contributeurs OpenStreetMap (licence ODbL).',
                    textAlign: TextAlign.center, style: theme.textTheme.bodySmall),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
