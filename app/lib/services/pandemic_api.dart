import 'dart:convert';

import 'package:http/http.dart' as http;

/// Address of the Python API. The default is how an Android emulator reaches the
/// computer it runs on. Override it with `--dart-define=API_URL=http://<ip>:8000`.
const String apiUrl = String.fromEnvironment(
  'API_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

  @override
  String toString() => message;
}

class PandemicApi {
  PandemicApi({http.Client? client, this.baseUrl = apiUrl})
    : _client = client ?? http.Client();

  final http.Client _client;
  final String baseUrl;

  /// Turns a path returned by the API into a full address.
  String resolve(String path) => '$baseUrl$path';

  Future<Map<String, dynamic>> health() => _send('GET', '/health');

  Future<Map<String, dynamic>> files() => _send('GET', '/files');

  Future<Map<String, dynamic>> analyze() => _send('GET', '/analyze');

  Future<Map<String, dynamic>> runSimulation({int seed = 42}) =>
      _send('POST', '/run_simulation?seed=$seed');

  Future<Map<String, dynamic>> explain(int patientIndex) =>
      _send('POST', '/run_xai?patient_index=$patientIndex');

  Future<Map<String, dynamic>> _send(String method, String path) async {
    final http.Response response;
    try {
      final uri = Uri.parse(resolve(path));
      response = await (method == 'POST' ? _client.post(uri) : _client.get(uri))
          .timeout(const Duration(minutes: 2));
    } catch (_) {
      throw ApiException('Cannot reach the API at $baseUrl');
    }
    final body = jsonDecode(utf8.decode(response.bodyBytes));
    if (response.statusCode != 200) {
      final detail = body is Map ? body['detail'] : null;
      throw ApiException('API error ${response.statusCode}: $detail');
    }
    return body as Map<String, dynamic>;
  }
}
