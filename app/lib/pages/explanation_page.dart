import 'package:flutter/material.dart';

import '../services/pandemic_api.dart';
import '../widgets.dart';
import 'viewer_pages.dart';

class ExplanationPage extends StatefulWidget {
  const ExplanationPage({super.key, required this.api});

  final PandemicApi api;

  @override
  State<ExplanationPage> createState() => _ExplanationPageState();
}

class _ExplanationPageState extends State<ExplanationPage> {
  static const _color = Color(0xFFF59E0B);
  static const _lastPatient = 4710;
  int _patient = 1476;
  bool _running = false;
  Object? _error;
  Map<String, dynamic>? _result;

  Future<void> _run() async {
    setState(() {
      _running = true;
      _error = null;
      _result = null;
    });
    try {
      final result = await widget.api.explain(_patient);
      if (mounted) setState(() => _result = result);
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _running = false);
    }
  }

  void _open(String title, String key) {
    final files = _result!['files'] as Map<String, dynamic>;
    final url = widget.api.resolve(files[key] as String);
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => url.endsWith('.html')
            ? HtmlPage(title: title, url: url)
            : ImagePage(title: title, url: url),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Model explanations'),
        backgroundColor: _color,
        foregroundColor: Colors.white,
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            'Patient $_patient',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          Slider(
            value: _patient.toDouble(),
            max: _lastPatient.toDouble(),
            divisions: _lastPatient,
            activeColor: _color,
            onChanged: _running
                ? null
                : (value) => setState(() => _patient = value.round()),
          ),
          if (_running)
            const Center(child: CircularProgressIndicator())
          else
            FilledButton.icon(
              onPressed: _run,
              icon: const Icon(Icons.insights),
              label: const Text('Explain this patient'),
            ),
          const SizedBox(height: 16),
          if (_error != null) ErrorMessage(_error!),
          if (_result != null) ..._buildResult(_result!),
        ],
      ),
    );
  }

  List<Widget> _buildResult(Map<String, dynamic> result) {
    final risk = (result['risk'] as num) * 100;
    return [
      InfoCard(
        icon: Icons.monitor_heart,
        label: 'Predicted risk of death (patient ${result['patient_index']})',
        value: '${risk.toStringAsFixed(1)}%',
        color: const Color(0xFFEF4444),
      ),
      GradientCard(
        icon: Icons.leaderboard,
        title: 'LIME',
        subtitle: 'What drives the risk of this patient',
        colors: const [Color(0xFF10B981), Color(0xFF14B8A6)],
        onTap: () => _open('LIME', 'lime_png'),
      ),
      GradientCard(
        icon: Icons.timeline,
        title: 'SHAP force plot',
        subtitle: 'The same question, answered with SHAP',
        colors: const [Color(0xFFF59E0B), Color(0xFFEF4444)],
        onTap: () => _open('SHAP force plot', 'shap_force_html'),
      ),
      GradientCard(
        icon: Icons.bar_chart,
        title: 'SHAP importance',
        subtitle: 'Which features matter most overall',
        colors: const [Color(0xFF6366F1), Color(0xFF8B5CF6)],
        onTap: () => _open('SHAP importance', 'shap_summary_bar'),
      ),
      GradientCard(
        icon: Icons.scatter_plot,
        title: 'SHAP distribution',
        subtitle: 'How high and low values move the risk',
        colors: const [Color(0xFF8B5CF6), Color(0xFFEC4899)],
        onTap: () => _open('SHAP distribution', 'shap_summary_dot'),
      ),
    ];
  }
}
