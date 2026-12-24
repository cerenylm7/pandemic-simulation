import 'dart:convert';
import 'package:http/http.dart' as http;

class PandemiApi {

  static const String _baseUrl = 'http://172.20.10.2:8000';
  Future<Map<String, dynamic>> checkHealth() async {
    final uri = Uri.parse('$_baseUrl/health');
    final response = await http.get(uri);

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Health check failed');
    }
  }

  Future<Map<String, dynamic>> checkFiles() async {
    final uri = Uri.parse('$_baseUrl/files');
    final response = await http.get(uri);

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Files check failed');
    }
  }

  Future<Map<String, dynamic>> analyze() async {
    final uri = Uri.parse('$_baseUrl/analyze');
    final response = await http.get(uri);

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Analysis failed');
    }
  }

  Future<Map<String, dynamic>> runSimulation() async {
    final uri = Uri.parse('$_baseUrl/run_simulation');
    final response = await http.post(uri);

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Simulation failed');
    }
  }

  Future<Map<String, dynamic>> runXaiAnalysis(int bireyIndex) async {
    final uri = Uri.parse('$_baseUrl/run_xai?birey_idx=$bireyIndex');
    final response = await http.post(uri);

    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('XAI analysis failed');
    }
  }

  //Eski fonk için alias'lar
  Future<Map<String, dynamic>> runAnalyze() async {
    return await analyze();
  }

  Future<bool> startSimulation() async {
    try {
      final result = await runSimulation();
      return result['started'] == true;
    } catch (e) {
      return false;
    }
  }
}