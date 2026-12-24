import 'package:flutter/material.dart';

import '../services/pandemic_api.dart';
import '../widgets.dart';
import 'viewer_pages.dart';

class SimulationPage extends StatefulWidget {
  const SimulationPage({super.key, required this.api});

  final PandemicApi api;

  @override
  State<SimulationPage> createState() => _SimulationPageState();
}

class _SimulationPageState extends State<SimulationPage> {
  static const _color = Color(0xFF10B981);
  bool _running = false;
  Object? _error;
  Map<String, dynamic>? _result;

  Future<void> _run() async {
    setState(() {
      _running = true;
      _error = null;
    });
    try {
      final result = await widget.api.runSimulation();
      if (mounted) setState(() => _result = result);
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _running = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final result = _result;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Outbreak simulation'),
        backgroundColor: _color,
        foregroundColor: Colors.white,
      ),
      body: result != null
          ? HtmlView(url: widget.api.resolve(result['url'] as String))
          : ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const Icon(Icons.coronavirus, size: 72, color: _color),
                const SizedBox(height: 16),
                const Text(
                  '4,711 agents move across Turkey for 30 days. Each one gets its '
                  'risk of death from the CatBoost model.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 24),
                if (_running)
                  const Center(child: CircularProgressIndicator())
                else
                  FilledButton.icon(
                    onPressed: _run,
                    icon: const Icon(Icons.play_arrow),
                    label: const Text('Run simulation'),
                  ),
                if (_error != null) ErrorMessage(_error!),
              ],
            ),
    );
  }
}
