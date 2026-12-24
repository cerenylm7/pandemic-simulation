import 'package:flutter/material.dart';

import 'pages/explanation_page.dart';
import 'pages/simulation_page.dart';
import 'services/pandemic_api.dart';
import 'widgets.dart';

void main() => runApp(PandemicApp(api: PandemicApi()));

class PandemicApp extends StatelessWidget {
  const PandemicApp({super.key, required this.api});

  final PandemicApi api;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Pandemic simulation',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF2196F3)),
      ),
      home: HomePage(api: api),
    );
  }
}

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.api});

  final PandemicApi api;

  void _open(BuildContext context, Widget page) {
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Colors.blue.shade50, Colors.purple.shade50],
          ),
        ),
        child: SafeArea(
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              const SizedBox(height: 24),
              const Icon(Icons.coronavirus, size: 72, color: Color(0xFF2196F3)),
              const SizedBox(height: 12),
              const Text(
                'COVID-19',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 32,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF1976D2),
                ),
              ),
              const Text(
                'Risk model and outbreak simulation',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 32),
              GradientCard(
                icon: Icons.analytics,
                title: 'Dataset',
                subtitle: 'Size and death rate',
                colors: const [Color(0xFF6366F1), Color(0xFF8B5CF6)],
                onTap: () => _open(context, _datasetPage()),
              ),
              GradientCard(
                icon: Icons.play_circle_filled,
                title: 'Simulation',
                subtitle: '4,711 agents on the map of Turkey',
                colors: const [Color(0xFF10B981), Color(0xFF14B8A6)],
                onTap: () => _open(context, SimulationPage(api: api)),
              ),
              GradientCard(
                icon: Icons.insights,
                title: 'Explanations',
                subtitle: 'SHAP and LIME for any patient',
                colors: const [Color(0xFFF59E0B), Color(0xFFEF4444)],
                onTap: () => _open(context, ExplanationPage(api: api)),
              ),
              GradientCard(
                icon: Icons.settings_suggest,
                title: 'System check',
                subtitle: 'API, data and model status',
                colors: const [Color(0xFF64748B), Color(0xFF475569)],
                onTap: () => _open(context, _systemPage()),
              ),
              const SizedBox(height: 16),
              const Text(
                'Educational project. Not for medical decisions.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 12),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _datasetPage() {
    const color = Color(0xFF6366F1);
    return LoadingPage(
      title: 'Dataset',
      color: color,
      load: api.analyze,
      builder: (data) => [
        InfoCard(
          icon: Icons.people,
          label: 'Patients',
          value: '${data['total_rows']}',
          color: color,
        ),
        InfoCard(
          icon: Icons.table_chart,
          label: 'Features used by the model',
          value: '${data['model_features']}',
          color: color,
        ),
        InfoCard(
          icon: Icons.coronavirus,
          label: 'Died in hospital',
          value: '${((data['death_rate'] as num) * 100).toStringAsFixed(1)}%',
          color: const Color(0xFFEF4444),
        ),
      ],
    );
  }

  Widget _systemPage() {
    InfoCard status(String label, bool ok) => InfoCard(
      icon: ok ? Icons.check_circle : Icons.error,
      label: label,
      value: ok ? 'Ready' : 'Missing',
      color: ok ? Colors.green : Colors.red,
    );
    return LoadingPage(
      title: 'System check',
      color: const Color(0xFF64748B),
      load: () async => {...await api.health(), ...await api.files()},
      builder: (data) {
        final files = data['files'] as Map<String, dynamic>;
        return [
          status('API', data['status'] == 'ok'),
          status('Patient data', files['patient_data'] == true),
          status('Risk model', files['risk_model'] == true),
          status('Province map', files['province_map'] == true),
        ];
      },
    );
  }
}
