import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:pandemi_uyg/main.dart';
import 'package:pandemi_uyg/services/pandemic_api.dart';

PandemicApi fakeApi(Map<String, Object> answers, {int status = 200}) {
  return PandemicApi(
    baseUrl: 'http://api.test',
    client: MockClient(
      (request) async =>
          http.Response(jsonEncode(answers[request.url.path]), status),
    ),
  );
}

void main() {
  testWidgets('home page links to the four sections', (tester) async {
    await tester.pumpWidget(PandemicApp(api: fakeApi({})));
    for (final title in [
      'Dataset',
      'Simulation',
      'Explanations',
      'System check',
    ]) {
      expect(find.text(title), findsOneWidget);
    }
  });

  testWidgets('dataset page shows the numbers from the API', (tester) async {
    final api = fakeApi({
      '/analyze': {'total_rows': 12, 'model_features': 33, 'death_rate': 0.25},
    });
    await tester.pumpWidget(PandemicApp(api: api));
    await tester.tap(find.text('Dataset'));
    await tester.pumpAndSettle();
    expect(find.text('12'), findsOneWidget);
    expect(find.text('25.0%'), findsOneWidget);
  });

  testWidgets('explanation page shows the risk when the API answers', (
    tester,
  ) async {
    final api = fakeApi({
      '/run_xai': {
        'patient_index': 1476,
        'risk': 0.287,
        'files': <String, String>{},
      },
    });
    await tester.pumpWidget(PandemicApp(api: api));
    await tester.tap(find.text('Explanations'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Explain this patient'));
    await tester.pumpAndSettle();
    expect(find.text('28.7%'), findsOneWidget);
  });

  testWidgets('API errors are shown to the user', (tester) async {
    final api = fakeApi({
      '/run_simulation': {'detail': 'broken'},
    }, status: 500);
    await tester.pumpWidget(PandemicApp(api: api));
    await tester.tap(find.text('Simulation'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Run simulation'));
    await tester.pumpAndSettle();
    expect(find.textContaining('API error 500'), findsOneWidget);
    expect(find.text('Run simulation'), findsOneWidget);
  });
}
